from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import ipaddress
import json
import os
import re
import socket
import ssl
from pathlib import Path
from threading import RLock
from uuid import uuid4
from time import monotonic
from threading import Event, Timer
from contextlib import contextmanager, closing
from urllib.parse import urljoin, urlsplit
from collections import OrderedDict
from typing import Callable
import httpx
from .profile import LoadedProfile, LoadedSiteProfile

DEFAULT_ACCEPT = "text/html,application/xhtml+xml,application/xml,text/xml,application/json,application/ld+json,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv,text/plain"


_HTTP_TOKEN=re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")


def _split_http_value(value, separator):
    if not isinstance(value,str) or any(
            c!="\t" and not (" "<=c<="~" or "\x80"<=c<="\xff") for c in value):
        raise ValueError("invalid_media_header")
    parts=[];start=0;quoted=escape=False
    for i,c in enumerate(value):
        if escape:escape=False
        elif quoted and c=="\\":escape=True
        elif c=='"':quoted=not quoted
        elif c==separator and not quoted:
            parts.append(value[start:i].strip(" \t"));start=i+1
    if quoted or escape:raise ValueError("invalid_media_header")
    parts.append(value[start:].strip(" \t"))
    return parts


def _media_range(value, *, accept):
    parts=_split_http_value(value,";")
    kind=parts[0].lower().split("/")
    if len(kind)!=2 or not all(_HTTP_TOKEN.fullmatch(k) for k in kind):
        raise ValueError("invalid_media_header")
    major,minor=kind
    if "*" in major+minor and (not accept or
            ("*" in major and major!="*") or ("*" in minor and minor!="*") or
            (major=="*" and minor!="*")):
        raise ValueError("invalid_media_header")
    params={};quality=1000;quality_seen=False
    for part in parts[1:]:
        name,eq,val=part.partition("=");name=name.strip().lower();val=val.strip()
        if not eq or not _HTTP_TOKEN.fullmatch(name) or name in params or quality_seen:
            raise ValueError("invalid_media_header")
        if accept and name=="q":
            if not re.fullmatch(r"0(?:[.]\d{0,3})?|1(?:[.]0{0,3})?",val):
                raise ValueError("invalid_media_quality")
            whole,_,fraction=val.partition(".")
            quality=int(whole)*1000+int((fraction+"000")[:3]);quality_seen=True
            continue
        if re.fullmatch(r'"(?:[^"\\]|\\.)*"',val):
            val=re.sub(r'\\(.)',r'\1',val[1:-1])
        elif not _HTTP_TOKEN.fullmatch(val):
            raise ValueError("invalid_media_parameter")
        params[name]=val.casefold() if name=="charset" else val
    return major,minor,params,quality


def parse_accept(value):
    ranges=[_media_range(item,accept=True) for item in _split_http_value(value,",") if item]
    if not ranges:raise ValueError("empty_accept")
    return ranges


def accepts_media(accept, content_type):
    """RFC 9110 specificity before q; q=0 cannot be revived by a wildcard."""
    try:
        major,minor,actual,_=_media_range(content_type,accept=False)
        matches=[]
        for a,b,params,q in parse_accept(accept):
            if a in ("*",major) and b in ("*",minor) and all(actual.get(k)==v for k,v in params.items()):
                matches.append(((int(a!="*")+int(b!="*"),len(params)),q))
        if not matches:return False
        specificity=max(x[0] for x in matches)
        # Equal-precedence conflicting declarations are conservatively resolved.
        return min(q for rank,q in matches if rank==specificity)>0
    except ValueError:return False


def _redact_url(url: str) -> str:
    try:
        parsed=urlsplit(url)
        if parsed.username is None and parsed.password is None:return url
        host=f"[{parsed.hostname}]" if parsed.hostname and ":" in parsed.hostname else (parsed.hostname or "")
        try:
            if parsed.port is not None:host+=f":{parsed.port}"
        except ValueError:pass
        return parsed._replace(netloc=f"[REDACTED]@{host}").geturl()
    except (TypeError,ValueError):
        return "[invalid-url]"

class SourceError(RuntimeError):
    def __init__(self, code: str, message: str = "", *, status_code: int | None = None,
                 redirect_chain: list[dict] | None = None, network_attempts: int = 0,
                 response_body_bytes: int = 0):
        super().__init__(message or code)
        self.code = code
        self.status_code = status_code
        self.redirect_chain = list(redirect_chain or [])
        self.network_attempts = network_attempts
        self.response_body_bytes = response_body_bytes


# Fixed, non-sensitive classifications only. Never expose exception messages,
# peer addresses, URL queries or provider data in public diagnostics.
TRANSPORT_ERROR_KINDS = frozenset({
    "ConnectTimeout", "ReadTimeout", "WriteTimeout", "PoolTimeout",
    "TimeoutException", "ConnectError", "ReadError", "WriteError", "CloseError",
    "RemoteProtocolError", "LocalProtocolError", "ProxyError",
    "UnsupportedProtocol", "TransportError",
})


def _classified_transport_error(exc):
    kind = type(exc).__name__
    return kind if kind in TRANSPORT_ERROR_KINDS else "TransportError"


class _UnsafeDestinationError(RuntimeError):
    """Raised when no validated public destination or matching peer exists."""


@contextmanager
def _close_at_deadline(response, seconds: float, *, join_on_exit=False):
    """Close a live response at the operation deadline, including a stalled read."""
    expired=Event()
    def expire():
        expired.set()
        response.close()
    until=monotonic()+max(0.0,seconds)
    timer=Timer(max(0.0,seconds),expire)
    timer.daemon=True
    timer.start()
    try:
        yield expired
    finally:
        timer.cancel()
        if join_on_exit:
            # The cancelled Timer retains its callback until the thread exits.
            # Wait only within the existing deadline, not a new timeout.
            timer.join(max(0.0,until-monotonic()))


_UNSAFE_DESTINATION_MARKER = "shahab_unsafe_destination:"


