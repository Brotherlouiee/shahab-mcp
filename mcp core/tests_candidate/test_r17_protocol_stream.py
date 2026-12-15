"""R17 fourth checkpoint. Developer tests with pinned policy and no external network."""
import json
import unittest
import httpx
from shahab_mcp_core.read_payload import records,pack
from shahab_mcp_core.read_protocol import incremental_graphql, validate_request, reply
from test_wire import exercise, search, SourceError, payload_plan

class SSE(unittest.TestCase):
    def test_text_framing_and_opaque_ids(self):
        raw=("\ufeff: comment\r\nid: opaque-z\rdata: سلام\r\ndata: second\n"
             "unknown: ignored\n\nid: opaque-a\ndata: \n\n").encode()
        out=list(records("sse",(bytes([b]) for b in raw),len(raw),
                         resume_after="initial",sse_mode="text"))
        self.assertEqual(out,[{"data":"سلام\nsecond"},{"data":""}])
    def test_nonresumed_reset_and_comments(self):
        raw=b"id: a\ndata: first\n\nid:\ndata: second\n\n: heartbeat\n"
        self.assertEqual(list(records("sse",[raw],len(raw),sse_mode="text")),
                         [{"data":"first"},{"data":"second"}])
    def test_invalid_budget_duplicate_and_missing_completion(self):
        for raw in (b"id: old\ndata: x\n\n",b"id: a\ndata: x\n\nid: a\ndata: y\n\n",
                    b"data: x\n\n",b"id: a\ndata: \xff\n\n",b"id: a\ndata: x\n"):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                list(records("sse",[raw],len(raw),resume_after="old",sse_mode="text"))
        with self.assertRaises(ValueError):
            list(records("sse",[b"data: x\n\n"],8,sse_mode="text"))
    def test_host_opaque_resume_and_text_projection(self):
        def setup(p):
            rule=payload_plan(p,"json","application/json",{},decoder=dict(
                format="sse",media="text/event-stream",options=dict(sse_mode="text",resume_after="cursor:z")))
            rule["steps"][0]["headers"]["last-event-id"]="cursor:z"
            rule["result"]["fields"]={"data":"name"}
        for replay in (False,True):
            def respond(req):
                self.assertEqual(req.headers["Last-Event-ID"],"cursor:z")
                raw=(f"id: {'cursor:z' if replay else 'cursor:a'}\r\ndata: readable\r\n\r\n").encode()
                return httpx.Response(200,headers={"Content-Type":"text/event-stream"},content=raw)
            with self.subTest(replay=replay),exercise(respond,change=setup) as (app,host,sent):
                if replay:
                    with self.assertRaises(SourceError):
                        search(app)
                else:
                    result=search(app)
                    self.assertEqual(result.data["items"],[{"name":"readable"}])
                    self.assertNotIn("cursor:a",str(result))
                self.assertEqual(len(sent),1)
                self.assertEqual(host.reserved,0)

