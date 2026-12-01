"""Live, read-only MCP probe. Network failures are reported; TLS is never weakened."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sys
from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]


async def main() -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env.pop("SAMAN_MCP_OFFLINE", None)
    env["SAMAN_MCP_CAPTURE"] = "1"
    params = StdioServerParameters(command=sys.executable, args=["-m", "saman_mcp.server"],
                                   cwd=str(ROOT), env=env)
    evidence: dict = {"mission": "SAMAN-PUBLIC-MCP-V1", "transport": "official MCP SDK Client over STDIO",
                      "writes": 0, "login": 0, "tls_verification": "enabled"}
    async with Client(params, read_timeout_seconds=40) as client:
        tools = await client.list_tools()
        evidence["tools_registered"] = sorted(tool.name for tool in tools.tools)
        evidence["tool_count"] = len(tools.tools)
        sitemap_result = await client.call_tool("sb_sitemap", {"refresh": True, "limit": 250})
        sitemap = sitemap_result.structured_content
        evidence["sitemap"] = sitemap
        services_result = await client.call_tool("sb_services", {"category_id": "services", "limit": 50})
        services = services_result.structured_content
        evidence["services"] = services
        if services and services.get("data", {}).get("services"):
            candidates = services["data"]["services"]
            service = next((row for row in candidates if "equipment-loan" in row.get("source_url", "")), candidates[0])
            details_result = await client.call_tool("sb_service_details", {"service_id": service["service_id"]})
            evidence["service_details"] = details_result.structured_content
            page_id = next((p["page_id"] for p in (sitemap or {}).get("data", {}).get("nodes", [])
                            if p.get("url") == service.get("source_url")), None)
            if page_id:
                page_result = await client.call_tool("sb_read_page", {"page_id": page_id, "max_chars": 6000})
                evidence["read_page"] = page_result.structured_content
    report = ROOT / "reports" / "live_probe.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    statuses = {name: value.get("status") if isinstance(value, dict) else None
                for name, value in evidence.items() if name in {"sitemap", "services", "service_details", "read_page"}}
    print(json.dumps({"tool_count": evidence.get("tool_count"), "statuses": statuses,
                      "sitemap_nodes": len((sitemap or {}).get("data", {}).get("nodes", [])),
                      "services": len((services or {}).get("data", {}).get("services", [])),
                      "evidence_file": str(report.relative_to(ROOT))}, ensure_ascii=False))
    return 0 if evidence.get("tool_count") == 15 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

