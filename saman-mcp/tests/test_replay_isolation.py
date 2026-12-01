"""One MCP process per tool: source-backed offline replay acceptance.

Captured, hash-verified public HTTPS responses are replayed; this is not a live
network test. The report intentionally omits branch/contact values and retains
counts/source hashes so evidence avoids unnecessary public personal data.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import unittest

from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "live_isolation_acceptance.json"


def page_id(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]


def service_id(url: str) -> str:
    return hashlib.sha256(("saman\0" + url).encode("utf-8")).hexdigest()[:24]


CASES = {
    "sb_sitemap": {"refresh": True, "limit": 50},
    "sb_categories": {},
    "sb_list_pages": {"category_id": "services", "limit": 50},
    "sb_read_page": {"page_id": page_id("https://www.sb24.com/"), "max_chars": 2000},
    "sb_services": {"category_id": "services", "limit": 50},
    "sb_service_details": {"service_id": service_id("https://www.sb24.com/sme/loans/working-capital/equipment-loan")},
    "sb_search": {"query": "تسهیلات", "limit": 20},
    "sb_documents": {},
    "sb_read_document": {"document_id": "unknown-document-id"},
    "sb_digital_systems": {},
    "sb_contact": {},
    "sb_branches": {"limit": 10},
    "sb_news": {"limit": 20},
    "sb_rss": {},
    "sb_faq": {"limit": 20},
}


def validate(name: str, result: dict) -> dict:
    status = result.get("status")
    data = result.get("data") or {}
    sources = result.get("sources") or []
    assert status in {"ok", "partial", "not_found", "not_supported", "blocked", "error"}, (name, result)
    assert isinstance(sources, list), name
    safe = {"tool": name, "status": status, "freshness": result.get("freshness"),
            "sources": [{"url": s.get("url"), "sha256": s.get("sha256"),
                         "observed_at": s.get("observed_at"), "source_kind": s.get("source_kind")}
                        for s in sources], "coverage": result.get("coverage", {}), "warnings": result.get("warnings", [])}
    if name == "sb_sitemap":
        assert data.get("nodes") and any(s.get("url", "").startswith("https://www.sb24.com/") for s in sources), result
        assert isinstance(data.get("edges"), list), result
        returned_ids = {node.get("node_id") or node.get("page_id") for node in data["nodes"]}
        assert all(edge.get("to_node_id") in returned_ids for edge in data["edges"]), result
        assert result.get("coverage", {}).get("complete_graph_for_returned_nodes") is True, result
        safe["count"] = len(data["nodes"])
        safe["edge_count"] = len(data["edges"])
    elif name == "sb_categories":
        assert data.get("categories") and sources, result
        safe["count"] = len(data["categories"])
    elif name == "sb_list_pages":
        assert data.get("pages") and sources, result
        safe["count"] = len(data["pages"])
    elif name == "sb_read_page":
        assert data.get("title") and data.get("text") and sources, result
        safe["title"] = data["title"]
        safe["text_chars"] = len(data["text"])
    elif name == "sb_services":
        assert data.get("services") and data.get("families") and sources, result
        assert all(x.get("service_id") and x.get("source_url", "").startswith("https://www.sb24.com/")
                   and x.get("service_type") in {"official_index", "official_service_page", "official_service_card"}
                   for x in data["services"]), result
        assert result.get("coverage", {}).get("complete_catalog") is False, result
        assert result.get("coverage", {}).get("observed_family_count") == 8, result
        assert len(data["services"]) >= 28, result
        observed_urls = {x.get("source_url") for x in data["services"]}
        assert {"https://www.sb24.com/deposit/short-term",
                "https://www.sb24.com/deposit/long-term"} <= observed_urls, result
        safe["count"] = len(data["services"])
        safe["family_count"] = len(data["families"])
        safe["observed_family_count"] = result["coverage"]["observed_family_count"]
        safe["sample_titles"] = [x.get("title") for x in data["services"][:3]]
    elif name == "sb_service_details":
        assert isinstance(data, dict) and data.get("title") and data.get("source_url") and sources, result
        assert "تجهیزات" in data["title"] and data.get("rate") is None, result
        assert data.get("financing_ratio", {}).get("percentage") == 80, result
        safe["title"] = data["title"]
        safe["completeness"] = data.get("completeness")
        safe["field_status"] = data.get("field_status")
    elif name == "sb_search":
        assert data.get("items") and sources, result
        safe["count"] = len(data["items"])
    elif name == "sb_documents":
        # Empty is acceptable only when actual pages were checked and no link was observed.
        assert data.get("documents") is not None and sources, result
        safe["count"] = len(data["documents"])
    elif name == "sb_read_document":
        # Negative lookup verifies a source-backed not-found result, not fabricated content.
        assert status == "not_found" and sources and result.get("error", {}).get("code") == "document_not_discovered", result
    elif name == "sb_digital_systems":
        assert data.get("systems") and sources, result
        import hashlib
        netbank_id = hashlib.sha256(b"saman-digital:netbank").hexdigest()[:20]
        mobillet_id = hashlib.sha256(b"saman-digital:mobillet").hexdigest()[:20]
        netbank = next((x for x in data["systems"] if x["system_id"] == netbank_id), None)
        mobillet = next((x for x in data["systems"] if x["system_id"] == mobillet_id), None)
        assert netbank and netbank["entity_kind"] == "independent_system" and netbank["platforms"] == ["web"], result
        assert any("webbankold" in v["url"] for v in netbank["versions"]), result
        assert mobillet and "android" in mobillet["platforms"] and mobillet["official_store_urls"], result
        assert any(d["platform"] == "ios" and d["availability"] != "confirmed" for d in mobillet["platform_details"]), result
        assert result["coverage"]["complete_digital_system_inventory"] is False, result
        assert result["coverage"]["unclassified_routes_returned"] == len(data["unclassified_routes"]), result
        safe["unclassified_external_routes"] = len(data["unclassified_routes"])
        safe["count"] = len(data["systems"])
        safe["coverage"] = result["coverage"]
        safe["systems"] = [{"name": x["official_name"], "entity_kind": x["entity_kind"],
                            "entrypoint_count": len(x["entrypoints"]), "platforms": x["platforms"]} for x in data["systems"]]
    elif name == "sb_contact":
        assert data.get("channels") and sources, result
        assert any(x.get("phone") == "0216422" for x in data["channels"]), result
        safe["count"] = len(data["channels"])
        safe["channel_types"] = sorted({x["channel_type"] for x in data["channels"]})
    elif name == "sb_branches":
        assert len(data.get("branches", [])) >= 5 and sources, result
        assert all(x.get("name") and x.get("city") and x.get("address") and x.get("phone") and x.get("source_url")
                   for x in data["branches"]), result
        safe["count"] = result["coverage"]["matched"]
    elif name == "sb_news":
        assert status in {"ok", "not_found"} and sources, result
        assert all(x.get("title") and x.get("source_url") for x in data.get("news", [])), result
        safe["count"] = len(data.get("news", []))
    elif name == "sb_rss":
        assert status in {"ok", "partial", "not_supported"} and sources, result
        feeds = data.get("feeds", [])
        if status == "partial":
            # Discovery is a valid bounded result; XML is only established by a separate feed_id read.
            assert feeds and result.get("coverage", {}).get("feeds_discovered") == len(feeds), result
            assert result.get("coverage", {}).get("xml_feed_validated") is False, result
            assert any(feed.get("feed_url", "").startswith("https://www.sb24.com/") for feed in feeds), result
        safe["count"] = len(feeds)
        safe["coverage"] = result.get("coverage", {})
    elif name == "sb_faq":
        assert len(data.get("faqs", [])) >= 5 and sources, result
        assert all(x.get("question") and x.get("answer") and x.get("source_url") and x.get("source_sha256")
                   for x in data["faqs"]), result
        safe["count"] = len(data["faqs"])
    return safe


class LiveIsolationAcceptance(unittest.TestCase):
    def test_each_tool_works_in_a_fresh_mcp_process(self) -> None:
        async def exercise() -> list[dict]:
            reports = []
            for name, arguments in CASES.items():
                state = ROOT / "test-state-replay" / name
                shutil.rmtree(state, ignore_errors=True)
                state.mkdir(parents=True, exist_ok=True)
                env = dict(os.environ)
                env["SAMAN_MCP_OFFLINE"] = "1"
                env.pop("SAMAN_MCP_CAPTURE", None)
                env["SAMAN_MCP_STATE_DIR"] = str(state)
                env["SAMAN_MCP_REPLAY_DIR"] = str(ROOT / "evidence" / "raw")
                env["PYTHONPATH"] = str(ROOT / "src")
                params = StdioServerParameters(command=sys.executable, args=["-m", "saman_mcp.server"],
                                               cwd=str(ROOT), env=env)
                async with Client(params, read_timeout_seconds=45) as client:
                    tools = await client.list_tools()
                    self.assertEqual(len(tools.tools), 15)
                    raw = await client.call_tool(name, arguments)
                    payload = raw.structured_content
                    self.assertIsInstance(payload, dict, name)
                    reports.append(validate(name, payload))
            return reports

        reports = asyncio.run(exercise())
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps({"evidence_mode": "offline replay of hash-verified captured public HTTPS responses",
                                      "live_network_claim": False, "transport": "MCP SDK STDIO",
                                      "fresh_process_per_tool": True, "tools": reports},
                                     ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertEqual(len(reports), 15)


if __name__ == "__main__":
    unittest.main(verbosity=2)
