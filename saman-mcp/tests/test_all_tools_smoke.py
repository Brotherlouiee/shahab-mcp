from __future__ import annotations

import asyncio
import os
import sys
import unittest
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]


class AllToolSmokeTests(unittest.TestCase):
    def test_each_registered_tool_returns_a_structured_status(self) -> None:
        async def exercise() -> None:
            env = dict(os.environ)
            env["SAMAN_MCP_OFFLINE"] = "1"
            env["PYTHONPATH"] = str(ROOT / "src")
            env["SAMAN_MCP_STATE_DIR"] = str(ROOT / "test-state" / "all-tools-smoke")
            params = StdioServerParameters(command=sys.executable, args=["-m", "saman_mcp.server"],
                                           cwd=str(ROOT), env=env)
            calls = {
                "sb_sitemap": {"limit": 5},
                "sb_categories": {},
                "sb_list_pages": {"category_id": "services"},
                "sb_read_page": {"page_id": "0" * 20},
                "sb_services": {"category_id": "services"},
                "sb_service_details": {"service_id": "0" * 24},
                "sb_search": {"query": "تسهیلات"},
                "sb_documents": {},
                "sb_read_document": {"document_id": "unknown"},
                "sb_digital_systems": {},
                "sb_contact": {},
                "sb_branches": {},
                "sb_news": {},
                "sb_rss": {},
                "sb_faq": {},
            }
            async with Client(params, read_timeout_seconds=30) as client:
                listed = await client.list_tools()
                self.assertEqual(len(listed.tools), 15)
                for name, arguments in calls.items():
                    with self.subTest(tool=name):
                        result = await client.call_tool(name, arguments)
                        self.assertIsNotNone(result.structured_content, name)
                        self.assertIn(result.structured_content["status"],
                                      {"ok", "partial", "not_found", "not_supported", "blocked", "error"})

        asyncio.run(exercise())


if __name__ == "__main__":
    unittest.main(verbosity=2)
