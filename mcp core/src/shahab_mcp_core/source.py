from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import ipaddress
import json
import os
import socket
import ssl
from pathlib import Path
from threading import RLock
from uuid import uuid4
from time import monotonic
from urllib.parse import urljoin, urlsplit
from collections import OrderedDict
from typing import Callable
import httpx
from .profile import LoadedProfile, LoadedSiteProfile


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


class _UnsafeDestinationError(RuntimeError):
    """Raised before dialing when DNS yields a non-public address."""


_UNSAFE_DESTINATION_MARKER = "shahab_unsafe_destination:"


class _PublicAddressBackend:
    """Resolve once, reject non-public answers, then dial the chosen IP literal.

    HTTPX/httpcore retain the original request authority for Host and TLS SNI;
    the TCP socket is opened to the validated literal so a second DNS lookup
    cannot rebind the destination between validation and connect.
    """

    def __init__(self, delegate, *, resolver=None):
        self._delegate = delegate
        self._resolver = resolver or socket.getaddrinfo

    @staticmethod
    def _is_public(value: str) -> bool:
        try:
            address = ipaddress.ip_address(value.split("%", 1)[0])
        except ValueError:
            return False
        if address.version == 6 and address.ipv4_mapped is not None:
            address = address.ipv4_mapped
        return (address.is_global and not (address.is_private or address.is_loopback
                or address.is_link_local or address.is_multicast or address.is_reserved
                or address.is_unspecified))

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        try:
            answers = self._resolver(host, port, type=socket.SOCK_STREAM)
        except OSError:
            raise
        addresses = list(dict.fromkeys(row[4][0] for row in answers))
        if not addresses or any(not self._is_public(value) for value in addresses):
            import httpcore
            raise httpcore.ConnectError(_UNSAFE_DESTINATION_MARKER + "destination_resolves_to_non_public_address") from _UnsafeDestinationError(host)
        literal = addresses[0]
        stream = self._delegate.connect_tcp(literal, port, timeout=timeout,
            local_address=local_address, socket_options=socket_options)
        peer = stream.get_extra_info("server_addr")
        if not peer or not self._is_public(peer[0]) or ipaddress.ip_address(peer[0].split("%", 1)[0]) != ipaddress.ip_address(literal.split("%", 1)[0]):
            stream.close()
            import httpcore
            raise httpcore.ConnectError(_UNSAFE_DESTINATION_MARKER + "connected_peer_did_not_match_pinned_address") from _UnsafeDestinationError(host)
        return stream


