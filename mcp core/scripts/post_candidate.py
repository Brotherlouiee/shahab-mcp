"""Explicit development candidate identity. Never used by stable installation selectors."""
from hashlib import sha256
from pathlib import Path
import tomllib
import re

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.dev[0-9]+", VERSION):
    raise ValueError("explicit development candidate required")
MANIFEST = ROOT / "reports/POST-READ-UNIFIED" / f"wheel-{VERSION}-manifest.json"
WHEEL = ROOT / "dist" / f"shahab_mcp_core-{VERSION}-py3-none-any.whl"
LOCK = ROOT / f"requirements-{VERSION}.lock"


def describe(path):
    if path.resolve() != path:
        raise ValueError("candidate path mismatch")
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT.parent).as_posix(), sha256=sha256(data).hexdigest(),
                size_bytes=len(data))


def inputs():
    source = ROOT / "src/shahab_mcp_core"
    runtime_scripts = [ROOT / "scripts" / name for name in ("post_candidate.py", "build_core_wheel.py",
        "run_post_candidate.py", "test_host_authority.py", "resource_runtime.py",
        "resource_gate.py", "resource_verify.py", "resource_reconcile.py")]
    return [ROOT / "pyproject.toml", ROOT / "LICENSE", ROOT / "requirements-browser-render.lock", ROOT / "requirements-ocr-windows-5.5.6.json", ROOT / "requirements-ocr-onnx.lock", ROOT / "scripts/prepare_persian_ocr_models.py", *runtime_scripts, *sorted(
        (p for p in source.rglob("*") if p.is_file() and p.suffix in {".py", ".json"}),
        key=lambda p: p.as_posix())]


def manifest():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    if (project["project"]["version"] != VERSION or
            project["build-system"]["requires"] != ["setuptools==84.2.1"] or
            LOCK.read_bytes().splitlines()[2:] != (ROOT / "requirements-0.2.6.lock").read_bytes().splitlines()[2:]):
        raise ValueError("unexpected candidate build inputs")
    return dict(distribution=project["project"]["name"], version=VERSION,
                status="CANDIDATE_PENDING_OWNER", legacy_lock=describe(ROOT / "scripts/requirements-post-legacy.lock"),
                format_lock=describe(ROOT / "scripts/requirements-post-formats.lock"),
                optional_lock=describe(ROOT / "scripts/requirements-post-optional-v2.lock"), wheel=describe(WHEEL), lock=describe(LOCK),
                dependencies=project["project"]["dependencies"],
                build=dict(python="3.12", backend=project["build-system"], source_date_epoch=0,
                           inputs=[describe(p) for p in inputs()]))
