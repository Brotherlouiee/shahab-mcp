"""R11–R13. Distinct independently scripted pages and dependent requests."""
from copy import deepcopy
import json
import unittest

import httpx
from r01_fixture import binding, configure
from test_payload import payload_plan
from test_read_flow import exercise, search, SourceError
from shahab_mcp_core.read_fields import DEFAULT
from shahab_mcp_core.read_plan import extract
from shahab_mcp_core.read_protocol import incremental_graphql, reply

BASE = "https://alpha.example.test/search"
ERROR = {"message":"unavailable","path":["catalog",1,"name"],
         "locations":[{"line":1,"column":4}], "extensions":{"code":"MISSING"}}
QUERY = "query Catalog($after:String) { catalog(after:$after) { nodes { name } pageInfo { hasNextPage endCursor } } }"


def pages(p):
    variables = {"after":{"$field":"position"}}
    r = payload_plan(p,"json","application/json",
                     dict(operationName="Catalog",query=QUERY,variables=variables))
    codec = r["steps"][0]["codec"]
    codec["schema"]["properties"]["position"] = {"type":["string","null"]}
    codec["protocol"] = dict(kind="graphql",name="Catalog",document=QUERY,max_items=1)
    r.update(pages=4, paging=dict(kind="cursor",field="position",source=dict(
        kind="page_info",path=["catalog","pageInfo"])),
        result=dict(path=["catalog","nodes"],fields={"name":"name"},empty=True))
    return r


class Flow(unittest.TestCase):
    def test_opaque(self):
        for mode in ("complete","empty-last","loop","missing","null","expired","errors"):
            transcript = []
            def respond(req):
                transcript.append(json.loads(req.content))
                page = len(transcript)
                info = dict(hasNextPage=page<3,endCursor=[None,"0001","next:2 /?=",None][page])
                rows = [] if page==2 or (page==3 and mode=="empty-last") else [{"name":str(page)}]
                result = {"data":{"catalog":{"nodes":rows,"pageInfo":info}}}
                if page==2:
                    if mode=="loop":
                        info["endCursor"]="0001"
                    if mode=="missing":
                        del info["endCursor"]
                    if mode=="null":
                        info["endCursor"]=None
                    if mode=="expired":
                        result = {"data":None,"errors":[ERROR]}
                    if mode=="errors":
                        result["errors"]=[ERROR]
                return httpx.Response(200,json=result)

            with self.subTest(mode=mode), exercise(respond, change=pages) as (app,h,sent):
                result = search(app)
                self.assertEqual(result.status,"ok" if mode in ("complete","empty-last") else "partial")
                self.assertEqual(result.data["items"],[{"name":"1"},{"name":"3"}] if mode=="complete" else [{"name":"1"}])
                cursors = [None,"0001"] + (["next:2 /?="] if mode in ("complete","empty-last") else [])
                self.assertEqual(transcript,[dict(query=QUERY,operationName="Catalog",variables={"after":c}) for c in cursors])
                self.assertEqual(h.reserved,0)
                self.assertNotIn("next:2",str(result))

    def test_extraction(self):
        doc = {"a/b":None,"items":[{"id":0},{},{"id":False},{"id":None}]}
        self.assertEqual(extract(dict(kind="pointer",pointer="/a~1b"),doc,{},{}), [None])
        values = extract(dict(kind="jsonpath",query="$.items[*].id"),doc,{}, {})
        self.assertEqual([type(v) for v in values],[int,bool,type(None)])
        self.assertEqual(values,[0,False,None])
        self.assertEqual(extract(dict(kind="jsonpath",query="$.absent"),doc,{},{}),[])

    def test_binding(self):
        for kind in ("jsonpath","header"):
            for bad in (False,True):
                def change(p):
                    r = configure(p,"json","consecutive")
                    r["resources"] = DEFAULT.copy()
                    p["version"] = 4
                    dest = r["steps"][-1]
                    src = dict(kind="jsonpath",query="$.items[*].id") if kind=="jsonpath" else dict(kind="header",name="X-Cursor")
                    schema = {"type":"array","minItems":2,"maxItems":2,"items":{"type":"string"}}
                    dest["bindings"] = [binding("prepare",src,"nonce",schema=schema)]
                    dest["codec"]["schema"]["properties"]["nonce"] = schema
                def respond(req):
                    if req.url.path=="/prepare":
                        values = ["a,b","c"][:1 if bad else 2]
                        return httpx.Response(200,headers=[("X-Cursor",v) for v in values],
                            json={"items":[{"id":v} for v in values]})
                    self.assertEqual(json.loads(req.content)["nonce"],["a,b","c"])
                    return httpx.Response(200,json={"data":{"فهرست":[{"کد":"ok"}]}})
                with self.subTest(kind=kind,bad=bad),exercise(respond,change=change) as (app,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(app)
                    else:
                        self.assertEqual(search(app).status,"ok")
                    self.assertEqual(len(sent),1 if bad else 2)

    def test_links(self):
        query = "?x=1&x=&q=a%26b"
        for mode in ("ordinary","ambiguous","unauthorized"):
            def change(p):
                r = payload_plan(p,"json","application/json",{})
                r.update(pages=2,paging=dict(kind="next_url",key="code",
                         source=dict(kind="http_link"),approved=[BASE,BASE+query]))
            def respond(req):
                link = ("https://other.invalid/" if mode=="unauthorized" else query)
                first = [('Link','</prev>; rel="prev"; title="next, value; n=1"'),
                         ('Link',f'<{link}>; title="a, b; c"; rel="next alternate"')]
                if mode=="ambiguous":
                    first.append(("Link","</bad>; rel=next"))
                return httpx.Response(200,headers=first if len(sent)==1 else [],
                    json={"data":{"فهرست":[{"کد":str(len(sent))}]}})
            with self.subTest(mode=mode),exercise(respond,change=change) as (app,h,sent):
                if mode=="ordinary":
                    self.assertEqual(search(app).data["items"],[{"code":"1"},{"code":"2"}])
                    self.assertEqual([str(req.url) for req in sent],[BASE,BASE+query])
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                    self.assertEqual(len(sent),1)

    def test_patches(self):
        source = [{"data":{"catalog":[{"name":"a"}]},"extensions":{"budget":1},"hasNext":True},
                  {"incremental":[{"path":["catalog",1],"items":[{"name":None}],"errors":[ERROR]}],"hasNext":False}]
        original = deepcopy(source)
        envelope = incremental_graphql(source)
        self.assertEqual(source,original)
        self.assertEqual(envelope,dict(data={"catalog":[{"name":"a"},{"name":None}]},
                                       extensions={"budget":1},errors=[ERROR]))
        self.assertEqual(reply("graphql",envelope,{}),(envelope["data"],True))
        for bad in (dict(path=["catalog",False]),dict(locations=[{"line":0,"column":2}]),dict(extensions=[])):
            with self.assertRaises(ValueError):
                reply("graphql",dict(envelope,errors=[ERROR|bad]),{})
        for key, value in (("hasNext",True), ("incremental",[])):
            with self.assertRaises(ValueError):
                incremental_graphql([source[0],source[1]|{key:value}])