class _PublicHTTPSHTTPTransport(httpx.HTTPTransport):
    """Default direct transport with DNS-rebinding-resistant address pinning."""

    def __init__(self):
        super().__init__(verify=True, trust_env=False, retries=0)
        pool = getattr(self, "_pool", None)
        backend = getattr(pool, "_network_backend", None)
        if pool is None or backend is None:
            raise RuntimeError("secure_network_backend_unavailable")
        # httpcore 1.0.x is pinned by requirements.lock. TLS, pooling and
        # certificate validation remain owned by the locked HTTPX transport.
        pool._network_backend = _PublicAddressBackend(backend)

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
        observation = {**result.source_ref(), "content_encoding": result.content_encoding}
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
    """GET-only HTTPS client with exact host allowlists, bounded retries/cache and response evidence."""
    def __init__(self, profile: LoadedProfile | LoadedSiteProfile, *, transport: httpx.BaseTransport | None = None,
                 clock=None, monotonic_clock=None):
        self.profile = profile
        self.allowed_hosts = frozenset(profile.profile.official_domains)
        self._transport = transport
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._monotonic = monotonic_clock or monotonic
        self._client: httpx.Client | None = None
        self._cache: OrderedDict[tuple[str, str, str], tuple[float, FetchResult]] = OrderedDict()
        self._cache_lock = RLock()
        self._capacity = 128
        self.evidence = EvidenceRecorder(profile)

    def validate_url(self, url: str) -> None:
        try: parsed = urlsplit(url)
        except ValueError as exc: raise SourceError("blocked", "invalid URL") from exc
        if (parsed.scheme != "https" or parsed.hostname not in self.allowed_hosts or parsed.username or parsed.password
                or parsed.port not in (None, 443) or parsed.fragment):
            raise SourceError("blocked", "URL is outside the public HTTPS allowlist")

    def _http(self) -> httpx.Client:
        if self._client is None:
            cfg = self.profile.profile.runtime
            transport = self._transport if self._transport is not None else _PublicHTTPSHTTPTransport()
            self._client = httpx.Client(verify=True, follow_redirects=False,
                timeout=httpx.Timeout(cfg.timeout_seconds, connect=cfg.connect_timeout_seconds),
                headers={"User-Agent": "Shahab-MCP-Core/0.2.0 (public-read-only)",
                         "Accept": "text/html,application/xhtml+xml,application/xml,text/xml,application/json,application/ld+json,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv,text/plain"},
                limits=httpx.Limits(max_connections=6, max_keepalive_connections=3), transport=transport)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def _cache_key(self, url: str, accept: str) -> tuple[str, str, str]:
        return getattr(self.profile.profile, 'site_id', getattr(self.profile.profile, 'bank_id', 'legacy')), url, accept.strip().lower()

    def _replay(self, url: str, *, accept: str, max_bytes: int) -> FetchResult:
        configured = self.profile.profile.runtime.replay_directory
        if not configured: raise SourceError("replay_not_configured")
        root = self.profile.resolve_project_path(configured)
        matches=[]
        for meta_path in root.glob("*.json"):
            try:
                meta=json.loads(meta_path.read_text(encoding="utf-8"))
                observations=meta.get("observations") or [meta]
                for observation in observations:
                    if observation.get("requested_url")==url or observation.get("url")==url or observation.get("final_url")==url:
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
        final=meta.get("url", meta.get("final_url", url)); self.validate_url(final)
        ctype=meta.get("content_type", "").split(";",1)[0].strip().lower()
        accepted={x.split(";",1)[0].strip().lower() for x in accept.split(",")}
        if ctype and "*/*" not in accepted and ctype not in accepted: raise SourceError("unsupported_content_type")
        if meta.get("status_code") != 200 or not body: raise SourceError("replay_not_successful")
        return FetchResult(url, final, 200, ctype, meta.get("content_encoding"), body, digest,
                           observed or meta.get("observed_at", ""), "offline", len(body), 0.0,
                           served_at=self._clock().isoformat(),cache_origin="replay")

    def fetch(self, url: str, *, accept: str = "text/html,application/xhtml+xml,application/xml,text/xml,application/json,application/ld+json,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv,text/plain",
              ttl_seconds: int | None = None, max_bytes: int | None = None, force_refresh: bool = False,
              redirect_authorizer: Callable[[str, str, int, str], bool] | None = None) -> FetchResult:
        self.validate_url(url)
        cfg=self.profile.profile.runtime
        ttl=cfg.cache_ttl_seconds if ttl_seconds is None else max(0, ttl_seconds)
        limit=cfg.max_response_bytes if max_bytes is None else min(max_bytes, cfg.max_response_bytes)
        if cfg.replay_directory: return self._replay(url, accept=accept, max_bytes=limit)
        key=self._cache_key(url, accept); now=self._monotonic()
        with self._cache_lock:
            if force_refresh: self._cache.pop(key, None)
            cached=self._cache.get(key)
            if cached and cached[0] > now:
                self._cache.move_to_end(key)
                old=cached[1]
                if len(old.body)>limit: raise SourceError("response_too_large")
                return FetchResult(old.requested_url, old.final_url, old.status_code, old.content_type,
                                   old.content_encoding, old.body, old.sha256, old.observed_at, "cached",
                                   old.response_bytes, 0.0, served_at=self._clock().isoformat(),
                                   cache_origin="memory",ttl_seconds=ttl,ttl_remaining_seconds=max(0.0,cached[0]-now))
            if cached: self._cache.pop(key, None)
        started=self._monotonic(); current=url; redirects=0; retried=False
        deadline=started+cfg.timeout_seconds
        redirect_chain=[];visited={url};attempts=0;total_response_bytes=0
        try:
            client=self._http()
            while True:
                remaining=deadline-self._monotonic()
                if remaining<=0:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                self.validate_url(current)
                attempts+=1
                request_timeout=httpx.Timeout(remaining,connect=min(cfg.connect_timeout_seconds,remaining))
                with client.stream("GET", current, headers={"Accept": accept},timeout=request_timeout) as response:
                    if response.status_code in (301,302,303,307,308):
                        location=response.headers.get("location")
                        if not location:
                            redirect_chain.append({"from_url":current,"status_code":response.status_code,
                                "location":None,"decision":"denied","reason":"redirect_invalid"})
                            raise SourceError("redirect_invalid",redirect_chain=redirect_chain)
                        try:target=urljoin(current, location)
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
                            total_response_bytes+=len(chunk)
                            if total_response_bytes>limit:raise SourceError("response_too_large",redirect_chain=redirect_chain)
                            if self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        current=target;visited.add(target);redirects+=1;continue
                    if response.status_code in (502,503,504) and not retried:
                        for chunk in response.iter_bytes(64*1024):
                            total_response_bytes+=len(chunk)
                            if total_response_bytes>limit:raise SourceError("response_too_large",redirect_chain=redirect_chain)
                            if self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        retried=True; continue
                    if response.status_code != 200:
                        raise SourceError("http_error", f"HTTP {response.status_code}", status_code=response.status_code)
                    chunks=[]; size=0
                    for chunk in response.iter_bytes(64*1024):
                        size+=len(chunk)
                        total_response_bytes+=len(chunk)
                        if total_response_bytes>limit: raise SourceError("response_too_large",redirect_chain=redirect_chain)
                        if self._monotonic()>=deadline:raise SourceError("deadline_exceeded",redirect_chain=redirect_chain)
                        chunks.append(chunk)
                    body=b"".join(chunks)
                    if not body: raise SourceError("empty_response")
                    ctype=response.headers.get("content-type", "").split(";",1)[0].strip().lower()
                    accepted={value.split(";",1)[0].strip().lower() for value in accept.split(",")}
                    if not ctype or ("*/*" not in accepted and ctype not in accepted):
                        raise SourceError("unsupported_content_type")
                    result=FetchResult(url, str(response.url), response.status_code, ctype,
                        response.headers.get("content-encoding"), body, sha256(body).hexdigest(),
                        self._clock().isoformat(), "live", len(body), round((self._monotonic()-started)*1000,3),
                        served_at=self._clock().isoformat(),cache_origin="network",ttl_seconds=ttl,
                        redirect_chain=tuple(redirect_chain),network_attempts=attempts,
                        total_response_body_bytes=total_response_bytes)
                    self.evidence.save(result)
                    if ttl:
                        with self._cache_lock:
                            self._cache[key]=(self._monotonic()+ttl,result); self._cache.move_to_end(key)
                            while len(self._cache)>self._capacity: self._cache.popitem(last=False)
                    return result
        except SourceError as exc:
            exc.network_attempts=attempts;exc.response_body_bytes=total_response_bytes
            raise
        except httpx.TimeoutException as exc: raise SourceError("timeout") from exc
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
        except httpx.TransportError as exc: raise SourceError("transport_error", type(exc).__name__) from exc
        except OSError as exc: raise SourceError("evidence_write_failed", type(exc).__name__) from exc
