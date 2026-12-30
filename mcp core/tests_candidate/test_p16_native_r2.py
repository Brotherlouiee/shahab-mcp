"""P16 native R2 through three independent real Host/worker generations.
Existing P08 gate/controller, real local TLS peer, retained PostgreSQL, no product.
"""
import json, os, sys, subprocess, tempfile, time, unittest, uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/x) for x in ('src','scripts','tests_candidate')]
import httpx
from test_p16_durable_host import configure,ORACLE
from test_p16_postgres_store import make_store
from test_read_flow import fixture,search
from test_wire import server
from test_p08_r2_e2e import native_spec
from shahab_mcp_core.read_checkpoint import digest,semantic_rule_digest
from shahab_mcp_core.source import SourceClient,SourceError
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core import read_wire
from shahab_mcp_core.profile import load_profile
from p16_durable_host import DurableHost,ContinuationBinding
import test_host_authority as host_module
from resource_runtime import RuntimeController,SharedRuntimeCapacity

GATE=ROOT/'scripts/resource_gate.py'

def worker(channel,profile,session,port,ca,out,case):
    loaded=load_profile(profile);provider=host_module.Provider(channel)
    def peer(req):
        return read_wire.perform(req,'127.0.0.1',int(port),Path(ca))
    client=SourceClient(loaded,transport=None if case=='public' else httpx.MockTransport(peer));adapter=GenericBankAdapter(loaded,client=client,authorization_provider=provider);adapter.session_id=session
    if case=='loss':
        record=provider.record_response_bytes
        def lost_after_record(reservation,count):
            assert record(reservation,count) is True
            os._exit(73)
        provider.record_response_bytes=lost_after_record
    try:
        result=adapter._read_contract('public_search',{}) if case=='public' else search(adapter)
        doc=dict(status=result.status,rows=result.data['items'],sources=[dict(status_code=x.get('status_code'),freshness=x.get('freshness')) for x in result.sources])
    except SourceError as e:doc=dict(status='denied',code=e.code,diagnostic=getattr(e,'diagnostic',None))
    finally:client.close()
    Path(out).write_text(json.dumps(doc))


