"""Declarative, transport-independent sequential workflow engine for G04."""
from __future__ import annotations

import hashlib
import json
import re
import time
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
    text = str(value).translate(str.maketrans({"ي": "ی", "ك": "ک", "ۀ": "ه", "ة": "ه"}))
    text = text.replace("\u200c", " ").replace("\u200f", "").replace("\u200e", "")
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text


def _walk_special(value: Any):
    if isinstance(value, dict):
        if set(value) == {"$select"}:
            yield value["$select"]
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
    if isinstance(value, dict) and set(value) == {"$select"}:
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
    if not isinstance(calls, list) or not calls or len(calls) > 60: raise WorkflowError("plan_call_budget_invalid")
    ids = [c.get("call_id") for c in calls]
    if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids): raise WorkflowError("call_ids_must_be_unique")
    if set(plan.get("tools_required", [])) != TOOLS: raise WorkflowError("plan_must_cover_all_15_tools")
    if not TOOLS <= set(c.get("tool") for c in calls): raise WorkflowError("planned_calls_do_not_cover_all_tools")
    if set(tool_map) != TOOLS: raise WorkflowError("profile_alias_map_must_cover_15_tools")
    if set(plan.get("question_to_call_ids", {})) != set(QUESTION_IDS): raise WorkflowError("all_20_questions_need_mapping")
    call_by_id = {c["call_id"]: c for c in calls}
    for i, call in enumerate(calls):
        if call.get("tool") not in TOOLS or not call.get("group"): raise WorkflowError("call_tool_or_group_invalid")
        args_by_mode = call.get("arguments", {})
        if mode not in args_by_mode: raise WorkflowError("call_mode_arguments_missing:" + call["call_id"])
        for selector in _walk_special(args_by_mode[mode]):
            dep = selector.get("from_call_id")
            if dep not in ids[:i]: raise WorkflowError("dependency_must_reference_prior_call:" + call["call_id"])
            if not selector.get("path") or not selector.get("value_field"): raise WorkflowError("selector_path_or_value_field_missing")
            if not selector.get("match", {}).get("contains"): raise WorkflowError("selector_match_must_be_explicit")
        full_name = tool_map[call["tool"]]
        schema = schemas.get(full_name)
        if schema is not None:
            Draft202012Validator.check_schema(schema)
            candidate = _placeholder_args(args_by_mode[mode], schema)
            errors = list(Draft202012Validator(schema).iter_errors(candidate))
            if errors: raise WorkflowError("plan_arguments_not_schema_compatible:" + call["call_id"] + ":" + errors[0].message)
    for qid, refs in plan["question_to_call_ids"].items():
        if not isinstance(refs, list) or not refs or not set(refs) <= set(ids): raise WorkflowError("invalid_question_call_map:" + qid)
    budgets = plan.get("budgets", {})
    if budgets.get("max_calls") != 60 or budgets.get("max_calls_per_group") != 15 or budgets.get("deadline_seconds") != 600 or budgets.get("call_timeout_seconds") != 30 or budgets.get("max_response_bytes") != 1048576 or budgets.get("retries") != 0:
        raise WorkflowError("plan_budget_does_not_match_G04_fixed_limits")
    counts = {}
    for c in calls: counts[c["group"]] = counts.get(c["group"], 0) + 1
    if any(v > 15 for v in counts.values()): raise WorkflowError("group_call_limit_exceeded")
    return {"plan_sha256": sha256(plan), "question_set_sha256": qsha, "calls": len(calls), "groups": counts,
            "all_questions_mapped": True, "tools_covered": 15, "schema_validation": "PASS" if schemas else "BLOCKED_CONTRACT"}


def _at_path(value: Any, path: str) -> Any:
    current = value
    for part in path.split("."):
        if isinstance(current, list):
            try: current = current[int(part)]
            except (ValueError, IndexError): raise DependencyBlocked("selector_path_missing:" + path)
        elif isinstance(current, dict) and part in current: current = current[part]
        else: raise DependencyBlocked("selector_path_missing:" + path)
    return current


def resolve(value: Any, call_outputs: dict[str, Any]) -> Any:
    if isinstance(value, dict) and set(value) == {"$select"}:
        spec = value["$select"]
        if spec["from_call_id"] not in call_outputs: raise DependencyBlocked("selector_source_unavailable:" + spec["from_call_id"])
        rows = _at_path(call_outputs[spec["from_call_id"]], spec["path"])
        if not isinstance(rows, list): raise DependencyBlocked("selector_source_not_list:" + spec["path"])
        term = normalize_fa(spec["match"]["contains"])
        fields = spec["match"].get("fields", ["title"])
        matches = [row for row in rows if isinstance(row, dict) and any(
            term in normalize_fa(row.get(field, "")) for field in fields)]
        if len(matches) != 1:
            state = "missing" if not matches else "ambiguous"
            raise DependencyBlocked(f"selector_{state}:{spec['path']}:{term}:matches={len(matches)}")
        if spec["value_field"] not in matches[0]: raise DependencyBlocked("selector_value_field_missing:" + spec["value_field"])
        return matches[0][spec["value_field"]]
    if isinstance(value, dict): return {k: resolve(v, call_outputs) for k, v in value.items()}
    if isinstance(value, list): return [resolve(v, call_outputs) for v in value]
    return value


