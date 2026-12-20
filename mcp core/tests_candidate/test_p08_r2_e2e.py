"""Actual R2 Host/Core IPC behind the native gate; synthetic peer only.

Q02 v1.1: same peer and actual native gate; positive settlement and
negative with a real outstanding Core-owned backing, not forged flags.
"""
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]
GATE=ROOT/"scripts/resource_gate.py"
from resource_runtime import RuntimeController, SharedRuntimeCapacity, RuntimeUnavailable
from test_read_flow import fixture
from test_payload import payload_plan
from test_wire import DATA
from test_host_authority import Host,validate

REQUEST=json.dumps({"q":"سلام"},ensure_ascii=False,separators=(",",":")).encode()
REQUEST_MID=gzip.compress(REQUEST,mtime=0)
REQUEST_WIRE=zlib.compress(REQUEST_MID)
RESPONSE_MID=zlib.compress(DATA)
RESPONSE_WIRE=gzip.compress(RESPONSE_MID,mtime=0)
WORK_IN=len(REQUEST)+len(REQUEST_MID)+len(RESPONSE_WIRE)+len(RESPONSE_MID)
WORK_OUT=len(REQUEST_MID)+len(REQUEST_WIRE)+len(RESPONSE_MID)+len(DATA)

def field_vector():
    from urllib.parse import urlencode
    # All five mapped fields plus literal pairs: independent request bytes.
    pairs=[("province","P"),("city","C"),("code","0012"),("q","سلام"),("order","asc")]
    pairs += [("q","x")]*8188
    plain=urlencode(pairs).encode("ascii")
    mid=gzip.compress(plain,mtime=0)
    return plain,mid,zlib.compress(mid)

def bson_vector():
    import struct
    q="سلام".encode("utf-8")
    plain=struct.pack("<i",13+len(q))+b"\x02q\x00"+struct.pack("<i",len(q)+1)+q+b"\x00\x00"
    mid=gzip.compress(plain,mtime=0)
    return plain,mid,zlib.compress(mid)

def response_vector(case):
    if case.startswith("raw_"):
        from test_p08_r2_policy import PLAIN,GZIP,WIRE
        return PLAIN,GZIP,WIRE,"gzip, deflate"
    if case.startswith("zstd_"):
        import zstandard as zstd
        compressor=zstd.ZstdCompressor(write_content_size=False,write_checksum=True)
        mid=len(DATA)//2
        frames=compressor.compress(DATA[:mid])+compressor.compress(DATA[mid:])
        assert zstd.get_frame_parameters(frames).content_size==zstd.CONTENTSIZE_UNKNOWN
        return DATA,None,frames[:-1] if case=="zstd_invalid" else frames,"zstd"
    if case.startswith("brotli_"):
        import brotli
        # Stack an opaque native decoder and a standard decoder.
        mid=gzip.compress(DATA,mtime=0)
        raw=brotli.compress(mid)
        return DATA,mid,raw[:-1] if case=="brotli_invalid" else raw,"gzip, br"
    if case=="layers_5":
        codes=["gzip","deflate","gzip","deflate","gzip"]
        enc=DATA
        intermediate=[]
        for code in codes:
            enc=gzip.compress(enc,mtime=0) if code=="gzip" else zlib.compress(enc)
            intermediate.append(enc)
        return DATA,intermediate[-2],enc,", ".join(codes)
    if case in ("ratio_1000","ratio_1001"):
        plain=json.dumps({"data":{"فهرست":[{"کد":"01"}]},"pad":"A"*105010},
                         ensure_ascii=False,separators=(",",":")).encode()
        # The exact ratio depends on the independent stdlib encoding on this lane.
        # Search a bounded nearby padding length if compressed framing differs.
        for n in range(105010,105300):
            if n!=105010:
                plain=json.dumps({"data":{"فهرست":[{"کد":"01"}]},"pad":"A"*n},
                                 ensure_ascii=False,separators=(",",":")).encode()
            mid=zlib.compress(plain);raw=gzip.compress(mid,mtime=0)
            if 1000*len(raw)<len(plain)<=1001*len(raw):
                return plain,mid,raw,"deflate, gzip"
        raise AssertionError("independent near-boundary ratio vector unavailable")
    return DATA,RESPONSE_MID,RESPONSE_WIRE,"deflate, gzip"

def stage_outputs(raw,header):
    # Independent decoder stage oracle, no Core imports.
    outputs=[]
    for code in reversed(header.split(", ")):
        raw=gzip.decompress(raw) if code=="gzip" else zlib.decompress(raw)
        outputs.append(raw)
    return outputs

def native_spec():
    # Test-only allowance including dependency imports and second verifier.
    if sys.platform=="win32":return dict(backend="windows_job_commit",job_commit_bytes=512*1024*1024)
    return dict(backend="linux_cgroup_v2",memory_max_bytes=512*1024*1024,swap_max_bytes=0)

