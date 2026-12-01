"""Validated, lightweight bank-specific runtime configuration."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

DEFAULT_PROFILE_PATH = Path(__file__).resolve().parent / "data" / "bank_profile.json"


def _route_urls(value):
    if isinstance(value, str):
        if value.startswith("https://"):
            yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from _route_urls(child)
    elif isinstance(value, list):
        for child in value:
            yield from _route_urls(child)


def load_bank_profile(path: str | Path | None = None) -> dict:
    profile_path = Path(path or os.environ.get("SHAHAB_BANK_PROFILE", DEFAULT_PROFILE_PATH)).resolve()
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    required = ("bank_id", "bank_name", "tool_prefix", "official_domains", "base_url",
                "source_routes", "parser_profile", "runtime")
    for key in required:
        if key not in profile:
            raise ValueError(f"bank_profile_missing_{key}")
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,31}", profile["bank_id"]):
        raise ValueError("bank_profile_invalid_bank_id")
    if not re.fullmatch(r"[a-z][a-z0-9]{0,7}", profile["tool_prefix"]):
        raise ValueError("bank_profile_invalid_tool_prefix")
    domains = profile["official_domains"]
    if not isinstance(domains, list) or not domains or any(not isinstance(x, str) or not x for x in domains):
        raise ValueError("bank_profile_invalid_official_domains")
    base = urlsplit(profile["base_url"])
    if base.scheme != "https" or base.hostname not in domains or base.username or base.password:
        raise ValueError("bank_profile_base_url_outside_official_domains")
    runtime = profile["runtime"]
    namespace = runtime.get("state_namespace", profile["bank_id"])
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", namespace):
        raise ValueError("bank_profile_invalid_state_namespace")
    for key in ("fixture_html", "fixture_metadata"):
        value = runtime.get(key)
        if value is not None and (Path(value).name != value or value in {".", ".."}):
            raise ValueError(f"bank_profile_invalid_{key}")
    capture_dir = Path(runtime.get("capture_directory", "evidence/raw"))
    if capture_dir.is_absolute() or ".." in capture_dir.parts:
        raise ValueError("bank_profile_invalid_capture_directory")
    id_scheme = runtime.get("id_scheme", "bank_scoped_v1")
    if id_scheme not in {"legacy_url_v1", "bank_scoped_v1"}:
        raise ValueError("bank_profile_invalid_id_scheme")
    for route in _route_urls(profile["source_routes"]):
        parsed = urlsplit(route)
        if parsed.scheme != "https" or parsed.hostname not in domains or parsed.username or parsed.password:
            raise ValueError("bank_profile_source_route_outside_official_domains")
    profile["profile_path"] = str(profile_path)
    profile["state_namespace"] = namespace
    profile["id_scheme"] = id_scheme
    return profile


PROFILE = load_bank_profile()
BANK_ID = PROFILE["bank_id"]
BANK_NAME = PROFILE["bank_name"]
TOOL_PREFIX = PROFILE["tool_prefix"]
OFFICIAL_DOMAINS = frozenset(PROFILE["official_domains"])


def entity_id(value: str, bank_id: str | None = None, id_scheme: str | None = None, length: int = 20) -> str:
    selected_bank = bank_id or BANK_ID
    scheme = id_scheme or PROFILE["id_scheme"]
    material = value if scheme == "legacy_url_v1" else f"{selected_bank}\0{value}"
    return sha256(material.encode("utf-8")).hexdigest()[:length]