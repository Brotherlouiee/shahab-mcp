"""Evidence-bound configured public GET candidates; no JavaScript execution."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import re
from urllib.parse import urlsplit


def validate_configured_gets(recipes, root, domains):
    """Validate neutral source facts; only the separately signed Host may dispatch."""
    from .discovery import _safe_observation, _sensitive
    if not isinstance(recipes, list):
        raise ValueError("invalid_configured_gets")
    seen = set()
    for r in recipes:
        if not isinstance(r, dict) or set(r) != {
            "config_url", "base_key", "base_url", "operation_path", "query_mode", "script_proofs"
        }:
            raise ValueError("invalid_configured_get")
        config, base, path = r["config_url"], r["base_url"], r["operation_path"]
        if not all(isinstance(v, str) for v in (config, base, path, r["base_key"])):
            raise ValueError("invalid_configured_get")
        if (not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", r["base_key"]) or _sensitive(r["base_key"])
                or _safe_observation(config, root, domains) != (config, True)
                or not urlsplit(config).path.lower().endswith(".json")
                or urlsplit(config).query or urlsplit(base).query or urlsplit(base).fragment
                or _safe_observation(base, root, domains) != (base, True)
                or not re.fullmatch(r"/[A-Za-z0-9._/-]+", path)
                or "//" in path or any(p in (".", "..") for p in path.split("/"))
                or r["query_mode"] not in ("none", "observed_unix_ms")):
            raise ValueError("invalid_configured_get")
        endpoint = base.rstrip("/") + path
        if _safe_observation(endpoint, root, domains) != (endpoint, True) or endpoint in seen:
            raise ValueError("invalid_configured_get")
        seen.add(endpoint)
        proofs = r["script_proofs"]
        if not isinstance(proofs, list) or not proofs:
            raise ValueError("invalid_configured_get_proofs")
        urls = set()
        for proof in proofs:
            if (not isinstance(proof, dict) or set(proof) != {"url", "sha256", "literals"}
                    or not isinstance(proof["url"], str)
                    or _safe_observation(proof["url"], root, domains) != (proof["url"], True)
                    or not urlsplit(proof["url"]).path.lower().endswith((".js", ".mjs"))
                    or proof["url"] in urls or not isinstance(proof["sha256"], str)
                    or not re.fullmatch(r"[a-f0-9]{64}", proof["sha256"])
                    or not isinstance(proof["literals"], list) or not proof["literals"]
                    or not all(isinstance(x, str) and x for x in proof["literals"])):
                raise ValueError("invalid_configured_get_proofs")
            urls.add(proof["url"])
    return recipes


def configured_candidates(body, config_url, observed_at, recipes, domains):
    """Expose only the configured key approved for source discovery, not arbitrary JSON."""
    from .discovery import _safe_observation
    from .read_codec import strict_loads
    matching = [r for r in recipes if r["config_url"] == config_url]
    if not matching:
        return [], None
    data = strict_loads(body)
    if not isinstance(data, dict):
        return [], {}
    digest = hashlib.sha256(body).hexdigest()
    rows, fields = [], {}
    for r in matching:
        if data.get(r["base_key"]) != r["base_url"]:
            continue
        fields[r["base_key"]] = r["base_url"]
        url = r["base_url"].rstrip("/") + r["operation_path"]
        if r["query_mode"] == "observed_unix_ms":
            stamp = datetime.fromisoformat(observed_at)
            if stamp.tzinfo is None:
                continue
            url += "?" + str(int(stamp.timestamp() * 1000))
        if _safe_observation(url, config_url, domains) != (url, True):
            continue
        identity = hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        rows.append({"url": url, "eligible": False, "requires_review": True,
                     "kind": "configured_api", "recipe_sha256": identity,
                     "occurrence_id": hashlib.sha256((digest+"\\0configured_api\\0"+identity+"\\0"+url).encode()).hexdigest()[:24]})
    return rows, fields


def configured_origin_only(url, root, recipes):
    """A newly reviewed API origin is not permission to traverse its other URLs."""
    host = urlsplit(url).hostname
    return host != urlsplit(root).hostname and any(host == urlsplit(r["base_url"]).hostname for r in recipes)


def proof_matches(body, proof):
    return hashlib.sha256(body).hexdigest() == proof["sha256"] and all(
        literal.encode("utf-8") in body for literal in proof["literals"])
