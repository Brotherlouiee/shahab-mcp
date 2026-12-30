"""R17 fourth checkpoint. Developer tests with pinned policy and no external network."""
import json
from pathlib import Path
import subprocess
import unittest
import httpx
from shahab_mcp_core.read_payload import records,pack
from shahab_mcp_core.read_protocol import IncrementalGraphQLConsumer, incremental_graphql, validate_request, reply
from test_wire import exercise, search, SourceError, payload_plan
from test_read_flow import FILTERS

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
    def test_independent_graphql_reference_oracle(self):
        oracle=json.loads(subprocess.run(
            ["node",str(Path(__file__).parent/"reference"/"graphql_oracle.mjs")],
            check=True,capture_output=True,text=True).stdout)
        query="query Lookup($limit: Int!) { catalog(limit: $limit) { ...Fields } } fragment Fields on Item { name }"
        schema="type Query { catalog(limit: Int!): [Item!]! } type Item { name: String! }"
        spec=dict(kind="graphql",name="Lookup",document=query,schema=schema,max_items=2)
        req=[dict(query=query,operationName="Lookup",variables={"limit":2}),
             dict(query=query,operationName="Lookup",variables={"limit":3})]
        for item in req:validate_request(item,spec)
        self.assertEqual(oracle["graph"]["operation"],"Lookup")
        self.assertEqual(reply("graphql",oracle["batchResponse"],req,spec),
                         (oracle["batch"]["items"],oracle["batch"]["partial"]))
        self.assertEqual(incremental_graphql(self.parts(),"path-v2")["data"],oracle["incremental"]["data"])
        events=[]
        consumer=IncrementalGraphQLConsumer(events.append)
        for part in self.parts():consumer.feed(part)
        self.assertEqual(consumer.finish()["data"],oracle["incremental"]["data"])
        actual_patches=[]
        for event in events:
            if event["type"]=="patch":
                patch={k:event[k] for k in ("path","data","items") if k in event}
                actual_patches.append(patch)
        self.assertEqual(actual_patches,oracle["incremental"]["patches"])

    def test_odata_independent_oasis_401_reference_fixtures(self):
        fixture=json.loads((Path(__file__).parent/"reference"/"odata_401_reference.json").read_text())
        spec=dict(kind="odata-batch",version="4.01",max_items=2,targets=fixture["host_profile"]["allowed_targets"])
        request=fixture["request"]
        validate_request({"requests":request},spec)
        self.assertEqual(reply("odata-batch",{"responses":fixture["response_out_of_order"]},
                               {"requests":request},spec),
                         (fixture["expected"]["ordered_successes"],fixture["expected"]["partial"]))
        bad_cases=(
            fixture["response_out_of_order"][:1],
            [dict(fixture["response_out_of_order"][0],id=fixture["negative"]["foreign_id"]),
             fixture["response_out_of_order"][1]],
            [dict(fixture["response_out_of_order"][1]),dict(fixture["response_out_of_order"][1])])
        for bad in bad_cases:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                reply("odata-batch",{"responses":bad},{"requests":request},spec)
        nested=[dict(media="multipart/mixed",format="multipart",headers={},value=[])]
        with self.assertRaises((ValueError,TypeError,KeyError)):
            validate_request(nested,spec)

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
    def test_host_incremental_consumer_sees_patches_before_eof(self):
        query="query Rows { catalog @stream { name } meta { city } }"
        mime="multipart/mixed; boundary=StreamBoundary"
        options=dict(boundary="StreamBoundary",incremental="path-v2",
                     stream_mode="json-parts-v2",part_bytes=8192)
        decoder=dict(format="multipart",media=mime,options=options)
        def setup(p):
            rule=payload_plan(p,"json","application/json",dict(query=query),decoder=decoder)
            rule["steps"][0]["codec"]["protocol"]=dict(kind="graphql",name="Rows",document=query,max_items=1)
            rule["result"]["path"]=["catalog"]
        wire=pack("multipart",[dict(format="json",media="application/json",value=x) for x in self.parts()],options)
        marker=b"\r\n--StreamBoundary\r\n"
        cut1=wire.find(marker)
        self.assertGreater(cut1,0)
        cut1+=len(marker)
        cut2=wire.find(marker,cut1)
        self.assertGreater(cut2,cut1)
        cut2+=len(marker)
        events=[]
        class GatedStream(httpx.SyncByteStream):
            def __iter__(inner):
                yield wire[:cut1]
                self.assertTrue(any(event["type"]=="initial" for event in events),
                                "consumer did not observe initial data before the next chunk")
                yield wire[cut1:cut2]
                self.assertTrue(any(event["type"]=="patch" for event in events),
                                "consumer did not observe a validated patch before the terminal chunk")
                yield wire[cut2:]
            def close(inner):pass
        def respond(req):return httpx.Response(200,headers={"Content-Type":mime},stream=GatedStream())
        with exercise(respond,change=setup) as (app,host,sent):
            from unittest.mock import patch
            from shahab_mcp_core import read_plan
            causes=[]
            original=read_plan.run_plan
            def observed(*args,**kwargs):
                try:return original(*args,**kwargs)
                except Exception as exc:
                    causes.append((type(exc).__name__,str(exc)))
                    raise
            with patch.object(read_plan,"run_plan",observed):
                try:
                    result=app._read_contract("branches",FILTERS,incremental_consumer=events.append)
                except SourceError as exc:
                    self.fail(f"incremental consumer flow failed: {exc.code} {getattr(exc,'diagnostic',None)} cause={causes}")
            self.assertEqual(result.status,"ok")
            self.assertEqual([x["type"] for x in events],["initial","patch","patch","patch","complete"])
            self.assertEqual(events[-1]["data"]["catalog"],[{"name":x} for x in ("first","second","third")])
            self.assertEqual(len(sent),1)

    def test_host_incremental_consumer_never_signals_success_on_incomplete_stream(self):
        query="query Rows { catalog @stream { name } meta { city } }"
        mime="multipart/mixed; boundary=StreamBoundary"
        options=dict(boundary="StreamBoundary",incremental="path-v2",
                     stream_mode="json-parts-v2",part_bytes=8192)
        decoder=dict(format="multipart",media=mime,options=options)
        def setup(p):
            rule=payload_plan(p,"json","application/json",dict(query=query),decoder=decoder)
            rule["steps"][0]["codec"]["protocol"]=dict(kind="graphql",name="Rows",document=query,max_items=1)
            rule["result"]["path"]=["catalog"]
        for mode in ("missing_terminal","bad_path","transport","cancelled"):
            with self.subTest(mode=mode):
                parts=self.parts()
                if mode=="bad_path":parts[1]["incremental"][1]["path"]=["absent"]
                wire=pack("multipart",[dict(format="json",media="application/json",value=x) for x in parts],options)
                if mode=="missing_terminal":
                    wire=wire[:wire.rfind(b"--StreamBoundary--")]
                boundary=b"\r\n--StreamBoundary\r\n"
                cut=wire.find(boundary)+len(boundary)
                events=[]
                class BrokenStream(httpx.SyncByteStream):
                    def __iter__(inner):
                        yield wire[:cut]
                        if mode=="transport":raise httpx.ReadError("controlled truncation")
                        yield wire[cut:]
                    def close(inner):pass
                def observe(event):
                    events.append(event)
                    if mode=="cancelled" and event["type"]=="initial":
                        raise SourceError("cancelled")
                with exercise(lambda req:httpx.Response(200,headers={"Content-Type":mime},stream=BrokenStream()),
                              change=setup) as (app,host,sent):
                    with self.assertRaises((SourceError,ValueError)):
                        app._read_contract("branches",FILTERS,incremental_consumer=observe)
                    self.assertTrue(any(event["type"]=="initial" for event in events))
                    self.assertFalse(any(event["type"]=="complete" for event in events))
    def test_host_multipart_incremental(self):
        from unittest.mock import patch
        from shahab_mcp_core import read_payload
        query="query Rows { catalog @stream { name } meta { city } }"
        mime="multipart/mixed; boundary=StreamBoundary"
        options=dict(boundary="StreamBoundary",incremental="path-v2",
                     stream_mode="json-parts-v2",part_bytes=8192)
        decoder=dict(format="multipart",media=mime,options=options)
        def setup(p):
            rule=payload_plan(p,"json","application/json",dict(query=query),decoder=decoder)
            rule["steps"][0]["codec"]["protocol"]=dict(kind="graphql",name="Rows",document=query,max_items=1)
            rule["result"]["path"]=["catalog"]
        wire=pack("multipart",[dict(format="json",media="application/json",value=x) for x in self.parts()],options)
        boundary=b"--StreamBoundary"
        middle=wire.find(b"\r\n"+boundary+b"\r\n")
        self.assertGreater(middle,0)
        cut=middle+2+len(boundary)+2
        first_parsed=[False]
        original=read_payload.iter_json_parts
        def observed(chunks,opts,maximum):
            for part in original(chunks,opts,maximum):
                first_parsed[0]=True
                yield part
        class GatedStream(httpx.SyncByteStream):
            def __iter__(inner):
                yield wire[:cut]
                self.assertTrue(first_parsed[0],"first complete GraphQL part was not parsed before next transport chunk")
                yield wire[cut:]
            def close(inner):
                pass
        def respond(req):
            return httpx.Response(200,headers={"Content-Type":mime},stream=GatedStream())
        with patch.object(read_payload,"iter_json_parts",observed):
            with exercise(respond,change=setup) as (app,host,sent):
                self.assertEqual(search(app).data["items"],[{"name":x} for x in ("first","second","third")])
                self.assertEqual(len(sent),1)
        self.assertTrue(first_parsed[0])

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
        approved=dict(self.spec,notification_only=True)
        notification=[dict(jsonrpc="2.0",method="Observe")]
        validate_request(notification,approved)
        self.assertEqual(reply("rpc2",[],notification,approved),([],False))
        with self.assertRaises(ValueError):
            reply("rpc2",[],self.request,approved)

    def test_host_notification_only_requires_real_no_content(self):
        notification=[dict(jsonrpc="2.0",method="Observe")]
        spec=dict(self.spec,notification_only=True)
        def setup(p):
            rule=payload_plan(p,"json","application/json",notification)
            rule["steps"][0]["codec"]["protocol"]=spec
            rule["result"]["path"]=[]
            rule["result"]["fields"]={"name":"name"}
            rule["result"]["empty"]=True
        def respond(req):
            self.assertEqual(json.loads(req.content),notification)
            return httpx.Response(204)
        with exercise(respond,change=setup) as (app,host,sent):
            try:
                result=search(app)
            except SourceError as exc:
                self.fail(f"notification-only flow failed: {exc.code} {getattr(exc,'diagnostic',None)}")
            self.assertEqual(result.status,"not_found")
            self.assertEqual(result.data["items"],[])
            self.assertEqual(len(sent),1)
        def invalid_response(req):
            return httpx.Response(200,json=[])
        with exercise(invalid_response,change=setup) as (app,host,sent):
            with self.assertRaises(SourceError):
                search(app)
        def unapproved_setup(p):
            rule=payload_plan(p,"json","application/json",notification)
            rule["steps"][0]["codec"]["protocol"]=self.spec.copy()
            rule["result"]["fields"]={"name":"name"}
            rule["result"]["empty"]=True
        with self.assertRaises(ValueError):
            with exercise(lambda req:self.fail("unapproved notification was dispatched"),
                          change=unapproved_setup):
                self.fail("unapproved notification was admitted")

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


