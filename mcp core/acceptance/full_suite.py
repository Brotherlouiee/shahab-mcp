"""Deterministic, fixture-only planner and runner for the proposed Full suite.

This module deliberately has no live/reference execution path. Its results describe
synthetic fixture transport only; semantic criteria remain GOLD_PENDING.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
import sys
import time
import tempfile
import re
from pathlib import Path
from typing import Any
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
ACCEPTANCE = Path(__file__).resolve().parent
from runner import sanitize
PLAN_PATH = ACCEPTANCE / "TOOL_ACCEPTANCE_PLAN.json"
REFERENCE_PATH = ACCEPTANCE / "REFERENCE_COLLECTION_PLAN.json"
BASELINES = ("saman", "tourism", "tourism_0_2_8")
CLASSES = ("valid_smoke", "invalid_input", "empty_result", "pagination", "dependent_call")
KNOWN_OPERATORS = {"response_envelope", "business_status", "transport_exchange", "freshness_label",
                   "source_provenance_shape", "unique_identity_shape", "business_coverage_consistency",
                   "document_extraction_content", "unsupported_evidence", "reference_comparison"}
TOOL_TIMEOUT_SECONDS = 30
SUITE_DEADLINE_SECONDS = 300
MAX_RESPONSE_BYTES = 1_000_000


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _read_sources() -> tuple[dict, dict, dict[str, dict], dict[str, str]]:
    plan_bytes, ref_bytes = PLAN_PATH.read_bytes(), REFERENCE_PATH.read_bytes()
    plan, ref = json.loads(plan_bytes), json.loads(ref_bytes)
    profiles: dict[str, dict] = {}
    hashes = {"tool_acceptance_plan": sha(plan_bytes), "reference_collection_plan": sha(ref_bytes)}
    for baseline in BASELINES:
        rel = plan["banks"][baseline]["profile"]
        raw = (ACCEPTANCE / rel).read_bytes()
        profiles[baseline] = json.loads(raw)
        hashes[f"profile:{baseline}"] = sha(raw)
    return plan, ref, profiles, hashes


def _resolve_args(value: Any) -> bool:
    if isinstance(value, dict):
        if set(value) == {"$ref"}:
            return False
        return all(_resolve_args(v) for v in value.values())
    if isinstance(value, list):
        return all(_resolve_args(v) for v in value)
    return True


def _resolve_typed_refs(value: Any, outputs: dict[str, dict]) -> Any:
    if isinstance(value, dict):
        if set(value) == {"$ref"}:
            path = value["$ref"]
            if not isinstance(path, str) or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.(?:[A-Za-z0-9_-]+|[0-9]+))*", path):
                raise ValueError("dependency_selector_invalid")
            parts = path.split(".")
            if parts[0] not in outputs:
                raise LookupError(f"dependency_output_missing:{parts[0]}")
            current: Any = outputs[parts[0]]
            for part in parts[1:]:
                if isinstance(current, dict) and part in current:
                    current = current[part]
                elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
                    current = current[int(part)]
                else:
                    raise LookupError(f"dependency_selector_unresolved:{path}")
            if not isinstance(current, str) or not current.strip():
                raise TypeError(f"dependency_identifier_not_nonempty_string:{path}")
            return current
        return {k: _resolve_typed_refs(v, outputs) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_typed_refs(v, outputs) for v in value]
    return value


def _call_payload(call: Any) -> dict:
    structured = getattr(call, "structuredContent", None) or getattr(call, "structured_content", None)
    if isinstance(structured, dict):
        return structured
    content = getattr(call, "content", [])
    for item in content:
        text = getattr(item, "text", None)
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict): return parsed
            except json.JSONDecodeError:
                continue
    raise ValueError("fixture_response_has_no_structured_object")


def build_plan() -> dict:
    source_plan, ref_plan, profiles, source_hashes = _read_sources()
    from scenario_matrix import build_matrix
    matrix = build_matrix()
    rows, batches = [], []
    counts = {"applicable": 0, "not_applicable": 0, "blocked": 0}
    matrix_contracts = {(c["baseline"], c["tool_name"]): c for c in matrix["contracts"]}
    for scenario in matrix["scenarios"]:
        contract = matrix_contracts[(scenario["baseline"], scenario["tool"])]
        classification = scenario["status"]
        status = "applicable" if classification == "READY" else (
            "not_applicable" if classification == "NOT_APPLICABLE" else "blocked")
        counts[status] += 1
        args = scenario.get("test_arguments", scenario["arguments_template"])
        row = {**scenario, "classification": classification, "status": status,
               "arguments": sanitize(args), "input_schema": contract.get("input_schema"),
               "output_schema": contract.get("output_schema"),
               "contract_source": contract.get("source"),
               "preconditions": ["deterministic source and contract hashes validated", "local schema-driven fixture only"],
               "timeout_seconds": TOOL_TIMEOUT_SECONDS, "max_response_bytes": MAX_RESPONSE_BYTES,
               "retry_count": 0, "cache_policy": "no persisted response cache; one run-local fixture session per batch",
               "gold_status": "GOLD_PENDING"}
        rows.append(row)
    for baseline in BASELINES:
        for scenario_class in CLASSES:
            batch_id = f"{baseline}:{scenario_class}"
            batch_rows = [r for r in rows if r["baseline"] == baseline and r["scenario_class"] == scenario_class]
            call_budget = sum(r["call_budget"] for r in batch_rows if r["status"] == "applicable")
            if call_budget > 15:
                raise ValueError(f"batch_call_budget_exceeded:{batch_id}:{call_budget}")
            batches.append({"batch_id": batch_id, "baseline": baseline, "scenario_class": scenario_class,
                            "scenario_ids": [r["scenario_id"] for r in batch_rows], "size": len(batch_rows),
                            "call_budget": call_budget, "max_calls": 15})
    source_hashes["scenario_matrix_sha256"] = matrix["matrix_sha256"]
    body = {"schema_version": 2, "suite": "offline_full_plan", "execution_policy": "offline_fixture_only",
            "sources": source_hashes, "reference_plan_status": ref_plan.get("status"),
            "baselines": list(BASELINES), "scenario_classes": list(CLASSES), "planned": len(rows),
            "counts": counts, "classification_counts": matrix["counts"], "batches": batches, "scenarios": rows,
            "contracts": matrix["contracts"], "criteria_catalog": matrix["criteria_catalog"],
            "limitations": ["fixture transport is not bank behavior", "Gold comparisons are not executed",
                            "tourism 0.2.8 exact contract is unavailable and remains blocked",
                            "no live or reference requests are supported"]}
    body["plan_sha256"] = sha(canonical(body))
    return body


def validate_plan(plan: dict) -> None:
    digest = plan.get("plan_sha256")
    unsigned = dict(plan); unsigned.pop("plan_sha256", None)
    if digest != sha(canonical(unsigned)):
        raise ValueError("plan_digest_mismatch")
    _, _, _, sources = _read_sources()
    from scenario_matrix import build_matrix
    sources["scenario_matrix_sha256"] = build_matrix()["matrix_sha256"]
    if plan.get("sources") != sources:
        raise ValueError("source_hash_mismatch_rebuild_plan")
    expected_plan = build_plan()
    if plan != expected_plan:
        raise ValueError("plan_content_not_equal_to_deterministic_source_expansion")
    if any(b.get("size", 16) > 15 for b in plan.get("batches", [])):
        raise ValueError("batch_limit_exceeded")


async def _run_fixture(plan: dict, output: Path, resume: bool = False) -> dict:
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from jsonschema import Draft202012Validator

    fixture = ACCEPTANCE / "fixture_server.py"
    checkpoint_path = output / "checkpoint.json"
    if output.exists() and any(output.iterdir()):
        if not resume or not checkpoint_path.is_file():
            raise ValueError("full_output_directory_must_be_empty_or_valid_resume_checkpoint_required")
        checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        if checkpoint.get("plan_sha256") != plan["plan_sha256"]:
            raise ValueError("resume_plan_hash_mismatch")
        results = checkpoint.get("results")
        in_progress = checkpoint.get("in_progress", [])
        applicable = {row["scenario_id"]: row for row in plan["scenarios"] if row["status"] == "applicable"}
        if not isinstance(results, list) or not isinstance(in_progress, list):
            raise ValueError("resume_checkpoint_contract_invalid")
        result_ids = [r.get("scenario_id") for r in results]
        if len(result_ids) != len(set(result_ids)) or any(sid not in applicable for sid in result_ids):
            raise ValueError("resume_checkpoint_result_ids_invalid")
        if any(sid not in applicable or sid in result_ids for sid in in_progress) or len(in_progress) > 1:
            raise ValueError("resume_checkpoint_in_progress_invalid")
        for sid in in_progress:
            row = applicable[sid]
            results.append({"scenario_id": sid, "batch_id": f"{row['baseline']}:valid_smoke",
                            "baseline": row["baseline"], "tool": row["tool"], "arguments": row["arguments"],
                            "status": "INTERRUPTED_UNKNOWN", "fixture_only": True,
                            "transport_status": "UNKNOWN", "business_status": "UNKNOWN",
                            "evidence_status": "SYNTHETIC_NO_SOURCE", "semantic_status": "GOLD_PENDING",
                            "reason": "call_was_started_before_interruption; not retried to prevent duplicate execution",
                            "criteria_status": "GOLD_PENDING", "call_started": True, "call_count": 1})
        completed_ids = {r["scenario_id"] for r in results}
    else:
        if resume:
            raise ValueError("resume_checkpoint_missing")
        output.mkdir(parents=True, exist_ok=True)
        results = []
        completed_ids = set()

    def save_checkpoint(in_progress: list[str] | None = None) -> None:
        state = {"schema_version": 1, "plan_sha256": plan["plan_sha256"],
                 "results": results, "in_progress": in_progress or []}
        temp_path = checkpoint_path.with_suffix(".json.tmp")
        temp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp_path.replace(checkpoint_path)

    save_checkpoint()
    started_at = datetime.now(timezone.utc).isoformat()
    suite_started = time.monotonic()
    source_plan, _, profiles, _ = _read_sources()
    profile_tools = {base: {t["name"]: t for t in profiles[base]["tools"]} for base in BASELINES}
    contracts = {(c["baseline"], c["tool_name"]): c for c in plan.get("contracts", [])}
    dependency_outputs: dict[str, dict[str, dict]] = {base: {} for base in BASELINES}
    for saved in results:
        if saved.get("dependency_outputs") and saved.get("baseline") in dependency_outputs:
            dependency_outputs[saved["baseline"]].update(saved["dependency_outputs"])

    def _schema_path_for(baseline: str) -> Path:
        rows = [c for c in plan["contracts"] if c["baseline"] == baseline and c.get("input_schema")]
        return Path(tempfile.gettempdir()) / f"shahab-full-schemas-{plan['plan_sha256'][:12]}-{baseline}.json"

    async def call_one(session: ClientSession, name: str, args: dict, schema: dict, output_schema: dict | None = None) -> dict:
        errors = list(Draft202012Validator(schema).iter_errors(args))
        if errors:
            raise ValueError("fixture_call_arguments_invalid:" + ";".join(e.message for e in errors[:3]))
        begun = datetime.now(timezone.utc).isoformat(); timer = time.monotonic()
        call = await asyncio.wait_for(session.call_tool(name, arguments=args), timeout=TOOL_TIMEOUT_SECONDS)
        payload = _call_payload(call) if not bool(getattr(call, "isError", getattr(call, "is_error", False))) else {}
        if payload and output_schema:
            output_errors = list(Draft202012Validator(output_schema).iter_errors(payload))
            if output_errors:
                raise ValueError("fixture_output_schema_invalid:" + ";".join(e.message for e in output_errors[:3]))
        raw = canonical(payload) if payload else canonical({"is_error": True})
        return {"call_started": True, "started_at_utc": begun, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                "elapsed_ms": round((time.monotonic() - timer) * 1000, 3), "is_error": bool(getattr(call, "isError", getattr(call, "is_error", False))),
                "payload": payload, "response_sha256": sha(raw), "response_bytes": len(raw),
                "transport_status": "PASS" if len(raw) <= MAX_RESPONSE_BYTES else "RESPONSE_TOO_LARGE"}

    for batch in plan["batches"]:
        runnable = [r for r in plan["scenarios"] if r["scenario_id"] in batch["scenario_ids"]
                    and r["status"] == "applicable" and r["scenario_id"] not in completed_ids]
        if not runnable:
            continue
        if batch.get("call_budget", len(runnable)) > batch.get("max_calls", 15):
            raise ValueError(f"batch_call_budget_exceeded:{batch['batch_id']}")
        baseline = batch["baseline"]
        schema_path = _schema_path_for(baseline)
        schema_path.write_text(json.dumps({c["tool_name"]: c["input_schema"] for c in plan["contracts"]
                                           if c["baseline"] == baseline and c.get("input_schema")}, ensure_ascii=False), encoding="utf-8")
        prefix = runnable[0]["tool"].split("_", 1)[0]
        env = dict(os.environ); env["FIXTURE_TOOL_PREFIX"] = prefix
        env["FIXTURE_INPUT_SCHEMAS_PATH"] = str(schema_path)
        env["FIXTURE_SCENARIO_CLASS"] = batch["scenario_class"]
        params = StdioServerParameters(command=sys.executable, args=[str(fixture)], env=env)
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    inventory = {t.name for t in (await session.list_tools()).tools}
                    expected = {r["tool"] for r in runnable}
                    if not expected <= inventory: raise ValueError(f"fixture_inventory_mismatch:{batch['batch_id']}")
                    for row in runnable:
                        save_checkpoint([row["scenario_id"]])
                        args = row["arguments"]
                        steps, failure, final_payload = [], None, {}
                        try:
                            if time.monotonic() - suite_started >= SUITE_DEADLINE_SECONDS:
                                raise TimeoutError("suite_deadline_exceeded")
                            if row["scenario_class"] == "dependent_call":
                                chain = row.get("dependency_chain", [row["tool"]])
                                for tool_name in chain:
                                    profile_tool = profile_tools[baseline][tool_name]
                                    resolved = _resolve_typed_refs(profile_tool.get("arguments", {}), dependency_outputs[baseline])
                                    contract = contracts[(baseline, tool_name)]
                                    step = await call_one(session, tool_name, resolved, contract["input_schema"], contract["output_schema"])
                                    steps.append({"tool": tool_name, **{k:v for k,v in step.items() if k != "payload"},
                                                  "response": step["payload"]})
                                    if step["is_error"] or step["transport_status"] != "PASS":
                                        raise LookupError(f"dependency_upstream_failed:{tool_name}")
                                    dependency_outputs[baseline][profile_tool.get("output_key", tool_name)] = step["payload"]
                                    final_payload = step["payload"]
                            elif row["scenario_class"] == "valid_smoke":
                                resolved = _resolve_typed_refs(args, dependency_outputs[baseline])
                                step = await call_one(session, row["tool"], resolved, row["input_schema"], row["output_schema"])
                                steps.append({"tool": row["tool"], **{k:v for k,v in step.items() if k != "payload"}, "response": step["payload"]})
                                final_payload = step["payload"]
                                if step["is_error"]: raise RuntimeError("valid_scenario_fixture_tool_error")
                                dependency_outputs[baseline][row.get("output_key", row["tool"])] = final_payload
                            elif row["scenario_class"] == "invalid_input":
                                try:
                                    call = await asyncio.wait_for(session.call_tool(row["tool"], arguments=args), timeout=TOOL_TIMEOUT_SECONDS)
                                    rejected = bool(getattr(call, "isError", getattr(call, "is_error", False)))
                                    steps.append({"tool": row["tool"], "call_started": True, "expected_rejection": rejected,
                                                  "transport_status": "PASS", "response_sha256": sha(canonical({"is_error": rejected}))})
                                except Exception as exc:
                                    rejected = getattr(exc, "code", None) == -32602 or "-32602" in str(exc)
                                    if not rejected: raise
                                    steps.append({"tool": row["tool"], "call_started": False, "expected_rejection": True,
                                                  "transport_status": "PASS", "rejection_type": type(exc).__name__})
                                if not rejected: raise AssertionError("invalid_input_was_not_rejected")
                            elif row["scenario_class"] == "pagination":
                                first_args = dict(args); first_args["limit"] = 1; first_args["page_token"] = None
                                first_args = _resolve_typed_refs(first_args, dependency_outputs[baseline])
                                first = await call_one(session, row["tool"], first_args, row["input_schema"], row["output_schema"])
                                steps.append({"tool": row["tool"], "page": 1, **{k:v for k,v in first.items() if k != "payload"}, "response": first["payload"]})
                                cursor = first["payload"].get("data", {}).get("next_page_token")
                                if first["is_error"] or not isinstance(cursor, str) or not cursor:
                                    raise AssertionError("page_one_next_cursor_missing")
                                second_args = dict(first_args); second_args["page_token"] = cursor
                                second = await call_one(session, row["tool"], second_args, row["input_schema"], row["output_schema"])
                                steps.append({"tool": row["tool"], "page": 2, **{k:v for k,v in second.items() if k != "payload"}, "response": second["payload"]})
                                first_items = first["payload"].get("data", {}).get("items", [])
                                second_items = second["payload"].get("data", {}).get("items", [])
                                if first["is_error"] or second["is_error"] or not first_items or not second_items or first_items == second_items or second["payload"].get("data", {}).get("next_page_token") is not None:
                                    raise AssertionError("pagination_two_page_assertion_failed")
                                final_payload = second["payload"]
                            else:  # synthetic empty-result response-shape scenario
                                args = _resolve_typed_refs(args, {key: {"data": {"categories": [{"category_id":"fixture-id"}], "pages":[{"page_id":"fixture-id"}], "services":[{"service_id":"fixture-id"}], "documents":[{"document_id":"fixture-id"}]}} for key in dependency_outputs[baseline]})
                                step = await call_one(session, row["tool"], args, row["input_schema"], row["output_schema"])
                                steps.append({"tool": row["tool"], **{k:v for k,v in step.items() if k != "payload"}, "response": step["payload"]})
                                final_payload = step["payload"]
                                if step["is_error"] or not isinstance(final_payload.get("data"), dict) or final_payload.get("status") != "not_found":
                                    raise AssertionError("empty_result_fixture_shape_assertion_failed")
                            status = "EXPECTED_REJECTION_PASS" if row["scenario_class"] == "invalid_input" else "FIXTURE_SCENARIO_PASS"
                        except Exception as exc:
                            failure = {"error_type": type(exc).__name__, "reason": str(exc)}
                            status = "FIXTURE_ERROR"
                        call_count = len([s for s in steps if s.get("call_started")])
                        step_transport = [s.get("transport_status", "UNKNOWN") for s in steps]
                        transport_status = "FAIL" if "FAIL" in step_transport or "RESPONSE_TOO_LARGE" in step_transport else ("PASS" if step_transport else "UNKNOWN")
                        business_status = "ERROR" if any(s.get("is_error") for s in steps) else ("FIXTURE_ONLY" if steps else "UNKNOWN")
                        result_row = {"scenario_id": row["scenario_id"], "batch_id": batch["batch_id"],
                            "baseline": baseline, "tool": row["tool"], "scenario_class": row["scenario_class"],
                            "arguments": sanitize(args), "criteria_ids": row["criteria_ids"], "call_started": call_count > 0,
                            "call_count": call_count, "steps": steps, "status": status, "fixture_only": True,
                            "transport_status": transport_status, "business_status": business_status,
                            "evidence_status": "SYNTHETIC_NO_SOURCE", "semantic_status": "GOLD_PENDING",
                            "criteria_status": "GOLD_PENDING", "dependency_outputs": dependency_outputs[baseline] if row["scenario_class"] == "valid_smoke" else {}}
                        if failure: result_row.update(failure)
                        if final_payload and row["scenario_class"] != "invalid_input":
                            result_row["response_sha256"] = sha(canonical(final_payload)); result_row["response_bytes"] = len(canonical(final_payload))
                        results.append(result_row); completed_ids.add(row["scenario_id"]); save_checkpoint()
        finally:
            schema_path.unlink(missing_ok=True)
    scenario_attempted = len(results)
    attempted = sum(row.get("call_count", 0) for row in results)
    succeeded = sum(row["status"] in {"FIXTURE_SCENARIO_PASS", "EXPECTED_REJECTION_PASS"} for row in results)
    failed = sum(row["status"] == "FIXTURE_ERROR" for row in results)
    uncertain = sum(row["status"] == "INTERRUPTED_UNKNOWN" for row in results)
    blocked = plan["counts"]["blocked"]
    not_applicable = plan["counts"]["not_applicable"]
    not_run = plan["counts"]["applicable"] - scenario_attempted
    criteria_status_counts = {"GOLD_PENDING": sum(row.get("criteria_status") == "GOLD_PENDING" for row in results)}
    transport_status_counts = {key: sum(row.get("transport_status") == key for row in results)
                               for key in ("PASS", "FAIL", "UNKNOWN", "RESPONSE_TOO_LARGE")}
    business_status_counts = {key: sum(row.get("business_status") == key for row in results)
                              for key in ("FIXTURE_ONLY", "ERROR", "UNKNOWN")}
    result = {"schema_version": 2, "plan_sha256": plan["plan_sha256"], "execution_mode": "offline_fixture_only",
              "real_banks_executed": False, "live_requests": 0, "reference_requests": 0,
              "runtime": {"python": sys.version.split()[0], "mcp_sdk": importlib.metadata.version("mcp")},
              "started_at_utc": started_at, "finished_at_utc": datetime.now(timezone.utc).isoformat(), "scenarios_attempted": scenario_attempted,
              "planned": plan["planned"], "applicable": plan["counts"]["applicable"],
              "attempted": attempted, "succeeded": succeeded, "failed": failed, "blocked": blocked,
              "not_applicable": not_applicable, "uncertain_not_retried": uncertain, "not_run": not_run,
              "fixture_calls": attempted, "plan_counts": plan["counts"], "classification_counts": plan["classification_counts"],
              "transport_status_counts": transport_status_counts,
              "business_status_counts": business_status_counts,
              "criteria_status_counts": criteria_status_counts,
              "batch_summaries": [{"batch_id": b["batch_id"], "planned": b["size"],
                  "applicable": sum(r["scenario_id"] in b["scenario_ids"] for r in results),
                  "attempted": sum(r["batch_id"] == b["batch_id"] for r in results)} for b in plan["batches"]],
              "results": results, "semantic_acceptance": "NOT_ESTABLISHED_GOLD_PENDING",
              "limitations": ["fixture calls are not bank behavior", "no independent Gold was used",
                              "Tourism 0.2.8 remains blocked where exact Core 0.2.3 contracts are absent"]}
    output.mkdir(parents=True, exist_ok=True)
    result_path = output / "result.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    invocation_path = output / "invocations.jsonl"
    invocation_path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in results), encoding="utf-8")
    report_path = output / "report.md"
    report_path.write_text(
        "# گزارش اجرای Full آفلاین\n\n"
        f"- شناسه طرح: `{plan['plan_sha256']}`\n- برنامه‌ریزی‌شده: {plan['planned']}\n"
        f"- برنامه: {result['planned']}؛ آماده: {result['applicable']}؛ سناریوهای اجراشده: {scenario_attempted}؛ فراخوانی MCP: {attempted}\n"
        f"- موفق: {succeeded}؛ شکست واقعی: {failed}؛ مسدود: {blocked}؛ نامرتبط: {not_applicable}؛ اجرا‌نشده: {not_run}\n"
        "- تماس زنده بانک: ۰؛ دریافت مرجع: ۰؛ پذیرش معنایی: `GOLD_PENDING`\n\n"
        "این اجرا فقط انتقال STDIO به fixture مصنوعی را می‌سنجد و نتیجه‌ای درباره رفتار بانک‌ها یا صحت معنایی آن‌ها نمی‌دهد.\n",
        encoding="utf-8")
    manifest_path = output / "MANIFEST_SHA256.txt"
    manifest_path.write_text("\n".join(f"{sha(path.read_bytes())}  {path.name}"
                                         for path in (result_path, invocation_path, report_path, checkpoint_path)) + "\n", encoding="utf-8")
    save_checkpoint()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("plan"); p.add_argument("--output", type=Path, required=True)
    r = subs.add_parser("run"); r.add_argument("--plan", type=Path, required=True); r.add_argument("--output", type=Path, required=True)
    r.add_argument("--mode", choices=("offline",), required=True); r.add_argument("--fixture-only", action="store_true", required=True)
    r.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            plan = build_plan(); args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"plan_sha256": plan["plan_sha256"], "planned": plan["planned"], "counts": plan["counts"]}))
        else:
            plan = json.loads(args.plan.read_text(encoding="utf-8")); validate_plan(plan)
            result = asyncio.run(_run_fixture(plan, args.output, args.resume)); print(json.dumps({"fixture_calls": result["fixture_calls"], "semantic_acceptance": result["semantic_acceptance"]}))
    except Exception as exc:
        print(f"full_suite_error:{type(exc).__name__}:{exc}", file=sys.stderr); return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
