import tempfile
import unittest
from pathlib import Path
import httpx
from shahab_mcp_core.profile import SiteProfile, LoadedSiteProfile, RuntimeConfig
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.discovery import SiteDiscoveryAdapter
from shahab_mcp_core.contracts import SITE_DISCOVERY_TOOLS, GENERIC_TOOLS, TOOLS

class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        profile = SiteProfile(site_id="example_site", site_name="Example", official_domains=["example.test"],
            base_url="https://example.test/", runtime=RuntimeConfig(evidence_dir="evidence",state_dir="state",cache_ttl_seconds=0))
        self.loaded = LoadedSiteProfile(profile, root/"site.json", root)
        self.calls = []
        def dispatch(req):
            self.calls.append(str(req.url))
            if req.url.path == "/":
                body = """<html><title>بانک نمونه</title><body><main><h1>خدمات مالی</h1>
                <a href="/loan">تسهیلات</a><a href="/short">پیوند کوتاه</a><a href="https://outside.test/a">خارج</a>
                <a href="/private?token=hidden-value">نامعتبر</a><a href="/logout">خروج از حساب</a>
                <a hidden href="/hidden">پنهان</a>
                <form method="post" action="/search"><input name="province" required>
                <input type="hidden" name="csrf" value="sensitive-value">
                <input type="text" name="formCSRFToken[f]" value="test-secret">
                <select name="city"><option value="106">Isfahan</option></select></form>
                <a href="/fa/..\\s/short">Observed relative path</a>
                <script src="/bundle.js"></script><link rel="modulepreload" href="/chunk.js">
                </main></body></html>"""
            elif req.url.path == "/bundle.js":
                return httpx.Response(200,headers={"content-type":"application/javascript"},
                    content=b"""import("./child.js");const home="/api/content/home", account="/api/private/balance";console.log('not executed')""")
            elif req.url.path == "/api/content/home":
                return httpx.Response(200,headers={"content-type":"application/json"},json={"title":"Public home"})
            elif req.url.path == "/short":
                return httpx.Response(302,headers={"location":"/loan?product=1"},content=b"")
            else:
                body = "<html><title>وام</title><main><h1>وام ضروری</h1><p>سقف مبلغ ۲۰۰ میلیون ریال</p></main></html>"
            return httpx.Response(200,headers={"content-type":"text/html; charset=utf-8"},content=body.encode())
        self.source = SourceClient(self.loaded,transport=httpx.MockTransport(dispatch))
        self.addCleanup(self.source.close)
        class Provider:
            def reserve_dispatch(self, **args): return "reserved"
            def record_response_bytes(self, reservation, count): return True
            def settle_dispatch(self, reservation, **kw): pass
            def authorize_redirect(self, **kw): return False
            def authorize_cache(self, **kw): return False
            def authorize_replay(self, **kw): return False
        self.adapter = SiteDiscoveryAdapter(self.loaded,client=self.source,authorization_provider=Provider())

    def test_requires_host_authority(self):
        with self.assertRaises(ValueError):
            SiteDiscoveryAdapter(self.loaded,client=self.source)
        self.assertEqual(self.calls, [])

    def test_no_traversal_and_observed_id_only(self):
        guessed=self.adapter.call("read_page", {"page_id":"not-observed"})
        self.assertEqual(guessed.status,"not_found")
        self.assertFalse(self.calls)
        result=self.adapter.call("open_site",{})
        self.assertEqual(result.status,"ok",result.model_dump())
        self.assertEqual(self.calls,["https://example.test/"])
        self.assertIn("خدمات مالی", result.data["text"])
        by_label={row["label"]:row for row in result.data["links"]}
        self.assertIn("page_id",by_label["تسهیلات"])
        for label in ("خارج","نامعتبر","پنهان","خروج از حساب"):
            self.assertNotIn("page_id",by_label[label])
        self.assertNotIn("hidden-value",str(result.data))
        self.assertNotIn("sensitive-value",str(result.data))
        self.assertFalse(result.data["forms"][0]["submission_authorized"])
        self.assertEqual(self.adapter.call("list_pages",{}).status,"ok")
        self.assertEqual(self.adapter.call("search",{"query":"تسهیلات"}).status,"ok")
        self.assertEqual(len(self.calls),1)
        detail=self.adapter.call("read_page",{"page_id":by_label["تسهیلات"]["page_id"]})
        self.assertEqual(detail.status,"ok",detail.model_dump())
        self.assertIn("200 میلیون ریال", detail.data["text"])
        self.assertIn("۲۰۰ میلیون ریال", detail.data["source_text"])
        self.assertEqual(self.calls,["https://example.test/","https://example.test/loan"])
        self.assertEqual(len(detail.sources),1)
        self.assertEqual(detail.sources[0]["sha256"],detail.data["sha256"])

    def test_selected_public_http_failure_preserves_status_without_replay_or_secrets(self):
        for code in (401, 403, 429, 404):
            with self.subTest(code=code):
                calls = []
                def dispatch(req):
                    calls.append(req.url.path)
                    if req.url.path == "/":
                        return httpx.Response(200, headers={"content-type": "text/html"},
                            content=b'<main><a href="/public-details">Details</a></main>')
                    return httpx.Response(code, headers={"content-type": "text/plain",
                        "www-authenticate": "private-challenge"}, content=b"private-failure-body")
                client = SourceClient(self.loaded, transport=httpx.MockTransport(dispatch))
                try:
                    adapter = SiteDiscoveryAdapter(self.loaded, client=client,
                        authorization_provider=self.adapter.authorization_provider)
                    root = adapter.call("open_site", {})
                    link = next(x for x in root.data["links"] if x.get("page_id"))
                    result = adapter.call("read_page", {"page_id": link["page_id"]})
                    self.assertEqual(result.status, "blocked" if code in (401, 403, 429) else "error")
                    self.assertEqual(result.error["code"], "http_error")
                    self.assertEqual(result.error["status_code"], str(code))
                    self.assertEqual(result.error["network_attempts"], "1")
                    self.assertEqual(result.error["response_body_bytes"], "0")
                    self.assertEqual(calls, ["/", "/public-details"])
                    self.assertNotIn("private-challenge", str(result.model_dump()))
                    self.assertNotIn("private-failure-body", str(result.model_dump()))
                finally:
                    client.close()

    def test_actual_host_rejects_guesses_and_verifies_observed_parent(self):
        from datetime import datetime, timezone, timedelta
        from test_host_authority import Host
        from shahab_mcp_core.parsers import entity_id
        root=self.loaded.project_root
        site=self.loaded.profile.site_id
        root_url=self.loaded.profile.base_url
        policy=dict(version=1,run_id="site-test",mode="live",bank_id=site,
                    seconds=30,expires=(datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat(),
                    requests=12,total_bytes=100000000,response_bytes=20000000,
                    domains=["example.test"],seeds=[root_url],reads=[],redirects=[],cache=[],replay=[],
                    discovery_scope={"root":root_url,"mode":"observed_public_get"})
        host=Host(policy,root/"audit.jsonl",30,loaded=self.loaded)
        owner="worker"
        context=("site_discovery",site,"open_site",None,"site-test")
        def reserve(url,ctx):
            return host.handle(owner,"reserve",dict(bank_id=site,operation="read_source",
                exact_url=url,method="GET",request_bytes=0,max_response_bytes=1000000,deadline_seconds=1),
                catalog_context=ctx)
        self.assertFalse(reserve(root_url,None))
        self.assertFalse(reserve("https://example.test/guess",context))
        self.assertFalse(reserve("https://example.test/loan",("site_discovery",site,"read_page",
            entity_id(site,"page","https://example.test/loan"),"site-test")))
        # Integrate the same private Host reserve/record/settle mechanics into the
        # real source adapter in this offline test only; no live claim.
        provider=self.adapter.authorization_provider
        provider.reserve_dispatch=lambda **args: host.handle(owner,"reserve",
            dict(args,deadline_seconds=1),catalog_context=context)
        provider.record_response_bytes=lambda token,count: host.handle(owner,"record",dict(token=token,count=count))
        provider.settle_dispatch=lambda token,**kw: host.handle(owner,"settle",dict(token=token,**kw))
        result=self.adapter.call("open_site",{})
        self.assertEqual(result.status,"ok",result.model_dump())
        page=next(row for row in result.data["links"] if row.get("label")=="تسهیلات")
        context=("site_discovery",site,"read_page",page["page_id"],"site-test")
        # A new owner cannot use the old worker's parent by default. Only
        # Backend-restored exact settled observation permits a fresh reservation.
        self.assertFalse(host.discovery_allowed(page["url"], 1000000, 1, owner="new-worker", context=context))
        key=(page["source_url"], page["source_sha256"], page["observed_at"])
        host.discovery_history[key]=dict(host.catalog_parents[(owner,page["source_url"])],source_run="retired-run")
        self.assertTrue(host.discovery_allowed(page["url"], 1000000, 1, owner="new-worker", context=context))
        self.assertFalse(host.discovery_allowed("https://example.test/guessed", 1000000, 1,
                                                owner="new-worker", context=context))
        self.assertFalse(reserve("https://outside.test/a",context))
        self.assertFalse(reserve("https://example.test/guess",context))
        detail=self.adapter.call("read_page",{"page_id":page["page_id"]})
        self.assertEqual(detail.status,"ok",detail.model_dump())
        self.assertEqual(host.requests,2)
        self.assertEqual(host.reserved,0)
        self.assertFalse(host.active)
        self.assertIn("discovery_witness_verified",(root/"audit.jsonl").read_text())
        short=next(row for row in result.data["links"] if row.get("label")=="پیوند کوتاه")
        context=("site_discovery",site,"read_page",short["page_id"],"site-test")
        provider.authorize_redirect=lambda **kw: host.handle(owner,"redirect",kw)
        redirected=self.adapter.call("read_page",{"page_id":short["page_id"]})
        self.assertEqual(redirected.status,"ok",redirected.model_dump())
        self.assertEqual(redirected.data["url"],"https://example.test/loan?product=1")
        self.assertEqual(host.requests,4)
        self.assertEqual(host.reserved,0)
        self.assertFalse(host.active)
        self.assertIn("catalog_redirect_followed",(root/"audit.jsonl").read_text())
        script = next(row for row in result.data["assets"] if row["kind"] == "script")
        context=("site_discovery",site,"read_page",script["page_id"],"site-test")
        asset_result=self.adapter.call("read_page",{"page_id":script["page_id"]})
        self.assertEqual(asset_result.status,"partial",asset_result.model_dump())
        self.assertEqual(host.requests,5)
        observed_api = next(row for row in asset_result.data["links"] if row["url"].endswith("/api/content/home"))
        private_api = next(row for row in asset_result.data["links"] if row["url"].endswith("/api/private/balance"))
        context=("site_discovery",site,"read_page",observed_api["page_id"],"site-test")
        self.assertFalse(host.discovery_allowed(observed_api["url"],1000000,1,owner=owner,context=context))
        # Simulate the independently signed exact public GET in this offline
        # fixture. A different literal in the same JavaScript is never granted.
        host.p["discovery_scope"]["reviewed_api_gets"]=[observed_api["url"]]
        self.assertTrue(host.discovery_allowed(observed_api["url"],1000000,1,owner=owner,context=context))
        self.assertFalse(host.discovery_allowed(private_api["url"],1000000,1,owner=owner,
            context=("site_discovery",site,"read_page",private_api["page_id"],"site-test")))
        api_result=self.adapter.call("read_page",{"page_id":observed_api["page_id"]})
        self.assertEqual(api_result.status,"ok",api_result.model_dump())
        self.assertIn("Public home",str(api_result.data["structured_data"]))
        self.assertEqual(host.requests,6)

    def test_live_observation_regressions(self):
        from shahab_mcp_core.discovery import _safe_observation
        from shahab_mcp_core.parsers import parse_contact_channels
        base = "https://example.test/"
        allowed = {"example.test"}
        self.assertEqual(_safe_observation(r"/fa/..\s/short", base, allowed),
                         ("https://example.test/s/short", True))
        self.assertEqual(_safe_observation(r"https://example.test\@outside.test/a", base, allowed), (None, False))
        self.assertEqual(_safe_observation(r"/\outside.test/a", base, allowed), (None, False))
        self.assertEqual(_safe_observation("/a?formCSRFToken[f]=secret", base, allowed), (None, False))
        root = self.adapter.call("open_site",{})
        public_fields = {f["name"]:f for f in root.data["forms"][0]["fields"]}
        self.assertTrue(public_fields["formCSRFToken[f]"]["sensitive_value_withheld"])
        self.assertNotIn("test-secret",str(root.data))
        self.assertEqual(public_fields["city"]["options"][0]["value"],"106")
        self.assertEqual({row["url"] for row in root.data["assets"]},
                         {"https://example.test/bundle.js","https://example.test/chunk.js"})
        bundle = next(row for row in root.data["assets"] if row["kind"] == "script")
        result = self.adapter.call("read_page", {"page_id":bundle["page_id"]})
        self.assertEqual(result.status,"partial")
        self.assertIn("javascript_resource_observed_not_executed",result.warnings)
        self.assertNotIn("not executed",str(result.data))
        by_kind={row["url"]:row for row in result.data["links"]}
        self.assertIn("https://example.test/child.js",by_kind)
        self.assertEqual(by_kind["https://example.test/api/content/home"]["authorization"],
                         "requires_independently_reviewed_GET_contract")
        self.assertFalse(any(row["channel_type"] == "phone" for row in parse_contact_channels(
            b"<a href='/contact'>phone</a><nav>1 2 3 4 5 6 7 8 9 10</nav>")))
        self.assertTrue(any(row["channel_type"] == "phone" for row in parse_contact_channels(
            b"<p>phone: 021-12345678</p>")))

    def test_configured_api_chain_requires_signed_exact_origin_and_raw_dependencies(self):
        from datetime import datetime, timezone, timedelta
        from hashlib import sha256
        from test_host_authority import Host
        from shahab_mcp_core.parsers import entity_id
        root=self.loaded.project_root
        site="example_site"
        start="https://example.test/"
        main=b'import("./settings.js"); this.http.get("/appsettings.json"); const operation="/api/public/Home";'
        dependency=b'const configBase="WebSiteApiUri"; const suffix="/Initialize";'
        recipe=dict(config_url=start+"appsettings.json",base_key="WebSiteApiUri",
                    base_url="https://api.example.test/service",operation_path="/api/public/Home/Initialize",
                    query_mode="observed_unix_ms",script_proofs=[
                        dict(url=start+"main.js",sha256=sha256(main).hexdigest(),
                             literals=['this.http.get("/appsettings.json")','"/api/public/Home"']),
                        dict(url=start+"settings.js",sha256=sha256(dependency).hexdigest(),
                             literals=['"WebSiteApiUri"','"/Initialize"'])])
        profile=SiteProfile(site_id=site,site_name="Example",
                            official_domains=["example.test","api.example.test"],base_url=start,
                            configured_gets=[recipe],runtime=RuntimeConfig(
                                evidence_dir="configured-evidence",state_dir="configured-state",cache_ttl_seconds=0))
        loaded=LoadedSiteProfile(profile,root/"configured.json",root)
        requests=[]
        def dispatch(req):
            requests.append(str(req.url))
            if req.url.path=="/":
                return httpx.Response(200,headers={"content-type":"text/html"},
                    content=b'<html><script src="/main.js"></script><a href="https://api.example.test/other">Other</a></html>')
            if req.url.path=="/main.js":
                return httpx.Response(200,headers={"content-type":"application/javascript"},content=main)
            if req.url.path=="/settings.js":
                return httpx.Response(200,headers={"content-type":"application/javascript"},content=dependency)
            if req.url.path=="/appsettings.json":
                return httpx.Response(200,headers={"content-type":"application/json"},
                    json={"WebSiteApiUri":recipe["base_url"],"Secret":"never-disclose-this"})
            if req.url.path=="/service/api/public/Home/Initialize":
                return httpx.Response(200,headers={"content-type":"application/json"},json={"name":"actual public content"})
            self.fail("unexpected destination")
        source=SourceClient(loaded,transport=httpx.MockTransport(dispatch))
        self.addCleanup(source.close)
        policy=dict(version=1,run_id="configured-test",mode="live",bank_id=site,seconds=60,
                    expires=(datetime.now(timezone.utc)+timedelta(seconds=60)).isoformat(),
                    requests=12,total_bytes=100000000,response_bytes=20000000,
                    domains=profile.official_domains,seeds=[start],reads=[],redirects=[],cache=[],replay=[],
                    discovery_scope={"root":start,"mode":"observed_public_get","reviewed_configured_gets":[recipe]})
        host=Host(policy,root/"configured-audit.jsonl",60,loaded=loaded)
        owner="worker"
        context=("site_discovery",site,"open_site",None,"configured-test")
        provider=self.adapter.authorization_provider
        provider.reserve_dispatch=lambda **args: host.handle(owner,"reserve",
            dict(args,deadline_seconds=1),catalog_context=context)
        provider.record_response_bytes=lambda token,count: host.handle(owner,"record",dict(token=token,count=count))
        provider.settle_dispatch=lambda token,**kw: host.handle(owner,"settle",dict(token=token,**kw))
        adapter=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=provider)
        def read(row):
            nonlocal context
            context=("site_discovery",site,"read_page",row["page_id"],"configured-test")
            return adapter.call("read_page",{"page_id":row["page_id"]})
        page=adapter.call("open_site",{})
        self.assertIn(page.status,("ok","partial"))
        script=next(x for x in page.data["links"] if x.get("kind")=="script")
        outside=next(x for x in page.data["links"] if x.get("url")=="https://api.example.test/other")
        other_context=("site_discovery",site,"read_page",outside["page_id"],"configured-test")
        self.assertFalse(host.discovery_allowed(outside["url"],1000000,1,owner=owner,context=other_context))
        observed=read(script)
        self.assertEqual(observed.status,"partial")
        config=next(x for x in observed.data["links"] if x.get("kind")=="configuration_get")
        dependency_link=next(x for x in observed.data["links"] if x.get("kind")=="script_import")
        self.assertEqual(read(dependency_link).status,"partial")
        config_result=read(config)
        self.assertEqual(config_result.status,"partial",config_result.model_dump())
        self.assertEqual(config_result.data["structured_data"],{"WebSiteApiUri":recipe["base_url"]})
        self.assertNotIn("never-disclose-this",str(config_result.model_dump()))
        endpoint=next(x for x in config_result.data["links"] if x.get("kind")=="configured_api")
        self.assertTrue(endpoint["url"].startswith(recipe["base_url"]+recipe["operation_path"]+"?"))
        exact_context=("site_discovery",site,"read_page",endpoint["page_id"],"configured-test")
        self.assertTrue(host.discovery_allowed(endpoint["url"],1000000,1,owner=owner,context=exact_context))
        self.assertFalse(host.discovery_allowed(endpoint["url"]+"0",1000000,1,owner=owner,context=exact_context))
        self.assertFalse(host.discovery_allowed(endpoint["url"],1000000,1,owner="other",context=exact_context))
        path=loaded.resolve_project_path(profile.runtime.evidence_dir)/"raw"/(sha256(dependency).hexdigest()+".body")
        original=path.read_bytes()
        path.write_bytes(b"tampered")
        self.assertFalse(host.discovery_allowed(endpoint["url"],1000000,1,owner=owner,context=exact_context))
        path.write_bytes(original)
        detail=read(endpoint)
        self.assertEqual(detail.status,"ok",detail.model_dump())
        self.assertEqual(detail.data["structured_data"],{"name":"actual public content"})
        self.assertEqual(host.requests,5)
        self.assertFalse(host.active)

    def test_independent_public_html_projection_witness(self):
        from bs4 import BeautifulSoup
        from hashlib import sha256
        from shahab_mcp_core.read_projection import project, verify_public_html_projection
        raw='<html><form name="public"><section class="card"><h4>Place</h4><table><tr><th>Label</th></tr><tr><td>Public number</td></tr></table></section></form><input type="hidden" value="secret-token-123"></html>'
        doc=BeautifulSoup(raw,"html.parser")
        doc._read_exact=raw
        doc._read_origin="https://example.test/"
        profile={"version":2,"path":['form[name="public"]','section.card'],
                 "fields":{"name":"name","number":"number"},"empty":True,
                 "schema":{"type":"object","properties":{"name":{"type":"string"},"number":{"type":"string"}},
                           "required":["name","number"],"additionalProperties":False},
                 "extractors":{"name":{"selector":"h4","value":"text"},
                               "number":{"selector":"table tr:has(> td) > td:nth-of-type(1)","value":"text"}},
                 "public_evidence":{"name":"public","number":"public"},
                 "error_policy":{"failures":[".failure"],"notices":[]}}
        caps={"records":10,"depth":8,"fields":8}
        status, rows=project(doc,profile,"text/html",caps)
        self.assertEqual(status,"ok")
        witness=verify_public_html_projection(doc,profile,caps,status,rows,sha256(raw.encode()).hexdigest(),{"secret-token-123"})
        self.assertTrue(witness["independent_parse_matches"])
        self.assertEqual((witness["rows"],witness["fields"]),(1,2))
        self.assertNotIn("secret-token-123",str(witness))
        with self.assertRaises(ValueError):
            verify_public_html_projection(doc,profile,caps,status,[{"name":"Different","number":"Public number"}],
                                          sha256(raw.encode()).hexdigest(),{"secret-token-123"})

    def test_generic_and_bank_contracts_are_distinct(self):
        self.assertEqual({x.name for x in SITE_DISCOVERY_TOOLS},{"open_site","list_pages","read_page","search"})
        self.assertEqual({x.name for x in GENERIC_TOOLS},{"list_pages","read_page","search"})
        self.assertNotIn("open_site",{x.name for x in TOOLS})
        self.assertEqual(len(TOOLS),15)


class DiscoveryWireTests(unittest.IsolatedAsyncioTestCase):
    async def test_sdk_exposes_generic_contract_not_bank_tools(self):
        from mcp.client import Client
        from mcp.client._memory import InMemoryTransport
        from shahab_mcp_core.server import build_server
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            profile=SiteProfile(site_id="example_site",site_name="Example",official_domains=["example.test"],base_url="https://example.test/")
            loaded=LoadedSiteProfile(profile,root/"site.json",root)
            provider=object()
            source=SourceClient(loaded,transport=httpx.MockTransport(lambda req: self.fail("unexpected network")))
            try:
                adapter=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=provider)
                server=build_server(loaded,adapter,authorization_provider=provider)
                async with Client(InMemoryTransport(server)) as client:
                    rows=(await client.list_tools()).tools
                    self.assertEqual({row.name for row in rows},{"example_site_"+s.name for s in SITE_DISCOVERY_TOOLS})
                    read=next(row for row in rows if row.name.endswith("_read_page"))
                    self.assertIn("page_id",read.input_schema["required"])
                    result=await client.call_tool("example_site_list_pages",{})
                    self.assertFalse(result.is_error)
                    self.assertEqual(result.structured_content["status"],"not_found")
            finally:
                source.close()