class _PublicAddressBackend:
    """Resolve once, discard non-public answers, then dial one validated public literal.

    HTTPX/httpcore retain the original request authority for Host and TLS SNI;
    the TCP socket is opened to the validated literal so a second DNS lookup
    cannot rebind the destination between validation and connect.
    """

    def __init__(self, delegate, *, resolver=None):
        self._delegate = delegate
        self._resolver = resolver or socket.getaddrinfo

    @staticmethod
    def _literal(value):
        # Scope identifiers are not public destinations. Reject malformed or
        # non-string DNS records rather than passing them to a system dialer.
        if not isinstance(value, str) or "%" in value:
            return None
        try:
            return ipaddress.ip_address(value)
        except ValueError:
            return None

    @classmethod
    def _is_public(cls, value: str) -> bool:
        address = cls._literal(value)
        if address is None:
            return False
        if address.version == 6 and address.ipv4_mapped is not None:
            address = address.ipv4_mapped
        return (address.is_global and not (address.is_private or address.is_loopback
                or address.is_link_local or address.is_multicast or address.is_reserved
                or address.is_unspecified))

    @classmethod
    def _select_public(cls, answers):
        """One resolver result, one public literal; never pass private answers onward."""
        for row in answers:
            value = row[4][0]
            if cls._is_public(value):
                return str(cls._literal(value))
        return None

    @classmethod
    def _same_literal(cls, first, second):
        a, b = cls._literal(first), cls._literal(second)
        return a is not None and b is not None and a == b

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        try:
            answers = self._resolver(host, port, type=socket.SOCK_STREAM)
        except OSError:
            raise
        literal = self._select_public(answers)
        if literal is None:
            import httpcore
            raise httpcore.ConnectError(_UNSAFE_DESTINATION_MARKER + "destination_resolves_to_non_public_address") from _UnsafeDestinationError(host)
        stream = self._delegate.connect_tcp(literal, port, timeout=timeout,
            local_address=local_address, socket_options=socket_options)
        peer = stream.get_extra_info("server_addr")
        if not peer or not self._is_public(peer[0]) or not self._same_literal(peer[0], literal):
            stream.close()
            import httpcore
            raise httpcore.ConnectError(_UNSAFE_DESTINATION_MARKER + "connected_peer_did_not_match_pinned_address") from _UnsafeDestinationError(host)
        return stream


class _PublicHTTPSHTTPTransport(httpx.HTTPTransport):
    """Default direct transport with DNS-rebinding-resistant address pinning."""

    def __init__(self, tls_trust_store="certifi"):
        verify=True
        if tls_trust_store=="platform":
            import truststore
            verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            if verify.verify_mode!=ssl.CERT_REQUIRED or not verify.check_hostname:
                raise ValueError("platform_tls_verification_required")
        elif tls_trust_store!="certifi":
            raise ValueError("invalid_tls_trust_store")
        super().__init__(verify=verify, trust_env=False, retries=0)
        pool = getattr(self, "_pool", None)
        backend = getattr(pool, "_network_backend", None)
        if pool is None or backend is None:
            raise RuntimeError("secure_network_backend_unavailable")
        # httpcore 1.0.x is pinned by requirements.lock. TLS, pooling and
        # certificate validation remain owned by the locked HTTPX transport.
        pool._network_backend = _PublicAddressBackend(backend)

    def handle_request(self,request):
        if request.extensions.get("approved_wire"):
            from .read_wire import send
            return send(request)
        return super().handle_request(request)

@dataclass(frozen=True)
class FetchResult:
    requested_url: str
    final_url: str
    status_code: int
    content_type: str
    content_encoding: str | None
    body: bytes
    sha256: str
    observed_at: str
    freshness: str
    response_bytes: int
    latency_ms: float
    tls_verification: str = "verified"
    served_at: str | None = None
    cache_origin: str = "network"
    ttl_seconds: int | None = None
    ttl_remaining_seconds: float | None = None
    redirect_chain: tuple[dict, ...] = ()
    network_attempts: int = 0
    total_response_body_bytes: int = 0
    method: str = "GET"
    operation: str = "read_source"
    request_sha256: str = ""
    replay_metadata: dict | None = None
    response_charset: str | None = None
    response_referrer_policy: str | None = None
    browser_headers: tuple[tuple[str,str], ...] = ()

    def source_ref(self) -> dict:
        served=self.served_at or datetime.now(timezone.utc).isoformat()
        try:
            observed=datetime.fromisoformat(self.observed_at.replace("Z", "+00:00"))
            if observed.tzinfo is None: raise ValueError("naive timestamp")
            measured=(datetime.fromisoformat(served.replace("Z", "+00:00"))-observed).total_seconds()
            valid=measured>=0
            age=measured if valid else None
        except (ValueError,TypeError):
            age=None;valid=False
        return {"requested_url": self.requested_url, "url": self.final_url, "sha256": self.sha256,
                "observed_at": self.observed_at, "status_code": self.status_code,
                "content_type": self.content_type, "response_bytes": self.response_bytes,
                "latency_ms": self.latency_ms, "freshness": self.freshness,
                "tls_verification": self.tls_verification,"served_at":served,"age_seconds":age,
                "timestamp_valid":valid,"cache_origin":self.cache_origin,"ttl_seconds":self.ttl_seconds,
                "ttl_remaining_seconds":self.ttl_remaining_seconds,
                "redirect_chain":list(self.redirect_chain),
                "network_attempts":self.network_attempts,
                "total_response_body_bytes":self.total_response_body_bytes,
                "method":self.method,"operation":self.operation,"request_sha256":self.request_sha256,
                **({"response_referrer_policy":self.response_referrer_policy} if self.response_referrer_policy=="strict-origin-when-cross-origin" else {}),
                "ttl_valid": self.ttl_remaining_seconds > 0 if self.freshness == "cached" and self.ttl_remaining_seconds is not None else None}

_EVIDENCE_LOCK_GUARD = RLock()
_EVIDENCE_LOCKS: dict[str, RLock] = {}


def _shared_evidence_lock(root: Path) -> RLock:
    key=str(root.resolve())
    with _EVIDENCE_LOCK_GUARD:
        return _EVIDENCE_LOCKS.setdefault(key,RLock())


class EvidenceRecorder:
    def __init__(self, profile: LoadedProfile | LoadedSiteProfile):
        self.profile = profile
        self.root = profile.resolve_project_path(profile.profile.runtime.evidence_dir) / "raw"
        self._lock = _shared_evidence_lock(self.root)

    def save(self, result: FetchResult) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        target = self.root / result.sha256
        body_path, meta_path = target.with_suffix(".body"), target.with_suffix(".json")
        request_sha256=result.request_sha256 or SourceClient.request_digest(result.method,SourceClient.canonical_url(result.requested_url),DEFAULT_ACCEPT)
        observation = {**result.source_ref(), "request_sha256":request_sha256,
            "bank_id":getattr(self.profile.profile,'bank_id',getattr(self.profile.profile,'site_id','legacy')),
            "content_encoding": result.content_encoding}
        if isinstance(self.profile,LoadedSiteProfile):
            observation["response_charset"] = result.response_charset
            if result.response_referrer_policy == "strict-origin-when-cross-origin":
                observation["response_referrer_policy"] = result.response_referrer_policy
        with self._lock:
            if body_path.exists():
                if body_path.read_bytes() != result.body: raise SourceError("evidence_hash_collision")
            else:
                temporary = self.root / (result.sha256 + "." + uuid4().hex + ".body.tmp")
                temporary.write_bytes(result.body)
                os.replace(temporary, body_path)
            prior = {}
            if meta_path.exists():
                try: prior = json.loads(meta_path.read_text(encoding="utf-8"))
                except (OSError, ValueError): raise SourceError("evidence_metadata_unreadable")
            observations = list(prior.get("observations") or [])
            if not observations and prior.get("requested_url"):
                observations.append({key:value for key,value in prior.items()
                                     if key not in {"observations","body_representation","tls_verification","redirect_policy"}})
            identity = (observation.get("requested_url"), observation.get("url"),
                        observation.get("observed_at"), observation.get("status_code"),
                        observation.get("content_type"), observation.get("sha256"))
            known = {(row.get("requested_url"),row.get("url"),row.get("observed_at"),
                      row.get("status_code"),row.get("content_type"),row.get("sha256"))
                     for row in observations if isinstance(row,dict)}
            if identity not in known: observations.append(observation)
            metadata = {**observation,
                "observations":observations,
                "body_representation":"httpx.Response.iter_bytes decoded entity bytes before charset decoding and parsing",
                "tls_verification":"verified",
                "redirect_policy":"manual; every hop requires exact trusted authorization",
                "redirect_chain":list(result.redirect_chain)}
            temporary = self.root / (result.sha256 + "." + uuid4().hex + ".json.tmp")
            temporary.write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            os.replace(temporary,meta_path)
        return body_path

