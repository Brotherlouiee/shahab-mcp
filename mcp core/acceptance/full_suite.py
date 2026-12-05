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


def build_plan() -> dict:
    source_plan, ref_plan, profiles, source_hashes = _read_sources()
    rows, batches, criteria_catalog = [], [], {}
    known = set(source_plan.get("criteria_contract", {}).get("operators", {})) & KNOWN_OPERATORS
    all_known = set(source_plan.get("criteria_contract", {}).get("operators", {})) == KNOWN_OPERATORS
    for baseline in BASELINES:
        bank = source_plan["banks"][baseline]
        profile = profiles[baseline]
        bank_tools = bank.get("tools", [])
        prof_tools = profile.get("tools", [])
        prof_names = [x.get("name") for x in prof_tools]
        if len(prof_names) != 15 or len(set(prof_names)) != 15:
            raise ValueError(f"profile_tool_inventory_invalid:{baseline}")
        if [x.get("tool_name") for x in bank_tools] != prof_names:
            raise ValueError(f"plan_profile_inventory_mismatch:{baseline}")
        for scenario_class in CLASSES:
            batch_id = f"{baseline}:{scenario_class}"
            batch_rows = []
            for idx, (tool_plan, tool_profile) in enumerate(zip(bank_tools, prof_tools), 1):
                crit = tool_plan.get("g03_criteria", [])
                for criterion in crit:
                    criteria_catalog[criterion["id"]] = criterion
                unknown = sorted({c.get("operator", "") for c in crit} - known)
                dependency_refs = []
                stack = [tool_profile.get("arguments", {})]
                while stack:
                    value = stack.pop()
                    if isinstance(value, dict):
                        if set(value) == {"$ref"}:
                            dependency_refs.append(value["$ref"])
                        else:
                            stack.extend(value.values())
                    elif isinstance(value, list):
                        stack.extend(value)
                if unknown or not all_known:
                    status, reason = "blocked", "unknown_criteria_operator_or_contract"
                elif scenario_class == "valid_smoke":
                    args = tool_profile.get("arguments", {})
                    if not _resolve_args(args):
                        status, reason = "blocked", "dependency_reference_has_no_declared_output_contract"
                    elif not isinstance(args, dict) or set(args) - {"query"} or ("query" in args and not isinstance(args["query"], str)):
                        status, reason = "blocked", "unknown_fixture_arguments_or_schema"
                    else:
                        status, reason = "applicable", None
                elif scenario_class == "dependent_call":
                    status, reason = "blocked", "dependency_case_arguments_and_output_contract_not_pinned"
                else:
                    status, reason = "blocked", f"{scenario_class}_arguments_or_fixture_contract_not_pinned"
                row = {"scenario_id": f"{baseline}:{scenario_class}:{idx:02d}", "baseline": baseline,
                       "tool": tool_profile["name"], "logical_tool": tool_plan.get("logical_tool"),
                       "scenario_class": scenario_class, "arguments": sanitize(tool_profile.get("arguments", {})),
                       "status": status, "reason": reason, "criteria_ids": [c.get("id") for c in crit],
                       "preconditions": ["deterministic plan and source hashes validated", "local fixture server only"] if scenario_class == "valid_smoke" else [],
                       "dependencies": dependency_refs, "expected": "fixture MCP response; no bank semantic claim" if scenario_class == "valid_smoke" else None,
                       "timeout_seconds": TOOL_TIMEOUT_SECONDS, "max_response_bytes": MAX_RESPONSE_BYTES,
                       "retry_count": 0, "cache_policy": "no persisted response cache; one run-local fixture session per batch",
                       "criteria_unknown": unknown, "gold_status": "GOLD_PENDING"}
                rows.append(row); batch_rows.append(row["scenario_id"])
            batches.append({"batch_id": batch_id, "baseline": baseline, "scenario_class": scenario_class,
                            "scenario_ids": batch_rows, "size": len(batch_rows), "max_size": 15})
    counts = {x: sum(r["status"] == x for r in rows) for x in ("applicable", "not_applicable", "blocked")}
    body = {"schema_version": 1, "suite": "offline_full_plan", "execution_policy": "offline_fixture_only",
            "sources": source_hashes, "reference_plan_status": ref_plan.get("status"),
            "baselines": list(BASELINES), "scenario_classes": list(CLASSES), "planned": len(rows),
            "counts": counts, "batches": batches, "scenarios": rows,
            "criteria_catalog": dict(sorted(criteria_catalog.items())),
            "limitations": ["fixture transport is not bank behavior", "Gold comparisons are not executed",
                            "no live or reference requests are supported"]}
    body["plan_sha256"] = sha(canonical(body))
    return body


