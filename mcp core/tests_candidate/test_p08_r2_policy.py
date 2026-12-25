"""R2 candidate: independent literal vectors and policy/authority guards.
These are logical-byte and structural probes, not native envelope acceptance.
"""
import unittest
from copy import deepcopy
from shahab_mcp_core.read_resources import R2Budget,validate_resource_policy
from shahab_mcp_core import read_wire

PLAIN=bytes.fromhex("7b226974656d73223a5b7b226e616d65223a2273616d706c65227d5d2c226e657874223a6e756c6c7d")
GZIP=bytes.fromhex("1f8b08000000000002ffab56ca2c49cd2d56b28aae56ca4bcc4d55b2522a4ecc2dc84955aa8dd551ca4bad2851b2ca2bcdc9a905000e5ce0bf29000000")
WIRE=bytes.fromhex("789c93efe6600001a6ffabc34ee9789ed50ddbd4b52eec94f719dfd04d415a7e67744f7886aeeabd1a78ca7bad46e0a653da674fae6465e08b79b05f13a80900dd701897")
SMALL_WIRE=bytes.fromhex("789c93efe6600001a6ffabd7b13238ef5fb69809c8030039f2055f")

def rule(in_total=10000,out_total=10000,inter=61,*,managed=10):
    return {"resources":{},"steps":[{"id":"s","wire":{"request":["gzip","deflate"],"response":["gzip","deflate"]}}],
            "resource_policy_v1":{"version":1,"step_limits":{"s":{"representation_bytes":41,"encode_intermediate_bytes":[61],"decode_intermediate_bytes":[inter]}},
                                  "codec_input_bytes_total":in_total,"codec_output_bytes_total":out_total,"managed_live_bytes":managed,
                                  "runtime_memory":{"backend":"linux_cgroup_v2","memory_max_bytes":1000000,"swap_max_bytes":0}}}

