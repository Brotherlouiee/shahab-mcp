import unittest
import xmlrpc.client
import httpx
from test_payload import payload_plan,ROW
from test_read_flow import exercise,search,SourceError
from shahab_mcp_core.read_protocol import validate_request,reply

DOC="query Lookup { catalog { name } }"
QUERY="SELECT ?s WHERE { ?s ?p ?o }"
RPC=[dict(jsonrpc="2.0",method="lookup",params=[],id=i) for i in [3,1]]


def cases():
    yield "graphql",dict(document=DOC,name="Lookup"),dict(query=DOC),{"data":{"catalog":[ROW]}},["catalog"]
    yield "rpc2",dict(methods=["lookup"]),RPC,[dict(jsonrpc="2.0",id=i,result=ROW) for i in (1,3)],[]
    yield "rpc1",dict(methods=["lookup"]),dict(id=1,method="lookup",params=[]),dict(id=1,result=[ROW],error=None),[]
    yield "odata-batch",dict(targets=["Items"],version="4.01"),dict(requests=[dict(id="a",method="GET",url="Items")]),dict(responses=[dict(id="a",status=200,body=ROW)]),[]
    yield "odata-query",dict(document="$select=name"),"$select=name",dict(value=[ROW]),["value"]
    yield "search",dict(queries=[{"match_all":{}}]),dict(query={"match_all":{}}),dict(hits=[ROW]),["hits"]
    yield "msearch",dict(indexes=["items"],queries=[{"match_all":{}}]),[dict(index="items"),dict(query={"match_all":{}})],dict(responses=[dict(hits=ROW)]),[]
    yield "solr",dict(queries=["*:*"]),dict(query="*:*"),dict(responseHeader={"status":0},response=[ROW]),["response"]
    yield "sparql",dict(document=QUERY),QUERY,dict(results={"bindings":[ROW]}),["results","bindings"]
    yield "sql",dict(document="SELECT name FROM catalog"),"SELECT name FROM catalog",dict(rows=[ROW]),["rows"]
    yield "xmlrpc",dict(methods=["catalog"]),xmlrpc.client.dumps((),methodname="catalog"),xmlrpc.client.dumps(([ROW],),methodresponse=True),[]


def configure_protocol(p,case):
    kind,opts,req,res,path=case
    fmt,media={"msearch":("ndjson","application/x-ndjson"),"sparql":("sparql","application/sparql-query"),
        "sql":("sql","text/plain"),"xmlrpc":("text","text/xml"),
        "odata-query":("text","text/plain")}.get(kind,("json","application/json"))
    decoder=dict(format="text",media="text/xml",options={}) if kind=="xmlrpc" else None
    r=payload_plan(p,fmt,media,req,decoder=decoder)
    r["steps"][0]["codec"]["protocol"]=dict(kind=kind,max_items=3,**opts)
    r["result"].update(path=path,fields={"name":"name"})
    return r


class Protocol(unittest.TestCase):
    def test_reads(self):
        for case in cases():
            kind,opts,req,res,path=case
            for bad in (False,True):
                def respond(request):
                    if bad:
                        return httpx.Response(200,json={"error":"failed"})
                    if kind=="xmlrpc":
                        return httpx.Response(200,headers={"Content-Type":"text/xml"},content=res.encode())
                    return httpx.Response(200,json=res)
                with self.subTest(kind=kind,bad=bad),exercise(respond,change=lambda p:configure_protocol(p,case)) as (a,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(a)
                    else:
                        self.assertEqual(search(a).data["items"],[ROW]*(2 if kind=="rpc2" else 1))
                    self.assertEqual(len(sent),1)

    def test_reject_effect(self):
        for case in cases():
            kind,opts,req,res,path=case
            invalid={"graphql":"mutation Lookup { update }","sql":"DELETE FROM catalog",
                     "sparql":"DELETE WHERE { ?s ?p ?o }","odata-query":"$write=true",
                     "rpc2":[RPC[0],RPC[1]|dict(method="write")],"xmlrpc":xmlrpc.client.dumps((),methodname="write"),
                     "odata-batch":{"requests":[{"method":"PUT","id":"a","url":"Items"}]}}.get(kind,{})
            if "document" in opts:
                opts["document"]=invalid
            with self.subTest(kind=kind), self.assertRaises(Exception):
                validate_request(invalid,dict(kind=kind,max_items=3,**opts))

    def test_correlation(self):
        ok=dict(jsonrpc="2.0",id=3,result=ROW)
        error=dict(jsonrpc="2.0",id=1,error=dict(code=-1,message="unavailable"))
        self.assertEqual(reply("rpc2",[error,ok],RPC),([ROW],True))
        for bad in ([ok],[ok,ok],[ok,error|{"id":2}]):
            with self.assertRaises(ValueError):
                reply("rpc2",bad,RPC)
