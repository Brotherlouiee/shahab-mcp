"""Finite dimension coverage. Only completed assertions contribute to observed pairs."""
import base64
import itertools
import json
import random
import unittest

import httpx
from hypothesis import given,settings,strategies as st,seed
from shahab_mcp_core.read_payload import pack,unpack,strict_loads
from shahab_mcp_core.read_fields import DEFAULT
from test_payload import ROW,vectors
from test_read_flow import exercise,search,SourceError
from r01_fixture import configure,reply,MEDIA,BASE

MIME={"protobuf":"application/protobuf","avro":"application/avro","arrow":"application/vnd.apache.arrow.stream",
      "msgpack":"application/msgpack","bson":"application/bson","cbor":"application/cbor","cbor-seq":"application/cbor-seq",
      "json":"application/json","decimal":"application/json","text":"text/plain","csv":"text/csv","tsv":"text/tab-separated-values",
      "sse":"text/event-stream","ndjson":"application/x-ndjson","json-seq":"application/json-seq","ini":"text/plain",
      "toml":"application/toml","yaml":"application/yaml","framed":"application/vnd.example"}


def all_vectors():
    from shahab_mcp_core.read_binary import FORMATS
    yield from vectors()
    for kind in sorted(FORMATS):
        yield kind,ROW,dict(fields=["name"])
    for kind in ("html","xhtml","xml"):
        yield kind,"<p>آزمون</p>",{}
    for kind in ("absent","empty"):
        yield kind,None,{}
    yield "bytes",base64.b64encode(b"\x00\xff").decode(),{}


def case(p,vector,fmt,mode):
    kind,value,opts=vector
    r=configure(p,"json","single",fmt)
    p["version"]=4
    r["resources"]=DEFAULT.copy()
    last=r["steps"][-1]
    mime=None if kind=="absent" else MIME.get(kind,{"xml":"application/xml","html":"text/html",
        "xhtml":"application/xhtml+xml"}.get(kind,"application/octet-stream"))
    last["codec"]=dict(kind="payload",format=kind,template=value,media=mime,
                       schema=last["codec"]["schema"],options=opts)
    if mode!="single":
        import copy
        first=copy.deepcopy(last)
        first.update(id="prepare",url=BASE+"/form",method="GET",codec=None,mapping={},accept="text/html")
        if mode=="session":
            first["set"]=["sid","zone"]
            last["send"]=["sid","zone"]
            r["cookies"]={"sid":"/","zone":"/"}
        if mode=="header":
            from r01_fixture import binding
            last["bindings"]=[binding("prepare",dict(kind="header",name="X-CSRF-Token"),"X-CSRF-Token","header")]
        r["steps"].insert(0,first)
    return r


def project_response(req):
    mime=req.headers["accept"]
    if mime=="text/plain":
        return httpx.Response(200,text="سلام")
    if mime=="text/html":
        body='<section id="cards"><div data-row><span data-field="عنوان">نمونه</span></div></section>'
    elif mime=="application/xml":
        body='<catalog xmlns="urn:x"><rows><entry><نام>نمونه</نام></entry></rows></catalog>'
    else:
        return httpx.Response(200,json={"data":{"فهرست":[{"کد":"safe"}]}})
    return httpx.Response(200,headers={"Content-Type":mime},content=body.encode())


def combinations():
    formats=["form","json","multipart","xml"]
    modes=["single","session","header"]
    for i,vector in enumerate(all_vectors()):
        for j,fmt in enumerate(formats):
            yield vector,fmt,modes[(i+j)%len(modes)]


class Composition(unittest.TestCase):
    def test_pairs(self):
        completed=[]
        for vector,fmt,mode in combinations():
            kind,value,opts=vector
            def answer(req):
                if req.method=="GET":
                    if mode=="header":
                        return httpx.Response(200,headers={"Content-Type":"text/html","X-CSRF-Token":"header_nonce"},content=b"<form></form>")
                    return reply(req)
                self.assertEqual(req.content,pack(kind,value,opts))
                self.assertEqual("cookie" in req.headers,mode=="session")
                self.assertEqual("X-CSRF-Token" in req.headers,mode=="header")
                self.assertEqual("content-type" not in req.headers,kind=="absent")
                return project_response(req)
            with self.subTest(kind=kind,fmt=fmt,mode=mode),exercise(answer,
                    change=lambda p:case(p,vector,fmt,mode)) as (a,h,sent):
                result=search(a)
                self.assertEqual(result.status,"ok")
                self.assertEqual(len(result.data["items"]),1)
                self.assertEqual(h.requests,1+(mode!="single"))
                completed.append((kind,MEDIA[fmt],mode))
        axes=[{v[0] for v in all_vectors()},set(MEDIA.values()),{"single","session","header"}]
        observed=0
        for i,j in itertools.combinations(range(3),2):
            expected=set(itertools.product(axes[i],axes[j]))
            self.assertEqual({(v[i],v[j]) for v in completed},expected)
            observed+=len(expected)
        print("UNIFIED PAIRS",observed,"CASES",len(completed))

    @seed(6049610)
    @settings(max_examples=64,deadline=None,database=None)
    @given(st.lists(st.text(max_size=60),min_size=1,max_size=10))
    def test_roundtrip(self,values):
        for kind in ("json","cbor","msgpack","json-seq","ndjson"):
            self.assertEqual(unpack(kind,pack(kind,values,{}),{}),values)

    def test_malformed(self):
        rng=random.Random(6049610)
        for _ in range(128):
            with self.assertRaises(ValueError):
                strict_loads(b"\xff"+rng.randbytes(64))