class SourceClient:
    """Bounded public HTTPS client with exact host allowlists, bounded retries/cache and response evidence."""
    def __init__(self, profile: LoadedProfile | LoadedSiteProfile, *, transport: httpx.BaseTransport | None = None,
                 clock=None, monotonic_clock=None, budget_authority=None):
        self.profile = profile
        self.allowed_hosts = frozenset(profile.profile.official_domains)
        self._transport = transport
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._monotonic = monotonic_clock or monotonic
        self._client: httpx.Client | None = None
        self._read_handles = {}
        self._cache: OrderedDict[tuple[str, str, str], tuple[float, FetchResult]] = OrderedDict()
        self._cache_lock = RLock()
        self._capacity = 128
        self.evidence = EvidenceRecorder(profile)
        self.budget_authority = budget_authority

    def set_budget_authority(self, authority) -> None:
        """Attach the trusted host's shared accounting authority before dispatch."""
        if authority is not None and self.budget_authority not in (None, authority):
            raise ValueError("source_budget_authority_mismatch")
        self.budget_authority=authority

    def _reserve_dispatch(self, *, operation: str, url: str, method: str,
                          request_bytes: int, max_response_bytes: int, deadline_seconds: float, **binding):
        authority=self.budget_authority
        if authority is None:return None
        try:
            reservation=authority.reserve_dispatch(bank_id=getattr(self.profile.profile,"bank_id",getattr(self.profile.profile,"site_id","legacy")),
                operation=operation,exact_url=url,method=method,request_bytes=request_bytes,
                max_response_bytes=max_response_bytes,deadline_seconds=deadline_seconds,**binding)
        except Exception as exc:raise SourceError("request_budget_authority_error") from exc
        if reservation is None:raise SourceError("request_budget_exhausted")
        return reservation

    def _account_dispatch_bytes(self, reservation, count: int) -> None:
        if reservation is None or self.budget_authority is None:return
        try:allowed=self.budget_authority.record_response_bytes(reservation,count) is True
        except Exception as exc:raise SourceError("request_budget_authority_error") from exc
        if not allowed:raise SourceError("request_budget_exhausted")

    def _settle_dispatch(self, reservation, *, response_bytes: int, outcome: str) -> None:
        if reservation is None or self.budget_authority is None:return
        try:self.budget_authority.settle_dispatch(reservation,response_bytes=response_bytes,outcome=outcome)
        except Exception:pass

    def validate_url(self, url: str) -> None:
        try: parsed = urlsplit(url)
        except ValueError as exc: raise SourceError("blocked", "invalid URL") from exc
        if (parsed.scheme != "https" or parsed.hostname not in self.allowed_hosts or parsed.username or parsed.password
                or parsed.port not in (None, 443) or parsed.fragment):
            raise SourceError("blocked", "URL is outside the public HTTPS allowlist")

    @staticmethod
    def canonical_url(url: str) -> str:
        """Return HTTPX's exact encoded request URL used for authorization and evidence."""
        try:return str(httpx.URL(url))
        except (TypeError,ValueError) as exc:raise SourceError("blocked","invalid URL") from exc

    def _http(self, *, fresh=False) -> httpx.Client:
        if fresh or self._client is None:
            cfg = self.profile.profile.runtime
            transport = self._transport if self._transport is not None else _PublicHTTPSHTTPTransport(
                getattr(self.profile.profile,"tls_trust_store","certifi"))
            client = httpx.Client(verify=True, follow_redirects=False,
                timeout=httpx.Timeout(cfg.timeout_seconds, connect=cfg.connect_timeout_seconds),
                headers={"User-Agent": "Shahab-MCP-Core/0.2.0 (public-read-only)",
                         "Accept": "text/html,application/xhtml+xml,application/xml,text/xml,application/json,application/ld+json,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv,text/plain"},
                limits=httpx.Limits(max_connections=6, max_keepalive_connections=3), transport=transport)
            if fresh:return client
            self._client=client
        return self._client

    def _read_request(self,method,url,payload,mime,accept,headers,**kwargs):
        fields={"Accept":accept,"Accept-Encoding":"identity",**headers}
        if mime:fields["Content-Type"]=mime
        # Same ordered representation used by the final transport. Repeated
        # physical fields stay separate, including in the signer's input.
        request=self._http().build_request(method,url,content=payload,
            headers=[(name,line) for name,value in fields.items()
                     for line in ([value] if isinstance(value,str) else value)],**kwargs)
        if "Cookie" not in fields:request.headers.pop("Cookie",None)
        return request

    def close(self) -> None:
        for handle in self._read_handles.values():
            handle.close()
        self._read_handles.clear()
        if self._client is not None:
            self._client.close()
            self._client = None

    def _cache_key(self, url: str, accept: str, operation: str, request_sha256: str) -> tuple[str, str, str, str, str]:
        return (getattr(self.profile.profile, 'site_id', getattr(self.profile.profile, 'bank_id', 'legacy')),
                operation, "GET", url, request_sha256)

    @staticmethod
    def request_digest(method: str, url: str, accept: str, body: bytes | None = None, *, browser_cors=None, public_referrer=None) -> str:
        body_hash=sha256(body).hexdigest() if body is not None else None
        identity=[method.upper(),url,accept.strip().lower(),body_hash]
        if browser_cors is not None:
            identity.append(browser_cors)
        if public_referrer is not None:
            identity.append({"public_referrer": public_referrer})
        canonical=json.dumps(identity,ensure_ascii=False,separators=(",",":"),sort_keys=browser_cors is not None or public_referrer is not None)
        return sha256(canonical.encode("utf-8")).hexdigest()

    def _replay(self, url: str, *, accept: str, max_bytes: int, operation: str, request_sha256: str) -> FetchResult:
        configured = self.profile.profile.runtime.replay_directory
        if not configured: raise SourceError("replay_not_configured")
        root = self.profile.resolve_project_path(configured)
        matches=[]
        for meta_path in root.glob("*.json"):
            try:
                meta=json.loads(meta_path.read_text(encoding="utf-8"))
                observations=meta.get("observations") or [meta]
                for observation in observations:
                    try:observed_request=self.canonical_url(observation.get("requested_url"))
                    except SourceError:continue
                    if (observed_request==url
                            and observation.get("method","GET")=="GET"
                            and observation.get("operation",operation)==operation
                            and observation.get("request_sha256",request_sha256)==request_sha256
                            and observation.get("bank_id",getattr(self.profile.profile,'bank_id',getattr(self.profile.profile,'site_id','legacy')))==getattr(self.profile.profile,'bank_id',getattr(self.profile.profile,'site_id','legacy'))):
                        replay_meta={**meta,**observation}
                        matches.append((observation.get("observed_at", ""), meta_path, replay_meta))
            except (OSError, ValueError): continue
        if not matches: raise SourceError("replay_source_missing")
        observed, meta_path, meta = max(matches, key=lambda item:item[0])
        body_path = meta_path.with_suffix(".body")
        if body_path.resolve().parent != root.resolve(): raise SourceError("replay_path_outside_root")
        try: body=body_path.read_bytes()
        except OSError as exc: raise SourceError("replay_body_missing") from exc
        if len(body)>max_bytes: raise SourceError("response_too_large")
        digest=sha256(body).hexdigest()
        if digest != meta.get("sha256") or len(body) != meta.get("response_bytes"):
            raise SourceError("replay_metadata_mismatch")
        final=self.canonical_url(meta.get("url", meta.get("final_url", url))); self.validate_url(final)
        ctype=meta.get("content_type", "").split(";",1)[0].strip().lower()
        if ctype and not accepts_media(accept,meta.get("content_type","")):raise SourceError("unsupported_content_type")
        if meta.get("status_code") != 200 or not body: raise SourceError("replay_not_successful")
        return FetchResult(url, final, 200, ctype, meta.get("content_encoding"), body, digest,
                           observed or meta.get("observed_at", ""), "offline", len(body), 0.0,
                           served_at=self._clock().isoformat(),cache_origin="replay",
                           redirect_chain=tuple(meta.get("redirect_chain") or []),method="GET",operation=operation,
                           request_sha256=request_sha256,replay_metadata=meta)

    def fetch(self, url: str, *, accept: str = DEFAULT_ACCEPT,
              ttl_seconds: int | None = None, max_bytes: int | None = None, force_refresh: bool = False,
              redirect_authorizer: Callable[[str, str, int, str], bool] | None = None,
              operation: str = "read_source", cache_authorizer=None, replay_authorizer=None,
              browser_resource: bool = False, browser_cors=None, public_referrer=None) -> FetchResult:
        self.validate_url(url)
        url=self.canonical_url(url)
        self.validate_url(url)
        cfg=self.profile.profile.runtime
        verb="GET"
        outgoing={"Accept":accept}
        if browser_cors is not None:
            from .browser_render import cors_dispatch_headers
            if not browser_resource or accept!="*/*" or self.budget_authority is None or not isinstance(browser_cors,dict):
                raise SourceError("browser_cors_authority_required")
            verb=browser_cors.get("method")
            public_source=None
            if "public_client_source" in browser_cors:
                source_ref=browser_cors["public_client_source"]
                if (not isinstance(source_ref,dict) or set(source_ref)!={"url","sha256"}
                        or not isinstance(source_ref["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",source_ref["sha256"])):
                    raise SourceError("browser_public_client_source_invalid")
                raw=self.profile.resolve_project_path(cfg.evidence_dir)/"raw"
                path=raw/(source_ref["sha256"]+".body")
                if raw.resolve()!=raw or raw.is_symlink() or path.resolve()!=path or path.is_symlink() or not path.is_file():
                    raise SourceError("browser_public_client_source_invalid")
                public_source=path.read_bytes()
                if sha256(public_source).hexdigest()!=source_ref["sha256"]:
                    raise SourceError("browser_public_client_source_invalid")
            fields=cors_dispatch_headers(self.profile.profile.browser_render,url,verb,browser_cors,
                self.profile.profile.base_url,set(self.allowed_hosts),public_source)
            if fields is None or verb not in ("GET","OPTIONS"):
                raise SourceError("browser_cors_authority_denied")
            outgoing.update(fields)
        if public_referrer is not None:
            if (browser_resource or browser_cors is not None or self.budget_authority is None or cfg.replay_directory
                    or not isinstance(self.profile,LoadedSiteProfile) or not isinstance(public_referrer,str)
                    or not public_referrer.endswith("/") or public_referrer.count("/")!=3):
                raise SourceError("public_referrer_authority_required")
            source= urlsplit(public_referrer); dest=urlsplit(url)
            pair={"source_origin":public_referrer[:-1],"target_origin":f"{dest.scheme}://{dest.netloc}"}
            if source.scheme!="https" or source.username or source.password or source.query or source.fragment or pair not in self.profile.profile.public_referrer_pairs:
                raise SourceError("public_referrer_scope_denied")
            outgoing["Referer"]=public_referrer
        request_sha256=self.request_digest(verb,url,accept,browser_cors=browser_cors,public_referrer=public_referrer)
        ttl=cfg.cache_ttl_seconds if ttl_seconds is None else max(0, ttl_seconds)
        if browser_resource or public_referrer is not None:
            if cfg.replay_directory:
                raise SourceError("browser_live_source_required")
            ttl=0
            force_refresh=True
        limit=cfg.max_response_bytes if max_bytes is None else min(max_bytes, cfg.max_response_bytes)
        if cfg.replay_directory:
            result=self._replay(url,accept=accept,max_bytes=limit,operation=operation,request_sha256=request_sha256)
            if replay_authorizer is not None and replay_authorizer(result) is not True:
                raise SourceError("replay_authorization_denied")
            return result
        key=self._cache_key(url, accept, operation, request_sha256); now=self._monotonic()
        with self._cache_lock:
            if force_refresh: self._cache.pop(key, None)
            cached=self._cache.get(key)
            if cached and cached[0] > now:
                self._cache.move_to_end(key)
                old=cached[1]
                if len(old.body)>limit: raise SourceError("response_too_large")
                if cache_authorizer is not None and cache_authorizer(old) is not True:
                    raise SourceError("cache_authorization_denied")
                return FetchResult(old.requested_url, old.final_url, old.status_code, old.content_type,
                                   old.content_encoding, old.body, old.sha256, old.observed_at, "cached",
                                   old.response_bytes, 0.0, served_at=self._clock().isoformat(),
                                   cache_origin="memory",ttl_seconds=ttl,ttl_remaining_seconds=max(0.0,cached[0]-now),
                                   method=old.method,operation=old.operation,request_sha256=old.request_sha256)
            if cached: self._cache.pop(key, None)
        started=self._monotonic(); current=url; redirects=0; retried=False
        deadline=started+cfg.timeout_seconds
        redirect_chain=[];visited={url};attempts=0;total_response_bytes=0
        try:
            client=self._http(fresh=public_referrer is not None)
            while True:
                remaining=deadline-self._monotonic()
                if remaining<=0:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                self.validate_url(current)
                request_timeout=httpx.Timeout(remaining,connect=min(cfg.connect_timeout_seconds,remaining))
                reservation=self._reserve_dispatch(operation=operation,url=current,method=verb,request_bytes=0,
                    max_response_bytes=limit,deadline_seconds=remaining,
                    **({"browser_cors":browser_cors} if browser_cors is not None else {}),
                    **({"public_referrer":public_referrer} if public_referrer is not None else {}))
                attempts+=1
                attempt_accounted=0;attempt_outcome="transport_error"
                def account_chunk(chunk):
                    # Match the existing bounded POST settlement: charge the
                    # authorized decoded-byte ceiling, reject excess before
                    # retaining/decoding it, and keep the observed count for diagnostics.
                    nonlocal total_response_bytes,attempt_accounted
                    charged=min(len(chunk),max(0,limit-total_response_bytes))
                    total_response_bytes+=len(chunk)
                    if charged:
                        self._account_dispatch_bytes(reservation,charged)
                        attempt_accounted+=charged
                    if charged<len(chunk):
                        raise SourceError("response_too_large",redirect_chain=redirect_chain)
                try:
                  if browser_resource or public_referrer is not None:
                    client.cookies.clear()
                  with client.stream(verb, current, headers=outgoing,timeout=request_timeout) as response, _close_at_deadline(response,remaining) as deadline_expired:
                    if response.status_code in (301,302,303,307,308):
                        if browser_cors is not None:
                            raise SourceError("browser_cors_redirect_denied",status_code=response.status_code)
                        if public_referrer is not None:
                            raise SourceError("public_referrer_redirect_denied",status_code=response.status_code)
                        location=response.headers.get("location")
                        if not location:
                            redirect_chain.append({"from_url":current,"status_code":response.status_code,
                                "location":None,"decision":"denied","reason":"redirect_invalid"})
                            raise SourceError("redirect_invalid",redirect_chain=redirect_chain)
                        try:target=self.canonical_url(urljoin(current, location))
                        except ValueError as exc:
                            redirect_chain.append({"from_url":current,"status_code":response.status_code,
                                "location":location,"decision":"denied","reason":"redirect_invalid"})
                            raise SourceError("redirect_invalid",redirect_chain=redirect_chain) from exc
                        try:self.validate_url(target)
                        except SourceError as exc:
                            redirect_chain.append({"from_url":_redact_url(current),"to_url":_redact_url(target),"status_code":response.status_code,
                                "location":_redact_url(location),"method":"GET","decision":"denied","reason":exc.code})
                            raise SourceError(exc.code,redirect_chain=redirect_chain) from exc
                        if target in visited:
                            redirect_chain.append({"from_url":_redact_url(current),"to_url":_redact_url(target),"status_code":response.status_code,
                                "location":_redact_url(location),"method":"GET","decision":"denied","reason":"redirect_loop"})
                            raise SourceError("redirect_loop",redirect_chain=redirect_chain)
                        if redirects >= cfg.max_redirects:
                            redirect_chain.append({"from_url":_redact_url(current),"to_url":_redact_url(target),"status_code":response.status_code,
                                "location":_redact_url(location),"method":"GET","decision":"denied","reason":"redirect_limit"})
                            raise SourceError("redirect_limit",redirect_chain=redirect_chain)
                        if redirect_authorizer is None:
                            authorized=False
                        else:
                            try:authorized=redirect_authorizer(current,target,response.status_code,"GET") is True
                            except Exception as exc:
                                redirect_chain.append({"from_url":_redact_url(current),"to_url":_redact_url(target),"status_code":response.status_code,
                                    "location":_redact_url(location),"method":"GET","decision":"denied","reason":"redirect_authorization_error"})
                                raise SourceError("redirect_authorization_error",redirect_chain=redirect_chain) from exc
                        redirect_chain.append({"from_url":_redact_url(current),"to_url":_redact_url(target),"status_code":response.status_code,
                            "location":_redact_url(location),"method":"GET","decision":"authorized" if authorized else "denied",
                            "reason":None if authorized else "redirect_unauthorized"})
                        if not authorized:raise SourceError("redirect_unauthorized",redirect_chain=redirect_chain)
                        for chunk in response.iter_bytes(64*1024):
                            account_chunk(chunk)
                            if deadline_expired.is_set() or self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        if deadline_expired.is_set() or self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        attempt_outcome="redirect"
                        current=target;visited.add(target);redirects+=1;continue
                    if response.status_code in (502,503,504) and not retried and browser_cors is None:
                        for chunk in response.iter_bytes(64*1024):
                            account_chunk(chunk)
                            if deadline_expired.is_set() or self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        if deadline_expired.is_set() or self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        attempt_outcome="retry"
                        retried=True; continue
                    if response.status_code in (204,205):
                        if verb != "OPTIONS":
                            raise SourceError("http_error", f"HTTP {response.status_code}", status_code=response.status_code)
                        for chunk in response.iter_bytes(64*1024):
                            account_chunk(chunk)
                            if chunk:raise SourceError("http_error", "No-content response carried a body",
                                                     status_code=response.status_code)
                            if deadline_expired.is_set() or self._monotonic()>=deadline:
                                raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        body=b""
                        ctype=response.headers.get("content-type","").split(";",1)[0].strip().lower() or "application/octet-stream"
                    else:
                        if response.status_code != 200 and not (verb=="OPTIONS" and 200<=response.status_code<300):
                            raise SourceError("http_error", f"HTTP {response.status_code}", status_code=response.status_code)
                        chunks=[]; size=0
                        for chunk in response.iter_bytes(64*1024):
                            size+=len(chunk)
                            account_chunk(chunk)
                            if deadline_expired.is_set() or self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                            chunks.append(chunk)
                        if deadline_expired.is_set() or self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        body=b"".join(chunks)
                        if not body and verb!="OPTIONS": raise SourceError("empty_response")
                        ctype=response.headers.get("content-type", "").split(";",1)[0].strip().lower()
                        if verb=="OPTIONS":
                            ctype=ctype or "application/octet-stream"
                        elif not ctype or not accepts_media(accept,response.headers.get("content-type","")):
                            raise SourceError("unsupported_content_type")
                    browser_headers = ()
                    if browser_resource:
                        from .browser_render import safe_response_headers
                        browser_headers = safe_response_headers(response.headers.multi_items())
                    result=FetchResult(url, str(response.url), response.status_code, ctype,
                        response.headers.get("content-encoding"), body, sha256(body).hexdigest(),
                        self._clock().isoformat(), "live", len(body), round((self._monotonic()-started)*1000,3),
                        served_at=self._clock().isoformat(),cache_origin="network",ttl_seconds=ttl,
                        redirect_chain=tuple(redirect_chain),network_attempts=attempts,
                        total_response_body_bytes=total_response_bytes,method=verb,operation=operation,
                        request_sha256=request_sha256,response_charset=response.charset_encoding if isinstance(self.profile,LoadedSiteProfile) else None,
                        browser_headers=browser_headers,
                        response_referrer_policy=response.headers.get("referrer-policy") if isinstance(self.profile,LoadedSiteProfile) else None)
                    self.evidence.save(result)
                    if ttl:
                        with self._cache_lock:
                            self._cache[key]=(self._monotonic()+ttl,result); self._cache.move_to_end(key)
                            while len(self._cache)>self._capacity: self._cache.popitem(last=False)
                    attempt_outcome="response"
                    return result
                finally:
                    if browser_resource or public_referrer is not None:
                        client.cookies.clear()
                    self._settle_dispatch(reservation,response_bytes=attempt_accounted,outcome=attempt_outcome)
        except SourceError as exc:
            exc.network_attempts=attempts;exc.response_body_bytes=total_response_bytes
            raise
        except httpx.TimeoutException as exc:
            code="deadline_exceeded" if self._monotonic()>=deadline else "timeout"
            failure=SourceError(code,network_attempts=attempts,response_body_bytes=total_response_bytes,redirect_chain=redirect_chain)
            failure.diagnostic={"transport_kind":_classified_transport_error(exc)}
            raise failure from None
        except httpx.ConnectError as exc:
            chain=[];seen=set();cause=exc
            while cause is not None and id(cause) not in seen:
                seen.add(id(cause));chain.append(cause);cause=cause.__cause__ or cause.__context__
            if any(isinstance(item,_UnsafeDestinationError) or str(item).startswith(_UNSAFE_DESTINATION_MARKER) for item in chain):
                raise SourceError("blocked_destination") from exc
            if any(isinstance(item,(ssl.SSLError,ssl.CertificateError)) for item in chain):
                raise SourceError("tls_error") from exc
            if any(isinstance(item,socket.gaierror) for item in chain):
                raise SourceError("dns_error") from exc
            raise SourceError("network_unavailable") from exc
        except httpx.TransportError as exc:
            code="deadline_exceeded" if self._monotonic()>=deadline else "transport_error"
            raise SourceError(code,type(exc).__name__,network_attempts=attempts,response_body_bytes=total_response_bytes,redirect_chain=redirect_chain) from exc
        except OSError as exc: raise SourceError("evidence_write_failed", type(exc).__name__) from exc
        finally:
            if public_referrer is not None and "client" in locals():client.close()

    def post_read(self, url: str, authorization, *, bank_id: str, session_id: str,
                  operation: str, accept: str = "application/json,application/xml,text/xml,text/plain",
                  max_bytes: int | None = None) -> FetchResult:
        """Execute exactly one host-approved, schema-validated read-only POST.

        The caller supplies no method, payload, endpoint, retry or cache controls;
        all request semantics are carried by the trusted host authorization.
        """
        from .authorization import ReadAuthorization
        if not isinstance(authorization,ReadAuthorization) or not authorization.valid_for(
                bank_id=bank_id,session_id=session_id,operation=operation,exact_url=url,method="POST"):
            raise SourceError("post_read_authorization_invalid")
        if self.budget_authority is None:
            raise SourceError("request_budget_authority_unavailable")
        self.validate_url(url)
        url=self.canonical_url(url)
        if authorization.exact_url!=url:
            raise SourceError("post_read_authorization_invalid")
        cfg=self.profile.profile.runtime
        limit=min(authorization.max_bytes,cfg.max_response_bytes,max_bytes or cfg.max_response_bytes)
        from .authorization import wire_digest
        if not accept or any(x.strip() not in ("application/json", "application/xml", "text/xml",
                "text/plain", "text/html", "application/soap+xml") for x in accept.split(",")):
            raise SourceError("unsupported_content_type")
        body = authorization.request_body
        identity = wire_digest("POST", url, "application/json", accept, sha256(body).hexdigest(), {}, None)
        return self._send_read(url, operation, "POST", body, "application/json", accept,
                               {}, limit, identity)

    def _send_read(self, url, operation, method, payload, mime, accept, headers, limit,
                   identity, *, grant=None, expires=None, scope=None, stream_sink=None, signature_commitment=None):
        """One dispatch for both legacy grants and host-bound v2 steps."""
        self.validate_url(url)
        cfg = self.profile.profile.runtime
        if self.budget_authority is None or type(limit) is not int or not 0 < limit <= cfg.max_response_bytes:
            raise SourceError("invalid_read_budget")
        started = self._monotonic()
        remaining = cfg.timeout_seconds
        if expires is not None:
            remaining = min(remaining, expires - self._clock().timestamp())
        if remaining <= 0:
            raise SourceError("deadline_exceeded")
        deadline = started + remaining
        client = self._http()
        fields = {"Accept": accept, "Accept-Encoding": "identity", **headers}
        if mime:
            fields["Content-Type"] = mime
        def values(value):
            return [value] if isinstance(value, str) else list(value)
        request = self._read_request(method,url,payload,mime,accept,headers,
            timeout=httpx.Timeout(remaining, connect=min(cfg.connect_timeout_seconds, remaining)))
        if (str(request.url) != url or request.content != (payload or b"")
                or any(request.headers.get_list(k) != values(v) for k,v in fields.items())):
            raise SourceError("read_wire_mismatch")
        notification_only = False
        if method=="POST" and mime=="application/json" and payload:
            try:
                from .read_codec import strict_loads
                calls=strict_loads(payload)
                calls=calls if isinstance(calls,list) else [calls]
                notification_only=bool(calls) and all(
                    isinstance(call,dict) and call.get("jsonrpc")=="2.0"
                    and isinstance(call.get("method"),str) and "id" not in call
                    for call in calls)
            except (ValueError,TypeError):
                notification_only=False
        notification_only = False
        if method=="POST" and mime=="application/json" and payload:
            try:
                from .read_codec import strict_loads
                calls=strict_loads(payload)
                calls=calls if isinstance(calls,list) else [calls]
                notification_only=bool(calls) and all(
                    isinstance(call,dict) and call.get("jsonrpc")=="2.0"
                    and isinstance(call.get("method"),str) and "id" not in call
                    for call in calls)
            except (ValueError,TypeError):
                notification_only=False
        from .authorization import wire_digest, header_commitment
        effective = {k:header_commitment(request.headers[k] if isinstance(v,str) else request.headers.get_list(k))
                     for k,v in headers.items()}
        actual = wire_digest(request.method, str(request.url), request.headers.get("content-type"),
                             request.headers["accept"], sha256(request.content).hexdigest(),
                             effective, scope)
        allowed = {"Cookie", "SOAPAction"}
        planned = grant and isinstance(scope, list) and len(scope) == 10 and scope[8] == 3
        extended = grant and isinstance(scope, list) and len(scope)==12 and scope[8]==4
        if extended:
            allowed.update({"Accept-Language","Accept-Charset","X-API-Version","Last-Event-ID"})
        cancel=getattr(self.budget_authority,"read_cancel_event",None) if extended else None
        if cancel is not None:
            if cancel.is_set():
                raise SourceError("cancelled")
            request.extensions["read_cancel_event"]=cancel
        options=scope[11] if extended else {}
        allowed.update(options.get("public_headers", ()))
        if "connect_rpc" in options:
            allowed.add("Connect-Protocol-Version")
            if options["connect_rpc"]["mode"]=="stream":
                allowed.update({"Connect-Content-Encoding","Connect-Accept-Encoding"})
        if "provider" in options:
            from .authorization import provider_headers
            allowed.update(provider_headers(options["provider"]))
            if isinstance(options["provider"],dict) and options["provider"].get("kind")=="HMAC":
                if any(name not in headers or len(request.headers.get_list(name))!=1
                       for name in provider_headers(options["provider"])):
                    raise SourceError("read_wire_mismatch")
            if isinstance(options["provider"],dict) and options["provider"].get("kind")=="Message-Signature":
                from .read_signing import validate_fields, header_commitment
                try:
                    validate_fields(options["provider"],request.headers,request.content,
                                    url=request.url,now=self._clock().timestamp())
                    if signature_commitment!=header_commitment(options["provider"],request.headers):
                        raise ValueError("signed_header_changed")
                except ValueError:raise SourceError("read_wire_mismatch") from None
        condition=options.get("precondition")
        if condition:
            allowed.update({"If-None-Match","Range"})
        wire = options.get("wire")
        if wire:
            request.extensions["approved_wire"]=wire
            if wire.get("reuse"):
                request.extensions["read_handles"] = self._read_handles
            if "network" in wire:
                from .read_wire import provider_options
                request.extensions["local_transport_settings"]=provider_options(
                    self.budget_authority,wire["network"],request.url.host)
            allowed.update({"Accept-Encoding","Content-Encoding","TE","grpc-encoding","grpc-accept-encoding"})
        planned = planned or extended
        if planned:
            from .read_plan import TOKEN_HEADERS
            allowed.update(TOKEN_HEADERS | {"Origin", "Referer", "X-Requested-With"})
            if headers.get("OData-Version")=="4.01":
                allowed.add("OData-Version")
        if (identity != actual or set(headers) - allowed
                or ("authorization" in request.headers and "Authorization" not in allowed) or len(request.content) > (scope[10] if extended else 65536)
                or (grant is not None and not scope)):
            raise SourceError("read_wire_mismatch")
        run_budget=getattr(self,"_read_run_budget",None) if extended else None
        outbound=len(payload or b"")
        raw_limit=wire["raw_limit"] if wire else limit
        if run_budget is not None and (run_budget.remaining("streams",1)<1 or
                run_budget.remaining("outbound",outbound)<outbound or
                run_budget.remaining("raw",raw_limit)<raw_limit):
            raise SourceError("request_budget_exhausted")
        binding = {} if grant is None else dict(grant=grant, identity=identity)
        reservation = self._reserve_dispatch(operation=operation, url=url, method=method,
            request_bytes=len(payload or b""), max_response_bytes=limit,
            deadline_seconds=remaining, **binding)
        consumed=0;outcome="transport_error";chain=[]
        raw_count=0
        try:
            if run_budget is not None:
                run_budget.charge("streams",1)
                run_budget.charge("outbound",outbound)
            remaining = deadline - self._monotonic()
            if remaining <= 0 or (expires and self._clock().timestamp() >= expires):
                raise SourceError("deadline_exceeded")
            with closing(client.send(request,stream=True,follow_redirects=False)) as response, _close_at_deadline(response,remaining,join_on_exit=getattr(self,"_read_r2_budget",None) is not None) as deadline_expired:
                transition=options.get("on_status")
                if transition and response.status_code!=transition["code"]:
                    raise SourceError("unexpected_http_status",status_code=response.status_code)
                if not transition and response.status_code in (301,302,303,307,308):
                    location=None if grant else response.headers.get("location")
                    chain.append({"from_url":_redact_url(url),"to_url":_redact_url(urljoin(url,location)) if location else None,
                        "status_code":response.status_code,"method":method,"decision":"denied",
                        "reason":"post_redirect_requires_separate_authorization"})
                    raise SourceError("redirect_unauthorized",redirect_chain=chain)
                if condition and response.status_code!=condition["status"]:
                    raise SourceError("unexpected_http_status",status_code=response.status_code)
                handshake=extended and method in ("HEAD","OPTIONS")
                no_body=bool(condition and condition["status"]!=206)
                no_content_notification=(notification_only and method=="POST"
                                         and response.status_code in (204,205))
                if not transition and not condition and response.status_code!=200 and not (handshake and response.status_code==204) and not no_content_notification:
                    raise SourceError("http_error",f"HTTP {response.status_code}",status_code=response.status_code)
                if grant and not transition and not handshake and not no_body and not no_content_notification and len(response.headers.get_list("content-type")) != 1:
                    raise SourceError("unsupported_content_type")
                if stream_sink and not transition and not no_body and not no_content_notification:
                    actual=response.headers.get("content-type","")
                    expected=options.get("expected_response_type")
                    if not accepts_media(accept,actual) or expected and actual.split(";",1)[0].strip().lower()!=expected:
                        # Never emit incremental data through an unapproved decoder.
                        raise SourceError("unsupported_content_type")
                if planned:
                    from .read_fields import charset
                    from email.message import Message
                    declared=Message()
                    declared["Content-Type"]=response.headers.get("content-type","")
                    if len([v for k,v in declared.get_params() if k=="charset"])>1:
                        raise SourceError("unsupported_charset")
                    actual_charset=declared.get_param("charset")
                    expected_charset=options.get("charset","utf-8")
                    if actual_charset and charset(actual_charset)!=charset(expected_charset):
                        raise SourceError("unsupported_charset")
                # Some public GET servers use the nonstandard singleton
                # marker "none" for an unencoded entity. Do not normalize an
                # encoding chain, repeated fields, or an explicit wire policy.
                # Consume the actual raw bytes; the normal media, schema,
                # decoder, deadline and Host byte accounting gates still apply.
                raw_none=(bool(grant) and not wire and method=="GET" and
                          [v.strip(" \t").lower() for v in response.headers.get_list("content-encoding")]==["none"])
                if grant and not wire and not raw_none and response.headers.get("content-encoding","identity").lower() != "identity":
                    raise SourceError("unsupported_content_encoding")
                chunks=[]
                chunk_size=None if stream_sink else 64*1024
                stream=response.iter_raw(chunk_size) if raw_none else response.iter_bytes(chunk_size)
                if wire:
                    from .read_wire import decode,coding
                    if response.http_version!="HTTP/"+wire["version"]:
                        raise SourceError("protocol_version_mismatch")
                    encodings = response.headers.get("content-encoding", "identity").lower()
                    actual = [item.strip(" \t") for item in encodings.split(",")]
                    if actual != coding(wire["response"]).split(", "):
                        raise SourceError("unsupported_content_encoding")
                    from .read_resources import ResourceBudget
                    if not hasattr(self,"_read_decode_budget"):
                        self._read_decode_budget=ResourceBudget()
                    def decode_checkpoint():
                        if cancel is not None and cancel.is_set():
                            raise SourceError("cancelled")
                        if deadline_expired.is_set() or self._monotonic()>=deadline:
                            raise SourceError("deadline_exceeded")
                    r2=getattr(self,"_read_r2_budget",None)
                    if r2 is not None:
                        from .read_resources import BoundedBytes
                        packed=BoundedBytes(wire["raw_limit"])
                    else:packed=bytearray()
                    for piece in response.iter_raw():
                        raw_count=min(len(packed)+len(piece),wire["raw_limit"])
                        decode_checkpoint()
                        if len(packed)+len(piece)>wire["raw_limit"]:
                            raise SourceError("response_too_large")
                        if not wire["response"] and len(packed)+len(piece)>limit:
                            # Identity has no separate expansion stage. Stop
                            # before retaining bytes beyond the decoded entity
                            # bound, retaining the existing Host charge up to
                            # the authorized limit on a failed response.
                            self._account_dispatch_bytes(reservation,limit)
                            consumed=limit
                            raise SourceError("response_too_large")
                        if r2 is not None:r2.observe_returned(piece,"HTTP transport raw chunk")
                        packed.extend(piece)
                    if r2 is not None:
                        r2.checkpoint()
                    packed_body=packed.finish() if r2 is not None else bytes(packed)
                    stream=[decode(packed_body,wire["response"],limit,wire["ratio"],
                                   budget=self._read_decode_budget,checkpoint=decode_checkpoint,
                                   stage_limits=r2.policy["step_limits"][scope[9]]["decode_intermediate_bytes"] if r2 is not None else None)]
                def accounted():
                    nonlocal consumed
                    for chunk in stream:
                        if cancel is not None and cancel.is_set():
                            raise SourceError("cancelled")
                        if deadline_expired.is_set() or self._monotonic()>=deadline:raise SourceError("deadline_exceeded")
                        charged = min(len(chunk), limit - consumed)
                        if charged:
                            self._account_dispatch_bytes(reservation, charged)
                            consumed += charged
                        if charged < len(chunk):
                            raise SourceError("response_too_large")
                        r2=getattr(self,"_read_r2_budget",None)
                        if r2 is not None:r2.observe_returned(chunk,"HTTP response or decoder chunk")
                        chunks.append(chunk)
                        yield chunk
                if stream_sink:
                    from .read_payload import records,stream_parts
                    decoder,maximum,output=stream_sink[:3]
                    fmt=decoder["format"]
                    if fmt=="multipart":
                        on_part=stream_sink[3] if len(stream_sink)>3 else None
                        protocol=stream_sink[4] if len(stream_sink)>4 else None
                        if on_part is not None or (protocol and protocol.get("kind")=="odata-batch"):
                            from email.message import Message
                            values=response.headers.get_list("content-type")
                            if len(values)!=1:
                                raise SourceError("unsupported_content_type")
                            message=Message();message["Content-Type"]=values[0]
                            params=message.get_params()
                            boundaries=[value for name,value in params[1:] if name=="boundary"]
                            if (message.get_content_type()!="multipart/mixed"
                                    or boundaries!=[decoder["options"]["boundary"]]):
                                raise SourceError("unsupported_content_type")
                            if protocol and protocol.get("kind")=="odata-batch":
                                if response.headers.get_list("odata-version")!=["4.01"]:
                                    raise SourceError("unsupported_content_type")
                        output.append(stream_parts(accounted(),decoder["options"],maximum,on_part=on_part,protocol=protocol))
                    else:
                        rows=[]
                        for item in records(fmt,accounted(),limit,decoder["options"].get("subscription",False),decoder["options"].get("resume_after"),decoder["options"].get("sse_mode")):
                            if len(rows)>=maximum:
                                raise SourceError("record_limit")
                            rows.append(item)
                        output.append(rows)
                else:
                    for _ in accounted():
                        pass
                if cancel is not None and cancel.is_set():
                    raise SourceError("cancelled")
                if deadline_expired.is_set() or self._monotonic()>=deadline:raise SourceError("deadline_exceeded")
                r2=getattr(self,"_read_r2_budget",None)
                body=r2.join_bytes(chunks) if r2 is not None else b"".join(chunks)
                if (no_body or no_content_notification) and body:raise SourceError("unexpected_body")
                empty_sequence = stream_sink and stream_sink[0]["format"] == "cbor-seq"
                if not body and not handshake and not transition and not no_body and not empty_sequence and not no_content_notification:
                    raise SourceError("empty_response")
                ctype=("" if no_content_notification else
                       response.headers.get("content-type","").split(";",1)[0].strip().lower())
                if not transition and not no_body and not no_content_notification and not (handshake and not body) and (not ctype or not accepts_media(accept,response.headers.get("content-type",""))):raise SourceError("unsupported_content_type")
                now=self._clock().isoformat()
                commitment=sha256()
                if options.get("sensitive"):commitment.update(os.urandom(32))
                commitment.update(body)
                result=FetchResult(url,str(response.url),response.status_code,ctype,response.headers.get("content-encoding"),
                    body,commitment.hexdigest(),
                    now,"live",len(body),round((self._monotonic()-started)*1000,3),
                    served_at=now,cache_origin="network",ttl_seconds=0,redirect_chain=tuple(chain),
                    network_attempts=1,total_response_body_bytes=consumed,method=method,operation=operation,
                    request_sha256=identity,response_charset=options.get("charset") if extended else None)
                if grant:
                    outcome = "response"
                    return result, response.headers
                self.evidence.save(result);outcome="response";return result
        except SourceError as exc:
            exc.network_attempts=1;exc.response_body_bytes=consumed
            raise
        except httpx.TimeoutException as exc:
            failure = SourceError("timeout",network_attempts=1,response_body_bytes=consumed)
            failure.diagnostic = {"transport_kind": _classified_transport_error(exc)}
            raise failure from None
        except httpx.TransportError as exc:
            code="transport_error"
            if extended:
                cause=exc
                for _ in range(8):
                    if isinstance(cause,ssl.SSLError):
                        code="tls_error"
                        break
                    if isinstance(cause,socket.gaierror):
                        code="dns_error"
                        break
                    if isinstance(cause,httpx.ProtocolError):
                        code="protocol_error"
                        break
                    cause=cause.__cause__
                    if cause is None:
                        break
            failure = SourceError(code,network_attempts=1,response_body_bytes=consumed)
            failure.diagnostic = {"transport_kind": _classified_transport_error(exc)}
            raise failure from None
        except OSError as exc:raise SourceError("evidence_write_failed",type(exc).__name__,network_attempts=1,response_body_bytes=consumed) from exc
        finally:
            if grant:
                evidence={}
                if extended:
                    evidence["raw_bytes"]=max(raw_count,request.extensions.get("encoded_count",0)) if wire else consumed
                try:
                    self.budget_authority.settle_dispatch(reservation, response_bytes=consumed,
                        outcome=outcome, response_sha256=result.sha256 if outcome == "response" else None,**evidence)
                finally:
                    if run_budget is not None:
                        run_budget.charge("raw",evidence["raw_bytes"])
                        run_budget.charge("response_bytes",consumed)
            else:
                self._settle_dispatch(reservation,response_bytes=consumed,outcome=outcome)
