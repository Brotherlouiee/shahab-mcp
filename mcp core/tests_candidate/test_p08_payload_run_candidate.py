"""P08 targeted serialization and run-budget candidate evidence."""
import base64
import json
import struct
import unittest
from unittest.mock import patch
from urllib.parse import urlencode
from shahab_mcp_core import read_fields, read_payload
from shahab_mcp_core.read_resources import ResourceBudget


class PayloadBudget(unittest.TestCase):
    def bounded(self,kind,value,opts,expected):
        self.assertEqual(read_payload.pack_bounded(kind,value,opts,len(expected)),expected)
        if expected:
            with self.assertRaises(ValueError):
                read_payload.pack_bounded(kind,value,opts,len(expected)-1)

    def test_json_independent_bytes_and_template(self):
        value={"q":'سلام\n"\\'*500,"array":[1,None,True,{"$field":"literal"}],42:"key"}
        for enc in ("utf-8","utf-16","utf-7","utf-32"):
            expected=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(",", ":")).encode(enc)
            self.bounded("json",value,{"charset":enc},expected)
        codec=dict(kind="payload",format="json",media="application/json",options={},
                   template={"x":{"$field":"v"}},schema={"type":"object"})
        data={"v":{"$field":"literal","q":"سلام"}}
        expected=json.dumps({"x":data["v"]},ensure_ascii=False,separators=(",", ":")).encode()
        with patch.object(read_payload,"template",side_effect=AssertionError("eager template")):
            self.assertEqual(read_fields.encode(codec,data,{"request":len(expected)})[0],expected)
            with self.assertRaises(ValueError):
                read_fields.encode(codec,{"v":"سلام"*10000},{"request":64})

    def test_reference_payload_families(self):
        text="سلام\n"*300
        rows=[{"q":"سلام"},1]
        for kind,source,opts,expected in [
            ("text",text,{},text.encode()),
            ("bytes","AAH/",{},b"\x00\x01\xff"),
            ("base64",text,{},base64.b64encode(text.encode())),
            ("base64url",text,{},base64.urlsafe_b64encode(text.encode())),
            ("hex",text,{},text.encode().hex().encode()),
            ("fixed",[[1],[2]],{"struct":">I"},struct.pack(">II",1,2)),
            ("sparql-form","SELECT * WHERE {?s ?p ?o}",{},urlencode({"query":"SELECT * WHERE {?s ?p ?o}"}).encode()),
            ("ndjson",rows,{},'{"q":"سلام"}\n1\n'.encode()),
            ("json-seq",rows,{},'\x1e{"q":"سلام"}\n\x1e1\n'.encode()),
            ("sse",rows,{},'data: {"q":"سلام"}\n\ndata: 1\n\n'.encode())]:
            with self.subTest(kind=kind):
                self.bounded(kind,source,opts,expected)

    def test_multipart_literal_and_no_late_full_pack(self):
        opts={"boundary":"P08BOUNDARY"}
        rows=[{"format":"text","media":"text/plain","value":"hello\nworld"}]
        expected=b"--P08BOUNDARY\r\nContent-Type: text/plain\r\n\r\nhello\r\nworld\r\n--P08BOUNDARY--\r\n"
        self.bounded("multipart",rows,opts,expected)
        form=[dict(name="q",format="text",media="text/plain",value="one"),dict(name="q",format="text",media="text/plain",value="two")]
        expected=(b'--P08BOUNDARY\r\nContent-Disposition: form-data; name="q"\r\nContent-Type: text/plain\r\n\r\none\r\n'
                  b'--P08BOUNDARY\r\nContent-Disposition: form-data; name="q"\r\nContent-Type: text/plain\r\n\r\ntwo\r\n--P08BOUNDARY--\r\n')
        self.bounded("multipart",form,opts|{"form_data":True},expected)
        with patch.object(read_payload,"pack",side_effect=AssertionError("unbounded pack called")):
            with self.assertRaises(ValueError):
                read_payload.pack_bounded("multipart",[dict(name="q",format="json",media="application/json",value={"q":"سلام"*10000})],opts|{"form_data":True},64)

    def test_run_counters_independent_and_cumulative(self):
        a=ResourceBudget({"outbound":6,"raw":10,"streams":2})
        b=ResourceBudget({"outbound":6,"raw":10,"streams":2})
        for n,raw in [(2,3),(4,7)]:
            a.charge("outbound",n);a.charge("raw",raw);a.charge("streams",1)
        self.assertEqual(a.used,{"outbound":6,"raw":10,"streams":2})
        self.assertEqual(a.remaining("outbound",1),0)
        with self.assertRaises(ValueError): a.charge("streams",1)
        self.assertEqual(b.used,{})


class RunBudgetIntegration(unittest.TestCase):
    def test_identity_response_bound_before_retention(self):
        import httpx
        from shahab_mcp_core.read_wire import decode
        from test_wire import DATA, payload_plan, exercise, search, SourceError
        for delta in (-1,0,1):
            bound=len(DATA)+delta
            pulled=[]
            closed=[]
            class Peer(httpx.SyncByteStream):
                def __iter__(self):
                    for piece in (DATA[:-1],DATA[-1:]):
                        pulled.append(len(piece))
                        yield piece
                    pulled.append("eof")
                def close(self):
                    closed.append(True)
            def change(p):
                r=payload_plan(p,"json","application/json",{})
                r["max_bytes"]=bound
                r["steps"][0]["wire"]=dict(version="1.1",request=[],response=[],raw_limit=len(DATA)+16,ratio=100)
            def respond(req):
                return httpx.Response(200,headers={"Content-Type":"application/json"},stream=Peer())
            with self.subTest(delta=delta),exercise(respond,change=change) as (app,host,sent):
                if delta<0:
                    with self.assertRaises(SourceError) as err:
                        search(app)
                    self.assertEqual(err.exception.code,"response_too_large")
                    self.assertNotIn("eof",pulled)
                    with self.assertRaises(ValueError):
                        decode(DATA,[],bound,100)
                else:
                    self.assertEqual(search(app).status,"ok")
                    self.assertIn("eof",pulled)
                    self.assertEqual(decode(DATA,[],bound,100),DATA)
                self.assertEqual(pulled[:2],[len(DATA)-1,1])
                self.assertTrue(closed)
                self.assertEqual(host.used,min(len(DATA),bound))
                self.assertEqual(len(sent),1)
                self.assertEqual(host.reserved,0)

    def test_actual_host_two_step_quota(self):
        from r01_fixture import configure, reply
        from test_read_flow import exercise, search, SourceError
        for streams in (1,2):
            def change(p):
                r=configure(p,"json","consecutive")
                p["version"]=4
                r["resources"]=read_fields.DEFAULT.copy()
                r["quota"]=dict(outbound=65536,raw=8192,streams=streams)
            with self.subTest(streams=streams),exercise(reply,change=change) as (app,host,sent):
                if streams==1:
                    with self.assertRaises(SourceError): search(app)
                else:
                    self.assertEqual(search(app).status,"ok")
                self.assertEqual(len(sent),streams)
                self.assertEqual(host.reserved,0)


if __name__=="__main__":
    unittest.main()