class WorkflowEngine:
    """Executes a declarative DAG sequentially against an injected adapter port."""
    def __init__(self, *, max_calls: int = 60, max_per_group: int = 15,
                 deadline_seconds: int = 600, call_timeout_seconds: int = 30,
                 max_response_bytes: int = 1048576):
        self.max_calls, self.max_per_group = max_calls, max_per_group
        self.deadline_seconds, self.call_timeout_seconds = deadline_seconds, call_timeout_seconds
        self.max_response_bytes = max_response_bytes

    async def run(self, plan: dict, adapter: AdapterPort, mode: str, started_monotonic: float | None = None) -> dict:
        began = time.monotonic() if started_monotonic is None else started_monotonic
        started_utc = datetime.now(timezone.utc)
        outputs: dict[str, Any] = {}
        results = []
        group_counts: dict[str, int] = {}
        calls = plan["calls"]
        if len(calls) > self.max_calls: raise WorkflowError("total_call_budget_exceeded_before_dispatch")
        for index, call in enumerate(calls):
            row = {"call_id": call["call_id"], "tool": call["tool"], "group": call["group"],
                   "question_ids": call["question_ids"], "attempted": False}
            results.append(row)
            if time.monotonic() - began >= self.deadline_seconds:
                row.update(status="NOT_RUN", reason="suite_deadline_exceeded")
                for remaining in calls[index + 1:]:
                    results.append({"call_id": remaining["call_id"], "tool": remaining["tool"],
                                    "group": remaining["group"], "question_ids": remaining["question_ids"],
                                    "attempted": False, "status": "NOT_RUN", "reason":"suite_deadline_exceeded"})
                break
            if group_counts.get(call["group"], 0) >= self.max_per_group:
                row.update(status="NOT_RUN", reason="per_group_budget_exceeded")
                continue
            try:
                args = resolve(call["arguments"][mode], outputs)
                schema = adapter.tools[adapter.tool_aliases[call["tool"]]]["inputSchema"] if hasattr(adapter, "tool_aliases") else None
                if schema is not None:
                    errors = list(Draft202012Validator(schema).iter_errors(args))
                    if errors: raise WorkflowError("dispatch_arguments_schema_invalid:" + errors[0].message)
            except DependencyBlocked as exc:
                row.update(status="DEPENDENCY_BLOCKED", reason=str(exc)); continue
            except Exception as exc:
                row.update(status="EXECUTION_ERROR", reason=type(exc).__name__ + ":" + str(exc)); continue
            group_counts[call["group"]] = group_counts.get(call["group"], 0) + 1
            row["arguments"] = args
            row["attempted"] = True
            result = await adapter.call_tool(call["tool"], args)
            raw = result.get("raw")
            raw_bytes = canonical(raw) if raw is not None else b""
            row.update({k:v for k,v in result.items() if k != "raw"})
            row["response_bytes"] = len(raw_bytes)
            row["response_sha256"] = sha256(raw_bytes) if raw_bytes else None
            row["raw_response"] = raw if len(raw_bytes) <= self.max_response_bytes else None
            row["response_status"] = "RESPONSE_OVERSIZE" if len(raw_bytes) > self.max_response_bytes else "WITHIN_LIMIT"
            row["business_status"] = (result.get("structured") or {}).get("status") if isinstance(result.get("structured"), dict) else None
            row["freshness"] = (result.get("structured") or {}).get("freshness") if isinstance(result.get("structured"), dict) else None
            row["sources"] = (result.get("structured") or {}).get("sources", []) if isinstance(result.get("structured"), dict) else []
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
                outputs[call["call_id"]] = result.get("structured")
        attempted = sum(r.get("attempted", False) for r in results)
        return {"started_at_utc": started_utc.isoformat(), "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                "duration_seconds": round(time.monotonic()-began, 6), "planned": len(calls),
                "attempted": attempted, "results": results, "group_counts": group_counts,
                "status_counts": {s:sum(r.get("status")==s for r in results) for s in
                  ("RESPONSE_RECEIVED","SDK_ERROR","TIMEOUT","RESPONSE_OVERSIZE","DEPENDENCY_BLOCKED","EXECUTION_ERROR","NOT_RUN")}}