def host_generation(config,port,ca):
    cfg=json.loads(Path(config).read_text());rule=cfg['rule'];session=cfg['session']
    with tempfile.TemporaryDirectory(prefix='p16_r2_host_') as td:
        root=Path(td)
        if cfg.get('public'):
            policy,plan,loaded,path,profile,_=public_setup(root)
        else:policy,plan,loaded,path,profile=fixture(root)
        policy['version']=4;policy['reads']=[rule]
        if cfg.get('budget') is not None:policy['requests']=cfg['budget']
        host_module.validate(policy,plan,loaded.profile,path,profile)
        spec=rule['resource_policy_v1']['runtime_memory'];pool=SharedRuntimeCapacity({k:v for k,v in spec.items() if k!='backend'})
        controller=RuntimeController(spec,policy['run_id'],sys.executable,time.monotonic()+60,cgroup_parent=os.environ.get('P16_NATIVE_CGROUP_PARENT'),shared_capacity=pool)
        binding=ContinuationBinding(cfg['actor'],cfg['continuation'],session,cfg.get('previous_session'),cfg.get('previous_run'),delivered_through=cfg.get('delivered_through'),recover_pending=bool(cfg.get('recover_pending')))
        host=DurableHost(policy,root/'audit.jsonl',60,loaded=loaded,resource_runtime=controller,checkpoint_store=make_store(),binding=binding)
        channel=host.channel();result=root/'worker.json';proc=None
        try:
            proc=subprocess.Popen([sys.executable,'-I','-B',str(GATE),str(channel),str(Path(__file__).resolve()),'--worker',str(channel),str(profile),session,port,ca,str(result),'public' if cfg.get('public') else 'loss' if cfg.get('worker_loss') else 'normal'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            stdout,stderr=proc.communicate(timeout=55)
            if cfg.get('worker_loss'):
                if proc.returncode!=73 or result.exists():raise RuntimeError('actual native worker loss not observed')
                doc=dict(status='worker_lost',rows=[])
            else:
                if proc.returncode!=0 or not result.is_file():raise RuntimeError('native worker failed: '+stderr[-2000:])
                doc=json.loads(result.read_text())
            doc.update(run=policy['run_id'],session=session,host_pid=os.getpid(),worker_pid=proc.pid,requests=host.requests,used=host.used,settled=not host.active and host.reserved==0)
        finally:
            host.close()
            if proc is not None and proc.poll() is None:proc.kill();proc.wait(timeout=10)
        entries=[json.loads(line) for line in (root/'audit.jsonl').read_text(encoding='utf-8').splitlines()]
        receipt=next((x['receipt'] for x in entries if x['event']=='resource_receipt'),None)
        doc['native']=controller.final_evidence;doc['host_failure']=host.failure
        doc['receipt']=receipt;doc['reconciled']=any(x['event']=='resource_receipt_reconciliation' and x['consistent'] for x in entries)
        print(json.dumps(doc),flush=True)


class NativeContinuation(unittest.TestCase):
    def _generations(self, *, exhaust=False):
        if sys.platform.startswith('linux') and not os.environ.get('P16_NATIVE_CGROUP_PARENT'):
            self.skipTest('native Linux cgroup not delegated: BLOCKED, not PASS')
        make_store().migrate();received=[]
        def peer(body):
            page=json.loads(body)['after'];row=ORACLE[page-1];return json.dumps(dict(items=[dict(id=row['code'],name=row['name'])],next=page+1 if page<3 else None)).encode()
        with tempfile.TemporaryDirectory(prefix='p16_native_r2_parent_') as td,server('1.0',received,peer) as (port,ca):
            root=Path(td);policy,*_=fixture(root);rule=configure(policy);rule['pages']=1
            step=rule['steps'][0];rule['resource_policy_v1']=dict(version=1,step_limits={step['id']:dict(representation_bytes=512,encode_intermediate_bytes=[],decode_intermediate_bytes=[4096])},codec_input_bytes_total=300 if exhaust else 10000,codec_output_bytes_total=300 if exhaust else 10000,managed_live_bytes=1024*1024,runtime_memory=native_spec())
            cfg=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,session=uuid.uuid4().hex)
            path=root/'binding.json';rows=[];total_in=total_out=0;identities=[]
            for i in range(3):
                if i==2 and not exhaust:
                    from copy import deepcopy
                    invalid=deepcopy(cfg);invalid['session']=uuid.uuid4().hex;invalid['rule']['resource_policy_v1']['codec_input_bytes_total']=10000
                    path.write_text(json.dumps(invalid));blocked=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--host',str(path),str(port),str(ca)],capture_output=True,text=True,timeout=85)
                    self.assertEqual(blocked.returncode,0,blocked.stderr[-2000:]);bad=json.loads(blocked.stdout);self.assertEqual(bad['status'],'denied');self.assertEqual(bad['requests'],0)
                path.write_text(json.dumps(cfg));proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--host',str(path),str(port),str(ca)],capture_output=True,text=True,timeout=85)
                self.assertEqual(proc.returncode,0,proc.stderr[-2000:]);doc=json.loads(proc.stdout);print('V14_R2_GENERATION',i+1,doc,flush=True)
                if exhaust and i==2:
                    self.assertEqual(doc['status'],'denied',doc)
                    self.assertTrue(doc['host_failure'] or not doc['reconciled'])
                    self.assertLessEqual(len(received),3)
                    cfg.update(previous_run=doc['run'],previous_session=cfg['session'],session=uuid.uuid4().hex,delivered_through=len(rows))
                    path.write_text(json.dumps(cfg));denied=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--host',str(path),str(port),str(ca)],capture_output=True,text=True,timeout=85)
                    self.assertEqual(denied.returncode,0,denied.stderr[-2000:]);again=json.loads(denied.stdout);self.assertEqual(again['status'],'denied');self.assertEqual(again['requests'],0)
                    key=digest(dict(actor=cfg['actor'],continuation=cfg['continuation'],bank='alpha',operation=rule['operation'],contract=rule['contract'],filters=rule['filters'],rule=semantic_rule_digest(rule)))
                    with make_store().acquire(key) as lease:
                        # Incomplete native evidence remains a sealed failure,
                        # not a newly usable budget. Inspect encrypted row state.
                        record=lease.read_record(allow_pending=True);self.assertFalse(record['native_accounting']['complete']);self.assertEqual(record['native_accounting']['generations'],2)
                    print('V14_R2_CUMULATIVE_CAP_DENIED_NO_RESET',flush=True);return
                self.assertEqual(doc['status'],'ok' if i==2 else 'partial',doc);self.assertTrue(doc['settled']);self.assertTrue(doc['reconciled']);self.assertIsNone(doc['host_failure']);self.assertEqual(doc['requests'],1)
                receipt=doc['receipt'];self.assertTrue(receipt['evidence_complete']);self.assertTrue(receipt['managed_verified']);self.assertEqual(receipt['managed_live_bytes'],0);self.assertEqual(doc['native'].get('active_processes',len(doc['native'].get('members',[]))),0)
                rows+=doc['rows'];total_in+=receipt['codec_input_bytes_total'];total_out+=receipt['codec_output_bytes_total'];identities.append((doc['host_pid'],doc['worker_pid'],doc['run'],doc['session']))
                cfg.update(previous_run=doc['run'],previous_session=cfg['session'],session=uuid.uuid4().hex,delivered_through=len(rows))
                if i==0 and not exhaust:
                    cfg['budget']=3
                    rule['resource_policy_v1']['codec_input_bytes_total']=500
                    rule['resource_policy_v1']['codec_output_bytes_total']=500
            self.assertEqual(rows,ORACLE);self.assertEqual(len(received),3);self.assertEqual(len(set(x[2] for x in identities)),3)
            key=digest(dict(actor=cfg['actor'],continuation=cfg['continuation'],bank='alpha',operation=rule['operation'],contract=rule['contract'],filters=rule['filters'],rule=semantic_rule_digest(rule)))
            with make_store().acquire(key) as lease:
                rec=lease.read_record();native=rec.get('native_accounting')
                print('V14_R2_ACCOUNTING',dict(expected_input=total_in,expected_output=total_out,native=native),flush=True)
                self.assertIsNotNone(native,'native R2 cumulative receipt not persisted')
                self.assertEqual((native['codec_input'],native['codec_output']),(total_in,total_out));self.assertTrue(native['complete']);self.assertEqual(native['codec_input_limit'],500);self.assertEqual(native['codec_output_limit'],500)
            # Terminal acknowledgement is a verified local no-work native flow,
            # not a reason to synthesize a request or weaken P08 reconciliation.
            path.write_text(json.dumps(cfg));ack=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--host',str(path),str(port),str(ca)],capture_output=True,text=True,timeout=85)
            self.assertEqual(ack.returncode,0,ack.stderr[-2000:]);doc=json.loads(ack.stdout)
            self.assertEqual(doc['status'],'ok',doc);self.assertEqual(doc['rows'],[]);self.assertEqual(doc['requests'],0);self.assertEqual(len(received),3);self.assertTrue(doc['reconciled']);self.assertTrue(doc['settled']);self.assertTrue(doc['receipt']['evidence_complete'])
            from p16_checkpoint_store import CheckpointDenied
            with make_store().acquire(key) as lease:
                with self.assertRaises(CheckpointDenied):lease.read_record()
            print('V14_R2_TERMINAL_ACK_VERIFIED_ZERO_DISPATCH',flush=True)

    def test_three_native_generations(self):self._generations()
    def test_native_cumulative_cap_not_reset(self):self._generations(exhaust=True)
    def test_native_worker_loss_remains_unresolved(self):
        if sys.platform.startswith('linux') and not os.environ.get('P16_NATIVE_CGROUP_PARENT'):
            self.skipTest('native Linux cgroup not delegated: BLOCKED, not PASS')
        make_store().migrate();received=[]
        def peer(body):
            row=ORACLE[0];return json.dumps(dict(items=[dict(id=row['code'],name=row['name'])],next=2)).encode()
        with tempfile.TemporaryDirectory(prefix='p16_native_r2_loss_') as td,server('1.0',received,peer) as (port,ca):
            root=Path(td);policy,*_=fixture(root);rule=configure(policy);rule['pages']=1
            step=rule['steps'][0];rule['resource_policy_v1']=dict(version=1,step_limits={step['id']:dict(representation_bytes=512,encode_intermediate_bytes=[],decode_intermediate_bytes=[4096])},codec_input_bytes_total=10000,codec_output_bytes_total=10000,managed_live_bytes=1024*1024,runtime_memory=native_spec())
            cfg=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,session=uuid.uuid4().hex,worker_loss=True);path=root/'binding.json';path.write_text(json.dumps(cfg))
            args=[sys.executable,str(Path(__file__).resolve()),'--host',str(path),str(port),str(ca)]
            proc=subprocess.run(args,capture_output=True,text=True,timeout=85);self.assertEqual(proc.returncode,0,proc.stderr[-2000:]);first=json.loads(proc.stdout)
            self.assertEqual(first['status'],'worker_lost');self.assertFalse(first['settled']);self.assertIsNone(first['receipt']);self.assertEqual(first['requests'],1);self.assertEqual(len(received),1)
            self.assertEqual(first['native'].get('active_processes',len(first['native'].get('members',[]))),0)
            key=digest(dict(actor=cfg['actor'],continuation=cfg['continuation'],bank='alpha',operation=rule['operation'],contract=rule['contract'],filters=rule['filters'],rule=semantic_rule_digest(rule)))
            with make_store().acquire(key) as lease:
                rec=lease.read_record(allow_pending=True);self.assertFalse(rec['native_accounting']['complete']);self.assertTrue(rec['pending']);self.assertEqual(rec['pending_accounting']['charges']['requests'],1)
            cfg.update(previous_run=first['run'],previous_session=cfg['session'],session=uuid.uuid4().hex,delivered_through=0,worker_loss=False,recover_pending=True);path.write_text(json.dumps(cfg))
            proc=subprocess.run(args,capture_output=True,text=True,timeout=85);self.assertEqual(proc.returncode,0,proc.stderr[-2000:]);second=json.loads(proc.stdout);self.assertEqual(second['status'],'denied');self.assertEqual(second['requests'],0);self.assertEqual(len(received),1)
            print('V14_R2_WORKER_LOSS_UNRESOLVED_NO_RESET_NO_ORPHAN',flush=True)


