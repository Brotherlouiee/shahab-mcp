from __future__ import annotations
import argparse, asyncio, json, os, sys, time
from pathlib import Path
from datetime import datetime, timezone
from mcp import Client
from mcp.client.stdio import StdioServerParameters


def expand(value, project_root, python):
    if isinstance(value, str):
        return value.replace("${PROJECT_ROOT}", str(project_root)).replace("${PYTHON}", str(python))
    if isinstance(value, list): return [expand(x, project_root, python) for x in value]
    if isinstance(value, dict): return {k: expand(v, project_root, python) for k, v in value.items()}
    return value


def load_profile(path: Path):
    profile=json.loads(path.read_text(encoding="utf-8"))
    required=("official_domains","tool_prefix","mcp_command","mcp_args","project_root","state_dir","families")
    missing=[key for key in required if key not in profile]
    if missing: raise ValueError("profile_missing:"+",".join(missing))
    if not profile.get("site_name",profile.get("bank_name")): raise ValueError("profile_site_name_required")
    if not isinstance(profile["official_domains"],list) or not profile["official_domains"]:
        raise ValueError("profile_official_domains_required")
    if not isinstance(profile["families"],list): raise ValueError("profile_families_must_be_list")
    return profile


def resolve_json_path(root, expr, outputs):
    parts=expr.split("."); value=outputs[parts.pop(0)]
    for part in parts:
        if part.endswith("]"):
            name,index=part[:-1].split("["); value=value[name][int(index)]
        else: value=value[part]
    return value


def _matches_value(actual, expected, outputs):
    if isinstance(expected, dict) and "op" in expected:
        op=expected["op"]
        if op=="non_empty": return actual is not None and actual!="" and actual!=[] and actual!={}
        if op=="equals": return actual==expected.get("value")
        if op=="contains":
            needle=expected.get("value")
            return needle in actual if isinstance(actual,(str,list,tuple,set)) else False
        if op=="starts_with": return isinstance(actual,str) and actual.startswith(str(expected.get("value","")))
        raise ValueError("unsupported_nested_assertion_op:"+str(op))
    if isinstance(expected,dict):
        return isinstance(actual,dict) and all(key in actual and _matches_value(actual[key],value,outputs) for key,value in expected.items())
    return actual==expected


def evaluate_content_assertions(response, assertions, outputs):
    """Evaluate profile-authored content checks against tool output, independent of bank identity."""
    results=[]
    for index,rule in enumerate(assertions or []):
        path="result."+rule["path"]
        try: actual=resolve_json_path(None,path,{**outputs,"result":response}); error=None
        except (KeyError,IndexError,ValueError,TypeError) as exc: actual=None; error=type(exc).__name__
        op=rule["op"]; passed=False
        try:
            if op=="exists": passed=error is None and actual is not None
            elif op=="non_empty": passed=error is None and actual is not None and actual!="" and actual!=[] and actual!={}
            elif op=="equals": passed=error is None and actual==rule.get("expected")
            elif op=="equals_output":
                expected=resolve_json_path(None,rule["expected_from"],outputs)
                passed=error is None and actual==expected
            elif op=="contains":
                expected=rule.get("expected")
                passed=error is None and (expected in actual if isinstance(actual,(str,list,tuple,set)) else False)
            elif op=="starts_with": passed=error is None and isinstance(actual,str) and actual.startswith(str(rule.get("expected","")))
            elif op=="contains_object":
                expected=rule.get("expected",{})
                passed=error is None and isinstance(actual,list) and any(_matches_value(row,expected,outputs) for row in actual)
            elif op=="all_match":
                expected=rule.get("expected",{})
                passed=error is None and isinstance(actual,list) and bool(actual) and all(_matches_value(row,expected,outputs) for row in actual)
            else: raise ValueError("unsupported_content_assertion_op:"+str(op))
        except (KeyError,IndexError,ValueError,TypeError) as exc: error=type(exc).__name__; passed=False
        result={"id":rule.get("id",f"assertion_{index+1}"),"path":rule["path"],"op":op,"passed":passed}
        if error: result["evaluation_error"]=error
        if isinstance(actual,list): result["observed_count"]=len(actual)
        results.append(result)
    return results


