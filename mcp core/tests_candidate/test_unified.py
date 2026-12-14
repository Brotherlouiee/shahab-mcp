"""Approved synthetic reads. No target addresses or recorded session values."""
from pathlib import Path
import json
import unittest
from urllib.parse import parse_qsl, urlencode

import httpx
from shahab_mcp_core.read_fields import DEFAULT
from test_read_flow import exercise, search, FILTERS, SourceError
from r01_fixture import configure, binding

OBS = json.loads(Path(__file__).with_name("catalogue.json").read_text(encoding="utf8"))
HEADINGS = OBS["headers"]
SAMPLE = [(k,v if v is not None else "synthetic"+str(i)) for i,(k,v) in enumerate(OBS["names"])]
SAMPLE[53] = (SAMPLE[53][0],"N"*128)
FORM = OBS["form"]
STR = {"type":"string"}


def ordered(p, size=0):
    r=configure(p,"form","multi")
    p["version"]=4
    r.update(resources=DEFAULT|dict(fields=512,request=200000,bindings=256,cookies=64,steps=40,pages=50),
             paging=None,pages=1,max_request_bytes=180000)
    first,nonce,last=r["steps"]
    nonce["accept"]="text/html"
    last["bindings"]=[]
    last["mapping"]={k:k for k in FILTERS}
    props=dict.fromkeys(FILTERS,STR)
    specs=[]
    for i,(name,value) in enumerate(SAMPLE):
        if i in (50,51,52,53,54):
            source=dict(kind="plain_html",length=128) if i==53 else dict(kind="html",name=name,form=FORM,attr="value")
            key="f"+str(i)
            last["bindings"].append(binding("nonce" if i==53 else "form",source,key))
            props[key]=STR
            specs.append(dict(name=name,field=key))
        else:
            specs.append(dict(name=name,value=value))
    # Synthetic SDK filters are explicitly mapped to public fields for this fixture.
    for key,index in zip(FILTERS,(17,23,3,8,0)):
        specs[index]=dict(name=SAMPLE[index][0],field=key,lookup={FILTERS[key]:SAMPLE[index][1]})
    props["sort"]=dict(type="string",enum=["asc"])
    for i in range(size):
        specs.append(dict(name=f"آزمون[{i}]日本語",value="🌐"*60))
    schema=dict(type="object",properties=props,additionalProperties=False,required=list(props))
    last["codec"]=dict(kind="ordered",schema=schema,pairs=specs,charset="utf-8")
    r["result"]=dict(path=["table","results"],empty=False,
                     fields=dict(zip(HEADINGS,("id","title","name","city","text","code"))))
    return r


def respond(req):
    from r01_fixture import reply
    if req.url.path=="/form":
        controls="".join(f'<input name="{k}" value="{v}" type="hidden">' for k,v in SAMPLE[50:53])
        form=f'<form id="observe" name="{FORM}">{controls}</form>'
        name,value=SAMPLE[54]
        form+=f'<input form="observe" name="{name}" style="display:none" type="text" value="{value}">'
        return httpx.Response(200,headers=reply(req).headers,content=form.encode())
    if req.url.path=="/nonce":
        return httpx.Response(200,headers={"Content-Type":"text/html; charset=UTF-8",
                                           "Set-Cookie":"sid=rotated; Secure; Path=/"},content=b"N"*128)
    html='<div id="no-more-tables"><table id="results"><tr>'+''.join(f'<th>{k}</th>' for k in HEADINGS)+'</tr>'
    for i in range(20):
        html+='<tr>'+''.join(f'<td>{x}</td>' for x in [i+1,"نمونه","نوع","تهران","شرح","QR"])+'</tr>'
    return httpx.Response(200,headers={"Content-Type":"text/html"},content=(html+'</table></div>').encode())


