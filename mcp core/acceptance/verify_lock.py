"""Compare a resolved == lock to installed distributions without changing the environment."""
from __future__ import annotations

import importlib.metadata
import json
import re
import sys
from pathlib import Path


def canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def applicable(marker: str) -> bool:
    marker = marker.strip()
    if not marker:
        return True
    match = re.fullmatch(r"sys_platform\s*==\s*['\"]([^'\"]+)['\"]", marker)
    if not match:
        raise ValueError("unsupported_lock_marker")
    return sys.platform == match.group(1)


def verify(path: Path) -> dict:
    expected = {}
    for line_number, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        requirement, separator, marker = line.partition(";")
        match = re.fullmatch(r"\s*([A-Za-z0-9_.-]+)\s*==\s*([^\s]+)\s*", requirement)
        if not match:
            raise ValueError(f"lock_entry_must_be_exact_pin:line_{line_number}")
        if applicable(marker if separator else ""):
            expected[canonical(match.group(1))] = (match.group(1), match.group(2))
    mismatches = []
    for normalized, (name, version) in expected.items():
        try:
            actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            actual = None
        if actual != version:
            mismatches.append({"distribution": name, "expected": version, "actual": actual})
    return {"status": "PASS" if not mismatches else "FAIL", "checked": len(expected), "mismatches": mismatches}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_lock.py requirements.lock")
    try:
        result = verify(Path(sys.argv[1]))
    except Exception as exc:
        print(json.dumps({"status": "INVALID", "error": type(exc).__name__}))
        raise SystemExit(2)
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result["status"] == "PASS" else 1)
