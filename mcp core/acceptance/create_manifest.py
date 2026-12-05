"""Build the G03 deliverable SHA-256 list and ZIP without including runtime state."""
from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path


def main() -> None:
    acceptance = Path(__file__).resolve().parent
    root = acceptance.parents[1]
    manifest_path = acceptance / "MANIFEST_SHA256.txt"
    archive_path = acceptance / "SHAHAB-MCP-ACCEPTANCE-HARNESS-G03.zip"
    paths = []
    for path in sorted(acceptance.rglob("*")):
        rel = path.relative_to(root)
        if not path.is_file() or path in {manifest_path, archive_path} or path.name.startswith("SHAHAB-MCP-ACCEPTANCE-HARNESS-") and path.suffix == ".zip":
            continue
        if "__pycache__" in rel.parts or path.suffix in {".pyc", ".pyo"}:
            continue
        paths.append(path)
    for extra in (root / ".gitignore", root / ".github/workflows/acceptance-harness.yml"):
        if extra.is_file():
            paths.append(extra)
    paths = sorted(set(paths))
    lines = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}" for path in paths]
    manifest_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(root).as_posix())
        archive.write(manifest_path, manifest_path.relative_to(root).as_posix())


if __name__ == "__main__":
    main()
