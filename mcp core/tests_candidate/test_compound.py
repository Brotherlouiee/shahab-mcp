import copy
import json
import unittest
import httpx
from test_read_flow import exercise,search,SourceError
from test_wire import server,wire,w
from test_payload import payload_plan,ROW
from test_protocol import cases,configure_protocol
from r01_fixture import configure,reply,binding
from shahab_mcp_core.read_payload import unpack


def combined(p,case):
    kind=case[0]
    prepare=configure(copy.deepcopy(p),"json","multi")["steps"][:2]
    r=configure_protocol(p,case)
    step=r["steps"][0]
    r["steps"]=prepare+[step]
    r["cookies"]={"sid":"/","zone":"/"}
    step["send"]=["sid","zone"]
    step["bindings"]=[binding("form",dict(kind="header",name="X-CSRF-Token"),"X-CSRF-Token","header"),
                      binding("nonce",dict(kind="text"),"nonce")]
    step["codec"]["schema"]["properties"]["nonce"]={"type":"string"}
    step["wire"]=wire("2")
    payload=copy.deepcopy(step["codec"]["template"])
    if kind=="rpc2":
        for item in payload:
            item["params"]=[{"$field":"nonce"}]
    else:
        query="query Lookup($proof: String!) { catalog(proof:$proof) { name } }"
        payload.update(variables={"proof":{"$field":"nonce"}},query=query)
        step["codec"]["protocol"]["document"]=query
    step["codec"]["template"]=payload
    return r


class Compound(unittest.TestCase):
    def test_graphql_and_batch(self):
        for case in list(cases())[:2]:
            kind=case[0]
            received=[]
            def oracle(body):
                data=json.loads(body)
                if kind=="rpc2":
                    if len(data)!=2 or not all(item["params"]==["plain_nonce"] for item in data):
                        return b"{}"
                elif data["variables"]["proof"]!="plain_nonce":
                    return b"{}"
                return json.dumps(case[3]).encode()
            def answer(req):
                if req.method=="GET":
                    return reply(req)
                self.assertEqual(req.headers["X-CSRF-Token"],"header_nonce")
                self.assertEqual(req.headers["cookie"],"sid=rotation_nonce; zone=zone_nonce")
                return w.perform(req,"127.0.0.1",port,ca)
            with self.subTest(kind=kind),server("2",received,oracle) as (port,ca),exercise(
                    answer,change=lambda p:combined(p,case)) as (a,h,sent):
                result=search(a)
                self.assertEqual(result.status,"ok")
                self.assertEqual(result.data["items"],[ROW]*(2 if kind=="rpc2" else 1))
                self.assertEqual((len(received),h.requests),(1,3))
                self.assertEqual(received[0][0],"2")
                self.assertNotIn("plain_nonce",str(result))

    def test_soap_related(self):
        body=('<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" '
              'xmlns:xop="http://www.w3.org/2004/08/xop/include"><s:Header/><s:Body>'
              '<Lookup xmlns="urn:catalog"><xop:Include href="cid:record"/></Lookup></s:Body></s:Envelope>')
        parts=[dict(format="xml",value=body,media="application/xop+xml",headers={"Content-ID":"<root>"}),
               dict(format="bytes",value="AP8B",media="application/octet-stream",headers={"Content-ID":"<record>"})]
        opts=dict(boundary="Multipart_123456")
        mime="multipart/related; boundary="+opts["boundary"]
        def change(p):
            r=payload_plan(p,"multipart",mime,parts,opts,dict(format="multipart",media=mime,options=opts))
            r["result"]["fields"]={"media":"value","id":"id"}
        def answer(req):
            return httpx.Response(200,headers={"Content-Type":mime},content=req.content)
        with exercise(answer,change=change) as (a,h,sent):
            self.assertEqual(search(a).data["items"],[{"value":v["media"],"id":v["headers"]["Content-ID"]} for v in parts])
