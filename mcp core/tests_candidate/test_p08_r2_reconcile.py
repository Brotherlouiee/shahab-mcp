"""Exact historical R2 fixture stage/dispatch numbers; no settlement claim."""
import unittest
from copy import deepcopy
from resource_reconcile import reconcile_completed

class Reconciliation(unittest.TestCase):
    def test_independent_host_counts_reject_inconsistent_receipt(self):
        policy=dict(step_limits={"search":dict(representation_bytes=16,encode_intermediate_bytes=[36],
                                              decode_intermediate_bytes=[48])},
                    codec_input_bytes_total=171,codec_output_bytes_total=164,managed_live_bytes=1024)
        dispatch=[dict(index=0,step=dict(id="search",wire=dict(request=["gzip","deflate"],
                       response=["deflate","gzip"],ratio=100)),outbound=41,raw=71,decoded=39,outcome="response")]
        stage=[("encode",0,"gzip",16,36),("encode",1,"deflate",36,41),
               ("decode",0,"gzip",71,48),("decode",1,"deflate",48,39)]
        receipt=dict(outcome="ok",codec_input_bytes_total=171,codec_output_bytes_total=164,
                     managed_live_bytes=72,managed_peak_bytes=355,managed_open_copy_count=1,
                     managed_open_backings=[dict(origin="HTTP transport raw chunk",bytes=72)],
                     stage_records=[dict(dispatch_index=0,step_id="search",direction=d,stage_index=i,
                                         codec=c,input_bytes=n,output_bytes=m,outcome="complete") for d,i,c,n,m in stage])
        self.assertTrue(reconcile_completed(policy,receipt,dispatch))
        for index,key,value in [(0,"input_bytes",17),(1,"input_bytes",35),(1,"output_bytes",40),
                                (2,"input_bytes",70),(3,"output_bytes",38),(3,"outcome","failed")]:
            altered=deepcopy(receipt);altered["stage_records"][index][key]=value
            with self.subTest(index=index,key=key):self.assertFalse(reconcile_completed(policy,altered,dispatch))
        for key,value in [("codec_input_bytes_total",170),("codec_output_bytes_total",165),
                          ("managed_live_bytes",0),("managed_peak_bytes",71),("managed_open_copy_count",0)]:
            altered=deepcopy(receipt);altered[key]=value
            with self.subTest(key=key):self.assertFalse(reconcile_completed(policy,altered,dispatch))
        altered=deepcopy(dispatch);altered[0]["outcome"]="transport_error"
        self.assertFalse(reconcile_completed(policy,receipt,altered))

    def test_failed_or_ambiguous_dispatch_reservation_reconciles_once(self):
        # Reference Host state after a real-shaped dispatch reservation.
        # This is isolated settlement accounting, not an OS-envelope witness.
        import json,tempfile
        from pathlib import Path
        from test_read_flow import fixture
        from test_payload import payload_plan
        from test_host_authority import Host
        from test_p08_r2_policy import rule as resource_rule
        for abandoned in (False,True):
            with self.subTest(abandoned=abandoned),tempfile.TemporaryDirectory() as td:
                folder=Path(td)
                p,plan,loaded,path,profile=fixture(folder)
                r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
                r["resource_policy_v1"]=resource_rule(managed=4096)["resource_policy_v1"]
                h=Host(p,folder/"audit.jsonl",30,loaded=loaded)
                h.flows["w"]=dict(rule=r,index=0,phase="active",raw_limit=10,
                    raw=0,size=16,streams=1,resource_dispatches=[])
                h.active["t"]=dict(owner="w",index=1,left=10,limit=10)
                h.reserved=10
                try:
                    self.assertTrue(h.handle("w","record",dict(token="t",count=4)))
                    self.assertEqual((h.used,h.reserved),(4,6))
                    # Contradiction must not refund 6 or close the token.
                    with self.assertRaises(ValueError):
                        h.handle("w","settle",dict(token="t",response_bytes=4,raw_bytes=11,
                                                   outcome="transport_error"))
                    self.assertEqual((h.used,h.reserved),(4,6))
                    self.assertIn("t",h.active)
                    if not abandoned:
                        valid=dict(token="t",response_bytes=4,raw_bytes=4,outcome="transport_error")
                        self.assertTrue(h.handle("w","settle",valid))
                        self.assertFalse(h.handle("w","settle",valid))
                        self.assertEqual((h.used,h.reserved),(4,0))
                finally:h.close()
                events=[json.loads(line) for line in (folder/"audit.jsonl").read_text().splitlines()]
                unresolved=[x for x in events if x["event"]=="resource_dispatch_unresolved"]
                if abandoned:
                    self.assertEqual((h.used,h.reserved),(4,6))
                    self.assertEqual(len(unresolved),1)
                    self.assertEqual((unresolved[0]["known_decoded_bytes"],
                                      unresolved[0]["unresolved_reserved_bytes"],
                                      unresolved[0]["codec_consumption"]),(4,6,"unknown"))
                else:self.assertEqual(unresolved,[])
