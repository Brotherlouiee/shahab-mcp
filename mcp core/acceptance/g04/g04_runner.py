"""G04 20Q evidence runner. No model calls and no automatic semantic score."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ACCEPTANCE = HERE.parent
REPO = ACCEPTANCE.parents[1]
if str(ACCEPTANCE) not in sys.path:
    sys.path.insert(0, str(ACCEPTANCE))

from contract_capture import validate_capture
from g04_adapter import MCPStdioAdapter
from g04_workflow import WorkflowEngine, WorkflowError, QUESTION_IDS, canonical, sha256, validate_plan
from runner import load_profile

MAX_BYTES = 1_048_576


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def tool_map(profile: dict) -> dict[str, str]:
    out = {}
    for tool in profile.get("tools", []):
        name = str(tool["name"])
        suffix = name.split("_", 1)[-1]
        if suffix in out: raise WorkflowError("duplicate_profile_tool_alias:" + suffix)
        out[suffix] = name
    return out


def server_config(profile: dict, *, mode: str, bank_root: Path | None, bank_python: Path | None,
                  run_dir: Path, fixture_profile: dict | None = None) -> tuple[str, list[str], str, dict[str, str], dict[str, str]]:
    selected = fixture_profile if mode == "offline" else profile
    if mode == "offline":
        command = sys.executable
        args = [str(ACCEPTANCE / "fixture_server.py")]
        cwd = str(REPO)
        env = os.environ.copy()
        env["FIXTURE_TOOL_PREFIX"] = "fx"
        env["PYTHONUTF8"] = "1"
        aliases = tool_map(selected)
        return command, args, cwd, env, aliases
    if not bank_root or not bank_python: raise WorkflowError("live_owner_paths_required")
    srv = selected["server"]
    repl = {"${PROJECT_ROOT}":str(REPO), "${BANK_ROOT}":str(bank_root),
            "${BANK_PYTHON}":str(bank_python), "${PYTHON}":sys.executable,
            "${RUN_DIR}":str(run_dir), "${BANK_PROFILE_PATH}":""}
    expand = lambda x: next((x.replace(k,v) for k,v in repl.items() if k in x), x) if any(k in x for k in repl) else x
    command = expand(str(srv["command"]))
    args = [expand(str(x)) for x in srv.get("args", [])]
    cwd = expand(str(srv.get("cwd", bank_root)))
    env = os.environ.copy()
    env.update({str(k):expand(str(v)) for k,v in srv.get("env", {}).items()})
    env["PYTHONUTF8"] = "1"
    return command,args,cwd,env,tool_map(selected)


def _installed_identity(bank_python: Path, bank_root: Path, profile: dict) -> dict:
    art = profile["artifact"]
    code = ("import importlib.metadata as m,json,sys; out=[]; "
            "exec('for n in sys.argv[1:3]:\\n d=m.distribution(n); u=json.loads(d.read_text(\"direct_url.json\") or \"{}\"); a=u.get(\"archive_info\",{}); h=a.get(\"hashes\",{}).get(\"sha256\") or str(a.get(\"hash\",\"\")); h=h[7:] if h.startswith(\"sha256=\") else h; out.append({\"name\":n,\"version\":d.version,\"sha256\":h})'); "
            "print(json.dumps(out))")
    dist = art["distribution_name"]
    probe = subprocess.run([str(bank_python),"-I","-c",code,dist,"shahab-mcp-core"],cwd=bank_root,
                           text=True,capture_output=True,timeout=15)
    if probe.returncode: raise WorkflowError("installed_wheel_identity_unavailable")
    rows = {x["name"]:x for x in json.loads(probe.stdout)}
    expected = ((dist,art["project_version"],art["wheel_sha256"]),
                ("shahab-mcp-core",art["core_version"],art["core_wheel_sha256"]))
    for name,version,digest in expected:
        row=rows.get(name,{})
        if row.get("version") != version or row.get("sha256") != digest:
            raise WorkflowError("installed_wheel_identity_mismatch:"+name)
    sdk = subprocess.run([str(bank_python),"-I","-c","import importlib.metadata as m; print(m.version('mcp'))"],
                         cwd=bank_root,text=True,capture_output=True,timeout=10)
    if sdk.returncode or sdk.stdout.strip()!=art["required_mcp_sdk"]:
        raise WorkflowError("installed_sdk_identity_mismatch")
    return {"distributions":rows,"sdk":sdk.stdout.strip()}


def _live_preflight(*, profile_path: Path, plan: dict, plan_sha: str, contract_path: Path,
                    approval_path: Path, egress_path: Path, owner_egress_controlled: bool,
                    bank_root: Path, bank_python: Path) -> tuple[dict, dict, dict]:
    if not owner_egress_controlled: raise WorkflowError("external_egress_control_not_confirmed")
    contract_result = validate_capture(contract_path, profile_path)
    capture = contract_result["capture"]
    if capture.get("capture_kind") != "owner_tools_list" or capture.get("tool_calls") != 0:
        raise WorkflowError("live_requires_owner_tools_list_only_contract")
    if contract_result["contract_sha256"] != plan.get("contract_sha256"):
        raise WorkflowError("plan_contract_sha256_mismatch")
    if hashlib.sha256(contract_path.read_bytes()).hexdigest() != plan.get("contract_file_sha256"):
        raise WorkflowError("plan_contract_file_sha256_mismatch")
    profile = load_profile(profile_path)
    identity = _installed_identity(bank_python, bank_root, profile)
    approval = read_json(approval_path)
    egress = read_json(egress_path)
    profile_sha = hashlib.sha256(profile_path.read_bytes()).hexdigest()
    domains = sorted(profile.get("official_domains", []))
    expected = {"schema_version":1,"owner_approved":True,"baseline":plan["baseline"],
                "plan_sha256":plan_sha,"question_set_sha256":plan["question_set_sha256"],
                "profile_sha256":profile_sha,"contract_sha256":contract_result["contract_sha256"],
                "contract_file_sha256":hashlib.sha256(contract_path.read_bytes()).hexdigest(),
                "max_mcp_calls":len(plan["calls"]),"max_calls_per_group":15,
                "deadline_seconds":600,"call_timeout_seconds":30,"max_response_bytes":MAX_BYTES,
                "max_retries":0,"allowed_domains":domains,"allowed_http_methods":["GET"],
                "tls_required":True,"external_egress_control_confirmed":True}
    for key,value in expected.items():
        if approval.get(key)!=value: raise WorkflowError("live_approval_mismatch:"+key)
    if not approval.get("approval_id") or not approval.get("approved_at_utc"):
        raise WorkflowError("live_approval_identity_missing")
    if egress.get("status")!="ENFORCED" or not egress.get("control_id") or not egress.get("enforced_by"):
        raise WorkflowError("egress_attestation_not_enforced")
    if sorted(egress.get("allowed_domains",[]))!=domains or egress.get("allowed_methods")!=["GET"] or egress.get("tls_only") is not True:
        raise WorkflowError("egress_attestation_policy_mismatch")
    if egress.get("expires_at_utc"):
        expires=datetime.fromisoformat(egress["expires_at_utc"].replace("Z","+00:00"))
        if expires <= datetime.now(timezone.utc): raise WorkflowError("egress_attestation_expired")
    owner_contract={t["name"]:t for t in capture["tools"]}
    return contract_result, approval, {"identity":identity,"egress_control_id":egress["control_id"],"contract_tools":owner_contract}


def _question_statuses(questions: dict, plan: dict, calls: list[dict], mode: str) -> list[dict]:
    by_id={x["plan_call_id"]:x for x in calls}; results=[]
    for q in questions["questions"]:
        ids=plan["question_to_call_ids"][q["id"]]
        linked=[by_id[x] for x in ids if x in by_id]
        statuses={x.get("status") for x in linked}
        if mode=="offline": status="PARTIAL_EVIDENCE"; reason="synthetic fixture only; no bank claim or semantic score"
        elif any(x in statuses for x in ("EXECUTION_ERROR","SDK_ERROR","TIMEOUT","RESPONSE_OVERSIZE")):
            status="EXECUTION_ERROR"; reason="one or more linked calls failed; inspect raw call records"
        elif "DEPENDENCY_BLOCKED" in statuses:
            status="DEPENDENCY_BLOCKED"; reason="strict selector found no unique same-run identifier"
        elif any(x.get("status")=="NOT_RUN" for x in linked):
            status="NOT_RUN"; reason="deadline or budget prevented linked call execution"
        elif linked and all(x.get("status")=="RESPONSE_RECEIVED" for x in linked):
            status="EVIDENCE_COLLECTED"; reason="transport evidence captured; semantic review remains pending"
        else: status="NOT_RUN"; reason="no linked call record available"
        results.append({"id":q["id"],"text":q["text"],"call_ids":[x.get("call_id") for x in linked],
                        "evidence_fields":[],"evidence_refs":[{"call_id":x.get("call_id"),
                          "response_sha256":x.get("response_sha256"),"sources":x.get("sources",[])} for x in linked],
                        "missing_evidence":["requested facts not semantically extracted or human-reviewed"],
                        "answer":None,"status":status,"reason":reason,
                        "score":None,"review_status":"PENDING_REVIEW"})
    return results


async def execute(*, plan: dict, questions: dict, adapter: MCPStdioAdapter, mode: str,
                  output: Path, profile_meta: dict, contract_meta: dict,
                  approval_meta: dict | None = None, synthetic_live_test: bool = False) -> dict:
    schemas={name:row["inputSchema"] for name,row in adapter.tools.items()}
    report=validate_plan(plan,questions,adapter.tool_aliases,schemas,mode)
    # The plan's public budget name is max_calls_per_group; the engine's
    # constructor uses max_per_group. Keep the mapping explicit at this seam.
    budgets=plan["budgets"]
    engine=WorkflowEngine(max_calls=budgets["max_calls"],
        max_per_group=budgets["max_calls_per_group"],
        deadline_seconds=budgets["deadline_seconds"],
        call_timeout_seconds=budgets["call_timeout_seconds"],
        max_response_bytes=budgets["max_response_bytes"])
    started=time.monotonic()
    workflow=await engine.run(plan,adapter,mode,started)
    calls=workflow["results"]
    run_id=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+sha256(str(time.monotonic_ns()))[:8]
    for row in calls:
        row["plan_call_id"] = row["call_id"]
        row["call_id"] = run_id + ":" + row["plan_call_id"]
    qrecords=_question_statuses(questions,plan,calls,mode)
    report_obj={"schema_version":1,"run_id":run_id,"baseline":plan["baseline"],
        "mode":mode,"result_kind":"NOT_A_BANK_RESULT" if mode=="offline" or synthetic_live_test else "OWNER_LIVE_CAPTURE",
        "semantic_acceptance":"GOLD_PENDING","semantic_scores":None,
        "plan_sha256":report["plan_sha256"],"question_set_sha256":report["question_set_sha256"],
        "profile_sha256":profile_meta.get("profile_sha256"),"contract_sha256":contract_meta.get("contract_sha256"),
        "versions":{"python":sys.version.split()[0],"mcp_sdk":importlib.metadata.version("mcp"),
                     "tourism":contract_meta.get("project_version"),"core":contract_meta.get("core_version")},
        "started_at_utc":workflow["started_at_utc"],"finished_at_utc":workflow["finished_at_utc"],
        "duration_seconds":workflow["duration_seconds"],
        "budget":{"max_calls":60,"actual_calls":workflow["attempted"],"max_calls_per_group":15,
                  "group_counts":workflow["group_counts"],"deadline_seconds":600,"call_timeout_seconds":30,
                  "max_response_bytes":MAX_BYTES,"retries":0},
        "network":{"bank_http_requests":0 if mode=="offline" or synthetic_live_test else "NOT_MEASURED_BY_HARNESS",
                    "reference_requests":0,"mode_note":"fixture; no bank/reference request" if mode=="offline" or synthetic_live_test else "MCP count is not HTTP request count"},
        "status_counts":workflow["status_counts"],"questions":qrecords,"calls":calls,
        "owner_approval":approval_meta,
        "egress_control_id":profile_meta.get("egress_control_id"),
        "limitations":["transport evidence is not semantic acceptance","all scores remain null pending human review",
                        "news 30-day filtering is anchored to run start UTC and requires review of returned dates",
                        "selector requires exactly one same-run title match; missing or ambiguous matches are blocked"]}
    output.mkdir(parents=True,exist_ok=False)
    (output/"questions.json").write_text(json.dumps(questions,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (output/"plan.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (output/"result.json").write_text(json.dumps(report_obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (output/"invocations.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in calls),encoding="utf-8")
    if contract_meta.get("contract_path") and Path(contract_meta["contract_path"]).is_file():
        (output/"contract.json").write_bytes(Path(contract_meta["contract_path"]).read_bytes())
    md=["# گزارش اجرایی G04 — آزمون ثابت ۲۰ سؤال", "",
        f"- Run ID: `{run_id}`",f"- Mode: `{mode}`",f"- نتیجهٔ معنایی: `{report_obj['semantic_acceptance']}`",
        f"- plan SHA-256: `{report_obj['plan_sha256']}`",f"- question-set SHA-256: `{report_obj['question_set_sha256']}`",
        f"- سؤال ثبت‌شده: {len(qrecords)} از ۲۰",f"- فراخوانی MCP: {workflow['attempted']} از {len(plan['calls'])} برنامه‌ریزی‌شده",
        f"- پوشش نام ابزار: {len(adapter.tools)} از ۱۵",f"- مدت: {workflow['duration_seconds']} ثانیه", "",
        "هر پاسخ خام، فراخوانی و خطا در `invocations.jsonl` و `result.json` قابل ردیابی است. این runner امتیاز معنایی تولید نمی‌کند.",""]
    (output/"report.md").write_text("\n".join(md),encoding="utf-8")
    files=sorted(p for p in output.iterdir() if p.is_file() and p.name not in {"MANIFEST_SHA256.txt","evidence.zip"})
    manifest="".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files)
    (output/"MANIFEST_SHA256.txt").write_text(manifest,encoding="utf-8")
    with zipfile.ZipFile(output/"evidence.zip","w",compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(output.iterdir()):
            if p.is_file() and p.name!="evidence.zip": z.write(p,p.name)
    return report_obj


def main(argv=None) -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",type=Path,required=True);p.add_argument("--questions",type=Path,required=True)
    p.add_argument("--profile",type=Path,required=True);p.add_argument("--contract",type=Path)
    p.add_argument("--mode",choices=("offline","live"),required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--bank-project-root",type=Path);p.add_argument("--bank-python",type=Path)
    p.add_argument("--approval-file",type=Path);p.add_argument("--egress-attestation",type=Path)
    p.add_argument("--owner-egress-controlled",choices=("YES","NO"),default="NO")
    a=p.parse_args(argv)
    plan=read_json(a.plan);questions=read_json(a.questions);profile=load_profile(a.profile)
    if a.output.exists(): raise SystemExit("output_directory_already_exists")
    plan_sha=sha256(plan); profile_sha=hashlib.sha256(a.profile.read_bytes()).hexdigest()
    owner_contract=None; approval_meta=None;identity_meta={};contract_meta={}
    if a.mode=="live":
        if not (a.contract and a.approval_file and a.egress_attestation and a.bank_project_root and a.bank_python):
            raise SystemExit("live_requires_contract_approval_egress_and_owner_paths")
        c,approval,extra=_live_preflight(profile_path=a.profile,plan=plan,plan_sha=plan_sha,
          contract_path=a.contract,approval_path=a.approval_file,egress_path=a.egress_attestation,
          owner_egress_controlled=a.owner_egress_controlled=="YES",
          bank_root=a.bank_project_root.resolve(),bank_python=a.bank_python.resolve())
        owner_contract=extra.pop("contract_tools");identity_meta=extra
        approval_meta={"approval_id":approval["approval_id"],"approval_sha256":sha256(approval)}
        contract_meta={"contract_sha256":c["contract_sha256"],"project_version":profile["artifact"]["project_version"],
                       "core_version":profile["artifact"]["core_version"],"contract_path":str(a.contract)}
    else:
        if profile.get("bank_id")!="tourism_0_2_8": raise SystemExit("offline_plan_baseline_must_remain_tourism_0_2_8")
        if not a.contract: raise SystemExit("offline_requires_the_valid_owner_contract_as_plan_reference")
        c=validate_capture(a.contract,a.profile)
        if c["contract_sha256"] != plan.get("contract_sha256") or hashlib.sha256(a.contract.read_bytes()).hexdigest() != plan.get("contract_file_sha256"):
            raise SystemExit("plan_contract_sha256_mismatch")
        owner_contract={t["name"]:t for t in c["capture"]["tools"]}
        contract_meta={"contract_sha256":c["contract_sha256"],"project_version":profile["artifact"]["project_version"],
                       "core_version":profile["artifact"]["core_version"],"contract_path":str(a.contract)}
    fixture_profile=load_profile(ACCEPTANCE/"profiles"/"fixture.json")
    command,args,cwd,env,aliases=server_config(profile,mode=a.mode,
        bank_root=a.bank_project_root.resolve() if a.bank_project_root else None,
        bank_python=a.bank_python.resolve() if a.bank_python else None,
        run_dir=a.output,fixture_profile=fixture_profile)
    expected={name:row for name,row in owner_contract.items()} if a.mode=="live" else None
    adapter=MCPStdioAdapter(command=command,args=args,cwd=cwd,env=env,tool_aliases=aliases,expected_contract=expected)
    async def go():
        await adapter.start()
        try:
            if a.mode=="offline":
                actual_aliases=tool_map(profile)
                schemas={name:row["inputSchema"] for name,row in owner_contract.items()}
                validate_plan(plan,questions,actual_aliases,schemas,"live")
            return await execute(plan=plan,questions=questions,adapter=adapter,mode=a.mode,output=a.output,
              profile_meta={"profile_sha256":profile_sha},contract_meta=contract_meta,approval_meta=approval_meta)
        finally: await adapter.close()
    result=asyncio.run(go())
    print(json.dumps({"run_id":result["run_id"],"mode":result["mode"],"planned":result["budget"]["actual_calls"],
                      "questions":len(result["questions"]),"tool_names":len(aliases),"semantic_acceptance":result["semantic_acceptance"],
                      "output":str(a.output.resolve())},ensure_ascii=False))
    return 0

if __name__=="__main__": raise SystemExit(main())
