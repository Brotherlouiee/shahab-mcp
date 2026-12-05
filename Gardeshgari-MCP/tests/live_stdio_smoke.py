"""Bounded live MCP SDK stdio smoke for the bank profile."""
import asyncio, json, os, sys
from pathlib import Path
from datetime import datetime, timezone
from mcp import Client
from mcp.client.stdio import StdioServerParameters
ROOT=Path(__file__).resolve().parents[1]
async def main():
    p=StdioServerParameters(command=sys.executable,args=["-m","bank_project","--profile",str(ROOT/"config"/"bank_profile.json")],env=os.environ.copy())
    out={"started_at_utc":datetime.now(timezone.utc).isoformat(),"transport":"MCP SDK stdio"}
    async with Client(p,read_timeout_seconds=45) as c:
        out["registered_tools"]=[t.name for t in (await c.list_tools()).tools]
        r=await c.call_tool("tb_services",{"limit":20})
        out["is_error"]=bool(getattr(r,"isError",False))
        out["result"]=getattr(r,"structuredContent",None) or getattr(r,"structured_content",None)
        if out["result"] is None: out["content"]=[x.model_dump(mode="json") for x in r.content]
    out["finished_at_utc"]=datetime.now(timezone.utc).isoformat()
    dest=ROOT/"reports"/"live_stdio_smoke.json"
    dest.write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str)+"\\n",encoding="utf-8")
    print(json.dumps({"tools":len(out["registered_tools"]),"is_error":out["is_error"],"status":(out["result"] or {}).get("status")}))
asyncio.run(main())
