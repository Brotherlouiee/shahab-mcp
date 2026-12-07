"""Task04 live acceptance, pinned PR11. Run locally with the tested Windows Python.
No repository changes, package installation, crawling, login or extra HTTP probes.
"""
from __future__ import annotations
import argparse, asyncio, hashlib, importlib.metadata as md, json, os, re, subprocess, sys, time, traceback, zipfile
from datetime import datetime, timezone
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from collections import Counter

HEAD = 'f278806f5a71e76ef83f6af1fce84e445f9ef216'
PLAN = {
    'saman': {'prefix':'sb','host':'www.sb24.com','source':'https://www.sb24.com/e-services/e-banking','destination':'https://www.sb24.com/e-services/e-banking/telephone-bank'},
    'tourism': {'prefix':'tb','host':'www.tourismbank.ir','source':'https://www.tourismbank.ir/','destination':'https://www.tourismbank.ir/fa/weblink/42898-همراه-بانک.html'},
}
LIMIT=4_000_000

def now(): return datetime.now(timezone.utc).isoformat()
def dump(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(b): return hashlib.sha256(b).hexdigest()
def readlog(p): return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] if p.exists() else []
def git(root,*args): return subprocess.check_output(['git',*args],cwd=root,text=True,encoding='utf-8').strip()
def paths(root): return [str(root/'mcp core'/'src'),str(root/'experiments'/'task04-digital-systems'/'src')]
def canon(url):
    import httpx
    return str(httpx.URL(url))

def child(args):
    # Test-only instrumentation: attach observation hooks to the unmodified Core HTTP client.
    # Counts HTTPX request attempts, not independently captured network packets.
    root=Path(args.repo).resolve(); sys.path[:0]=paths(root)
    import httpx
    from shahab_mcp_core.source import SourceClient
    from task04_digital_systems.stdio_server import main
    cfg=PLAN[args.bank]; allowed={canon(cfg['source']),canon(cfg['destination'])}
    audit=Path(args.audit); counts=Counter(); active=set(); seq=0
    def log(row):
        with audit.open('a',encoding='utf-8') as f: f.write(json.dumps({'at':now(),**row},ensure_ascii=False)+'\n')
    def request(req):
        nonlocal seq
        url=str(req.url)
        if (time.time()>=args.deadline or req.method!='GET' or url not in allowed or counts[url]>=2 or sum(counts.values())>=4 or (url==canon(cfg['destination']) and not (audit.parent/'destination-approved-after-observation.flag').is_file())):
            log({'event':'guard_rejected','url':url,'method':req.method}); raise httpx.RequestError('task04 live audit scope or budget exceeded',request=req)
        counts[url]+=1; seq+=1; req.extensions['task04_audit_id']=seq
        log({'event':'http_attempt','id':seq,'url':url,'method':req.method,'bank':args.bank})
    def response(resp):
        log({'event':'http_response','id':resp.request.extensions.get('task04_audit_id'),'url':str(resp.request.url),'status':resp.status_code,'location':resp.headers.get('location'),'content_type':resp.headers.get('content-type')})
    original=SourceClient._http
    def observed_http(self):
        client=original(self)
        if id(client) not in active:
            client.event_hooks['request'].append(request);client.event_hooks['response'].append(response);active.add(id(client))
        return client
    SourceClient._http=observed_http
    return main(['--profile',args.profile,'--authorization-file',args.authorization])

