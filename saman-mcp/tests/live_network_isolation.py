"""Live network isolation probe for all 15 tools; does not fail closed on a
network outage, so every tool gets an independent process and its outcome is
recorded. It performs anonymous public GET reads only.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from test_replay_isolation import CASES

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "live_tools_retest.json"


def summarize(name: str, result: dict) -> dict:
    data = result.get("data") or {}
    count = None
    for key in ("nodes", "categories", "pages", "services", "items", "documents", "systems", "channels", "branches", "news", "feeds", "faqs"):
        if isinstance(data.get(key), list):
            count = len(data[key]); break
    return {"tool": name, "status": result.get("status"), "freshness": result.get("freshness"),
            "source_count": len(result.get("sources") or []),
            "sources": [{"url": x.get("url"), "sha256": x.get("sha256"),
                         "observed_at": x.get("observed_at"), "source_kind": x.get("source_kind")}
                        for x in result.get("sources") or []],
            "count": count, "warnings": result.get("warnings", []),
            "error_code": (result.get("error") or {}).get("code")}


async def main() -> None:
    outcomes = []
    for name, arguments in CASES.items():
        state = ROOT / "test-state-live-probe" / name
        shutil.rmtree(state, ignore_errors=True)
        state.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ)
        env.pop("SAMAN_MCP_OFFLINE", None)
        env.pop("SAMAN_MCP_REPLAY_DIR", None)
        env.pop("SAMAN_MCP_CAPTURE", None)
        env["SAMAN_MCP_STATE_DIR"] = str(state)
        env["PYTHONPATH"] = str(ROOT / "src")
        params = StdioServerParameters(command=sys.executable, args=["-m", "saman_mcp.server"],
                                       cwd=str(ROOT), env=env)
        try:
            async with Client(params, read_timeout_seconds=45) as client:
                registered = await client.list_tools()
                raw = await client.call_tool(name, arguments)
                payload = raw.structured_content
                if not isinstance(payload, dict):
                    outcomes.append({"tool": name, "status": "MCP_PROTOCOL_ERROR",
                                     "registered_tool_count": len(registered.tools),
                                     "protocol_error": "structured_output_missing"})
                else:
                    row = summarize(name, payload)
                    row["registered_tool_count"] = len(registered.tools)
                    outcomes.append(row)
        except Exception as exc:
            outcomes.append({"tool": name, "status": "PROCESS_ERROR", "exception_type": type(exc).__name__,
                             "message": str(exc)[:300]})
    REPORT.write_text(json.dumps({"mission": "SAMAN-PUBLIC-MCP-V2",
                                  "executed_at": datetime.now(timezone.utc).isoformat(),
                                  "network_mode": "live_attempt_no_replay", "tls_verification": "enabled",
                                  "login_attempts": 0, "write_attempts": 0,
                                  "fresh_process_per_tool": True, "tools": outcomes},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"tools": len(outcomes),
                      "statuses": {x["tool"]: x["status"] for x in outcomes},
                      "report": str(REPORT.relative_to(ROOT))}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