PUBLIC_QUERY='query Page($p:Int!){episodes(page:$p){info{next count pages} results{id characters{id}}}}'
def public_setup(root):
    from p16_v14_live_probe import setup
    policy,plan,loaded,path,profile,rule=setup(root)
    doc=json.loads(profile.read_text());doc['runtime']['max_response_bytes']=32768;profile.write_text(json.dumps(doc));loaded=load_profile(profile)
    policy.update(profile_sha256=host_module.digest(profile),response_bytes=32768,total_bytes=131072)
    rule.update(pages=1,max_bytes=32768)
    step=rule['steps'][0];step['codec']['template']['query']=PUBLIC_QUERY;step['codec']['protocol']['document']=PUBLIC_QUERY
    step['wire']=dict(version='1.1',request=[],response=['gzip'],ratio=100,raw_limit=4096)
    rule['resource_policy_v1']=dict(version=1,step_limits={step['id']:dict(representation_bytes=1024,encode_intermediate_bytes=[],decode_intermediate_bytes=[])},codec_input_bytes_total=8192,codec_output_bytes_total=65536,managed_live_bytes=1024*1024,runtime_memory=native_spec())
    return policy,plan,loaded,path,profile,rule


def public_native():
    if os.environ.get('P16_L1_PUBLIC')!='1':raise RuntimeError('explicit L1 read probe required')
    make_store().migrate();oracle=[]
    from p16_v14_live_probe import URL
    with httpx.Client(timeout=12,follow_redirects=False) as c:
        for page in (1,2,3):
            r=c.post(URL,json={'query':PUBLIC_QUERY,'variables':{'p':page}},headers={'Accept-Encoding':'gzip'});r.raise_for_status();assert r.headers.get('content-encoding')=='gzip';data=r.json()['data']['episodes'];oracle.extend(x['id'] for x in data['results'])
    assert oracle==[str(x) for x in range(1,52)]
    with tempfile.TemporaryDirectory(prefix='p16_native_public_parent_') as td:
        root=Path(td);_,_,_,_,_,rule=public_setup(root);cfg=dict(rule=rule,public=True,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,session=uuid.uuid4().hex)
        path=root/'binding.json';rows=[];total_in=total_out=0
        for i in range(3):
            path.write_text(json.dumps(cfg));proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--host',str(path),'0',''],capture_output=True,text=True,timeout=85)
            assert proc.returncode==0,proc.stderr[-2000:];doc=json.loads(proc.stdout);print('V14_R2_PUBLIC_GENERATION',i+1,doc,flush=True)
            assert doc['status']==('ok' if i==2 else 'partial') and doc['settled'] and doc['reconciled'] and doc['requests']==1 and doc['receipt']['evidence_complete'] and doc['receipt']['managed_live_bytes']==0
            assert all(x['status_code']==200 and x['freshness']=='live' for x in doc['sources'])
            rows.extend(x['code'] for x in doc['rows']);total_in+=doc['receipt']['codec_input_bytes_total'];total_out+=doc['receipt']['codec_output_bytes_total'];cfg.update(previous_run=doc['run'],previous_session=cfg['session'],session=uuid.uuid4().hex,delivered_through=len(rows))
        assert rows==oracle
        key=digest(dict(actor=cfg['actor'],continuation=cfg['continuation'],bank='pubtest',operation=rule['operation'],contract=rule['contract'],filters=rule['filters'],rule=semantic_rule_digest(rule)))
        with make_store().acquire(key) as lease:
            record=lease.read_record();native=record['native_accounting'];assert native['complete'] and native['generations']==3 and (native['codec_input'],native['codec_output'])==(total_in,total_out)
            print('P16_L1_NATIVE_R2_PASS',native,flush=True)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':worker(*sys.argv[2:])
    elif len(sys.argv)>1 and sys.argv[1]=='--host':host_generation(*sys.argv[2:])
    elif len(sys.argv)>1 and sys.argv[1]=='--public':public_native()
    else:unittest.main()
