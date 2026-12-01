from __future__ import annotations
import asyncio,json,os,sys,tempfile
from datetime import datetime,timezone
from pathlib import Path
from time import monotonic
from mcp import Client
from mcp.client.stdio import StdioServerParameters
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/"reports"/"v4_final_patch_live_acceptance.json"
async def main():
 start=datetime.now(timezone.utc).isoformat(); t=monotonic(); state=Path(tempfile.gettempdir())/"saman_v4_final_patch_live_state";state.mkdir(exist_ok=True)
 env=dict(os.environ);env.pop("SAMAN_MCP_OFFLINE",None);env.pop("SAMAN_MCP_REPLAY_DIR",None);env["SAMAN_MCP_CAPTURE"]="1";env["SAMAN_MCP_STATE_DIR"]=str(state);env["PYTHONPATH"]=str(ROOT/"src")
 params=StdioServerParameters(command=sys.executable,args=["-m","saman_mcp.server"],cwd=str(ROOT),env=env)
 report={"mission":"SAMAN-MCP-V4-FINAL-PATCH-LIVE","mode":"real MCP SDK/STDIO; anonymous official HTTPS GET only; TLS verify=True; no login/form/write/financial action","started_at_utc":start,"transport":"MCP STDIO","tls_verification":"httpx.Client(verify=True); normal certificate validation","tools":{},"workflows":[],"source_limitations":[]}
 async with Client(params,read_timeout_seconds=90) as client:
  tools=(await client.list_tools()).tools; report["tools"]={"count":len(tools),"names":sorted(x.name for x in tools),"status":"PASS" if len(tools)==15 else "FAIL"}
  async def family_detail(family, predicate, label):
   listed=(await client.call_tool("sb_services",{"category_id":family,"limit":100})).structured_content
   result={"workflow":label,"family":family,"list_status":listed.get("status"),"list_sources":listed.get("sources",[]),"list_coverage":listed.get("coverage",{})}
   rows=(listed.get("data") or {}).get("services",[]); selected=next((x for x in rows if predicate(x)),None)
   if not selected:
    result.update({"status":"SOURCE_LIMITATION","listed_count":len(rows),"reason":"no matching public page/card observed"});report["source_limitations"].append(result);report["workflows"].append(result);return
   result["service_id_from_list_output"]=selected.get("service_id");result["listed_title"]=selected.get("title");result["listed_type"]=selected.get("service_type")
   detail=(await client.call_tool("sb_service_details",{"service_id":selected["service_id"]})).structured_content
   data=detail.get("data") or {}; result.update({"detail_status":detail.get("status"),"detail_data":data,"detail_sources":detail.get("sources",[]),"detail_coverage":detail.get("coverage",{}),"warnings":detail.get("warnings",[])})
   result["source_kinds"]=sorted({x.get("source_kind","unknown") for x in result["list_sources"]+result["detail_sources"]})
   if label=="payment_card":
    ok=bool(data.get("sections")) and data.get("service_type")=="official_service_card" and detail.get("coverage",{}).get("destination_fetched") is False and data.get("destination_origin_verified") is False
   elif label=="loan_detail":
    ok=bool(detail.get("coverage",{}).get("structured_loan_fields")) and bool(data.get("published_sections")) and data.get("section_schema")=="published_sections_v2" and bool(data.get("source_sha256"))
   else:
    ok=detail.get("status") in ("ok","partial") and bool(data.get("sections")) and data.get("section_schema")=="published_sections_v2" and bool(data.get("source_sha256"))
   live_observed=any(s.get("source_kind")=="live" for s in result["list_sources"]+result["detail_sources"])
   live_index_hash_match=(label!="payment_card" or bool(result["list_sources"] and data.get("source_sha256")==result["list_sources"][0].get("sha256")))
   result["acceptance_assertions_passed"]=ok;result["live_source_observed"]=live_observed;result["live_index_hash_match"]=live_index_hash_match
   result["status"]="PASS" if ok and live_observed and live_index_hash_match else ("REPLAY_OR_NONLIVE" if ok else "FAIL")
   report["workflows"].append(result)
  await family_detail("payments",lambda x:x.get("service_type")=="official_service_card","payment_card")
  await family_detail("loans",lambda x:x.get("source_url","").endswith("/equipment-loan"),"loan_detail")
  await family_detail("digital_services",lambda x:x.get("source_url","").endswith("/e-services/e-banking"),"digital_page")
 payment=next((w for w in report["workflows"] if w.get("workflow")=="payment_card"),None)
 if payment and (payment.get("detail_data") or {}).get("published_outbound_url"):
  report["source_limitations"].append({"workflow":"payment_card","limitation":"published short-link destination is outside the verified origin allowlist; card data came from the live bank page and the destination was not fetched"})
 report["finished_at_utc"]=datetime.now(timezone.utc).isoformat();report["elapsed_seconds"]=round(monotonic()-t,3)
 successful=report["tools"]["status"]=="PASS" and len(report["workflows"])==3 and all(x.get("status")=="PASS" for x in report["workflows"])
 report["summary"]={"status":"PASS_WITH_DOCUMENTED_LIMITATIONS" if successful and report["source_limitations"] else ("PASS" if successful else "PARTIAL"),"tool_count":report["tools"]["count"],"workflows_passed":sum(x.get("status")=="PASS" for x in report["workflows"]),"workflows_total":len(report["workflows"]),"source_limitations":len(report["source_limitations"]),"live_source_workflows":sum(bool(x.get("live_source_observed")) for x in report["workflows"])}
 REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");print(json.dumps(report["summary"],ensure_ascii=False));print("REPORT="+str(REPORT))
if __name__=="__main__":asyncio.run(main())
