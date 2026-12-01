from __future__ import annotations
import hashlib,json,subprocess,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'reports'/'synthetic_acceptance'; CONFIG=LAB/'config'; REPLAY=LAB/'replay'; EVIDENCE=LAB/'evidence'

def main():
 for d in (CONFIG,REPLAY,EVIDENCE):d.mkdir(parents=True,exist_ok=True)
 bank={"schema_version":1,"bank_id":"synthetic_bank","bank_name":"Synthetic Public Bank","tool_prefix":"synbank","official_domains":["bank.example.test"],"base_url":"https://bank.example.test/","source_routes":{"services":["https://bank.example.test/services"]},"category_routes":{},"selectors":{"service_card":".card","service_title":"h2","service_link":"a"},"runtime":{"state_dir":"state","evidence_dir":"evidence","replay_directory":"replay","cache_ttl_seconds":0}}
 (CONFIG/'bank_profile.json').write_text(json.dumps(bank,ensure_ascii=False,indent=2),encoding='utf-8')
 bodies={"services":b'<main><div class="card"><h2>Public loan information</h2><a href="https://bank.example.test/loan">Details</a></div></main>',"loan":b'<main><h1>Public loan information</h1><p>Eligibility and documents are listed.</p><table><tr><th>Requirement</th></tr><tr><td>Identity document</td></tr></table></main>'}
 for slug,body in bodies.items():
  url=f'https://bank.example.test/{slug}';digest=hashlib.sha256(body).hexdigest();meta={"requested_url":url,"url":url,"status_code":200,"content_type":"text/html","response_bytes":len(body),"sha256":digest,"observed_at":datetime.now(timezone.utc).isoformat(),"tls_verification":"fixture_not_live_tls","freshness":"offline"}
  (REPLAY/f'{slug}.body').write_bytes(body);(REPLAY/f'{slug}.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
 acceptance={"bank_name":"Synthetic Public Bank","official_domains":["bank.example.test"],"tool_prefix":"synbank","mcp_command":"${PYTHON}","mcp_args":["-m","shahab_mcp_core","--profile","${PROJECT_ROOT}/config/bank_profile.json"],"project_root":str(LAB),"state_dir":"${PROJECT_ROOT}/runner-state","families":["services"],"expected_tool_count":15,"family_content_assertions":[{"family":"services","list_assertions":[{"path":"data.services","op":"non_empty"}],"detail_assertions":[{"path":"data.text","op":"contains","expected":"Eligibility"},{"path":"data.tables","op":"non_empty"}]}]}
 profile=LAB/'acceptance_profile.json';profile.write_text(json.dumps(acceptance,ensure_ascii=False,indent=2),encoding='utf-8')
 out=EVIDENCE/'acceptance_report.json';proc=subprocess.run([sys.executable,str(ROOT/'scripts'/'run_profile_acceptance.py'),'--profile',str(profile),'--output',str(out)],capture_output=True,text=True,timeout=60)
 (EVIDENCE/'runner_stdout.txt').write_text(proc.stdout,encoding='utf-8');(EVIDENCE/'runner_stderr.txt').write_text(proc.stderr,encoding='utf-8')
 summary=json.loads(out.read_text(encoding='utf-8'))['summary'] if out.exists() else None
 print(json.dumps({"returncode":proc.returncode,"summary":summary,"evidence":str(EVIDENCE)},ensure_ascii=False))
 if proc.returncode or not summary or summary['status']!='PASS':raise SystemExit(1)
if __name__=='__main__':main()

