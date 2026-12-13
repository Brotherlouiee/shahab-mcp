"""Fixed-plan MCP STDIO capture; human evidence-based scoring, never automatic credit."""
from __future__ import annotations
import argparse, asyncio, hashlib, json, os, re, sys, time, zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
try:
 from .current_wheel_manifest import CURRENT_VERSION, approved_wheel, previous_wheel, verify_current_wheel
except ImportError:
 from current_wheel_manifest import CURRENT_VERSION, approved_wheel, previous_wheel, verify_current_wheel
TOOLS=set('sitemap categories list_pages read_page services service_details search documents read_document digital_systems contact branches news rss faq'.split())
DIMS=('correctness','completeness','source','freshness','execution')
CAUSES={'software','integration','retrieval','source_limitation','test','unknown'}
STATUSES={'PASS','PASS_WITH_SOURCE_LIMITATIONS','PARTIAL','FAIL'}
CORE_VERSION_PATTERN=re.compile(r'(?:[0-9]+!)?[0-9]+(?:\.[0-9]+)*(?:(?:a|b|rc)[0-9]+)?(?:\.post[0-9]+)?(?:\.dev[0-9]+)?(?:\+[0-9A-Za-z]+(?:[-_.][0-9A-Za-z]+)*)?',re.IGNORECASE)
# The immutable 0.2.4 rollback is the sole implicit historical reference.
# Every other non-current version must arrive with an explicit path and SHA-256 pin.
HISTORICAL_CORE_WHEELS={'0.2.4':{'filename':'shahab_mcp_core-0.2.4-py3-none-any.whl','sha256':'c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db'}}
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def reference_core_wheel(plan):
 version=plan.get('core_version')
 if not isinstance(version,str) or not CORE_VERSION_PATTERN.fullmatch(version):raise ValueError('core_version_invalid')
 spec=plan.get('core_wheel')
 if spec is None:
  if version==CURRENT_VERSION:
   wheel,_=approved_wheel()
   return wheel,'current_manifest'
  historical=HISTORICAL_CORE_WHEELS.get(version)
  if historical is None:raise ValueError('core_wheel_pin_required_for_non_current_version')
  wheel=ROOT/'dist'/historical['filename']
  if not wheel.is_file():raise ValueError('historical_core_wheel_missing')
  if digest(wheel)!=historical['sha256']:raise ValueError('historical_core_wheel_sha256_mismatch')
  return wheel,'historical_rollback_manifest'
 if not isinstance(spec,dict) or set(spec)!={'path','sha256'}:raise ValueError('core_wheel_requires_path_and_sha256')
 path=Path(spec['path'])
 if '..' in path.parts:raise ValueError('core_wheel_path_traversal')
 if not path.is_absolute():raise ValueError('core_wheel_path_must_be_absolute')
 path=path.resolve()
 if not path.is_file() or path.name!=f"shahab_mcp_core-{plan['core_version']}-py3-none-any.whl":raise ValueError('core_wheel_name_or_path_invalid')
 if not isinstance(spec['sha256'],str) or not re.fullmatch(r'[0-9a-f]{64}',spec['sha256']) or digest(path)!=spec['sha256']:raise ValueError('core_wheel_sha256_mismatch')
 if version==CURRENT_VERSION:
  try: verify_current_wheel(path)
  except (OSError,ValueError) as exc: raise ValueError(f'current_manifest_rejected:{exc}') from exc
 if version=='0.2.5' and path!=previous_wheel():
  raise ValueError('historical_core_wheel_path_invalid')
 if version=='0.2.4' and digest(path)!=HISTORICAL_CORE_WHEELS[version]['sha256']:
  raise ValueError('historical_core_wheel_sha256_mismatch')
 return path,'plan_pinned'
def clean(x):
 if isinstance(x,str):
  if '\ufffd' in x or '???' in x or x.startswith('TODO'):raise ValueError('invalid encoding or unresolved placeholder')
 elif isinstance(x,list):
  for v in x:clean(v)
 elif isinstance(x,dict):
  for v in x.values():clean(v)
def outside(p):
 p=Path(p).resolve()
 if p==ROOT or ROOT in p.parents:raise ValueError('output must be outside Core')
 return p

def _is_within_prefix(prefix, origin):
 """Check import provenance across Windows 8.3 aliases and resolved paths."""
 try:
  root=Path(prefix).resolve(strict=True)
  target=Path(origin).resolve(strict=True)
 except (OSError,RuntimeError):
  return False
 for parent in (target,*target.parents):
  try:
   if os.path.samefile(root,parent):return True
  except OSError:
   continue
 return False
