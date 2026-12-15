import unittest
import httpx
from test_payload import payload_plan,ROW
from test_read_flow import exercise, search, SourceError
from shahab_mcp_core.read_payload import pack


class Stream(httpx.SyncByteStream):
    def __init__(self,body):
        self.body=body
        self.closed=False
        self.pulled=0

    def __iter__(self):
        for chunk in self.body:
            self.pulled+=1
            yield chunk

    def close(self):
        self.closed=True


class Streaming(unittest.TestCase):
    def test_limit(self):
        def change(p):
            r=payload_plan(p,"json","application/json",{},decoder=dict(format="ndjson",media="application/x-ndjson",options={}))
            r["resources"]["records"]=1
        stream=Stream([b'{"name":"a"}\n',b'{"name":"b"}\n',b'{"name":"c"}\n'])
        with exercise(lambda req:httpx.Response(200,headers={"content-type":"application/x-ndjson"},stream=stream),
                      change=change) as (a,h,sent):
            with self.assertRaisesRegex(SourceError,"record_limit"):
                search(a)
            self.assertEqual((stream.pulled,stream.closed,h.reserved),(2,True,0))

    def test_graphql(self):
        for subscription in (False,True):
            query="subscription Rows { name }" if subscription else "query Rows { catalog @stream { name } }"
            if subscription:
                wire=b'event: next\ndata: {"data":{"name":"a"}}\n\nevent: complete\ndata: {}\n\n'
                mime="text/event-stream"
                decoder=dict(format="sse",media=mime,options=dict(subscription=True))
            else:
                mime="multipart/mixed; boundary=StreamBoundary"
                decoder=dict(format="multipart",media=mime,options=dict(boundary="StreamBoundary",incremental=True))
                parts=[dict(data=dict(catalog=[]),hasNext=True),
                       dict(incremental=[dict(path=["catalog",0],items=[ROW])],hasNext=False)]
                wire=pack("multipart",[dict(format="json",media="application/json",value=p) for p in parts],decoder["options"])
            def change(p):
                r=payload_plan(p,"json","application/json",dict(query=query),decoder=decoder)
                r["steps"][0]["codec"]["protocol"]=dict(kind="graphql",name="Rows",document=query,
                                                         subscription=subscription,max_items=1)
                r["result"]["path"]=[] if subscription else ["catalog"]
            for bad in (False,True):
                body=wire[:-20] if bad else wire
                stream=Stream([body[n:n+3] for n in range(0,len(body),3)])
                with self.subTest(subscription=subscription,bad=bad),exercise(
                        lambda req:httpx.Response(200,headers={"content-type":mime},stream=stream),change=change) as (a,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(a)
                    else:
                        self.assertEqual(search(a).data["items"],[dict(name="a") if subscription else ROW])
                    self.assertTrue(stream.closed)

    def test_resume(self):
        def change(p):
            r=payload_plan(p,"json","application/json",{},decoder=dict(format="sse",media="text/event-stream",
                                                                      options={"resume_after":10}))
            r["steps"][0]["headers"]["last-event-id"]="10"
        for next_id in (12,11,9,None):
            def answer(req):
                self.assertEqual(req.headers["Last-Event-ID"],"10")
                marker=f"id: {next_id}\n" if next_id else ""
                body='id: 11\ndata: {"name":"a"}\n\n'+marker+'data: {"name":"b"}\n\n'
                return httpx.Response(200,headers={"content-type":"text/event-stream"},content=body.encode())
            with exercise(answer,change=change) as (a,h,sent):
                if next_id==12:
                    self.assertEqual(len(search(a).data["items"]),2)
                else:
                    with self.assertRaises(SourceError):
                        search(a)
                self.assertEqual(h.requests,1)

    def test_cancel(self):
        for before in (False,True):
            def answer(req):
                signal.set()
                return httpx.Response(200,json={"items":[]})
            with exercise(answer,change=lambda p:payload_plan(p,"json","application/json",{})) as (a,h,sent):
                signal=a.client.budget_authority.read_cancel_event
                if before:
                    signal.set()
                with self.assertRaisesRegex(SourceError,"cancelled"):
                    search(a)
                self.assertEqual((len(sent),h.requests,h.reserved),(int(not before),int(not before),0))

    def test_native_cancel(self):
        import grpc
        import tempfile
        from concurrent.futures import ThreadPoolExecutor
        from pathlib import Path
        from test_rpc_stream import settings,certificate,w
        opts=settings()
        def respond(rows,context):
            for raw in rows:
                signal.set()
                yield raw
        def change(p):
            r=payload_plan(p,"grpc","application/grpc",[ROW],opts,dict(format="grpc",media="application/grpc",options=opts))
            r["steps"][0].update(url="https://alpha.example.test/catalog.Lookup/List",
                                 wire=dict(version="2",request=[],response=[],ratio=10,raw_limit=4096))
        with tempfile.TemporaryDirectory() as td,ThreadPoolExecutor(2) as pool:
            ca,key=certificate(Path(td))
            srv=grpc.server(pool)
            srv.add_generic_rpc_handlers((grpc.method_handlers_generic_handler("catalog.Lookup",{
                "List":grpc.stream_stream_rpc_method_handler(respond)}),))
            creds=grpc.ssl_server_credentials([(key.read_bytes(),ca.read_bytes())])
            port=srv.add_secure_port("127.0.0.1:0",creds)
            srv.start()
            try:
                with exercise(lambda req:w.perform(req,"127.0.0.1",port,ca),change=change) as (a,h,sent):
                    signal=a.client.budget_authority.read_cancel_event
                    with self.assertRaisesRegex(SourceError,"cancelled"):
                        search(a)
                    self.assertEqual((h.requests,h.reserved),(1,0))
            finally:
                srv.stop(0).wait()
