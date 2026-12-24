"""Opt-in P16 L1 candidate probe of a documented public read-only GraphQL API.
No banks, tunnel, product profiles, replay, mock, or credentialed API.
Run explicitly with the independently verified P16 PostgreSQL environment.
"""
import json, os, queue, subprocess, sys, tempfile, threading, uuid
from datetime import datetime, timedelta
from pathlib import Path
import httpx
from p16_durable_host import ContinuationBinding, DurableHost
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient, SourceError
from test_p16_postgres_store import make_store
from test_read_flow import fixture
from test_payload import payload_plan
import test_host_authority as host_module

BASE='https://rickandmortyapi.com'; URL=BASE+'/graphql'
QUERY='query Page($p:Int!){episodes(page:$p){info{next count pages} results{id}}}'
EVIDENCE=BASE+'/documentation'


def rule_for(policy):
    r=payload_plan(policy,'json','application/json',{'query':QUERY,'variables':{'p':{'$field':'position'}}})
    r.update(operation='public_search',contract='episodes',evidence=EVIDENCE,filters={},pairs=[],pages=2,
             paging=dict(version=2,kind='page',field='position',source=dict(kind='json',path=['episodes','info','next']),start=1,identity=['code'],duplicates='identical'),
             result=dict(path=['episodes','results'],fields={'id':'code'},empty=True))
    step=r['steps'][0];step.update(url=URL,headers={},mapping={},accept='application/json')
    step['codec']['schema']=dict(type='object',properties={'position':dict(type='integer')},required=['position'],additionalProperties=False)
    step['codec']['protocol']=dict(kind='graphql',max_items=1,document=QUERY,name='Page')
    return r


def setup(root):
    policy,plan,_,path,profile=fixture(root,bank='pubtest')
    obj=json.loads(profile.read_text(encoding='utf-8-sig'))
    obj.update(bank_name='Public episodes metadata acceptance service (not a bank)',official_domains=['rickandmortyapi.com'],base_url=BASE+'/',source_routes={'branches':[URL]},read_contracts={'public_search':'episodes'})
    profile.write_text(json.dumps(obj));loaded=load_profile(profile)
    policy.update(domains=['rickandmortyapi.com'],seeds=[URL],profile_sha256=host_module.digest(profile))
    rule=rule_for(policy)
    return policy,plan,loaded,path,profile,rule


def child(config,mode):
    cfg=json.loads(Path(config).read_text())
    with tempfile.TemporaryDirectory(prefix='p16_l1_child_') as td:
        root=Path(td);policy,plan,loaded,path,profile,rule=setup(root)
        rule=cfg['rule'];policy['reads']=[rule]
        if mode=='resume':rule['expires']=cfg['fresh_expiry']
        host_module.validate(policy,plan,loaded.profile,path,profile)
        binding=ContinuationBinding(cfg['actor'],cfg['continuation'],cfg['first_session'] if mode=='writer' else cfg['second_session'],cfg.get('first_session') if mode=='resume' else None,cfg.get('first_run') if mode=='resume' else None,delivered_through=cfg.get('delivered_through') if mode=='resume' else None)
        host=DurableHost(policy,root/'audit.jsonl',60,loaded=loaded,checkpoint_store=make_store(),binding=binding)
        provider=host_module.Provider(host.channel()); source=SourceClient(loaded)
        adapter=GenericBankAdapter(loaded,client=source,authorization_provider=provider);adapter.session_id=binding.session
        try:
            result=adapter._read_contract('public_search',{},limit=cfg['limit'] if mode=='writer' else 1024)
            info=dict(status=result.status,rows=[x['code'] for x in result.data['items']],run=policy['run_id'],session=binding.session,requests=host.requests,used=host.used,settled=not host.active and host.reserved==0,freshness=result.freshness,
                sources=[{k:v for k,v in x.items() if k in ('http_status','status_code','status','response_body_bytes','freshness','continued_after_parent_sha256','continuation_v1')} for x in result.sources])
            print(json.dumps(info),flush=True)
            if mode=='writer':sys.stdin.read()
        except SourceError as e:
            print(json.dumps(dict(status='denied',code=e.code,requests=host.requests,diagnostic=getattr(e,'diagnostic',None))),flush=True)
            raise
        finally:host.close()
        if host.failure or provider.failed:raise RuntimeError('candidate settlement failed')


def main():
    if os.environ.get('P16_L1_PUBLIC')!='1':raise RuntimeError('explicit public read probe required')
    make_store().migrate()
    # Independent API oracle; no Core/Host implementation generates expected IDs.
    oracle=[]
    with httpx.Client(timeout=12,follow_redirects=False) as c:
        for p in (1,2,3):
            r=c.post(URL,json={'query':QUERY,'variables':{'p':p}});r.raise_for_status();doc=r.json()['data']['episodes'];oracle.extend(x['id'] for x in doc['results'])
            assert doc['info']['next']==(p+1 if p<3 else None)
    assert oracle==[str(x) for x in range(1,52)]
    with tempfile.TemporaryDirectory(prefix='p16_l1_parent_') as td:
        root=Path(td);_,_,_,_,_,rule=setup(root)
        cfg=dict(rule=rule,limit=21,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex,fresh_expiry=(datetime.fromisoformat(rule['expires'])-timedelta(seconds=5)).isoformat())
        p=root/'binding.json';p.write_text(json.dumps(cfg));args=[sys.executable,str(Path(__file__).resolve()),'child',str(p)]
        with subprocess.Popen(args+['writer'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
            try:
                ready=queue.Queue(maxsize=1);threading.Thread(target=lambda:ready.put(proc.stdout.readline()),daemon=True).start();line=ready.get(timeout=60)
                if not line:raise RuntimeError('writer failed: '+proc.stderr.read())
                first=json.loads(line);print('L1_FIRST',json.dumps(first),flush=True)
                assert first['status']=='partial' and first['rows']==oracle[:cfg['limit']] and first['settled'] and first['requests']==2 and first['freshness']=='live'
                cfg['first_run']=first['run'];cfg['delivered_through']=len(first['rows']);p.write_text(json.dumps(cfg));proc.kill();proc.wait(timeout=15)
            finally:
                if proc.poll() is None:proc.kill();proc.wait(timeout=15)
        proc=subprocess.run(args+['resume'],capture_output=True,text=True,timeout=60)
        if not proc.stdout:raise RuntimeError('resume failed: '+proc.stderr)
        second=json.loads(proc.stdout);print('L1_RESUME',json.dumps(second),flush=True)
        assert proc.returncode==0 and second['status']=='ok' and first['rows']+second['rows']==oracle and second['requests']==1 and second['settled'] and second['freshness']=='live'
        assert first['run']!=second['run'] and first['session']!=second['session']
        print('P16_L1_F01_F03_PASS_51_RECORDS_3_DISPATCHES',flush=True)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='child':child(sys.argv[2],sys.argv[3])
    else:main()
