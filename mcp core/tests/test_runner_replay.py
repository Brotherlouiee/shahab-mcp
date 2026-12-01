from __future__ import annotations
import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

class AcceptanceRunnerTests(unittest.TestCase):
 def test_copied_runner_with_independent_raw_replay(self):
  root=Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as td:
   project=Path(td);(project/'config').mkdir();(project/'replay').mkdir()
   core={'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample Bank','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{'services':['https://bank.example.test/services']},'category_routes':{},'selectors':{'service_card':'.card','service_title':'h2','service_link':'a'},'runtime':{'state_dir':'state','evidence_dir':'evidence','replay_directory':'replay'}}
   (project/'config'/'bank_profile.json').write_text(json.dumps(core),encoding='utf-8')
   captures=[('services',b'<main><div class="card"><h2>Public loan information</h2><a href="https://bank.example.test/loan">Details</a></div></main>'),('loan',b'<main><h1>Public loan information</h1><p>Eligibility and documents are listed.</p></main>')]
   for name,body in captures:
    url='https://bank.example.test/'+('services' if name=='services' else 'loan');digest=hashlib.sha256(body).hexdigest()
    meta={'requested_url':url,'url':url,'status_code':200,'content_type':'text/html','response_bytes':len(body),'sha256':digest,'observed_at':'2026-11-30T00:00:00+00:00'}
    (project/'replay'/f'{name}.json').write_text(json.dumps(meta),encoding='utf-8');(project/'replay'/f'{name}.body').write_bytes(body)
   acceptance={'bank_name':'Synthetic fixture bank','official_domains':['bank.example.test'],'tool_prefix':'sample','mcp_command':'${PYTHON}','mcp_args':['-m','shahab_mcp_core','--profile','${PROJECT_ROOT}/config/bank_profile.json'],'project_root':str(project),'state_dir':'${PROJECT_ROOT}/runner-state','families':['services'],'expected_tool_count':15,'family_content_assertions':[{'family':'services','list_assertions':[{'path':'data.services','op':'non_empty'}],'detail_assertions':[{'path':'data.text','op':'contains','expected':'Eligibility'}]}]}
   profile=project/'acceptance.json';profile.write_text(json.dumps(acceptance),encoding='utf-8');out=project/'acceptance-result.json'
   env=dict(os.environ);env['PYTHONPATH']=str(root/'src')
   proc=subprocess.run([sys.executable,str(root/'scripts'/'run_profile_acceptance.py'),'--profile',str(profile),'--output',str(out)],capture_output=True,text=True,timeout=40,env=env)
   self.assertEqual(proc.returncode,0,msg=proc.stderr+proc.stdout)
   report=json.loads(out.read_text(encoding='utf-8'));self.assertEqual(report['summary']['status'],'PASS');self.assertEqual(report['summary']['families_passed'],1);self.assertEqual(report['summary']['content_assertions_passed'],2);self.assertEqual(report['negative_cases'][0]['passed'],True)
   self.assertEqual(report['scenarios'][0]['sources'][0]['freshness'],'offline')
if __name__=='__main__':unittest.main(verbosity=2)