def _profile_case(profile, family):
    return next((case for case in profile.get("family_content_assertions",[]) if case.get("family")==family),{})


def _assertion_passed(results):
    return all(item["passed"] for item in results)


async def run(profile, profile_path, output_path):
    project=Path(profile["project_root"]).resolve(); python=sys.executable
    resolved=expand(profile,project,python)
    state=Path(resolved["state_dir"]); state.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy(); env.update({str(k):str(v) for k,v in resolved.get("env",{}).items()})
    if resolved.get("replay_dir"): env[resolved.get("replay_env_var","MCP_REPLAY_DIR")]=str(resolved["replay_dir"])
    env[resolved.get("state_env_var","MCP_STATE_DIR")]=str(state)
    params=StdioServerParameters(command=resolved["mcp_command"],args=resolved["mcp_args"],cwd=str(resolved.get("cwd",project)),env=env)
    start=datetime.now(timezone.utc); t0=time.monotonic(); report={"profile":profile.get("site_name",profile.get("bank_name","unknown-site")),"profile_path":str(profile_path),"official_domains":profile["official_domains"],"tool_prefix":profile["tool_prefix"],"started_at_utc":start.isoformat(),"transport":"MCP STDIO","scenarios":[],"limitations":[],"tools":[]}
    outputs={}
    async with Client(params,read_timeout_seconds=float(profile.get("read_timeout_seconds",60))) as client:
        tools=(await client.list_tools()).tools
        prefix=profile["tool_prefix"]+"_"
        names=[tool.name for tool in tools]
        expected=int(profile.get("expected_tool_count",15))
        schemas_ok=all(isinstance(tool.input_schema,dict) and isinstance(tool.input_schema.get("properties",{}),dict) for tool in tools)
        report["tools"]=[{"name":t.name,"schema":t.input_schema,"schema_valid":isinstance(t.input_schema,dict) and isinstance(t.input_schema.get("properties",{}),dict)} for t in tools]
        report["registration"]={"count":len(tools),"expected_count":expected,"prefix_matches":all(n.startswith(prefix) for n in names),"schemas_valid":schemas_ok,"status":"PASS" if len(tools)==expected and all(n.startswith(prefix) for n in names) and schemas_ok else "FAIL"}
        if report["registration"]["status"]!="PASS": raise RuntimeError("tool_registration_or_schema_mismatch")
        toolset=set(names)
        for family in profile["families"]:
            case=_profile_case(profile,family)
            scenario={"family":family,"status":"NOT_RUN","steps":[],"sources":[],"content_assertions":[]}; t=time.monotonic()
            list_name=prefix+"services"
            if list_name not in toolset: raise RuntimeError("services_tool_missing")
            # A family label is descriptive, not a registry category ID. Plans
            # may provide an actual observed category ID when they need a filter.
            list_args={"limit":100}
            if case.get("category_id"):
                list_args["category_id"]=case["category_id"]
            listed=(await client.call_tool(list_name,list_args)).structured_content
            outputs["list_"+family]=listed
            scenario["steps"].append({"tool":list_name,"status":listed.get("status"),"coverage":listed.get("coverage")})
            scenario["sources"].extend(listed.get("sources") or [])
            list_checks=evaluate_content_assertions(listed,case.get("list_assertions",[]),outputs)
            scenario["content_assertions"].extend(list_checks)
            data=listed.get("data") or {}; rows=data.get("services") or []
            if not rows:
                scenario["status"]="SOURCE_LIMITATION" if listed.get("status") in ("blocked","partial") else "NO_SOURCE_ROWS"
                report["limitations"].append({"family":family,"status":scenario["status"],"warnings":listed.get("warnings",[])})
            else:
                scenario["service_count"]=len(rows)
                selector=case.get("service_selector")
                row=next((candidate for candidate in rows if selector is None or _matches_value(candidate,selector,outputs)),None)
                if row is None:
                    scenario["status"]="FAIL"; scenario["selection_error"]="profile_service_selector_not_matched"
                    scenario["elapsed_seconds"]=round(time.monotonic()-t,3); report["scenarios"].append(scenario); continue
                outputs["selected_service_"+family]=row; scenario["selected_service_id_from_list_output"]=row.get("service_id")
                detail_name=prefix+"service_details"
                detail=(await client.call_tool(detail_name,{"service_id":row["service_id"]})).structured_content
                outputs["detail_"+family]=detail
                scenario["steps"].append({"tool":detail_name,"input_service_id_from_prior_output":row.get("service_id"),"status":detail.get("status"),"coverage":detail.get("coverage")})
                scenario["sources"].extend(detail.get("sources") or [])
                scenario["content_assertions"].extend(evaluate_content_assertions(detail,case.get("detail_assertions",[]),outputs))
                scenario["detail_completeness"]=(detail.get("data") or {}).get("completeness")
                if detail.get("error"): scenario["detail_error"]=detail["error"]
                if detail.get("status") == "error" and (detail.get("error") or {}).get("code") == "replay_source_missing":
                    scenario["status"]="SOURCE_LIMITATION"
                    scenario["limitation"]="representative detail raw capture is absent; replay cannot determine parser behavior for this route"
                    report["limitations"].append({"family":family,"status":"SOURCE_LIMITATION","error":detail.get("error"),"service_id":row.get("service_id")})
                else:
                    scenario["status"]="PASS" if detail.get("status") in ("ok","partial") and detail.get("sources") else "FAIL"
            if scenario["status"]=="PASS" and not _assertion_passed(scenario["content_assertions"]):
                scenario["status"]="FAIL"
            scenario["elapsed_seconds"]=round(time.monotonic()-t,3); report["scenarios"].append(scenario)
        report["content_scenarios"]=[]
        for spec in profile.get("content_scenarios",[]):
            item={"id":spec["id"],"status":"NOT_RUN","steps":[],"content_assertions":[]}; t=time.monotonic()
            tool_name=prefix+spec["tool_suffix"]
            if tool_name not in toolset: raise RuntimeError("content_scenario_tool_missing:"+tool_name)
            response=(await client.call_tool(tool_name,expand(spec.get("arguments",{}),project,python))).structured_content
            outputs[spec["output_key"]]=response
            item["steps"].append({"tool":tool_name,"status":response.get("status"),"coverage":response.get("coverage"),"data":response.get("data"),"error":response.get("error"),"warnings":response.get("warnings",[])})
            item["sources"]=response.get("sources") or []
            item["content_assertions"].extend(evaluate_content_assertions(response,spec.get("assertions",[]),outputs))
            followup=spec.get("followup")
            if followup:
                value=resolve_json_path(None,followup["argument_from"],outputs)
                next_name=prefix+followup["tool_suffix"]
                followup_args=expand(followup.get("arguments",{}),project,python)
                followup_args[followup.get("argument_name","id")]=value
                second=(await client.call_tool(next_name,followup_args)).structured_content
                outputs[followup["output_key"]]=second
                item["steps"].append({"tool":next_name,"input_id_from_prior_output":value,"status":second.get("status"),"coverage":second.get("coverage"),"data":second.get("data"),"error":second.get("error"),"warnings":second.get("warnings",[])})
                item["sources"].extend(second.get("sources") or [])
                item["content_assertions"].extend(evaluate_content_assertions(second,followup.get("assertions",[]),outputs))
            item["status"]="PASS" if all(step.get("status") in ("ok","partial") for step in item["steps"]) and _assertion_passed(item["content_assertions"]) else "FAIL"
            item["elapsed_seconds"]=round(time.monotonic()-t,3); report["content_scenarios"].append(item)
        report["direct_tool_cases"]=[]
        for spec in profile.get("direct_tool_calls",[]):
            name=prefix+spec["tool_suffix"]
            if name not in toolset: raise RuntimeError("direct_tool_missing:"+name)
            args=expand(spec.get("arguments",{}),project,python)
            for arg_name, expr in spec.get("arguments_from",{}).items(): args[arg_name]=resolve_json_path(None,expr,outputs)
            response=(await client.call_tool(name,args)).structured_content
            checks=evaluate_content_assertions(response,spec.get("assertions",[]),outputs)
            allowed=spec.get("expected_statuses",["ok","partial"])
            observed=response.get("status")
            if observed in allowed and _assertion_passed(checks): case_status="PASS"
            elif observed in ("not_found","not_supported","blocked") and response.get("sources"):
                case_status="SOURCE_LIMITATION"
                report["limitations"].append({"tool":name,"status":observed,"sources":response.get("sources",[]),"warnings":response.get("warnings",[])})
            else: case_status="FAIL"
            report["direct_tool_cases"].append({"id":spec.get("id",name),"tool":name,"status":case_status,
                "response_status":observed,"coverage":response.get("coverage",{}),"data":response.get("data"),"sources":response.get("sources",[]),
                "warnings":response.get("warnings",[]),"content_assertions":checks})
        invalid_family=(await client.call_tool(prefix+"services",{"category_id":"__acceptance_invalid_family__","limit":5})).structured_content
        report["negative_cases"]=[{"case":"unknown_family","status":invalid_family.get("status"),"passed":invalid_family.get("status")=="not_found","sources":invalid_family.get("sources",[])}]
        execution={}
        for scenario in report["scenarios"]+report.get("content_scenarios",[]):
            for step in scenario.get("steps",[]):
                if step.get("tool"): execution[step["tool"]]=step.get("status","UNKNOWN")
        for item in report.get("direct_tool_cases",[]): execution[item["tool"]]=item.get("response_status","UNKNOWN")
        for item in report["tools"]: execution.setdefault(item["name"],"NOT_CALLED")
        report["tool_execution_status"]=[{"name":row["name"],"status":execution[row["name"]],"schema_valid":row["schema_valid"]} for row in report["tools"]]
    report["finished_at_utc"]=datetime.now(timezone.utc).isoformat(); report["elapsed_seconds"]=round(time.monotonic()-t0,3)
    passed=all(x["status"] in ("PASS","SOURCE_LIMITATION") for x in report["scenarios"]) and all(x["passed"] for x in report["negative_cases"]) and all(x["status"]=="PASS" for x in report.get("content_scenarios",[])) and all(x["status"] in ("PASS","SOURCE_LIMITATION") for x in report.get("direct_tool_cases",[]))
    assertion_results=[a for x in report["scenarios"]+report.get("content_scenarios",[]) for a in x.get("content_assertions",[])]
    report["summary"]={"status":"PASS_WITH_DOCUMENTED_LIMITATIONS" if passed and report["limitations"] else ("PASS" if passed else "PARTIAL"),"families_total":len(report["scenarios"]),"families_passed":sum(x["status"]=="PASS" for x in report["scenarios"]),"families_source_limited":sum(x["status"]=="SOURCE_LIMITATION" for x in report["scenarios"]),"content_scenarios_total":len(report.get("content_scenarios",[])),"content_scenarios_passed":sum(x["status"]=="PASS" for x in report.get("content_scenarios",[])),"content_assertions_total":len(assertion_results),"content_assertions_passed":sum(x["passed"] for x in assertion_results),"negative_cases_passed":sum(x["passed"] for x in report["negative_cases"]),"direct_tool_cases_total":len(report.get("direct_tool_cases",[])),"direct_tool_cases_limited":sum(x["status"]=="SOURCE_LIMITATION" for x in report.get("direct_tool_cases",[])),"registered_tools_total":len(report["tools"]),"tools_called":sum(x["status"]!="NOT_CALLED" for x in report.get("tool_execution_status",[]))}
    output_path.parent.mkdir(parents=True,exist_ok=True); output_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report["summary"],ensure_ascii=False)); return report


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--profile",required=True);ap.add_argument("--output",required=True);args=ap.parse_args()
    profile_path=Path(args.profile).resolve();profile=load_profile(profile_path)
    if profile["project_root"] == "${PROJECT_ROOT}": profile["project_root"] = str(profile_path.parents[2])
    elif not Path(profile["project_root"]).is_absolute(): profile["project_root"] = str((profile_path.parent / profile["project_root"]).resolve())
    asyncio.run(run(profile,profile_path,Path(args.output).resolve()))

if __name__=="__main__":main()

