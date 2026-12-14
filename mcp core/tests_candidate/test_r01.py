import unittest
from unittest.mock import patch

import httpx
from test_read_flow import exercise, search, FILTERS, SourceError, SourceClient
from r01_fixture import configure, reply, FORM, TOKEN


class PlanTests(unittest.TestCase):
    def test_combinations(self):
        for kind in ("form","json","multipart","xml","soap11","soap12"):
            for mode in ("single","consecutive","multi"):
                with self.subTest(kind=kind,mode=mode), exercise(reply, kind=kind,
                        change=lambda p:configure(p,kind,mode)) as (a,h,sent):
                    result = search(a)
                    self.assertEqual(result.status,"ok")
                    pages = 2 if kind in ("form","json","multipart") and mode=="multi" else 1
                    self.assertEqual(len(result.data["items"]), pages)
                    self.assertEqual(len(sent), {"single":0,"consecutive":1,"multi":2}[mode]+pages)
                    self.assertEqual(len(result.sources),len(sent))
                    self.assertNotIn(TOKEN,str(result))
                    self.assertFalse(h.flows)
                    self.assertEqual(h.requests,len(sent))

    def test_bad_contract_before_dispatch(self):
        for mutate in (
            lambda r,s:s.update(url="https://other.invalid/search"),
            lambda r,s:s.update(method="PUT"),
            lambda r,s:s["headers"].update(Authorization="forbidden"),
            lambda r,s:s["headers"].update(Origin="https://alpha.example.test\r\nX: bad"),
            lambda r,s:s["bindings"][0].update({"from":"search"}),
            lambda r,s:s.update(id="form"),
            lambda r,s:s["mapping"].update(extra="new"),
            lambda r,s:r["pairs"][0].update(allowed=[["P","X"]]),
            lambda r,s:r["result"].update(fields={"password":"title"}),
            lambda r,s:r.update(pages=21),
            lambda r,s:s["codec"].update(charset="latin1"),
            lambda r,s:s.update(accept="*/*"),
        ):
            def change(p):
                r = configure(p)
                mutate(r,r["steps"][-1])
            with self.subTest(case=mutate.__code__.co_firstlineno), self.assertRaises(ValueError):
                with exercise(reply, change=change):
                    self.fail("policy was accepted")

    def test_no_post(self):
        for case in ("missing","ambiguous","wrong_form","wrong_schema","cookie","expired","domain","path",
                     "insecure","bad_charset","header","ttl","parent","body","query","wrong_session"):
            def change(p):
                r = configure(p)
                if case=="wrong_schema":
                    r["steps"][-1]["bindings"][0]["schema"] = dict(type="string",maxLength=2)
            def respond(req):
                res = reply(req)
                if req.url.path == "/form":
                    if case in ("missing","ambiguous","wrong_form"):
                        body = {"missing":FORM.replace("meta[key]","none"), "ambiguous":FORM*2,
                                "wrong_form":FORM.replace("catalog","absent")}[case]
                        return httpx.Response(200,headers=res.headers,content=body.encode())
                    if case in ("cookie","expired","domain","path","insecure"):
                        res.headers["Set-Cookie"] = {
                            "cookie":"other=wrong; Secure; Path=/", "expired":"sid=value; Secure; Max-Age=0; Path=/",
                            "domain":"sid=value; Domain=example.test; Secure; Path=/",
                            "path":"sid=value; Path=/wrong; Secure", "insecure":"sid=value; Path=/"}[case]
                        res.headers.update({"x-test":"ok"})
                        return httpx.Response(200,headers=res.headers.multi_items()+[
                            ("set-cookie","zone=zone_nonce; Secure; Path=/")],content=res.content)
                    if case=="bad_charset":
                        res.headers["Content-Type"]="text/html; charset=latin-1"
                    if case=="header":
                        res.headers["X-CSRF-Token"]="bad value"
                return res
            original = SourceClient._send_read
            def altered(client,url,op,method,body,mime,accept,headers,*args,**kw):
                if method=="POST":
                    if case=="query":
                        url+="?different=1"
                    if case=="body":
                        body+=b"x"
                    if case in ("parent","wrong_session"):
                        kw["scope"][6 if case=="parent" else 1]="wrong"
                    if case=="ttl":
                        kw["expires"]=1
                return original(client,url,op,method,body,mime,accept,headers,*args,**kw)
            with self.subTest(case=case), exercise(respond,change=change) as (a,h,sent):
                with patch.object(SourceClient,"_send_read",altered), self.assertRaises(SourceError):
                    search(a)
                self.assertFalse(any(req.method=="POST" for req in sent))
                self.assertFalse(h.flows)

    def test_xml_source_and_exact_public_query(self):
        from r01_fixture import binding
        def change(p):
            r=configure(p,"json","consecutive")
            prepare,final=r["steps"]
            prepare["accept"]="application/xml"
            final["bindings"][0]["source"]={"kind":"xml","path":["{urn:q}key"]}
            final["url"]+="?region=east"
            final["bindings"].append(binding("prepare",{"kind":"xml","path":["{urn:q}region"]},
                "region","query",dict(type="string",enum=["east"])))
        for region in ("east","west"):
            def respond(req):
                if req.url.path=="/prepare":
                    return httpx.Response(200,headers={"Content-Type":"application/xml"},
                        content=f'<r xmlns="urn:q"><key>plain_nonce</key><region>{region}</region></r>'.encode())
                self.assertIn(b"plain_nonce",req.content)
                return reply(req)
            with exercise(respond,change=change) as (a,h,sent):
                if region=="east":
                    self.assertEqual(search(a).status,"ok")
                else:
                    with self.assertRaises(SourceError):
                        search(a)
                    self.assertEqual(len(sent),1)

    def test_outcomes_and_progress(self):
        for case in ("empty","unknown","fault","reflected","repeat","stalled","cap","limit","no_cursor"):
            def respond(req):
                if req.method=="GET":
                    return reply(req)
                second=b"cursor_nonce" in req.content
                if case=="fault":
                    return httpx.Response(200,json={"error":"failed"})
                if case=="unknown":
                    return httpx.Response(200,json={"data":{}})
                code=TOKEN if case=="reflected" else "01" if case=="stalled" or not second else "02"
                data={"data":{"فهرست":[] if case=="empty" else [{"کد":code}]}}
                if case!="no_cursor":
                    data["next"]=None if case=="empty" else "cursor_nonce" if not second or case=="repeat" else "new_nonce"
                return httpx.Response(200,json=data)
            with self.subTest(case=case), exercise(respond,change=configure) as (a,h,sent):
                if case in ("unknown","fault","reflected"):
                    with self.assertRaises(SourceError) as caught:
                        search(a)
                    self.assertNotIn(TOKEN,str(caught.exception))
                else:
                    result=a._read_contract("branches",FILTERS,limit=1 if case=="limit" else 50)
                    self.assertEqual(result.status,"not_found" if case=="empty" else "partial")
                    self.assertEqual(len(sent),4 if case in ("repeat","stalled","cap") else 3)

    def test_cleanup_and_charging(self):
        import asyncio
        for outcome in ("timeout","cancel","oversize","redirect","exception"):
            jars=[]
            original=SourceClient.close
            def close(client):
                if client._client:
                    jars.append(client._client.cookies)
                original(client)
            def respond(req):
                if req.url.path=="/form":
                    return reply(req)
                if outcome=="timeout":
                    raise httpx.ReadTimeout("timeout")
                if outcome=="cancel":
                    raise asyncio.CancelledError()
                if outcome=="oversize":
                    return httpx.Response(200,text="z"*4097)
                if outcome=="redirect":
                    return httpx.Response(307,headers={"Location":"/unexpected"})
                raise RuntimeError(TOKEN)
            with self.subTest(outcome=outcome), exercise(respond,change=configure) as (a,h,sent):
                with patch.object(SourceClient,"close",close), self.assertRaises(
                        asyncio.CancelledError if outcome=="cancel" else SourceError):
                    search(a)
                self.assertEqual((len(sent),h.requests,h.reserved,len(h.flows)),(2,2,0,0))
                self.assertEqual(h.used,len(FORM.encode())+(4096 if outcome=="oversize" else 0))
                self.assertTrue(jars and not any(jars))

    def test_form_only_and_html_table(self):
        def change(p):
            r=configure(p,"form","form")
            r["result"]["path"]=["table","results"]
        for body,status in [('<table id="results"><tr><th>عنوان</th></tr><tr><td>الف</td></tr></table>',"ok"),
                            ('<form></form>',"partial")]:
            def respond(req):
                if req.method=="GET":
                    return reply(req)
                return httpx.Response(200,headers={"Content-Type":"text/html"},content=body.encode())
            with exercise(respond,kind="form",change=change) as (a,h,sent):
                self.assertEqual(search(a).status,status)
                self.assertEqual([x.method for x in sent],["GET","POST"])

    def test_isolated_banks_and_sessions(self):
        from concurrent.futures import ThreadPoolExecutor
        from r01_fixture import BASE
        def call(bank):
            def change(p):
                import json
                configure(p)
                p["reads"]=json.loads(json.dumps(p["reads"]).replace(BASE,"https://"+bank+".example.test"))
            def respond(req):
                self.assertEqual(req.url.host,bank+".example.test")
                if req.url.path=="/form":
                    self.assertNotIn("cookie",req.headers)
                    return httpx.Response(200,headers=[("Content-Type","text/html"),("X-CSRF-Token","header_nonce"),
                        ("Set-Cookie",f"sid={bank}_sid; Secure; Path=/"),
                        ("Set-Cookie",f"zone={bank}_zone; Secure; Path=/")],content=FORM.encode())
                self.assertIn(bank+"_zone",req.headers["cookie"])
                if req.url.path=="/nonce":
                    self.assertIn(bank+"_sid",req.headers["cookie"])
                    return httpx.Response(200,text="plain_nonce",headers={"Set-Cookie":f"sid={bank}_new; Secure; Path=/"})
                self.assertIn(bank+"_new",req.headers["cookie"])
                self.assertIn((bank+"_zone").encode(), req.content)
                return httpx.Response(200,json={"data":{"فهرست":[{"کد":"02"}]},"next":None})
            with exercise(respond,change=change,bank=bank) as (a,h,sent):
                self.assertEqual(search(a).status,"ok")
                self.assertEqual(len(sent),3)
                return a.session_id
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(len(set(pool.map(call,("alpha","beta")))),2)

    def test_scope_and_race(self):
        from concurrent.futures import ThreadPoolExecutor
        from test_read_flow import host
        original=host.Provider.bind_step
        def verify(provider,**args):
            for index in range(len(args["scope"])):
                scope=args["scope"].copy()
                scope[index]="changed"
                self.assertFalse(original(provider,**(args|dict(scope=scope))))
            for key in ("body_hash","identity","mime","headers"):
                self.assertFalse(original(provider,**(args|{key:{} if key=="headers" else "0"*64})))
            grant=original(provider,**args)
            self.assertTrue(grant)
            self.assertFalse(original(provider,**args))
            return grant
        with exercise(reply,change=configure) as (a,h,sent), patch.object(host.Provider,"bind_step",verify):
            def attempt(_):
                try:
                    return search(a).status
                except SourceError:
                    return "denied"
            with ThreadPoolExecutor(2) as pool:
                self.assertEqual(sorted(pool.map(attempt,range(2))),["denied","ok"])
            self.assertEqual(h.requests,4)

    def test_actual_binding_expiry_optional_and_budget(self):
        from datetime import timedelta
        from shahab_mcp_core import read_plan
        original=read_plan.request_parts
        for case in ("expiry","budget","optional"):
            def change(p):
                r=configure(p)
                if case=="budget":
                    p["total_bytes"]=4096
                if case=="optional":
                    step=r["steps"][-1]
                    step["bindings"][0].update(optional=True)
                    step["bindings"][0]["source"]["name"]="absent"
            def prepare(*args):
                if case=="expiry" and args[1]["method"]=="POST":
                    clock=a.client._clock
                    args[2][("search","body","meta")]=(TOKEN,(clock()-timedelta(seconds=1)).timestamp())
                return original(*args)
            def respond(req):
                if req.method=="POST":
                    self.assertNotIn(b'"meta"',req.content)
                    return httpx.Response(200,json={"data":{"فهرست":[]},"next":None})
                return reply(req)
            with self.subTest(case=case), exercise(respond,change=change) as (a,h,sent), patch.object(
                    read_plan,"request_parts",prepare):
                if case=="optional":
                    self.assertEqual(search(a).status,"not_found")
                else:
                    with self.assertRaises(SourceError):
                        search(a)
                    self.assertEqual(len(sent),1 if case=="budget" else 2)

    def test_link_and_fault(self):
        def change(p):
            r=configure(p,"form")
            r["paging"]["source"]=dict(kind="link",id="more",url=r["steps"][-1]["url"])
        for href in ("https://alpha.example.test/search","https://alpha.example.test/search?q=x"):
            def respond(req):
                if req.method=="GET":
                    return reply(req)
                if b"position=2" in req.content:
                    return reply(req)
                return httpx.Response(200,headers={"Content-Type":"text/html"},
                    content=reply(req).content+f'<a id="more" href="{href}" data-next="2">next</a>'.encode())
            with exercise(respond,kind="form",change=change) as (a,h,sent):
                if "?" in href:
                    with self.assertRaises(SourceError):
                        search(a)
                    self.assertEqual(len(sent),3)
                else:
                    self.assertEqual(search(a).status,"ok")
                    self.assertEqual(len(sent),4)
        def fault(req):
            return httpx.Response(200,headers={"Content-Type":"application/xml"},
                content=b'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><s:Fault/></s:Body></s:Envelope>')
        with exercise(fault,kind="multipart",change=lambda p:configure(p,"multipart","single")) as (a,h,sent):
            with self.assertRaises(SourceError):
                search(a)
