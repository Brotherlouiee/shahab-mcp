"""Independent actual Host processes, PostgreSQL, and a real TLS test peer.

Uses the existing wire peer and Host validation. All data are synthetic. No
access to any bank or the operational Backend is made.
"""
from __future__ import annotations

import json
import http.server
import os
import http.client
import socket
import ssl
from contextlib import contextmanager
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid

import httpx
from p16_durable_host import ContinuationBinding, DurableHost
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.source import SourceClient, SourceError
from shahab_mcp_core import read_wire
import test_host_authority as host_module
from test_p16_postgres_store import make_store
from sqlalchemy import text
from test_read_flow import fixture, search
import test_r17_paging as paging_tests
from test_wire import server, wire, certificate
from shahab_mcp_core.read_checkpoint import digest, semantic_rule_digest
from r01_fixture import binding as field_binding


ORACLE = [dict(code="r1", name="one"), dict(code="r2", name="two"), dict(code="r3", name="three")]


def configure(policy):
    rule = paging_tests.Paging().config(policy, "page", 1)
    rule["pages"] = 2
    rule["steps"][0]["codec"]["schema"]["properties"]["position"] = dict(type="integer")
    rule["steps"][0]["wire"] = wire("1.0")
    return rule


def child(config_file, port, ca, mode):
    config = json.loads(Path(config_file).read_text())
    with tempfile.TemporaryDirectory(prefix="p16_actual_host_") as td:
        root = Path(td)
        policy, plan, loaded, path, profile = fixture(root)
        policy["version"] = 4
        policy["reads"] = [config["rule"]]
        if mode not in ("writer","writer_unpublished") and config.get("fresh_expiry"):
            config["rule"]["expires"] = config["fresh_expiry"]
        if mode not in ("writer","writer_unpublished") and config.get("fresh_budget") is not None:
            policy["requests"] = config["fresh_budget"]
        if mode not in ("writer","writer_unpublished") and config.get("incompatible_rule"):
            config["rule"]["pages"] += 1
        if mode == "budget_denied":
            policy["requests"] = 2
        if mode in ("writer","writer_unpublished"):
            binding = ContinuationBinding(config["actor"], config["continuation"], config["first_session"],
                                          rebuild_steps=tuple(config.get("rebuild_steps", ())))
        else:
            binding = ContinuationBinding(config["actor"] if mode != "other_actor" else "other-actor-fixture",
                config["continuation"], config["second_session"],
                config["first_session"] if mode != "no_resume" else None,
                config["first_run"] if mode != "no_resume" else None,
                tuple(config.get("rebuild_steps", ())) if mode != "missing_rebuild" else (),
                config.get("delivered_through") if mode not in ("no_resume","missing_delivery") else None,
                recover_pending=bool(config.get("fault")) and mode=="resume")
        host_module.validate(policy, plan, loaded.profile, path, profile)
        class FaultHost(DurableHost):
            def _handle(self, owner, method, a):
                fault=config.get('fault') if mode=='writer' else None
                def pause(label):
                    print(json.dumps(dict(fault=label,run=policy['run_id'],session=binding.session,requests=self.requests)),flush=True)
                    threading.Event().wait()
                if fault=='before_reserve' and method=='reserve' and self.requests==1:pause(fault)
                if fault=='before_first_reserve' and method=='reserve' and self.requests==0:pause(fault)
                if fault=='during_commit' and method=='read_checkpoint' and (a.get('checkpoint') or {}).get('payload',{}).get('committed_pages')==2:
                    from sqlalchemy import event
                    event.listen(self._leases[owner].conn,'commit',lambda conn:pause(fault),once=True)
                result=super()._handle(owner,method,a)
                if fault=='after_fence' and method=='reserve' and result and self.requests==2:pause(fault)
                if fault=='after_dispatch' and method=='reserve' and result and self.requests==2:
                    print(json.dumps(dict(fault=fault,run=policy['run_id'],session=binding.session,requests=self.requests)),flush=True)
                if fault=='after_response' and method=='settle' and result and self.requests==2:pause(fault)
                return result
        host = (FaultHost if config.get('fault') else DurableHost)(policy, root/"audit.jsonl", 60, loaded=loaded,
                           checkpoint_store=make_store(), binding=binding)
        provider = host_module.Provider(host.channel())
        if mode in ("wrong_bank", "wrong_contract"):
            reply=provider.open_flow(bank_id="other" if mode=="wrong_bank" else policy["bank_id"],
                session_id=binding.session,operation=config["rule"]["operation"],
                contract="other" if mode=="wrong_contract" else config["rule"]["contract"],filters=config["rule"]["filters"])
            if reply:raise RuntimeError("cross-context flow was accepted")
            host.close()
            print(json.dumps({"status":"denied","requests":host.requests}),flush=True)
            return
        def local_peer(req):
            if "approved_wire" in req.extensions:
                return read_wire.perform(req, "127.0.0.1", int(port), Path(ca))
            # GET does not support POST-only wire contract. Connect only to the
            # verified local TLS peer while keeping hostname verification.
            if req.method != "GET" or req.url.host != "alpha.example.test":
                raise RuntimeError("unexpected local test request")
            tls=ssl.create_default_context(cafile=ca)
            class LocalHTTPS(http.client.HTTPSConnection):
                def connect(self):
                    raw=socket.create_connection(("127.0.0.1",int(port)),timeout=4)
                    self.sock=tls.wrap_socket(raw,server_hostname=self.host)
            conn=LocalHTTPS(req.url.host,int(port),timeout=4,context=tls)
            try:
                conn.request("GET",req.url.raw_path.decode(),headers=dict(req.headers))
                response=conn.getresponse()
                return httpx.Response(response.status,headers=response.getheaders(),content=response.read())
            finally:conn.close()
        client = SourceClient(loaded, transport=httpx.MockTransport(local_peer))
        adapter = GenericBankAdapter(loaded, client=client, authorization_provider=provider)
        adapter.session_id = binding.session
        try:
            if "limit" in config:
                result = adapter._read_contract("branches", paging_tests.FILTERS, limit=config["limit"])
            else:
                result = search(adapter)
        except SourceError as e:
            denied={"status":"denied", "requests":host.requests}
            if mode=="writer":denied.update(code=e.code,diagnostic=getattr(e,"diagnostic",None))
            print(json.dumps(denied), flush=True)
            if mode != "writer":
                host.close()
                return
            raise
        result_doc = dict(status=result.status, rows=result.data["items"], run=policy["run_id"],
                          session=binding.session, requests=host.requests, used=host.used,
                          settled=not host.active and host.reserved==0,
                          continuation=[x.get("continuation_v1") for x in result.sources if x.get("continuation_v1")])
        if config.get("sensitive_fixture"):
            # Never include the raw synthetic nonce or cookie in private logs,
            # receipt, output or retained evidence. Only examine test files.
            forbidden=b"synthetic-private-nonce-"
            if forbidden in json.dumps(result.model_dump(mode="json"),ensure_ascii=False).encode():
                raise RuntimeError("sensitive value leaked in result")
            if any(forbidden in f.read_bytes() for f in root.rglob("*") if f.is_file()):
                raise RuntimeError("sensitive value leaked in evidence")
        if mode in ("writer","writer_unpublished"):
            if mode=="writer_unpublished":
                # Witness completed Core/Host settlement, do not deliver rows to consumer.
                print(json.dumps(dict(run=policy["run_id"],session=binding.session,requests=host.requests,settled=result_doc["settled"],committed_not_delivered=True)),flush=True)
            else:print(json.dumps(result_doc), flush=True)
            # Parent forcibly terminates this actual Host process. Do not call
            # shutdown or copy state to the next process.
            sys.stdin.read()
        else:
            host.close()
            if host.failure or provider.failed:
                raise RuntimeError("actual Host settlement failed")
            print(json.dumps(result_doc), flush=True)


