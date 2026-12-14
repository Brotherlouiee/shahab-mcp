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
