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

    def test_keyset(self):
        from test_payload import payload_plan
        for direction in ("asc","desc"):
            for bad in (None,"repeat","mismatch","missing"):
                start,first,last=(10,20,30) if direction=="asc" else (30,20,10)
                def change(p):
                    r=payload_plan(p,"json","application/json",{"after":{"$field":"position"}})
                    r.update(pages=2,paging=dict(kind="keyset",key="code",field="position",order=direction,
                             start=start,source=dict(kind="json",path=["next"])))
                    r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="integer")
                def respond(req):
                    self.assertEqual(json.loads(req.content)["after"],start if len(sent)==1 else first)
                    number=first if len(sent)==1 or bad=="repeat" else last
                    obj={"data":{"فهرست":[{"کد":str(number)}]}}
                    if bad!="missing":
                        obj["next"]=(first+(bad=="mismatch")) if len(sent)==1 else None
                    return httpx.Response(200,json=obj)
                with self.subTest(direction=direction,bad=bad),exercise(respond,change=change) as (a,h,sent):
                    if bad in ("repeat","mismatch"):
                        with self.assertRaises(SourceError):
                            search(a)
                    elif bad=="missing":
                        self.assertEqual(search(a).status,"partial")
                    else:
                        result=search(a)
                        self.assertEqual([x["code"] for x in result.data["items"]],[str(first),str(last)])
                    self.assertEqual(len(sent),1 if bad in ("missing","mismatch") else 2)

    def test_partition(self):
        for bad in (None,"flag","site","duplicate","value"):
            def change(p):
                r=configure(p,"json","consecutive")
                p["version"]=4
                top="alpha.example.test"
                r.update(resources=DEFAULT.copy(),cookies=dict(slot=dict(name="sid",path="/",origin=top,
                         partition=top,domain=None,http_only=True,same_site="Strict")))
                r["steps"][0]["set"]=["slot"]
                r["steps"][1]["send"]=["slot"]
                return r
            def answer(req):
                if req.url.path=="/prepare":
                    raw="sid=value12; Path=/; Secure; HttpOnly; SameSite=Strict; Partitioned"
                    raw={None:raw,"flag":raw.removesuffix("; Partitioned"),"site":raw.replace("Strict","None"),
                         "duplicate":raw+"; Partitioned","value":raw+"=yes"}[bad]
                    return httpx.Response(200,headers={"Set-Cookie":raw},json={"key":"seed_nonce"})
                self.assertEqual(req.headers["cookie"],"sid=value12")
                return httpx.Response(200,json={"data":{"فهرست":[{"کد":"safe"}]}})
            with self.subTest(bad=bad),exercise(answer,change=change) as (a,h,sent):
                if bad:
                    with self.assertRaises(SourceError):
                        search(a)
                else:
                    self.assertEqual(search(a).status,"ok")
                self.assertEqual(len(sent),1 if bad else 2)
        def wrong(p):
            change(p)["cookies"]["slot"]["partition"]="other.invalid"
        with self.assertRaises(ValueError),exercise(answer,change=wrong):
            self.fail()

    def test_classification(self):
        for label,output,denied in (("PUBLIC","7",False),("SECRET","7",True),
                                    ("INTERNAL","B7",False),(None,"7",True)):
            def change(p):
                r=configure(p,"json","consecutive")
                p["version"]=4
                r["resources"]=DEFAULT.copy()
                b=r["steps"][-1]["bindings"][0]
                if label:
                    b["class"]=label
                if label=="PUBLIC":
                    b["schema"]=dict(type="string",enum=["7"])
            def answer(req):
                if req.url.path=="/prepare":
                    return httpx.Response(200,json={"key":"7"})
                return httpx.Response(200,json={"data":{"فهرست":[{"کد":output}]}})
            with self.subTest(label=label),exercise(answer,change=change) as (a,h,sent):
                if denied:
                    with self.assertRaises(SourceError):
                        search(a)
                else:
                    result=search(a)
                    self.assertEqual(result.data["items"],[dict(code=output)])
                    if label=="INTERNAL":
                        from hashlib import sha256
                        self.assertNotEqual(result.sources[0]["sha256"],sha256(b'{"key":"7"}').hexdigest())
                        self.assertEqual(result.sources[0]["digest_mode"],"ephemeral_salted_commitment")
        def conflict(p):
            change(p)
            from copy import deepcopy
            step=p["reads"][0]["steps"][-1]
            b=deepcopy(step["bindings"][0])
            b.update(name="another",schema=dict(type="string",enum=["7"]),**{"class":"PUBLIC"})
            step["bindings"].append(b)
            step["codec"]["schema"]["properties"]["another"]=dict(type="string")
        with self.assertRaises(ValueError),exercise(answer,change=conflict):
            self.fail()

    def test_browser_dependent(self):
        from pathlib import Path
        from hashlib import sha256
        from shahab_mcp_core.read_plan import extract
        root=Path(__file__).parent
        raw=(root/"form_dependent.html").read_bytes()
        ref=json.loads((root/"dependent_oracle.json").read_bytes())
        self.assertEqual(ref["sha256"],sha256(raw).hexdigest())
        dom=BeautifulSoup(raw.decode(),"html.parser")
        source=dict(kind="state",id="catalog",path=["P",0,"code"])
        codec=dict(kind="ordered",schema={},charset="utf-8",pairs=[
            dict(name="province",field="province"),dict(name="city",field="city"),
            dict(name="pair",join=["province","city"],separator="_")])
        values=dict(province="P",city=extract(source,dom,{},{} )[0])
        from urllib.parse import parse_qsl
        self.assertEqual([list(x) for x in parse_qsl(ordered(codec,values,DEFAULT).decode())],ref["observed"][3])
        dom.find("script",id="catalog").decompose()
        with self.assertRaises(ValueError):
            extract(source,dom,{},{})

    def test_parallel_grants(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from copy import deepcopy
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from test_read_flow import fixture,host,write,load_profile,SourceClient,GenericBankAdapter,FILTERS
        from test_payload import payload_plan
        with TemporaryDirectory() as td:
            root=Path(td)
            p,plan,_,path,profile=fixture(root)
            r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
            other=deepcopy(r)
            other.update(operation="search",contract="second")
            other["steps"][0]["url"]="https://alpha.example.test/second"
            p["reads"].append(other)
            config=json.loads(profile.read_bytes())
            config["read_contracts"]["search"]="second"
            p["profile_sha256"]=host.digest(write(profile,config))
            loaded=load_profile(profile)
            p["requests"]=2
            host.validate(p,plan,loaded.profile,path,profile)
            h=host.Host(p,root/"audit.jsonl",60,loaded=loaded)
            barrier=Barrier(2,timeout=3)
            def run(operation):
                def respond(req):
                    barrier.wait()
                    return httpx.Response(200,json={"data":{"فهرست":[{"کد":req.url.path}]}})
                client=SourceClient(loaded,transport=httpx.MockTransport(respond))
                adapter=GenericBankAdapter(loaded,client=client,authorization_provider=host.Provider(h.channel()))
                return adapter._read_contract(operation,FILTERS).data["items"][0]["code"]
            try:
                with ThreadPoolExecutor(2) as pool:
                    self.assertEqual(list(pool.map(run,["branches","search"])),["/search","/second"])
                with self.assertRaises(SourceError):
                    run("search")
            finally:
                h.close()
            self.assertEqual((h.requests,h.reserved,h.failure),(2,0,None))