@contextmanager
def multi_peer(received, *, secret=False, changed_public=False, reflect_secret=False):
    with tempfile.TemporaryDirectory() as td:
        ca,key=certificate(Path(td))
        preparations=[]
        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version="HTTP/1.0"
            def log_message(self,*a): pass
            def send_json(self,doc,compress=True,cookie=None):
                raw=json.dumps(doc).encode()
                if compress:raw=read_wire.encode(raw,["deflate","gzip"])
                self.send_response(200)
                self.send_header("Content-Type","application/json")
                if compress:self.send_header("Content-Encoding","deflate, gzip")
                if cookie:self.send_header("Set-Cookie",f"sid={cookie}; Secure; Path=/")
                self.send_header("Content-Length",str(len(raw)))
                self.end_headers(); self.wfile.write(raw)
            def do_GET(self):
                if self.path!="/prepare": self.send_error(404); return
                token=("synthetic-private-nonce-"+str(len(preparations)+1)) if secret else (
                    "public-altered" if changed_public and preparations else "public-stable")
                preparations.append(token); received.append(("prepare",None))
                self.send_json(dict(key=token),compress=False,cookie=token if secret else None)
            def do_POST(self):
                if self.path!="/search": self.send_error(404); return
                body=json.loads(read_wire.decode(self.rfile.read(int(self.headers["Content-Length"])),["gzip"],4096,100))
                if (not preparations or body.get("nonce")!=preparations[-1]
                    or (secret and self.headers.get("Cookie") != "sid="+preparations[-1])):
                    self.send_error(403); return
                page=body["after"]; row=ORACLE[page-1]; received.append(("page",page))
                self.send_json(dict(items=[dict(id=row["code"],name=preparations[-1] if reflect_secret else row["name"])],next=page+1 if page<3 else None))
        srv=http.server.HTTPServer(("127.0.0.1",0),Handler)
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.load_cert_chain(ca,key)
        srv.socket=context.wrap_socket(srv.socket,server_side=True)
        thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
        try: yield srv.server_port,ca,preparations
        finally: srv.shutdown();srv.server_close();thread.join()


