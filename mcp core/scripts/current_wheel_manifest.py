"""Fail-closed identity check for the approved stable Core Wheel."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "reports" / "TASK-4.1-P4-REMAINING-STATUS" / "wheel-0.2.5-manifest.json"


def approved_wheel() -> tuple[Path, dict[str, object]]:
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        wheel = data["wheel"]
        candidate = data["accepted_candidate"]
        if data["distribution"] != "shahab-mcp-core" or data["version"] != "0.2.5":
            raise ValueError("stable_candidate_manifest_identity_invalid")
        if candidate != {
            "version": "0.2.5",
            "wheel_path": wheel["path"],
            "wheel_sha256": wheel["sha256"],
            "mcp_sdk": "2.3.0",
        }:
            raise ValueError("stable_candidate_manifest_drift")
        path = (ROOT.parent / wheel["path"]).resolve()
        filename = "shahab_mcp_core-0.2.5-py3-none-any.whl"
        digest = wheel["sha256"]
        size = wheel["size_bytes"]
        if (wheel["filename"] != filename or path.name != filename
                or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
                or type(size) is not int):
            raise ValueError("stable_candidate_manifest_artifact_invalid")
        if not path.is_file():
            raise ValueError("stable_candidate_wheel_missing")
        payload = path.read_bytes()
        if len(payload) != size:
            raise ValueError("stable_candidate_wheel_size_mismatch")
        actual = hashlib.sha256(payload).hexdigest()
        if actual != digest:
            raise ValueError("stable_candidate_wheel_sha256_mismatch")
        return path, data
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError(f"stable_candidate_manifest_invalid:{type(exc).__name__}") from exc


def verify_current_wheel(path: Path) -> dict[str, object]:
    approved, data = approved_wheel()
    candidate = data["accepted_candidate"]
    resolved = path.resolve()
    if resolved != approved:
        raise ValueError("wheel_path_not_manifest_approved")
    return {
        "distribution": data["distribution"],
        "version": data["version"],
        "filename": approved.name,
        "size_bytes": approved.stat().st_size,
        "sha256": candidate["wheel_sha256"],
        "path": approved,
    }
