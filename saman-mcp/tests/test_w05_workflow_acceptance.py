from __future__ import annotations

import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from io import BytesIO

from pypdf import PdfReader
from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "w05_workflow_acceptance.json"


class W05WorkflowAcceptance(unittest.TestCase):
    def test_six_application_workflows_over_real_mcp_stdio(self) -> None:
        async def exercise() -> dict:
            with tempfile.TemporaryDirectory(prefix="saman-w05-") as state_dir:
                env = dict(os.environ)
                env.update({
                    "PYTHONPATH": str(ROOT / "src"),
                    "SAMAN_MCP_OFFLINE": "1",
                    "SAMAN_MCP_REPLAY_DIR": str(ROOT / "evidence" / "raw"),
                    "SAMAN_MCP_STATE_DIR": state_dir,
                })
                params = StdioServerParameters(
                    command=sys.executable, args=["-m", "saman_mcp.server"], cwd=str(ROOT), env=env,
                )
                async with Client(params, read_timeout_seconds=45) as client:
                    registered = await client.list_tools()
                    self.assertEqual(len(registered.tools), 15)

                    # Scenario 1: derive every identifier from the preceding MCP response.
                    sitemap = (await client.call_tool("sb_sitemap", {"limit": 250})).structured_content
                    categories = (await client.call_tool("sb_categories", {"limit": 200})).structured_content
                    semantic = next(row for row in categories["data"]["categories"]
                                    if row.get("category_type") == "internal_semantic_grouping")
                    pages = (await client.call_tool("sb_list_pages", {
                        "category_id": semantic["category_id"], "limit": 200,
                    })).structured_content
                    page = next(row for row in pages["data"]["pages"]
                                if row.get("url", "").endswith("/sme/loans/working-capital/equipment-loan"))
                    read_page = (await client.call_tool("sb_read_page", {
                        "page_id": page["page_id"], "max_chars": 1200,
                    })).structured_content
                    self.assertIn(read_page["status"], {"ok", "partial"}, read_page)
                    self.assertTrue(read_page.get("sources"), read_page)

                    # Scenario 2: selected service ID comes from the catalog response.
                    catalog = (await client.call_tool("sb_services", {
                        "category_id": semantic["category_id"], "limit": 100,
                    })).structured_content
                    service = next(row for row in catalog["data"]["services"]
                                   if row.get("source_url", "").endswith("/sme/loans/working-capital/equipment-loan"))
                    detail = (await client.call_tool("sb_service_details", {
                        "service_id": service["service_id"],
                    })).structured_content
                    self.assertIn(detail["status"], {"ok", "partial"}, detail)
                    self.assertTrue(detail.get("sources"), detail)

                    # Scenario 3: search result ID flows directly into the detail tool.
                    searched = (await client.call_tool("sb_search", {
                        "query": "\u062a\u0633\u0647\u06cc\u0644\u0627\u062a",
                        "category_id": semantic["category_id"], "content_type": "service", "limit": 20,
                    })).structured_content
                    found = next(row for row in searched["data"]["items"]
                                 if row.get("item_type") == "service")
                    searched_detail = (await client.call_tool("sb_service_details", {
                        "service_id": found["item_id"],
                    })).structured_content
                    self.assertIn(searched_detail["status"], {"ok", "partial"}, searched_detail)
                    self.assertEqual(searched_detail["data"].get("service_id"), found["item_id"], searched_detail)
                    self.assertTrue(searched_detail.get("sources"), searched_detail)

                    # Scenario 4: digital systems are read from the registered MCP tool.
                    digital = (await client.call_tool("sb_digital_systems", {"limit": 100})).structured_content
                    self.assertTrue(digital["data"].get("systems"), digital)
                    self.assertTrue(digital.get("sources"), digital)

                    # Scenario 5: discover an official document page through MCP, then
                    # enumerate and read a PDF whose ID comes from that tool response.
                    circular_page = next(node for node in sitemap["data"]["nodes"]
                                         if (node.get("url") or "").endswith("/circular-letters"))
                    document_page = (await client.call_tool("sb_read_page", {
                        "page_id": circular_page["page_id"], "max_chars": 1800,
                    })).structured_content
                    self.assertIn(document_page["status"], {"ok", "partial"}, document_page)
                    documents = (await client.call_tool("sb_documents", {
                        "page_id": circular_page["page_id"], "limit": 50,
                    })).structured_content
                    self.assertEqual(documents["status"], "ok", documents)
                    self.assertTrue(documents["data"].get("documents"), documents)
                    pdf_doc = next(row for row in documents["data"]["documents"]
                                   if row.get("file_format") == "application/pdf")
                    document_read = (await client.call_tool("sb_read_document", {
                        "document_id": pdf_doc["document_id"], "page_range": "1-2",
                        "max_chars": 1800,
                    })).structured_content
                    self.assertEqual(document_read["status"], "ok", document_read)
                    self.assertTrue(document_read["coverage"].get("document_read"), document_read)
                    source_hash = document_read["sources"][0]["sha256"]
                    raw_body = (ROOT / "evidence" / "raw" / f"{source_hash}.body").read_bytes()
                    self.assertEqual(hashlib.sha256(raw_body).hexdigest(), source_hash)
                    independent_pdf = PdfReader(BytesIO(raw_body), strict=True)
                    independent_text = "\n".join(page.extract_text() or ""
                                               for page in independent_pdf.pages[:2])
                    returned_text = document_read["data"].get("content", "")
                    self.assertEqual(returned_text, independent_text[:1800])
                    self.assertTrue(returned_text.strip(), "PDF has no independently confirmed extractable text")

                    # Scenario 6: other public information families in one MCP process.
                    contact = (await client.call_tool("sb_contact", {})).structured_content
                    branches = (await client.call_tool("sb_branches", {"limit": 200})).structured_content
                    news = (await client.call_tool("sb_news", {"limit": 20})).structured_content
                    rss = (await client.call_tool("sb_rss", {"limit": 10})).structured_content
                    faq = (await client.call_tool("sb_faq", {"limit": 150})).structured_content
                    for value in (contact, branches, news, rss, faq):
                        self.assertTrue(value.get("sources"), value)
                    self.assertTrue(contact["data"].get("channels"), contact)
                    self.assertTrue(branches["data"].get("branches"), branches)
                    self.assertTrue(news["data"].get("news"), news)
                    self.assertTrue(faq["data"].get("faqs"), faq)

                    return {
                        "scenario_1_site": {
                            "status": "PASS_OFFLINE_MCP_STDIO",
                            "tools": ["sb_sitemap", "sb_categories", "sb_list_pages", "sb_read_page"],
                            "nodes_seen": sitemap["coverage"].get("discovered_nodes"),
                            "category_id_from_output": semantic["category_id"],
                            "page_id_from_output": page["page_id"],
                            "read_status": read_page["status"],
                        },
                        "scenario_2_services": {
                            "status": "PASS_OFFLINE_MCP_STDIO",
                            "service_id_from_output": service["service_id"],
                            "service_detail_status": detail["status"],
                            "catalog_completeness": catalog["coverage"].get("complete_catalog"),
                        },
                        "scenario_3_search_to_details": {
                            "status": "PASS_OFFLINE_MCP_STDIO",
                            "query": "\u062a\u0633\u0647\u06cc\u0644\u0627\u062a",
                            "item_id_from_output": found["item_id"],
                            "detail_status": searched_detail["status"],
                            "search_scope": searched["coverage"],
                        },
                        "scenario_4_digital_systems": {
                            "status": "PASS_OFFLINE_MCP_STDIO",
                            "entities": len(digital["data"]["systems"]),
                            "platforms_confirmed": digital["coverage"].get("platforms_confirmed"),
                        },
                        "scenario_5_documents": {
                            "status": "PASS_OFFLINE_MCP_STDIO_PDF_READ",
                            "discovered_page_id_from_sitemap": circular_page["page_id"],
                            "documents_observed": len(documents["data"].get("documents", [])),
                            "document_id_from_tool_output": pdf_doc["document_id"],
                            "title": pdf_doc.get("title"),
                            "live_read_corroboration": "reports/live_public_document_read_acceptance.json",
                            "offline_body_sha256": source_hash,
                            "raw_body_hash_valid": True,
                            "independent_pdf_text_matches": returned_text == independent_text[:1800],
                            "independently_extracted_chars": len(independent_text),
                        },
                        "scenario_6_public_information": {
                            "status": "PASS_OFFLINE_MCP_STDIO",
                            "contacts": len(contact["data"].get("channels", [])),
                            "branches": len(branches["data"].get("branches", [])),
                            "news": len(news["data"].get("news", [])),
                            "rss_feed_candidates": len(rss["data"].get("feeds", [])),
                            "faq_items": faq["coverage"].get("matched"),
                        },
                    }

        results = asyncio.run(exercise())
        report = {
            "mission": "SAMAN-PUBLIC-MCP-V3-W05",
            "status": "SIX_WORKFLOWS_POSITIVE_OFFLINE_REPLAY_WITH_SELECTED_LIVE_PDF_CORROBORATION",
            "source_basis": "hash-verified captured official public responses",
            "live_network_claim": False,
            "login_or_write": False,
            "tool_registration_count": 15,
            "scenarios": results,
            "test": "tests/test_w05_workflow_acceptance.py",
        }
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
