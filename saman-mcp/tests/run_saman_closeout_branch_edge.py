from __future__ import annotations
import asyncio, json, os, sys, tempfile, time
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "saman_closeout_branch_edge.json"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

async def main():
    started = time.monotonic()
    trace = []
    with tempfile.TemporaryDirectory(prefix="saman-closeout-branch-") as state:
        env = dict(os.environ)
        env.update({"PYTHONPATH": str(ROOT / "src"), "SAMAN_MCP_STATE_DIR": state,
                    "SAMAN_MCP_CAPTURE": "1"})
        env.pop("SAMAN_MCP_OFFLINE", None)
        env.pop("SAMAN_MCP_REPLAY_DIR", None)
        params = StdioServerParameters(command=sys.executable, args=["-m", "saman_mcp.server"],
                                       cwd=str(ROOT), env=env)
        async with Client(params, read_timeout_seconds=45) as client:
            for city in ("\u0634\u06cc\u0631\u0627\u0632", "\u0627\u06cc\u0646-\u0634\u0647\u0631-\u0648\u062c\u0648\u062f-\u0646\u062f\u0627\u0631\u062f"):
                result = (await client.call_tool("sb_branches", {"city": city, "limit": 100})).structured_content
                trace.append({"city": city, "result": result})
    payload = {"test_name": "live MCP/STDIO branch table positive filter and valid no-match negative",
               "online": True, "tls_verification": "default verify=True", "duration_seconds": round(time.monotonic()-started, 3),
               "positive": {"status": trace[0]["result"]["status"], "codes": sorted(x["branch_code"] for x in trace[0]["result"]["data"]["branches"])},
               "negative": {"status": trace[1]["result"]["status"], "matched": trace[1]["result"]["coverage"]["matched"],
                            "sources_present": bool(trace[1]["result"]["sources"])}, "trace": trace}
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in payload.items() if k!="trace"}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
