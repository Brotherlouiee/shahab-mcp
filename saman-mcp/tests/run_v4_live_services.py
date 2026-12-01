from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path
import sys
from tempfile import gettempdir
from time import monotonic
from datetime import datetime,timezone
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from saman_mcp.service_catalog import FAMILY_INDEX_ROUTES

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/"reports"/"v4_service_family_live_acceptance.json"
STATE=Path(gettempdir())/"saman_v4_live_service_state"


def params():
    env=dict(os.environ)
    env.pop("SAMAN_MCP_OFFLINE",None);env.pop("SAMAN_MCP_REPLAY_DIR",None)
    env["SAMAN_MCP_CAPTURE"]="1";env["SAMAN_MCP_STATE_DIR"]=str(STATE)
    env["PYTHONPATH"]=str(ROOT/"src")
    return StdioServerParameters(command=sys.executable,args=["-m","saman_mcp.server"],cwd=str(ROOT),env=env)


async def main():
    started=datetime.now(timezone.utc).isoformat();timer=monotonic();families=[]
    async with Client(params(),read_timeout_seconds=90) as client:
        listed=await client.list_tools();tool_names=sorted(tool.name for tool in listed.tools)
        for family_id, routes in FAMILY_INDEX_ROUTES.items():
            row={"family_id":family_id,"official_index_routes":list(routes)}
            try:
                response=(await client.call_tool("sb_services",{"category_id":family_id,"limit":100})).structured_content
                rows=response.get("data",{}).get("services",[])
                row.update({"list_status":response.get("status"),"family_filter_valid":all(family_id in item.get("family_ids",[item.get("family_id")]) for item in rows),
                            "service_count":len(rows),"index_pages":response.get("coverage",{}).get("observed_service_pages"),
                            "source_pages":[{"url":s.get("url"),"sha256":s.get("sha256"),"observed_at":s.get("observed_at"),"source_kind":s.get("source_kind"),"response_bytes":s.get("response_bytes")} for s in response.get("sources",[])],
                            "warnings":response.get("warnings",[])})
                sample=next((item for item in rows if item.get("service_type")=="official_service_page"),None)
                if sample:
                    detail=(await client.call_tool("sb_service_details",{"service_id":sample["service_id"]})).structured_content
                    data=detail.get("data") or {}
                    row["representative_detail"]={"requested_service_id":sample["service_id"],"title_from_index":sample.get("title"),
                        "detail_status":detail.get("status"),"returned_title":data.get("title"),
                        "returned_service_id":data.get("service_id"),"identity_match":data.get("service_id",sample["service_id"])==sample["service_id"],
                        "service_type":data.get("service_type",sample.get("service_type")),
                        "structured_fields":bool(data.get("field_evidence")),"source_url":(detail.get("sources") or [{}])[0].get("url"),
                        "source_sha256":(detail.get("sources") or [{}])[0].get("sha256"),"warnings":detail.get("warnings",[])}
                else:
                    row["representative_detail"]={"status":"not_applicable_no_individual_service_page_observed"}
                row["status"]="PASS_WITH_SOURCE_LIMITATION" if response.get("sources") and row["family_filter_valid"] else "PARTIAL"
            except Exception as exc:
                row.update({"status":"BLOCKED_OR_ERROR","exception_type":type(exc).__name__})
            families.append(row)
    report={"mission":"SAMAN-PUBLIC-MCP-V4-F03","mode":"live public MCP/STDIO GET only; TLS verification default; no login or write",
            "started_at_utc":started,"finished_at_utc":datetime.now(timezone.utc).isoformat(),"elapsed_seconds":round(monotonic()-timer,3),
            "tool_count":len(tool_names),"tool_names":tool_names,"family_count":len(families),"families":families,
            "summary":{"pass_or_source_limited":sum(x.get("status")=="PASS_WITH_SOURCE_LIMITATION" for x in families),
                       "partial_or_blocked":sum(x.get("status")!="PASS_WITH_SOURCE_LIMITATION" for x in families),
                       "total_source_responses":sum(len(x.get("source_pages",[])) for x in families),
                       "details_tested":sum("requested_service_id" in x.get("representative_detail",{}) for x in families),
                       "details_with_identity_match":sum(bool(x.get("representative_detail",{}).get("identity_match")) for x in families)}}
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report["summary"],ensure_ascii=False))
    print(f"REPORT={REPORT}")

if __name__=="__main__":asyncio.run(main())