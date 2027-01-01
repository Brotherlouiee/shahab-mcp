"""Signed ordinary-browser policy shape; no browser spawn or network authority.

Every context has one reviewed origin and immutable public IP, and explicit
HTTP and encrypted transport budgets. Host must verify signature, actual public
DNS/peer, OCI identity, current SessionV2 and per-request CDP evidence before I/O.
"""
from __future__ import annotations

from datetime import datetime
from urllib.parse import urlsplit

from .public_navigation import PublicNavigationRule, PublicNavigationScope, _public_pin, _sha256

_RESOURCE_TYPES = frozenset({"Document", "Stylesheet", "Script", "Image", "Font", "XHR", "Fetch", "Manifest", "Other"})
_WORKER_FIELDS = frozenset({"image_id", "chromium_sha256", "seccomp_sha256", "uid", "gid", "memory_bytes",
                            "pids_limit", "cpu_nanos", "tmpfs_bytes", "shm_bytes"})


def validate_ordinary_browser_policy(policy, root: str, domains: set[str]) -> dict | None:
    """Validate exact signed scope without creating a grant or reading secrets."""
    if policy is None:
        return None
    if type(policy) is not dict or set(policy) != {
        "origin", "initial_url", "public_ip", "approved_at", "expires_at",
        "navigation_rules", "resource_rules", "worker", "wire_budget",
    }:
        raise ValueError("ordinary_browser_policy_invalid")
    try:
        origin = policy["origin"]
        parsed = urlsplit(root)
        if (origin != f"https://{parsed.hostname}" or parsed.hostname not in domains
                or policy["initial_url"] != root or not _public_pin(policy["public_ip"])):
            raise ValueError("origin/pin")
        approved = datetime.fromisoformat(policy["approved_at"])
        expires = datetime.fromisoformat(policy["expires_at"])
        if approved.utcoffset() is None or expires.utcoffset() is None or expires <= approved:
            raise ValueError("lifetime")
        navigation = []
        raw = policy["navigation_rules"]
        if type(raw) is not list or not raw:
            raise ValueError("navigation")
        for entry in raw:
            if type(entry) is not dict or set(entry) != {"path", "allowed_query_names"} or type(entry["allowed_query_names"]) is not list:
                raise ValueError("navigation entry")
            navigation.append(PublicNavigationRule(entry["path"], tuple(entry["allowed_query_names"])))
        # Placeholder digest is only a structural validation. It is never an
        # admission or receipt. Host binds the actual verified signed digest.
        scope = PublicNavigationScope("0" * 64, origin, tuple(navigation), approved.timestamp(), expires.timestamp())
        scope._check_url(root)
        resources = policy["resource_rules"]
        if type(resources) is not list:
            raise ValueError("resources")
        seen = set()
        for entry in resources:
            if (type(entry) is not dict or set(entry) != {"path", "allowed_query_names", "resource_types", "methods"}
                    or type(entry["allowed_query_names"]) is not list
                    or type(entry["resource_types"]) is not list or not entry["resource_types"]
                    or type(entry["methods"]) is not list or not entry["methods"]
                    or len(set(entry["resource_types"])) != len(entry["resource_types"])
                    or len(set(entry["methods"])) != len(entry["methods"])
                    or not set(entry["resource_types"]) <= _RESOURCE_TYPES - {"Document"}
                    or not set(entry["methods"]) <= {"GET", "OPTIONS"}):
                raise ValueError("resource entry")
            rule = PublicNavigationRule(entry["path"], tuple(entry["allowed_query_names"]))
            for resource in entry["resource_types"]:
                for method in entry["methods"]:
                    key = (rule.path, resource, method)
                    if key in seen:
                        raise ValueError("duplicated rule")
                    seen.add(key)
        worker = policy["worker"]
        if (type(worker) is not dict or set(worker) != _WORKER_FIELDS
                or not isinstance(worker["image_id"], str) or not worker["image_id"].startswith("sha256:")
                or not _sha256(worker["image_id"][7:]) or not _sha256(worker["chromium_sha256"])
                or not _sha256(worker["seccomp_sha256"])
                or any(type(worker[key]) is not int or worker[key] <= 0
                       for key in _WORKER_FIELDS - {"image_id", "chromium_sha256", "seccomp_sha256"})):
            raise ValueError("worker")
        wire = policy["wire_budget"]
        if (type(wire) is not dict or set(wire) != {"total_bytes", "per_connection_bytes"}
                or any(type(value) is not int or value <= 0 for value in wire.values())
                or wire["per_connection_bytes"] > wire["total_bytes"]):
            raise ValueError("wire budget")
    except (TypeError, ValueError, KeyError, AttributeError) as exc:
        raise ValueError("ordinary_browser_policy_invalid") from exc
    # Detached signed JSON shape; do not pick a URL/peer or construct requests.
    return {
        **policy,
        "navigation_rules": [{"path": x["path"], "allowed_query_names": list(x["allowed_query_names"])} for x in raw],
        "resource_rules": [{**x, "allowed_query_names": list(x["allowed_query_names"]),
                            "resource_types": list(x["resource_types"]), "methods": list(x["methods"])} for x in resources],
        "worker": dict(worker), "wire_budget": dict(wire),
    }

def ordinary_browser_allows_request(policy: dict, url: str, method: str, resource_type: str) -> bool:
    """Pure exact rule check. Does not admit or authorize a network request."""
    try:
        approved = datetime.fromisoformat(policy["approved_at"]).timestamp()
        expires = datetime.fromisoformat(policy["expires_at"]).timestamp()
        if resource_type == "Document":
            if method != "GET":
                return False
            entries = policy["navigation_rules"]
        else:
            entries = [r for r in policy["resource_rules"]
                       if resource_type in r["resource_types"] and method in r["methods"]]
        for entry in entries:
            rule = PublicNavigationRule(entry["path"], tuple(entry["allowed_query_names"]))
            scope = PublicNavigationScope("0" * 64, policy["origin"], (rule,), approved, expires)
            try:
                scope._check_url(url)
                return True
            except ValueError:
                continue
        return False
    except (TypeError, ValueError, KeyError, AttributeError):
        return False
