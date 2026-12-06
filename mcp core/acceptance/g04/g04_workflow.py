"""Declarative, transport-independent sequential workflow engine for G04."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
import unicodedata
from datetime import datetime, timezone
from typing import Any, Protocol

from jsonschema import Draft202012Validator

TOOLS = {"sitemap", "categories", "list_pages", "read_page", "services", "service_details",
         "search", "documents", "read_document", "digital_systems", "contact", "branches", "news", "rss", "faq"}
QUESTION_IDS = [f"Q{i:02d}" for i in range(1, 21)]


class WorkflowError(ValueError):
    pass


class DependencyBlocked(WorkflowError):
    pass


class AdapterPort(Protocol):
    tools: dict[str, dict]
    async def call_tool(self, logical_name: str, arguments: dict) -> dict: ...


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256(value: Any) -> str:
    return hashlib.sha256(value if isinstance(value, bytes) else canonical(value)).hexdigest()


def normalize_fa(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value)).translate(str.maketrans({"ي": "ی", "ك": "ک", "ۀ": "ه", "ة": "ه"}))
    text = re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069\u064b-\u065f\u0670]", "", text)
    text = text.replace("\u200c", " ")
    text = re.sub(r"\s+", " ", text).strip().casefold().replace("بلند مدت", "بلندمدت")
    return text


def _walk_special(value: Any):
    if isinstance(value, dict):
        if set(value)=={"$select"}: yield value["$select"]
        elif set(value)=={"$value"}: yield {"$value":value["$value"]}
        else:
            for v in value.values(): yield from _walk_special(v)
    elif isinstance(value, list):
        for v in value: yield from _walk_special(v)


def _schema_placeholder(schema: dict) -> Any:
    kinds = schema.get("type")
    if isinstance(kinds, list): kinds = next((x for x in kinds if x != "null"), "string")
    if schema.get("enum"): return schema["enum"][0]
    if kinds == "integer": return 1
    if kinds == "number": return 1.0
    if kinds == "boolean": return True
    if kinds == "object": return {}
    if kinds == "array": return []
    return "G04_SCHEMA_SENTINEL"


def _placeholder_args(value: Any, schema: dict) -> Any:
    if isinstance(value, dict) and (set(value) in ({"$select"},{"$value"},{"$runtime_date"})):
        return _schema_placeholder(schema)
    if isinstance(value, dict):
        props = schema.get("properties", {})
        return {k: _placeholder_args(v, props.get(k, {})) for k, v in value.items()}
    if isinstance(value, list): return [_placeholder_args(v, schema.get("items", {})) for v in value]
    return value


def validate_plan(plan: dict, questions: dict, tool_map: dict[str, str], schemas: dict[str, dict], mode: str) -> dict:
    if mode not in {"offline", "live"}: raise WorkflowError("mode_invalid")
    if [q.get("id") for q in questions.get("questions", [])] != QUESTION_IDS: raise WorkflowError("question_set_must_be_exactly_Q01_Q20")
    if len(questions["questions"]) != 20: raise WorkflowError("question_count_must_equal_20")
    qsha = sha256((json.dumps(questions, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    if plan.get("question_set_sha256") != qsha: raise WorkflowError("question_set_sha256_mismatch")
    calls = plan.get("calls")
    max_calls = plan.get("budgets", {}).get("max_calls")
    plan_limit = 49 if plan.get("schema_version", 1) >= 2 else 60
    if not isinstance(calls, list) or not calls or not isinstance(max_calls, int) or max_calls < len(calls) or max_calls > plan_limit:
        raise WorkflowError("plan_call_budget_invalid")
    budgets = plan.get("budgets", {})
    if budgets.get("max_calls") != max_calls or budgets.get("max_calls_per_group") != 15 or budgets.get("deadline_seconds") != 600 or budgets.get("call_timeout_seconds") != 30 or budgets.get("max_response_bytes") != 1048576 or budgets.get("retries") != 0:
        raise WorkflowError("plan_budget_does_not_match_G04_fixed_limits")
    ids = [c.get("call_id") for c in calls]
    if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids): raise WorkflowError("call_ids_must_be_unique")
    if set(plan.get("tools_required", [])) != TOOLS: raise WorkflowError("plan_must_cover_all_15_tools")
    if not TOOLS <= set(c.get("tool") for c in calls): raise WorkflowError("planned_calls_do_not_cover_all_tools")
    if set(tool_map) != TOOLS: raise WorkflowError("profile_alias_map_must_cover_15_tools")
    if set(plan.get("question_to_call_ids", {})) != set(QUESTION_IDS): raise WorkflowError("all_20_questions_need_mapping")
    call_by_id = {c["call_id"]: c for c in calls}
    for i, call in enumerate(calls):
        if call.get("tool") not in TOOLS or not call.get("group"): raise WorkflowError("call_tool_or_group_invalid")
        if call.get("call_kind", "required") not in {"required", "supporting", "conditional"}: raise WorkflowError("call_kind_invalid")
        args_by_mode = call.get("arguments", {})
        if mode not in args_by_mode: raise WorkflowError("call_mode_arguments_missing:" + call["call_id"])
        for selector in _walk_special(args_by_mode[mode]):
            if isinstance(selector,dict) and "$value" in selector:
                value_spec=selector["$value"]
                if value_spec.get("from_call_id") not in ids[:i]: raise WorkflowError("dependency_must_reference_prior_call:"+call["call_id"])
                _validate_path(value_spec.get("path"))
                continue
            dep = selector.get("from_call_id")
            if dep not in ids[:i]: raise WorkflowError("dependency_must_reference_prior_call:" + call["call_id"])
            if not selector.get("path") or not selector.get("value_field"): raise WorkflowError("selector_path_or_value_field_missing")
            match = selector.get("match", {})
            if not isinstance(match, dict) or not (match.get("exact") or match.get("aliases") or match.get("contains") or match.get("any_nonempty") is True):
                raise WorkflowError("selector_match_must_be_explicit")
            _validate_path(selector["path"])
        full_name = tool_map[call["tool"]]
        schema = schemas.get(full_name)
        if not isinstance(schema, dict): raise WorkflowError("input_schema_missing:" + full_name)
        Draft202012Validator.check_schema(schema)
        candidate = _placeholder_args(args_by_mode[mode], schema)
        errors = list(Draft202012Validator(schema).iter_errors(candidate))
        if errors: raise WorkflowError("plan_arguments_not_schema_compatible:" + call["call_id"] + ":" + errors[0].message)
    for qid, refs in plan["question_to_call_ids"].items():
        if not isinstance(refs, list) or not refs or len(refs) != len(set(refs)) or not set(refs) <= set(ids): raise WorkflowError("invalid_question_call_map:" + qid)
    reverse = {qid: set() for qid in QUESTION_IDS}
    for call in calls:
        qids = call.get("question_ids")
        if not isinstance(qids, list) or len(qids) != len(set(qids)) or not set(qids) <= set(QUESTION_IDS): raise WorkflowError("invalid_call_question_map:" + str(call.get("call_id")))
        for qid in qids: reverse[qid].add(call["call_id"])
    for qid, refs in plan["question_to_call_ids"].items():
        if set(refs) != reverse[qid]: raise WorkflowError("question_call_mapping_not_bidirectional:" + qid)
    counts = {}
    for c in calls: counts[c["group"]] = counts.get(c["group"], 0) + 1
    if any(v > 15 for v in counts.values()): raise WorkflowError("group_call_limit_exceeded")
    return {"plan_sha256": sha256(plan), "question_set_sha256": qsha, "calls": len(calls), "groups": counts,
            "all_questions_mapped": True, "tools_covered": 15, "schema_validation": "PASS" if schemas else "BLOCKED_CONTRACT"}


def _validate_path(path: str) -> None:
    if not isinstance(path, str) or not path or any(not part for part in path.split(".")) or any(part.startswith("-") or not (part.isidentifier() or part.isdecimal()) for part in path.split(".")):
        raise WorkflowError("selector_path_invalid")


def _at_path(value: Any, path: str) -> Any:
    current = value
    for part in path.split("."):
        if isinstance(current, list):
            try:
                index = int(part)
                if index < 0: raise DependencyBlocked("selector_negative_index_forbidden:" + path)
                current = current[index]
            except DependencyBlocked: raise
            except (ValueError, IndexError): raise DependencyBlocked("selector_path_missing:" + path)
        elif isinstance(current, dict) and part in current: current = current[part]
        else: raise DependencyBlocked("selector_path_missing:" + path)
    return current


def resolve(value: Any, call_outputs: dict[str, Any], trace: list[dict] | None = None) -> Any:
    if isinstance(value, dict) and set(value) == {"$value"}:
        spec=value["$value"]; source=spec.get("from_call_id")
        if source not in call_outputs: raise DependencyBlocked("selector_source_unavailable:"+str(source))
        result=_at_path(call_outputs[source],spec["path"])
        if not isinstance(result,str) or not result.strip(): raise DependencyBlocked("selector_value_unavailable:"+spec["path"])
        if trace is not None: trace.append({"source_call_id":source,"path":spec["path"],"selected_value":"<opaque-token>","status":"SELECTED"})
        return result
    if isinstance(value, dict) and set(value) == {"$runtime_date"}:
        key=value["$runtime_date"]
        if key not in {"run_date_utc","run_date_minus_29d_utc"}: raise DependencyBlocked("runtime_date_operator_invalid")
        return call_outputs["__runtime__"][key]
    if isinstance(value, dict) and set(value) == {"$select"}:
        spec = value["$select"]
        if spec["from_call_id"] not in call_outputs: raise DependencyBlocked("selector_source_unavailable:" + spec["from_call_id"])
        try: rows = _at_path(call_outputs[spec["from_call_id"]], spec["path"])
        except DependencyBlocked as exc:
            if trace is not None: trace.append({"source_call_id":spec["from_call_id"],"path":spec["path"],"status":"BLOCKED","reason":str(exc)})
            raise
        if not isinstance(rows, list): raise DependencyBlocked("selector_source_not_list:" + spec["path"])
        match = spec["match"]; fields = match.get("fields", ["title"])
        terms = [match["exact"]] if match.get("exact") else list(match.get("aliases", [])) or ([match["contains"]] if match.get("contains") else [])
        terms = [normalize_fa(t) for t in terms if t]
        family = match.get("family_id"); service_type = match.get("service_type"); exclude = [normalize_fa(x) for x in match.get("exclude", [])]
        candidates=[]
        for row in rows:
            if not isinstance(row,dict): continue
            haystacks=[normalize_fa(row.get(f,"")) for f in fields]
            exact=any(h==t for h in haystacks for t in terms)
            contains=not match.get("exact") and not match.get("aliases") and bool(terms) and any(t in h for h in haystacks for t in terms)
            any_nonempty=match.get("any_nonempty") is True and isinstance(row.get(spec["value_field"]),str) and bool(row[spec["value_field"]].strip())
            family_ok=family is None or family==row.get("family_id") or family in (row.get("family_ids") or [])
            type_ok=service_type is None or service_type in (row.get("service_type"),row.get("document_kind"))
            excluded=any(term in " ".join(haystacks) for term in exclude)
            if (exact or contains or any_nonempty) and family_ok and type_ok and not excluded: candidates.append(row)
        by_id={}
        for row in candidates:
            ident=row.get(spec["value_field"])
            if isinstance(ident,str) and ident.strip(): by_id.setdefault(ident,row)
        if len(by_id)!=1:
            state="missing" if not by_id else "ambiguous"
            if trace is not None: trace.append({"source_call_id":spec["from_call_id"],"path":spec["path"],"rules":terms,"candidate_count":len(by_id),"status":state})
            raise DependencyBlocked(f"selector_{state}:{spec['path']}:matches={len(by_id)}")
        ident,row=next(iter(by_id.items()))
        if trace is not None: trace.append({"source_call_id":spec["from_call_id"],"path":spec["path"],"rules":terms,"candidate_count":1,"selected_id":ident,"selected_title":next((row.get(f) for f in fields if row.get(f)),None),"status":"SELECTED"})
        return ident
    if isinstance(value, dict): return {k: resolve(v, call_outputs, trace) for k, v in value.items()}
    if isinstance(value, list): return [resolve(v, call_outputs, trace) for v in value]
    return value


class WorkflowEngine:
    """Executes a declarative DAG sequentially against an injected adapter port."""
    def __init__(self, *, max_calls: int = 60, max_per_group: int = 15,
                 deadline_seconds: int = 600, call_timeout_seconds: int = 30,
                 max_response_bytes: int = 1048576):
        self.max_calls, self.max_per_group = max_calls, max_per_group
        self.deadline_seconds, self.call_timeout_seconds = deadline_seconds, call_timeout_seconds
        self.max_response_bytes = max_response_bytes

    async def run(self, plan: dict, adapter: AdapterPort, mode: str, started_monotonic: float | None = None,
                  started_at_utc: datetime | None = None) -> dict:
        began = time.monotonic() if started_monotonic is None else started_monotonic
        started_utc = started_at_utc or datetime.now(timezone.utc)
        run_start = datetime.now(timezone.utc)
        outputs: dict[str, Any] = {"__runtime__":{"run_date_utc":run_start.date().isoformat(),
            "run_date_minus_29d_utc":(run_start.date()-__import__("datetime").timedelta(days=29)).isoformat()}}
        results = []
        group_counts: dict[str, int] = {}
        calls = plan["calls"]
        if len(calls) > self.max_calls: raise WorkflowError("total_call_budget_exceeded_before_dispatch")
        for index, call in enumerate(calls):
            row = {"call_id": call["call_id"], "tool": call["tool"], "group": call["group"],
                   "question_ids": call["question_ids"], "call_kind":call.get("call_kind","required"), "attempted": False}
            results.append(row)
            if time.monotonic() - began >= self.deadline_seconds:
                row.update(status="NOT_RUN", reason="suite_deadline_exceeded")
                for remaining in calls[index + 1:]:
                    results.append({"call_id": remaining["call_id"], "tool": remaining["tool"],
                                    "group": remaining["group"], "question_ids": remaining["question_ids"],
                                    "call_kind":remaining.get("call_kind","required"), "attempted": False, "status": "NOT_RUN", "reason":"suite_deadline_exceeded"})
                break
            if group_counts.get(call["group"], 0) >= self.max_per_group:
                row.update(status="NOT_RUN", reason="per_group_budget_exceeded")
                continue
            trace=[]
            try:
                args = resolve(call["arguments"][mode], outputs, trace)
                schema = adapter.tools[adapter.tool_aliases[call["tool"]]]["inputSchema"] if hasattr(adapter, "tool_aliases") else None
                if schema is not None:
                    errors = list(Draft202012Validator(schema).iter_errors(args))
                    if errors: raise WorkflowError("dispatch_arguments_schema_invalid:" + errors[0].message)
            except DependencyBlocked as exc:
                if call.get("call_kind")=="conditional": row.update(status="NOT_RUN",reason="conditional_dependency_unavailable:"+str(exc),selector_trace=trace)
                else: row.update(status="DEPENDENCY_BLOCKED",reason=str(exc),selector_trace=trace)
                continue
            except Exception as exc:
                row.update(status="EXECUTION_ERROR", reason=type(exc).__name__ + ":" + str(exc)); continue
            group_counts[call["group"]] = group_counts.get(call["group"], 0) + 1
            row["arguments"] = args
            row["attempted"] = True
            remaining = self.deadline_seconds - (time.monotonic() - began)
            timeout = min(float(self.call_timeout_seconds), max(0.001, remaining))
            try:
                result = await asyncio.wait_for(adapter.call_tool(call["tool"], args), timeout=timeout)
            except asyncio.TimeoutError:
                row.update(status="TIMEOUT", transport_status="TIMEOUT", reason="per_call_or_suite_deadline", selector_trace=trace)
                continue
            except Exception as exc:
                row.update(status="SDK_ERROR", transport_status="SDK_ERROR", reason=type(exc).__name__+":"+str(exc), raw_response=None, selector_trace=trace)
                continue
            raw = result.get("raw")
            raw_bytes = canonical(raw) if raw is not None else b""
            structured = result.get("structured")
            structured_bytes = canonical(structured) if structured is not None else b""
            row.update({k:v for k,v in result.items() if k != "raw"})
            row["response_bytes"] = len(raw_bytes)
            row["response_sha256"] = sha256(raw_bytes) if raw_bytes else None
            row["structured_bytes"] = len(structured_bytes)
            row["structured_sha256"] = sha256(structured_bytes) if structured_bytes else None
            row["raw_response"] = raw if len(raw_bytes) <= self.max_response_bytes else None
            row["response_status"] = "RESPONSE_OVERSIZE" if max(len(raw_bytes),len(structured_bytes)) > self.max_response_bytes else "WITHIN_LIMIT"
            if row["response_status"] == "RESPONSE_OVERSIZE":
                row.pop("structured", None)
                row["sources"]=[]; row["freshness"]=None
                row["reason"]="response_oversize_payload_omitted; size and sha256 retained"
            row["business_status"] = (result.get("structured") or {}).get("status") if isinstance(result.get("structured"), dict) else None
            row["freshness"] = (result.get("structured") or {}).get("freshness") if isinstance(result.get("structured"), dict) else None
            row["sources"] = (result.get("structured") or {}).get("sources", []) if isinstance(result.get("structured"), dict) else []
            row["selector_trace"] = trace
            if row.get("transport_status") == "TIMEOUT": row["status"] = "TIMEOUT"
            elif row.get("transport_status") == "SDK_ERROR" or result.get("is_error"): row["status"] = "SDK_ERROR"
            elif row["response_status"] == "RESPONSE_OVERSIZE": row["status"] = "RESPONSE_OVERSIZE"
            else:
                output_schema = adapter.tools.get(adapter.tool_aliases[call["tool"]], {}).get("outputSchema") if hasattr(adapter, "tool_aliases") else None
                if output_schema and result.get("structured") is not None:
                    errors = list(Draft202012Validator(output_schema).iter_errors(result["structured"]))
                    if errors:
                        row["status"] = "SDK_ERROR"
                        row["reason"] = "output_schema_invalid:" + errors[0].message
                        continue
                row["status"] = "RESPONSE_RECEIVED"
                if row["response_status"] == "WITHIN_LIMIT" and not result.get("is_error") and row.get("business_status") not in {"not_found", "not_supported"}:
                    outputs[call["call_id"]] = result.get("structured")
        attempted = sum(r.get("attempted", False) for r in results)
        return {"started_at_utc": started_utc.isoformat(), "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                "duration_seconds": round(time.monotonic()-began, 6), "planned": len(calls),
                "attempted": attempted, "results": results, "group_counts": group_counts,
                "status_counts": {s:sum(r.get("status")==s for r in results) for s in
                  ("RESPONSE_RECEIVED","SDK_ERROR","TIMEOUT","RESPONSE_OVERSIZE","DEPENDENCY_BLOCKED","EXECUTION_ERROR","NOT_RUN")}}
