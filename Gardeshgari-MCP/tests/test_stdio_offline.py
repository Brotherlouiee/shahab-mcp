"""Offline MCP SDK contract/ID/status checks using only configured profile data."""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from live_all_tools import contract_errors
from shahab_mcp_core.contracts import TOOL_BY_NAME

ROOT = Path(__file__).resolve().parents[1]
PYTHON = Path(sys.executable)

class TourismOfflineStdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_list_tools_dynamic_category_chain_and_statuses(self):
        with tempfile.TemporaryDirectory() as td:
            temp = Path(td)
            profile = json.loads((ROOT / "config" / "bank_profile.json").read_text(encoding="utf-8"))
            profile["runtime"]["state_dir"] = "state"
            profile["runtime"]["evidence_dir"] = "evidence"
            cfg = temp / "bank_profile.json"
            cfg.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
            params = StdioServerParameters(
                command=str(PYTHON), args=["-m", "bank_project", "--profile", str(cfg)], cwd=ROOT
            )
            async with Client(params, read_timeout_seconds=12) as client:
                tools = (await client.list_tools()).tools
                self.assertEqual(len(tools), 15)
                self.assertEqual(len({t.name for t in tools}), 15)
                schemas={t.name:t.input_schema for t in tools}
                self.assertEqual(set(schemas), {"tb_"+name for name in TOOL_BY_NAME})
                self.assertTrue(all(not contract_errors(schemas["tb_"+name], spec.json_schema()) for name,spec in TOOL_BY_NAME.items()))
                cats = (await client.call_tool("tb_categories", {})).structured_content
                self.assertEqual(cats["status"], "ok")
                category = cats["data"]["items"][0]["category_id"]
                pages = (await client.call_tool("tb_list_pages", {"category_id": category})).structured_content
                self.assertIn(pages["status"], {"ok", "not_found"})
                unsupported = (await client.call_tool("tb_branches", {})).structured_content
                self.assertEqual(unsupported["status"], "not_supported")
                absent = (await client.call_tool("tb_service_details", {"service_id": "id-not-observed"})).structured_content
                self.assertEqual(absent["status"], "not_found")
                invalid = await client.call_tool("tb_sitemap", {"limit": 201})
                self.assertTrue(invalid.is_error)

if __name__ == "__main__":
    unittest.main(verbosity=2)
