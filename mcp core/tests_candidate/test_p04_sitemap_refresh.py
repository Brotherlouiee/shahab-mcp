"""Controlled regression for the P04 Sitemap refresh correction; not live acceptance."""
import json
import tempfile
import unittest
from pathlib import Path

import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.registry import PublicRegistry
from shahab_mcp_core.source import SourceClient

class SitemapRefreshTests(unittest.TestCase):
    def make_adapter(self, root, handler, categories=True):
        cfg=root/"config"/"bank_profile.json"
        cfg.parent.mkdir()
        urls={"home":["https://bank.example.test/"],"services":["https://bank.example.test/services"]}
        cats={"home":urls["home"],"news":urls["home"],"services":urls["services"],
              "unpublished":["https://bank.example.test/unpublished"]} if categories else {}
        cfg.write_text(json.dumps({"schema_version":1,"bank_id":"sample_bank","bank_name":"Sample Bank",
            "tool_prefix":"sample","official_domains":["bank.example.test"],
            "base_url":"https://bank.example.test/","source_routes":urls,"category_routes":cats,
            "runtime":{"state_dir":"state","evidence_dir":"evidence","cache_ttl_seconds":60}}),encoding="utf8")
        profile=load_profile(cfg)
        client=SourceClient(profile,transport=httpx.MockTransport(handler))
        self.addCleanup(client.close)
        return GenericBankAdapter(profile,client,PublicRegistry(profile))

    def test_refresh_false_stays_local_true_reads_unique_exact_configured_sources(self):
        calls=[]
        def handler(req):
            calls.append(str(req.url))
            return httpx.Response(200,headers={"content-type":"text/html"},
                content=b'<main><h1>Live source</h1><a href="/never-follow">Do not crawl</a></main>')
        with tempfile.TemporaryDirectory() as td:
            a=self.make_adapter(Path(td),handler)
            cached=a.call("sitemap",{})
            self.assertEqual(cached.freshness,"cached")
            self.assertEqual(calls,[])
            first=a.call("sitemap",{"refresh":True})
            self.assertEqual(first.status,"partial")
            self.assertEqual(first.freshness,"live")
            self.assertEqual(first.coverage["successful_refresh_sources"],2)
            self.assertEqual(first.coverage["skipped_unpublished_category_sources"],1)
            self.assertFalse(first.coverage["automatic_discovery"])
            self.assertEqual(len(first.sources),2)
            self.assertEqual(set(calls),{"https://bank.example.test/","https://bank.example.test/services"})
            self.assertEqual(len(calls),2)
            self.assertGreater(first.coverage["observed_nodes"],cached.coverage["observed_nodes"])
            second=a.call("sitemap",{"refresh":True,"limit":1})
            self.assertEqual(second.freshness,"live")
            self.assertEqual(len(calls),4)
            self.assertEqual(len(second.data["items"]),1)
            self.assertTrue(second.data["next_page_token"])

    def test_refresh_without_category_map_uses_configured_sources(self):
        calls=[]
        def handler(req):
            calls.append(str(req.url))
            return httpx.Response(200,headers={"content-type":"text/html"},content=b"<h1>Real root</h1>")
        with tempfile.TemporaryDirectory() as td:
            a=self.make_adapter(Path(td),handler,categories=False)
            self.assertEqual(a.call("sitemap",{}).status,"not_found")
            r=a.call("sitemap",{"refresh":True})
            self.assertEqual(r.freshness,"live")
            self.assertEqual(r.coverage["successful_refresh_sources"],2)
            self.assertEqual(len(calls),2)

    def test_freshness_and_failure_are_not_replaced_by_cached_success(self):
        def handler(req):
            return httpx.Response(403,headers={"content-type":"text/plain"},content=b"denied")
        with tempfile.TemporaryDirectory() as td:
            a=self.make_adapter(Path(td),handler)
            r=a.call("sitemap",{"refresh":True})
            self.assertEqual(r.status,"blocked")
            self.assertEqual(r.freshness,"offline")
            self.assertEqual(r.coverage["successful_refresh_sources"],0)
            self.assertEqual(r.coverage["failed_refresh_sources"],2)
            self.assertTrue(r.warnings)

if __name__=="__main__":
    unittest.main()
