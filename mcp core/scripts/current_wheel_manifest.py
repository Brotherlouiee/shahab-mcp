"""Fail-closed identity check for the explicitly selected Core Wheel."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Single explicit selection for the PR checkout. Never discover versions from dist.
CURRENT_VERSION = "0.2.6"
MANIFEST = ROOT / "reports" / "G05-CORE-026-STABILIZATION" / f"wheel-{CURRENT_VERSION}-manifest.json"
LOCK = ROOT / f"requirements-{CURRENT_VERSION}.lock"
WHEEL_SHA256 = "e3f3ac79834c4f6287fa591267307699746a01f0da422a80437428817978dc00"
LOCK_SHA256 = "b8f3ec9803a244e29698049b90a88b81fe13cd25062710c7e2734380350c42c0"


def previous_wheel():
    """Only for a verified explicit 0.2.5 pin or historical integrity checks."""
    name = "shahab_mcp_core-0.2.5-py3-none-any.whl"
    wheel = ROOT / "dist" / name
    manifest = ROOT / "reports/TASK-4.1-P4-REMAINING-STATUS/wheel-0.2.5-manifest.json"
    if (wheel.resolve() != wheel or hashlib.sha256(wheel.read_bytes()).hexdigest() !=
            "4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391"
            or hashlib.sha256(manifest.read_bytes()).hexdigest() != "cfe93ee33687a3533bc8d9755bc12689743ba82715fe02d48000cfea513c043f"):
        raise ValueError("historical_core_wheel_mismatch")
    for lock in ("requirements.lock", "requirements-0.2.5.lock"):
        if hashlib.sha256((ROOT / lock).read_bytes()).hexdigest() != "37294d602fe5b50dde5fea39a2cce2009a01e29b77776934d9a99b17d083570e":
            raise ValueError("historical_core_lock_mismatch")
    return wheel


def approved_wheel() -> tuple[Path, dict[str, object]]:
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        wheel = data["wheel"]
        candidate = data["accepted_candidate"]
        if data["distribution"] != "shahab-mcp-core" or data["version"] != CURRENT_VERSION:
            raise ValueError("stable_candidate_manifest_identity_invalid")
        if candidate != {
            "version": CURRENT_VERSION,
            "wheel_path": wheel["path"],
            "wheel_sha256": wheel["sha256"],
            "mcp_sdk": "2.3.0",
        }:
            raise ValueError("stable_candidate_manifest_drift")
        filename = f"shahab_mcp_core-{CURRENT_VERSION}-py3-none-any.whl"
        path = ROOT / "dist" / filename
        digest = wheel["sha256"]
        size = wheel["size_bytes"]
        if (wheel["filename"] != filename or path.name != filename
                or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
                or type(size) is not int):
            raise ValueError("stable_candidate_manifest_artifact_invalid")
        if wheel["path"] != f"mcp core/dist/{filename}" or path.resolve() != path:
            raise ValueError("stable_candidate_wheel_path_invalid")
        if not path.is_file():
            raise ValueError("stable_candidate_wheel_missing")
        payload = path.read_bytes()
        if len(payload) != size:
            raise ValueError("stable_candidate_wheel_size_mismatch")
        actual = hashlib.sha256(payload).hexdigest()
        if actual != digest or actual != WHEEL_SHA256:
            raise ValueError("stable_candidate_wheel_sha256_mismatch")
        if (LOCK.resolve() != LOCK or data["lock"] != {
            "path": f"mcp core/{LOCK.name}", "sha256": LOCK_SHA256, "size_bytes": LOCK.stat().st_size
        } or hashlib.sha256(LOCK.read_bytes()).hexdigest() != LOCK_SHA256):
            raise ValueError("stable_candidate_lock_mismatch")
        from email.parser import BytesParser
        from zipfile import ZipFile
        with ZipFile(path) as archive:
            metadata = BytesParser().parsebytes(archive.read(
                f"shahab_mcp_core-{CURRENT_VERSION}.dist-info/METADATA"))
        requires = sorted(r.replace(" ", "") for r in metadata.get_all("Requires-Dist", []))
        pins = LOCK.read_text(encoding="utf-8").splitlines()
        if (metadata["Name"] != data["distribution"] or metadata["Version"] != CURRENT_VERSION
                or requires != sorted(data["dependencies"]) or "mcp==2.3.0" not in requires
                or not set(requires).issubset(pins)):
            raise ValueError("stable_candidate_metadata_mismatch")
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