class Anchors(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.hrefs=[]
    def handle_starttag(self,tag,attrs):
        if tag.lower()=='a':
            h=dict(attrs).get('href')
            if h: self.hrefs.append(h)
    handle_startendtag=handle_starttag

def compare_raw(bankdir, result, target=None):
    # Independent byte/hash and raw anchor check, not a semantic Gold or coverage score.
    out=[]
    for src in result.get('sources',[]):
        h=src.get('sha256',''); entry={'reported_sha256':h,'requested_url':src.get('requested_url'),'freshness':src.get('freshness')}
        if not re.fullmatch('[a-f0-9]{64}',h): entry['hash_ok']=False;out.append(entry);continue
        body=bankdir/'evidence'/'raw'/(h+'.body');meta=body.with_suffix('.json')
        if not body.is_file() or not meta.is_file(): entry['hash_ok']=False;out.append(entry);continue
        b=body.read_bytes();m=json.loads(meta.read_text(encoding='utf-8'));entry['hash_ok']=sha(b)==h==m.get('sha256') and len(b)==m.get('response_bytes')==src.get('response_bytes');entry['tls_verified']=m.get('tls_verification')=='verified';entry['metadata_url']=m.get('url')
        if target:
            a=Anchors();a.feed(b.decode('utf-8',errors='replace'));base=src.get('final_url') or src.get('requested_url');entry['target_in_raw_html']=any(urljoin(base,v).split('#',1)[0]==target for v in a.hrefs);entry['raw_anchor_count']=len(a.hrefs)
        out.append(entry)
    return out

def structured(result):
    v=getattr(result,'structuredContent',None) or getattr(result,'structured_content',None)
    if not isinstance(v,dict): raise ValueError('MCP response has no structured dictionary')
    return v

async def bank_run(root,out,bank,deadline):
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters
    cfg=PLAN[bank];src,dst=cfg['source'],cfg['destination'];bd=out/bank;bd.mkdir();(bd/'config').mkdir();audit=bd/'http-audit.jsonl'
    profile={'schema_version':1,'bank_id':bank,'bank_name':bank,'tool_prefix':cfg['prefix'],'official_domains':[cfg['host']],'base_url':'https://'+cfg['host']+'/', 'source_routes':{'digital_systems':[src]},'category_routes':{},'selectors':{},'runtime':{'state_dir':'state','evidence_dir':'evidence','cache_ttl_seconds':0,'max_response_bytes':LIMIT,'timeout_seconds':12,'connect_timeout_seconds':5,'max_redirects':0}}
    auth=[{'bank_id':bank,'exact_url':u,'method':'GET','max_http_requests':2,'max_bytes':LIMIT,'authorized_at_utc':now(),'authorization_ref':'owner-approved-task04-live-scope','max_host_http_requests':4,'max_mission_http_requests':4} for u in (src,dst)]
    pp=bd/'config'/'bank_profile.json';ap=bd/'authorization.json';dump(pp,profile);dump(ap,auth)
    env=os.environ.copy();env['PYTHONPATH']=os.pathsep.join(paths(root));env['PYTHONUTF8']='1';env['PYTHONDONTWRITEBYTECODE']='1'
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).resolve()),'--child','--repo',str(root),'--bank',bank,'--profile',str(pp),'--authorization',str(ap),'--audit',str(audit),'--deadline',str(deadline)],cwd=root,env=env)
    report={'bank':bank,'started_at':now(),'calls':[],'checks':{},'status':'INCOMPLETE'};checks=report['checks'];prefix=cfg['prefix']+'_digital_systems_'
    async def call(label,tool,arguments):
        before=len([x for x in readlog(audit) if x['event']=='http_attempt']);t=time.monotonic()
        entry={'label':label,'tool':tool,'arguments':arguments,'started_at':now(),'before_http_attempts':before};report['calls'].append(entry)
        try:
            result=await client.call_tool(prefix+tool,arguments);v=structured(result);entry['response']=v;return v
        except Exception as exc:
            entry['exception']=repr(exc);raise
        finally:
            attempt_rows=[x for x in readlog(audit) if x['event']=='http_attempt'];entry['after_http_attempts']=len(attempt_rows);entry['http_attempts']=attempt_rows[before:];entry['elapsed_seconds']=round(time.monotonic()-t,3);dump(bd/'results.json',report)
    try:
        async with asyncio.timeout(max(1,deadline-time.time()-3)):
            async with Client(params,read_timeout_seconds=35) as client:
                tools=await client.list_tools();report['advertised_tools']=[t.name for t in tools.tools];checks['tool_inventory']=set(report['advertised_tools'])=={prefix+'discover',prefix+'read_selected'}
                if not checks['tool_inventory']: raise RuntimeError('unexpected tool inventory')
                v=await call('authorized_but_not_observed','read_selected',{'destination_url':dst});checks['unobserved_blocked']=v.get('status')=='blocked' and v.get('warnings')==['destination_not_previously_observed'] and report['calls'][-1]['before_http_attempts']==report['calls'][-1]['after_http_attempts']
                v=await call('live_discover','discover',{'source_url':src});source_v=v;checks['source_live']=v.get('status') in ('ok','partial') and v.get('freshness')=='live';refs=(v.get('data') or {}).get('references',[]);checks['discovery_no_destination_fetch']=v.get('coverage',{}).get('destination_fetches')==0 and all(not x.get('destination_fetched') for x in refs) and all(x['url']==canon(src) for x in report['calls'][-1]['http_attempts'])
                report['source_raw_comparison']=compare_raw(bd,v,dst);checks['source_evidence']=bool(report['source_raw_comparison']) and all(x['hash_ok'] and x['tls_verified'] for x in report['source_raw_comparison']);matching=[x for x in refs if x.get('url')==dst];checks['target_observed']=bool(matching);checks['independent_raw_target_observed']=any(x.get('target_in_raw_html') for x in report['source_raw_comparison']);report['selected_reference']=matching;report['source_text_truncated']=(v.get('data') or {}).get('content',{}).get('truncated')
                # The unauthorized negative has no permission. Prefer a genuinely observed, distinct link.
                other=next((x['url'] for x in refs if isinstance(x.get('url'),str) and x['url'] not in (src,dst)), 'https://unauthorized.invalid/never-fetch')
                report['unauthorized_was_observed']=any(x.get('url')==other for x in refs);checks['observed_unauthorized_case']=report['unauthorized_was_observed']
                v=await call('unapproved_destination','read_selected',{'destination_url':other});checks['unauthorized_blocked']=v.get('status')=='blocked' and v.get('warnings')==['mission_authorization_missing'] and report['calls'][-1]['before_http_attempts']==report['calls'][-1]['after_http_attempts']
                if checks['source_live'] and matching:
                    (bd/'destination-approved-after-observation.flag').write_text(now(),encoding='utf-8')
                    v=await call('live_read_selected','read_selected',{'destination_url':dst});checks['destination_live']=v.get('status') in ('ok','partial') and v.get('freshness')=='live';report['destination_text_truncated']=(v.get('data') or {}).get('content',{}).get('truncated');report['destination_raw_comparison']=compare_raw(bd,v);checks['destination_evidence']=bool(report['destination_raw_comparison']) and all(x['hash_ok'] and x['tls_verified'] for x in report['destination_raw_comparison']);parent=v.get('coverage',{}).get('destination_parent_evidence',{});source_hash=(source_v.get('sources') or [{}])[0].get('sha256');checks['parent_provenance']=parent.get('url')==src and bool(source_hash) and parent.get('sha256')==source_hash;checks['no_follow_on_destination']=all(not x.get('destination_fetched') for x in (v.get('data') or {}).get('references',[])) and all(x['url']==canon(dst) for x in report['calls'][-1]['http_attempts'])
                else:
                    report['destination_not_run_reason']='source_not_live_or_exact_link_not_observed';checks['destination_live']=False
    except Exception as exc:
        report['exception']=repr(exc);report['traceback']=traceback.format_exc()
    finally:
        records=readlog(audit);attempts=[x for x in records if x['event']=='http_attempt'];report['http_attempts']=len(attempts);report['http_attempts_by_url']=dict(Counter(x['url'] for x in attempts));allowed={canon(src),canon(dst)};checks['http_scope_and_budget']=not any(x['event']=='guard_rejected' for x in records) and len(attempts)<=4 and all(x['url'] in allowed and x['method']=='GET' for x in attempts) and all(n<=2 for n in report['http_attempts_by_url'].values());checks['actual_source_attempt']=any(x['url']==canon(src) for x in attempts);checks['actual_destination_attempt']=any(x['url']==canon(dst) for x in attempts);report['status']='PASS_LIVE_PATH' if all(checks.values()) and not report.get('exception') else 'PARTIAL_OR_BLOCKED';report['finished_at']=now();dump(bd/'results.json',report)
    return report

