from __future__ import annotations
import csv,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'PROJECT_FILE_MANIFEST.csv'
EXCLUDE={'.venv','.git','__pycache__','.pytest_cache','build','*.egg-info'}
rows=[]
for p in ROOT.rglob('*'):
 if not p.is_file() or p==OUT or p.suffix.lower()=='.zip' or p.name=='PACKAGE_SHA256.txt' or p.name.endswith(('.pyc','.tmp')):continue
 rel=p.relative_to(ROOT)
 if any(part in EXCLUDE or part.endswith('.egg-info') for part in rel.parts):continue
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 rows.append((rel.as_posix(),p.stat().st_size,h))
with OUT.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['relative_path','size_bytes','sha256']);w.writerows(sorted(rows))
print(f'manifest={OUT} entries={len(rows)}')

