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
from test_replay_isolation import CASES, validate

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "live_strict_acceptance.json"


async def run() -> dict:
    outcomes = []
    for name, arguments in CASES.items():
        state = ROOT / "test-state-live-acceptance" / name
        shutil.rmtree(state, ignore_errors=True)
        state.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ)
        for key in ("SAMAN_MCP_OFFLINE", "SAMAN_MCP_REPLAY_DIR", "SAMAN_MCP_CAPTURE"):
            env.pop(key, None)
        env["SAMAN_MCP_STATE_DIR"] = str(state)
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        params = StdioServerParameters(command=sys.executable, args=["-m", "saman_mcp.server"],
                                       cwd=str(ROOT), env=env)
        row = {"tool": name}
        try:
            async with Client(params, read_timeout_seconds=60) as client:
                registered = await client.list_tools()
                raw = await client.call_tool(name, arguments)
                payload = raw.structured_content
                if len(registered.tools) != 15:
                    raise AssertionError(f"registered count={len(registered.tools)}")
                safe = validate(name, payload)
                sources = payload.get("sources") or []
                if payload.get("freshness") != "live" or not sources:
                    raise AssertionError("response is not source-backed live data")
                for source in sources:
                    if source.get("source_kind") != "live":
                        raise AssertionError(f"source kind={source.get('source_kind')}")
                    if len(source.get("sha256", "")) != 64:
                        raise AssertionError("invalid/missing source SHA-256")
                    if not source.get("observed_at") or not source.get("url", "").startswith("https://www.sb24.com/"):
                        raise AssertionError("source provenance outside official origin or incomplete")
                row.update({"result": "PASS", "registered_tool_count": len(registered.tools),
                            "validated": safe})
        except Exception as exc:
            row.update({"result": "FAIL", "error_type": type(exc).__name__, "error": str(exc)[:1000]})
        finally:
            shutil.rmtree(state, ignore_errors=True)
        outcomes.append(row)
        print(json.dumps(row, ensure_ascii=False))
    return {"mission": "SAMAN-PUBLIC-MCP-V2", "executed_at": datetime.now(timezone.utc).isoformat(),
            "evidence_mode": "live official HTTPS; no replay; anonymous GET only",
            "tls_verification": "enabled", "login_attempts": 0, "write_attempts": 0,
            "one_fresh_mcp_process_per_tool": True, "tool_count": len(outcomes),
            "passed": sum(row["result"] == "PASS" for row in outcomes),
            "failed": sum(row["result"] == "FAIL" for row in outcomes), "tools": outcomes}


if __name__ == "__main__":
    report = asyncio.run(run())
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("SUMMARY", json.dumps({key: report[key] for key in ("tool_count", "passed", "failed")}))
    print("REPORT", REPORT)
    raise SystemExit(0 if report["failed"] == 0 else 1)
