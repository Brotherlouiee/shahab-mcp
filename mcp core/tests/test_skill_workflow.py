from __future__ import annotations
import json, subprocess, sys, tempfile, unittest, hashlib
from importlib.metadata import version as installed_version
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from run_20q_acceptance import validate_plan, validate_scores, resolve, reference_core_wheel, _is_within_prefix, TOOLS, DIMS
import current_wheel_manifest
from lookup_knowledge import lookup, DOCS, GRAPHS, MANIFEST, sha

def plan():
 return {'status':'APPROVED','approval_ref':'synthetic_test_only','questions':[{'id':i,'text':f'سؤال آزمایشی {i}'} for i in range(1,21)],'calls':[{'key':t,'tool':t,'questions':[i+1] if i<14 else list(range(15,21)),'arguments':{}} for i,t in enumerate(sorted(TOOLS))],'mode':'offline','deadline_seconds':60}

class WorkflowTests(unittest.TestCase):
 def test_import_origin_check_accepts_resolved_venv_paths(self):
  with tempfile.TemporaryDirectory() as td:
   prefix=Path(td)/'venv';origin=prefix/'Lib'/'site-packages'/'bank_project'/'__init__.py'
   origin.parent.mkdir(parents=True);origin.write_text('')
   self.assertTrue(_is_within_prefix(prefix,origin))
   outside=Path(td)/'external.py';outside.write_text('')
   self.assertFalse(_is_within_prefix(prefix,outside))
 def test_lookup_valid_stale_and_missing(self):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);self.assertEqual(lookup(d,'RSS')['status'],'FALLBACK_TO_TEXT')
   for name in DOCS:(d/name).write_text('Synthetic test document')
   (d/GRAPHS[0]).write_text(json.dumps({'nodes':[{'id':'a','label':'RSS','source_file':DOCS[0],'source_location':'L1'},{'id':'b','label':'XML','source_file':DOCS[1],'source_location':'L1'}],'links':[{'source':'a','target':'b','relation':'references','confidence':'EXTRACTED'}]}));(d/GRAPHS[1]).write_text('Synthetic fixture only; not a Graphify output')
   (d/MANIFEST).write_text(json.dumps({'graphify_version':'synthetic_test_only','graphify_command':'synthetic_test_only','inputs':{n:sha(d/n) for n in DOCS},'outputs':{n:sha(d/n) for n in GRAPHS}}))
   result=lookup(d,'RSS');self.assertEqual(result['status'],'VERIFIED_FILES_LOOKUP');self.assertEqual(result['matches'][0]['related'][0]['label'],'XML')
   (d/DOCS[0]).write_text('changed');self.assertEqual(lookup(d,'RSS')['status'],'FALLBACK_TO_TEXT')
 def test_news_last_30_days_page_2_keeps_dates(self):
  plan=json.loads((ROOT.parent/'tourism-mcp-g05/live.json').read_bytes())
  args={c['key']:c['arguments'] for c in plan['calls']}
  key='news_last_30_days'
  first,second=args[key],args[key+'_page_2']
  for field in ('from_date','to_date'):
   self.assertEqual(second.get(field),first[field])
  today=date(2026,1,10)
  page=resolve(second,{key:{'data':{'next_page_token':'200'}}},today)
  self.assertEqual(page['page_token'],'200')
  initial=resolve(first,{},today)
  for field in ('from_date','to_date'):
   self.assertEqual(page[field],initial[field])
 def test_news_page_contract(self):
  from run_20q_acceptance import pagination_exhausted
  fixed=json.loads((ROOT.parent/'tourism-mcp-g05/live.json').read_bytes())
  calls={c['key']:c for c in fixed['calls']}
  for key in ('news_page_2','news_last_30_days_page_2'):
   call=calls[key]
   source=call['arguments']['page_token']['$ref'].split('.')[0]
   def ended(result,failed=False):
    previous={source:dict(tool='test_news',result=result,is_error=failed)}
    args=resolve(call['arguments'],{source:result},date.today())
    return pagination_exhausted(call,args,previous,'test_')
   data=dict(items=[{'title':'test'}],next_page_token=None)
   page=dict(status='ok',data=data,error=None,warnings=[])
   self.assertTrue(ended(page))
   self.assertTrue(ended(dict(page,status='partial',warnings=['undated_news_items_excluded_from_date_filtered_results'])))
   self.assertTrue(ended(dict(page,status='not_found',data=dict(items=[],next_page_token=None))))
   self.assertFalse(ended(dict(page,data=dict(data,next_page_token='100'))))
   with self.assertRaises(ValueError):ended(page,True)
   with self.assertRaises(KeyError):ended(dict(page,data={'items':[]}))
   for change in (dict(status='error'),dict(status='blocked'),dict(error={'code':'bad'}),
                  dict(data={'next_page_token':None}),dict(warnings=['one_or_more_configured_sources_failed'])):
    with self.assertRaises(ValueError):ended(dict(page,**change))
   for invalid in (False,0,1,'','0','-1',' 2','x',[],{}):
    with self.assertRaises(ValueError):ended(dict(page,data=dict(data,next_page_token=invalid)))

 def test_fixed_plan_dependencies(self):
  p=json.loads((ROOT.parent/'tourism-mcp-g05/live.json').read_bytes())
  self.assertEqual(p['status'],'DRAFT')
  validate_plan(dict(p,status='APPROVED',approval_ref='synthetic_validation_only'))
  self.assertEqual(hashlib.sha256(json.dumps(p['questions'],sort_keys=True).encode()).hexdigest(),
                   '46912e1858ca3a4fa4844307362f3c98bbd30924d3b7111b3cfde48ca99bef1f')
  seen=set()
  def check(value):
   if isinstance(value,dict):
    if '$ref' in value:self.assertIn(value['$ref'].split('.')[0],seen)
    for v in value.values():check(v)
   elif isinstance(value,list):
    for v in value:check(v)
  for call in p['calls']:
   check(call['arguments'])
   seen.add(call['key'])
  kept=next(c for c in p['calls'] if c['key']=='list_services_category_pages')
  self.assertEqual(sum(all(c[k]==kept[k] for k in ('tool','arguments','questions')) for c in p['calls']),1)
  self.assertEqual(len(seen),43)
  self.assertTrue({'news_page_2','news_last_30_days_page_2'}<=seen)

 def test_real_stdio_capture_with_persian_replay(self):
  from new_bank import generate
  from verify_generated_project import capture_fixture
  with tempfile.TemporaryDirectory() as td:
   bank=Path(td)/'bank';generate('بانک نمونه','synthetic_bank','bank.example.test',bank)
   cfg=bank/'config'/'bank_profile.json';p=json.loads(cfg.read_text(encoding='utf-8'));p['source_routes']={'services':['https://bank.example.test/services']};p['selectors']={'service_card':'.card','service_title':'h2','service_link':'a'};p['runtime']['replay_directory']='replay';cfg.write_text(json.dumps(p,ensure_ascii=False),encoding='utf-8')
   capture_fixture(bank,'services','https://bank.example.test/services','<main><div class="card"><h2>تسهیلات نمونه</h2><a href="https://bank.example.test/loan">جزئیات</a></div><div class="card"><h2>Second</h2><a href="/second">Second</a></div></main>'.encode())
   capture_fixture(bank,'loan','https://bank.example.test/loan','<main><h1>تسهیلات نمونه</h1><p>مدارک هویتی الزامی است.</p></main>'.encode())
   specs=[('services',{}),('service_details',{'service_id':{'$ref':'services.data.services[0].service_id'}}),('search',{'query':'مدارک هویتی'}),('sitemap',{}),('categories',{}),('list_pages',{'category_id':'synthetic_missing'}),('read_page',{'page_id':'synthetic_missing'}),('documents',{}),('read_document',{'document_id':'synthetic_missing'}),('digital_systems',{}),('contact',{}),('branches',{}),('news',{}),('rss',{}),('faq',{'query':'فعال سازی'})]
   core_version=installed_version('shahab-mcp-core')
   wheel_candidates=list((ROOT/'dist').glob(f'shahab_mcp_core-{core_version}-py3-none-any.whl'))
   wheel_candidates+=list((ROOT/'reports'/'core-upgrade'/'step-01'/'artifacts').glob(f'shahab_mcp_core-{core_version}-py3-none-any.whl'))
   wheel_candidates+=list((ROOT/'reports'/'core-upgrade'/'step-02'/'artifacts').glob(f'shahab_mcp_core-{core_version}-py3-none-any.whl'))
   self.assertEqual(len(wheel_candidates),1,'one wheel matching the installed Core version is required')
   wheel=wheel_candidates[0]
   q=plan();q.update(core_version=core_version,python=sys.executable,module='shahab_mcp_core',project_root=str(bank),profile_path=str(cfg),tool_prefix=p['tool_prefix'],calls=[{'key':t,'tool':t,'questions':[j+1] if j<14 else list(range(15,21)),'arguments':a} for j,(t,a) in enumerate(specs)],core_wheel={'path':str(wheel.resolve()),'sha256':hashlib.sha256(wheel.read_bytes()).hexdigest()})
   q['calls'][0]['arguments']={'limit':1}
   def page(key,ref):
    return {'key':key,'tool':'services','questions':[1],
            'arguments':{'limit':1,'page_token':{'$ref':ref}}}
   q['calls'].extend([page('page2','services.data.next_page_token'),page('end','page2.data.next_page_token')])
   pp=bank/'plan.json';pp.write_text(json.dumps(q,ensure_ascii=False),encoding='utf-8');out=bank/'raw.json'
   proc=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/run_20q_acceptance.py'),'--plan',str(pp),'--output',str(out)],capture_output=True,text=True,timeout=80)
   self.assertEqual(proc.returncode,0,proc.stderr+proc.stdout);r=json.loads(out.read_text(encoding='utf-8'));self.assertEqual(r['mode'],'offline');self.assertEqual(len(r['called_tools']),15);self.assertEqual(r['calls'][1]['result']['status'],'ok');self.assertIn('مدارک هویتی',r['calls'][1]['result']['data']['text']);self.assertEqual(r['calls'][1]['result']['freshness'],'offline');self.assertEqual(r['calls'][2]['result']['status'],'ok')
   self.assertEqual(r['installed']['core_wheel_source'],'plan_pinned')
   first,second,end=r['calls'][0],r['calls'][-2],r['calls'][-1]
   token=first['result']['data']['next_page_token']
   self.assertEqual(token,'1')
   self.assertEqual(second['arguments']['page_token'],token)
   self.assertTrue(second['called'])
   self.assertIsNone(second['result']['data']['next_page_token'])
   self.assertFalse(end['called'])
   self.assertEqual(end['skipped_reason'],'pagination_exhausted')
   self.assertEqual(r['run_status'],'CAPTURE_COMPLETE')
   self.assertEqual(r['call_counts']['not_needed'],1)
   q['calls'].insert(1,page('bad','services.data.missing'))
   pp=bank/'broken.json';pp.write_text(json.dumps(q),encoding='utf-8')
   out=bank/'broken-output.json'
   proc=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/run_20q_acceptance.py'),'--plan',str(pp),'--output',str(out)],capture_output=True,text=True,timeout=80)
   self.assertEqual(proc.returncode,2)
   broken=json.loads(out.read_bytes())
   self.assertEqual(broken['run_status'],'PARTIAL')
   self.assertIn('unresolved dependency',broken['calls'][1]['skipped_reason'])
   self.assertTrue(broken['calls'][2]['called'])
   self.assertEqual(broken['call_counts']['unresolved'],1)
 def test_reference_core_wheel_is_explicitly_hash_pinned(self):
  wheel=ROOT/'reports'/'core-upgrade'/'step-01'/'artifacts'/'shahab_mcp_core-0.2.4.dev0+c01c03.7a0cefb-py3-none-any.whl'
  p={'core_version':'0.2.4.dev0+c01c03.7a0cefb','core_wheel':{'path':str(wheel.resolve()),'sha256':hashlib.sha256(wheel.read_bytes()).hexdigest()}}
  self.assertEqual(reference_core_wheel(p),(wheel.resolve(),'plan_pinned'))
  p['core_wheel']['sha256']='0'*64
  with self.assertRaisesRegex(ValueError,'core_wheel_sha256_mismatch'):reference_core_wheel(p)
 def test_reference_core_wheel_defaults_to_immutable_stable_wheel(self):
  wheel=ROOT/'dist'/'shahab_mcp_core-0.2.4-py3-none-any.whl'
  self.assertEqual(reference_core_wheel({'core_version':'0.2.4'}),(wheel,'historical_rollback_manifest'))
 def test_non_current_versions_require_explicit_valid_pins(self):
  historical_dev=ROOT/'dist'/'shahab_mcp_core-0.2.5.dev5-py3-none-any.whl'
  self.assertTrue(historical_dev.is_file())
  with self.assertRaisesRegex(ValueError,'core_wheel_pin_required_for_non_current_version'):
   reference_core_wheel({'core_version':'0.2.5.dev5'})
  with self.assertRaisesRegex(ValueError,'core_version_invalid'):
   reference_core_wheel({'core_version':'0.2.5/../../0.2.4'})
  p={'core_version':'0.2.5.dev5','core_wheel':{'path':str(historical_dev.resolve()),'sha256':hashlib.sha256(historical_dev.read_bytes()).hexdigest()}}
  self.assertEqual(reference_core_wheel(p),(historical_dev.resolve(),'plan_pinned'))
 def test_previous_stable_requires_exact_explicit_pin(self):
  from shutil import copyfile
  wheel=ROOT/'dist'/'shahab_mcp_core-0.2.5-py3-none-any.whl'
  p={'core_version':'0.2.5'}
  with self.assertRaisesRegex(ValueError,'pin_required'):reference_core_wheel(p)
  p['core_wheel']={'path':str(wheel),'sha256':'4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391'}
  self.assertEqual(reference_core_wheel(p),(wheel,'plan_pinned'))
  with tempfile.TemporaryDirectory() as td:
   other=Path(td)/wheel.name
   copyfile(wheel,other)
   p['core_wheel']['path']=str(other)
   with self.assertRaisesRegex(ValueError,'path_invalid'):reference_core_wheel(p)
 def test_manifest_paths_and_lock_fail_closed(self):
  from unittest.mock import patch
  base=json.loads(current_wheel_manifest.MANIFEST.read_text())
  with tempfile.TemporaryDirectory() as td:
   manifest=Path(td)/'manifest.json'
   for key,val in [('wheel','mcp core/dist/../dist/'+base['wheel']['filename']),('lock','mcp core/requirements.lock')]:
    data=json.loads(json.dumps(base))
    data[key]['path']=val
    if key=='wheel':data['accepted_candidate']['wheel_path']=val
    manifest.write_text(json.dumps(data))
    with patch.object(current_wheel_manifest,'MANIFEST',manifest):
     with self.assertRaisesRegex(ValueError,'path_invalid|lock_mismatch'):current_wheel_manifest.approved_wheel()
 def test_missing_current_artifact_and_lock_drift(self):
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve()
   with patch.object(current_wheel_manifest,'ROOT',root):
    with self.assertRaisesRegex(ValueError,'wheel_missing'):current_wheel_manifest.approved_wheel()
   lock=root/'requirements-0.2.6.lock'
   original=current_wheel_manifest.LOCK.read_bytes()
   lock.write_bytes(original.replace(b'5.15.2',b'5.15.1'))
   with patch.object(current_wheel_manifest,'LOCK',lock):
    with self.assertRaisesRegex(ValueError,'lock_mismatch'):current_wheel_manifest.approved_wheel()
 def test_current_stable_wheel_defaults_to_manifest(self):
  wheel=ROOT/'dist'/'shahab_mcp_core-0.2.6-py3-none-any.whl'
  self.assertEqual(reference_core_wheel({'core_version':'0.2.6'}),(wheel,'current_manifest'))
 def test_current_stable_wheel_rejects_manifest_digest_drift(self):
  import json, tempfile
  from unittest.mock import patch
  original=current_wheel_manifest.MANIFEST
  try:
   data=json.loads(original.read_text(encoding='utf-8'))
   data['wheel']['sha256']='0'*64
   with tempfile.TemporaryDirectory() as td:
    manifest=Path(td)/'manifest.json';manifest.write_text(json.dumps(data),encoding='utf-8')
    with patch.object(current_wheel_manifest,'MANIFEST',manifest):
     with self.assertRaisesRegex(ValueError,'manifest_drift'):
      reference_core_wheel({'core_version':'0.2.6'})
  finally:
   current_wheel_manifest.MANIFEST=original
 def test_current_stable_wheel_fails_closed_for_missing_malformed_and_wrong_artifacts(self):
  import json, tempfile
  from unittest.mock import patch
  original=current_wheel_manifest.MANIFEST
  base=json.loads(original.read_text(encoding='utf-8'))
  cases=[]
  cases.append(('missing_manifest',None,'manifest_invalid'))
  cases.append(('malformed_manifest','{','manifest_invalid'))
  wrong_version=json.loads(json.dumps(base));wrong_version['version']='0.2.4';cases.append(('wrong_version',wrong_version,'identity_invalid'))
  wrong_filename=json.loads(json.dumps(base));wrong_filename['wheel']['filename']='wrong.whl';cases.append(('wrong_filename',wrong_filename,'artifact_invalid'))
  missing_wheel=json.loads(json.dumps(base));missing_wheel['wheel']['path']='mcp core/dist/missing/shahab_mcp_core-0.2.6-py3-none-any.whl';missing_wheel['accepted_candidate']['wheel_path']=missing_wheel['wheel']['path'];cases.append(('missing_wheel',missing_wheel,'path_invalid'))
  bad_size=json.loads(json.dumps(base));bad_size['wheel']['size_bytes']+=1;cases.append(('wrong_size',bad_size,'size_mismatch'))
  bad_digest=json.loads(json.dumps(base));bad_digest['wheel']['sha256']='0'*64;bad_digest['accepted_candidate']['wheel_sha256']='0'*64;cases.append(('wrong_digest',bad_digest,'sha256_mismatch'))
  try:
   with tempfile.TemporaryDirectory() as td:
    for name,value,expected in cases:
     with self.subTest(case=name):
      manifest=Path(td)/f'{name}.json'
      if value is not None:manifest.write_text(value if isinstance(value,str) else json.dumps(value),encoding='utf-8')
      with patch.object(current_wheel_manifest,'MANIFEST',manifest):
       with self.assertRaisesRegex(ValueError,expected):reference_core_wheel({'core_version':'0.2.6'})
  finally:
   current_wheel_manifest.MANIFEST=original
 def test_valid_plan_and_draft_rejected(self):
  p=plan();self.assertEqual(validate_plan(p),p)
  p['status']='DRAFT'
  with self.assertRaises(ValueError):validate_plan(p)
 def test_missing_tool_and_bad_question_rejected(self):
  p=plan();p['calls'].pop()
  with self.assertRaises(ValueError):validate_plan(p)
  p=plan();p['questions'][0]['text']='?????'
  with self.assertRaises(ValueError):validate_plan(p)
 def test_dynamic_reference_and_date(self):
  x={'id':{'$ref':'a.data.items[0].id'},'from':{'$date_offset':-29}}
  self.assertEqual(resolve(x,{'a':{'data':{'items':[{'id':'abc'}]}}},date(2026,12,1)),{'id':'abc','from':'2026-11-02'})
 def test_timer_resume_and_no_core_write(self):
  with tempfile.TemporaryDirectory() as td:
   store=Path(td)/'timer.json';base=[sys.executable,str(ROOT/'scripts/development_timer.py'),'--store',str(store)]
   def run(*a):return subprocess.run(base+list(a),capture_output=True,text=True)
   start=run('start','m1','--category','wall');self.assertEqual(start.returncode,0,start.stderr);token=json.loads(start.stdout)['token']
   self.assertNotEqual(run('start','m1','--category','wall').returncode,0)
   self.assertIn(token,json.loads(run('status').stdout)['running'])
   self.assertEqual(run('stop',token).returncode,0)
   self.assertNotEqual(run('start','m1','--category','wall').returncode,0)
   self.assertNotEqual(subprocess.run([sys.executable,str(ROOT/'scripts/development_timer.py'),'--store',str(ROOT/'never_timer.json'),'status'],capture_output=True).returncode,0)
   self.assertFalse((ROOT/'never_timer.json').exists())
 def test_scores_hash_and_loss_reconciliation(self):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'raw.json';raw={'mode':'live','run_status':'CAPTURE_COMPLETE','called_tools':list(TOOLS),'calls':[{'key':'x','called':True,'questions':list(range(1,21))}]};path.write_text(json.dumps(raw));scores={'raw_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'total':180,'questions':[{'id':i,'answer':'پاسخ آزمایشی','status':'PARTIAL','evidence_keys':['x'],'dimensions':{d:1 if d=='completeness' else 2 for d in DIMS},'losses':[{'dimension':'completeness','points':1,'cause':'unknown','reason':'داده ناکامل'}]} for i in range(1,21)]}
   self.assertEqual(validate_scores(scores,path)['total'],180)
   scores['questions'][0]['losses'][0]['cause']='source_limitation'
   with self.assertRaises(ValueError):validate_scores(scores,path)
   scores['questions'][0]['losses'][0]['cause']='unknown';scores['total']=181
   with self.assertRaises(ValueError):validate_scores(scores,path)
   scores['total']=180;raw['mode']='offline';path.write_text(json.dumps(raw));scores['raw_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
   with self.assertRaises(ValueError):validate_scores(scores,path)
if __name__=='__main__':unittest.main()