class HttpMembers(unittest.TestCase):
    host="alpha.example.test"
    mime="multipart/mixed; boundary=BatchBoundary"
    body='{"q":"public"}'
    def part(self,key,wire):
        return dict(media="application/http",format="text",headers={"Content-ID":key},value=wire)
    def fixture(self):
        from hashlib import sha256
        req=[self.part("get","GET /Items HTTP/1.1\r\nHost: "+self.host+"\r\n\r\n"),
             self.part("post","POST /Search HTTP/1.1\r\nHost: "+self.host+
                       "\r\nContent-Type: application/json\r\nContent-Length: "+str(len(self.body))+"\r\n\r\n"+self.body)]
        specs=[dict(id="get",method="GET",host=self.host,target="/Items",
                    headers=[["host",self.host]],body_sha256=sha256(b"").hexdigest(),
                    effect="public_read_only",evidence="fixture independently specified public collection"),
               dict(id="post",method="POST",host=self.host,target="/Search",
                    headers=[["host",self.host],["content-type","application/json"],
                             ["content-length",str(len(self.body))]],
                    body_sha256=sha256(self.body.encode()).hexdigest(),
                    effect="public_read_only",evidence="fixture independently specified read-only search")]
        return req,specs
    def test_exact_members_and_denied_variants(self):
        from shahab_mcp_core.read_payload import http_batch
        req,specs=self.fixture()
        http_batch(req,specs)
        for bad in ("method","body","trailing","header","missing","effect","id","target"):
            req,specs=self.fixture()
            if bad=="method":
                req[1]["value"]=req[1]["value"].replace("POST ","PUT ",1)
            elif bad=="body":
                req[1]["value"]=req[1]["value"].replace("public","privat")
            elif bad=="trailing":
                req[1]["value"]+="x"
            elif bad=="header":
                req[1]["value"]=req[1]["value"].replace("Content-Type:","Cookie: bad=x\r\nContent-Type:")
            elif bad=="missing":
                req.pop()
            elif bad=="effect":
                specs[1]["effect"]="write"
            elif bad=="id":
                req[1]["headers"]["Content-ID"]="get"
            else:
                req[1]["value"]=req[1]["value"].replace("/Search","/Other")
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                http_batch(req,specs)
    def test_host_batch_and_foreign_inner_denial(self):
        req,specs=self.fixture()
        opts=dict(boundary="BatchBoundary",targets=specs)
        decoder=dict(format="multipart",media=self.mime,options=dict(boundary="BatchBoundary",http_ids=["get","post"]))
        def setup(p):
            rule=payload_plan(p,"multipart",self.mime,req,opts,decoder)
            rule["steps"][0]["url"]="https://"+self.host+"/$batch"
        def respond(request):
            self.assertEqual(request.content.count(b"POST /Search HTTP/1.1"),1)
            self.assertEqual(request.content.count(b"GET /Items HTTP/1.1"),1)
            parts=[]
            for key in ("post","get"):
                body=json.dumps({"name":key})
                parts.append(self.part(key,"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "+
                                       str(len(body))+"\r\n\r\n"+body))
            return httpx.Response(200,headers={"Content-Type":self.mime},content=pack("multipart",parts,opts))
        with exercise(respond,change=setup) as (app,host,sent):
            self.assertEqual(search(app).data["items"],[{"name":"get"},{"name":"post"}])
            self.assertEqual(len(sent),1)
        specs[1]["host"]="outside.invalid"
        specs[1]["headers"][0][1]="outside.invalid"
        req[1]["value"]=req[1]["value"].replace(self.host,"outside.invalid")
        with self.assertRaises(ValueError),exercise(lambda r:self.fail("unexpected dispatch"),change=setup):
            self.fail("unexpected grant")
