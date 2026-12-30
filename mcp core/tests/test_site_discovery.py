import tempfile
import unittest
from pathlib import Path
import httpx
from shahab_mcp_core.profile import SiteProfile, LoadedSiteProfile, RuntimeConfig
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.discovery import SiteDiscoveryAdapter
from shahab_mcp_core.contracts import GENERIC_TOOLS, TOOLS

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
                <a href="/loan">تسهیلات</a><a href="https://outside.test/a">خارج</a>
                <a href="/private?token=hidden-value">نامعتبر</a>
                <a hidden href="/hidden">پنهان</a>
                <form method="post" action="/search"><input name="province" required>
                <input type="hidden" name="csrf" value="sensitive-value"></form>
                </main></body></html>"""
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
        for label in ("خارج","نامعتبر","پنهان"):
            self.assertNotIn("page_id",by_label[label])
        self.assertNotIn("hidden-value",str(result.data))
        self.assertNotIn("sensitive-value",str(result.data))
        self.assertFalse(result.data["forms"][0]["submission_authorized"])
        self.assertEqual(self.adapter.call("list_pages",{}).status,"ok")
        self.assertEqual(self.adapter.call("search",{"query":"تسهیلات"}).status,"ok")
        self.assertEqual(len(self.calls),1)
        detail=self.adapter.call("read_page",{"page_id":by_label["تسهیلات"]["page_id"]})
        self.assertEqual(detail.status,"ok",detail.model_dump())
        self.assertIn("۲۰۰ میلیون ریال", detail.data["text"])
        self.assertEqual(self.calls,["https://example.test/","https://example.test/loan"])
        self.assertEqual(len(detail.sources),1)
        self.assertEqual(detail.sources[0]["sha256"],detail.data["sha256"])

    def test_generic_and_bank_contracts_are_distinct(self):
        self.assertEqual({x.name for x in GENERIC_TOOLS},{"open_site","list_pages","read_page","search"})
        self.assertNotIn("open_site",{x.name for x in TOOLS})
        self.assertEqual(len(TOOLS),15)
