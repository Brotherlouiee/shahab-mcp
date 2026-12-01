from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sys
import unittest

from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PY = Path(sys.executable)
EXPECTED = {
    "sb_sitemap", "sb_categories", "sb_list_pages", "sb_read_page", "sb_services",
    "sb_service_details", "sb_search", "sb_documents", "sb_read_document",
    "sb_digital_systems", "sb_contact", "sb_branches", "sb_news", "sb_rss", "sb_faq",
}


class SamanMCPStdioTests(unittest.TestCase):
    def test_real_sdk_stdio_tools_and_public_snapshot(self) -> None:
        async def exercise() -> None:
            env = dict(os.environ)
            env["PYTHONPATH"] = str(SRC)
            env["SAMAN_MCP_OFFLINE"] = "1"
            env["SAMAN_MCP_STATE_DIR"] = str(ROOT / "test-state" / "stdio")
            params = StdioServerParameters(command=str(PY), args=["-m", "saman_mcp.server"],
                                           cwd=str(ROOT), env=env)
            async with Client(params, read_timeout_seconds=20) as client:
                listed = await client.list_tools()
                self.assertEqual({tool.name for tool in listed.tools}, EXPECTED)
                self.assertEqual(len(listed.tools), 15)
                self.assertTrue(all(tool.annotations and tool.annotations.read_only_hint for tool in listed.tools))

                listed_products = await client.call_tool("sb_services", {"category_id": "services"})
                data = listed_products.structured_content
                if data is None:
                    print(listed_products.model_dump_json().encode("unicode_escape").decode())
                self.assertEqual(data["status"], "partial")
                products = data["data"]["services"]
                self.assertEqual([p["title"] for p in products], ["تسهیلات تجهیزات و ماشین آلات"])
                service_id = products[0]["service_id"]

                details_result = await client.call_tool("sb_service_details", {"service_id": service_id})
                details = details_result.structured_content
                self.assertEqual(details["status"], "partial")
                product = details["data"]
                self.assertTrue(product["conditions"])
                self.assertTrue(product["required_documents"])
                self.assertIsNone(product["rate"])
                metadata = json.loads((ROOT / "src/saman_mcp/data/saman-equipment.json").read_text(encoding="utf-8"))
                self.assertEqual(product["source_sha256"], metadata["excerpt_sha256"])
                self.assertEqual(product["source_url"], metadata["url"])
                self.assertEqual(details["freshness"], "offline")

                sitemap = await client.call_tool("sb_sitemap", {"refresh": True, "limit": 10})
                self.assertEqual(sitemap.structured_content["status"], "partial")
                # A failed/blocked discovery attempt must not poison the next valid tool call.
                after_error = await client.call_tool("sb_service_details", {"service_id": service_id})
                self.assertEqual(after_error.structured_content["data"]["service_id"], service_id)

                page_id = next(x["page_id"] for x in sitemap.structured_content["data"]["nodes"]
                               if x["url"] == metadata["url"])
                page = await client.call_tool("sb_read_page", {"page_id": page_id, "max_chars": 5000})
                self.assertEqual(page.structured_content["status"], "partial")
                self.assertEqual(page.structured_content["freshness"], "offline")
                self.assertEqual(page.structured_content["sources"][0]["sha256"], metadata["excerpt_sha256"])

                missing = await client.call_tool("sb_service_details", {"service_id": "0" * 24})
                self.assertEqual(missing.structured_content["status"], "not_found")

        asyncio.run(exercise())


if __name__ == "__main__":
    unittest.main(verbosity=2)

