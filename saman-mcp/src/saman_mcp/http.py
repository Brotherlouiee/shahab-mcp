"""Bounded HTTPS-only public source client with same-host redirects and TTL cache."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import atexit
import json
import os
from pathlib import Path
from time import monotonic
from urllib.parse import urljoin, urlsplit

import httpx

from .bank_profile import BANK_ID, OFFICIAL_DOMAINS, PROFILE

ALLOWED_HOSTS = OFFICIAL_DOMAINS
MAX_BYTES = 4_000_000
MAX_REDIRECTS = 4


class SourceError(RuntimeError):
    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = code


@dataclass(frozen=True)
class FetchResult:
    requested_url: str
    final_url: str
    status_code: int
    content_type: str
    body: bytes
    sha256: str
    observed_at: str
    freshness: str
    response_bytes: int
    latency_ms: float


_cache: dict[tuple[str, str, str], tuple[float, FetchResult]] = {}
_CACHE_CAPACITY = 128
_client: httpx.Client | None = None

def _cache_key(url: str, accept: str, bank_id: str = BANK_ID) -> tuple[str, str, str]:
    return bank_id, url, accept.strip().lower()


def _shared_client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(verify=True, follow_redirects=False,
                               timeout=httpx.Timeout(12.0, connect=5.0),
                               headers={"User-Agent": "Shahab-Saman-Public-MCP/0.1 (read-only)",
                                        "Accept": "text/html,application/pdf,application/vnd.ms-excel,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
                               limits=httpx.Limits(max_connections=6, max_keepalive_connections=3))
    return _client


def close_client() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


atexit.register(close_client)


def _save_public_capture(result: FetchResult) -> None:
    if os.environ.get("SAMAN_MCP_CAPTURE") != "1":
        return
    root = Path(__file__).resolve().parents[2]
    target = root / PROFILE["runtime"].get("capture_directory", "evidence/raw")
    target.mkdir(parents=True, exist_ok=True)
    base = target / result.sha256
    body_tmp = base.with_suffix(".body.tmp")
    body_tmp.write_bytes(result.body)
    body_tmp.replace(base.with_suffix(".body"))
    metadata = {"requested_url": result.requested_url, "final_url": result.final_url,
                "status_code": result.status_code, "content_type": result.content_type,
                "response_bytes": result.response_bytes, "sha256": result.sha256,
                "observed_at": result.observed_at, "tls_verification": "default-verified",
                "redirect_policy": "manual; HTTPS allowlisted host validated at each hop"}
    meta_tmp = base.with_suffix(".json.tmp")
    meta_tmp.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    meta_tmp.replace(base.with_suffix(".json"))


def validate_url(url: str) -> None:
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS
            or parsed.username or parsed.password or parsed.port not in (None, 443)
            or parsed.fragment):
        raise SourceError("blocked", "URL is outside the public HTTPS allowlist")


def _replay_public_response(url: str, *, max_bytes: int, accept: str) -> FetchResult:
    """Read a previously captured official response for deterministic offline tests."""
    root = Path(os.environ["SAMAN_MCP_REPLAY_DIR"]).resolve()
    candidates = []
    for meta_path in root.glob("*.json"):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("requested_url", meta.get("final_url")) == url or meta.get("final_url") == url:
                candidates.append((meta.get("observed_at", ""), meta_path, meta))
        except (OSError, ValueError):
            continue
    if not candidates:
        raise SourceError("replay_source_missing")
    observed, meta_path, metadata = max(candidates, key=lambda item: item[0])
    body_path = meta_path.with_suffix(".body")
    try:
        body = body_path.read_bytes()
    except OSError as exc:
        raise SourceError("replay_body_missing") from exc
    if body_path.resolve().parent != root or len(body) > max_bytes or len(body) != metadata.get("response_bytes"):
        raise SourceError("response_too_large" if len(body) > max_bytes else "replay_metadata_mismatch")
    digest = sha256(body).hexdigest()
    if digest != metadata.get("sha256"):
        raise SourceError("replay_hash_mismatch")
    final_url = metadata.get("final_url", url)
    validate_url(final_url)
    if metadata.get("status_code") != 200 or not body:
        raise SourceError("replay_not_successful")
    content_type = metadata.get("content_type", "").split(";", 1)[0].strip().lower()
    requested_types = {item.split(";", 1)[0].strip().lower() for item in accept.split(",")}
    if content_type and "*/*" not in requested_types and content_type not in requested_types:
        raise SourceError("unsupported_content_type", content_type)
    return FetchResult(url, final_url, 200, content_type, body, digest,
                       observed or metadata.get("observed_at", ""), "offline", len(body), 0.0)


def fetch(url: str, *, ttl_seconds: int = 300, max_bytes: int = MAX_BYTES,
          accept: str = "text/html,application/pdf,application/vnd.ms-excel,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
          force_refresh: bool = False) -> FetchResult:
    validate_url(url)
    if os.environ.get("SAMAN_MCP_REPLAY_DIR"):
        return _replay_public_response(url, max_bytes=max_bytes, accept=accept)
    now = monotonic()
    cache_key = _cache_key(url, accept)
    cached = _cache.get(cache_key)
    if force_refresh:
        _cache.pop(cache_key, None)
        cached = None
    if cached and cached[0] > now:
        old = cached[1]
        if old.response_bytes > max_bytes or len(old.body) > max_bytes:
            raise SourceError("response_too_large")
        return FetchResult(old.requested_url, old.final_url, old.status_code, old.content_type,
                           old.body, old.sha256, old.observed_at, "cached", old.response_bytes, 0.0)
    if cached:
        _cache.pop(cache_key, None)
    current = url
    started = monotonic()
    retry_count = 0
    try:
        client = _shared_client()
        for hop in range(MAX_REDIRECTS + 1):
            validate_url(current)
            with client.stream("GET", current, headers={"Accept": accept}) as response:
                if response.status_code in (301, 302, 303, 307, 308):
                    if hop == MAX_REDIRECTS:
                        raise SourceError("redirect_limit")
                    location = response.headers.get("location")
                    if not location:
                        raise SourceError("redirect_invalid")
                    current = urljoin(current, location)
                    validate_url(current)
                    continue
                if response.status_code != 200:
                    if response.status_code in {502, 503, 504}:
                        # One bounded retry is allowed for transient gateway errors only.
                        if retry_count == 0:
                            retry_count += 1
                            continue
                    raise SourceError("http_error", f"HTTP {response.status_code}")
                chunks: list[bytes] = []
                size = 0
                for chunk in response.iter_bytes(64 * 1024):
                    size += len(chunk)
                    if size > max_bytes:
                        raise SourceError("response_too_large")
                    chunks.append(chunk)
                body = b"".join(chunks)
                if not body:
                    raise SourceError("empty_response")
                content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                elapsed = round((monotonic() - started) * 1000, 3)
                result = FetchResult(url, str(response.url), response.status_code, content_type,
                                     body, sha256(body).hexdigest(), datetime.now(timezone.utc).isoformat(),
                                     "live", len(body), elapsed)
                _save_public_capture(result)
                if ttl_seconds > 0:
                    if len(_cache) >= _CACHE_CAPACITY:
                        oldest = min(_cache, key=lambda key: _cache[key][0])
                        _cache.pop(oldest, None)
                    _cache[cache_key] = (monotonic() + ttl_seconds, result)
                return result
    except SourceError:
        raise
    except httpx.TimeoutException as exc:
        raise SourceError("timeout", str(exc)) from exc
    except httpx.ConnectError as exc:
        raise SourceError("network_unavailable", str(exc)) from exc
    except httpx.TransportError as exc:
        # TLS and other transport failures are never bypassed.
        raise SourceError("transport_error", type(exc).__name__) from exc
    raise SourceError("fetch_failed")

