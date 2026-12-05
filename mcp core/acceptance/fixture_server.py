"""Synthetic MCP server used only by the acceptance harness tests."""
from __future__ import annotations

import os
import time

try:  # MCP SDK 2.x renamed FastMCP and moved its import path.
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # Keep local compatibility with existing SDK 1.x environments.
    from mcp.server.fastmcp import FastMCP

mcp = FastMCP("synthetic-bank-acceptance-fixture")
SUFFIXES = ("sitemap", "categories", "list_pages", "read_page", "services", "service_details",
            "search", "documents", "read_document", "digital_systems", "contact", "branches",
            "news", "rss", "faq")


def make_tool(suffix: str):
    def tool(query: str = ""):
        if os.environ.get("FIXTURE_DELAY_TOOL") == suffix:
            time.sleep(float(os.environ.get("FIXTURE_DELAY_SECONDS", "1")))
        if os.environ.get("FIXTURE_FAIL_TOOL") == suffix:
            raise RuntimeError("synthetic failure for isolated-tool resilience")
        if os.environ.get("FIXTURE_UNSUPPORTED") == suffix:
            return {"status": "not_supported", "data": [], "sources": [], "coverage": {}, "warnings": []}
        return {"status": "ok", "data": {"tool": suffix, "text": "سلام بانک آزمایشی", "items": [{"id": "fixture-1"}], "run_id": os.environ.get("SHAHAB_RUN_ID")},
                "sources": [{"url": "https://example.invalid/synthetic", "freshness": "offline"}],
                "freshness": "offline", "echo": query}
    tool.__name__ = "fx_" + suffix
    tool.__doc__ = "Synthetic offline fixture; contains no real bank data."
    return tool


PREFIX = os.environ.get("FIXTURE_TOOL_PREFIX", "fx")
for _suffix in SUFFIXES:
    mcp.tool(name=PREFIX + "_" + _suffix, description="Synthetic offline acceptance fixture")(make_tool(_suffix))


if __name__ == "__main__":
    mcp.run(transport="stdio")
