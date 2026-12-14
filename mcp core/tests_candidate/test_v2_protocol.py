from copy import deepcopy
from hashlib import sha256
import json
import unittest
import httpx
from test_protocol import DOC, ROW, configure_protocol
from test_read_flow import exercise, search, SourceError
from shahab_mcp_core.read_protocol import validate_request, reply

SPEC=dict(document=DOC,name="Lookup")
HASH=sha256(DOC.encode()).hexdigest()
REQUEST=dict(operationName="Lookup",extensions=dict(persistedQuery=dict(version=1,sha256Hash=HASH)))


def apq(p):
    r=configure_protocol(p,("graphql",SPEC,deepcopy(REQUEST),None,["catalog"]))
    dest=r["steps"][0]
    start=deepcopy(dest)
    start.update(id="probe",apq_fallback=True)
    dest["codec"]["template"]["query"]=DOC
    r["steps"].insert(0,start)
    return r


class ProtocolV2(unittest.TestCase):
    def test_persisted(self):
        for state in ("hit","miss","denied","ambiguous"):
            def respond(req):
                if len(sent)==1:
                    self.assertEqual(json.loads(req.content),REQUEST)
                    if state!="hit":
                        code="FORBIDDEN" if state=="denied" else "PERSISTED_QUERY_NOT_FOUND"
                        return httpx.Response(200,json=dict(errors=[dict(message="unavailable",extensions=dict(code=code))]*
                                                               (2 if state=="ambiguous" else 1)))
                else:
                    self.assertEqual(json.loads(req.content),dict(REQUEST,query=DOC))
                return httpx.Response(200,json=dict(data=dict(catalog=[ROW])))
            with self.subTest(state=state),exercise(respond,change=apq) as (a,h,sent):
                if state in ("denied","ambiguous"):
                    with self.assertRaises(SourceError):
                        search(a)
                else:
                    result=search(a)
                    self.assertEqual(result.data["items"],[ROW])
                    self.assertEqual(len(result.sources),len(sent))
                self.assertEqual(h.requests,2 if state=="miss" else 1)
        def altered(p):
            apq(p)["steps"][-1]["url"]="https://alpha.example.test/other"
        with self.assertRaises(ValueError),exercise(lambda req:self.fail(),change=altered):
            self.fail()

    def test_batch(self):
        spec=dict(kind="graphql",max_items=2,**SPEC)
        req=[REQUEST,dict(query=DOC)]
        validate_request(req,spec)
        for version,key in ((True,HASH),(1,"0"*64)):
            with self.assertRaises(ValueError):
                validate_request(dict(extensions=dict(persistedQuery=dict(version=version,sha256Hash=key))),spec)
        with self.assertRaises(ValueError):
            validate_request([REQUEST,dict(query="mutation Lookup { write }")],spec)
        ok=dict(data=ROW)
        self.assertEqual(reply("graphql",[ok,ok],req),([ROW,ROW],False))
        self.assertEqual(reply("graphql",[ok,dict(errors=[dict(message="missing")])],req),([ROW],True))
        for bad in ([ok], [ok,dict(data=None)], [ok,dict(data=ROW,errors=[])], [ok,dict(errors=[{}])]):
            with self.assertRaises(ValueError):
                reply("graphql",bad,req)

    def test_partial_search(self):
        for kind,bad in (("solr",dict(responseHeader=dict(status=0,partialResults=True),response=[])),
                         ("search",dict(hits=[],_shards=dict(failed=1)))):
            with self.assertRaises(ValueError):
                reply(kind,bad,{})
        self.assertEqual(reply("msearch",dict(responses=[dict(hits=ROW),dict(hits=[],timed_out=True)]),[{}]*4),
                         ([ROW],True))
