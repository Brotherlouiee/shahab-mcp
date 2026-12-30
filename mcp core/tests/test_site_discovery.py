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
                <input type="hidden" name="csrf" value="sensitive-value"></form>
                </main></body></html>"""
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