async def run(root,out):
    start=time.monotonic();deadline=time.time()+180
    summary={'started_at':now(),'commit':HEAD,'plan':PLAN,'limits':{'http_attempts_total':8,'per_bank':4,'per_url':2,'bytes_per_response':LIMIT,'seconds':180,'redirects':0},'count_basis':'HTTPX request hooks; not independent packet capture','banks':{}}
    try:
        if git(root,'rev-parse','head')!=HEAD: raise RuntimeError('unexpected checkout commit')
        # Only the previous locally approved test correction may differ from the committed tree.
        changed=git(root,'diff','--name-only', 'head').splitlines();summary['tracked_changes']=changed
        if set(changed)-{'experiments/task04-digital-systems/tests/test_stdio.py'}:raise RuntimeError('unexpected tracked source changes')
        norm=lambda x:re.sub(r'[-_.]+','-',x.lower());installed={norm(d.metadata['name']):d.version for d in md.distributions()};expected=dict(s.split(';')[0].strip().split('==') for s in (root/'mcp core'/'requirements.lock').read_text(encoding='utf-8-sig').splitlines() if '==' in s and not s.startswith('#') and (sys.platform=='win32' or not s.startswith('pywin32')));diff={k:{'expected':v,'actual':installed.get(norm(k))} for k,v in expected.items() if installed.get(norm(k))!=v};summary['dependency_mismatches']=diff
        if set(diff)-{'uvicorn'} or ('uvicorn' in diff and diff['uvicorn']!={'expected':'0.55.0','actual':'0.54.0'}):raise RuntimeError('unexpected dependency mismatch')
        summary['python']=sys.version;summary['python_executable']=sys.executable;sys.path[:0]=paths(root)
        for bank in PLAN:
            if time.time()>=deadline-5: summary['banks'][bank]={'status':'NOT_RUN_DEADLINE'};continue
            print('running',bank,flush=True);result=await bank_run(root,out,bank,deadline);summary['banks'][bank]={k:result[k] for k in ('status','checks','http_attempts','http_attempts_by_url')};dump(out/'summary.json',summary);print(bank,result['status'],result['http_attempts'],flush=True)
    except Exception as exc:
        summary['exception']=repr(exc);summary['traceback']=traceback.format_exc()
    finally:
        summary['elapsed_seconds']=round(time.monotonic()-start,3);summary['http_attempts_total']=sum(x.get('http_attempts',0) for x in summary['banks'].values());summary['within_time_budget']=summary['elapsed_seconds']<=180;summary['status']='PASS_LIVE_PATHS' if len(summary['banks'])==2 and all(x.get('status')=='PASS_LIVE_PATH' for x in summary['banks'].values()) and summary['http_attempts_total']<=8 and summary['within_time_budget'] and not summary.get('exception') else 'PARTIAL_OR_BLOCKED';summary['limitations']=['uvicorn mismatch if listed; no full lock acceptance','no semantic Gold/holdout score','redirect positive path and DNS/TLS granularity deferred to task 4.1','live path success does not prove complete bank coverage or operational capability'];dump(out/'summary.json',summary)
        # Preserve evidence as generated by Core, full structured responses, audit and configuration.
        manifest={str(p.relative_to(out)):sha(p.read_bytes()) for p in sorted(out.rglob('*')) if p.is_file()};dump(out/'manifest.json',manifest)
        archive=out.with_suffix('.zip');
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
            for p in out.rglob('*'):
                if p.is_file():z.write(p,p.relative_to(out))
        print(json.dumps({'status':summary['status'],'http_attempts':summary['http_attempts_total'],'elapsed_seconds':summary['elapsed_seconds'],'archive':str(archive)},ensure_ascii=False),flush=True)
    return 0 if summary['status']=='PASS_LIVE_PATHS' else 1

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--out');p.add_argument('--child',action='store_true');p.add_argument('--bank',choices=PLAN);p.add_argument('--profile');p.add_argument('--authorization');p.add_argument('--audit');p.add_argument('--deadline',type=float);a=p.parse_args()
    if a.child:return child(a)
    root=Path(a.repo).resolve();base=Path(a.out).resolve() if a.out else root.parent/'acceptance-runs';base.mkdir(parents=True,exist_ok=True);out=base/('task04-live-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'));out.mkdir();return asyncio.run(run(root,out))
if __name__=='__main__':raise SystemExit(main())