class GraphQL(unittest.TestCase):
    def parts(self):
        return [
            {"data":{"catalog":[{"name":"first"}],"meta":{}},"hasNext":True},
            {"incremental":[{"path":["catalog",2],"items":[{"name":"third"}]},
                            {"path":["meta"],"data":{"city":"Tehran"}}],"hasNext":True},
            {"incremental":[{"path":["catalog",1],"items":[{"name":"second"}]}],
             "hasNext":False}]
    def test_defer_and_reordered_stream(self):
        self.assertEqual(incremental_graphql(self.parts(),"path-v2"),
                         {"data":{"catalog":[{"name":x} for x in ("first","second","third")],
                                  "meta":{"city":"Tehran"}}})
    def test_errors_and_terminal_marker(self):
        parts=self.parts()
        parts[1]["incremental"][1]["errors"]=[{"message":"partial","path":["meta","city"]}]
        parts[-1]["hasNext"]=True
        parts.append({"hasNext":False})
        result=incremental_graphql(parts,"path-v2")
        self.assertEqual(result["errors"],[{"message":"partial","path":["meta","city"]}])
    def test_reject_overlap_gap_wrong_path_and_missing_terminal(self):
        for problem in ("overlap","gap","path","terminal","conflict"):
            parts=self.parts()
            if problem=="overlap":
                parts[-1]["incremental"][0]["path"]=["catalog",0]
            elif problem=="gap":
                parts.pop(1)
                parts[1]["incremental"][0]["path"]=["catalog",2]
            elif problem=="path":
                parts[1]["incremental"][1]["path"]=["absent"]
            elif problem=="terminal":
                parts[-1]["hasNext"]=True
            else:
                parts[1]["incremental"][1]={"path":[],"data":{"catalog":[]}}
            with self.subTest(problem=problem),self.assertRaises((ValueError,KeyError,IndexError)):
                incremental_graphql(parts,"path-v2")
        with self.assertRaises(ValueError):
            incremental_graphql(self.parts()) # old profile unchanged
    def test_host_multipart_incremental(self):
        query="query Rows { catalog @stream { name } meta { city } }"
        mime="multipart/mixed; boundary=StreamBoundary"
        decoder=dict(format="multipart",media=mime,options=dict(boundary="StreamBoundary",incremental="path-v2"))
        def setup(p):
            rule=payload_plan(p,"json","application/json",dict(query=query),decoder=decoder)
            rule["steps"][0]["codec"]["protocol"]=dict(kind="graphql",name="Rows",document=query,max_items=1)
            rule["result"]["path"]=["catalog"]
        wire=pack("multipart",[dict(format="json",media="application/json",value=x) for x in self.parts()],decoder["options"])
        with exercise(lambda req:httpx.Response(200,headers={"Content-Type":mime},content=wire),change=setup) as (app,host,sent):
            self.assertEqual(search(app).data["items"],[{"name":x} for x in ("first","second","third")])
            self.assertEqual(len(sent),1)

class RPC(unittest.TestCase):
    spec=dict(kind="rpc2",methods=["Lookup","Observe"],notifications=["Observe"],max_items=4)
    request=[dict(jsonrpc="2.0",method="Lookup",id=1),dict(jsonrpc="2.0",method="Observe"),
             dict(jsonrpc="2.0",method="Lookup",id="1")]
    def test_mixed_requests_notifications_and_correlation(self):
        validate_request(self.request,self.spec)
        response=[dict(jsonrpc="2.0",id="1",result={"name":"second"}),
                  dict(jsonrpc="2.0",id=1,result={"name":"first"})]
        self.assertEqual(reply("rpc2",response,self.request,self.spec),
                         ([{"name":"first"},{"name":"second"}],False))
        for bad in (response[:1],response+[dict(jsonrpc="2.0",id=3,result={})],
                    [response[0],response[0]]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                reply("rpc2",bad,self.request,self.spec)
    def test_no_implicit_notification_authority(self):
        for request,spec in ((self.request,dict(kind="rpc2",methods=["Lookup","Observe"],max_items=4)),
                             ([dict(jsonrpc="2.0",method="Observe")],self.spec),
                             ([*self.request,dict(jsonrpc="2.0",method="Lookup")],self.spec),
                             ([*self.request,dict(jsonrpc="2.0",method="Write")],self.spec)):
            with self.subTest(request=request),self.assertRaises((ValueError,KeyError)):
                validate_request(request,spec)
    def test_host_mixed_batch_only_one_outer_dispatch(self):
        def setup(p):
            rule=payload_plan(p,"json","application/json",self.request)
            rule["steps"][0]["codec"]["protocol"]=self.spec.copy()
            rule["result"]=dict(path=[],fields={"name":"name"},empty=True)
        def respond(req):
            self.assertEqual(json.loads(req.content),self.request)
            return httpx.Response(200,json=[dict(jsonrpc="2.0",id="1",result={"name":"second"}),
                                           dict(jsonrpc="2.0",id=1,result={"name":"first"})])
        with exercise(respond,change=setup) as (app,host,sent):
            self.assertEqual(search(app).data["items"],[{"name":"first"},{"name":"second"}])
            self.assertEqual(len(sent),1)
