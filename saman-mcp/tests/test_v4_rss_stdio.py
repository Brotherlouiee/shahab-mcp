from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from saman_mcp import server

ROOT=Path(__file__).resolve().parents[1]
STATE=Path(tempfile.mkdtemp(prefix="saman_v4_rss_stdio_"))
QUERIES=["تسهیلات","تسهيلات","تجهیزات"]

def params(offline=True):
    env=dict(os.environ)
    env.pop("SAMAN_MCP_REPLAY_DIR",None)
    env["SAMAN_MCP_OFFLINE"]="1" if offline else "0"
    if not offline: env["SAMAN_MCP_REPLAY_DIR"]=str(ROOT/"evidence"/"raw")
    env["SAMAN_MCP_STATE_DIR"]=str(STATE)
    env["PYTHONPATH"]=str(ROOT/"src")
    env["PYTHONWARNINGS"]="error::DeprecationWarning"
    return StdioServerParameters(command=sys.executable,args=["-m","saman_mcp.server"],cwd=str(ROOT),env=env)

class V4McpEncodingTests(unittest.TestCase):
    def test_direct_and_json_serializations_preserve_search_semantics(self):
        server.PAGES=server._seed_pages()
        server.MENU_CATEGORIES={}
        server.SERVICE_ROUTES={}
        for query in QUERIES:
            direct=server.sb_search(query)
            for ensure_ascii in (False,True):
                payload=json.dumps({"query":query},ensure_ascii=ensure_ascii)
                decoded=json.loads(payload)
                via_json=server.sb_search(decoded["query"])
                self.assertEqual([x["item_id"] for x in direct.data["items"]],
                                 [x["item_id"] for x in via_json.data["items"]])
                self.assertEqual(direct.status,via_json.status)

    def test_real_mcp_stdio_search_accepts_persian_direct_input(self):
        server.PAGES=server._seed_pages()
        server.MENU_CATEGORIES={}
        server.SERVICE_ROUTES={}
        async def run():
            async with Client(params(),read_timeout_seconds=30) as client:
                tools=await client.list_tools()
                self.assertEqual(len(tools.tools),15)
                results=[]
                for query in QUERIES:
                    result=(await client.call_tool("sb_search",{"query":query})).structured_content
                    results.append(result)
                return results
        actual=asyncio.run(run())
        for query,direct in zip(QUERIES,actual):
            expected=server.sb_search(query)
            self.assertEqual(direct["status"],expected.status)
            self.assertEqual([x["item_id"] for x in direct["data"]["items"]],
                             [x["item_id"] for x in expected.data["items"]])

    def test_rss_discovery_then_feed_id_read_over_real_stdio(self):
        async def run():
            async with Client(params(offline=False),read_timeout_seconds=60) as client:
                discovered=(await client.call_tool("sb_rss",{})).structured_content
                feeds=discovered["data"]["feeds"]
                self.assertTrue(feeds,discovered)
                feed_id=feeds[0]["feed_id"]
                read=(await client.call_tool("sb_rss",{"feed_id":feed_id,"limit":20})).structured_content
                return discovered,read
        os.environ["SAMAN_MCP_REPLAY_DIR"]=str(ROOT/"evidence"/"raw")
        try: discovered,read=asyncio.run(run())
        finally: os.environ.pop("SAMAN_MCP_REPLAY_DIR",None)
        self.assertEqual(discovered["status"],"partial")
        self.assertEqual(read["status"],"ok")
        self.assertEqual(read["coverage"]["items"],9)
        self.assertEqual(len(read["data"]["items"]),9)
        self.assertEqual(read["freshness"],"offline")

if __name__=="__main__":unittest.main(verbosity=2)