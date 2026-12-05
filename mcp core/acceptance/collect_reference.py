"""Collect a small set of explicit public HTTPS GET references; never crawls."""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RequestBudgetExhausted(RuntimeError):
    pass


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"script", "style", "noscript"}:
            self.hidden += 1
        elif tag.lower() in {"p", "div", "li", "td", "th", "h1", "h2", "h3", "br"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag.lower() in {"script", "style", "noscript"} and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

    def text(self) -> str:
        return " ".join(" ".join(self.parts).split())


def validate_url(url: str, allowlist: set[str]) -> str:
    parsed = urllib.parse.urlsplit(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or not host or parsed.username or parsed.password or host not in allowlist:
        raise ValueError("url_not_https_or_allowlisted")
    if any(key.lower() in {"token", "key", "secret", "password", "session", "auth", "authorization"}
           for key, _ in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)):
        raise ValueError("url_contains_sensitive_query_parameter")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    except socket.gaierror as exc:
        raise ValueError("dns_resolution_failed") from exc
    if not addresses:
        raise ValueError("dns_no_addresses")
    for raw in addresses:
        address = ipaddress.ip_address(raw.split("%", 1)[0])
        if not address.is_global:
            raise ValueError("dns_resolved_non_global_address")
    return host


def get_chain(url: str, allowlist: set[str], *, max_bytes: int, timeout: float, max_redirects: int,
              request_counter: dict[str, int] | None = None, request_limit: int | None = None) -> dict[str, Any]:
    opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    current = url
    hops = []
    started = time.monotonic()
    start_count = (request_counter or {}).get("count", 0)
    for index in range(max_redirects + 1):
        host = validate_url(current, allowlist)
        request = urllib.request.Request(current, headers={"User-Agent": "Shahab-MCP-Acceptance-Reference/1.0", "Accept": "text/html,application/json,text/plain"}, method="GET")
        if request_counter is not None and request_limit is not None and request_counter.get("count", 0) >= request_limit:
            raise RequestBudgetExhausted("http_request_budget_exhausted_before_next_redirect_or_url")
        if request_counter is not None:
            request_counter["count"] = request_counter.get("count", 0) + 1
        try:
            response = opener.open(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            if error.code not in (301, 302, 303, 307, 308):
                body = error.read(max_bytes + 1)
                result = {"status": error.code, "final_url": current, "host": host,
                          "captured_bytes": min(len(body), max_bytes), "body_truncated": len(body) > max_bytes,
                          "diagnostic_prefix_sha256": hashlib.sha256(body[:max_bytes]).hexdigest(),
                          "diagnostic": body[:1000].decode("utf-8", "replace"), "hops": hops,
                          "http_requests": (request_counter or {}).get("count", 0) - start_count}
                return result
            location = error.headers.get("Location")
            if not location:
                raise ValueError("redirect_without_location")
            target = urllib.parse.urljoin(current, location)
            validate_url(target, allowlist)
            hops.append({"url": current, "status": error.code, "location": target})
            if index >= max_redirects:
                raise ValueError("redirect_limit_exceeded")
            current = target
            continue
        with response:
            cert = response.fp.raw._sock.getpeercert() if getattr(response.fp, "raw", None) and getattr(response.fp.raw, "_sock", None) else None
            body = response.read(max_bytes + 1)
            if len(body) > max_bytes:
                raise ValueError("response_size_limit_exceeded")
            extractor = TextExtractor()
            if "html" in (response.headers.get("Content-Type") or "").lower():
                extractor.feed(body.decode("utf-8", "replace"))
            text = extractor.text()
            return {"status": response.status, "final_url": response.geturl(), "host": host,
                    "content_type": response.headers.get("Content-Type"), "body_sha256": hashlib.sha256(body).hexdigest(),
                    "body_bytes": len(body), "tls_verified": True, "tls_verification": "default SSLContext accepted handshake",
                    "tls_subject": cert.get("subject") if cert else None,
                    "safe_headers": {name.lower(): response.headers.get(name) for name in ("Date", "Server", "Content-Type", "Content-Length", "Via", "X-Cache") if response.headers.get(name) is not None},
                    "extracted_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest() if text else None,
                    "extracted_text_preview": text[:1000],
                    "elapsed_ms": round((time.monotonic() - started) * 1000, 3), "hops": hops,
                    "http_requests": (request_counter or {}).get("count", 0) - start_count, "_body": body}
    raise ValueError("redirect_limit_exceeded")


def main() -> int:
    parser = argparse.ArgumentParser(description="Explicit allowlisted reference GETs; no link traversal")
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--url", action="append", required=True, help="One explicitly approved URL; max 3 per run")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--owner-approved", action="store_true", help="Explicit owner acknowledgment of the exact URL list and GET budget")
    parser.add_argument("--timeout", type=float, default=12)
    parser.add_argument("--max-bytes", type=int, default=1_000_000)
    parser.add_argument("--http-request-budget", type=int, default=3,
                        help="Hard cap on actual GET attempts, including every redirect hop; maximum is 3 per batch.")
    args = parser.parse_args()
    if not args.owner_approved:
        parser.error("explicit owner approval is required for the exact URL list and GET budget")
    if len(args.url) > 3 or args.timeout <= 0 or not 1 <= args.max_bytes <= 1_000_000 or not 1 <= args.http_request_budget <= 3:
        parser.error("request budget exceeded")
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    allowlist = set(profile.get("official_domains", []))
    if not allowlist:
        parser.error("profile has no official_domains allowlist")
    args.output.mkdir(parents=True, exist_ok=False)
    entries = []
    request_counter = {"count": 0}
    for index, url in enumerate(args.url, 1):
        observed = datetime.now(timezone.utc).isoformat()
        if index > 1 and request_counter["count"] < args.http_request_budget:
            time.sleep(1)
        try:
            result = get_chain(url, allowlist, max_bytes=args.max_bytes, timeout=args.timeout, max_redirects=3,
                               request_counter=request_counter, request_limit=args.http_request_budget)
            body = result.pop("_body", b"")
            if body:
                body_path = args.output / f"reference-{index:02d}.body"
                body_path.write_bytes(body)
                result["body_path"] = body_path.name
        except Exception as exc:
            if isinstance(exc, RequestBudgetExhausted):
                result = {"status":"BUDGET_BLOCKED","failure_layer":"REQUEST_BUDGET","failure_type":type(exc).__name__,"detail":str(exc)}
            else:
                detail = "TLS_ERROR" if isinstance(getattr(exc, "reason", None), ssl.SSLError) or isinstance(exc, ssl.SSLError) else "DNS_ERROR" if "dns_resolution_failed" in str(exc) or isinstance(exc, socket.gaierror) else "NETWORK_OR_POLICY_ERROR"
                result = {"status": "REQUEST_FAILED", "failure_layer": detail, "failure_type": type(exc).__name__}
        result.update({"requested_url": url, "observed_at": observed, "method": "GET", "mode": "reference"})
        entries.append(result)
    redirect_count = sum(len(item.get("hops", [])) for item in entries)
    report = {"schema_version": 2, "explicit_url_count": len(args.url), "request_count": request_counter["count"],
              "http_request_count": request_counter["count"], "redirect_count": redirect_count,
              "request_budget": args.http_request_budget,
              "budget_consumed": request_counter["count"] >= args.http_request_budget,
              "budget_exhausted": any(item.get("status") == "BUDGET_BLOCKED" for item in entries),
              "records": entries,
              "note": "Independent source observations; not proof of MCP extraction correctness. No links were discovered or followed except explicit HTTP redirect responses, each revalidated against the profile allowlist."}
    (args.output / "reference_manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
