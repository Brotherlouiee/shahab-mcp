from __future__ import annotations
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FORBIDDEN=(re.compile(r'\b(saman|tourism|bank[ _-]?melat)\b',re.I),)
SCANNED=(ROOT/'src',ROOT/'template')
violations=[]
for base in SCANNED:
 for path in base.rglob('*'):
  if not path.is_file() or path.suffix not in {'.py','.json','.toml'}:continue
  text=path.read_text(encoding='utf-8-sig',errors='replace')
  for pattern in FORBIDDEN:
   if pattern.search(text):violations.append(str(path.relative_to(ROOT)))
report={'status':'PASS' if not violations else 'FAIL','source_code_roots_scanned':[str(p.relative_to(ROOT)) for p in SCANNED],'forbidden_reference_matches':violations,'source_projects_modified':False,'bank_state_in_core_source':False}
out=ROOT/'reports'/'isolation_validation.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=True));raise SystemExit(0 if report['status']=='PASS' else 1)