def worker(folder,profile,out,case):
    import httpx
    from shahab_mcp_core.adapter import GenericBankAdapter
    from shahab_mcp_core.profile import load_profile
    from shahab_mcp_core.source import SourceClient,SourceError
    from shahab_mcp_core import read_flow
    from test_host_authority import Provider
    from test_read_flow import search
    from unittest.mock import patch
    observed={"dispatches":[]}
    interruption=case in ("deadline_before","deadline_encode","cancel_decode","schema_deadline","schema_cancel")
    response_data,response_mid,response_wire,response_header=response_vector(case)
    shifted=[False]
    def clock():return time.monotonic()+(1000 if shifted[0] else 0)
    def pressure():
        # A finite, disposable file; charged page cache is reclaimable.
        # Neither the host nor the parent cgroup limits are modified.
        temp=Path(out).with_name("reclaim-fixture.bin")
        chunk=b"x"*(1024*1024)
        try:
            with temp.open("wb") as stream:
                for i in range(192):
                    stream.write(chunk)
                    if i%16==15:stream.flush();os.fsync(stream.fileno())
            with temp.open("rb") as stream:
                count=0
                while part:=stream.read(len(chunk)):count+=len(part)
            assert count==192*len(chunk)
            observed["reclaim_file_bytes"]=count
        finally:temp.unlink(missing_ok=True)

    def peer(req):
        assert req.url.host=="alpha.example.test"
        assert req.headers["content-encoding"]=="gzip, deflate"
        assert gzip.decompress(zlib.decompress(req.content))==(field_vector()[0] if case=="fields" else bson_vector()[0] if case.startswith("bson_") else REQUEST)
        observed["dispatches"].append(len(req.content))
        if case=="reclaim":pressure()
        if case=="oom_child":
            # Child inherits the dedicated cgroup. Actual OOM, not a forged
            # receipt. Touch the pages; the host is not put under pressure.
            child=subprocess.run([sys.executable,"-I","-c",
                "b=bytearray(256*1024*1024); b[::4096]=b'x'*(len(b)//4096)"],timeout=20)
            observed["oom_child_returncode"]=child.returncode
            assert child.returncode!=0
        return httpx.Response(200,headers={"Content-Type":"application/json","Content-Encoding":response_header},
                              stream=httpx.ByteStream(response_wire))
    loaded=load_profile(profile)
    provider=Provider(folder)
    client=SourceClient(loaded,transport=httpx.MockTransport(peer),monotonic_clock=clock if interruption else None)
    adapter=GenericBankAdapter(loaded,client=client,authorization_provider=provider)
    if case=="worker_loss":
        # Lose the actual guarded process immediately after the Host has
        # recorded known decoded bytes, before its settlement RPC. No forged
        # Host state or receipt; os._exit deliberately bypasses finally.
        original_record=provider.record_response_bytes
        def record_then_exit(reservation,count):
            assert original_record(reservation,count) is True
            assert count==len(DATA)
            os._exit(73)
        provider.record_response_bytes=record_then_exit
    original=read_flow._steps
    from shahab_mcp_core.read_resources import R2Budget
    original_receipt=R2Budget.receipt
    original_return=R2Budget.observe_returned
    original_activate=R2Budget.activate
    def activate(budget):
        token=original_activate(budget)
        if case=="deadline_before":shifted[0]=True
        return token
    held=[]
    def observe_return(budget,value,origin):
        result=original_return(budget,value,origin)
        if case=="deadline_encode" and origin.startswith("native encoder"):
            shifted[0]=True
        if case=="cancel_decode" and origin=="zlib decoder":
            provider.read_cancel_event.set()
        if value is response_wire:
            observed["borrowed_peer_backing"]=dict(
                bytes=len(value),same_object=result is value,
                directly_charged=any(entry[0] is value for entry in budget.copies))
        return result
    def observe_receipt(budget,*args,**kwargs):
        # Test-only identity evidence, never bytes or private referents.
        import gc
        observed["open_backing_ownership"]=[
            dict(origin=entry[2],bytes=entry[1],peer_fixture_alias=entry[0] is RESPONSE_WIRE,
                 referrer_types=sorted({type(ref).__name__ for ref in gc.get_referrers(entry[0])}))
            for entry in budget.copies]
        return original_receipt(budget,*args,**kwargs)
    def observe(*args,**kwargs):
        result=original(*args,**kwargs)
        observed["actual_projection"]=dict(status=result.status,items=result.data["items"])
        if case=="invalid":
            # Keep a real Core-created copy alive beyond the flow. This is
            # an external alias, not a forged receipt or changed accounting.
            budget=args[0]._read_r2_budget
            assert budget.copies
            held.append(budget.copies[0][0])
        return result
    original_popen=subprocess.Popen
    def schema_popen(*args,**kwargs):
        child=original_popen(*args,**kwargs)
        if case in ("schema_deadline","schema_cancel") and "shahab_mcp_core.read_schema" in args[0]:
            observed["schema_child_started"]=True
            if case=="schema_deadline":shifted[0]=True
            else:provider.read_cancel_event.set()
        return child
    try:
        if case=="injection":
            from test_read_flow import FILTERS
            extra=dict(resource_policy_v1={"managed_live_bytes":10**9})
            selection=dict(bank_id="alpha",session_id=adapter.session_id,operation="branches",contract="search",filters=FILTERS)
            assert provider.open_flow(**(selection|extra)) is False
            try:adapter._read_contract("branches",FILTERS|extra)
            except SourceError as e:observed["injected_filter_denial"]=e.code
            else:raise AssertionError("injected resource policy accepted")
            assert not observed["dispatches"]
            observed["injected_rpc_denied"]=True
        # Transparent observation only: the actual result still passes
        # through production close_flow/settlement, without bypass.
        with patch.object(read_flow,"_steps",side_effect=observe), patch.object(R2Budget,"receipt",observe_receipt), patch.object(R2Budget,"observe_returned",observe_return), patch.object(R2Budget,"activate",activate), patch.object(subprocess,"Popen",side_effect=schema_popen):
            try:
                result=search(adapter)
                observed["returned_status"]=result.status
                observed["returned_projection"]=dict(status=result.status,items=result.data["items"])
            except SourceError as e:
                observed["returned_error"]=e.code
                if case.startswith("schema_"):
                    observed["diagnostic"]=getattr(e,"diagnostic",{})
            if interruption:
                try:search(adapter)
                except SourceError as e:observed["second_error"]=e.code
                else:raise AssertionError("interrupted run admitted another request")
    finally:
        client.close()
    Path(out).write_text(json.dumps(observed),encoding="utf-8")

