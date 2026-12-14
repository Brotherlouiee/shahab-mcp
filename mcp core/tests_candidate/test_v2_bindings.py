import json
import unittest
import httpx
from bs4 import BeautifulSoup
from r01_fixture import configure
from test_read_flow import exercise, search, SourceError
from shahab_mcp_core.read_fields import DEFAULT, validate_fields, ordered
from shahab_mcp_core.read_payload import pack
from shahab_mcp_core.read_plan import validate_source, verify_form


class Bindings(unittest.TestCase):
    def test_controls(self):
        doc=BeautifulSoup('<form id="f" action="/search" method="post"><input id="go" type="image" name="map"></form>',"html.parser")
        specs=[dict(name="map",coordinates=[0,25]),dict(name="f",field="flag",transform="boolean"),
               dict(name="n",field="number",transform="integer"),dict(name="q",field="q",transform="trim"),
               dict(name="a",field="place",lookup={"city":["A","B"]}),dict(name="t",join=["q","place"],separator="_")]
        codec=dict(kind="ordered",schema={},pairs=specs,charset="utf-8")
        values=dict(flag=False,number=0,q=" x ",place="city")
        dest=dict(method="POST",url="https://alpha.example.test/search",codec=codec)
        spec={"form":"f","submitter":"go","from":"seed"}
        verify_form(doc,dest["url"],dest,spec)
        validate_fields(codec,values,DEFAULT)
        self.assertEqual(ordered(codec,values,DEFAULT),b"map.x=0&map.y=25&f=false&n=0&q=x&a=A&a=B&t=+x+_city")
        for bad in [dict(flag=0),dict(number=True),dict(place="unknown")]:
            with self.assertRaises(ValueError):
                ordered(codec,values|bad,DEFAULT)
        specs[0]["coordinates"]=[-1,2]
        with self.assertRaises(ValueError):
            validate_fields(codec,values,DEFAULT)
        doc.input["name"]="changed"
        with self.assertRaises(ValueError):
            verify_form(doc,dest["url"],dest,spec)

    def test_extraction(self):
        key="fixture-secret"
        tree={"key":key}
        boundary="ApprovedBoundary"
        multi=pack("multipart",[dict(format="json",media="application/json",headers={"Content-ID":"<key>"},value=tree)],
                   dict(boundary=boundary))
        for media,body,source,decoder in (
            ("application/xml",b"<r><nonce>fixture-secret</nonce></r>",dict(kind="xpath",selector="./nonce"),None),
            ("text/html",b'<meta class="nonce" content="fixture-secret">',dict(kind="css",selector="meta.nonce",attr="content"),None),
            ("text/html",b'<script type="application/json" id="state">{"key":"fixture-secret"}</script>',
                dict(kind="state",id="state",path=["key"]),None),
            ("application/json",b'{"a/b":{"~":"fixture-secret"}}',dict(kind="pointer",pointer="/a~1b/~0"),None),
            ("application/cbor",pack("cbor",tree,{}),dict(kind="decoded",path=["key"]),dict(format="cbor",options={})),
            ("multipart/related",multi,dict(kind="decoded",path=["key"]),
                dict(format="multipart",options=dict(boundary=boundary,part_id="<key>")))):
            for bad in (False,True):
                content_type=media+("; boundary="+boundary if media.startswith("multipart") else "")
                def change(p):
                    r=configure(p,"json","consecutive")
                    p["version"]=4
                    r["resources"]=DEFAULT.copy()
                    first,last=r["steps"]
                    first["accept"]=media
                    if decoder:
                        first["decode"]=dict(decoder,media=content_type)
                    last["bindings"][0].update(source=source,**{"class":"INTERNAL"})
                def answer(req):
                    if req.url.path=="/prepare":
                        return httpx.Response(200,headers={"content-type":content_type},content=b"?" if bad else body)
                    self.assertEqual(json.loads(req.content)["nonce"],key)
                    return httpx.Response(200,json={"data":{"فهرست":[{"کد":"12"}]}})
                with self.subTest(media=media,source=source,bad=bad),exercise(answer,change=change) as (a,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(a)
                    else:
                        result=search(a)
                        self.assertEqual(result.status,"ok")
                        self.assertNotIn(key,str(result)+h.audit.read_text())
                    self.assertEqual(len(sent),1 if bad else 2)

    def test_limits(self):
        for source,mime in ((dict(kind="xpath",selector="//x[1]"),"text/xml"),
                            (dict(kind="css",selector="div *",attr="value"),"text/html")):
            with self.assertRaises(ValueError):
                validate_source(source,dict(accept=mime))
