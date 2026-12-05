"""Write a deterministic SHA-256 manifest for project deliverables."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "PROJECT_FILE_MANIFEST.json"
EXCLUDED = {"PROJECT_FILE_MANIFEST.json"}
SKIP_DIRS = {".venv", "venv", "__pycache__", ".pytest_cache", "build", "*.egg-info"}
rows=[]
for path in sorted(p for p in ROOT.rglob("*") if p.is_file()):
    rel=path.relative_to(ROOT)
    if rel.as_posix() in EXCLUDED or any(part in SKIP_DIRS or part.endswith(".egg-info") for part in rel.parts):
        continue
    if "dist" in rel.parts:
        continue
    data=path.read_bytes()
    rows.append({"path":rel.as_posix(),"size_bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
manifest={"schema_version":1,"project":"bank-tourism-mcp","version":"0.1.0","hash_algorithm":"sha256","files":rows}
MANIFEST.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"manifest_files={len(rows)}")
