from __future__ import annotations
import hashlib, subprocess, sys, tempfile, tomllib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
name, version = project["name"].replace("-", "_"), project["version"]
expected = f"{name}-{version}-py3-none-any.whl"
if sys.argv[1:] == ["--candidate"]:
    import json
    from importlib.metadata import version as installed_version
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from post_candidate import MANIFEST, WHEEL, inputs, manifest

    if (sys.version_info[:2] != (3, 12) or installed_version("setuptools") != "84.2.1"
            or WHEEL.name != expected):
        raise SystemExit("Candidate requires Python 3.12, setuptools 84.2.1 and exact project version")
    builds = []
    for _ in range(2):
        with tempfile.TemporaryDirectory(prefix="core-candidate-") as temp:
            work = Path(temp)
            for path in inputs():
                target = work / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
            subprocess.run([sys.executable, "-I", "-m", "pip", "wheel", "--no-index",
                            "--no-deps", "--no-build-isolation", "--wheel-dir", temp, "."],
                           cwd=work, check=True, env=dict(os.environ, SOURCE_DATE_EPOCH="0"))
            builds.append((work / expected).read_bytes())
            print("build", len(builds), hashlib.sha256(builds[-1]).hexdigest())
    if builds[0] != builds[1]:
        raise SystemExit("Candidate builds differ")
    if WHEEL.exists() and WHEEL.read_bytes() != builds[0]:
        raise SystemExit("Refusing to overwrite an existing version with different bytes")
    if not WHEEL.exists():
        with WHEEL.open("xb") as out:
            out.write(builds[0])
    data = manifest()
    if MANIFEST.exists() and json.loads(MANIFEST.read_bytes()) != data:
        raise SystemExit("Candidate manifest differs")
    if not MANIFEST.exists():
        with MANIFEST.open("x", encoding="utf-8", newline="\n") as out:
            print(json.dumps(data, indent=2), file=out)
    raise SystemExit(0)

if sys.argv[1:] or version != "0.2.6":
    raise SystemExit("Use --candidate for the explicit test build")
with tempfile.TemporaryDirectory(prefix="core-wheel-") as temp:
    env = dict(os.environ)
    env.setdefault("SOURCE_DATE_EPOCH", "0")
    subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", temp, str(ROOT)], check=True, env=env)
    built = Path(temp) / expected
    if not built.is_file():
        raise RuntimeError(f"Expected wheel not built: {expected}")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    output = dist / expected
    if output.exists() and output.read_bytes() != built.read_bytes():
        raise RuntimeError("Refusing to overwrite an existing version with different bytes; bump version")
    output.write_bytes(built.read_bytes())
    print(f"wheel={output}\nsha256={hashlib.sha256(output.read_bytes()).hexdigest()}")
