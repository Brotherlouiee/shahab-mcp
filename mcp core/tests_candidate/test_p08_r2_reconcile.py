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
