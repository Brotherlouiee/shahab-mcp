"""Small wrapper over existing MCP Core parsing and transport.

This module intentionally does not choose semantically useful sources, answer
questions, authenticate, traverse links, or verify a destination's operation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any
from urllib.parse import urlsplit

from shahab_mcp_core.banking import classify_digital_system_candidate
from shahab_mcp_core.parsers import parse_html
from shahab_mcp_core.source import SourceClient, SourceError


class EvidenceError(ValueError):
    """Invalid, unauthorized, or incomplete evidence input."""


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
        for value in self.selected_source_urls:
            _validate_public_https(value)
            if urlsplit(value).hostname not in self.official_domains:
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


def _validate_public_https(url: str) -> None:
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise EvidenceError("invalid_url") from exc
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.port not in (None, 443) or parsed.fragment):
        raise EvidenceError("url_not_public_https")


def discover(config: BankSources, capture: SourceCapture) -> dict[str, Any]:
    """Parse one previously fetched/captured page; never fetch a discovered link."""
    _validate_public_https(capture.requested_url)
    if capture.bank_id != config.bank_id:
        raise EvidenceError("bank_evidence_scope_mismatch")
    if capture.requested_url not in config.selected_source_urls:
        raise EvidenceError("source_not_selected")
    if urlsplit(capture.requested_url).hostname not in config.official_domains:
        raise EvidenceError("source_outside_official_domains")
    final_url = capture.final_url or capture.requested_url
    _validate_public_https(final_url)
    if urlsplit(final_url).hostname not in config.official_domains:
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
    # Keep one record per URL while preserving every observed anchor occurrence.
    grouped: dict[str, dict[str, Any]] = {}
    occurrences = 0
    for link in [*(parsed.get("links") or []), *(parsed.get("external_references") or [])]:
        target = link.get("url")
        if not isinstance(target, str):
            continue
        occurrences += 1
        key = target
        record = grouped.setdefault(key, {
            "reference_id": sha256((actual_hash + "\0" + target).encode()).hexdigest()[:20],
            "url": target,
            "labels": [],
            "reference_status": "reference_observed",
            "destination_fetch_status": "not_requested",
            "destination_fetched": False,
            "identity_status": "unverified",
            "capability_status": "unresolved",
            "evidence": [],
        })
        label = link.get("text")
        if label and label not in record["labels"]:
            record["labels"].append(label)
        candidate = None
        if urlsplit(target).hostname in config.official_domains:
            candidate = classify_digital_system_candidate(
                label or "", parsed.get("text") or "", target_host_is_official=True)
        evidence = {
            "source_url": final_url,
            "source_sha256": actual_hash,
            "observed_at": capture.observed_at,
            "anchor_text": label,
            "candidate_annotation": candidate,
        }
        record["evidence"].append(evidence)
        if candidate and not record.get("candidate_classification"):
            record["reference_status"] = "candidate"
            record["candidate_classification"] = candidate
    references = list(grouped.values())
    return {
        "status": "ok",
        "data": {
            "content": {"title": parsed.get("title"), "text": parsed.get("text", ""),
                        "headings": parsed.get("headings", []), "lists": parsed.get("lists", []),
                        "tables": parsed.get("tables", []), "truncated": parsed.get("truncated", False),
                        "extraction_status": parsed.get("extraction_status", "ok"),
                        "extraction_warnings": parsed.get("extraction_warnings", [])},
            "references": references,
        },
        "sources": [source],
        "freshness": capture.freshness,
        "coverage": {"link_occurrences": occurrences, "unique_references": len(references),
                     "complete_inventory": False, "destination_fetches": 0},
        "warnings": ["link observation does not verify destination identity or operation"],
    }


def read_selected(config: BankSources, url: str, authorization: ExplicitAuthorization,
                  client: SourceClient) -> dict[str, Any]:
    """Read exactly one explicitly selected URL using the existing GET-only Core client.

    Core retries one transient 502/503/504 response and has manual redirects.
    A request budget of two is therefore required; redirects are rejected by a
    profile configured with max_redirects=0 because per-hop exact approvals are
    not represented by the Core API in this mission.
    """
    _validate_public_https(url)
    if authorization.bank_id != config.bank_id:
        return _blocked("authorization_bank_mismatch")
    if authorization.method != "GET":
        return _blocked("method_not_permitted")
    if authorization.exact_url != url:
        return _blocked("exact_url_not_authorized")
    if authorization.max_http_requests < 2:
        return _blocked("budget_below_core_retry_bound")
    if not 1024 <= authorization.max_bytes <= 20_000_000:
        return _blocked("byte_budget_invalid")
    if not authorization.authorization_ref.strip():
        return _blocked("authorization_reference_missing")
    if urlsplit(url).hostname not in config.official_domains:
        return _blocked("destination_outside_official_domains")
    if urlsplit(url).hostname not in set(client.profile.profile.official_domains):
        return _blocked("destination_outside_transport_allowlist")
    if client.profile.profile.runtime.max_redirects != 0:
        return _blocked("exact_redirect_policy_not_enforceable")

    try:
        result = client.fetch(url, max_bytes=authorization.max_bytes, ttl_seconds=0, force_refresh=True)
    except SourceError as exc:
        return _blocked(exc.code, http_status=exc.status_code)
    if result.final_url != url:
        # With max_redirects=0 the client must not have fetched another hop.
        return _blocked("unexpected_redirect_final_url", http_status=result.status_code)
    if result.tls_verification != "verified":
        return _blocked("tls_not_verified", http_status=result.status_code)
    capture = SourceCapture(config.bank_id, url, result.body, result.sha256, result.observed_at,
                            result.status_code, result.content_type, result.freshness,
                            result.tls_verification, "core_source_client")
    parsed = discover(config, capture)
    return {**parsed, "authorization": {"ref": authorization.authorization_ref, "method": "GET",
            "exact_url": url, "max_http_requests": authorization.max_http_requests,
            "max_bytes": authorization.max_bytes}}


def _blocked(reason: str, *, http_status: int | None = None) -> dict[str, Any]:
    return {"status": "blocked", "data": None, "sources": [], "freshness": "offline",
            "coverage": {"destination_fetches": 0}, "warnings": [reason],
            "error": {"code": reason, "http_status": str(http_status) if http_status is not None else ""}}
