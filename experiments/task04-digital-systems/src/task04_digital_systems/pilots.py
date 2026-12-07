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


def tourism_sources(profile_path: Path | None = None) -> BankSources:
    """Load the real, manifest-verified G03 R01 source profile, not the Wheel profile."""
    if profile_path is None:
        profile_path = Path(__file__).resolve().parents[2] / "profiles" / "tourism-g03-r01.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    bank_id = profile.get("bank_id")
    domains = profile.get("official_domains")
    routes = profile.get("source_routes", {})
    urls = routes.get("digital_systems", ())
    if bank_id != "tourism":
        raise ValueError("tourism_profile_identity_mismatch")
    if not isinstance(urls, list) or not urls:
        raise ValueError("tourism_digital_systems_route_missing")
    return BankSources(bank_id, frozenset(domains or ()), tuple(urls))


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


def load_tourism_capture(root: Path | None = None) -> SourceCapture:
    """Load the owner-provided raw historical Tourism body and verify bytes."""
    if root is None:
        root = Path(__file__).resolve().parents[2] / "evidence" / "tourism"
    metadata = json.loads((root / "home.json").read_text(encoding="utf-8"))
    body = (root / "home.body").read_bytes()
    provenance = json.loads((root / "provenance.json").read_text(encoding="utf-8"))
    import hashlib
    digest = hashlib.sha256(body).hexdigest()
    if digest != metadata.get("sha256") or digest != provenance.get("capture_body_sha256"):
        raise ValueError("tourism_capture_hash_mismatch")
    if len(body) != metadata.get("response_bytes") or len(body) != provenance.get("capture_body_bytes"):
        raise ValueError("tourism_capture_length_mismatch")
    if provenance.get("bank_identity_mapping", {}).get("experiment_bank_id") != "tourism":
        raise ValueError("tourism_capture_identity_mapping_missing")
    url = metadata.get("requested_url")
    if not isinstance(url, str):
        raise ValueError("tourism_capture_requested_url_missing")
    return SourceCapture("tourism", url, body, digest, metadata["observed_at"],
                         metadata["status_code"], metadata.get("content_type", "text/html"),
                         "offline", metadata.get("tls_verification", "unverified"),
                         "owner_historical_raw_capture", metadata.get("url") or url)
