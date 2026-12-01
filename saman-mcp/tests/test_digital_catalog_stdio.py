"""Exercise the digital-systems MCP tool and its filters in an isolated STDIO process."""
from __future__ import annotations
import asyncio
import hashlib
import os
from pathlib import Path
import sys
import unittest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/"test-state-digital-catalog-stdio"


def params():
    env=dict(os.environ)
    env["SAMAN_MCP_OFFLINE"]="1"
    env["SAMAN_MCP_STATE_DIR"]=str(STATE)
    env["SAMAN_MCP_REPLAY_DIR"]=str(ROOT/"evidence"/"raw")
    env["PYTHONPATH"]=str(ROOT/"src")
    return StdioServerParameters(command=sys.executable,args=["-m","saman_mcp.server"],cwd=str(ROOT),env=env)


class DigitalCatalogStdioTests(unittest.TestCase):
    def test_real_mcp_tool_identity_and_query_platform_filters(self):
        async def run():
            async with Client(params(),read_timeout_seconds=30) as client:
                tools=await client.list_tools()
                self.assertEqual(len(tools.tools),15)
                all_rows=(await client.call_tool("sb_digital_systems",{})).structured_content
                android=(await client.call_tool("sb_digital_systems",{"platform":"android"})).structured_content
                ios=(await client.call_tool("sb_digital_systems",{"platform":"ios"})).structured_content
                netbank=(await client.call_tool("sb_digital_systems",{"query":"webbank"})).structured_content
                return all_rows,android,ios,netbank
        all_rows,android,ios,netbank=asyncio.run(run())
        self.assertEqual(all_rows["status"],"ok")
        self.assertTrue(all_rows["sources"])
        self.assertTrue(all_rows["data"].get("external_references"))
        self.assertEqual(all_rows["coverage"]["external_references_returned"],
                         len(all_rows["data"]["external_references"]))
        self.assertTrue(all(x["destination_fetched"] is False
                            for x in all_rows["data"]["external_references"]))
        self.assertEqual(android["coverage"]["systems_returned"],1)
        self.assertIn("android", android["data"]["systems"][0]["platforms"])
        self.assertEqual(ios["coverage"]["systems_returned"],1)
        ios_detail=ios["data"]["systems"][0]["platform_details"]
        self.assertTrue(any(x["platform"]=="ios" and x["availability"]=="published_by_official_page" for x in ios_detail))
        pwa_detail=all_rows["data"]["systems"][0]["platform_details"]
        self.assertTrue(any(x["platform"]=="pwa" and x["availability"]=="unverified" and x["destination_fetched"] is False for x in pwa_detail))
        self.assertEqual(netbank["coverage"]["systems_returned"],1)
        expected=hashlib.sha256(b"saman-digital:netbank").hexdigest()[:20]
        self.assertEqual(netbank["data"]["systems"][0]["system_id"],expected)
        self.assertFalse(all_rows["coverage"]["complete_digital_system_inventory"])

if __name__=="__main__": unittest.main(verbosity=2)
