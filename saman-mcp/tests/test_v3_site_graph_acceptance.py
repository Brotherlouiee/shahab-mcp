"""Source-backed MCP graph, pagination, read and restart acceptance for V3."""
from __future__ import annotations

import asyncio
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
import unittest

from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]
STATE = (ROOT / "test-state-v3-site-graph").resolve()
REPORT = ROOT / "reports" / "v3_site_graph_acceptance.json"
TARGETS = {
    "loan": "https://www.sb24.com/sme/loans/working-capital/equipment-loan",
    "branch": "https://www.sb24.com/contact-us/branches/tehran-branches",
    "digital_service": "https://www.sb24.com/e-services/e-banking/mobillet/open-account",
}


def page_id(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]


def parameters() -> StdioServerParameters:
    env = dict(os.environ)
    env["SAMAN_MCP_OFFLINE"] = "1"
    env["SAMAN_MCP_STATE_DIR"] = str(STATE)
    env["SAMAN_MCP_REPLAY_DIR"] = str(ROOT / "evidence" / "raw")
    env["PYTHONPATH"] = str(ROOT / "src")
    return StdioServerParameters(command=sys.executable, args=["-m", "saman_mcp.server"],
                                 cwd=str(ROOT), env=env)


class V3SiteGraphAcceptance(unittest.TestCase):
    def test_graph_pagination_positive_reads_and_registry_restart(self) -> None:
        self.assertTrue(STATE.is_relative_to(ROOT.resolve()), "test state must remain under project root")
        if STATE.exists():
            shutil.rmtree(STATE)
        STATE.mkdir(parents=True)
        started = time.perf_counter()

        async def exercise() -> dict:
            first_nodes, all_edges = [], []
            page_tokens, page_count = set(), 0
            async with Client(parameters(), read_timeout_seconds=45) as client:
                tool_list = await client.list_tools()
                names = {tool.name for tool in tool_list.tools}
                self.assertEqual(len(names), 15)
                token = None
                while True:
                    args = {"refresh": page_count == 0, "limit": 80}
                    if token is not None:
                        args["page_token"] = token
                    call = await client.call_tool("sb_sitemap", args)
                    result = call.structured_content
                    self.assertEqual(result["status"], "ok", result)
                    data = result["data"]
                    self.assertIsInstance(data.get("edges"), list)
                    first_nodes.extend(data["nodes"])
                    all_edges.extend(data["edges"])
                    page_count += 1
                    token = data.get("next_page_token")
                    if token is None:
                        break
                    self.assertNotIn(token, page_tokens)
                    page_tokens.add(token)
                ids = [node.get("node_id") or node.get("page_id") for node in first_nodes]
                self.assertEqual(len(ids), len(set(ids)), "sitemap pagination duplicated nodes")
                self.assertEqual(len(first_nodes), 296)
                node_by_id = {node.get("node_id") or node.get("page_id"): node for node in first_nodes}
                node_by_url = {node.get("url"): node for node in first_nodes if node.get("url")}
                self.assertIn("https://www.sb24.com/", node_by_url)
                self.assertNotEqual(node_by_url["https://www.sb24.com/"]["title"], "Untitled page")
                self.assertFalse(any(edge["from_node_id"] == edge["to_node_id"] for edge in all_edges))
                for edge in all_edges:
                    self.assertIn(edge["to_node_id"], node_by_id)

                paths, reads = {}, {}
                for family, url in TARGETS.items():
                    node = node_by_url[url]
                    chain, seen = [], set()
                    while node:
                        nid = node.get("node_id") or node.get("page_id")
                        if nid in seen:
                            break
                        seen.add(nid)
                        chain.append(nid)
                        parents = node.get("parent_ids", [])
                        node = node_by_id.get(parents[0]) if parents else None
                    chain.reverse()
                    self.assertGreaterEqual(len(chain), 3, (family, chain))
                    paths[family] = {"depth": len(chain), "node_ids": chain}
                    read = await client.call_tool("sb_read_page", {"page_id": page_id(url), "max_chars": 4000})
                    payload = read.structured_content
                    self.assertIn(payload["status"], {"ok", "partial"}, payload)
                    self.assertTrue(payload["data"].get("title"), payload)
                    self.assertTrue(payload["data"].get("text"), payload)
                    reads[family] = {"status": payload["status"], "title": payload["data"]["title"],
                                     "text_chars": len(payload["data"]["text"]),
                                     "source_sha256": payload["sources"][0]["sha256"]}

                categories_call = await client.call_tool("sb_categories", {"limit": 200})
                categories = categories_call.structured_content
                self.assertEqual(categories["status"], "ok")
                self.assertGreaterEqual(categories["coverage"]["matched"], 90)
                category_types = Counter(row["category_type"] for row in categories["data"]["categories"])
                self.assertEqual(categories["coverage"]["matched"], len(categories["data"]["categories"]))
                self.assertEqual(category_types["official_url_category"], categories["coverage"]["official_url_categories"])
                self.assertEqual(category_types["official_menu_without_url"], categories["coverage"]["menu_only_categories"])
                self.assertEqual(category_types["root"], 1)
                self.assertEqual(category_types["internal_semantic_grouping"], 1)
                self.assertEqual(sum(category_types.values()), categories["coverage"]["matched"])
                services_call = await client.call_tool("sb_list_pages", {"category_id": "services", "limit": 100})
                services = services_call.structured_content
                self.assertEqual(services["status"], "ok")
                self.assertGreater(len(services["data"]["pages"]), 0)

            async with Client(parameters(), read_timeout_seconds=45) as restarted:
                same_tools = await restarted.list_tools()
                self.assertEqual(len(same_tools.tools), 15)
                read = await restarted.call_tool("sb_read_page", {"page_id": page_id(TARGETS["loan"]), "max_chars": 4000})
                persisted = read.structured_content
                self.assertIn(persisted["status"], {"ok", "partial"}, persisted)
                self.assertTrue(persisted["data"].get("text"), persisted)
            return {"mcp_tools": len(tool_list.tools), "sitemap_pages": page_count,
                    "unique_nodes": len(first_nodes), "returned_edges": len(all_edges),
                    "observed_category_types": {**categories["coverage"], "category_type_counts": dict(category_types)},
                    "categories_returned": len(categories["data"]["categories"]),
                    "service_pages_returned": len(services["data"]["pages"]), "positive_read_paths": paths,
                    "positive_reads": reads, "persistent_read_after_restart": persisted["status"]}

        payload = asyncio.run(exercise())
        payload.update({"evidence_mode": "MCP STDIO over verified, hash-checked offline replays of captured public HTTPS bodies",
                        "live_network_claim": False, "tls_claim": "inherited only from capture metadata; no live TLS handshake in this test",
                        "elapsed_seconds": round(time.perf_counter() - started, 3), "complete_site_coverage": False})
        REPORT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertEqual(payload["positive_reads"].keys(), TARGETS.keys())


if __name__ == "__main__":
    unittest.main(verbosity=2)
