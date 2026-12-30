"""Isolated Chromium rendering; all public resource bytes arrive through a trusted loader.

The browser is deliberately offline. It never continues a paused request and
does not receive credentials or cookies. A caller must authorize and account
for each selected public HTTPS retrieval separately; this module grants none.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import socketserver
import subprocess
import tempfile
import threading
import time
import urllib.request
from dataclasses import dataclass
from contextlib import contextmanager
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

from .source import SourceClient, SourceError


@dataclass(frozen=True)
class RenderResource:
    status: int
    body: bytes
    headers: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class RenderedView:
    url: str
    text: str
    links: tuple[dict, ...]
    denied_count: int
    complete: bool
    denied_public: tuple[dict, ...] = ()
    diagnostics_truncated: bool = False


# Exact reviewed public resource contract: no wildcard host/path, no arbitrary
# queries. The optional epoch-millisecond recipe is explicitly authorized by
# the owner for a specific public operation and bounded by the scope lifetime.
def approved_browser_url(url: str, rules: list[dict], root: str, domains: set[str],
                         approved: float, expires: float) -> bool:
    from .discovery import _safe_observation
    try:
        if _safe_observation(url, root, domains) != (url, True):
            return False
        parsed = urlsplit(url)
        for rule in rules:
            if rule["query"] == "exact" and url == rule["url"]:
                return True
            if rule["query"] == "epoch_millis":
                if parsed._replace(query="").geturl() != rule["url"] or not re.fullmatch(r"[0-9]{13}", parsed.query):
                    continue
                stamp = int(parsed.query) / 1000
                if approved <= stamp <= expires:
                    return True
        return False
    except (ValueError, TypeError, KeyError, SourceError):
        return False


def validate_browser_policy(policy, root: str, domains: set[str]):
    if policy is None:
        return None
    from datetime import datetime
    from .discovery import _safe_observation
    fields = {"engine", "executable", "sha256", "resources", "approved_at", "expires_at"}
    if not isinstance(policy, dict) or not fields <= set(policy) <= fields | {"observed_static", "cors_rules"}:
        raise ValueError("invalid_browser_policy")
    if policy["engine"] != "chromium_cdp_mediated" or not isinstance(policy["executable"], str):
        raise ValueError("invalid_browser_engine")
    if not Path(policy["executable"]).is_absolute() or not re.fullmatch(r"[0-9a-f]{64}", policy["sha256"]):
        raise ValueError("invalid_browser_binary_pin")
    approved, expires = (datetime.fromisoformat(policy[k]) for k in ("approved_at", "expires_at"))
    if approved.tzinfo is None or expires.tzinfo is None or expires <= approved:
        raise ValueError("invalid_browser_scope_lifetime")
    static = policy.get("observed_static")
    if static is not None:
        if not isinstance(static,dict) or set(static)!={"origins"} or not isinstance(static["origins"],list) or not static["origins"]:
            raise ValueError("invalid_observed_static_policy")
        seen_origins=set()
        for value in static["origins"]:
            if not isinstance(value,str) or value in seen_origins:
                raise ValueError("invalid_static_origin")
            parsed=urlsplit(value)
            if (parsed.scheme!="https" or parsed.hostname not in domains or parsed.netloc!=parsed.hostname
                    or parsed.path or parsed.query or parsed.fragment):
                raise ValueError("invalid_static_origin")
            seen_origins.add(value)
    rules = policy["resources"]
    if not isinstance(rules, list) or not rules:
        raise ValueError("browser_resources_required")
    seen = set()
    for row in rules:
        if not isinstance(row, dict) or set(row) != {"url", "query"} or row["query"] not in ("exact", "epoch_millis"):
            raise ValueError("invalid_browser_resource_rule")
        u = row["url"]
        if not isinstance(u, str) or _safe_observation(u, root, domains) != (u, True):
            raise ValueError("browser_resource_outside_scope")
        if row["query"] == "epoch_millis" and urlsplit(u).query:
            raise ValueError("invalid_browser_query_recipe")
        key = (u, row["query"])
        if key in seen:
            raise ValueError("duplicate_browser_resource")
        seen.add(key)
    cors_rules = policy.get("cors_rules", [])
    if not isinstance(cors_rules, list):
        raise ValueError("invalid_browser_cors_policy")
    seen_cors = set()
    for rule in cors_rules:
        rule_fields={"url","query","origin","header_names","get_headers"}
        if not isinstance(rule, dict) or set(rule) not in (rule_fields,rule_fields|{"public_client"}):
            raise ValueError("invalid_browser_cors_rule")
        key = (rule["url"], rule["query"])
        if key not in seen or key in seen_cors:
            raise ValueError("cors_requires_exact_get_rule")
        seen_cors.add(key)
        o = urlsplit(rule["origin"])
        target = urlsplit(rule["url"])
        if (o.scheme != "https" or o.hostname not in domains or o.netloc != o.hostname
                or o.path or o.query or o.fragment or o.hostname == target.hostname):
            raise ValueError("invalid_cors_origin")
        names = rule["header_names"]
        if (not isinstance(names, list) or any(not isinstance(n,str) or not _cors_header_name(n) for n in names)
                or names != sorted(set(names))):
            raise ValueError("invalid_cors_header_names")
        values = rule["get_headers"]
        public = rule.get("public_client")
        derived = set()
        if public is not None:
            from .browser_dependencies import PROHIBITED
            if not isinstance(public,dict) or set(public)!={"source_url","fields"} or values is None:
                raise ValueError("invalid_public_client_rule")
            source=public["source_url"]
            if not isinstance(source,str) or (source,"exact") not in seen:
                raise ValueError("public_client_source_not_exact")
            parsed=urlsplit(source)
            if (parsed.scheme!="https" or parsed.netloc!=o.netloc or parsed.query or parsed.fragment
                    or not parsed.path.lower().endswith(".json")
                    or set(parsed.path.lower().split("/")) & PROHIBITED
                    or _safe_observation(source,root,domains)!=(source,True)):
                raise ValueError("public_client_source_not_public_config")
            mapping=public["fields"]
            if not isinstance(mapping,dict) or not mapping:
                raise ValueError("invalid_public_client_fields")
            for name,path in mapping.items():
                if (not isinstance(name,str) or not _public_client_header(name) or not isinstance(path,list) or not path
                        or any(not isinstance(part,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",part)
                               or _credential_name(part) for part in path)
                        or _identifier_name(path[-1]) not in _PUBLIC_IDENTIFIER_FIELDS):
                    raise ValueError("invalid_public_client_field")
            derived=set(mapping)
        # Null means preflight only. Non-empty credential literals are never
        # signed or sent; even empty credential names are not literal grants.
        if values is not None and (not isinstance(values,dict) or set(values) & derived
                or (set(values)|derived) != set(names)
                or any(_credential_name(n) or not isinstance(v,str) or "\r" in v or "\n" in v
                       for n,v in values.items())):
            raise ValueError("invalid_cors_get_headers")
    return policy


def _credential_name(name: str) -> bool:
    compact=re.sub(r"[^a-z0-9]","",name.lower())
    return compact in {"auth","xauth","jwt","xjwt","session","xsession","sid","xsid"} or any(
        x in compact for x in ("authorization","authentication","cookie","apikey","accesskey","privatekey",
                               "token","password","secret","csrf","sessionid","credential","signature"))


_PUBLIC_IDENTIFIER_FIELDS={"projectid","tenantid","clientid","applicationid","appid","siteid",
                           "publicclientid","publicprojectid","publicappid","publictenantid"}
_PUBLIC_IDENTIFIER_HEADERS={"apikey","xapikey","projectid","xprojectid","tenantid","xtenantid",
                            "clientid","xclientid","applicationid","xapplicationid","appid","xappid","siteid","xsiteid"}


def _identifier_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]","",value.lower())


def _public_client_header(name: str) -> bool:
    return _cors_header_name(name) and _identifier_name(name) in _PUBLIC_IDENTIFIER_HEADERS


def _public_client_values(rule, body):
    """Resolve only explicitly reviewed public identifier fields; no secret extraction."""
    if body is None or not isinstance(body,bytes):
        return None
    def unique(pairs):
        out={}
        for key,value in pairs:
            if key in out:raise ValueError("duplicate_public_config_key")
            out[key]=value
        return out
    try:
        doc=json.loads(body.decode("utf-8-sig"),object_pairs_hook=unique)
        result={}
        for name,path in rule["public_client"]["fields"].items():
            if not _public_client_header(name) or _identifier_name(path[-1]) not in _PUBLIC_IDENTIFIER_FIELDS:
                return None
            value=doc
            for part in path:
                if not isinstance(value,dict) or _credential_name(part):return None
                value=value[part]
            if type(value) not in (str,int) or not re.fullmatch(r"[A-Za-z0-9_-]+",str(value)):
                return None
            result[name]=str(value)
        return result
    except (ValueError,TypeError,KeyError,UnicodeError):
        return None


def _has_credential_values(headers, approved_public_names=()) -> bool:
    """A credential-name placeholder with no value grants no authentication.
    Never forward it; only exact public-client values independently derived
    from a signed public source can be excluded from the credential block.
    """
    return any(_credential_name(str(name)) and str(name) not in approved_public_names and bool(str(value).strip())
               for name,value in headers.items())


def _cors_header_name(name: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9!#$%&'*+.^_`|~-]+",name)) and not (
        name.startswith(("sec-","proxy-","access-control-")) or name in {
            "origin","host","connection","content-length","transfer-encoding","referer","user-agent","accept-encoding",
            "te","trailer","upgrade","keep-alive","expect","via","forwarded"})


def cors_rule(policy, url, root, domains):
    if not policy_allows(policy,url,root,domains):
        return None
    from datetime import datetime
    a,e=(datetime.fromisoformat(policy[k]).timestamp() for k in ("approved_at","expires_at"))
    for rule in policy.get("cors_rules",[]):
        if approved_browser_url(url,[{"url":rule["url"],"query":rule["query"]}],root,set(domains),a,e):
            return rule
    return None


def cors_binding(policy, url, method, headers, root, domains, public_sources=None):
    rule=cors_rule(policy,url,root,domains)
    if rule is None or headers.get("origin") != rule["origin"]:
        return None
    if method == "OPTIONS":
        names=[n.strip().lower() for n in headers.get("access-control-request-headers","").split(",") if n.strip()]
        if (_has_credential_values(headers) or headers.get("access-control-request-method") != "GET"
                or sorted(set(names)) != rule["header_names"]):
            return None
        return {"method":"OPTIONS","origin":rule["origin"],"header_names":rule["header_names"]}
    if method == "GET" and rule["get_headers"] is not None:
        literal=rule["get_headers"]
        if any(headers.get(n) != v for n,v in literal.items()):
            return None
        binding={"method":"GET","origin":rule["origin"],"headers":literal}
        public=rule.get("public_client")
        approved_names=()
        if public is not None:
            body=(public_sources or {}).get(public["source_url"])
            values=_public_client_values(rule,body)
            if values is None or any(headers.get(n)!=v for n,v in values.items()):
                return None
            approved_names=values.keys()
            # Only URL and source hash cross the worker/Host boundary.
            binding["public_client_source"]={"url":public["source_url"],"sha256":hashlib.sha256(body).hexdigest()}
        if _has_credential_values(headers,approved_names):
            return None
        return binding
    return None


def cors_dispatch_headers(policy,url,method,binding,root,domains,public_source=None):
    """Independent Host/transport check; derive public values, never trust worker literals."""
    rule=cors_rule(policy,url,root,domains)
    if rule is None or not isinstance(binding,dict) or binding.get("method")!=method:
        return None
    if method=="OPTIONS" and binding=={"method":"OPTIONS","origin":rule["origin"],"header_names":rule["header_names"]}:
        out={"Origin":rule["origin"],"Access-Control-Request-Method":"GET"}
        if rule["header_names"]:
            out["Access-Control-Request-Headers"]=", ".join(rule["header_names"])
        return out
    values=rule["get_headers"]
    if method!="GET" or values is None or any(_credential_name(n) for n in values):
        return None
    expected={"method":"GET","origin":rule["origin"],"headers":values}
    public=rule.get("public_client")
    derived={}
    if public is not None:
        if public_source is None or not isinstance(public_source,bytes):
            return None
        derived=_public_client_values(rule,public_source)
        if derived is None:
            return None
        expected["public_client_source"]={"url":public["source_url"],"sha256":hashlib.sha256(public_source).hexdigest()}
    if binding!=expected:
        return None
    return {"Origin":rule["origin"],**values,**derived}


def policy_allows(policy, url, root, domains):
    from datetime import datetime
    if policy is None:
        return False
    try:
        a, e = (datetime.fromisoformat(policy[k]).timestamp() for k in ("approved_at", "expires_at"))
        return a <= time.time() < e and approved_browser_url(url, policy["resources"], root, set(domains), a, e)
    except (KeyError, ValueError, TypeError):
        return False


class _DenyProxy(socketserver.BaseRequestHandler):
    def handle(self):
        # A second, independent safety barrier: the browser's ordinary network
        # stack has nowhere to go. Never retain request headers or bodies.
        self.request.settimeout(1)
        try:
            self.request.recv(4096)
            self.request.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
        except OSError:
            pass


class _Proxy(socketserver.ThreadingTCPServer):
    daemon_threads = True


_SAFE_RESPONSE_HEADERS = {
    "content-type", "content-security-policy", "content-security-policy-report-only",
    "access-control-allow-origin", "access-control-allow-methods",
    "access-control-allow-headers", "access-control-expose-headers", "access-control-max-age",
    "cross-origin-resource-policy", "cross-origin-embedder-policy",
    "cross-origin-opener-policy", "x-content-type-options", "cache-control",
    "vary", "location",
}


def safe_response_headers(headers):
    # Preserve authentic public CORS / security controls, never synthesize a
    # permissive origin or copy authentication state. Body is already decoded.
    result = []
    for name, value in headers:
        if name.lower() in _SAFE_RESPONSE_HEADERS and "\r" not in value and "\n" not in value:
            result.append((name, value))
    return tuple(result)


@contextmanager
def _closing_browser(connection):
    """Gracefully close the isolated browser before Windows removes its temp profile."""
    with connection as ws:
        try:
            yield ws
        finally:
            try:
                # Local CDP only, not a network dispatch; never wait on an
                # unrelated Fetch response or retry a bank request at teardown.
                ws.send(json.dumps({"id": 0, "method": "Browser.close", "params": {}}))
            except Exception:
                # Outer process cleanup is the fallback; do not mask the
                # original rendering error if the CDP connection is gone.
                pass


def render_public_page(url: str, policy: dict, *, root: str, domains: set[str],
                       deadline: float, max_bytes: int,
                       loader: Callable[[str, str], RenderResource]) -> RenderedView:
    """Render a single selected public page, never navigate or click links."""
    from importlib.metadata import version
    if version("websockets") != "17.2":
        raise SourceError("browser_driver_identity_mismatch")
    from websockets.sync.client import connect
    from .discovery import _safe_observation, _sensitive
    from .browser_dependencies import static_edges, PROHIBITED, origin
    from urllib.parse import unquote

    if not policy_allows(policy, url, root, domains):
        raise SourceError("browser_page_not_authorized")
    exe = Path(policy["executable"])
    if not exe.is_file() or exe.is_symlink() or exe.resolve() != exe:
        raise SourceError("browser_executable_unavailable")
    with exe.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != policy["sha256"]:
            raise SourceError("browser_binary_identity_mismatch")
    if time.monotonic() >= deadline or type(max_bytes) is not int or max_bytes <= 0:
        raise SourceError("browser_budget_denied")

    with _Proxy(("127.0.0.1", 0), _DenyProxy) as proxy, tempfile.TemporaryDirectory(prefix="shahab-browser-") as temp:
        thread = threading.Thread(target=proxy.serve_forever, daemon=True)
        thread.start()
        process = None
        try:
            process = subprocess.Popen([
                str(exe), "--headless=new", "--disable-background-networking", "--disable-component-update",
                "--disable-sync", "--disable-extensions", "--no-first-run", "--no-default-browser-check",
                "--disable-quic", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost",
                f"--proxy-server=http://127.0.0.1:{proxy.server_address[1]}",
                "--proxy-bypass-list=<-loopback>", "--remote-debugging-port=0",
                "--remote-debugging-address=127.0.0.1", f"--user-data-dir={temp}", "about:blank",
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}))
            port_file = Path(temp) / "DevToolsActivePort"
            def remaining():
                left = deadline - time.monotonic()
                if left <= 0:
                    raise SourceError("browser_deadline_exceeded")
                return left
            while not port_file.exists():
                if process.poll() is not None:
                    raise SourceError("browser_launch_failed")
                remaining()
                time.sleep(min(.05, remaining()))
            port = int(port_file.read_text().splitlines()[0])
            if not 0 < port <= 65535:
                raise SourceError("browser_devtools_unavailable")
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/json/list", timeout=remaining()) as stream:
                tabs = json.load(stream)
            wsurl = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page")
            u = urlsplit(wsurl)
            if u.scheme != "ws" or u.hostname != "127.0.0.1" or u.port != port:
                raise SourceError("browser_devtools_untrusted")
            with _closing_browser(connect(wsurl, open_timeout=remaining(), close_timeout=1,
                         proxy=None, max_size=max_bytes * 6 + 65536)) as ws:
                seq = 0
                replies = {}
                denied = 0
                failed_requests = set()
                allowed_document_targets = {url}
                document_final = None
                events = []
                errors = []
                observed_static = {}
                public_sources = {}
                public_source_urls={r["public_client"]["source_url"] for r in policy.get("cors_rules",[]) if r.get("public_client")}
                denied_public = {}
                diagnostic_bytes = 0
                diagnostics_truncated = False
                def record_denial(exact, kind, reason):
                    nonlocal diagnostic_bytes, diagnostics_truncated
                    try:
                        p = urlsplit(exact)
                        clean = p._replace(query="",fragment="").geturl()
                        # Only same-domain public path metadata; never values, credentials or headers.
                        parts=set(unquote(p.path).lower().split("/"))
                        if (_safe_observation(clean,root,domains)==(clean,True) and not parts & (PROHIBITED-{"api","graphql","rpc"})
                                and not any(_sensitive(part) for part in parts)):
                            k=(clean,kind,reason)
                            if k not in denied_public:
                                size=len(json.dumps(k,ensure_ascii=True).encode())+128
                                if diagnostic_bytes+size>max_bytes:
                                    diagnostics_truncated=True
                                    return
                                diagnostic_bytes+=size
                            denied_public[k]=denied_public.get(k,0)+1
                    except (ValueError,TypeError):
                        pass
                # CDP responses to Fetch decisions are asynchronous. Waiting for
                # each one recursively makes unrelated canceled requests abort
                # an outer RPC and can re-fail an already fulfilled request.
                pending_interceptions = {}
                seen_request_ids = set()
                def send(method, params=None):
                    nonlocal seq
                    remaining()
                    seq += 1
                    ws.send(json.dumps({"id": seq, "method": method, "params": params or {}}))
                    return seq
                def intercept(method, params, exact, kind, http_method=None):
                    ident = send(method, params)
                    pending_interceptions[ident] = (method, exact, kind, http_method)
                def pump():
                    nonlocal denied, document_final
                    message = json.loads(ws.recv(timeout=remaining()))
                    if "id" in message:
                        ident = message["id"]
                        if ident not in pending_interceptions:
                            replies[ident] = message
                            return
                        method, exact, kind, http_method = pending_interceptions.pop(ident)
                        if "error" in message:
                            error = message["error"]
                            # Chrome cancels obsolete subresource interceptions
                            # (e.g. history changes or a canceled preload). It
                            # is already terminal: never retry, never continue
                            # it, and never suppress any unrelated CDP failure.
                            if (kind != "Document" and error.get("code") == -32602
                                    and error.get("message") in ("Invalid InterceptionId.", "Invalid InterceptionId")):
                                if method == "Fetch.fulfillRequest":
                                    # A canceled CORS preflight cannot poison its separate GET.
                                    denied += 1
                                    failed_requests.add((http_method, exact))
                                record_denial(exact, kind, "browser_request_cancelled")
                                return
                            raise SourceError("browser_protocol_error")
                        return
                    event = message.get("method")
                    if event == "Fetch.requestPaused":
                        request = message["params"]
                        req = request["request"]
                        rid = request["requestId"]
                        if rid in seen_request_ids:
                            return
                        seen_request_ids.add(rid)
                        exact = req.get("url", "")
                        request_headers = {str(k).lower():str(v) for k,v in req.get("headers", {}).items()}
                        document = request.get("resourceType") == "Document"
                        # Only exact, or independently observed typed static
                        # edges from a settled page resource. Never authorize XHR by a static edge.
                        kind = request.get("resourceType", "Other")
                        exact_allowed = policy_allows(policy, exact, root, domains)
                        static_allowed = kind in observed_static.get(exact,set()) and not document
                        method = req.get("method")
                        binding = cors_binding(policy,exact,method,request_headers,root,domains,public_sources)
                        rule = cors_rule(policy,exact,root,domains)
                        approved_public_names=(rule["public_client"]["fields"] if binding and "public_client_source" in binding else ())
                        reason = ("credential_header" if _has_credential_values(request_headers,approved_public_names) else
                                  "cors_preflight_not_authorized" if method=="OPTIONS" and (document or binding is None or req.get("hasPostData")) else
                                  "method_not_get" if method not in ("GET","OPTIONS") or req.get("hasPostData") else
                                  "cors_get_not_authorized" if method=="GET" and rule is not None and binding is None else
                                  "document_navigation" if document and exact not in allowed_document_targets else
                                  "failed_no_replay" if (method, exact) in failed_requests else
                                  "not_authorized_resource" if not (exact_allowed or static_allowed) else None)
                        if reason is not None:
                            denied += 1
                            record_denial(exact,kind,reason)
                            intercept("Fetch.failRequest", {"requestId": rid, "errorReason": "BlockedByClient"}, exact, kind, method)
                            return
                        if document:
                            allowed_document_targets.discard(exact)
                        try:
                            resource = (loader(exact, kind, binding) if binding is not None else loader(exact,kind))
                            if not isinstance(resource, RenderResource) or len(resource.body) > max_bytes:
                                raise SourceError("browser_response_invalid")
                            # Redirects are supplied only if the caller
                            # has an authentic, accounted redirect hop.
                            if resource.status in (301, 302, 303, 307, 308):
                                location = next((v for k, v in resource.headers if k.lower() == "location"), None)
                                if not location or not policy_allows(policy, location, root, domains):
                                    raise SourceError("browser_redirect_not_authorized")
                                if document:
                                    allowed_document_targets.add(location)
                            if 200 <= resource.status < 300:
                                content_type=next((v for k,v in resource.headers if k.lower()=="content-type"),"")
                                if document: document_final=exact
                                mime=content_type.split(";",1)[0].strip().lower()
                                html_mime=mime in ("text/html","application/xhtml+xml")
                                if method=="GET" and resource.status==200 and exact in public_source_urls and (
                                        mime=="application/json" or mime.endswith("+json")):
                                    public_sources[exact]=resource.body
                                edges=static_edges(resource.body,content_type,exact,policy,domains) if method=="GET" and (document or not html_mime) else {}
                                for target,kinds in edges.items():
                                    observed_static.setdefault(target,set()).update(kinds)
                            intercept("Fetch.fulfillRequest", {"requestId": rid, "responseCode": resource.status,
                                "responseHeaders": [{"name": k, "value": v} for k, v in safe_response_headers(resource.headers)],
                                "body": base64.b64encode(resource.body).decode("ascii")}, exact, kind, method)
                        except SourceError as error:
                            denied += 1
                            errors.append(error.code)
                            failed_requests.add((method, exact))
                            intercept("Fetch.failRequest", {"requestId": rid, "errorReason": "BlockedByClient"}, exact, kind, method)
                    elif event == "Fetch.authRequired":
                        denied += 1
                        intercept("Fetch.continueWithAuth", {"requestId":message["params"]["requestId"],
                                                       "authChallengeResponse":{"response":"CancelAuth"}}, message["params"].get("request",{}).get("url",""), message["params"].get("resourceType","Other"))
                    elif event == "Page.lifecycleEvent":
                        events.append((message["params"].get("loaderId"), message["params"].get("name")))
                def rpc(method, params=None):
                    ident = send(method, params)
                    while ident not in replies:
                        pump()
                    response = replies.pop(ident)
                    if "error" in response:
                        raise SourceError("browser_protocol_error")
                    return response.get("result", {})
                def drain_interceptions():
                    while pending_interceptions:
                        pump()
                rpc("Page.enable")
                rpc("Runtime.enable")
                rpc("Network.enable")
                rpc("Network.setBypassServiceWorker", {"bypass": True})
                rpc("Network.setCacheDisabled", {"cacheDisabled": True})
                rpc("Network.emulateNetworkConditions", {"offline": True, "latency": 0,
                    "downloadThroughput": 0, "uploadThroughput": 0})
                rpc("Page.setLifecycleEventsEnabled", {"enabled": True})
                rpc("Fetch.enable", {"patterns": [{"urlPattern":"*", "requestStage":"Request"}],
                                     "handleAuthRequests": True})
                nav = rpc("Page.navigate", {"url": url})
                if nav.get("errorText"):
                    raise SourceError("browser_navigation_failed")
                # Protocol's lifecycle networkIdle is the completion signal;
                # no fixed tool-specific sleep/attempt count. All waiting
                # consumes the same Host-authorized deadline.
                loader_id = nav.get("loaderId")
                if not loader_id:
                    raise SourceError("browser_navigation_identity_missing")
                while (loader_id, "networkIdle") not in events:
                    rpc("Runtime.evaluate", {"expression":"document.readyState","returnByValue":True})
                    time.sleep(min(.05, remaining()))
                # Only rendered visible text and public links. No DOM HTML,
                # input values, local/session storage, headers or cookies.
                expression = "JSON.stringify({url:location.href,text:document.body?document.body.innerText:'',links:Array.from(document.querySelectorAll('a[href]')).filter(a=>a.getClientRects().length).map(a=>({url:a.href,label:(a.innerText||a.getAttribute('aria-label')||'').trim()}))})"
                drain_interceptions()
                result = rpc("Runtime.evaluate", {"expression": expression, "returnByValue": True})
                drain_interceptions()
                value = result.get("result", {}).get("value")
                if not isinstance(value, str) or len(value.encode("utf-8")) > max_bytes:
                    raise SourceError("browser_projection_too_large")
                data = json.loads(value)
                final = data.get("url")
                # A same-origin history.replaceState/pushState is not a new network dispatch.
                # It may label the projection but never create a new GET grant.
                if (not document_final or _safe_observation(final, root, domains)!=(final,True)
                        or origin(final)!=origin(document_final)):
                    raise SourceError("browser_final_url_outside_scope")
                links = []
                for row in data.get("links", []):
                    target, eligible = _safe_observation(row.get("url"), final, domains)
                    # No sensitive href or raw cross-scope navigation. These
                    # are derived observations only, not GET authorization.
                    if target and eligible and row.get("label"):
                        links.append({"url": target, "label": row["label"], "authorization": "not_granted_by_observation"})
                diagnostic=tuple({"url":u,"resource_type":k,"reason":r,"count":n} for (u,k,r),n in sorted(denied_public.items()))
                return RenderedView(final, data["text"], tuple(links), denied, not errors and denied == 0, diagnostic, diagnostics_truncated)
        except (OSError, ValueError, KeyError, StopIteration, TimeoutError) as error:
            raise SourceError("browser_render_failed") from error
        finally:
            if process is not None and process.poll() is None:
                # Browser.close is graceful; give its child processes time to
                # release the *isolated* profile before fallback termination.
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
            proxy.shutdown()
            thread.join(timeout=2)