# 4096 is an independent fixture allowance for the codec-axis probes,
# not a product capacity or an accepted replacement for any fixed limit.
# The separate managed-axis probe still uses the original exact 10 bytes.
class Policy(unittest.TestCase):
    def test_codec_rejects_original_ten_byte_managed_limit(self):
        for direction in ("encode","decode"):
            b=R2Budget(validate_resource_policy(rule()))
            with self.subTest(direction=direction), self.assertRaises(ValueError):
                if direction=="encode":
                    read_wire.encode(PLAIN,["gzip","deflate"],limit=68,stage_limits=[61],stage_budget=b)
                else:
                    read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61])
            self.assertLessEqual(b.peak,10)
            self.assertFalse(b.managed_verified)

    def test_exact_shape_and_legacy(self):
        r=rule()
        self.assertEqual(validate_resource_policy(r),r["resource_policy_v1"])
        old=deepcopy(r);del old["resource_policy_v1"]
        self.assertIsNone(validate_resource_policy(old))
        for key,value in [("version",True),("managed_live_bytes",-1),("codec_input_bytes_total",False),
                          ("codec_output_bytes_total",1.5),("runtime_memory",{"backend":"unknown"}),
                          ("runtime_memory",{"backend":"windows_job_commit","job_commit_bytes":0}),
                          ("step_limits",{"s":{"representation_bytes":1,"encode_intermediate_bytes":[],"decode_intermediate_bytes":[]}})]:
            with self.subTest(key=key):
                bad=deepcopy(r);bad["resource_policy_v1"][key]=value
                with self.assertRaises(ValueError):validate_resource_policy(bad)
        zero=rule(0,0)
        self.assertEqual(validate_resource_policy(zero)["codec_input_bytes_total"],0)

    def test_owner_approved_capacity_overrides_are_host_bound_and_r2_only(self):
        from shahab_mcp_core import read_fields
        r=rule()
        r["resources"]=read_fields.DEFAULT|{"fields":8193}
        capacity={"fields":8193,"layers":5,"ratio_max":1001}
        r["resource_policy_v1"]["r2_capacity"]=capacity
        self.assertEqual(validate_resource_policy(r)["r2_capacity"],capacity)
        self.assertEqual(read_fields.limits(r)["fields"],8193)
        wire={"version":"1.1","request":["gzip"]*5,"response":[],"ratio":1001,"raw_limit":20000000}
        read_wire.validate(wire,capacity)
        with self.assertRaises(ValueError):read_wire.validate(wire)
        with self.assertRaises(ValueError):read_wire.validate(wire,{"fields":8193,"layers":4,"ratio_max":1001})
        with self.assertRaises(ValueError):read_wire.validate(wire,{"fields":8193,"layers":5,"ratio_max":1000})
        bad=deepcopy(r);bad["resource_policy_v1"]["r2_capacity"]["ratio_max"]=False
        with self.assertRaises(ValueError):validate_resource_policy(bad)
        old=deepcopy(r);del old["resource_policy_v1"]["r2_capacity"]
        old["resources"]["fields"]=8193
        with self.assertRaises(ValueError):read_fields.limits(old)

    def test_native_authority_absent_denies_real_host_flow(self):
        from r01_fixture import configure,reply
        from test_read_flow import exercise,search,SourceError
        from shahab_mcp_core.read_fields import DEFAULT
        def change(p):
            r=configure(p,"json","consecutive");p["version"]=4
            r["resources"]=DEFAULT.copy()
            q=rule()["resource_policy_v1"]
            q["step_limits"]={s["id"]:dict(representation_bytes=65536,encode_intermediate_bytes=[],decode_intermediate_bytes=[]) for s in r["steps"]}
            r["resource_policy_v1"]=q
        with exercise(reply,change=change) as (app,host,sent):
            with self.assertRaises(SourceError):search(app)
            self.assertEqual(sent,[])
            self.assertEqual(host.reserved,0)

    def test_independent_intermediate_larger_than_final(self):
        self.assertEqual((len(WIRE),len(GZIP),len(PLAIN)),(68,61,41))
        for n in (21,22,23):
            b=R2Budget(validate_resource_policy(rule(inter=n,managed=4096)))
            if n==21:
                with self.assertRaises(ValueError):
                    read_wire.decode(SMALL_WIRE,["gzip","deflate"],2,100,budget=b,stage_limits=[n])
            else:
                self.assertEqual(read_wire.decode(SMALL_WIRE,["gzip","deflate"],2,100,budget=b,stage_limits=[n]),b"{}")
                self.assertEqual(b.used["codec_input_bytes_total"],49)
                self.assertEqual(b.used["codec_output_bytes_total"],24)

    def test_two_dispatch_work_and_failure_accounting(self):
        for limit in (203,204,205):
            b=R2Budget(validate_resource_policy(rule(258,limit,managed=4096)))
            self.assertEqual(read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61]),PLAIN)
            if limit==203:
                with self.assertRaises(ValueError):
                    read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61])
            else:
                self.assertEqual(read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61]),PLAIN)
            self.assertEqual(b.used["codec_input_bytes_total"],258)
            # Even the rejected overflow sentinel was actually produced.
            self.assertEqual(b.used["codec_output_bytes_total"],204)
        b=R2Budget(validate_resource_policy(rule(257,204,managed=4096)))
        read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61])
        with self.assertRaises(ValueError):
            read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61])
        self.assertEqual(b.used["codec_input_bytes_total"],197)
        self.assertEqual(b.used["codec_output_bytes_total"],163)

    def test_encoding_and_decoding_share_total(self):
        # Independent gzip/deflate decoders, not candidate roundtrip.
        import gzip,zlib
        b=R2Budget(validate_resource_policy(rule(231,231,managed=4096)))
        result=read_wire.encode(PLAIN,["gzip","deflate"],limit=68,stage_limits=[61],stage_budget=b)
        mid=zlib.decompress(result)
        self.assertEqual((len(result),len(mid)),(68,61))
        self.assertEqual(gzip.decompress(mid),PLAIN)
        self.assertEqual(b.used,{"codec_input_bytes_total":102,"codec_output_bytes_total":129})
        self.assertEqual(read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61]),PLAIN)
        self.assertEqual(b.used,{"codec_input_bytes_total":231,"codec_output_bytes_total":231})

    def test_known_allocation_schedule_only(self):
        b=R2Budget(validate_resource_policy(rule()))
        b.reserve_managed(6);b.reserve_managed(4)
        self.assertEqual((b.live,b.peak),(10,10))
        with self.assertRaises(ValueError):b.reserve_managed(1)
        b.release_managed(6);b.release_managed(4)
        self.assertEqual((b.live,b.peak),(0,10))
        with self.assertRaises(ValueError):b.release_managed(1)
        self.assertFalse(b.receipt("r","c")["managed_verified"])
        self.assertFalse(b.receipt("r","c")["evidence_complete"])


    def test_incomplete_receipt_seals_reference_host_flow(self):
        # Synthetic trusted controller exercises Host state transitions only.
        # It is deliberately NOT evidence of real OS memory enforcement.
        import tempfile,time
        from pathlib import Path
        from datetime import datetime,timezone,timedelta
        import test_host_authority as host_module
        class Controller:
            def __init__(self):self.admissions=0;self.finishes=0
            def admit(self,**kwargs):self.admissions+=1;return True
            def finish(self,**kwargs):self.finishes+=1;return True
        controller=Controller()
        r=rule()
        r.update(contract="c1",operation="branches",filters={},ttl=60,
                 expires=(datetime.now(timezone.utc)+timedelta(seconds=60)).isoformat())
        r2=deepcopy(r);r2["contract"]="c2"
        policy=dict(version=4,run_id="r",bank_id="bank",mode="live",seconds=60,
                    expires=r["expires"],requests=10,total_bytes=100000,reads=[r,r2])
        with tempfile.TemporaryDirectory() as td:
            h=host_module.Host(policy,Path(td)/"audit.jsonl",60,resource_runtime=controller)
            try:
                selection=dict(bank_id="bank",session_id="s",operation="branches",contract="c1",filters={})
                opened=h._flow("worker","open_flow",selection)
                self.assertGreater(opened["resource_admission"]["deadline_seconds"],0)
                self.assertLessEqual(opened["resource_admission"]["deadline_seconds"],60)
                receipt=R2Budget(r["resource_policy_v1"]).receipt("r","c1")
                self.assertFalse(h._flow("worker","close_flow",dict(session_id="s",contract="c1",resource_receipt_v1=receipt)))
                self.assertEqual(h.flows["worker"]["phase"],"resource_unresolved")
                self.assertFalse(h._flow("worker","open_flow",selection|{"contract":"c2"}))
                self.assertFalse(h._flow("other","open_flow",selection|{"contract":"c2"}))
                self.assertFalse(h._flow("worker","close_flow",dict(session_id="s",contract="c1",resource_receipt_v1=receipt)))
                self.assertEqual((controller.admissions,controller.finishes),(1,1))
            finally:h.close()

    def test_deadline_and_cancel_codec_checkpoint_preserves_actual_consumption(self):
        # T05 logical stage fixture: independent controlled clock/event and
        # stdlib byte oracle. Does not substitute for the native Host witness.
        import gzip,zlib,threading
        from shahab_mcp_core.source import SourceError
        plain=b"x"*50000
        packed=gzip.compress(plain,mtime=0)
        for case in ("deadline_before_work","deadline_during_encode","cancel_during_decode"):
            with self.subTest(case=case):
                policy=rule(100000,100000,managed=200000)["resource_policy_v1"]
                b=R2Budget(policy)
                event=threading.Event()
                clock=[0];calls=[0]
                def checkpoint():
                    calls[0]+=1
                    if case=="deadline_before_work" or (case=="deadline_during_encode" and calls[0]==3):
                        clock[0]=1
                    if case=="cancel_during_decode" and calls[0]==3:event.set()
                    if clock[0]>=1:raise SourceError("deadline_exceeded")
                    if event.is_set():raise SourceError("cancelled")
                with self.assertRaises(SourceError) as caught:
                    if case=="cancel_during_decode":
                        read_wire.decode(packed,["gzip"],len(plain),1000,budget=b,
                                         stage_limits=[],checkpoint=checkpoint)
                    else:
                        read_wire.encode(PLAIN,["gzip"],limit=61,stage_limits=[],
                                         stage_budget=b,checkpoint=checkpoint)
                self.assertEqual(caught.exception.code,"cancelled" if case=="cancel_during_decode" else "deadline_exceeded")
                self.assertIsNone(b.active_stage)
                if case=="deadline_before_work":
                    self.assertEqual(b.used,{})
                    self.assertEqual(b.stage_records,[])
                else:
                    self.assertEqual(len(b.stage_records),1)
                    stage=b.stage_records[0]
                    self.assertEqual(stage["outcome"],"failed")
                    if case=="deadline_during_encode":
                        ref=zlib.compressobj(wbits=31)
                        expected=(len(PLAIN),len(ref.compress(PLAIN)))
                    else:
                        ref=zlib.decompressobj(wbits=31)
                        expected=(len(packed),len(ref.decompress(packed,16384)))
                    self.assertEqual((stage["input_bytes"],stage["output_bytes"]),expected)
                    self.assertEqual(b.used,dict(codec_input_bytes_total=expected[0],codec_output_bytes_total=expected[1]))
                b.close_managed()
                self.assertFalse(b.receipt("r","c",outcome="unknown")["evidence_complete"])
                print("R2_INTERRUPTED_CODEC",case,b.used,b.stage_records,flush=True)

    def test_pinned_remaining_codec_boundaries(self):
        # Literal independent vectors from already pinned R2.1 design.
        for axis,values in (("inter",(60,61,62)),("final",(40,41,42)),("input",(258,259))):
            for value in values:
                with self.subTest(axis=axis,value=value):
                    b=R2Budget(validate_resource_policy(rule(
                        in_total=value if axis=="input" else 10000,
                        inter=value if axis=="inter" else 61,managed=4096)))
                    if (axis,value) in (("inter",60),("final",40)):
                        with self.assertRaises(ValueError):
                            read_wire.decode(WIRE,["gzip","deflate"],value if axis=="final" else 41,100,
                                             budget=b,stage_limits=[value if axis=="inter" else 61])
                        self.assertTrue(any(x["outcome"]=="failed" for x in b.stage_records))
                    else:
                        repetitions=2 if axis=="input" else 1
                        for _ in range(repetitions):
                            self.assertEqual(read_wire.decode(WIRE,["gzip","deflate"],
                                value if axis=="final" else 41,100,budget=b,
                                stage_limits=[value if axis=="inter" else 61]),PLAIN)
                        self.assertEqual(b.used,dict(codec_input_bytes_total=129*repetitions,
                                                     codec_output_bytes_total=102*repetitions))
        ratio_wire=bytes.fromhex("789c93efe6600001a6ff6f0f32f202198716e4bc8f3f25c7a701643fb8cbe060b2ec1f8300030300e1810b8f")
        self.assertEqual(len(ratio_wire),44)
        for ratio in (93,94):
            b=R2Budget(validate_resource_policy(rule(managed=16384)))
            if ratio==93:
                with self.assertRaises(ValueError):
                    read_wire.decode(ratio_wire,["gzip","deflate"],4096,ratio,budget=b,stage_limits=[40])
            else:
                self.assertEqual(read_wire.decode(ratio_wire,["gzip","deflate"],4096,ratio,
                                                  budget=b,stage_limits=[40]),b"A"*4096)
                self.assertEqual(b.used,dict(codec_input_bytes_total=84,codec_output_bytes_total=4136))

    def test_missing_and_unknown_r2_members_fail_closed(self):
        r=rule()
        for key in r["resource_policy_v1"]:
            with self.subTest(missing=key):
                bad=deepcopy(r);del bad["resource_policy_v1"][key]
                with self.assertRaises(ValueError):validate_resource_policy(bad)
        for label in ("unexpected_top","unexpected_step","unexpected_backend","wrong_step"):
            with self.subTest(label=label):
                bad=deepcopy(r);q=bad["resource_policy_v1"]
                if label=="unexpected_top":q["unapproved"]=0
                elif label=="unexpected_step":q["step_limits"]["s"]["unapproved"]=0
                elif label=="unexpected_backend":q["runtime_memory"]["unapproved"]=0
                else:q["step_limits"]["other"]=q["step_limits"].pop("s")
                with self.assertRaises(ValueError):validate_resource_policy(bad)