class Unified(unittest.TestCase):
    def test_observed(self):
        for size in (0,150):
            with exercise(respond,kind="form",change=lambda p:ordered(p,size)) as (a,h,sent):
                result=search(a)
                self.assertEqual(result.status,"ok")
                self.assertEqual(len(result.data["items"]),20)
                self.assertEqual(result.data["items"][19]["id"],"20")
                self.assertEqual([x.method for x in sent],["GET","GET","POST"])
                body=sent[-1].content
                values=parse_qsl(body.decode("ascii"),keep_blank_values=True,strict_parsing=True)
                self.assertEqual(values[:57],SAMPLE)
                self.assertEqual((len(values),len(dict(values))),(57+size,56+size))
                self.assertEqual([v for k,v in values if k=="SearchBtn"],["synthetic55","synthetic56"])
                if size:
                    self.assertGreater(len(body),65536)
                else:
                    self.assertEqual(body,urlencode(SAMPLE).encode())
                self.assertNotIn("synthetic50",str(result))

    def test_denial(self):
        for mode in ("limit","token"):
            def change(p):
                r=ordered(p)
                if mode=="limit":
                    r["max_request_bytes"]=100
            def reject(req):
                if mode=="token" and req.url.path=="/nonce":
                    return httpx.Response(200,headers={"Content-Type":"text/html",
                        "Set-Cookie":"sid=rotated; Secure; Path=/"},content=b"<html>blocked</html>")
                return respond(req)
            with exercise(reject,kind="form",change=change) as (a,h,sent), self.assertRaises(SourceError):
                try:
                    search(a)
                finally:
                    self.assertEqual([r.method for r in sent],["GET","GET"])

    def test_scoped_projection(self):
        def change(p):
            r=ordered(p)
            r["result"]=dict(path=["table","results"],empty=False,version=1,
                fields={"منطقه":"district_name","نشانی":"street_name"},
                schema=dict(type="object",additionalProperties=False,required=["district_name","street_name"],
                            properties=dict(district_name=STR,street_name=STR)))
        body="""<form></form><table id="results"><tr><th rowspan="2">منطقه</th><th colspan="2">مکان</th></tr>
          <tr><th>نشانی</th><th>سایر</th></tr><tr><td rowspan="2">شرق</td><td>الف</td><td>غیرضروری</td></tr>
          <tr><td>ب</td><td>x</td></tr></table>"""
        for prefix in ("",'<input type="password">','<div id="captcha"></div>'):
            def answer(req):
                if req.method=="GET":
                    return respond(req)
                return httpx.Response(200,headers={"Content-Type":"text/html"},content=(prefix+body).encode())
            with exercise(answer,kind="form",change=change) as (a,h,sent):
                result=search(a)
                if prefix:
                    self.assertEqual((result.status,result.data["items"]),("error",[]))
                else:
                    self.assertEqual(result.data["items"],[dict(district_name="شرق",street_name=x) for x in ("الف","ب")])

    def test_expanded_limits(self):
        names=[f"c{i}" for i in range(24)]
        def change(p):
            from copy import deepcopy
            r=ordered(p)
            p.update(requests=60,total_bytes=400000)
            first,nonce,last=r["steps"]
            first["set"]=names
            r["cookies"]=dict.fromkeys(names,"/")
            nonce.update(send=names,set=[])
            last.update(send=names,headers={"Accept-Language":"fa-IR, en;q=0.3"})
            r["steps"]=[first]+[dict(deepcopy(nonce),id=f"fetch{i}") for i in range(16)]+[nonce,last]
            for i in range(50):
                key=f"bind{i}"
                last["bindings"].append(binding("form",{"kind":"meta","name":"code"},key))
                last["codec"]["schema"]["properties"][key]=STR
                last["codec"]["pairs"].append({"field":key,"name":key})
            last.update(accept="application/json")
            last["codec"]["schema"]["properties"]["page"]=STR
            last["codec"]["pairs"].append(dict(name="page",field="page"))
            r.update(pages=26,paging=dict(kind="page",field="page",source=dict(kind="pointer",pointer="/next")),
                     result=dict(fields={"name":"name"},path=["items"],empty=True))
        def answer(req):
            if req.url.path=="/form":
                return httpx.Response(200,headers=[("Content-Type","text/html")]+[
                    ("Set-Cookie",f"{name}=value{name}; Path=/; Secure") for name in names],
                    content=b'<meta name="code" content="marker">'+respond(req).content)
            if req.url.path=="/nonce":
                return httpx.Response(200,headers={"Content-Type":"text/html"},content=b"N"*128)
            self.assertEqual(len(req.headers["cookie"].split(";")),24)
            args=dict(parse_qsl(req.content.decode()))
            self.assertEqual(args["bind49"],"marker")
            page=int(args["page"])
            return httpx.Response(200,json=dict(items=[dict(name=str(page))],next=page+1 if page<26 else None))
        with exercise(answer,kind="form",change=change) as (a,h,sent):
            result=search(a)
            self.assertEqual(result.status,"ok")
            self.assertEqual((len(result.data["items"]),len(sent)),(26,44))
        for key in ("cookies","bindings","steps","pages","fields"):
            def denied(p):
                change(p)
                p["reads"][0]["resources"][key]=3
            with self.subTest(key=key),self.assertRaises(ValueError):
                with exercise(answer,kind="form",change=denied):
                    self.fail("over budget")

    def test_state(self):
        from bs4 import BeautifulSoup
        from shahab_mcp_core.read_plan import extract
        dom=BeautifulSoup('<script id="catalog" type="application/json">{"items":[42]}</script>'
                          '<div id="code" data-id="۱۲"></div>',"html.parser")
        self.assertEqual(extract(dict(kind="state",id="catalog",path=["items",0]),dom,{},{}),[42])
        self.assertEqual(extract(dict(kind="attribute",id="code",name="data-id"),dom,{},{}),["۱۲"])
        dom.script["src"]="external"
        with self.assertRaises(ValueError):
            extract(dict(kind="state",id="catalog",path=[]),dom,{},{})

    def test_submitter(self):
        from bs4 import BeautifulSoup
        from shahab_mcp_core.read_plan import controls,verify_form
        doc=BeautifulSoup(Path(__file__).with_name("form_reference.html").read_bytes(),"html.parser",from_encoding="utf-8")
        dst=dict(method="POST",url="https://alpha.example.test/search",codec={"kind":"ordered"})
        spec=dict(form="q",submitter="go",**{"from":"start"})
        verify_form(doc,"https://alpha.example.test/start",dst,spec)
        expected=[["اهواز","آب"],["legend","ok"],["meta[]","1"],["meta[]","2"],["areas","東"],
                  ["areas","غرب"],["x","on"],["radio","b"],["note","سلام 🌍"],["submit","yes"]]
        actual=[]
        for name in dict.fromkeys(t.get("name") for t in doc.find_all(attrs={"name":True})):
            values=controls(doc,dict(form="q",name=name,attr="submit" if name=="submit" else "value"))
            actual.extend([name,v] for v in values)
        self.assertEqual(actual,expected)
        import hashlib, json
        root = Path(__file__).parent
        oracle = json.loads((root/"form_oracle.json").read_bytes())
        self.assertEqual(oracle["sha256"],hashlib.sha256((root/"form_reference.html").read_bytes()).hexdigest())
        self.assertEqual(oracle["observed"],[dst["url"],dst["method"].lower(),
                         "application/x-www-form-urlencoded",actual])
        doc.button["formaction"]="https://elsewhere.invalid/"
        with self.assertRaises(ValueError):
            verify_form(doc,"https://alpha.example.test/start",dst,spec)

    def test_scoped_origins(self):
        from test_payload import payload_plan
        alpha="alpha.example.test"
        beta="beta.example.test"
        def change(p):
            r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
            r.update(origins=[alpha,beta],cookies={k:dict(name="sid",origin=alpha,path=path,
                domain=domain,http_only=True) for k,path,domain in (("primary","/",alpha),("scoped","/search",None))})
            final=r["steps"][0]
            final.update(send=["scoped","primary"],set=["scoped"])
            def step(i,method,domain):
                return dict(id=i,method=method,url=f"https://{domain}/search",accept="text/plain",
                            codec=None,mapping={},headers={},bindings=[],send=[],set=[])
            first=step("start","GET",alpha)
            first["set"]=["primary","scoped"]
            r["steps"]=[first,step("head","HEAD",beta),step("options","OPTIONS",beta),final]
        def answer(req):
            if req.method=="GET":
                return httpx.Response(200,headers=[("Content-Type","text/plain"),
                    ("Set-Cookie","sid=tokenA; Secure; HttpOnly; Domain=alpha.example.test; Path=/"),
                    ("Set-Cookie","sid=tokenB; Secure; HttpOnly; Path=/search")],content=b"ok")
            if req.method in ("HEAD","OPTIONS"):
                self.assertNotIn("cookie",req.headers)
                return httpx.Response(204)
            self.assertEqual(req.headers["cookie"],"sid=tokenB; sid=tokenA")
            return httpx.Response(200,headers={"Set-Cookie":"sid=; Secure; HttpOnly; Path=/search; Max-Age=0"},
                                  json={"data":{"فهرست":[{"کد":"safe"}]}})
        with exercise(answer,change=change,extra_domains=[beta]) as (a,h,sent):
            self.assertEqual(search(a).status,"ok")
            self.assertEqual([x.method for x in sent],["GET","HEAD","OPTIONS","POST"])
        def leak(p):
            change(p)
            p["reads"][0]["steps"][1]["send"]=["primary"]
        with self.assertRaises(ValueError):
            with exercise(answer,change=leak,extra_domains=[beta]):
                self.fail("leaked scope")

    def test_explicit_transition(self):
        from copy import deepcopy
        from test_payload import payload_plan
        for code in (301,302,303,307,308,429,503):
            retry=code in (429,503)
            for bad in (False,True):
                def change(p):
                    r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
                    first=deepcopy(r["steps"][0])
                    first.update(id="start",on_status=dict(code=code))
                    if retry:
                        first["on_status"].update(repeat_safe=True,max_wait=1)
                    else:
                        first["url"]="https://alpha.example.test/start"
                    if code in (301,302,303):
                        first.update(method="GET",codec=None,mapping={})
                        second=deepcopy(first)
                        second.pop("on_status")
                        second.update(id="confirm",url="https://alpha.example.test/search")
                        r["steps"].insert(0,second)
                    r["steps"].insert(0,first)
                def answer(req):
                    if len(sent)==1:
                        headers={"Retry-After":"120" if bad else "0"} if retry else {
                            "Location":"https://other.invalid/search" if bad else "/search"}
                        return httpx.Response(code,headers=headers)
                    return httpx.Response(200,json={"data":{"فهرست":[{"کد":"safe"}]}})
                with self.subTest(code=code,bad=bad),exercise(answer,change=change) as (a,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(a)
                        self.assertEqual(len(sent),1)
                    else:
                        self.assertEqual(search(a).status,"ok")
                        self.assertEqual(len(sent),3 if code in (301,302,303) else 2)
                        self.assertEqual(h.requests,len(sent))

    def test_provider(self):
        from unittest.mock import patch
        from test_read_flow import host
        from test_payload import payload_plan
        from shahab_mcp_core.authorization import provider_headers
        for kind in ("Basic","Bearer","Digest","API-Key","HMAC","Message-Signature"):
            def change(p):
                r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
                r["steps"][0]["provider"]=kind
            def inject(self,**scope):
                return {k:kind+" synthetic_marker" for k in provider_headers(kind)}
            def answer(req):
                for key in provider_headers(kind):
                    self.assertIn("synthetic_marker",req.headers[key])
                return httpx.Response(200,json={"data":{"فهرست":[{"کد":"safe"}]}})
            with exercise(answer,change=change) as (a,h,sent),patch.object(
                    host.Provider,"local_read_headers",inject,create=True):
                result=search(a)
                self.assertEqual(result.status,"ok")
                self.assertNotIn("synthetic_marker",str(result)+h.audit.read_text())
            with exercise(answer,change=change) as (a,h,sent),self.assertRaises(SourceError):
                try:
                    search(a)
                finally:
                    self.assertEqual(sent,[])

    def test_encoding(self):
        from test_payload import payload_plan
        for name,value in (("utf-16","آب"),("utf-32","🌍"),("windows-1256","تهران"),("iso-8859-1","café"),
                           ("ascii","sample"),("shift_jis","日本"),("euc_jp","日本")):
            mime="text/plain; charset="+name
            def change(p):
                r=payload_plan(p,"text",mime,value,dict(charset=name),dict(format="text",media=mime,options=dict(charset=name)))
                r["result"]["fields"]={"text":"text"}
            def answer(req):
                self.assertEqual(req.content,value.encode(name))
                return httpx.Response(200,headers={"Content-Type":mime},content=value.encode(name))
            with exercise(answer,change=change) as (a,h,sent):
                self.assertEqual(search(a).data["items"],[{"text":value}])

    def test_pinned_page_urls(self):
        from test_payload import payload_plan
        url="https://alpha.example.test/search"
        query="?a=1&a=2&region=%D8%A2"
        for source in (dict(kind="http_link"),dict(kind="json",path=["@odata.nextLink"])):
            for bad in (False,True):
                def change(p):
                    r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
                    r.update(pages=2,paging=dict(kind="next_url",key="code",source=source,
                             approved=[url,url+query]))
                def answer(req):
                    page=len(sent)
                    data={"data":{"فهرست":[{"کد":str(i+1)} for i in range(page)]}}
                    headers={}
                    if page==1:
                        link=query if not bad else "?a=2"
                        if source["kind"]=="http_link":
                            headers["Link"]=f'<{link}>; rel="next"'
                        else:
                            data["@odata.nextLink"]=link
                    return httpx.Response(200,headers=headers,json=data)
                with exercise(answer,change=change) as (a,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(a)
                        self.assertEqual(len(sent),1)
                    else:
                        self.assertEqual(search(a).data["items"],[{"code":"1"},{"code":"2"}])
                        self.assertEqual(str(sent[1].url),url+query)

    def test_wire_quotas(self):
        for key in ("outbound","raw","streams"):
            def change(p):
                r=ordered(p)
                r["quota"]=dict(outbound=300000,raw=30000,streams=3)
                r["quota"][key]=1
            with exercise(respond,kind="form",change=change) as (a,h,sent):
                with self.assertRaises(SourceError):
                    search(a)
                self.assertEqual(len(sent),dict(outbound=2,raw=0,streams=1)[key])
                self.assertFalse(h.active or h.reserved)
