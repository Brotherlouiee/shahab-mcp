"""Thin bank configurations; extraction and authorization stay shared."""
from __future__ import annotations

from pathlib import Path
import json

from .pipeline import BankSources, SourceCapture, discover


def saman_sources() -> BankSources:
    urls = (
        "https://www.sb24.com/mobillet",
        "https://www.sb24.com/e-services",
        "https://www.sb24.com/e-services/e-banking",
        "https://www.sb24.com/e-services/e-banking/netbank",
        "https://www.sb24.com/e-services/e-banking/mobillet/open-account",
        "https://www.sb24.com/e-services/e-banking/blubank",
    )
    return BankSources("saman", frozenset({"www.sb24.com"}), urls)


def tourism_sources(profile_path: Path) -> BankSources:
    """Load only the versioned Tourism source allowlist; no project code is copied."""
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    bank_id = profile.get("bank_id")
    domains = profile.get("official_domains")
    urls = tuple(profile.get("source_routes", {}).get("digital_systems", ()))
    return BankSources(bank_id, frozenset(domains or ()), urls)


def run_capture(config: BankSources, capture: SourceCapture) -> dict:
    return discover(config, capture)


def load_saman_capture(raw_dir: Path, url: str) -> SourceCapture:
    """Resolve one already stored public capture and recheck body bytes against metadata."""
    candidates = []
    for path in raw_dir.glob("*.json"):
        try:
            metadata = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if metadata.get("requested_url") == url and metadata.get("status_code") == 200:
            body_path = path.with_suffix(".body")
            if body_path.is_file():
                candidates.append((metadata.get("observed_at", ""), metadata, body_path))
    if not candidates:
        raise FileNotFoundError("saman_capture_missing")
    _, metadata, body_path = max(candidates, key=lambda row: row[0])
    body = body_path.read_bytes()
    return SourceCapture("saman", url, body, metadata["sha256"], metadata["observed_at"],
                         metadata["status_code"], metadata.get("content_type", "text/html"),
                         "offline", metadata.get("tls_verification", "unverified"), "historical_capture",
                         metadata.get("url", url))
