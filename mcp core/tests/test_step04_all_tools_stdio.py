from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from shahab_mcp_core.banking import category_identifier


class AllToolsStdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_fifteen_tools_with_replay_across_two_server_starts(self):
        started = datetime.now(timezone.utc).isoformat()
        runs = []
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            replay = root / "replay"
            replay.mkdir()
            pages = {
                "services": ("https://bank.example.test/services", "text/html",
                    '<main><div class="card"><h2>تسهیلات نمونه</h2>'
                    '<a href="https://bank.example.test/loan">جزئیات</a></div></main>'.encode()),
                "loan": ("https://bank.example.test/loan", "text/html",
                    '<main><h1>تسهیلات نمونه</h1><p>مدارک هویتی برای دریافت لازم است.</p></main>'.encode()),
                "documents": ("https://bank.example.test/docs", "text/html",
                    '<main><a href="https://bank.example.test/terms.csv">فهرست مدارک</a></main>'.encode()),
                "terms": ("https://bank.example.test/terms.csv", "text/csv",
                    'عنوان,وضعیت\nمدرک هویتی,الزامی\n'.encode()),
                "digital": ("https://bank.example.test/digital", "text/html",
                    '<main><p>خدمات بانکی و بانکداری الکترونیک</p>'
                    '<a href="https://bank.example.test/mobile">همراه‌بانک</a></main>'.encode()),
                "contact": ("https://bank.example.test/contact", "text/html",
                    '<main><p>تماس: 021-12345678</p><a href="tel:+98-21-12345678">تماس</a></main>'.encode()),
                "branches": ("https://bank.example.test/branches", "text/html",
                    '<table><tr><th>شهر</th><th>شعبه</th></tr><tr><td>تهران</td><td>مرکزی</td></tr></table>'.encode()),
                "news": ("https://bank.example.test/news", "text/html",
                    '<main><article><h2><a href="https://bank.example.test/news/1">خبر آزمایشی</a></h2>'
                    '<time datetime="2026-12-01">۱ دسامبر</time><p>اطلاعیه عمومی</p></article></main>'.encode()),
                "feed": ("https://bank.example.test/feed.xml", "application/rss+xml",
                    ('<rss version="2.0"><channel><title>خبرها</title><item><title>خبر آزمایشی</title>'
                     '<link>https://bank.example.test/news/1</link><description>اطلاعیه عمومی</description>'
                     '</item></channel></rss>').encode()),
                "faq": ("https://bank.example.test/faq", "text/html",
                    '<dl><dt>چگونه درخواست بدهم؟</dt><dd>فرم درخواست را تکمیل کنید.</dd></dl>'.encode()),
            }
            for slug, (url, content_type, body) in pages.items():
                digest = hashlib.sha256(body).hexdigest()
                (replay / f"{slug}.body").write_bytes(body)
                (replay / f"{slug}.json").write_text(json.dumps({
                    "requested_url": url, "url": url, "status_code": 200,
                    "content_type": content_type, "response_bytes": len(body),
                    "sha256": digest, "observed_at": "2026-12-03T10:00:00+00:00",
                }), encoding="utf-8")

            profile_path = root / "config" / "bank_profile.json"
            profile_path.parent.mkdir(parents=True)
            profile = {
                "schema_version": 1, "bank_id": "step04_fixture", "bank_name": "Fixture",
                "tool_prefix": "fixture", "official_domains": ["bank.example.test"],
                "base_url": "https://bank.example.test/",
                "source_routes": {
                    "services": [pages["services"][0]], "documents": [pages["documents"][0]],
                    "digital_systems": [pages["digital"][0]], "contact": [pages["contact"][0]],
                    "branches": [pages["branches"][0]], "news": [pages["news"][0]],
                    "rss": [pages["feed"][0]], "faq": [pages["faq"][0]],
                },
                "category_routes": {"loans": [pages["services"][0]]},
                "selectors": {"service_card": ".card", "service_title": "h2", "service_link": "a"},
                "banking": {"service_classification_rules": [{
                    "rule_id": "loan_title", "service_type": "loan", "source_routes": ["services"],
                    "title_terms": ["تسهیلات"], "category_keys": ["loans"],
                    "primary_category_key": "loans",
                }]},
                "runtime": {"state_dir": "state", "evidence_dir": "evidence", "replay_directory": "replay"},
            }
            profile_path.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
            params = StdioServerParameters(command=sys.executable,
                args=["-m", "shahab_mcp_core", "--profile", str(profile_path)],
                cwd=str(Path(__file__).resolve().parents[1]), env={k: v for k, v in os.environ.items()
                    if k not in {"PYTHONPATH", "PYTHONHOME", "SHAHAB_BANK_PROFILE"}})

            expected_names = {"sitemap", "categories", "services", "list_pages", "read_page",
                "service_details", "search", "documents", "read_document", "digital_systems",
                "contact", "branches", "news", "rss", "faq"}
            first_ids = None
            for _restart in range(2):
                async with Client(params, read_timeout_seconds=20) as client:
                    tools = (await client.list_tools()).tools
                    names = {tool.name.removeprefix("fixture_") for tool in tools}
                    self.assertEqual(names, expected_names)
                    calls = []

                    async def call(name, args):
                        result = await client.call_tool("fixture_" + name, args)
                        self.assertFalse(result.is_error, f"{name}: {result.content}")
                        value = result.structured_content
                        calls.append({"tool": name, "status": value.get("status"),
                                      "freshness": value.get("freshness")})
                        return value

                    categories = await call("categories", {})
                    category_id = next(x["category_id"] for x in categories["data"]["items"]
                                       if x.get("category_key") == "loans")
                    services = await call("services", {})
                    service = services["data"]["items"][0]
                    route_category_id = category_identifier("step04_fixture", "services")
                    pages_list = await call("list_pages", {"category_id": route_category_id})
                    page = pages_list["data"]["items"][0]
                    read_page = await call("read_page", {"page_id": page["page_id"]})
                    details = await call("service_details", {"service_id": service["service_id"]})
                    search = await call("search", {"query": "مدارک هویتی"})
                    documents = await call("documents", {})
                    document = documents["data"]["items"][0]
                    read_document = await call("read_document", {"document_id": document["document_id"]})
                    systems = await call("digital_systems", {})
                    contact = await call("contact", {"channel_type": "phone"})
                    branches = await call("branches", {"city": "تهران"})
                    news = await call("news", {})
                    feeds = await call("rss", {})
                    feed = feeds["data"]["items"][0]
                    rss_items = await call("rss", {"feed_id": feed["feed_id"]})
                    faq = await call("faq", {})
                    sitemap = await call("sitemap", {})

                    self.assertEqual(services["status"], "ok")
                    self.assertEqual(service["service_type"], "loan")
                    self.assertEqual(category_id, service["category_id"])
                    self.assertIn("تسهیلات نمونه", read_page["data"]["text"])
                    self.assertIn("مدارک هویتی", details["data"]["text"])
                    self.assertTrue(search["data"]["items"])
                    self.assertEqual(read_document["status"], "ok")
                    self.assertTrue(read_document["sources"][0]["sha256"])
                    self.assertEqual(systems["status"], "partial")
                    self.assertFalse(systems["data"]["external_references"][0]["destination_fetched"])
                    candidate_refs = [x for x in systems["data"]["external_references"]
                                      if x.get("candidate_classification")]
                    self.assertEqual(len(candidate_refs), 1)
                    self.assertEqual(candidate_refs[0]["candidate_classification"]["candidate_status"],
                                     "unverified_candidate")
                    self.assertFalse(candidate_refs[0]["candidate_classification"]["identity_verified"])
                    self.assertEqual(systems["data"]["systems"], [])
                    self.assertTrue(contact["data"]["items"])
                    self.assertIn("تهران", str(branches["data"]["items"]))
                    self.assertTrue(news["data"]["items"])
                    self.assertTrue(rss_items["data"]["items"])
                    self.assertTrue(faq["data"]["items"])
                    self.assertTrue(sitemap["data"]["items"])
                    self.assertEqual(services["freshness"], "offline")
                    ids = (category_id, service["service_id"], page["page_id"], document["document_id"])
                    if first_ids is None:
                        first_ids = ids
                    else:
                        self.assertEqual(ids, first_ids)
                    runs.append({"tool_list_count": len(tools), "unique_tool_calls": len({x["tool"] for x in calls}),
                                 "call_count": len(calls), "calls": calls, "stable_ids_after_restart": True})

            evidence_out = os.environ.get("SHAHAB_STEP04_EVIDENCE_OUT")
            if evidence_out:
                path = Path(evidence_out)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({
                    "status": "PASS", "started_at_utc": started,
                    "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                    "installed_core_version": importlib.metadata.version("shahab-mcp-core"),
                    "installed_module": __import__("shahab_mcp_core").__file__,
                    "mode": "synthetic_replay_only", "server_starts": len(runs), "runs": runs,
                }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    unittest.main(verbosity=2)
