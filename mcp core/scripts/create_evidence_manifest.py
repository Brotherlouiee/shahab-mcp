from __future__ import annotations
import csv,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence'/'EVIDENCE_MANIFEST.csv';rows=[]
for body in ROOT.rglob('*.body'):
 if any(part in {'.venv','__pycache__'} for part in body.parts):continue
 meta_path=body.with_suffix('.json')
 try:meta=json.loads(meta_path.read_text(encoding='utf-8'))
 except (OSError,ValueError):meta={}
 digest=hashlib.sha256(body.read_bytes()).hexdigest()
 rows.append((body.relative_to(ROOT).as_posix(),body.stat().st_size,digest,meta.get('url') or meta.get('requested_url',''),meta.get('observed_at',''),meta.get('freshness','offline'),meta.get('tls_verification','fixture_not_live_tls')))
with OUT.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['relative_path','size_bytes','sha256','source_url','observed_at','freshness','tls_status']);w.writerows(sorted(rows))
print(f'evidence_manifest={OUT} entries={len(rows)}')