def multi_configure(policy, *, secret):
    rule=configure(policy)
    last=rule["steps"][0]
    last["codec"]["template"]["nonce"]={"$field":"nonce"}
    last["codec"]["schema"]["properties"]["nonce"]=dict(type="string",maxLength=128)
    last["codec"]["schema"]["required"].append("nonce")
    bind=field_binding("prepare",dict(kind="json",path=["key"]),"nonce")
    bind["class"]="SECRET" if secret else "PUBLIC"
    if not secret:
        bind["schema"]=dict(type="string",enum=["public-stable","public-altered"])
        last["codec"]["schema"]["properties"]["nonce"]=bind["schema"].copy()
    last["bindings"]=[bind]
    prep=dict(id="prepare",method="GET",url="https://alpha.example.test/prepare",accept="application/json",
              codec=None,mapping={},headers=last["headers"].copy(),bindings=[],send=[],set=[])
    if secret:
        rule["cookies"]={"sid":"/"}
        prep["set"]=["sid"]
        last["send"]=["sid"]
    rule["steps"].insert(0,prep)
    return rule


def restart_test_cluster():
    """Only the independently initialized and guarded P16 test cluster."""
    store=make_store()
    data=Path(os.environ["P16_TEST_DATA_DIRECTORY"]).resolve()
    binary=Path(os.environ["P16_TEST_PG_BINDIR"])/("pg_ctl.exe" if os.name=="nt" else "pg_ctl")
    log=Path(os.environ["P16_TEST_PG_LOG"])
    with store.engine.connect() as conn:
        store._guard(conn)
        before=conn.execute(text("SELECT pg_postmaster_start_time()")).scalar_one()
    # Do not capture pipes inherited by the detached Windows postmaster.
    with (log.parent/"restart-control.log").open("ab") as control_log:
        subprocess.run([str(binary),"-D",str(data),"-w","stop","-m","fast"],check=True,
                       stdout=control_log,stderr=subprocess.STDOUT,timeout=45)
        subprocess.run([str(binary),"-D",str(data),"-l",str(log),"-w","start"],check=True,
                       stdout=control_log,stderr=subprocess.STDOUT,timeout=45)
    with store.engine.connect() as conn:
        store._guard(conn)
        after=conn.execute(text("SELECT pg_postmaster_start_time()")).scalar_one()
    if after <= before:raise AssertionError("independent PostgreSQL restart not observed")


