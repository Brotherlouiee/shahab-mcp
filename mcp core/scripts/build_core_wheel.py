from __future__ import annotations
import hashlib, subprocess, sys, tempfile, tomllib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
name, version = project["name"].replace("-", "_"), project["version"]
expected = f"{name}-{version}-py3-none-any.whl"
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
