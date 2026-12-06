"""G04 20Q evidence runner. No model calls and no automatic semantic score."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone, timedelta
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
from g04_technical_export import build_workflow_payload, write_bytes_atomic, write_json_atomic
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
        args = [str(HERE / "fixture_server.py")]
        cwd = str(REPO)
        env = os.environ.copy()
        env["FIXTURE_TOOL_PREFIX"] = "fx"
        env["FIXTURE_INPUT_SCHEMAS_PATH"] = str(HERE / "fixture_input_schemas.json")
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
    try:
        probe = subprocess.run([str(bank_python),"-I","-c",code,dist,"shahab-mcp-core"],cwd=bank_root,
                               text=True,capture_output=True,timeout=15)
    except OSError as exc:
        raise WorkflowError("bank_python_unavailable:"+str(exc)) from exc
    if probe.returncode:
        stderr=probe.stderr.strip()
        detail=(";"+stderr[:1000]) if stderr else ""
        raise WorkflowError("installed_wheel_identity_unavailable"+detail)
    rows = {x["name"]:x for x in json.loads(probe.stdout)}
    expected = ((dist,art["project_version"],art["wheel_sha256"]),
                ("shahab-mcp-core",art["core_version"],art["core_wheel_sha256"]))
    for name,version,digest in expected:
        row=rows.get(name,{})
        if row.get("version") != version or row.get("sha256") != digest:
            raise WorkflowError("installed_wheel_identity_mismatch:"+name)
    try:
        sdk = subprocess.run([str(bank_python),"-I","-c","import importlib.metadata as m; print(m.version('mcp'))"],
                             cwd=bank_root,text=True,capture_output=True,timeout=10)
    except OSError as exc:
        raise WorkflowError("bank_python_unavailable:"+str(exc)) from exc
    if sdk.returncode or sdk.stdout.strip()!=art["required_mcp_sdk"]:
        stderr=sdk.stderr.strip()
        detail=(";"+stderr[:1000]) if stderr else ""
        raise WorkflowError("installed_sdk_identity_mismatch"+detail)
    return {"distributions":rows,"sdk":sdk.stdout.strip()}


def _live_preflight(*, profile_path: Path, plan: dict, plan_sha: str, contract_path: Path,
                    approval_path: Path, egress_path: Path, owner_egress_controlled: bool,
                    bank_root: Path, bank_python: Path, run_id: str) -> tuple[dict, dict, dict]:
    contract_result = validate_capture(contract_path, profile_path)
    capture = contract_result["capture"]
    if capture.get("capture_kind") != "owner_tools_list" or capture.get("tool_calls") != 0:
        raise WorkflowError("live_requires_owner_tools_list_only_contract")
    if contract_result["contract_sha256"] != plan.get("contract_sha256"):
        raise WorkflowError("plan_contract_sha256_mismatch")
    if hashlib.sha256(contract_path.read_bytes()).hexdigest() != plan.get("contract_file_sha256"):
        raise WorkflowError("plan_contract_file_sha256_mismatch")
    profile = load_profile(profile_path)
    approval = read_json(approval_path)
    egress = read_json(egress_path)
    schemas = {row["name"]: row["inputSchema"] for row in capture["tools"]}
    validate_plan(plan, read_json(HERE / "questions.json"), tool_map(profile), schemas, "live")
    profile_sha = hashlib.sha256(profile_path.read_bytes()).hexdigest()
    identity = _installed_identity(bank_python, bank_root, profile)
    domains = sorted(profile.get("official_domains", []))
    expected = {"schema_version":1,"owner_approved":True,"baseline":plan["baseline"],
                "plan_sha256":plan_sha,"question_set_sha256":plan["question_set_sha256"],
                "profile_sha256":profile_sha,"contract_sha256":contract_result["contract_sha256"],
                "contract_file_sha256":hashlib.sha256(contract_path.read_bytes()).hexdigest(),
                "max_mcp_calls":len(plan["calls"]),"max_calls_per_group":15,
                "deadline_seconds":600,"call_timeout_seconds":30,"max_response_bytes":MAX_BYTES,
                "max_retries":0,"allowed_domains":domains,"allowed_http_methods":["GET"],
                "tls_required":True,"external_egress_control_confirmed":bool(owner_egress_controlled),"run_id":run_id}
    for key,value in expected.items():
        if approval.get(key)!=value: raise WorkflowError("live_approval_mismatch:"+key)
    if not approval.get("approval_id") or not approval.get("approved_at_utc"):
        raise WorkflowError("live_approval_identity_missing")
    if owner_egress_controlled:
        if approval.get("owner_application_only_exception") is True or egress.get("status")!="ENFORCED" or not egress.get("control_id") or not egress.get("enforced_by"):
            raise WorkflowError("strict_egress_attestation_not_enforced")
    else:
        if approval.get("owner_application_only_exception") is not True or egress.get("status")!="OWNER_APPROVED_APPLICATION_ONLY" or egress.get("external_egress_control_confirmed") is not False:
            raise WorkflowError("application_only_exception_not_explicit")
        if egress.get("approval_id")!=approval.get("approval_id") or egress.get("plan_sha256")!=plan_sha or egress.get("run_id")!=approval.get("run_id") or not approval.get("run_id"):
            raise WorkflowError("application_only_exception_not_run_bound")
        if not egress.get("control_id") or not egress.get("limitation") or egress.get("retry_limitation") is None:
            raise WorkflowError("application_only_exception_disclosure_missing")
    if sorted(egress.get("allowed_domains",[]))!=domains or egress.get("allowed_methods")!=["GET"] or egress.get("tls_only") is not True:
        raise WorkflowError("egress_attestation_policy_mismatch")
    if egress.get("expires_at_utc"):
        expires=datetime.fromisoformat(egress["expires_at_utc"].replace("Z","+00:00"))
        if expires <= datetime.now(timezone.utc): raise WorkflowError("egress_attestation_expired")
    owner_contract={t["name"]:t for t in capture["tools"]}
    return contract_result, approval, {"identity":identity,"egress_control_id":egress["control_id"],"egress_status":egress["status"],"external_egress_control_confirmed":egress.get("external_egress_control_confirmed",True),"egress_record":egress,"contract_tools":owner_contract}


FIELD_REQUIREMENTS = {
    "Q01": ["account", "deposit", "service"], "Q02": ["condition", "document", "form", "url"],
    "Q03": ["currency", "condition", "document", "form"], "Q04": ["rate", "term", "withdrawal", "deposit"],
    "Q05": ["loan", "audience", "category"], "Q06": ["amount", "fee", "term", "guarantee", "condition"],
    "Q07": ["condition", "document", "rate", "term"], "Q08": ["amount", "document", "term", "city"],
    "Q09": ["currency", "loan", "condition"], "Q10": ["audience", "purpose", "amount", "cost", "document", "term"],
    "Q11": ["digital", "url", "destination"], "Q12": ["download", "activation", "platform", "capability"],
    "Q13": ["cheque", "register", "confirm", "manage"], "Q14": ["phone", "contact", "channel"],
    "Q15": ["branch", "address", "phone"], "Q16": ["form", "document", "url"],
    "Q17": ["guarantee", "guarantor", "collateral"], "Q18": ["title", "date", "url"],
    "Q19": ["title", "date", "url", "topic"], "Q20": ["account", "digital", "loan", "repair", "condition"]}

FIELD_ALIASES = {
    "account": ("account", "حساب"), "deposit": ("deposit", "سپرده"), "service": ("service", "خدمت"),
    "condition": ("condition", "شرط", "شرایط"), "document": ("document", "مدرک", "سند"), "form": ("form", "فرم"),
    "url": ("url", "link", "لینک"), "currency": ("currency", "ارزی", "ارز"), "rate": ("rate", "نرخ", "سود"),
    "term": ("term", "مدت", "بازپرداخت"), "withdrawal": ("withdraw", "برداشت"), "loan": ("loan", "تسهیلات", "وام"),
    "audience": ("audience", "مخاطب", "اشخاص"), "category": ("category", "دسته"), "amount": ("amount", "مبلغ"),
    "fee": ("fee", "کارمزد"), "guarantee": ("guarantee", "تضمین", "ضمانت"), "purpose": ("purpose", "هدف"),
    "cost": ("cost", "هزینه"), "digital": ("digital", "دیجیتال", "غیرحضوری"), "destination": ("destination", "مقصد", "external"),
    "download": ("download", "دانلود"), "activation": ("activation", "فعال"), "platform": ("platform", "پلتفرم", "android", "ios"),
    "capability": ("capability", "قابلیت"), "cheque": ("cheque", "چک", "صیاد"), "register": ("register", "ثبت"),
    "confirm": ("confirm", "تأیید", "تایید"), "manage": ("manage", "مدیریت"), "phone": ("phone", "تلفن", "تماس"),
    "contact": ("contact", "تماس"), "channel": ("channel", "راه ارتباط"), "branch": ("branch", "شعبه"),
    "address": ("address", "نشانی", "آدرس"), "city": ("city", "شهر", "تهران"), "guarantor": ("guarantor", "ضامن"), "collateral": ("collateral", "وثیقه"),
    "title": ("title", "عنوان"), "date": ("date", "published", "تاریخ"), "topic": ("topic", "موضوع"), "repair": ("repair", "تعمیر")}


def _flatten_evidence(value: Any, prefix: str = "data") -> list[tuple[str, Any]]:
    found=[]
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {"sources", "warnings", "coverage", "error"}: continue
            found.extend(_flatten_evidence(child, prefix+"."+str(key)))
    elif isinstance(value, list):
        for index, child in enumerate(value): found.extend(_flatten_evidence(child, f"{prefix}.{index}"))
    elif value is not None and value != "": found.append((prefix, value))
    return found


def _legacy_question_statuses(questions: dict, plan: dict, calls: list[dict], mode: str, run_started_at_utc: str) -> list[dict]:
    by_id={x["plan_call_id"]:x for x in calls}; results=[]
    for q in questions["questions"]:
        qid=q["id"]; ids=plan["question_to_call_ids"][qid]; linked=[by_id[x] for x in ids if x in by_id]
        fields=[]; missing=[]; statuses={x.get("status") for x in linked}
        for call in linked:
            structured=call.get("structured")
            if not isinstance(structured,dict): continue
            source=structured.get("sources") or call.get("sources") or []
            source_url=source[0].get("url") if source and isinstance(source[0],dict) else None
            for path,value in _flatten_evidence(structured.get("data",{})):
                fields.append({"path":path,"value":value,"call_id":call.get("call_id"),
                    "source_url":source_url,"source_sha256":source[0].get("sha256") if source and isinstance(source[0],dict) else None,
                    "observed_at":structured.get("observed_at"),"verification":"reported_unverified"})
        news_filter=None
        if qid in {"Q18","Q19"}:
            start=datetime.fromisoformat(run_started_at_utc.replace("Z","+00:00")).date()
            start_date=(start-timedelta(days=29)).isoformat(); end_date=start.isoformat()
            news_call_id="latest_news" if qid=="Q18" else "news_last_30_days"
            page_call_id="news_page_2" if qid=="Q18" else "news_last_30_days_page_2"
            source_call=by_id.get(news_call_id); page_call=by_id.get(page_call_id)
            payload=(source_call or {}).get("structured") or {}; data=payload.get("data",{}) if isinstance(payload,dict) else {}
            first_items=data.get("news",[]) if isinstance(data,dict) else []
            page_payload=(page_call or {}).get("structured") or {}; page_data=page_payload.get("data",{}) if isinstance(page_payload,dict) else {}
            second_items=page_data.get("news",[]) if isinstance(page_data,dict) else []
            page_token=data.get("next_page_token") if isinstance(data,dict) else None
            items=[(item,source_call) for item in (first_items if isinstance(first_items,list) else [])]
            items.extend((item,page_call) for item in (second_items if isinstance(second_items,list) else []))
            valid=[]; invalid=[]; future=[]
            topic_words=("تسهیلات","حساب","سپرده","خدمات دیجیتال","دیجیتال")
            for item,item_source_call in items:
                raw_date=item.get("published_at") or item.get("published_date") or item.get("date")
                try: parsed=datetime.fromisoformat(str(raw_date).replace("Z","+00:00")).date()
                except (TypeError,ValueError): invalid.append(item); continue
                if parsed>start: future.append(item); continue
                if qid=="Q19" and not (start-timedelta(days=29) <= parsed <= start): continue
                text=(str(item.get("title",""))+" "+str(item.get("summary",""))).casefold()
                if qid=="Q19" and not any(w.casefold() in text for w in topic_words): continue
                valid.append((parsed,item,item_source_call))
            valid.sort(key=lambda pair:(pair[0],str(pair[1].get("url",""))),reverse=True)
            chosen=[row for row in valid[:5]] if qid=="Q18" else valid
            for i,(published,item,item_source_call) in enumerate(chosen):
                for field in ("title","published_at","url"):
                    if item.get(field) is not None: fields.append({"path":f"derived.news.{i}.{field}","value":item[field],"call_id":(item_source_call or {}).get("call_id"),"source_url":item.get("url"),"source_sha256":item.get("source_sha256"),"observed_at":item.get("observed_at") or ((item_source_call or {}).get("structured") or {}).get("observed_at"),"verification":"reported_unverified"})
            pagination_status=("STOPPED_NO_TOKEN" if not page_token else "FOLLOWED_ONE_PAGE" if page_call and page_call.get("status")=="RESPONSE_RECEIVED" else "STOPPED_WITH_TOKEN_PAGE_NOT_READ")
            news_filter={"source_call_id":(source_call or {}).get("call_id"),"next_page_token_observed":bool(page_token),"second_page_call_id":(page_call or {}).get("call_id"),"second_page_status":(page_call or {}).get("status"),"pagination_status":pagination_status,"page_cap_after_first":1,"window_start_utc":start_date if qid=="Q19" else None,"window_end_utc":end_date if qid=="Q19" else None,"selected_count":len(chosen),"invalid_date_excluded":len(invalid),"future_date_excluded":len(future),"topics":list(topic_words) if qid=="Q19" else [],"coverage":"returned_source_items_only; not a completeness claim"}
            if qid=="Q19":
                fields.append({"path":"derived.news_filter.topic_selection_rule","value":{"any_title_or_summary_contains":list(topic_words)},"call_id":(source_call or {}).get("call_id"),"source_url":None,"source_sha256":None,"observed_at":payload.get("observed_at"),"verification":"reported_unverified"})
            if page_token and pagination_status=="STOPPED_WITH_TOKEN_PAGE_NOT_READ": missing.append({"field":"news_next_page","reason":"SOURCE_PARTIAL","detail":"token observed but bounded continuation did not return"})
            if qid=="Q18" and len(chosen)<5: missing.append({"field":"five_dated_news","reason":"SOURCE_PARTIAL","observed":len(chosen)})
            if qid=="Q19" and not chosen: missing.append({"field":"recent_topic_news","reason":"NOT_OBSERVED"})
        for requirement in FIELD_REQUIREMENTS.get(qid,[]):
            aliases=FIELD_ALIASES[requirement]
            if not any(any(alias.casefold() in f["path"].casefold() for alias in aliases) for f in fields):
                missing.append({"field":requirement,"reason":"NOT_OBSERVED"})
        if mode=="offline": status="PARTIAL_EVIDENCE"; reason="synthetic fixture only; no bank claim or semantic score"
        elif any(x in statuses for x in ("EXECUTION_ERROR","SDK_ERROR","TIMEOUT","RESPONSE_OVERSIZE")):
            status="EXECUTION_ERROR"; reason="one or more linked calls failed; existing field evidence retained"
        elif any(x.get("status")=="NOT_RUN" and x.get("call_kind")!="conditional" for x in linked): status="NOT_RUN"; reason="deadline or budget prevented required linked call execution"
        elif "DEPENDENCY_BLOCKED" in statuses: status="DEPENDENCY_BLOCKED"; reason="required same-run selector was unavailable or ambiguous"
        elif any(x.get("business_status") in {"not_found","not_supported"} for x in linked): status="PARTIAL_EVIDENCE"; reason="source reported not_found/not_supported; this is not a harness failure"
        elif missing: status="PARTIAL_EVIDENCE"; reason="one or more requested fields were not observed in linked source data"
        else: status="EVIDENCE_COLLECTED"; reason="required field checklist has source-backed observations; semantic review remains pending"
        results.append({"id":qid,"text":q["text"],"call_ids":[x.get("call_id") for x in linked],
            "evidence_fields":fields,"evidence_refs":[{"call_id":x.get("call_id"),"response_sha256":x.get("response_sha256"),"sources":x.get("sources",[])} for x in linked],
            "missing_evidence":missing,"news_filter":news_filter,"answer":None,"status":status,"reason":reason,"score":None,"review_status":"PENDING_REVIEW"})
    return results


def _question_statuses(questions: dict, plan: dict, calls: list[dict], mode: str, run_started_at_utc: str) -> list[dict]:
    """Use field/value-aware assessment; retain R1 trace fields for compatibility."""
    from g04_evaluator import evaluate_questions
    assessed=evaluate_questions(plan,questions,calls,mode,run_started_at_utc)
    legacy=_legacy_question_statuses(questions,plan,calls,mode,run_started_at_utc)
    old={x["id"]:x for x in legacy}
    for q in assessed:
        prior=old.get(q["id"],{})
        q["evidence_fields"]=prior.get("evidence_fields",[])
        q["evidence_refs"]=prior.get("evidence_refs",[])
        q["news_filter"]=q.get("news_filter") or prior.get("news_filter")
    return assessed


def _write_startup_failure_handoff(*, output: Path, bank: str, run_id: str, mode: str,
                                   plan: dict, questions: dict, contract: dict,
                                   plan_sha256: str, questions_sha256: str,
                                   error: BaseException) -> None:
    """Record the known full plan when STDIO startup fails before dispatch."""
    calls = [{"call_id": run_id + ":" + row["call_id"], "plan_call_id": row["call_id"],
              "tool": row["tool"], "group": row["group"], "question_ids": row["question_ids"],
              "call_kind": row.get("call_kind", "required"), "attempted": False,
              "status": "NOT_RUN", "reason": "adapter_start_failed:" + type(error).__name__ + ":" + str(error)[:1000]}
             for row in plan["calls"]]
    now = datetime.now(timezone.utc).isoformat()
    metadata = {"schema_version": 1, "run_id": run_id, "mode": mode,
                "result_kind": "INCOMPLETE_TECHNICAL_CAPTURE", "execution_status": "STARTUP_FAILED",
                "execution_error_type": type(error).__name__, "execution_error": str(error)[:1000],
                "plan_sha256": plan_sha256, "question_set_sha256": questions_sha256,
                "finished_at_utc": now, "status_counts": {"NOT_RUN": len(calls)},
                "semantic_acceptance": "GOLD_PENDING", "semantic_scores": None}
    invocation_bytes = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n" for row in calls).encode("utf-8")
    output.mkdir(parents=True, exist_ok=False)
    write_json_atomic(output / "questions.json", questions)
    write_json_atomic(output / "plan.json", plan)
    write_json_atomic(output / "contract.json", contract)
    write_bytes_atomic(output / "invocations.jsonl", invocation_bytes)
    handoff = build_workflow_payload(bank=bank, run_id=run_id, mode=mode, plan=plan,
        questions=questions, contract=contract, run_metadata=metadata, calls=calls,
        invocations_jsonl=invocation_bytes)
    write_json_atomic(output / "llm_handoff.json", handoff)


async def execute(*, plan: dict, questions: dict, adapter: MCPStdioAdapter, mode: str,
                  output: Path, profile_meta: dict, contract_meta: dict,
                  contract_document: dict | None = None,
                  approval_meta: dict | None = None, synthetic_live_test: bool = False,
                  run_id: str | None = None, run_started_monotonic: float | None = None,
                  run_started_at_utc: datetime | None = None) -> dict:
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
    started=run_started_monotonic or time.monotonic()
    workflow=await engine.run(plan,adapter,mode,started,run_started_at_utc)
    remaining=max(0.001,budgets["deadline_seconds"]-(time.monotonic()-started))
    await asyncio.wait_for(adapter.close(),timeout=min(float(budgets["call_timeout_seconds"]),remaining))
    workflow["duration_seconds"]=round(time.monotonic()-started,6)
    workflow["finished_at_utc"]=datetime.now(timezone.utc).isoformat()
    calls=workflow["results"]
    run_id=run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+sha256(str(time.monotonic_ns()))[:8]
    for row in calls:
        row["plan_call_id"] = row["call_id"]
        row["call_id"] = run_id + ":" + row["plan_call_id"]

    # Emit the technical handoff before the legacy evaluator or diagnostics.
    # This boundary deliberately keeps semantic analysis out of the LLM input.
    output.mkdir(parents=True, exist_ok=False)
    invocation_bytes = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
        for row in calls
    ).encode("utf-8")
    write_json_atomic(output / "questions.json", questions)
    write_json_atomic(output / "plan.json", plan)
    write_bytes_atomic(output / "invocations.jsonl", invocation_bytes)
    if contract_document is not None:
        write_json_atomic(output / "contract.json", contract_document)
    result_metadata={"schema_version":1,"run_id":run_id,"baseline":plan["baseline"],
        "mode":mode,"result_kind":"NOT_A_BANK_RESULT" if mode=="offline" or synthetic_live_test else "OWNER_LIVE_CAPTURE",
        "plan_sha256":report["plan_sha256"],"question_set_sha256":report["question_set_sha256"],
        "profile_sha256":profile_meta.get("profile_sha256"),"contract_sha256":contract_meta.get("contract_sha256"),
        "versions":{"python":sys.version.split()[0],"mcp_sdk":importlib.metadata.version("mcp"),
                     "tourism":contract_meta.get("project_version"),"core":contract_meta.get("core_version")},
        "started_at_utc":workflow["started_at_utc"],"finished_at_utc":workflow["finished_at_utc"],
        "duration_seconds":workflow["duration_seconds"],
        "budget":{"plan_max_calls":budgets["max_calls"],"approval_max_calls":len(plan["calls"]),
                  "actual_calls":workflow["attempted"],"responded_calls":sum(r.get("status") in {"RESPONSE_RECEIVED","SDK_ERROR","TIMEOUT","RESPONSE_OVERSIZE"} for r in calls),
                  "blocked_calls":sum(r.get("status")=="DEPENDENCY_BLOCKED" for r in calls),
                  "advertised_tools":len(adapter.tools),"attempted_tools":len({r.get("tool") for r in calls if r.get("attempted")}),
                  "max_calls_per_group":budgets["max_calls_per_group"],"group_counts":workflow["group_counts"],
                  "deadline_seconds":budgets["deadline_seconds"],"call_timeout_seconds":budgets["call_timeout_seconds"],
                  "max_response_bytes":budgets["max_response_bytes"],"retries":0},
        "network":{"bank_http_requests":0 if mode=="offline" or synthetic_live_test else "NOT_MEASURED_BY_HARNESS",
                    "reference_requests":0,"mode_note":"fixture; no bank/reference request" if mode=="offline" or synthetic_live_test else "MCP count is not HTTP request count"},
        "status_counts":workflow["status_counts"],"owner_approval":approval_meta,
        "egress_control_id":profile_meta.get("egress_control_id"),
        "external_egress_control_confirmed":profile_meta.get("external_egress_control_confirmed", mode!="live"),
        "egress_status":profile_meta.get("egress_status","NOT_APPLICABLE" if mode=="offline" else "UNKNOWN"),
        "limitations":["transport evidence is not semantic acceptance","all scores remain null pending human review",
                        "news 30-day filtering is anchored to run start UTC and requires review of returned dates",
                        "selector requires exactly one same-run title match; missing or ambiguous matches are blocked"]}
    try:
        handoff=build_workflow_payload(bank=str(profile_meta.get("bank_id", "unknown")), run_id=run_id,
            mode=mode, plan=plan, questions=questions, contract=contract_document or {},
            run_metadata=result_metadata, calls=calls, invocations_jsonl=invocation_bytes)
        write_json_atomic(output / "llm_handoff.json", handoff)
    except Exception as exc:
        try:
            write_json_atomic(output / "llm_handoff.failure.json", {"status":"FAIL","error_type":type(exc).__name__,"error":str(exc)})
        except Exception:
            pass
        raise

    qrecords=_question_statuses(questions,plan,calls,mode,workflow["started_at_utc"])
    from g04_diagnostics import diagnose
    diagnosis=diagnose(plan,questions,calls,qrecords,run_id=run_id,
        run_kind="SYNTHETIC_LIVE" if synthetic_live_test else ("OFFLINE_FIXTURE" if mode=="offline" else "OWNER_LIVE"),
        plan_sha256=report["plan_sha256"],questions_sha256=report["question_set_sha256"],
        versions={"python":sys.version.split()[0],"mcp_sdk":importlib.metadata.version("mcp"),"tourism":contract_meta.get("project_version"),"core":contract_meta.get("core_version")})
    from g04_diagnostics import validate_diagnosis
    validate_diagnosis(diagnosis)
    report_obj={"schema_version":1,"run_id":run_id,"baseline":plan["baseline"],
        "mode":mode,"result_kind":"NOT_A_BANK_RESULT" if mode=="offline" or synthetic_live_test else "OWNER_LIVE_CAPTURE",
        "semantic_acceptance":"GOLD_PENDING","semantic_scores":None,
        "plan_sha256":report["plan_sha256"],"question_set_sha256":report["question_set_sha256"],
        "profile_sha256":profile_meta.get("profile_sha256"),"contract_sha256":contract_meta.get("contract_sha256"),
        "versions":{"python":sys.version.split()[0],"mcp_sdk":importlib.metadata.version("mcp"),
                     "tourism":contract_meta.get("project_version"),"core":contract_meta.get("core_version")},
        "started_at_utc":workflow["started_at_utc"],"finished_at_utc":workflow["finished_at_utc"],
        "duration_seconds":workflow["duration_seconds"],
        "budget":{"plan_max_calls":budgets["max_calls"],"approval_max_calls":len(plan["calls"]),
                  "actual_calls":workflow["attempted"],"responded_calls":sum(r.get("status") in {"RESPONSE_RECEIVED","SDK_ERROR","TIMEOUT","RESPONSE_OVERSIZE"} for r in calls),
                  "blocked_calls":sum(r.get("status")=="DEPENDENCY_BLOCKED" for r in calls),
                  "advertised_tools":len(adapter.tools),"attempted_tools":len({r.get("tool") for r in calls if r.get("attempted")}),
                  "max_calls_per_group":budgets["max_calls_per_group"],"group_counts":workflow["group_counts"],
                  "deadline_seconds":budgets["deadline_seconds"],"call_timeout_seconds":budgets["call_timeout_seconds"],
                  "max_response_bytes":budgets["max_response_bytes"],"retries":0},
        "network":{"bank_http_requests":0 if mode=="offline" or synthetic_live_test else "NOT_MEASURED_BY_HARNESS",
                    "reference_requests":0,"mode_note":"fixture; no bank/reference request" if mode=="offline" or synthetic_live_test else "MCP count is not HTTP request count"},
        "status_counts":workflow["status_counts"],"questions":qrecords,"calls":calls,
        "diagnostics":{"version":diagnosis["diagnostics_version"],"findings_unique":diagnosis["counts"]["findings_unique"],"occurrences":diagnosis["counts"]["occurrences"],"path":"diagnosis.json"},
        "owner_approval":approval_meta,
        "egress_control_id":profile_meta.get("egress_control_id"),
        "external_egress_control_confirmed":profile_meta.get("external_egress_control_confirmed", mode!="live"),
        "egress_status":profile_meta.get("egress_status","NOT_APPLICABLE" if mode=="offline" else "UNKNOWN"),
        "limitations":["transport evidence is not semantic acceptance","all scores remain null pending human review",
                        "news 30-day filtering is anchored to run start UTC and requires review of returned dates",
                        "selector requires exactly one same-run title match; missing or ambiguous matches are blocked"]}
    write_json_atomic(output/"result.json",report_obj)
    write_json_atomic(output/"diagnosis.json",diagnosis)
    if contract_document is None and contract_meta.get("contract_path") and Path(contract_meta["contract_path"]).is_file():
        write_bytes_atomic(output/"contract.json",Path(contract_meta["contract_path"]).read_bytes())
    md=["# گزارش اجرایی G04 — آزمون ثابت ۲۰ سؤال", "",
        f"- Run ID: `{run_id}`",f"- Mode: `{mode}`",f"- نتیجهٔ معنایی: `{report_obj['semantic_acceptance']}`",
        f"- plan SHA-256: `{report_obj['plan_sha256']}`",f"- question-set SHA-256: `{report_obj['question_set_sha256']}`",
        f"- سؤال ثبت‌شده: {len(qrecords)} از ۲۰",f"- فراخوانی MCP: {workflow['attempted']} از {len(plan['calls'])} برنامه‌ریزی‌شده",
        f"- پوشش نام ابزار: {len(adapter.tools)} از ۱۵",f"- مدت: {workflow['duration_seconds']} ثانیه", "",
        "هر پاسخ خام، فراخوانی و خطا در `invocations.jsonl` و `result.json` قابل ردیابی است. این runner امتیاز معنایی تولید نمی‌کند.",
        f"- نیازهای شاهد: {sum(len(q.get('needs',[])) for q in qrecords)}؛ یافته‌های تشخیصی یکتا: {diagnosis['counts']['findings_unique']}؛ occurrence: {diagnosis['counts']['occurrences']}",
        "خلاصهٔ تشخیص در `diagnosis.json` است؛ `NO_ISSUE_DETECTED` به‌معنی اثبات صحت بانک نیست.",""]
    write_bytes_atomic(output/"report.md",("\n".join(md)).encode("utf-8"))
    files=sorted(p for p in output.iterdir() if p.is_file() and p.name not in {"MANIFEST_SHA256.txt","evidence.zip"})
    manifest="".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files)
    write_bytes_atomic(output/"MANIFEST_SHA256.txt",manifest.encode("utf-8"))
    archive_path=output/"evidence.zip"
    archive_temp=output/".evidence.zip.tmp"
    try:
        with zipfile.ZipFile(archive_temp,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for p in sorted(output.iterdir()):
                if p.is_file() and p not in {archive_path,archive_temp}: z.write(p,p.name)
        os.link(archive_temp,archive_path)
    finally:
        archive_temp.unlink(missing_ok=True)
    return report_obj


def main(argv=None) -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",type=Path,required=True);p.add_argument("--questions",type=Path,required=True)
    p.add_argument("--profile",type=Path,required=True);p.add_argument("--contract",type=Path)
    p.add_argument("--mode",choices=("offline","live"),required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--bank-project-root",type=Path);p.add_argument("--bank-python",type=Path)
    p.add_argument("--approval-file",type=Path);p.add_argument("--egress-attestation",type=Path)
    p.add_argument("--owner-egress-controlled",choices=("YES","NO"),default="NO")
    p.add_argument("--run-id")
    p.add_argument("--synthetic-live-test",action="store_true",help="Run live arguments through the synthetic fixture only; never connects to a bank.")
    a=p.parse_args(argv)
    if a.synthetic_live_test and a.mode!="live": raise SystemExit("synthetic_live_test_requires_live_mode")
    run_id=a.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")+sha256(str(time.monotonic_ns()))[:8]
    if a.mode=="live" and not a.synthetic_live_test and not a.run_id: raise SystemExit("live_requires_fresh_owner_approved_run_id")
    plan=read_json(a.plan);questions=read_json(a.questions);profile=load_profile(a.profile)
    if a.output.exists(): raise SystemExit("output_directory_already_exists")
    plan_sha=sha256(plan); profile_sha=hashlib.sha256(a.profile.read_bytes()).hexdigest()
    owner_contract=None; approval_meta=None;identity_meta={};contract_meta={}
    synthetic_live=bool(a.synthetic_live_test)
    if synthetic_live:
        if profile.get("bank_id")!="tourism_0_2_8" or not a.contract: raise SystemExit("synthetic_live_test_requires_pinned_tourism_contract")
        c=validate_capture(a.contract,a.profile)
        if c["contract_sha256"]!=plan.get("contract_sha256") or hashlib.sha256(a.contract.read_bytes()).hexdigest()!=plan.get("contract_file_sha256"):
            raise SystemExit("plan_contract_sha256_mismatch")
        owner_contract={t["name"]:t for t in c["capture"]["tools"]}
        contract_meta={"contract_sha256":c["contract_sha256"],"project_version":profile["artifact"]["project_version"],"core_version":profile["artifact"]["core_version"],"contract_path":str(a.contract)}
    elif a.mode=="live":
        if not (a.contract and a.approval_file and a.egress_attestation and a.bank_project_root and a.bank_python):
            raise SystemExit("live_requires_contract_approval_egress_and_owner_paths")
        c,approval,extra=_live_preflight(profile_path=a.profile,plan=plan,plan_sha=plan_sha,
          contract_path=a.contract,approval_path=a.approval_file,egress_path=a.egress_attestation,
          owner_egress_controlled=a.owner_egress_controlled=="YES",
          bank_root=a.bank_project_root.resolve(),bank_python=a.bank_python.resolve(),run_id=run_id)
        owner_contract=extra.pop("contract_tools");identity_meta=extra
        approval_meta={"approval_id":approval["approval_id"],"approval_sha256":sha256(approval),"run_id":approval.get("run_id"),"owner_application_only_exception":approval.get("owner_application_only_exception",False),"external_egress_control_confirmed":approval.get("external_egress_control_confirmed",True),"egress_status":identity_meta.get("egress_status"),"network_retry_limitation":"Core may retry once on HTTP 502/503/504; harness retries zero" if approval.get("owner_application_only_exception") else "harness retries zero; transport behavior independently enforced"}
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
    schemas={name:row["inputSchema"] for name,row in owner_contract.items()}
    # Reject invalid plans/contracts before a child process, bank server, or output is created.
    validation=validate_plan(plan,questions,tool_map(profile),schemas,"live")
    fixture_profile=load_profile(ACCEPTANCE/"profiles"/"fixture.json")
    runtime_dir=a.output.with_name(a.output.name+"-runtime")
    if a.mode=="live" and not synthetic_live and runtime_dir.exists(): raise SystemExit("live_runtime_directory_already_exists_no_repeat")
    server_mode="offline" if synthetic_live else a.mode
    command,args,cwd,env,aliases=server_config(profile,mode=server_mode,
        bank_root=a.bank_project_root.resolve() if a.bank_project_root else None,
        bank_python=a.bank_python.resolve() if a.bank_python else None,
        run_dir=runtime_dir if a.mode=="live" and not synthetic_live else a.output,fixture_profile=fixture_profile)
    env["SHAHAB_RUN_ID"]=run_id
    expected={name:row for name,row in owner_contract.items()} if a.mode=="live" and not synthetic_live else None
    adapter=MCPStdioAdapter(command=command,args=args,cwd=cwd,env=env,tool_aliases=aliases,expected_contract=expected)
    run_started_monotonic=time.monotonic()
    run_started_at_utc=datetime.now(timezone.utc)
    async def go():
        startup_budget=min(30.0,max(0.001,600.0-(time.monotonic()-run_started_monotonic)))
        try:
            await asyncio.wait_for(adapter.start(),timeout=startup_budget)
        except Exception as exc:
            _write_startup_failure_handoff(output=a.output, bank=str(profile.get("bank_id", "unknown")),
                run_id=run_id, mode=a.mode, plan=plan, questions=questions, contract=c["capture"],
                plan_sha256=validation["plan_sha256"], questions_sha256=validation["question_set_sha256"], error=exc)
            raise
        try:
            return await execute(plan=plan,questions=questions,adapter=adapter,mode=a.mode,output=a.output,
              profile_meta={"profile_sha256":profile_sha,"bank_id":profile.get("bank_id", "unknown"),"egress_control_id":identity_meta.get("egress_control_id"),"egress_status":identity_meta.get("egress_status","SYNTHETIC_NO_NETWORK" if synthetic_live else None),"external_egress_control_confirmed":identity_meta.get("external_egress_control_confirmed",not (a.mode=="live"))},contract_meta=contract_meta,contract_document=c["capture"],approval_meta=approval_meta,synthetic_live_test=synthetic_live,run_id=run_id,run_started_monotonic=run_started_monotonic,run_started_at_utc=run_started_at_utc)
        finally: await adapter.close()
    try:
        result=asyncio.run(go())
    except Exception as exc:
        if a.output.is_dir():
            name = "post_handoff.failure.json" if (a.output / "llm_handoff.json").is_file() else "llm_handoff.failure.json"
            try:
                write_json_atomic(a.output / name, {"status":"FAIL","error_type":type(exc).__name__,"error":str(exc)[:1000]})
            except Exception:
                pass
        print(json.dumps({"status":"FAIL","error_type":type(exc).__name__,"error":str(exc),
                          "handoff":str((a.output/"llm_handoff.json").resolve()) if (a.output/"llm_handoff.json").is_file() else None},ensure_ascii=True),file=sys.stderr)
        return 2
    print(json.dumps({"run_id":result["run_id"],"mode":result["mode"],"planned":result["budget"]["approval_max_calls"],"attempted":result["budget"]["actual_calls"],
                      "questions":len(result["questions"]),"tool_names":len(aliases),"semantic_acceptance":result["semantic_acceptance"],
                      "output":str(a.output.resolve())},ensure_ascii=True))
    return 0

if __name__=="__main__": raise SystemExit(main())