class DurableActualHostTests(unittest.TestCase):
    def single_case(self, *, quota_exhausted=False):
        make_store().migrate()
        received = []
        def oracle(body):
            page = json.loads(body)["after"]
            row = ORACLE[page-1]
            return json.dumps(dict(items=[dict(id=row["code"],name=row["name"])],
                                   next=page+1 if page<3 else None)).encode()
        with tempfile.TemporaryDirectory(prefix="p16_candidate_parent_") as td, server("1.0", received, oracle) as (port,ca):
            root = Path(td)
            policy, *_ = fixture(root)
            config = dict(rule=configure(policy), actor=uuid.uuid4().hex, continuation=uuid.uuid4().hex,
                          first_session=uuid.uuid4().hex, second_session=uuid.uuid4().hex)
            if quota_exhausted:
                config["rule"]["quota"]=dict(outbound=65536,raw=8192,streams=2)
            path = root/"binding.json"
            path.write_text(json.dumps(config))
            args = [sys.executable, str(Path(__file__).resolve()), "child", str(path), str(port), str(ca)]
            with subprocess.Popen(args+["writer"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) as proc:
                try:
                    ready=queue.Queue(maxsize=1)
                    reader=threading.Thread(target=lambda: ready.put(proc.stdout.readline()), daemon=True)
                    reader.start()
                    line=ready.get(timeout=20)
                    if not line: self.fail("writer failed: "+proc.stderr.read())
                    first=json.loads(line)
                    self.assertEqual(first["status"],"partial", first)
                    self.assertEqual(first["rows"],ORACLE[:2])
                    self.assertTrue(first["settled"])
                    self.assertEqual(first["requests"],2)
                    config["first_run"]=first["run"];config["delivered_through"]=len(first["rows"])
                    path.write_text(json.dumps(config))
                    proc.kill()
                    proc.wait(timeout=10)
                    self.assertNotEqual(proc.returncode,0)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=10)
            # Required in the isolated CI harness; never restart an ambient server.
            if os.environ.get("P16_TEST_RESTART_CLUSTER") == "1":
                restart_test_cluster()
                print("P16_HOST_CHECKPOINT_POSTGRES_RESTART_OBSERVED",flush=True)
            for denial in ("no_resume","other_actor","wrong_bank","wrong_contract","budget_denied","missing_delivery"):
                rejected=subprocess.run(args+[denial],check=True,capture_output=True,text=True,timeout=20)
                self.assertEqual(json.loads(rejected.stdout),dict(status="denied",requests=0),rejected.stderr)
                self.assertEqual(len(received),2)
            resumed=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=20)
            second=json.loads(resumed.stdout)
            if quota_exhausted:
                self.assertEqual(second,dict(status="denied",requests=0))
                self.assertEqual(len(received),2)
                return
            self.assertEqual(second["status"],"ok",second)
            self.assertEqual(second["rows"],ORACLE[2:])
            self.assertEqual(first["rows"]+second["rows"],ORACLE)
            self.assertNotEqual(first["session"],second["session"])
            self.assertNotEqual(first["run"],second["run"])
            self.assertTrue(second["settled"])
            self.assertEqual(second["requests"],1)
            self.assertEqual([json.loads(body)["after"] for _,body in received],[1,2,3])
            self.assertEqual(second["continuation"][0]["previous_run"],first["run"])
            rejected=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=20)
            self.assertEqual(json.loads(rejected.stdout),dict(status="denied",requests=0))
            self.assertEqual(len(received),3)


    def _fresh_rule_probe(self, *, fresh_expiry=False, fresh_budget=None, incompatible_rule=False):
        from datetime import datetime, timedelta
        make_store().migrate()
        received=[]
        def oracle(body):
            page=json.loads(body)["after"]
            row=ORACLE[page-1]
            return json.dumps(dict(items=[dict(id=row["code"],name=row["name"])],next=page+1 if page<3 else None)).encode()
        with tempfile.TemporaryDirectory(prefix="p16_v14_probe_") as td, server("1.0",received,oracle) as (port,ca):
            root=Path(td);policy,*_=fixture(root)
            rule=configure(policy)
            config=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex)
            config.update(fresh_budget=fresh_budget,incompatible_rule=incompatible_rule)
            if fresh_expiry:config["fresh_expiry"]=(datetime.fromisoformat(rule["expires"])-timedelta(seconds=5)).isoformat()
            path=root/"binding.json";path.write_text(json.dumps(config))
            args=[sys.executable,str(Path(__file__).resolve()),"child",str(path),str(port),str(ca)]
            with subprocess.Popen(args+["writer"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
                try:
                    ready=queue.Queue(maxsize=1);threading.Thread(target=lambda:ready.put(proc.stdout.readline()),daemon=True).start()
                    line=ready.get(timeout=60)
                    if not line:self.fail("writer failed: "+proc.stderr.read())
                    first=json.loads(line);self.assertEqual(first["rows"],ORACLE[:2])
                    self.assertTrue(first["settled"]);config["first_run"]=first["run"];config["delivered_through"]=len(first["rows"]);path.write_text(json.dumps(config))
                    proc.kill();proc.wait(timeout=15)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait(timeout=15)
            result=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=60)
            resumed=json.loads(result.stdout)
            print("P16_V14_F03", "first",first["status"],"next",resumed["status"],"dispatches",len(received),flush=True)
            if incompatible_rule:
                self.assertEqual(resumed,dict(status="denied",requests=0));self.assertEqual(len(received),2)
            else:
                self.assertNotEqual(resumed["status"],"denied",resumed)
                self.assertEqual(first["rows"]+resumed["rows"],ORACLE)
                self.assertEqual(len(received),3)
    def _limit_probe(self, *, first_page_size=1, limit=1, terminal=False, unpublished=False):
        make_store().migrate();received=[]
        oracle=[dict(code=str(i),name='row'+str(i)) for i in range(1,first_page_size+3)]
        def peer(body):
            page=json.loads(body)["after"]
            rows=oracle[:first_page_size] if page==1 else oracle[first_page_size+page-2:first_page_size+page-1]
            return json.dumps(dict(items=[dict(id=x['code'],name=x['name']) for x in rows],next=page+1 if page<3 else None)).encode()
        with tempfile.TemporaryDirectory(prefix="p16_v14_limit_") as td, server("1.0",received,peer) as (port,ca):
            root=Path(td);policy,*_=fixture(root);rule=configure(policy)
            if terminal:rule["pages"]=3
            cfg=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex,limit=limit)
            path=root/"binding.json";path.write_text(json.dumps(cfg));args=[sys.executable,str(Path(__file__).resolve()),"child",str(path),str(port),str(ca)]
            with subprocess.Popen(args+["writer_unpublished" if unpublished else "writer"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
                try:
                    ready=queue.Queue(maxsize=1);threading.Thread(target=lambda:ready.put(proc.stdout.readline()),daemon=True).start();line=ready.get(timeout=60)
                    if not line:self.fail("writer failed: "+proc.stderr.read())
                    first=json.loads(line);print('V14_F01_FIRST',first,flush=True)
                    if unpublished:self.assertTrue(first.get('committed_not_delivered'));self.assertNotIn('rows',first)
                    else:self.assertEqual(first.get('rows'),oracle[:limit],first)
                    self.assertTrue(first['settled']);cfg['first_run']=first['run'];cfg['delivered_through']=len(first.get('rows',[]));cfg.pop('limit');path.write_text(json.dumps(cfg));proc.kill();proc.wait(timeout=15)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait(timeout=15)
            res=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=60);second=json.loads(res.stdout);print('V14_F01_RESUME',second,flush=True)
            self.assertEqual(first.get('rows',[])+second.get('rows',[]),oracle)
            self.assertEqual(len(received),3)
    def _pending_probe(self, fault, *, budget_denied=False):
        make_store().migrate();received=[];peer_entered=threading.Event();release_peer=threading.Event()
        def peer(body):
            page=json.loads(body)["after"];row=ORACLE[page-1]
            if fault=='after_dispatch' and page==2 and not peer_entered.is_set():
                peer_entered.set();release_peer.wait(timeout=30)
            return json.dumps(dict(items=[dict(id=row["code"],name=row["name"])],next=page+1 if page<3 else None)).encode()
        with tempfile.TemporaryDirectory(prefix="p16_v14_pending_") as td, server("1.0",received,peer) as (port,ca):
            root=Path(td);policy,*_=fixture(root);rule=configure(policy)
            if fault=='before_first_reserve':rule['pages']=3
            cfg=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex,fault=fault)
            path=root/"binding.json";path.write_text(json.dumps(cfg));args=[sys.executable,str(Path(__file__).resolve()),"child",str(path),str(port),str(ca)]
            with subprocess.Popen(args+["writer"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
                try:
                    ready=queue.Queue(maxsize=1);threading.Thread(target=lambda:ready.put(proc.stdout.readline()),daemon=True).start();line=ready.get(timeout=60)
                    if not line:self.fail("writer failed: "+proc.stderr.read())
                    mark=json.loads(line);self.assertEqual(mark.get('fault'),fault,mark)
                    if fault=='after_dispatch':self.assertTrue(peer_entered.wait(timeout=15))
                    self.assertEqual(len(received),0 if fault=='before_first_reserve' else 2 if fault in ('after_response','after_dispatch','during_commit') else 1)
                    cfg['first_run']=mark['run'];cfg['delivered_through']=0;path.write_text(json.dumps(cfg));proc.kill();proc.wait(timeout=15)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait(timeout=15)
                    release_peer.set()
            key=digest(dict(actor=cfg['actor'],continuation=cfg['continuation'],bank='alpha',operation=rule['operation'],contract=rule['contract'],filters=rule['filters'],rule=semantic_rule_digest(rule)))
            with make_store().acquire(key) as lease:
                rec=lease.read_record(allow_pending=True);self.assertIsNotNone(rec)
                self.assertEqual(rec['pending'],fault not in ('before_reserve','before_first_reserve'))
                if rec['pending']:
                    charge=rec['pending_accounting'];self.assertEqual(charge['kind'],'reserved_ceiling' if fault in ('after_fence','after_dispatch') else 'settled')
                    self.assertEqual(charge['charges']['requests'],2)
                    if charge['kind']=='reserved_ceiling':self.assertGreaterEqual(charge['charges']['bytes'],rule['max_bytes'])
            if fault not in ('before_reserve','before_first_reserve'):
                denied=subprocess.run(args+["no_pending_approval"],check=True,capture_output=True,text=True,timeout=60)
                self.assertEqual(json.loads(denied.stdout),dict(status='denied',requests=0))
            if budget_denied:cfg['fresh_budget']=2;path.write_text(json.dumps(cfg))
            previous_dispatches=len(received)
            res=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=60);out=json.loads(res.stdout);print('V14_F02',fault,mark,'resume',out,flush=True)
            if budget_denied:
                self.assertEqual(out,dict(status='denied',requests=0));self.assertEqual(len(received),previous_dispatches)
                with make_store().acquire(key) as lease:self.assertEqual(lease.read_record()['accounting']['requests'],2)
                return
            self.assertEqual(out.get('rows'),ORACLE,out)
            self.assertEqual(len(received),4 if fault in ('after_response','after_dispatch','during_commit') else 3)
            with make_store().acquire(key) as lease:
                rec=lease.read_record();self.assertEqual(rec['accounting']['requests'],4 if fault not in ('before_reserve','before_first_reserve') else 3)
                self.assertFalse(rec['pending']);self.assertTrue(rec['envelope']['payload']['delivery_v1']['terminal'])
                print('V14_F02_ACCOUNTING',fault,rec['accounting']['requests'],rec['accounting']['bytes'],flush=True)
    def test_v14_pending_before_first_reserve(self): self._pending_probe('before_first_reserve')
    def test_v14_pending_before_reserve(self): self._pending_probe('before_reserve')
    def test_v14_pending_after_fence(self): self._pending_probe('after_fence')
    def test_v14_pending_after_dispatch(self): self._pending_probe('after_dispatch')
    def test_v14_pending_after_response(self): self._pending_probe('after_response')
    def test_v14_pending_during_commit(self): self._pending_probe('during_commit')
    def test_v14_pending_budget_no_reset(self): self._pending_probe('after_fence',budget_denied=True)

    def _opaque_cursor_probe(self, *, sensitive=False):
        make_store().migrate();received=[]
        cursors=['public:position-1','public:position-2','public:position-3']
        def peer(body):
            at=cursors.index(json.loads(body)['after']);row=ORACLE[at]
            return json.dumps(dict(items=[dict(id=row['code'],name=row['name'])],next=cursors[at+1] if at<2 else None)).encode()
        with tempfile.TemporaryDirectory(prefix='p16_v14_cursor_') as td, server('1.0',received,peer) as (port,ca):
            root=Path(td);policy,*_=fixture(root)
            rule=multi_configure(policy,secret=True) if sensitive else configure(policy)
            rule['paging'].update(kind='cursor',start=cursors[0])
            rule['steps'][-1]['codec']['schema']['properties']['position']=dict(type='string')
            cfg=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex)
            if sensitive:cfg['rebuild_steps']=['prepare']
            path=root/'binding.json';path.write_text(json.dumps(cfg));args=[sys.executable,str(Path(__file__).resolve()),'child',str(path),str(port),str(ca)]
            if sensitive:
                res=subprocess.run(args+['writer'],capture_output=True,text=True,timeout=60)
                out=json.loads(res.stdout);self.assertEqual(out['status'],'denied');self.assertEqual(out['requests'],0);self.assertEqual(received,[])
                print('V14_F04_SENSITIVE_CURSOR_DENIED_ZERO_DISPATCH',flush=True);return
            with subprocess.Popen(args+['writer'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
                try:
                    ready=queue.Queue(maxsize=1);threading.Thread(target=lambda:ready.put(proc.stdout.readline()),daemon=True).start();line=ready.get(timeout=60)
                    if not line:self.fail('writer failed: '+proc.stderr.read())
                    first=json.loads(line);self.assertEqual(first['rows'],ORACLE[:2]);self.assertTrue(first['settled']);cfg['first_run']=first['run'];cfg['delivered_through']=len(first['rows']);path.write_text(json.dumps(cfg));proc.kill();proc.wait(timeout=15)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait(timeout=15)
            res=subprocess.run(args+['resume'],check=True,capture_output=True,text=True,timeout=60);second=json.loads(res.stdout)
            self.assertEqual(first['rows']+second['rows'],ORACLE);self.assertTrue(second['settled']);self.assertEqual([json.loads(body)['after'] for _,body in received],cursors)
            self.assertNotEqual(first['session'],second['session']);print('V14_F04_INDEPENDENT_OPAQUE_CURSOR_PASS',flush=True)
    def test_v14_independent_opaque_cursor(self): self._opaque_cursor_probe()
    def test_v14_unapproved_sensitive_cursor(self): self._opaque_cursor_probe(sensitive=True)
    def test_v14_reflected_secret_not_committed(self):
        make_store().migrate();received=[]
        with tempfile.TemporaryDirectory(prefix='p16_v14_reflect_') as td,multi_peer(received,secret=True,reflect_secret=True) as (port,ca,preparations):
            root=Path(td);policy,*_=fixture(root);rule=multi_configure(policy,secret=True)
            cfg=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex,rebuild_steps=['prepare'],sensitive_fixture=True)
            path=root/'binding.json';path.write_text(json.dumps(cfg));args=[sys.executable,str(Path(__file__).resolve()),'child',str(path),str(port),str(ca),'writer']
            res=subprocess.run(args,capture_output=True,text=True,timeout=60);out=json.loads(res.stdout)
            self.assertEqual(out['status'],'denied');self.assertEqual(out['requests'],2)
            key=digest(dict(actor=cfg['actor'],continuation=cfg['continuation'],bank='alpha',operation=rule['operation'],contract=rule['contract'],filters=rule['filters'],rule=semantic_rule_digest(rule)))
            with make_store().acquire(key) as lease:
                rec=lease.read_record(allow_pending=True);self.assertEqual(rec['envelope']['payload']['rows'],[])
                self.assertNotIn(preparations[0],json.dumps(rec));self.assertTrue(rec['pending'])
            self.assertNotIn(preparations[0],res.stdout+res.stderr);print('V14_F04_SECRET_REFLECTION_BLOCKED_BEFORE_CHECKPOINT',flush=True)

    def test_v14_expired_cursor_denies_without_reset(self):
        make_store().migrate();received=[];expired=threading.Event()
        tokens=['position-first','position-second','position-third']
        with tempfile.TemporaryDirectory(prefix='p16_v14_expired_') as td:
            root=Path(td);ca,keyfile=certificate(root)
            class Handler(http.server.BaseHTTPRequestHandler):
                protocol_version='HTTP/1.0'
                def log_message(self,*a):pass
                def do_POST(self):
                    body=json.loads(read_wire.decode(self.rfile.read(int(self.headers['Content-Length'])),['gzip'],4096,100));token=body['after'];received.append(token)
                    if expired.is_set():self.send_error(410);return
                    at=tokens.index(token);row=ORACLE[at];raw=read_wire.encode(json.dumps(dict(items=[dict(id=row['code'],name=row['name'])],next=tokens[at+1] if at<2 else None)).encode(),['deflate','gzip'])
                    self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Encoding','deflate, gzip');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            srv=http.server.HTTPServer(('127.0.0.1',0),Handler);tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);tls.load_cert_chain(ca,keyfile);srv.socket=tls.wrap_socket(srv.socket,server_side=True)
            thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
            try:
                policy,*_=fixture(root);rule=configure(policy);rule['paging'].update(kind='cursor',start=tokens[0]);rule['steps'][0]['codec']['schema']['properties']['position']=dict(type='string')
                cfg=dict(rule=rule,actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex)
                path=root/'binding.json';path.write_text(json.dumps(cfg));args=[sys.executable,str(Path(__file__).resolve()),'child',str(path),str(srv.server_port),str(ca)]
                with subprocess.Popen(args+['writer'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
                    try:
                        ready=queue.Queue(maxsize=1);threading.Thread(target=lambda:ready.put(proc.stdout.readline()),daemon=True).start();line=ready.get(timeout=60)
                        if not line:self.fail('writer failed: '+proc.stderr.read())
                        first=json.loads(line);self.assertEqual(first['rows'],ORACLE[:2]);self.assertTrue(first['settled']);cfg['first_run']=first['run'];cfg['delivered_through']=2;path.write_text(json.dumps(cfg));proc.kill();proc.wait(timeout=15)
                    finally:
                        if proc.poll() is None:proc.kill();proc.wait(timeout=15)
                expired.set();res=subprocess.run(args+['resume'],check=True,capture_output=True,text=True,timeout=60);out=json.loads(res.stdout)
                self.assertEqual(out['status'],'denied');self.assertEqual(received,tokens);print('V14_F04_EXPIRED_CURSOR_HTTP410_NO_START_REPLAY',flush=True)
            finally:srv.shutdown();srv.server_close();thread.join()


    def test_v14_limit_page_boundary(self): self._limit_probe()
    def test_v14_limit_mid_page(self): self._limit_probe(first_page_size=2)
    def test_v14_terminal_limit(self): self._limit_probe(first_page_size=2,limit=4,terminal=True)
    def test_v14_committed_not_delivered(self): self._limit_probe(limit=3,terminal=True,unpublished=True)

    def test_v14_fresh_expiry(self): self._fresh_rule_probe(fresh_expiry=True)
    def test_v14_reduced_budget(self): self._fresh_rule_probe(fresh_budget=3)
    def test_v14_incompatible_rule(self): self._fresh_rule_probe(incompatible_rule=True)

    def test_two_independent_hosts_real_peer_and_fresh_session(self): self.single_case()
    def test_cumulative_wire_quota_is_not_reset_by_resume(self): self.single_case(quota_exhausted=True)

    def multi_case(self, *, secret=False, changed_public=False, internal=False):
        make_store().migrate()
        received=[]
        with tempfile.TemporaryDirectory(prefix="p16_multi_parent_") as td, multi_peer(received,secret=secret,changed_public=changed_public) as (port,ca,preparations):
            root=Path(td); policy,*_=fixture(root)
            config=dict(rule=multi_configure(policy,secret=secret),actor=uuid.uuid4().hex,continuation=uuid.uuid4().hex,
                        first_session=uuid.uuid4().hex,second_session=uuid.uuid4().hex,rebuild_steps=["prepare"],sensitive_fixture=secret)
            if internal:config['rule']['steps'][-1]['bindings'][0]['class']='INTERNAL'
            path=root/"binding.json";path.write_text(json.dumps(config))
            args=[sys.executable,str(Path(__file__).resolve()),"child",str(path),str(port),str(ca)]
            with subprocess.Popen(args+["writer"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
                try:
                    ready=queue.Queue(maxsize=1);threading.Thread(target=lambda:ready.put(proc.stdout.readline()),daemon=True).start()
                    line=ready.get(timeout=20)
                    if not line:self.fail("writer failed: "+proc.stderr.read())
                    first=json.loads(line);self.assertEqual(first["status"],"partial",first);self.assertEqual(first["rows"],ORACLE[:2])
                    self.assertTrue(first["settled"]);self.assertEqual(first["requests"],3)
                    config["first_run"]=first["run"];config["delivered_through"]=len(first["rows"]);path.write_text(json.dumps(config));proc.kill();proc.wait(timeout=10)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait(timeout=10)
            self.assertEqual(received,[("prepare",None),("page",1),("page",2)])
            rule=config["rule"]
            key=digest(dict(actor=config["actor"],continuation=config["continuation"],bank="alpha",operation=rule["operation"],
                            contract=rule["contract"],filters=rule["filters"],rule=semantic_rule_digest(rule)))
            with make_store().acquire(key) as lease:
                record=lease.read_record();self.assertIn("rebuild_v1",record["envelope"]["payload"])
                self.assertNotIn(preparations[0],json.dumps(record))
            denied=subprocess.run(args+["missing_rebuild"],check=True,capture_output=True,text=True,timeout=20)
            self.assertEqual(json.loads(denied.stdout),dict(status="denied",requests=0));self.assertEqual(len(received),3)
            resumed=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=20)
            second=json.loads(resumed.stdout)
            if changed_public:
                self.assertNotEqual(second["status"],"ok",second)
                self.assertEqual(received,[("prepare",None),("page",1),("page",2),("prepare",None)])
            else:
                self.assertEqual(second["status"],"ok",second);self.assertEqual(first["rows"]+second["rows"],ORACLE)
                self.assertTrue(second["settled"]);self.assertEqual(second["requests"],2)
                self.assertEqual(received,[("prepare",None),("page",1),("page",2),("prepare",None),("page",3)])
                if secret:self.assertNotEqual(preparations[0],preparations[1])

    def test_multi_public_reacquisition(self): self.multi_case()
    def test_multi_secret_reacquisition_without_persistence(self): self.multi_case(secret=True)
    def test_v14_internal_reacquisition_without_persistence(self): self.multi_case(secret=True,internal=True)
    def test_changed_public_precondition_denies_before_next_page(self): self.multi_case(changed_public=True)


if __name__ == "__main__":
    if len(sys.argv)==6 and sys.argv[1]=="child":
        child(*sys.argv[2:])
    else:
        unittest.main()