def save(p,x):
 p=outside(p);p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():raise FileExistsError(p)
 with p.open('x',encoding='utf-8') as f:f.write(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def validate_plan(p):
 clean(p)
 if p.get('status')!='APPROVED' or not p.get('approval_ref'):raise ValueError('bank-specific plan approval required')
 qs=p['questions'];calls=p['calls']; keys=set();covered=set();suffixes=set()
 if [q['id'] for q in qs]!=list(range(1,21)):raise ValueError('exactly 20 ordered questions required')
 if any(not q['text'].strip() for q in qs):raise ValueError('empty question')
 for c in calls:
  if c['key'] in keys or c['tool'] not in TOOLS:raise ValueError('duplicate key or unknown tool')
  keys.add(c['key']);suffixes.add(c['tool'])
  if any(type(n)!=int or n not in range(1,21) for n in c['questions']):raise ValueError('invalid question mapping')
  covered.update(c['questions'])
 if covered!=set(range(1,21)) or suffixes!=TOOLS:raise ValueError('plan must cover 20 questions and all 15 tools')
 if p.get('mode') not in ('live','offline'):raise ValueError('explicit run mode required')
 if not 0<float(p['deadline_seconds'])<=3600:raise ValueError('invalid deadline')
 if len(calls)>200:raise ValueError('call budget exceeded')
 return p

def resolve(value, outputs, today):
 if isinstance(value,dict):
  if set(value)=={'$ref'}:
   from run_profile_acceptance import resolve_json_path
   return resolve_json_path(None,value['$ref'],outputs)
  if set(value)=={'$date_offset'}:return (today+timedelta(days=int(value['$date_offset']))).isoformat()
  return {k:resolve(v,outputs,today) for k,v in value.items()}
 if isinstance(value,list):return [resolve(v,outputs,today) for v in value]
 return value

async def capture(plan, path, output):
 from mcp import Client
 from mcp.client.stdio import StdioServerParameters
 p=validate_plan(plan)
 if not all(Path(p[k]).is_absolute() for k in ('project_root','profile_path','python')):raise ValueError('absolute paths required')
 project=outside(p['project_root']);profile=Path(p['profile_path']).resolve();output=outside(output)
 if project not in profile.parents or project not in output.parents:raise ValueError('profile and output must belong to destination')
 if not project.is_dir():raise ValueError('destination missing')
 profile_data=read(profile);prefix=p['tool_prefix']+'_'; expected={prefix+t for t in TOOLS}
 if profile_data['tool_prefix']!=p['tool_prefix']:raise ValueError('profile prefix mismatch')
 if bool(profile_data.get('runtime',{}).get('replay_directory'))!=(p['mode']=='offline'):raise ValueError('profile replay/mode mismatch')
 python=Path(p['python']).absolute();module=p['module'];env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME','SHAHAB_BANK_PROFILE','MCP_REPLAY_DIR')}
 args=['-I','-m',module,'--profile',str(profile)]
 import subprocess
 probe_code='import importlib,importlib.metadata as m,json,sys; c=importlib.import_module("shahab_mcp_core"); b=importlib.import_module(sys.argv[1]); print(json.dumps({"core_version":m.version("shahab-mcp-core"),"core_origin":c.__file__,"bank_origin":b.__file__,"prefix":sys.prefix,"base_prefix":sys.base_prefix,"bank_distributions":{n:m.version(n) for n in m.packages_distributions().get(sys.argv[1].split(".")[0],[])}}))'
 probe=json.loads(subprocess.check_output([str(python),'-I','-c',probe_code,module],cwd=project,env=env,text=True,timeout=15))
 if probe['prefix']==probe['base_prefix'] or probe['core_version']!=p['core_version'] or not all(_is_within_prefix(probe['prefix'],probe[k]) for k in ('core_origin','bank_origin')):raise ValueError('installed version/origin mismatch')
 reference_wheel,wheel_source=reference_core_wheel(p)
 installed=Path(probe['core_origin']).parent
 with zipfile.ZipFile(reference_wheel) as z:
  expected_files={n.removeprefix('shahab_mcp_core/'):z.read(n) for n in z.namelist() if n.startswith('shahab_mcp_core/') and n.endswith(('.py','.json'))}
  actual_files={f.relative_to(installed).as_posix():f.read_bytes() for f in installed.rglob('*') if f.is_file() and f.suffix in ('.py','.json')}
  if expected_files!=actual_files:raise ValueError('installed Core differs from reference wheel')
 probe['core_wheel_sha256']=digest(reference_wheel);probe['core_files_verified']=len(expected_files);probe['core_wheel_source']=wheel_source
 start=datetime.now(timezone.utc); t=time.monotonic(); outputs={};report={'plan_sha256':digest(path),'profile_sha256':digest(profile),'mode':p['mode'],'questions':p['questions'],'installed':probe,'started_utc':start.isoformat(),'calls':[],'registered_tools':[],'transport':'MCP SDK STDIO','run_status':'PARTIAL'}
 try:
  async with asyncio.timeout(float(p['deadline_seconds'])):
   async with Client(StdioServerParameters(command=str(python),args=args,cwd=str(project),env=env),read_timeout_seconds=45) as client:
    report['registered_tools']=sorted(x.name for x in (await client.list_tools()).tools)
    if set(report['registered_tools'])!=expected or len(report['registered_tools'])!=15:raise ValueError('tool registration mismatch')
    for c in p['calls']:
     row={'key':c['key'],'questions':c['questions'],'tool':prefix+c['tool'],'called':False};report['calls'].append(row)
     try: arguments=resolve(c.get('arguments',{}),outputs,start.date());clean(arguments)
     except (KeyError,IndexError,TypeError,ValueError) as e:row['skipped_reason']=f'unresolved dependency: {type(e).__name__}';continue
     row['arguments']=arguments;row['called']=True;ct=time.monotonic()
     try:
      result=await client.call_tool(row['tool'],arguments);row['is_error']=bool(getattr(result,'is_error',getattr(result,'isError',False)));row['result']=result.structured_content;outputs[c['key']]=row['result']
     except Exception as e:row['is_error']=True;row['error']=type(e).__name__+': '+str(e)
     row['seconds']=round(time.monotonic()-ct,6)
    report['run_status']='CAPTURE_COMPLETE' if all(c['called'] and not c.get('is_error') and isinstance(c.get('result'),dict) for c in report['calls']) else 'PARTIAL'
 except Exception as e:report['run_status']='PARTIAL';report['run_error']=type(e).__name__+': '+str(e)
 finally:
  if digest(path)!=report['plan_sha256'] or digest(profile)!=report['profile_sha256']:
   report['run_status']='PARTIAL';report['run_error']='plan or profile changed during capture'
  report['seconds']=round(time.monotonic()-t,6);report['called_tools']=sorted({c['tool'] for c in report['calls'] if c['called']});report['finished_utc']=datetime.now(timezone.utc).isoformat();save(output,report)
 return report

def validate_scores(s,raw_path):
 raw=read(raw_path);clean(s)
 if s['raw_sha256']!=digest(raw_path):raise ValueError('score/raw hash mismatch')
 if raw['mode']!='live':raise ValueError('offline capture cannot be scored as live acceptance')
 rows=s['questions']
 if [q['id'] for q in rows]!=list(range(1,21)):raise ValueError('20 ordered score rows required')
 total=0; losses={k:0 for k in CAUSES}
 for q in rows:
  if q['status'] not in STATUSES or not q['answer'].strip():raise ValueError('invalid answer/status')
  allowed={c['key'] for c in raw['calls'] if q['id'] in c['questions'] and c.get('called')}
  if not set(q['evidence_keys'])<=allowed:raise ValueError('invalid question evidence reference')
  if set(q['dimensions'])!=set(DIMS):raise ValueError('five rubric dimensions required')
  if any(type(v)!=int or not 0<=v<=2 for v in q['dimensions'].values()):raise ValueError('dimension outside 0..2')
  if any(q['dimensions'].values()) and not q['evidence_keys']:raise ValueError('positive score requires evidence')
  subtotal=sum(q['dimensions'].values());total+=subtotal
  if q['status']=='PASS' and subtotal!=10:raise ValueError('PASS requires 10/10')
  per={d:0 for d in DIMS}
  for loss in q['losses']:
   d=loss['dimension'];v=loss['points'];cause=loss['cause']
   if d not in per or cause not in CAUSES or type(v)!=int or not 1<=v<=2 or not loss['reason'].strip():raise ValueError('invalid loss')
   if cause=='source_limitation' and (not loss.get('evidence_keys') or not set(loss['evidence_keys'])<=allowed):raise ValueError('source limitation requires evidence reference')
   per[d]+=v;losses[cause]+=v
  if any(per[d]!=2-q['dimensions'][d] for d in DIMS):raise ValueError('unreconciled losses')
 if total!=s['total'] or sum(losses.values())!=200-total:raise ValueError('total mismatch')
 return {'status':'STRUCTURE_VALID_NOT_SEMANTIC_ACCEPTANCE','total':total,'losses':losses,'raw_status':raw['run_status'],'all_15_called':len(raw['called_tools'])==15}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path);p.add_argument('--output',type=Path);p.add_argument('--validate-scores',type=Path);p.add_argument('--raw',type=Path);a=p.parse_args()
 if a.validate_scores and a.raw:print(json.dumps(validate_scores(read(a.validate_scores),a.raw),ensure_ascii=False));return
 if not a.plan or not a.output:p.error('use --plan and --output or --validate-scores and --raw')
 if a.output.exists():p.error('output already exists')
 r=asyncio.run(capture(read(a.plan),a.plan,a.output));print(json.dumps({k:r[k] for k in ('run_status','seconds','called_tools')},ensure_ascii=False))
 if r['run_status']!='CAPTURE_COMPLETE':raise SystemExit(2)
if __name__=='__main__':main()
