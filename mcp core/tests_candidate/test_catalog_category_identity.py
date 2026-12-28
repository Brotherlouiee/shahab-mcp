"""Offline regression for typed category/page identities; no real bank traffic."""
import json
from pathlib import Path
import tempfile
import unittest

import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient


class CategoryIdentityTests(unittest.TestCase):
    def assert_catalog(self, bank, count):
        with tempfile.TemporaryDirectory() as td:
            domain=bank+".example.org"
            base="https://"+domain
            urls=[base+"/index-"+str(i) for i in range(count)]
            seen=[]
            def fixture(req):
                url=str(req.url)
                self.assertEqual(req.method,"GET")
                self.assertIn(url,urls)
                seen.append(url)
                i=urls.index(url)
                body=f'<html><head><title>Index {i}</title></head><body><main><div class="service"><a href="/loan-{i}">Loan {i}</a></div></main></body></html>'
                return httpx.Response(200,content=body.encode(),headers={"content-type":"text/html"})
            path=Path(td)/"bank.json"
            path.write_text(json.dumps(dict(bank_id=bank,bank_name=bank,tool_prefix=bank,
                official_domains=[domain],base_url=base+"/",source_routes={"services":urls},
                category_routes={"services":urls},selectors={"service_card":".service"},
                runtime=dict(cache_ttl_seconds=0,max_redirects=0))),encoding="utf-8")
            profile=load_profile(path)
            client=SourceClient(profile,transport=httpx.MockTransport(fixture))
            try:
                adapter=GenericBankAdapter(profile,client=client)
                result=adapter.call("services",{})
                self.assertEqual(result.status,"ok",result)
                self.assertEqual(seen,urls)
                pages=adapter.registry.values("pages")
                page_ids={r["page_id"] for r in pages}
                self.assertEqual(len(page_ids),count)
                category,=adapter.registry.values("categories")
                cat=category["category_id"]
                self.assertEqual({r["category_id"] for r in pages},{cat})
                self.assertEqual({s["url"] for s in category["source_urls"]},set(urls))
                for source in category["source_urls"]:
                    self.assertEqual(source["evidence_status"],"observed")
                    self.assertEqual(len(source["source_sha256"]),64)
                    self.assertTrue(source["observed_at"])
                before={r["relation_id"]:r for r in adapter.registry.relations()}
                self.assertEqual({r["source_id"] for r in before.values()
                    if r["relation_type"]=="page_belongs_to_category" and r["target_id"]==cat},page_ids)
                # The scalar category_id on a page is its membership, not its identity.
                response=adapter.call("categories",{})
                self.assertEqual(response.status,"ok",response)
                returned=response.data["items"]
                categories=[r for r in returned if not r.get("page_id")]
                self.assertEqual(len(categories),1,"canonical category must not be overwritten by a page")
                self.assertEqual(categories[0]["category_id"],cat)
                self.assertEqual(categories[0]["source_urls"],category["source_urls"])
                self.assertEqual({r["page_id"] for r in returned if r.get("page_id")},page_ids)
                self.assertEqual(len(returned),count+1)
                self.assertTrue(all(r["category_id"]==cat for r in returned))
                self.assertEqual(adapter.call("categories",{}).data["items"],returned)
                limited=adapter.call("categories",{"limit":1}).data["items"]
                self.assertEqual(limited,[categories[0]])
                filtered=adapter.call("categories",{"query":"services"}).data["items"]
                self.assertEqual(filtered,categories)
                sitemap=adapter.call("sitemap",{})
                self.assertEqual(sitemap.status,"partial")
                self.assertEqual({r["page_id"] for r in sitemap.data["items"] if r.get("page_id")},page_ids)
                listed=adapter.call("list_pages",{"category_id":cat})
                self.assertEqual(listed.status,"ok",listed)
                self.assertEqual({r["page_id"] for r in listed.data["items"]},page_ids)
                self.assertEqual({r["relation_id"]:r for r in adapter.registry.relations()},before)
                self.assertEqual({r["page_id"] for r in adapter.registry.values("pages")},page_ids)
                self.assertEqual({r["category_id"] for r in adapter.registry.values("categories")},{cat})
                self.assertEqual(seen,urls,"registry operations must not dispatch")
            finally:
                client.close()

    def test_single_source(self):
        self.assert_catalog("atlas",1)

    def test_multiple_sources(self):
        self.assert_catalog("orion",2)


if __name__=="__main__":
    unittest.main()
