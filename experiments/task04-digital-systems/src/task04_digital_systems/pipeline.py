"""Small wrapper over existing MCP Core parsing and transport.

This module reads only an explicitly selected source or destination. It does
not choose sources semantically, answer questions, authenticate, crawl, or
verify a destination's identity or operation.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from threading import RLock
from typing import Any
from urllib.parse import urlsplit

from shahab_mcp_core.banking import classify_digital_system_candidate
from shahab_mcp_core.parsers import parse_html
from shahab_mcp_core.source import SourceClient, SourceError


class EvidenceError(ValueError):
    """Invalid, unauthorized, or incomplete evidence input."""


class RequestBudgetExceeded(EvidenceError):
    """No reservation was made because a cumulative request budget is spent."""


@dataclass(frozen=True)
class BankSources:
    bank_id: str
    official_domains: frozenset[str]
    selected_source_urls: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.bank_id or not self.official_domains or not self.selected_source_urls:
            raise EvidenceError("bank_source_configuration_incomplete")
        if len(set(self.selected_source_urls)) != len(self.selected_source_urls):
            raise EvidenceError("duplicate_selected_source_url")
        normalized = frozenset(x.lower() for x in self.official_domains)
        object.__setattr__(self, "official_domains", normalized)
        for value in self.selected_source_urls:
            _validate_public_https(value)
            if _host(value) not in normalized:
                raise EvidenceError("source_outside_official_domains")


@dataclass(frozen=True)
class SourceCapture:
    bank_id: str
    requested_url: str
    body: bytes
    sha256: str
    observed_at: str
    status_code: int
    content_type: str
    freshness: str
    tls_verification: str
    capture_kind: str
    final_url: str | None = None


@dataclass(frozen=True)
class ExplicitAuthorization:
    bank_id: str
    exact_url: str
    method: str
    max_http_requests: int
    max_bytes: int
    authorized_at_utc: str
    authorization_ref: str
    max_host_http_requests: int | None = None
    max_mission_http_requests: int | None = None


class RequestBudget:
    """Atomically reserve a conservative maximum before a Core fetch.

    The existing Core client may make one retry after 502/503/504 and exposes
    no outbound-request counter. With redirects disabled, two attempts is its
    maximum. Reservations are consumed permanently to remain safe under
    concurrency; they are never presented as observed request counts.
    """

    def __init__(self) -> None:
        self._lock = RLock()
        self._mission_limit: int | None = None
        self._host_limits: dict[str, int] = {}
        self._url_limits: dict[str, int] = {}
        self._mission_reserved = 0
        self._host_reserved: dict[str, int] = {}
        self._url_reserved: dict[str, int] = {}

    def configure(self, authorization: ExplicitAuthorization) -> None:
        host = _host(authorization.exact_url)
        if authorization.max_http_requests < 0:
            raise EvidenceError("url_budget_invalid")
        if authorization.max_host_http_requests is None or authorization.max_mission_http_requests is None:
            raise EvidenceError("cumulative_budget_missing")
        if authorization.max_host_http_requests < 0 or authorization.max_mission_http_requests < 0:
            raise EvidenceError("cumulative_budget_invalid")
        with self._lock:
            requested = (authorization.max_mission_http_requests, authorization.max_host_http_requests,
                         authorization.max_http_requests)
            previous_mission = self._mission_limit
            previous_host = self._host_limits.get(host)
            previous_url = self._url_limits.get(authorization.exact_url)
            if ((previous_mission is not None and previous_mission != requested[0])
                    or (previous_host is not None and previous_host != requested[1])
                    or (previous_url is not None and previous_url != requested[2])):
                raise EvidenceError("inconsistent_cumulative_budget_configuration")
            self._mission_limit = requested[0]
            self._host_limits[host] = requested[1]
            self._url_limits[authorization.exact_url] = requested[2]

    def reserve(self, url: str, attempts: int) -> int:
        host = _host(url)
        with self._lock:
            mission_limit = self._mission_limit
            host_limit = self._host_limits.get(host)
            url_limit = self._url_limits.get(url)
            if mission_limit is None or host_limit is None or url_limit is None:
                raise RequestBudgetExceeded("cumulative_budget_missing")
            if (self._mission_reserved + attempts > mission_limit
                    or self._host_reserved.get(host, 0) + attempts > host_limit
                    or self._url_reserved.get(url, 0) + attempts > url_limit):
                raise RequestBudgetExceeded("request_budget_exhausted")
            self._mission_reserved += attempts
            self._host_reserved[host] = self._host_reserved.get(host, 0) + attempts
            self._url_reserved[url] = self._url_reserved.get(url, 0) + attempts
            return attempts

    def snapshot(self, url: str) -> dict[str, int | None]:
        host = _host(url)
        with self._lock:
            return {
                "mission_reserved": self._mission_reserved,
                "mission_limit": self._mission_limit,
                "host_reserved": self._host_reserved.get(host, 0),
                "host_limit": self._host_limits.get(host),
                "url_reserved": self._url_reserved.get(url, 0),
                "url_limit": self._url_limits.get(url),
            }


def _host(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def _validate_public_https(url: str) -> None:
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise EvidenceError("invalid_url") from exc
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.port not in (None, 443) or parsed.fragment):
        raise EvidenceError("url_not_public_https")


def discover(config: BankSources, capture: SourceCapture, *,
             allow_selected_destination: bool = False,
             authorized_reference_urls: frozenset[str] = frozenset()) -> dict[str, Any]:
    """Parse one body; a destination is accepted only after authorization upstream."""
    _validate_public_https(capture.requested_url)
    if capture.bank_id != config.bank_id:
        raise EvidenceError("bank_evidence_scope_mismatch")
    is_seed = capture.requested_url in config.selected_source_urls
    if not is_seed and not allow_selected_destination:
        raise EvidenceError("source_not_selected")
    if _host(capture.requested_url) not in config.official_domains:
        raise EvidenceError("source_outside_official_domains")
    final_url = capture.final_url or capture.requested_url
    _validate_public_https(final_url)
    if _host(final_url) not in config.official_domains:
        raise EvidenceError("final_source_outside_official_domains")
    if len(capture.body) > 20_000_000:
        raise EvidenceError("source_too_large")
    if capture.status_code != 200:
        raise EvidenceError("source_not_successful")
    if capture.tls_verification not in {"verified", "default-verified"}:
        raise EvidenceError("source_tls_not_verified")
    if capture.freshness not in {"live", "cached", "offline", "fixture"}:
        raise EvidenceError("source_freshness_invalid")
    actual_hash = sha256(capture.body).hexdigest()
    if actual_hash != capture.sha256:
        raise EvidenceError("source_hash_mismatch")
    mime = capture.content_type.split(";", 1)[0].strip().lower()
    if mime not in {"text/html", "application/xhtml+xml"}:
        raise EvidenceError("source_not_html")

    parsed = parse_html(capture.body, url=final_url,
                        allowed_domains=set(config.official_domains), max_text=40_000)
    source = {
        "bank_id": config.bank_id,
        "source_role": "seed_source" if is_seed else "explicitly_selected_destination",
        "requested_url": capture.requested_url,
        "final_url": final_url,
        "status_code": capture.status_code,
        "content_type": mime,
        "observed_at": capture.observed_at,
        "sha256": actual_hash,
        "freshness": capture.freshness,
        "tls_verification": capture.tls_verification,
        "capture_kind": capture.capture_kind,
        "response_bytes": len(capture.body),
    }
    grouped: dict[str, dict[str, Any]] = {}
    occurrences = 0
    all_links = [*(parsed.get("links") or []), *(parsed.get("external_references") or [])]
    for link in all_links:
        target = link.get("url")
        if not isinstance(target, str):
            continue
        occurrences += 1
        target_host = _host(target)
        target_scheme = urlsplit(target).scheme.lower()
        domain_status = ("official_https_host" if target_host in config.official_domains and target_scheme == "https"
                         else "official_host_non_https" if target_host in config.official_domains
                         else "external_or_unapproved_host")
        record = grouped.setdefault(target, {
            "reference_id": sha256((actual_hash + "\0" + target).encode()).hexdigest()[:20],
            "url": target,
            "host": target_host,
            "labels": [],
            "reference_status": "reference_observed",
            "domain_status": domain_status,
            "authorization_status": "authorized_exact_url" if target in authorized_reference_urls else "not_authorized",
            "destination_fetch_status": "not_requested",
            "not_fetched_reason": "discovery_never_fetches_destinations",
            "destination_fetched": False,
            "identity_status": "unverified",
            "capability_status": "unresolved",
            "evidence": [],
        })
        label = link.get("text")
        if label and label not in record["labels"]:
            record["labels"].append(label)
        candidate = None
        if domain_status == "official_https_host":
            candidate = classify_digital_system_candidate(
                label or "", parsed.get("text") or "", target_host_is_official=True)
        record["evidence"].append({
            "parent_source_url": final_url,
            "parent_source_sha256": actual_hash,
            "observed_at": capture.observed_at,
            "label": label,
            "context": None,
            "candidate_annotation": candidate,
        })
        if candidate and not record.get("candidate_classification"):
            record["reference_status"] = "candidate"
            record["candidate_classification"] = candidate
    references = list(grouped.values())
    content = {
        "title": parsed.get("title"), "text": parsed.get("text", ""),
        "headings": parsed.get("headings", []), "lists": parsed.get("lists", []),
        "tables": parsed.get("tables", []), "truncated": parsed.get("truncated", False),
        "extraction_status": parsed.get("extraction_status", "unknown"),
        "extraction_warnings": parsed.get("extraction_warnings", []),
    }
    return {
        "status": "partial" if content["extraction_status"] != "complete" else "ok",
        "data": {"content": content, "references": references},
        "sources": [source],
        "freshness": capture.freshness if capture.freshness in {"live", "cached", "offline"} else "offline",
        "coverage": {"link_occurrences": occurrences, "unique_references": len(references),
                     "complete_inventory": False, "destination_fetches": 0,
                     "freshness_basis": "fixture" if capture.freshness == "fixture" else capture.freshness},
        "warnings": ["link observation does not verify destination identity or operation"],
    }


def read_selected(config: BankSources, url: str, authorization: ExplicitAuthorization,
                  client: SourceClient, *, observed_reference: dict[str, Any] | None,
                  budget: RequestBudget,
                  authorized_reference_urls: frozenset[str] = frozenset()) -> dict[str, Any]:
    """GET one previously observed, explicitly selected, exact-authorized URL."""
    try:
        _validate_public_https(url)
    except EvidenceError as exc:
        return _failure(str(exc), policy=True, authorization=authorization)
    is_seed = url in config.selected_source_urls
    if not is_seed and (not observed_reference or observed_reference.get("url") != url):
        return _failure("destination_not_previously_observed", policy=True, authorization=authorization)
    if not is_seed:
        parent_url = observed_reference.get("parent_source_url") if observed_reference else None
        parent_hash = observed_reference.get("parent_source_sha256") if observed_reference else None
        if parent_url not in config.selected_source_urls or not isinstance(parent_hash, str) or len(parent_hash) != 64:
            return _failure("destination_parent_evidence_invalid", policy=True, authorization=authorization)
    if authorization.bank_id != config.bank_id:
        return _failure("authorization_bank_mismatch", policy=True, authorization=authorization)
    if authorization.method != "GET":
        return _failure("method_not_permitted", policy=True, authorization=authorization)
    if authorization.exact_url != url:
        return _failure("exact_url_not_authorized", policy=True, authorization=authorization)
    if not authorization.authorization_ref.strip() or not authorization.authorized_at_utc.strip():
        return _failure("authorization_provenance_missing", policy=True, authorization=authorization)
    if not 1024 <= authorization.max_bytes <= 20_000_000:
        return _failure("byte_budget_invalid", policy=True, authorization=authorization)
    if _host(url) not in config.official_domains:
        return _failure("destination_outside_official_domains", policy=True, authorization=authorization)
    if _host(url) not in {x.lower() for x in client.profile.profile.official_domains}:
        return _failure("destination_outside_transport_allowlist", policy=True, authorization=authorization)
    if client.profile.profile.runtime.max_redirects != 0:
        return _failure("exact_redirect_policy_not_enforceable", policy=True, authorization=authorization)

    replay = bool(client.profile.profile.runtime.replay_directory)
    reserved = 0
    accounting: dict[str, Any] = {"mode": "replay" if replay else "network",
                                  "actual_http_requests": 0 if replay else None,
                                  "reserved_http_requests": 0}
    if not replay:
        try:
            budget.configure(authorization)
            reserved = budget.reserve(url, 2)
        except EvidenceError as exc:
            accounting["budget"] = budget.snapshot(url)
            return _failure(str(exc), policy=True, authorization=authorization,
                            request_accounting=accounting)
        accounting["reserved_http_requests"] = reserved
        accounting["budget"] = budget.snapshot(url)

    try:
        result = client.fetch(url, accept="text/html,application/xhtml+xml",
                              max_bytes=authorization.max_bytes, ttl_seconds=0, force_refresh=True)
    except SourceError as exc:
        policy_codes = {"blocked", "redirect_limit", "redirect_invalid", "response_too_large",
                        "unsupported_content_type", "empty_response", "replay_not_configured",
                        "replay_source_missing", "replay_path_outside_root", "replay_body_missing",
                        "replay_metadata_mismatch", "replay_not_successful"}
        return _failure(exc.code, policy=exc.code in policy_codes,
                        http_status=exc.status_code, authorization=authorization,
                        request_accounting=accounting, origin="source_client")
    if result.final_url != url:
        return _failure("unexpected_redirect_final_url", policy=True, authorization=authorization,
                        request_accounting=accounting, origin="source_client")
    if result.tls_verification != "verified":
        return _failure("tls_not_verified", policy=True, authorization=authorization,
                        request_accounting=accounting, origin="source_client")
    capture = SourceCapture(config.bank_id, url, result.body, result.sha256, result.observed_at,
                            result.status_code, result.content_type, result.freshness,
                            result.tls_verification, "core_source_client", result.final_url)
    try:
        parsed = discover(config, capture, allow_selected_destination=True,
                           authorized_reference_urls=authorized_reference_urls)
    except EvidenceError as exc:
        return _failure(str(exc), policy=True, authorization=authorization,
                        request_accounting=accounting, origin="parser")
    parsed["authorization"] = {
        "ref": authorization.authorization_ref, "method": authorization.method,
        "exact_url": authorization.exact_url, "authorized_at_utc": authorization.authorized_at_utc,
        "max_http_requests_per_url": authorization.max_http_requests,
        "max_host_http_requests": authorization.max_host_http_requests,
        "max_mission_http_requests": authorization.max_mission_http_requests,
    }
    parsed["coverage"]["destination_fetches"] = 0 if is_seed else 1
    parsed["coverage"]["request_accounting"] = accounting
    if not is_seed:
        parsed["coverage"]["destination_parent_evidence"] = {
            "url": observed_reference.get("parent_source_url"),
            "sha256": observed_reference.get("parent_source_sha256"),
        }
    return parsed


def _failure(reason: str, *, policy: bool, http_status: int | None = None,
             authorization: ExplicitAuthorization | None = None,
             request_accounting: dict[str, Any] | None = None,
             origin: str = "mission_policy") -> dict[str, Any]:
    error: dict[str, str] = {"code": reason, "origin": origin, "freshness_basis": "no_usable_source_result"}
    if authorization is not None:
        error["requested_url"] = authorization.exact_url
    if http_status is not None:
        error["http_status"] = str(http_status)
    auth = None if authorization is None else {
        "ref": authorization.authorization_ref, "method": authorization.method,
        "exact_url": authorization.exact_url, "authorized_at_utc": authorization.authorized_at_utc,
    }
    return {
        "status": "blocked" if policy else "error", "data": {"request_accounting": request_accounting} if request_accounting else None,
        "sources": [], "freshness": "offline", "coverage": {"destination_fetches": 0},
        "warnings": [reason], "error": error, "authorization": auth,
    }
