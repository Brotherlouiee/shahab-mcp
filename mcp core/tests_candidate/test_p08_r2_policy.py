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

def rule(in_total=10000,out_total=10000,inter=61):
    return {"resources":{},"steps":[{"id":"s","wire":{"request":["gzip","deflate"],"response":["gzip","deflate"]}}],
            "resource_policy_v1":{"version":1,"step_limits":{"s":{"representation_bytes":41,"encode_intermediate_bytes":[61],"decode_intermediate_bytes":[inter]}},
                                  "codec_input_bytes_total":in_total,"codec_output_bytes_total":out_total,"managed_live_bytes":10,
                                  "runtime_memory":{"backend":"linux_cgroup_v2","memory_max_bytes":1000000,"swap_max_bytes":0}}}

class Policy(unittest.TestCase):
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
            b=R2Budget(validate_resource_policy(rule(inter=n)))
            if n==21:
                with self.assertRaises(ValueError):
                    read_wire.decode(SMALL_WIRE,["gzip","deflate"],2,100,budget=b,stage_limits=[n])
            else:
                self.assertEqual(read_wire.decode(SMALL_WIRE,["gzip","deflate"],2,100,budget=b,stage_limits=[n]),b"{}")
                self.assertEqual(b.used["codec_input_bytes_total"],49)
                self.assertEqual(b.used["codec_output_bytes_total"],24)

    def test_two_dispatch_work_and_failure_accounting(self):
        for limit in (203,204,205):
            b=R2Budget(validate_resource_policy(rule(258,limit)))
            self.assertEqual(read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61]),PLAIN)
            if limit==203:
                with self.assertRaises(ValueError):
                    read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61])
            else:
                self.assertEqual(read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61]),PLAIN)
            self.assertEqual(b.used["codec_input_bytes_total"],258)
            # Even the rejected overflow sentinel was actually produced.
            self.assertEqual(b.used["codec_output_bytes_total"],204)
        b=R2Budget(validate_resource_policy(rule(257,204)))
        read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61])
        with self.assertRaises(ValueError):
            read_wire.decode(WIRE,["gzip","deflate"],41,100,budget=b,stage_limits=[61])
        self.assertEqual(b.used["codec_input_bytes_total"],197)
        self.assertEqual(b.used["codec_output_bytes_total"],163)

    def test_encoding_and_decoding_share_total(self):
        # Independent gzip/deflate decoders, not candidate roundtrip.
        import gzip,zlib
        b=R2Budget(validate_resource_policy(rule(231,231)))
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