def validate_plan(plan: dict) -> None:
    digest = plan.get("plan_sha256")
    unsigned = dict(plan); unsigned.pop("plan_sha256", None)
    if digest != sha(canonical(unsigned)):
        raise ValueError("plan_digest_mismatch")
    _, _, _, sources = _read_sources()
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
                            "criteria_status": "GOLD_PENDING"})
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
    for batch in plan["batches"]:
        runnable = [r for r in plan["scenarios"] if r["scenario_id"] in batch["scenario_ids"]
                    and r["status"] == "applicable" and r["scenario_id"] not in completed_ids]
        if not runnable:
            continue
        prefix = runnable[0]["tool"].split("_", 1)[0]
        env = dict(os.environ); env["FIXTURE_TOOL_PREFIX"] = prefix
        params = StdioServerParameters(command=sys.executable, args=[str(fixture)], env=env)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                inventory = {t.name for t in (await session.list_tools()).tools}
                expected = {r["tool"] for r in runnable}
                if not expected <= inventory:
                    raise ValueError(f"fixture_inventory_mismatch:{batch['batch_id']}")
                for row in runnable:
                    args = row["arguments"]
                    if not isinstance(args, dict) or not all(isinstance(k, str) for k in args):
                        results.append({"scenario_id": row["scenario_id"], "batch_id": batch["batch_id"],
                                        "status": "BLOCKED", "reason": "unknown_arguments"}); continue
                    call_started = datetime.now(timezone.utc).isoformat()
                    call_timer = time.monotonic()
                    save_checkpoint([row["scenario_id"]])
                    try:
                        if time.monotonic() - suite_started >= SUITE_DEADLINE_SECONDS:
                            raise TimeoutError("suite_deadline_exceeded")
                        call = await asyncio.wait_for(session.call_tool(row["tool"], arguments=args), timeout=TOOL_TIMEOUT_SECONDS)
                        content = getattr(call, "content", [])
                        payload = [{"type": getattr(c, "type", None), "text": getattr(c, "text", None)} for c in content]
                        response_bytes = canonical(payload)
                        response_hash = sha(response_bytes)
                        is_error = bool(getattr(call, "isError", getattr(call, "is_error", False)))
                        results.append({"scenario_id": row["scenario_id"], "batch_id": batch["batch_id"],
                                        "baseline": row["baseline"], "tool": row["tool"], "arguments": sanitize(args),
                                        "criteria_ids": row["criteria_ids"],
                                        "started_at_utc": call_started,
                                        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                                        "elapsed_ms": round((time.monotonic() - call_timer) * 1000, 3),
                                        "status": ("RESPONSE_TOO_LARGE" if len(response_bytes) > MAX_RESPONSE_BYTES
                                                   else "FIXTURE_TOOL_ERROR" if is_error else "FIXTURE_CALLED"),
                                        "fixture_only": True, "response_sha256": response_hash,
                                        "response_bytes": len(response_bytes),
                                        "transport_status": "PASS" if len(response_bytes) <= MAX_RESPONSE_BYTES else "RESPONSE_TOO_LARGE",
                                        "business_status": "ERROR" if is_error else "FIXTURE_ONLY",
                                        "evidence_status": "SYNTHETIC_NO_SOURCE", "semantic_status": "GOLD_PENDING",
                                        "is_error": is_error, "criteria_status": "GOLD_PENDING"})
                    except Exception as exc:
                        results.append({"scenario_id": row["scenario_id"], "batch_id": batch["batch_id"],
                                        "baseline": row["baseline"], "tool": row["tool"], "arguments": sanitize(args),
                                        "criteria_ids": row["criteria_ids"],
                                        "started_at_utc": call_started,
                                        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                                        "elapsed_ms": round((time.monotonic() - call_timer) * 1000, 3),
                                        "status": "FIXTURE_ERROR", "fixture_only": True,
                                        "transport_status": "FAIL", "business_status": "UNKNOWN",
                                        "evidence_status": "SYNTHETIC_NO_SOURCE", "semantic_status": "GOLD_PENDING",
                                        "error_type": type(exc).__name__, "criteria_status": "GOLD_PENDING"})
                    completed_ids.add(row["scenario_id"])
                    save_checkpoint()
    attempted = len(results)
    succeeded = sum(row["status"] == "FIXTURE_CALLED" for row in results)
    failed = sum(row["status"] in {"FIXTURE_ERROR", "FIXTURE_TOOL_ERROR", "RESPONSE_TOO_LARGE"} for row in results)
    uncertain = sum(row["status"] == "INTERRUPTED_UNKNOWN" for row in results)
    blocked = plan["counts"]["blocked"]
    not_run = plan["counts"]["applicable"] - attempted
    criteria_status_counts = {"GOLD_PENDING": sum(row.get("criteria_status") == "GOLD_PENDING" for row in results)}
    transport_status_counts = {key: sum(row.get("transport_status") == key for row in results)
                               for key in ("PASS", "FAIL", "UNKNOWN", "RESPONSE_TOO_LARGE")}
    business_status_counts = {key: sum(row.get("business_status") == key for row in results)
                              for key in ("FIXTURE_ONLY", "ERROR", "UNKNOWN")}
    result = {"schema_version": 1, "plan_sha256": plan["plan_sha256"], "execution_mode": "offline_fixture_only",
              "real_banks_executed": False, "live_requests": 0, "reference_requests": 0,
              "runtime": {"python": sys.version.split()[0], "mcp_sdk": importlib.metadata.version("mcp")},
              "started_at_utc": started_at, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
              "planned": plan["planned"], "applicable": plan["counts"]["applicable"],
              "attempted": attempted, "succeeded": succeeded, "failed": failed, "blocked": blocked,
              "uncertain_not_retried": uncertain, "not_run": not_run, "fixture_calls": attempted, "plan_counts": plan["counts"],
              "transport_status_counts": transport_status_counts,
              "business_status_counts": business_status_counts,
              "criteria_status_counts": criteria_status_counts,
              "batch_summaries": [{"batch_id": b["batch_id"], "planned": b["size"],
                  "applicable": sum(r["scenario_id"] in b["scenario_ids"] for r in results),
                  "attempted": sum(r["batch_id"] == b["batch_id"] for r in results)} for b in plan["batches"]],
              "results": results, "semantic_acceptance": "NOT_ESTABLISHED_GOLD_PENDING",
              "limitations": ["fixture calls are not bank behavior", "no independent Gold was used",
                              "blocked scenarios have unknown args, dependencies, or contracts"]}
    output.mkdir(parents=True, exist_ok=True)
    result_path = output / "result.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    invocation_path = output / "invocations.jsonl"
    invocation_path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in results), encoding="utf-8")
    report_path = output / "report.md"
    report_path.write_text(
        "# گزارش اجرای Full آفلاین\n\n"
        f"- شناسه طرح: `{plan['plan_sha256']}`\n- برنامه‌ریزی‌شده: {plan['planned']}\n"
        f"- قابل اجرا: {result['applicable']}؛ اجراشده: {attempted}؛ موفق: {succeeded}؛ شکست: {failed}\n"
        f"- مسدود با دلیل قراردادی/ورودی/وابستگی: {blocked}؛ اجرا‌نشده از موارد قابل اجرا: {not_run}\n"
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
