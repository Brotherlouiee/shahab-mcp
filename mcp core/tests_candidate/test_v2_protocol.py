from copy import deepcopy
from hashlib import sha256
import json
import unittest
import httpx
from test_protocol import DOC, ROW, configure_protocol
from test_payload import payload_plan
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
        typed_doc=("query Lookup($limit: Int!) { catalog(limit: $limit) { ...Fields } } "
                   "fragment Fields on Item { name }")
        typed=dict(kind="graphql",max_items=2,name="Lookup",document=typed_doc,
                   schema="type Query { catalog(limit: Int!): [Item!]! } type Item { name: String! }")
        validate_request(dict(query=typed_doc,operationName="Lookup",variables={"limit":3}),typed)
        for variables in ({"limit":"3"},{}):
            with self.subTest(variables=variables),self.assertRaises(ValueError):
                validate_request(dict(query=typed_doc,operationName="Lookup",variables=variables),typed)
        with self.assertRaises(ValueError):
            validate_request(dict(query="query Lookup($limit: Int!) { catalog(limit: $limit) { name } }",
                                  operationName="Lookup",variables={"limit":3}),typed)

    def test_host_graphql_batch_correlation_and_pre_dispatch_denial(self):
        doc=("query Lookup($limit: Int!) { ...Fields } "
             "fragment Fields on Query { name(limit: $limit) }")
        schema="type Query { name(limit: Int!): String! }"
        spec=dict(kind="graphql",name="Lookup",document=doc,schema=schema,max_items=2)
        requests=[dict(query=doc,operationName="Lookup",variables={"limit":1}),
                  dict(query=doc,operationName="Lookup",variables={"limit":2})]
        def setup(p,items=requests):
            rule=payload_plan(p,"json","application/json",items)
            rule["steps"][0]["codec"]["protocol"]=spec
            rule["result"]["path"]=[]
            rule["result"]["fields"]={"name":"name"}
        def peer(req):
            self.assertEqual(json.loads(req.content),requests)
            return httpx.Response(200,json=[
                {"data":{"name":"first"}},
                {"errors":[{"message":"second member failed"}]}])
        with exercise(peer,change=setup) as (app,host,sent):
            result=search(app)
            self.assertEqual(result.status,"partial")
            self.assertEqual(result.data["items"],[{"name":"first"}])
            self.assertEqual(len(sent),1)
        for invalid in (
                [requests[0],dict(query="mutation Lookup { deleteItem }",operationName="Lookup")],
                [requests[0],dict(query=doc,operationName="Lookup",variables={"limit":"2"})]):
            with self.assertRaises(ValueError):
                with exercise(lambda req:self.fail("invalid GraphQL batch member was dispatched"),
                              change=lambda p:setup(p,invalid)):
                    self.fail("invalid GraphQL batch was admitted")

    def test_partial_search(self):
        for kind,bad in (("solr",dict(responseHeader=dict(status=0,partialResults=True),response=[])),
                         ("search",dict(hits=[],_shards=dict(failed=1)))):
            with self.assertRaises(ValueError):
                reply(kind,bad,{})
        self.assertEqual(reply("msearch",dict(responses=[dict(hits=ROW),dict(hits=[],timed_out=True)]),[{}]*4),
                         ([ROW],True))

    def test_wsdl(self):
        from r01_fixture import configure
        from shahab_mcp_core.read_fields import DEFAULT
        from shahab_mcp_core.read_codec import safe_xml
        for kind,binding in (("soap11","soap"),("soap12","soap12")):
            def change(p):
                r=configure(p,kind,"single","json")
                p["version"]=4
                r["resources"]=DEFAULT.copy()
                step=r["steps"][0]
                doc=f'''<definitions xmlns="http://schemas.xmlsoap.org/wsdl/" xmlns:t="urn:test"
                     targetNamespace="urn:test" xmlns:s="http://schemas.xmlsoap.org/wsdl/{binding}/">
                     <binding name="Read"><operation name="Search"><s:operation soapAction="urn:test:Search"/></operation></binding>
                     <service name="Public"><port name="Lookup" binding="t:Read"><s:address location="{step['url']}"/></port></service>
                     </definitions>'''
                step["wsdl"]=dict(port="Lookup",document=doc,sha256=sha256(doc.encode()).hexdigest())
                return step
            def answer(req):
                root=safe_xml(req.content)
                ns="{http://www.w3.org/2005/08/addressing}"
                self.assertEqual(root[0].findtext(ns+"To"),str(req.url))
                self.assertEqual(root[0].findtext(ns+"Action"),"urn:test:Search")
                return httpx.Response(200,json={"data":{"فهرست":[{"کد":"12"}]}})
            with exercise(answer,kind=kind,change=change) as (a,h,sent):
                self.assertEqual(search(a).status,"ok")
            for bad in ("digest","address","action"):
                def altered(p):
                    step=change(p)
                    spec=step["wsdl"]
                    if bad=="digest":
                        spec["sha256"]="0"*64
                    elif bad=="address":
                        step["url"]+="/changed"
                    else:
                        step["codec"]["action"]="urn:test:Other"
                with self.assertRaises(ValueError),exercise(answer,kind=kind,change=altered):
                    self.fail()

    def test_odata(self):
        for text,valid in (("$top=1&$skip=2&$filter=name%20eq%20%27a%27&$orderby=name&$select=id&$expand=City",True),
                           ("$filter=a&$filter=b",False),("$top=-1",False),("$write=1",False)):
            spec=dict(kind="odata-query",document=text)
            if valid:
                validate_request(text,spec)
            else:
                with self.assertRaises(ValueError):
                    validate_request(text,spec)
        req=dict(requests=[dict(id=k,method="GET",url="Items") for k in ("a","b")])
        spec=dict(kind="odata-batch",version="4.01",max_items=2,targets=["Items"])
        validate_request(req,spec)
        a,b=[dict(id=k,status=200,body=dict(name=k)) for k in ("a","b")]
        self.assertEqual(reply("odata-batch",dict(responses=[b,a]),req,spec),([a["body"],b["body"]],False))
        self.assertEqual(reply("odata-batch",dict(responses=[b,dict(a,status=404)]),req,spec),([b["body"]],True))
        from test_read_flow import exercise, search, SourceError
        from test_payload import payload_plan
        peer_response=dict(responses=[dict(b),dict(a,status=404)])
        def setup(p,items=req):
            rule=payload_plan(p,"json","application/json",items)
            rule["steps"][0]["codec"]["protocol"]=spec
            rule["steps"][0]["headers"]["OData-Version"]="4.01"
            rule["result"]["path"]=[]
            rule["result"]["fields"]={"name":"name"}
        def peer(request):
            self.assertEqual(request.headers.get("OData-Version"),"4.01")
            self.assertEqual(json.loads(request.content),req)
            return httpx.Response(200,json=peer_response)
        with exercise(peer,change=setup) as (app,host,sent):
            result=search(app)
            self.assertEqual(result.status,"partial")
            self.assertEqual(result.data["items"],[b["body"]])
            self.assertEqual(len(sent),1)
        def missing_version(p):
            setup(p)
            del p["reads"][0]["steps"][0]["headers"]["OData-Version"]
        with self.assertRaises(ValueError):
            with exercise(lambda request:self.fail("unversioned OData batch was dispatched"),
                          change=missing_version):
                self.fail("unversioned OData batch was admitted")
        for bad in ([a,a],[b],[dict(b,id="other"),a]):
            with self.assertRaises(ValueError):
                reply("odata-batch",dict(responses=bad),req,spec)
        req["requests"][1]["method"]="DELETE"
        with self.assertRaises(ValueError):
            validate_request(req,spec)
        for version in (None,"4.0","4.02"):
            variant={k:v for k,v in spec.items() if k!="version"}
            if version is not None:
                variant["version"]=version
            with self.subTest(version=version),self.assertRaises(ValueError):
                validate_request(dict(requests=[dict(id="a",method="GET",url="Items")]),variant)

    def test_http_batch(self):
        from test_payload import payload_plan
        from shahab_mcp_core.read_payload import pack, unpack
        opts=dict(boundary="BatchBoundary",targets=[["alpha.example.test","/Items"]])
        mime="multipart/mixed; boundary=BatchBoundary"
        def part(identifier,content):
            return dict(media="application/http",format="text",headers={"Content-ID":identifier},value=content)
        def change(p):
            req=[part(i,"GET /Items HTTP/1.1\r\nHost: alpha.example.test\r\n\r\n") for i in ("a","b")]
            r=payload_plan(p,"multipart",mime,req,opts,
                           dict(format="multipart",media=mime,options=dict(boundary="BatchBoundary",http_ids=["a","b"])))
            r["steps"][0]["url"]="https://alpha.example.test/$batch"
        for bad in ("ok","duplicate","truncated","status"):
            def respond(req):
                self.assertEqual(req.content.count(b"GET /Items HTTP/1.1"),2)
                pieces=[]
                for name in ("b","a"):
                    body=json.dumps({"name":name})
                    status="404 Error" if bad=="status" else "200 OK"
                    size=len(body)+(bad=="truncated")
                    pieces.append(part("a" if bad=="duplicate" else name,
                             f"HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {size}\r\n\r\n{body}"))
                return httpx.Response(200,headers={"content-type":mime},content=pack("multipart",pieces,opts))
            with self.subTest(bad=bad),exercise(respond,change=change) as (a,h,sent):
                if bad=="ok":
                    self.assertEqual(search(a).data["items"],[dict(name="a"),dict(name="b")])
                else:
                    with self.assertRaises(SourceError):
                        search(a)
                self.assertEqual(h.requests,1)

        # OData 4.01 multipart read-only batch uses the same HTTP members,
        # but correlation and status semantics are checked by the OData protocol.
        odata_spec=dict(kind="odata-batch",version="4.01",max_items=2,targets=["/Items"])
        def odata_change(p,req=None):
            req=req or [part(i,"GET /Items HTTP/1.1\r\nHost: alpha.example.test\r\n\r\n") for i in ("a","b")]
            rule=payload_plan(p,"multipart",mime,req,opts,
                              dict(format="multipart",media=mime,options=dict(boundary="BatchBoundary")))
            rule["steps"][0]["url"]="https://alpha.example.test/$batch"
            rule["steps"][0]["codec"]["protocol"]=odata_spec
            rule["steps"][0]["headers"]["OData-Version"]="4.01"
            rule["result"]["path"]=[]
            rule["result"]["fields"]={"name":"name"}
            from shahab_mcp_core.read_plan import representation_bytes
            step=rule["steps"][0]
            body,_,_=representation_bytes(rule,step,{v:rule["filters"][k] for k,v in step["mapping"].items()})
            decoded=unpack("multipart",body,opts,protocol=odata_spec)
            self.assertEqual(decoded,req,repr(decoded))
        def odata_peer(req):
            self.assertEqual(req.headers.get("OData-Version"),"4.01")
            responses=[]
            for identifier in ("b","a"):
                body=(json.dumps({"error":{"code":"missing","message":"not found"}}) if identifier=="b"
                      else json.dumps({"name":identifier}))
                status="404 Error" if identifier=="b" else "200 OK"
                responses.append(part(identifier,
                    f"HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n{body}"))
            return httpx.Response(200,headers={"content-type":mime,"OData-Version":"4.01"},content=pack("multipart",responses,opts))
        odata_request=[part(i,"GET /Items HTTP/1.1\r\nHost: alpha.example.test\r\n\r\n") for i in ("a","b")]
        validate_request(odata_request,odata_spec)
        self.assertEqual(unpack("multipart",pack("multipart",odata_request,opts),opts,protocol=odata_spec),odata_request)
        odata_response=[]
        for i in ("b","a"):
            body=json.dumps({"name":i})
            odata_response.append(part(i,f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n{body}"))
        rows,partial=reply("odata-batch",odata_response,odata_request,odata_spec)
        self.assertEqual(rows,[dict(name="a"),dict(name="b")])
        self.assertFalse(partial)
        from unittest.mock import patch
        from shahab_mcp_core import read_protocol
        original_validate=read_protocol.validate_request
        def observed_validate(value,spec):
            try:return original_validate(value,spec)
            except Exception as exc:raise AssertionError(f"OData request validation value={value!r} spec={spec!r}") from exc
        with patch.object(read_protocol,"validate_request",observed_validate):
            with exercise(odata_peer,change=odata_change) as (app,host,sent):
                result=search(app)
                self.assertEqual(result.status,"partial")
                self.assertEqual(result.data["items"],[dict(name="a")])
                self.assertEqual(len(sent),1)
        def missing_version(p):
            odata_change(p)
            del p["reads"][0]["steps"][0]["headers"]["OData-Version"]
        with self.assertRaises(ValueError):
            with exercise(lambda request:self.fail("unversioned OData batch reached transport"),
                          change=missing_version):
                self.fail("unversioned OData batch passed Host validation")
        change_set=dict(media="multipart/mixed",format="multipart",headers={},value="nested OData change set")
        with self.assertRaises(ValueError):
            with exercise(lambda request:self.fail("unsupported OData change set reached transport"),
                          change=lambda p:odata_change(p,[change_set])):
                self.fail("unsupported OData change set passed Host validation")

    def test_sparql(self):
        from test_payload import payload_plan
        from urllib.parse import parse_qs
        from shahab_mcp_core.read_protocol import sparql_rows
        for query,fmt,media,body,key,expected in [
              ("ASK { ?s ?p ?o }","xml","application/sparql-results+xml",
               b'<sparql xmlns="http://www.w3.org/2005/sparql-results#"><head/><boolean>false</boolean></sparql>',"value","false"),
              ("SELECT ?s WHERE { ?s ?p ?o }","json","application/sparql-results+json",
               b'{"head":{"vars":["s"]},"results":{"bindings":[{"s":{"type":"uri","value":"urn:a"}}]}}',"s","urn:a"),
              ("CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }","rdf","text/turtle",
               b'<urn:a> <urn:b> "x".',"object","x"),
              ("DESCRIBE <urn:a>","rdf","text/turtle",b'<urn:a> <urn:b> "x".',"subject","urn:a")]:
            def change(p):
                decoder=dict(format=fmt,media=media,options=dict(syntax="turtle") if fmt=="rdf" else {})
                r=payload_plan(p,"sparql-form","application/x-www-form-urlencoded",query,decoder=decoder)
                r["steps"][0]["codec"]["protocol"]=dict(kind="sparql",document=query)
                r["result"]["fields"]={key:"name"}
            def answer(req):
                self.assertEqual(parse_qs(req.content.decode()),{"query":[query]})
                return httpx.Response(200,headers={"content-type":media},content=body)
            with self.subTest(fmt=fmt,query=query),exercise(answer,change=change) as (a,h,sent):
                self.assertEqual(search(a).data["items"],[dict(name=expected)])
        with self.assertRaises(ValueError):
            sparql_rows(b'{"boolean":"false"}',"application/sparql-results+json","ASK { ?s ?p ?o }")
