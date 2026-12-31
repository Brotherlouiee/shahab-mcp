"""Native Chromium declarative read-only guard, not an HTTP grant or provider.

The Worker must also have actual per-event Host admission, wire accounting and
receipt. Static browser rules independently deny unsafe methods/resources on
an already-connected origin, without accessing cookies or request content.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .ordinary_browser_policy import validate_ordinary_browser_policy

_DNR_TYPES = {
    "Document": ("main_frame", "sub_frame"),
    "Stylesheet": ("stylesheet",),
    "Script": ("script",),
    "Image": ("image",),
    "Font": ("font",),
    "XHR": ("xmlhttprequest",),
    "Fetch": ("xmlhttprequest",),
}
# Public extension identity only; no private signing key was saved.
_GUARD_PUBLIC_KEY = "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAqgiemf2eh+pjV4MqlR5uF0ahq3wmpHXwthCzyJXeWYc9PsyAVKHpZOd7VQtPkJDkawjgWct0tV7Sakw3sgZfIiV/0TrzcK2YCGbXy6VWtfH4I8zHyxOxx4qbnxdcd368XzAqv8Wm0PXiWUOGteP6YMvlVvJ0cnVYgtR06pE8rYfW30K/j1axvuWDWdU7uwoV7Lhwn9NNO8Irh4HEUcE6eLIsY3gTIgyDXNtYHy4rRaV79qcJKDNMXlXbH6utJ8w3qkdICFA2wRPdpc8saXG8+sYIzQ+XaXk0xcfEr39mGgRLM/290uDx8qhA3pfNehp4uaJBBqJthvKy63pGqK9+gQIDAQAB"
GUARD_EXTENSION_ID = "lecjnfdfjgbpphffdagclhleibhpmldj"
GUARD_VERIFICATION_URL = f"chrome-extension://{GUARD_EXTENSION_ID}/verify.html"
_VERIFY_HTML = b'<!doctype html><meta charset="utf-8"><body><script src="verify.js"></script></body>'
_VERIFY_JS = b"""(async()=>{try{const enabled=await chrome.declarativeNetRequest.getEnabledRulesets();
const bytes=await (await fetch(chrome.runtime.getURL('rules.json'))).arrayBuffer();
const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
document.body.textContent=JSON.stringify({id:chrome.runtime.id,enabled,digest:hash});}
catch(e){document.body.textContent='{"error":"guard_unverified"}';}})();"""


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _manifest():
    return {
        "manifest_version": 3, "name": "Shahab ordinary browser request guard", "version": "1.0",
        "key": _GUARD_PUBLIC_KEY, "permissions": ["declarativeNetRequest"],
        "declarative_net_request": {"rule_resources": [
            {"id": "signed_context", "enabled": True, "path": "rules.json"}
        ]},
    }


def _rules_for(origin, path_rules):
    # Explicitly block main_frame as DNR default excludes it; deny all other
    # resources with a separate catchall. Higher priority allows exact rules.
    out = [
        {"id": 1, "priority": 1, "action": {"type": "block"},
         "condition": {"urlFilter": "*", "resourceTypes": ["main_frame"]}},
        {"id": 2, "priority": 1, "action": {"type": "block"},
         "condition": {"urlFilter": "*", "excludedResourceTypes": ["main_frame"]}},
    ]
    for path, names, types, methods in path_rules:
        pattern = "^" + re.escape(origin + path)
        if names:
            keys = "(?:" + "|".join(re.escape(n) for n in names) + ")"
            pair = keys + "=[^&#;]*"
            pattern += r"(?:\?" + pair + "(?:&" + pair + ")*)?"
        pattern += "$"
        out.append({
            "id": len(out) + 1, "priority": 2, "action": {"type": "allow"},
            "condition": {"regexFilter": pattern, "isUrlFilterCaseSensitive": True,
                          "requestMethods": sorted(set(m.lower() for m in methods)),
                          "resourceTypes": sorted(set(types))},
        })
    return out


@dataclass(frozen=True, slots=True, repr=False)
class NativeGuardPlan:
    authority_sha256: str
    manifest_bytes: bytes
    rules_bytes: bytes
    rules_sha256: str

    def __repr__(self):
        return "<ordinary-browser native guard redacted>"

    def __reduce_ex__(self, protocol):
        raise TypeError("ordinary_browser_guard_not_serializable")


def compile_native_guard(scope: dict, *, verified_scope_sha256: str) -> NativeGuardPlan:
    """Bind exact signed scope digest; this alone is not signature verification."""
    try:
        root = scope["initial_url"]
        domain = urlsplit(root).hostname
        checked = validate_ordinary_browser_policy(scope, root, {domain})
        actual = hashlib.sha256(_encode(checked)).hexdigest()
        if checked is None or actual != verified_scope_sha256:
            raise ValueError()
        rows = []
        for entry in checked["navigation_rules"]:
            rows.append((entry["path"], entry["allowed_query_names"], _DNR_TYPES["Document"], ("GET",)))
        for entry in checked["resource_rules"]:
            native = []
            for kind in entry["resource_types"]:
                # Native other is deliberately not granted without a proven
                # exact category. Fail closed rather than broaden the policy.
                if kind not in _DNR_TYPES or kind == "Document":
                    raise ValueError()
                native.extend(_DNR_TYPES[kind])
            rows.append((entry["path"], entry["allowed_query_names"], native, entry["methods"]))
        rules = _encode(_rules_for(checked["origin"], rows))
        return NativeGuardPlan(actual, _encode(_manifest()), rules, hashlib.sha256(rules).hexdigest())
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError):
        raise ValueError("ordinary_browser_native_guard_unverified") from None


def materialize_native_guard(plan: NativeGuardPlan, directory: Path) -> None:
    """Trusted empty tmpfs directory only; caller independently verifies tmpfs.
    Files created exclusively, never a dynamic or externally supplied script.
    """
    if (type(plan) is not NativeGuardPlan or not isinstance(directory, Path)
            or not directory.is_absolute() or directory.is_symlink() or directory.resolve() != directory
            or not directory.is_dir() or any(directory.iterdir())
            or plan.manifest_bytes != _encode(_manifest())
            or hashlib.sha256(plan.rules_bytes).hexdigest() != plan.rules_sha256):
        raise ValueError("ordinary_browser_native_guard_unverified")
    for name, payload in (("manifest.json", plan.manifest_bytes), ("rules.json", plan.rules_bytes),
                          ("verify.html", _VERIFY_HTML), ("verify.js", _VERIFY_JS)):
        target = directory / name
        with target.open("xb") as stream:
            stream.write(payload)
        target.chmod(0o400)


def verify_native_guard_report(plan: NativeGuardPlan, report: str) -> bool:
    try:
        actual = json.loads(report)
        return (type(plan) is NativeGuardPlan and type(actual) is dict
                and set(actual) == {"id", "enabled", "digest"} and actual["id"] == GUARD_EXTENSION_ID
                and actual["enabled"] == ["signed_context"] and actual["digest"] == plan.rules_sha256)
    except (TypeError, ValueError, KeyError):
        return False