class GatedR2(unittest.TestCase):
    def test_guarded_processing_and_verified_settlement(self):
        # Both valid runs use the real Host/controller/worker path. The
        # barrier exposes simultaneous leases before either worker starts.
        import threading
        from concurrent.futures import ThreadPoolExecutor
        parent=os.environ.get("SHAHAB_R2_CGROUP_ROOT")
        if sys.platform.startswith("linux") and not parent:
            self.skipTest("No delegated Linux cgroup: native E2E BLOCKED, not PASS")
        spec=native_spec()
        pool=SharedRuntimeCapacity({k:2*v for k,v in spec.items() if k!="backend"})
        ready=threading.Barrier(3)
        proceed=threading.Event()
        with ThreadPoolExecutor(max_workers=2) as workers:
            futures=[workers.submit(self._settlement,"valid",pool,ready,proceed) for _ in range(2)]
            try:
                ready.wait(timeout=20)
                leases=pool.snapshot()
                self.assertEqual(len(leases),2)
                for k,v in pool.capacity.items():self.assertEqual(sum(r[k] for r in leases.values()),v)
                with self.assertRaises(RuntimeUnavailable):
                    RuntimeController(spec,"third-run",sys.executable,time.monotonic()+15,
                                      cgroup_parent=parent,shared_capacity=pool)
                self.assertEqual(pool.snapshot(),leases)
            finally:proceed.set()
            for future in futures:future.result(timeout=90)
        self.assertEqual(pool.snapshot(),{})
        subsequent=RuntimeController(spec,"third-run",sys.executable,time.monotonic()+15,
                                     cgroup_parent=parent,shared_capacity=pool)
        subsequent.close()
        self.assertEqual(pool.snapshot(),{})

    def test_p10_schema_guarded_host(self):
        for case in ("schema_valid", "schema_invalid", "schema_deadline", "schema_cancel"):
            with self.subTest(case=case):self._settlement(case)

    def test_guarded_processing_and_unverified_settlement(self):
        self._settlement("invalid")

    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux cgroup reclaim probe")
    def test_reclaim_is_not_failed_settlement(self):
        self._settlement("reclaim")

    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux cgroup OOM probe")
    def test_oom_child_bars_positive_settlement(self):
        self._settlement("oom_child")

    def test_fields_capacity_diagnostic(self):
        # Exact owner-approved positive and negative policy values on the real
        # R2 Host path; the legacy and default capacities remain unchanged.
        self._settlement("fields")
        with self.assertRaises(ValueError):self._settlement("fields_8192")

    def test_layers_and_ratio_capacity_diagnostics(self):
        for case in ("layers_5","ratio_1001","ratio_1000"):
            with self.subTest(case=case):self._settlement(case)

    def test_explicit_fallback_copy_guarded_flow(self):
        for case in ("bson_valid","bson_low"):
            with self.subTest(case=case):self._settlement(case)

    def test_independent_representation_and_encode_limits(self):
        # Same previously pinned valid representation16 / gzip36 / wire41.
        # The exact positive is already verified; only distinct failed axes.
        for case in ("representation_15","encode_35"):
            with self.subTest(case=case):self._settlement(case)

    def test_native_zstd_and_brotli_valid_invalid(self):
        for case in ("zstd_valid","zstd_invalid","brotli_valid","brotli_invalid"):
            with self.subTest(case=case):self._settlement(case)

    def test_worker_loss_preserves_unresolved_active_reservation(self):
        self._settlement("worker_loss")

    def test_tool_and_server_budget_injection(self):
        self._settlement("injection")

    def test_pinned_raw_boundary(self):
        for limit in (67,68,69):
            with self.subTest(raw_limit=limit):self._settlement(f"raw_{limit}")

    def test_interrupted_flow_has_no_unauthorized_dispatch(self):
        for case in ("deadline_before","deadline_encode","cancel_decode"):
            with self.subTest(case=case):self._settlement(case)

    def _settlement(self,case,pool=None,ready=None,proceed=None):
        parent=os.environ.get("SHAHAB_R2_CGROUP_ROOT")
        if sys.platform.startswith("linux") and not parent:
            self.skipTest("No delegated Linux cgroup: native E2E BLOCKED, not PASS")
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)
            p,plan,loaded,path,profile=fixture(folder)
            rule=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
            step=rule["steps"][0]
            request,request_mid,request_wire=(field_vector() if case.startswith("fields") else bson_vector() if case.startswith("bson_") else (REQUEST,REQUEST_MID,REQUEST_WIRE))
            if case.startswith("bson_"):
                step["codec"]["format"]="bson"
                step["codec"]["media"]="application/bson"
            response_data,response_mid,response_wire,response_header=response_vector(case)
            raw_case=case.startswith("raw_")
            raw_limit=int(case.split("_")[1]) if raw_case else len(response_wire)
            opaque=case.startswith(("zstd_","brotli_"))
            outputs=([response_data] if case.startswith("zstd_") else [response_mid,response_data]) if opaque else stage_outputs(response_wire,response_header)
            self.assertEqual(outputs[-1],response_data)
            work_in=len(request)+len(request_mid)+len(response_wire)+sum(map(len,outputs[:-1]))
            work_out=len(request_mid)+len(request_wire)+sum(map(len,outputs))
            if case in ("ratio_1000","ratio_1001"):
                from shahab_mcp_core.profile import load_profile
                from test_host_authority import digest
                cfg=json.loads(profile.read_text(encoding="utf-8"))
                cfg["runtime"]["max_response_bytes"]=len(response_data)
                profile.write_text(json.dumps(cfg),encoding="utf-8")
                loaded=load_profile(profile)
                p.update(profile_sha256=digest(profile),response_bytes=len(response_data),total_bytes=len(response_data))
                rule["max_bytes"]=len(response_data)
            if case.startswith("fields"):
                field_allowance=8193 if case=="fields" else 8192
                rule["resources"]["fields"]=field_allowance
                step["codec"]=dict(kind="ordered",schema=step["codec"]["schema"],charset="utf-8",
                    pairs=[dict(name=k,field=k) for k in ("province","city","code","q","order")]
                          +[dict(name="q",value="x")]*8188)
            step["wire"]=dict(version="1.1",request=["gzip","deflate"],response=response_header.split(", "),
                              raw_limit=raw_limit,ratio=1001 if case=="ratio_1001" else (1000 if case=="ratio_1000" else 100))
            if raw_case:rule["result"]=dict(path=["items"],fields={"name":"name"},empty=True)
            rule["quota"]=dict(outbound=len(request_wire),raw=raw_limit,streams=1)
            interruption=case in ("deadline_before","deadline_encode","cancel_decode")
            spec=native_spec()
            if case in ("reclaim","oom_child"):spec["memory_max_bytes"]=128*1024*1024
            rule["resource_policy_v1"]=dict(version=1,step_limits={step["id"]:dict(
                representation_bytes=len(request),encode_intermediate_bytes=[len(request_mid)],
                decode_intermediate_bytes=list(map(len,outputs[:-1])))},
                codec_input_bytes_total=work_in,codec_output_bytes_total=work_out,
                managed_live_bytes=1024*1024,runtime_memory=spec)
            rule["resource_policy_v1"]["r2_capacity"]={
                "fields":8193 if case=="fields" else 8192,
                "layers":5 if case=="layers_5" else 4,
                "ratio_max":1001 if case=="ratio_1001" else 1000}
            if case=="bson_low":rule["resource_policy_v1"]["managed_live_bytes"]=len(request)
            if case=="representation_15":rule["resource_policy_v1"]["step_limits"][step["id"]]["representation_bytes"]=len(request)-1
            if case=="encode_35":rule["resource_policy_v1"]["step_limits"][step["id"]]["encode_intermediate_bytes"]=[len(request_mid)-1]
            if case.startswith("schema_"):
                rule["schema_resources"]={"https://schema.invalid/query": {"type":"string", "pattern":"^other$" if case=="schema_invalid" else "^سلام$"}}
                step["codec"]["schema"]["properties"]["q"]={"$ref":"https://schema.invalid/query"}
            validate(p,plan,loaded.profile,path,profile)
            audit=folder/"audit.jsonl"
            controller=RuntimeController.from_rules(p,sys.executable,time.monotonic()+45,cgroup_parent=parent,
                                                   shared_capacity=pool)
            host=Host(p,audit,45,loaded=loaded,resource_runtime=controller)
            channel=host.channel()
            result_path=folder/"worker.json"
            proc=None
            try:
                if ready is not None:
                    ready.wait(timeout=20)
                    self.assertTrue(proceed.wait(timeout=20))
                proc=subprocess.Popen([sys.executable,"-I","-B",str(GATE),str(channel),str(Path(__file__).resolve()),
                                       "--worker",str(channel),str(profile),str(result_path),case],
                                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                stdout,stderr=proc.communicate(timeout=40)
                if case=="worker_loss":
                    self.assertEqual(proc.returncode,73,stdout+stderr)
                    self.assertFalse(result_path.exists())
                    self.assertEqual(host.requests,1)
                    self.assertEqual(host.used,len(DATA))
                    self.assertEqual(host.reserved,rule["max_bytes"]-len(DATA))
                    self.assertEqual(len(host.active),1)
                    self.assertIsNotNone(controller.active)
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    self.assertFalse(any(x["event"] in ("settled","resource_receipt") for x in entries))
                    return
                self.assertEqual(proc.returncode,0,stdout+stderr)
                result=json.loads(result_path.read_text(encoding="utf-8"))
                if case in ("schema_invalid","schema_deadline","schema_cancel"):
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    self.assertEqual(result["dispatches"],[])
                    self.assertEqual(result["returned_error"],"request_budget_authority_error")
                    self.assertFalse(receipt["evidence_complete"])
                    self.assertEqual((host.requests,host.used,host.reserved),(0,0,0))
                    expected={"schema_invalid":"schema_instance_invalid","schema_deadline":"deadline_exceeded","schema_cancel":"cancelled"}[case]
                    self.assertEqual(result["diagnostic"],dict(control=expected,settlement="unverified"))
                    if case!="schema_invalid":
                        self.assertTrue(result["schema_child_started"])
                        self.assertIn("second_error",result)
                    print("P10_SCHEMA_REJECT",json.dumps(dict(result=result,receipt=receipt)),flush=True)
                    return
                if case=="schema_valid":
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    self.assertEqual(result["returned_projection"],dict(status="ok",items=[{"code":"01"}]))
                    self.assertEqual(result["dispatches"],[len(request_wire)])
                    self.assertTrue(receipt["evidence_complete"] and receipt["managed_verified"])
                    self.assertEqual((receipt["codec_input_bytes_total"],receipt["codec_output_bytes_total"]),(work_in,work_out))
                    self.assertFalse(host.active or host.reserved)
                    self.assertIsNone(controller.active)
                    print("P10_SCHEMA_VALID",json.dumps(dict(result=result,receipt=receipt)),flush=True)
                    return
                if case=="bson_low":
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    self.assertEqual(result["dispatches"],[])
                    self.assertEqual(result["returned_error"],"request_budget_authority_error")
                    self.assertFalse(receipt["evidence_complete"])
                    self.assertEqual((host.requests,host.used,host.reserved),(0,0,0))
                    self.assertEqual((receipt["managed_live_bytes"],receipt["managed_peak_bytes"]),(0,0))
                    self.assertEqual(receipt["stage_records"],[])
                    print("R2_FALLBACK_GUARD_PROBE",json.dumps(dict(case=case,result=result,receipt=receipt)),flush=True)
                    return
                if case in ("representation_15","encode_35"):
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    self.assertEqual(result["dispatches"],[])
                    self.assertEqual(result["returned_error"],"request_budget_authority_error")
                    self.assertNotIn("returned_projection",result)
                    self.assertFalse(receipt["evidence_complete"])
                    self.assertEqual((host.requests,host.used,host.reserved),(0,0,0))
                    self.assertFalse(host.active)
                    expected=(0,0) if case=="representation_15" else (len(request),len(request_mid))
                    self.assertEqual((receipt["codec_input_bytes_total"],receipt["codec_output_bytes_total"]),expected)
                    self.assertEqual(len(receipt["stage_records"]),0 if case=="representation_15" else 1)
                    if case=="encode_35":self.assertEqual(receipt["stage_records"][0]["outcome"],"failed")
                    print("R2_REPRESENTATION_ENCODE_PROBE",json.dumps(dict(case=case,result=result,receipt=receipt)),flush=True)
                    return
                if case=="fields_8192":
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    self.assertEqual(result["dispatches"],[])
                    self.assertEqual(result["returned_error"],"request_budget_authority_error")
                    self.assertNotIn("returned_projection",result)
                    self.assertFalse(receipt["evidence_complete"])
                    self.assertEqual((host.requests,host.used,host.reserved),(0,0,0))
                    self.assertFalse(host.active)
                    return
                if opaque:
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    self.assertEqual(result["dispatches"],[len(request_wire)])
                    self.assertFalse(host.reserved or host.active)
                    if case.endswith("invalid"):
                        self.assertEqual(result["returned_error"],"request_budget_authority_error")
                        self.assertNotIn("returned_projection",result)
                        self.assertFalse(receipt["evidence_complete"])
                        self.assertTrue(any(x["outcome"]=="failed" for x in receipt["stage_records"]))
                    else:
                        self.assertEqual(result["returned_projection"],dict(status="ok",items=[{"code":"01"}]))
                        self.assertEqual(host.used,len(DATA))
                        self.assertTrue(receipt["evidence_complete"] and receipt["managed_verified"])
                        self.assertEqual(receipt["managed_live_bytes"],0)
                        self.assertEqual((receipt["codec_input_bytes_total"],receipt["codec_output_bytes_total"]),(work_in,work_out))
                        self.assertIn("zstd decoder" if case.startswith("zstd_") else "Brotli decoder",receipt["native_envelope_paths"])
                        self.assertIsNone(controller.active)
                    print("R2_OPAQUE_CODEC_PROBE",json.dumps(dict(case=case,raw=len(response_wire),result=result,receipt=receipt)),flush=True)
                    return
                if case=="injection":
                    self.assertTrue(result["injected_rpc_denied"])
                    self.assertEqual(result["injected_filter_denial"],"blocked")
                    self.assertEqual(host.requests,1)
                    self.assertEqual(result["returned_projection"],dict(status="ok",items=[{"code":"01"}]))
                    self.assertEqual(result["dispatches"],[len(request_wire)])
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    from shahab_mcp_core.read_resources import resource_policy_digest
                    self.assertEqual(receipt["policy_sha256"],resource_policy_digest(rule["resource_policy_v1"]))
                    self.assertTrue(receipt["evidence_complete"] and receipt["managed_verified"])
                    self.assertFalse(host.reserved or host.active)
                    self.assertIsNone(controller.active)
                    print("R2_INJECTION_PROBE",json.dumps(dict(result=result,receipt=receipt)),flush=True)
                    return
                if case in ("layers_5","ratio_1001","ratio_1000"):
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    native=next(x["evidence"] for x in entries if x["event"]=="resource_runtime_at_settlement")
                    print("R2_WIRE_CAPACITY_DIAGNOSTIC",json.dumps(dict(case=case,raw=len(response_wire),final=len(response_data),
                        stage_outputs=list(map(len,outputs)),result=result,receipt=receipt,native=native)),flush=True)
                    self.assertEqual(result["dispatches"],[len(request_wire)])
                    if case=="ratio_1000":
                        self.assertEqual(result["returned_error"],"request_budget_authority_error")
                        self.assertFalse(receipt["evidence_complete"])
                        self.assertNotIn("returned_projection",result)
                        self.assertFalse(host.active or host.reserved)
                        return
                    self.assertEqual(result["returned_projection"],dict(status="ok",items=[{"code":"01"}]))
                    self.assertTrue(receipt["managed_verified"] and receipt["evidence_complete"])
                    self.assertEqual((receipt["codec_input_bytes_total"],receipt["codec_output_bytes_total"]),(work_in,work_out))
                    self.assertEqual(host.used,len(response_data))
                    self.assertFalse(host.active or host.reserved)
                    self.assertIsNone(controller.active)
                    return
                if raw_case:
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    wire_log=next(x for x in entries if x["event"]=="wire_accounting")
                    print("R2_RAW_BOUNDARY",json.dumps(dict(limit=raw_limit,result=result,receipt=receipt,wire=wire_log)),flush=True)
                    self.assertEqual(result["dispatches"],[len(request_wire)])
                    self.assertEqual(wire_log["encoded_response"],min(raw_limit,len(response_wire)))
                    self.assertEqual(host.requests,1)
                    self.assertEqual(host.reserved,0)
                    self.assertFalse(host.active)
                    if raw_limit==67:
                        self.assertEqual(result["returned_error"],"request_budget_authority_error")
                        self.assertFalse(receipt["evidence_complete"])
                        self.assertEqual(receipt["codec_input_bytes_total"],len(request)+len(request_mid))
                        self.assertEqual(receipt["codec_output_bytes_total"],len(request_mid)+len(request_wire))
                    else:
                        self.assertEqual(result["returned_projection"],dict(status="ok",items=[{"name":"sample"}]))
                        self.assertTrue(receipt["evidence_complete"])
                        self.assertEqual(host.used,len(response_data))
                        self.assertEqual((receipt["codec_input_bytes_total"],receipt["codec_output_bytes_total"]),(work_in,work_out))
                    return
                if interruption:
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    print("R2_INTERRUPTED_FLOW",json.dumps(dict(case=case,result=result,receipt=receipt,
                        host_requests=host.requests,used=host.used,reserved=host.reserved,
                        settled=[x for x in entries if x["event"]=="settled"])),flush=True)
                    self.assertIn("returned_error",result)
                    self.assertIn("second_error",result)
                    self.assertNotIn("returned_status",result)
                    self.assertFalse(receipt["evidence_complete"])
                    self.assertEqual(receipt["outcome"],"failed")
                    self.assertEqual(result["dispatches"],[len(REQUEST_WIRE)] if case=="cancel_decode" else [])
                    self.assertEqual(host.requests,1 if case=="cancel_decode" else 0)
                    self.assertEqual(host.used,0)
                    self.assertEqual(host.reserved,0)
                    self.assertFalse(host.active)
                    self.assertEqual([x["phase"] for x in host.flows.values()],["resource_unresolved"])
                    ref=zlib.compressobj(wbits=31)
                    expected={"deadline_before":(0,0),"deadline_encode":(len(REQUEST),len(ref.compress(REQUEST))),
                              "cancel_decode":(len(REQUEST)+len(REQUEST_MID)+len(RESPONSE_WIRE),
                                               len(REQUEST_MID)+len(REQUEST_WIRE)+len(RESPONSE_MID))}[case]
                    self.assertEqual((receipt["codec_input_bytes_total"],receipt["codec_output_bytes_total"]),expected)
                    if case=="cancel_decode":
                        settlements=[x for x in entries if x["event"]=="settled"]
                        self.assertEqual(len(settlements),1)
                        self.assertEqual(settlements[0]["outcome"],"transport_error")
                    return
                self.assertEqual(result["dispatches"],[len(request_wire)])
                self.assertEqual(result["actual_projection"],dict(status="ok",items=[{"code":"01"}]))
                self.assertEqual(result["borrowed_peer_backing"],dict(bytes=len(RESPONSE_WIRE),
                    same_object=True,directly_charged=False))
                if case=="oom_child":
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    native=next(x["evidence"] for x in entries if x["event"]=="resource_runtime_at_settlement")
                    print("R2_OOM_CHILD_PROBE",json.dumps(dict(result=result,receipt=receipt,native=native)),flush=True)
                    self.assertNotEqual(result["oom_child_returncode"],0)
                    self.assertGreater(native["events"]["oom_kill"],controller.native.baseline["oom_kill"])
                    self.assertTrue(receipt["managed_verified"] and receipt["evidence_complete"])
                    self.assertEqual(result["returned_error"],"request_budget_authority_error")
                    self.assertNotIn("returned_projection",result)
                    self.assertIsNotNone(controller.active)
                    return
                if case=="reclaim":
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                    native=next(x["evidence"] for x in entries if x["event"]=="resource_runtime_at_settlement")
                    print("R2_RECLAIM_PROBE",json.dumps(dict(result=result,receipt=receipt,native=native)),flush=True)
                    self.assertEqual(result["reclaim_file_bytes"],192*1024*1024)
                    self.assertGreater(native["events"]["max"],controller.native.baseline["max"])
                    for name in ("oom","oom_kill","oom_group_kill"):
                        self.assertEqual(native["events"].get(name,0),controller.native.baseline.get(name,0))
                    self.assertTrue(receipt["managed_verified"] and receipt["evidence_complete"])
                if case in ("valid","reclaim","fields","bson_valid"):
                    self.assertIn("returned_projection",result,result)
                    self.assertEqual(result["returned_projection"],dict(status="ok",items=[{"code":"01"}]))
                    self.assertNotIn("returned_error",result)
                else:
                    self.assertEqual(result["returned_error"],"request_budget_authority_error")
                    self.assertNotIn("returned_status",result)
                self.assertEqual(host.used,len(DATA))
                self.assertEqual(host.reserved,0)
                self.assertFalse(host.active)
                self.assertEqual([x["phase"] for x in host.flows.values()],[] if case in ("valid","reclaim","fields","bson_valid") else ["resource_unresolved"])
                entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                receipt=next(x["receipt"] for x in entries if x["event"]=="resource_receipt")
                self.assertTrue(next(x["consistent"] for x in entries if x["event"]=="resource_receipt_reconciliation"))
                self.assertEqual(receipt["outcome"],"ok")
                self.assertEqual(receipt["codec_input_bytes_total"],work_in)
                self.assertEqual(receipt["codec_output_bytes_total"],work_out)
                self.assertEqual([(x["direction"],x["codec"],x["input_bytes"],x["output_bytes"],x["outcome"])
                                  for x in receipt["stage_records"]],
                    [("encode","gzip",len(request),len(request_mid),"complete"),
                     ("encode","deflate",len(request_mid),len(request_wire),"complete"),
                     ("decode","gzip",len(RESPONSE_WIRE),len(RESPONSE_MID),"complete"),
                     ("decode","deflate",len(RESPONSE_MID),len(DATA),"complete")])
                self.assertEqual(receipt["managed_verified"],case in ("valid","reclaim","fields","bson_valid"))
                self.assertEqual(receipt["evidence_complete"],case in ("valid","reclaim","fields","bson_valid"))
                self.assertEqual(receipt["managed_unverified_paths"],[])
                self.assertIn("HTTP transport raw chunk",receipt["native_envelope_paths"])
                if case in ("valid","reclaim","fields","bson_valid"):
                    self.assertEqual(receipt["managed_live_bytes"],0)
                    self.assertEqual(receipt["managed_open_copy_count"],0)
                    self.assertIsNone(controller.active)
                else:
                    self.assertGreater(receipt["managed_live_bytes"],0)
                    self.assertGreater(receipt["managed_open_copy_count"],0)
                    self.assertIsNotNone(controller.active)
                self.assertGreater(receipt["managed_peak_bytes"],0)
                ownership=result["open_backing_ownership"]
                self.assertEqual(sum(row["bytes"] for row in ownership),receipt["managed_live_bytes"])
                self.assertEqual(len(ownership),receipt["managed_open_copy_count"])
                self.assertEqual([{k:v for k,v in row.items() if k in ("origin","bytes")} for row in ownership],
                                 receipt["managed_open_backings"])
                if case=="fields":
                    import hashlib
                    print("R2_FIELDS_CAPACITY_DIAGNOSTIC",json.dumps(dict(fields=8193,request_bytes=len(request),
                          request_sha256=hashlib.sha256(request).hexdigest(),
                          managed_peak=receipt["managed_peak_bytes"],native=next(x["evidence"] for x in entries if x["event"]=="resource_runtime_at_settlement"))),flush=True)
                print("R2_OPEN_BACKING_OWNERSHIP",json.dumps(ownership),flush=True)
                print("R2_GUARDED_PROCESSING",json.dumps(dict(projection=result["actual_projection"],
                      raw_bytes=len(RESPONSE_WIRE),final_bytes=len(DATA),receipt=receipt,
                      native=next(x["evidence"] for x in entries if x["event"]=="resource_runtime_at_settlement"),
                      final_contract="VERIFIED_SETTLEMENT" if case in ("valid","reclaim","fields","bson_valid") else "BLOCKED_MANAGED_EVIDENCE"),ensure_ascii=True),flush=True)
            finally:
                host.close()
                if proc is not None and proc.poll() is None:proc.kill();proc.wait(timeout=5)
                if case=="worker_loss":
                    entries=[json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
                    x=[x for x in entries if x["event"]=="resource_dispatch_unresolved"]
                    self.assertEqual(len(x),1)
                    self.assertEqual((x[0]["known_decoded_bytes"],x[0]["unresolved_reserved_bytes"],x[0]["codec_consumption"]),
                                     (len(DATA),rule["max_bytes"]-len(DATA),"unknown"))
                    self.assertEqual((host.used,host.reserved),(len(DATA),rule["max_bytes"]-len(DATA)))
                    self.assertFalse(any(x["event"]=="settled" for x in entries))
                    print("R2_WORKER_LOSS_PROBE",json.dumps(dict(unresolved=x[0],native=controller.final_evidence,host_failure=host.failure)),flush=True)
                if case!="reclaim":self.assertEqual(host.failure,None if case in ("valid","fields","raw_68","raw_69","layers_5","ratio_1001","injection","zstd_valid","brotli_valid","bson_valid","schema_valid") else "resource_runtime_unresolved")
                if sys.platform=="win32":self.assertEqual(controller.final_evidence["active_processes"],0)
                else:self.assertEqual(controller.final_evidence["members"],[])
                print("R2_NATIVE_CLEANUP",json.dumps(controller.final_evidence),flush=True)

if __name__=="__main__" and len(sys.argv)>1 and sys.argv[1]=="--worker":
    worker(*sys.argv[2:])
