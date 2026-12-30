from __future__ import annotations
import datetime
import hashlib
import os
from pathlib import Path
import time
import unittest

from shahab_mcp_core.browser_render import (
    RenderResource, approved_browser_url, render_public_page, safe_response_headers,
    validate_browser_policy,
)

ROOT = "https://example.test/"
DOMAINS = {"example.test"}


def make_policy(executable, sha):
    now = datetime.datetime.now(datetime.UTC)
    return validate_browser_policy({
        "engine": "chromium_cdp_mediated", "executable": str(executable),
        "sha256": sha, "approved_at": (now-datetime.timedelta(seconds=1)).isoformat(),
        "expires_at": (now+datetime.timedelta(minutes=2)).isoformat(),
        "resources": [
            {"url": ROOT, "query": "exact"},
            {"url": ROOT+"public.json", "query": "exact"},
            {"url": ROOT+"api/home", "query": "epoch_millis"},
        ],
    }, ROOT, DOMAINS)


class BrowserPolicyTests(unittest.TestCase):
    def test_cancelled_subresource_is_terminal_but_unrelated_protocol_errors_fail_closed(self):
        import collections
        import io
        import json
        import tempfile
        from unittest.mock import patch
        from shahab_mcp_core.source import SourceError

        class Process:
            def __init__(self, args, **kwargs):
                folder = Path(next(a.split("=", 1)[1] for a in args if a.startswith("--user-data-dir=")))
                (folder/"DevToolsActivePort").write_text("12345\n", encoding="ascii")
                self.done = False
            def poll(self):
                return 0 if self.done else None
            def terminate(self):
                self.done = True
            def wait(self, timeout):
                self.done = True
            def kill(self):
                self.done = True

        class Socket:
            def __init__(self, error, document=False):
                self.queue = collections.deque()
                self.error = error
                self.document = document
                self.actions = []
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return None
            def paused(self, rid, url, kind):
                return {"method":"Fetch.requestPaused","params":{"requestId":rid,
                    "resourceType":kind,"request":{"url":url,"method":"GET","headers":{}}}}
            def send(self, raw):
                d=json.loads(raw)
                method=d["method"]
                params=d["params"]
                response={"id":d["id"],"result":{}}
                if method=="Page.navigate":
                    self.queue.extend([self.paused("root",ROOT,"Document"),
                        self.paused("denied",ROOT+"unapproved.png","Image"),
                        self.paused("allowed",ROOT+"public.json","Fetch"),
                        self.paused("allowed",ROOT+"public.json","Fetch"),
                        {"method":"Page.lifecycleEvent","params":{"loaderId":"L","name":"networkIdle"}}])
                    response["result"]={"loaderId":"L"}
                if method.startswith("Fetch.") and "requestId" in params:
                    rid=params["requestId"]
                    self.actions.append((method,rid))
                    if rid==("root" if self.document else "denied"):
                        response={"id":d["id"],"error":self.error}
                if method=="Runtime.evaluate":
                    response["result"]={"result":{"value":json.dumps({"url":ROOT,"text":"retained projection","links":[]})}}
                self.queue.append(response)
            def recv(self, timeout):
                return json.dumps(self.queue.popleft())

        class Opener:
            def open(self, *args, **kwargs):
                return io.BytesIO(b'[{"type":"page","webSocketDebuggerUrl":"ws://127.0.0.1:12345/devtools/page/test"}]')

        with tempfile.TemporaryDirectory() as tmp:
            exe=(Path(tmp)/"fake-browser.exe").resolve()
            exe.write_bytes(b"fake-binary")
            policy=make_policy(exe,hashlib.sha256(exe.read_bytes()).hexdigest())
            for error,document,accepted in [
                ({"code":-32602,"message":"Invalid InterceptionId."},False,True),
                ({"code":-32602,"message":"Invalid parameters"},False,False),
                ({"code":-32602,"message":"Invalid InterceptionId."},True,False),
            ]:
                with self.subTest(error=error, document=document):
                    ws=Socket(error,document)
                    calls=[]
                    def loader(url,kind):
                        calls.append(url)
                        return RenderResource(200,b"<html><body>test</body></html>",
                                              (("content-type","text/html"),))
                    with patch("shahab_mcp_core.browser_render.subprocess.Popen",Process), \
                         patch("shahab_mcp_core.browser_render.urllib.request.build_opener",return_value=Opener()), \
                         patch("websockets.sync.client.connect",return_value=ws):
                        if accepted:
                            x=render_public_page(ROOT,policy,root=ROOT,domains=DOMAINS,
                                deadline=time.monotonic()+30,max_bytes=1000000,loader=loader)
                            self.assertEqual(x.text,"retained projection")
                            self.assertFalse(x.complete)
                            self.assertEqual(calls,[ROOT,ROOT+"public.json"])
                            self.assertIn({"url":ROOT+"unapproved.png","resource_type":"Image",
                                "reason":"browser_request_cancelled","count":1},x.denied_public)
                            self.assertEqual(ws.actions.count(("Fetch.failRequest","denied")),1)
                            self.assertEqual(ws.actions.count(("Fetch.fulfillRequest","allowed")),1)
                        else:
                            with self.assertRaises(SourceError) as cm:
                                render_public_page(ROOT,policy,root=ROOT,domains=DOMAINS,
                                    deadline=time.monotonic()+30,max_bytes=1000000,loader=loader)
                            self.assertEqual(cm.exception.code,"browser_protocol_error")

        # A canceled OPTIONS must not poison an independently authorized
        # GET to the same exact URL, nor may the failed OPTIONS replay.
        api="https://api.example.test/guide"
        domains=DOMAINS|{"api.example.test"}
        class CorsSocket(Socket):
            def send(self,raw):
                d=json.loads(raw);method=d["method"];params=d["params"]
                response={"id":d["id"],"result":{}}
                def paused(rid,verb,headers):
                    return {"method":"Fetch.requestPaused","params":{"requestId":rid,
                        "resourceType":"XHR","request":{"url":api,"method":verb,"headers":headers}}}
                origin="https://example.test"
                options={"origin":origin,"access-control-request-method":"GET",
                         "access-control-request-headers":"x-language"}
                if method=="Page.navigate":
                    self.queue.extend([self.paused("root",ROOT,"Document"),paused("first","OPTIONS",options)])
                    response["result"]={"loaderId":"L"}
                if method.startswith("Fetch.") and "requestId" in params:
                    rid=params["requestId"];self.actions.append((method,rid))
                    if rid=="first" and method=="Fetch.fulfillRequest":
                        self.queue.append({"id":d["id"],"error":{"code":-32602,"message":"Invalid InterceptionId."}})
                        self.queue.extend([paused("independent-get","GET",{"origin":origin,"x-language":"fa"}),
                            paused("obsolete-options","OPTIONS",options),
                            {"method":"Page.lifecycleEvent","params":{"loaderId":"L","name":"networkIdle"}}])
                        return
                if method=="Runtime.evaluate":
                    response["result"]={"result":{"value":json.dumps({"url":ROOT,"text":"rendered","links":[]})}}
                self.queue.append(response)
        with tempfile.TemporaryDirectory() as tmp:
            exe=(Path(tmp)/"fake-browser.exe").resolve();exe.write_bytes(b"fake-binary")
            policy=make_policy(exe,hashlib.sha256(exe.read_bytes()).hexdigest())
            policy["resources"].append({"url":api,"query":"exact"})
            policy["cors_rules"]=[{"url":api,"query":"exact","origin":"https://example.test",
                "header_names":["x-language"],"get_headers":{"x-language":"fa"}}]
            validate_browser_policy(policy,ROOT,domains)
            ws=CorsSocket(None);calls=[]
            def loader(url,kind,binding=None):
                verb=binding["method"] if binding else "GET";calls.append((verb,url))
                if verb=="OPTIONS":
                    return RenderResource(204,b"",(("access-control-allow-origin","https://example.test"),
                        ("access-control-allow-methods","GET"),("access-control-allow-headers","x-language")))
                return RenderResource(200,b"<html><body>test</body></html>",(("content-type","text/html"),))
            with (patch("shahab_mcp_core.browser_render.subprocess.Popen",Process),
                  patch("shahab_mcp_core.browser_render.urllib.request.build_opener",return_value=Opener()),
                  patch("websockets.sync.client.connect",return_value=ws)):
                result=render_public_page(ROOT,policy,root=ROOT,domains=domains,
                    deadline=time.monotonic()+30,max_bytes=1000000,loader=loader)
                self.assertEqual(calls,[("GET",ROOT),("OPTIONS",api),("GET",api)])
                self.assertIn(("Fetch.fulfillRequest","independent-get"),ws.actions)
                self.assertIn(("Fetch.failRequest","obsolete-options"),ws.actions)
                self.assertFalse(result.complete)

    def test_exact_and_timestamp_only(self):
        now = time.time()
        rules = [{"url": ROOT, "query": "exact"}, {"url": ROOT+"api/home", "query": "epoch_millis"}]
        self.assertTrue(approved_browser_url(ROOT, rules, ROOT, DOMAINS, now-1, now+5))
        self.assertTrue(approved_browser_url(ROOT+f"api/home?{int(now*1000)}", rules, ROOT, DOMAINS, now-1, now+5))
        for url in (ROOT+"other", ROOT+"api/home?token=secret", ROOT+"api/home?0",
                    ROOT+"api/home?"+str(int(now*1000))+"&token=bad", "https://127.0.0.1/",
                    "http://example.test/", "https://other.test/", ROOT+"api/home?9999999999999"):
            self.assertFalse(approved_browser_url(url, rules, ROOT, DOMAINS, now-1, now+5), url)

    def test_safe_response_headers_are_not_fabricated_and_never_transfer_cookie(self):
        self.assertEqual(safe_response_headers([("Content-Type","application/json"),
            ("Set-Cookie","private"),("Authorization","private"),("Content-Encoding","gzip"),
            ("Access-Control-Allow-Origin","https://example.test"),("X-Injected","bad")]),
            (("Content-Type","application/json"),("Access-Control-Allow-Origin","https://example.test")))

    @unittest.skipUnless(os.environ.get("SHAHAB_BROWSER_TEST_EXE"), "explicit local Chromium test binary not selected")
    def test_real_isolated_chromium_render_and_unauthorized_request_denial(self):
        exe = Path(os.environ["SHAHAB_BROWSER_TEST_EXE"]).resolve()
        with exe.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        policy = make_policy(exe, digest)
        calls = []
        html = b"""<html><body><div id="out">shell</div><a href="/guide">Guide</a>
        <script>
        fetch("/public.json").then(r=>r.json()).then(x=>document.querySelector("#out").textContent=x.title);
        fetch("https://other.test/private").catch(()=>{});
        fetch("https://127.0.0.1/private").catch(()=>{});
        fetch("/public.json",{method:"POST",body:"no"}).catch(()=>{});
        </script></body></html>"""
        def loader(url, kind):
            calls.append((url,kind))
            if url == ROOT:
                return RenderResource(200,html,(("Content-Type","text/html; charset=utf-8"),))
            if url == ROOT+"public.json":
                return RenderResource(200,b'{"title":"rendered fixture"}',(("Content-Type","application/json"),))
            self.fail("unexpected loader entry: "+url)
        result=render_public_page(ROOT,policy,root=ROOT,domains=DOMAINS,
                                 deadline=time.monotonic()+30,max_bytes=1_000_000,loader=loader)
        self.assertIn("rendered fixture",result.text)
        self.assertEqual([x[0] for x in calls],[ROOT,ROOT+"public.json"])
        self.assertEqual(result.links[0]["url"],ROOT+"guide")
        self.assertGreaterEqual(result.denied_count,3)


    @unittest.skipUnless(os.environ.get("SHAHAB_BROWSER_TEST_EXE"), "explicit local Chromium test binary not selected")
    def test_actual_renderer_uses_existing_host_reservations_and_raw_hashes(self):
        import json
        import tempfile
        import httpx
        from shahab_mcp_core.profile import SiteProfile, LoadedSiteProfile, RuntimeConfig
        from shahab_mcp_core.source import SourceClient
        from shahab_mcp_core.discovery import SiteDiscoveryAdapter
        from shahab_mcp_core.contracts import BROWSER_DISCOVERY_TOOLS
        from test_host_authority import Host
        exe = Path(os.environ["SHAHAB_BROWSER_TEST_EXE"]).resolve()
        with exe.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        browser = make_policy(exe, digest)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            profile = SiteProfile(site_id="example_site",site_name="Example",official_domains=["example.test"],
                base_url=ROOT, runtime=RuntimeConfig(evidence_dir="evidence",state_dir="state",cache_ttl_seconds=0),
                browser_render=browser)
            loaded = LoadedSiteProfile(profile,root/"site.json",root)
            expires=(datetime.datetime.now(datetime.UTC)+datetime.timedelta(seconds=60)).isoformat()
            host=Host(dict(version=1,run_id="browser-test",mode="live",bank_id="example_site",seconds=60,
                expires=expires,requests=12,total_bytes=100000000,response_bytes=20000000,
                domains=["example.test"],seeds=[ROOT],reads=[],redirects=[],cache=[],replay=[],
                discovery_scope={"root":ROOT,"mode":"observed_public_get","browser_render":browser}),
                root/"audit.jsonl",60,loaded=loaded)
            context=("site_browser","example_site","render_page",None,"browser-test",1)
            self.assertFalse(host.browser_allowed(ROOT+"public.json",1000000,1,owner="worker",context=context))
            self.assertFalse(host.browser_allowed(ROOT+"private",1000000,1,owner="worker",context=context))
            calls=[]
            def dispatch(req):
                uri=str(req.url); calls.append(uri)
                if uri == ROOT:
                    return httpx.Response(200,headers={"content-type":"text/html; charset=utf-8"},content=b"<html><body><div id='out'>shell</div><script>fetch('/public.json',{headers:{apikey:''}}).then(r=>r.json()).then(x=>document.querySelector('#out').textContent=x.title);fetch('/public.json',{headers:{apikey:'fixture-not-real'}}).catch(()=>{});</script></body></html>")
                if uri == ROOT+"public.json":
                    self.assertNotIn("apikey",req.headers)
                    return httpx.Response(200,headers={"content-type":"application/json"},json={"title":"verified source"})
                self.fail(uri)
            source=SourceClient(loaded,transport=httpx.MockTransport(dispatch))
            class Provider:
                deadline=time.monotonic()+50
                def reserve_dispatch(self, **args): return host.handle("worker","reserve",dict(args,deadline_seconds=1),catalog_context=context)
                def record_response_bytes(self, token,count): return host.handle("worker","record",dict(token=token,count=count))
                def settle_dispatch(self, token,**kw): return host.handle("worker","settle",dict(token=token,**kw))
                def authorize_redirect(self,**kw): return False
                def authorize_cache(self,**kw): return False
                def authorize_replay(self,**kw): return False
            try:
                adapter=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=Provider(),tool_specs=BROWSER_DISCOVERY_TOOLS)
                result=adapter.call("render_page",{})
                self.assertIn("verified source", str(result.data), result.model_dump())
                self.assertEqual(calls,[ROOT,ROOT+"public.json"])
                self.assertEqual(host.requests,2)
                self.assertFalse(host.active)
                self.assertEqual(host.reserved,0)
                digest=result.data["projection_sha256"]
                raw=(root/"evidence"/"rendered"/(digest+".json")).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
                self.assertEqual(json.loads(raw)["source_sha256"],[x["sha256"] for x in result.sources])
            finally:
                source.close()

    @unittest.skipUnless(os.environ.get("SHAHAB_BROWSER_TEST_EXE"), "explicit local Chromium test binary not selected")
    def test_static_graph_without_manual_resource_list_uses_same_host(self):
        import json
        import tempfile
        import httpx
        from shahab_mcp_core.profile import SiteProfile, LoadedSiteProfile, RuntimeConfig
        from shahab_mcp_core.source import SourceClient
        from shahab_mcp_core.discovery import SiteDiscoveryAdapter
        from shahab_mcp_core.contracts import BROWSER_DISCOVERY_TOOLS
        from test_host_authority import Host
        exe = Path(os.environ["SHAHAB_BROWSER_TEST_EXE"]).resolve()
        with exe.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        browser = make_policy(exe, digest)
        browser["resources"]=[{"url":ROOT,"query":"exact"}]
        browser["observed_static"]={"origins":["https://example.test"]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            profile = SiteProfile(site_id="example_site",site_name="Example",official_domains=["example.test"],
                base_url=ROOT, runtime=RuntimeConfig(evidence_dir="evidence",state_dir="state",cache_ttl_seconds=0),
                browser_render=browser)
            loaded = LoadedSiteProfile(profile,root/"site.json",root)
            expires=(datetime.datetime.now(datetime.UTC)+datetime.timedelta(seconds=60)).isoformat()
            host=Host(dict(version=1,run_id="browser-test",mode="live",bank_id="example_site",seconds=60,
                expires=expires,requests=12,total_bytes=100000000,response_bytes=20000000,
                domains=["example.test"],seeds=[ROOT],reads=[],redirects=[],cache=[],replay=[],
                discovery_scope={"root":ROOT,"mode":"observed_public_get","browser_render":browser}),
                root/"audit.jsonl",60,loaded=loaded)
            context=("site_browser","example_site","render_page",None,"browser-test",1)
            self.assertFalse(host.browser_allowed(ROOT+"public.json",1000000,1,owner="worker",context=context))
            self.assertFalse(host.browser_allowed(ROOT+"private",1000000,1,owner="worker",context=context))
            calls=[]
            def dispatch(req):
                uri=str(req.url); calls.append(uri)
                if uri == ROOT:
                    return httpx.Response(200,headers={"content-type":"text/html; charset=utf-8"},content=b"<html><head><link rel='stylesheet' href='/main.css'></head><body><div id='out'>shell</div><script type='module' src='/app.js'></script></body></html>")
                fixtures={"app.js":("application/javascript",b"import {title} from './module.js';document.querySelector('#out').textContent=title;history.replaceState({},'', '/rendered');fetch('/private/secret.js').catch(()=>{});fetch('/unobserved.js').catch(()=>{});"),
                          "module.js":("application/javascript",b"export const title='verified source';"),
                          "main.css":("text/css",b"@import url('/theme.css');"),
                          "theme.css":("text/css",b"body{color:#123456}")}
                key=uri.removeprefix(ROOT)
                if key in fixtures:
                    mime,body=fixtures[key];return httpx.Response(200,headers={"content-type":mime},content=body)
                self.fail(uri)
            source=SourceClient(loaded,transport=httpx.MockTransport(dispatch))
            class Provider:
                deadline=time.monotonic()+50
                def reserve_dispatch(self, **args): return host.handle("worker","reserve",dict(args,deadline_seconds=1),catalog_context=context)
                def record_response_bytes(self, token,count): return host.handle("worker","record",dict(token=token,count=count))
                def settle_dispatch(self, token,**kw): return host.handle("worker","settle",dict(token=token,**kw))
                def authorize_redirect(self,**kw): return False
                def authorize_cache(self,**kw): return False
                def authorize_replay(self,**kw): return False
            try:
                adapter=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=Provider(),tool_specs=BROWSER_DISCOVERY_TOOLS)
                result=adapter.call("render_page",{})
                self.assertIn("verified source", str(result.data), result.model_dump())
                self.assertEqual(set(calls),{ROOT,ROOT+"app.js",ROOT+"module.js",ROOT+"main.css",ROOT+"theme.css"})
                self.assertEqual(len(calls),5)
                self.assertEqual(result.data["url"],ROOT+"rendered")
                self.assertFalse(host.browser_allowed(ROOT+"module.js",1000000,1,owner="worker",context=("site_browser","example_site","render_page",None,"browser-test",2)))
                self.assertIn("browser_static_dependency_authorized",(root/"audit.jsonl").read_text())
                self.assertTrue(any(x["url"]==ROOT+"unobserved.js" and x["resource_type"] in ("Fetch","XHR") for x in result.coverage["denied_public_resources"]))
                self.assertFalse(any("private/secret" in x["url"] for x in result.coverage["denied_public_resources"]))
                self.assertEqual(host.requests,5)
                self.assertFalse(host.active)
                self.assertEqual(host.reserved,0)
                digest=result.data["projection_sha256"]
                raw=(root/"evidence"/"rendered"/(digest+".json")).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
                self.assertEqual(json.loads(raw)["source_sha256"],[x["sha256"] for x in result.sources])
            finally:
                source.close()

    def test_credential_name_without_value_is_not_authentication(self):
        from shahab_mcp_core.browser_render import _has_credential_values
        self.assertFalse(_has_credential_values({"apikey":"","Authorization":" ","cookie":""}))
        for name in ("apikey","x-api-key","authorization","cookie","x-authentication-token"):
            self.assertTrue(_has_credential_values({name:"fixture-not-a-real-key"}))
        self.assertTrue(_has_credential_values({"apikey":"undefined"}))
        self.assertFalse(_has_credential_values({"x-language":"fa"}))

    def test_cors_binding_is_exact_and_never_authorizes_credentials_or_post(self):
        from shahab_mcp_core.browser_render import cors_binding, cors_dispatch_headers
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            exe=(Path(tmp)/"chrome").resolve()
            policy=make_policy(exe,"a"*64)
            api="https://api.example.test/guide"
            domains=DOMAINS|{"api.example.test"}
            policy["resources"].append({"url":api,"query":"exact"})
            rule={"url":api,"query":"exact","origin":"https://example.test",
                  "header_names":["x-language"],"get_headers":{"x-language":"fa"}}
            policy["cors_rules"]=[rule]
            validate_browser_policy(policy,ROOT,domains)
            pre={"origin":rule["origin"],"access-control-request-method":"GET",
                 "access-control-request-headers":"X-Language"}
            binding=cors_binding(policy,api,"OPTIONS",pre,ROOT,domains)
            self.assertEqual(cors_dispatch_headers(policy,api,"OPTIONS",binding,ROOT,domains),
                {"Origin":"https://example.test","Access-Control-Request-Method":"GET",
                 "Access-Control-Request-Headers":"x-language"})
            self.assertIsNone(cors_binding(policy,api,"OPTIONS",{**pre,"access-control-request-method":"POST"},ROOT,domains))
            self.assertIsNone(cors_binding(policy,api+"/other","OPTIONS",pre,ROOT,domains))
            self.assertIsNone(cors_dispatch_headers(policy,api,"OPTIONS",{**binding,"origin":"https://other.test"},ROOT,domains))
            get={"origin":rule["origin"],"x-language":"fa"}
            bound=cors_binding(policy,api,"GET",get,ROOT,domains)
            self.assertEqual(cors_dispatch_headers(policy,api,"GET",bound,ROOT,domains),{"Origin":rule["origin"],"x-language":"fa"})
            self.assertIsNone(cors_binding(policy,api,"GET",{**get,"apikey":"never-used"},ROOT,domains))
            self.assertIsNone(cors_binding(policy,api,"GET",{**get,"x-language":"en"},ROOT,domains))
            self.assertIsNone(cors_binding(policy,api,"POST",get,ROOT,domains))
            rule["header_names"]=["apikey"];rule["get_headers"]={"apikey":"must-not-be-used"}
            with self.assertRaises(ValueError):validate_browser_policy(policy,ROOT,domains)
            rule["get_headers"]=None
            validate_browser_policy(policy,ROOT,domains)
            self.assertIsNotNone(cors_binding(policy,api,"OPTIONS",{**pre,"access-control-request-headers":"apikey"},ROOT,domains))
            self.assertIsNone(cors_binding(policy,api,"GET",{"origin":rule["origin"],"apikey":"never-used"},ROOT,domains))

    @unittest.skipUnless(os.environ.get("SHAHAB_BROWSER_TEST_EXE"), "explicit local Chromium test binary not selected")
    def test_real_chromium_cors_options_and_get_are_separate_host_accounted_requests(self):
        import json
        import tempfile
        import httpx
        from shahab_mcp_core.profile import SiteProfile, LoadedSiteProfile, RuntimeConfig
        from shahab_mcp_core.source import SourceClient
        from shahab_mcp_core.discovery import SiteDiscoveryAdapter
        from shahab_mcp_core.contracts import BROWSER_DISCOVERY_TOOLS
        from test_host_authority import Host
        exe=Path(os.environ["SHAHAB_BROWSER_TEST_EXE"]).resolve()
        browser=make_policy(exe,hashlib.sha256(exe.read_bytes()).hexdigest())
        api="https://api.example.test/guide"
        domains=DOMAINS|{"api.example.test"}
        browser["resources"]=[{"url":ROOT,"query":"exact"},{"url":api,"query":"exact"}]
        browser["cors_rules"]=[{"url":api,"query":"exact","origin":"https://example.test",
            "header_names":["x-language"],"get_headers":{"x-language":"fa"}}]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            profile=SiteProfile(site_id="example_site",site_name="Example",official_domains=sorted(domains),
                base_url=ROOT,runtime=RuntimeConfig(evidence_dir="evidence",state_dir="state",cache_ttl_seconds=0),
                browser_render=browser)
            loaded=LoadedSiteProfile(profile,root/"site.json",root)
            expires=(datetime.datetime.now(datetime.UTC)+datetime.timedelta(seconds=60)).isoformat()
            host=Host(dict(version=1,run_id="browser-cors",mode="live",bank_id="example_site",seconds=60,
                expires=expires,requests=12,total_bytes=100000000,response_bytes=20000000,
                domains=sorted(domains),seeds=[ROOT],reads=[],redirects=[],cache=[],replay=[],
                discovery_scope={"root":ROOT,"mode":"observed_public_get","browser_render":browser}),
                root/"audit.jsonl",60,loaded=loaded)
            context=("site_browser","example_site","render_page",None,"browser-cors",1)
            pre={"method":"OPTIONS","origin":"https://example.test","header_names":["x-language"]}
            self.assertFalse(host.browser_allowed(api,1000000,1,owner="worker",context=context,verb="OPTIONS",browser_cors=pre))
            calls=[]
            def dispatch(req):
                calls.append((req.method,str(req.url)))
                self.assertFalse("cookie" in req.headers or "authorization" in req.headers or "apikey" in req.headers)
                if str(req.url)==ROOT:
                    return httpx.Response(200,headers={"content-type":"text/html; charset=utf-8"},content=b"<html><body><div id='out'>shell</div><script>fetch('https://api.example.test/guide',{headers:{'X-Language':'fa'}}).then(r=>r.json()).then(x=>document.querySelector('#out').textContent=x.title);fetch('https://api.example.test/other',{headers:{'X-Language':'fa'}}).catch(()=>{});</script></body></html>")
                self.assertEqual(str(req.url),api)
                self.assertEqual(req.headers["origin"],"https://example.test")
                if req.method=="OPTIONS":
                    self.assertEqual(req.headers["access-control-request-method"],"GET")
                    self.assertEqual(req.headers["access-control-request-headers"],"x-language")
                    return httpx.Response(204,headers={"access-control-allow-origin":"https://example.test",
                        "access-control-allow-methods":"GET","access-control-allow-headers":"x-language"})
                self.assertEqual(req.method,"GET")
                self.assertEqual(req.headers["x-language"],"fa")
                return httpx.Response(200,headers={"content-type":"application/json",
                    "access-control-allow-origin":"https://example.test"},json={"title":"cors verified"})
            source=SourceClient(loaded,transport=httpx.MockTransport(dispatch))
            class Provider:
                deadline=time.monotonic()+50
                def reserve_dispatch(self,**args):return host.handle("worker","reserve",dict(args,deadline_seconds=1),catalog_context=context)
                def record_response_bytes(self,token,count):return host.handle("worker","record",dict(token=token,count=count))
                def settle_dispatch(self,token,**kw):return host.handle("worker","settle",dict(token=token,**kw))
                def authorize_redirect(self,**kw):return False
                def authorize_cache(self,**kw):return False
                def authorize_replay(self,**kw):return False
            try:
                result=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=Provider(),tool_specs=BROWSER_DISCOVERY_TOOLS).call("render_page",{})
                self.assertIn("cors verified",str(result.data),result.model_dump())
                self.assertEqual(calls,[("GET",ROOT),("OPTIONS",api),("GET",api)])
                self.assertEqual([r["method"] for r in result.sources],["GET","OPTIONS","GET"])
                self.assertEqual(result.sources[1]["status_code"],204)
                self.assertEqual(result.sources[1]["response_bytes"],0)
                events=[json.loads(line) for line in (root/"audit.jsonl").read_text().splitlines()]
                reserves=[x for x in events if x["event"]=="reserved"]
                self.assertEqual(reserves[1]["browser_cors_sha256"],result.sources[1]["request_sha256"])
                self.assertEqual(reserves[2]["browser_cors_sha256"],result.sources[2]["request_sha256"])
                self.assertFalse(host.active)
                self.assertEqual(host.reserved,0)
            finally:source.close()

    def test_public_client_binding_uses_only_public_identifier_fields_and_hash(self):
        import tempfile
        from shahab_mcp_core.browser_render import cors_binding,cors_dispatch_headers
        with tempfile.TemporaryDirectory() as tmp:
            policy=make_policy((Path(tmp)/"chrome").resolve(),"a"*64)
            api="https://api.example.test/guide";config=ROOT+"bootstrap.json";domains=DOMAINS|{"api.example.test"}
            policy["resources"] += [{"url":api,"query":"exact"},{"url":config,"query":"exact"}]
            rule={"url":api,"query":"exact","origin":"https://example.test",
                "header_names":["apikey","tenantid","x-language"],"get_headers":{"x-language":"fa"},
                "public_client":{"source_url":config,"fields":{"apikey":["projectId"],"tenantid":["TenantId"]}}}
            policy["cors_rules"]=[rule]
            validate_browser_policy(policy,ROOT,domains)
            raw=b'{"projectId":"fixture-public-app","TenantId":"fixture-public-tenant"}'
            headers={"origin":rule["origin"],"x-language":"fa","apikey":"fixture-public-app","tenantid":"fixture-public-tenant"}
            self.assertIsNone(cors_binding(policy,api,"GET",headers,ROOT,domains))
            binding=cors_binding(policy,api,"GET",headers,ROOT,domains,{config:raw})
            self.assertNotIn("fixture-public-app",str(binding))
            self.assertEqual(binding["public_client_source"]["sha256"],hashlib.sha256(raw).hexdigest())
            self.assertEqual(cors_dispatch_headers(policy,api,"GET",binding,ROOT,domains,raw),
                {"Origin":rule["origin"],"x-language":"fa","apikey":"fixture-public-app","tenantid":"fixture-public-tenant"})
            self.assertIsNone(cors_dispatch_headers(policy,api,"GET",binding,ROOT,domains,raw+b" "))
            self.assertIsNone(cors_binding(policy,api,"GET",{**headers,"apikey":"forged"},ROOT,domains,{config:raw}))
            self.assertIsNone(cors_binding(policy,api,"GET",{**headers,"authorization":"Bearer forbidden"},ROOT,domains,{config:raw}))
            self.assertIsNone(cors_binding(policy,api,"GET",headers,ROOT,domains,{config:b'{"projectId":"fixture-public-app","projectId":"fixture-public-app","TenantId":"fixture-public-tenant"}'}))
            self.assertIsNone(cors_binding(policy,api,"POST",headers,ROOT,domains,{config:raw}))
            rule["public_client"]["fields"]["apikey"]=["privateToken"]
            with self.assertRaises(ValueError):validate_browser_policy(policy,ROOT,domains)
            rule["public_client"]["fields"]={"authorization":["projectId"],"tenantid":["TenantId"]}
            with self.assertRaises(ValueError):validate_browser_policy(policy,ROOT,domains)
            rule["public_client"]["fields"]={"apikey":["projectId"],"tenantid":["TenantId"]}
            rule["public_client"]["source_url"]=api
            with self.assertRaises(ValueError):validate_browser_policy(policy,ROOT,domains)

    @unittest.skipUnless(os.environ.get("SHAHAB_BROWSER_TEST_EXE"), "explicit local Chromium test binary not selected")
    def test_real_browser_public_client_config_is_same_call_and_not_logged(self):
        import json
        import tempfile
        import httpx
        from shahab_mcp_core.profile import SiteProfile, LoadedSiteProfile, RuntimeConfig
        from shahab_mcp_core.source import SourceClient
        from shahab_mcp_core.discovery import SiteDiscoveryAdapter
        from shahab_mcp_core.contracts import BROWSER_DISCOVERY_TOOLS
        from test_host_authority import Host
        exe=Path(os.environ["SHAHAB_BROWSER_TEST_EXE"]).resolve()
        browser=make_policy(exe,hashlib.sha256(exe.read_bytes()).hexdigest())
        api="https://api.example.test/guide";config=ROOT+"bootstrap.json";domains=DOMAINS|{"api.example.test"}
        browser["resources"]=[{"url":ROOT,"query":"exact"},{"url":config,"query":"exact"},{"url":api,"query":"exact"}]
        browser["cors_rules"]=[{"url":api,"query":"exact","origin":"https://example.test",
            "header_names":["apikey","tenantid","x-language"],"get_headers":{"x-language":"fa"},
            "public_client":{"source_url":config,"fields":{"apikey":["projectId"],"tenantid":["TenantId"]}}}]
        fixture=b'{"projectId":"fixture-public-app","TenantId":"fixture-public-tenant"}'
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            profile=SiteProfile(site_id="example_site",site_name="Example",official_domains=sorted(domains),
                base_url=ROOT,runtime=RuntimeConfig(evidence_dir="evidence",state_dir="state",cache_ttl_seconds=0),
                browser_render=browser)
            loaded=LoadedSiteProfile(profile,root/"site.json",root)
            expires=(datetime.datetime.now(datetime.UTC)+datetime.timedelta(seconds=60)).isoformat()
            host=Host(dict(version=1,run_id="browser-public-client",mode="live",bank_id="example_site",seconds=60,
                expires=expires,requests=12,total_bytes=100000000,response_bytes=20000000,
                domains=sorted(domains),seeds=[ROOT],reads=[],redirects=[],cache=[],replay=[],
                discovery_scope={"root":ROOT,"mode":"observed_public_get","browser_render":browser}),
                root/"audit.jsonl",60,loaded=loaded)
            context=("site_browser","example_site","render_page",None,"browser-public-client",1)
            binding={"method":"GET","origin":"https://example.test","headers":{"x-language":"fa"},
                "public_client_source":{"url":config,"sha256":hashlib.sha256(fixture).hexdigest()}}
            self.assertFalse(host.browser_allowed(api,1000000,1,owner="worker",context=context,verb="GET",browser_cors=binding))
            calls=[]
            def dispatch(req):
                calls.append((req.method,str(req.url)))
                self.assertNotIn("cookie",req.headers);self.assertNotIn("authorization",req.headers)
                if str(req.url)==ROOT:
                    return httpx.Response(200,headers={"content-type":"text/html; charset=utf-8"},content=b"<html><body><div id='out'>shell</div><script>fetch('/bootstrap.json',{headers:{apikey:''}}).then(r=>r.json()).then(x=>fetch('https://api.example.test/guide',{headers:{apikey:x.projectId,tenantid:x.TenantId,'X-Language':'fa'}})).then(r=>r.json()).then(x=>document.querySelector('#out').textContent=x.title);</script></body></html>")
                if str(req.url)==config:
                    self.assertNotIn("apikey",req.headers)
                    return httpx.Response(200,headers={"content-type":"application/json"},content=fixture)
                self.assertEqual(str(req.url),api);self.assertEqual(req.headers["origin"],"https://example.test")
                if req.method=="OPTIONS":
                    self.assertNotIn("apikey",req.headers);self.assertNotIn("tenantid",req.headers)
                    self.assertEqual(req.headers["access-control-request-headers"],"apikey, tenantid, x-language")
                    return httpx.Response(204,headers={"access-control-allow-origin":"https://example.test",
                        "access-control-allow-methods":"GET","access-control-allow-headers":"apikey,tenantid,x-language"})
                self.assertEqual(req.method,"GET");self.assertEqual(req.headers["apikey"],"fixture-public-app")
                self.assertEqual(req.headers["tenantid"],"fixture-public-tenant");self.assertEqual(req.headers["x-language"],"fa")
                return httpx.Response(200,headers={"content-type":"application/json","access-control-allow-origin":"https://example.test"},
                    json={"title":"public client verified"})
            source=SourceClient(loaded,transport=httpx.MockTransport(dispatch))
            class Provider:
                deadline=time.monotonic()+50
                def reserve_dispatch(self,**args):return host.handle("worker","reserve",dict(args,deadline_seconds=1),catalog_context=context)
                def record_response_bytes(self,token,count):return host.handle("worker","record",dict(token=token,count=count))
                def settle_dispatch(self,token,**kw):return host.handle("worker","settle",dict(token=token,**kw))
                def authorize_redirect(self,**kw):return False
                def authorize_cache(self,**kw):return False
                def authorize_replay(self,**kw):return False
            try:
                result=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=Provider(),tool_specs=BROWSER_DISCOVERY_TOOLS).call("render_page",{})
                self.assertIn("public client verified",str(result.data),result.model_dump())
                self.assertEqual(calls,[("GET",ROOT),("GET",config),("OPTIONS",api),("GET",api)])
                log=(root/"audit.jsonl").read_text()
                self.assertNotIn("fixture-public-app",log);self.assertNotIn("fixture-public-tenant",log)
                self.assertNotIn("fixture-public-app",str(result.model_dump()))
                self.assertEqual(host.browser_public_client_source("worker",context,binding),fixture)
                self.assertIsNone(host.browser_public_client_source("worker",(*context[:5],2),binding))
                self.assertFalse(host.browser_allowed(api,1000000,1,owner="worker",context=context,verb="GET",
                    browser_cors={**binding,"public_client_source":{"url":config,"sha256":"a"*64}}))
                self.assertFalse(host.active);self.assertEqual(host.reserved,0)
            finally:source.close()

    def test_static_edges_rejects_apis_private_and_unobserved(self):
        from shahab_mcp_core.browser_dependencies import static_edges
        policy={"observed_static":{"origins":["https://example.test"]}}
        html=b'<script src="/app.js"></script><link rel="stylesheet" href="/main.css"><img src="/private/secret.png"><link rel="manifest" href="/manifest.json"><script src="https://other.test/a.js"></script><script src="/api/read.js"></script><script src="/token.js?key=abc"></script>'
        observed=static_edges(html,"text/html",ROOT,policy,DOMAINS)
        self.assertEqual(set(observed),{ROOT+"app.js",ROOT+"main.css",ROOT+"manifest.json"})
        js=b'import { value } from "./module.js";import("./lazy.js");fetch("/public.json");const bogus="import something from \'/fake.js\'"; // import "./comment.js"'
        self.assertEqual(set(static_edges(js,"application/javascript",ROOT+"app.js",policy,DOMAINS)),{ROOT+"module.js",ROOT+"lazy.js"})
        self.assertEqual(set(static_edges(b'@import "/theme.css";a{background:url("/logo.png")}@font-face{src:url(/font.woff2)}',"text/css",ROOT+"main.css",policy,DOMAINS)),{ROOT+"theme.css",ROOT+"logo.png",ROOT+"font.woff2"})
        self.assertFalse(static_edges(html,"text/html",ROOT,{},DOMAINS))
