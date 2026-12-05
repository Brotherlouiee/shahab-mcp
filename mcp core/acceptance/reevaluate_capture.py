"""Versioned, offline-only reevaluation of saved acceptance captures."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from runner import evaluate_assertions, evaluate_gold_record, sanitize


FRESHNESS = {"live", "cached", "offline", "mixed", "unknown"}
BUSINESS = {"ok", "partial", "not_supported", "error", "blocked", "unknown"}


def _payload(tool: dict[str, Any]) -> tuple[dict[str, Any] | None, bool]:
    response = tool.get("response", tool.get("result"))
    if isinstance(response, dict) and "structuredContent" not in response and "content" not in response:
        response = {"structuredContent": response, "content": [],
                    "isError": bool(tool.get("is_error", tool.get("isError", False)))}
    if not isinstance(response, dict):
        return None, False
    structured = response.get("structuredContent") or response.get("structured_content")
    if not isinstance(structured, dict):
        structured = None
    return structured, bool(response.get("isError", response.get("is_error", False)))


def _items(payload: dict[str, Any] | None) -> list[tuple[str, list[Any]]]:
    if not payload or not isinstance(payload.get("data"), dict):
        return []
    collections = {"nodes", "categories", "pages", "services", "items", "documents", "families",
                   "systems", "branches", "news", "feeds", "faqs", "channels", "contact_assets",
                   "external_references", "unclassified_routes"}
    return [(str(key), value) for key, value in payload["data"].items()
            if key in collections and isinstance(value, list)]


def _identity_keys(rows: list[Any]) -> list[str]:
    names = ("id", "page_id", "category_id", "node_id", "service_id", "document_id", "branch_id",
             "news_id", "item_id", "reference_id", "system_id", "channel_id", "asset_id", "feed_id",
             "faq_id", "family_id", "url", "source_url")
    return [next((key for key in names if isinstance(row, dict) and row.get(key) not in (None, "")), "") for row in rows]


def _identity_field(collection: str) -> str:
    return {"nodes":"page_id", "pages":"page_id", "categories":"category_id", "services":"service_id",
            "families":"family_id", "items":"item_id", "documents":"document_id", "systems":"system_id",
            "external_references":"reference_id", "unclassified_routes":"reference_id", "channels":"channel_id",
            "contact_assets":"asset_id", "branches":"branch_id", "news":"news_id", "feeds":"feed_id",
            "faqs":"faq_id"}.get(collection, "")


def _sources_valid(payload: dict[str, Any]) -> tuple[bool, str]:
    sources = payload.get("sources")
    if not isinstance(sources, list):
        return False, "sources_not_list"
    for source in sources:
        if not isinstance(source, dict):
            return False, "source_record_not_object"
        url = source.get("url") or source.get("source_url")
        if not url or urlparse(str(url)).scheme != "https":
            return False, "source_url_missing_or_not_https"
        digest = source.get("sha256") or source.get("source_sha256")
        if digest is not None and not re.fullmatch(r"[0-9a-fA-F]{64}", str(digest)):
            return False, "source_sha256_invalid"
        stamp = source.get("observed_at")
        if stamp:
            try:
                seen = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
                if seen.tzinfo is None:
                    return False, "source_observed_at_timezone_missing"
            except ValueError:
                return False, "source_observed_at_invalid"
    return True, "source_records_structurally_valid"


def _criterion(cid: str, op: str, outcome: str, path: str, expected: Any,
               observed: Any, reason: str, gold_required: bool = False) -> dict[str, Any]:
    return {"criterion_id": cid, "operator": op, "status": outcome,
            "field_path": path, "expected": sanitize(expected, "expected"),
            "observed": sanitize(observed, "observed"), "source_ref": None,
            "evidence_grade": "CAPTURED_RESPONSE" if observed is not None else "NO_FIELD_EVIDENCE",
            "failure_reason": reason, "gold_required": gold_required}


def evaluate_structural(tool: dict[str, Any], criteria: list[dict[str, Any]]) -> list[dict[str, Any]]:
    name = str(tool.get("tool") or tool.get("tool_name") or tool.get("name") or "")
    payload, is_error = _payload(tool)
    results = []
    call_started = tool.get("call_started")
    call_succeeded = tool.get("call_succeeded")
    response_present = payload is not None
    freshness = str((payload or {}).get("freshness", "unknown")).lower()
    business_status = str((payload or {}).get("status", "unknown")).lower()
    sources = (payload or {}).get("sources", [])
    source_ok, source_reason = _sources_valid(payload or {}) if payload else (False, "response_payload_missing")
    array_data = _items(payload)
    all_rows = [item for _, rows in array_data for item in rows]
    identity_values, missing_identities, dupe_count = [], 0, 0
    for collection, rows in array_data:
        preferred = _identity_field(collection)
        keys = [preferred if isinstance(row, dict) and row.get(preferred) not in (None, "") else
                next((key for key in ("url", "source_url", "feed_url") if isinstance(row, dict) and row.get(key)), "")
                for row in rows]
        values = [row[key] for row, key in zip(rows, keys) if key and isinstance(row, dict)]
        missing_identities += len(rows) - len(values)
        dupe_count += max(0, len(values) - len(set(str(value) for value in values)))
        identity_values.extend(str(value) for value in values)
    for row in criteria:
        cid, op = row["id"], row["operator"]
        gold_required = bool(row.get("gold_required"))
        if gold_required:
            results.append(_criterion(cid, op, "GOLD_PENDING", row.get("path", ""),
                                      row.get("expected"), None,
                                      "independent criterion-specific Gold is not approved or capture lacks the required scope",
                                      True))
        elif op == "response_envelope":
            ok = response_present and isinstance(tool.get("response", tool.get("result")), dict)
            results.append(_criterion(cid, op, "PASS" if ok else "FAIL", "response.structuredContent",
                                      "object", "object" if ok else None, "" if ok else "response envelope or structured payload missing"))
        elif op == "business_status":
            ok = business_status in BUSINESS
            results.append(_criterion(cid, op, "PASS" if ok else "UNKNOWN", "response.structuredContent.status",
                                      sorted(BUSINESS), business_status, "" if ok else "business status missing/unrecognized"))
        elif op == "freshness_label":
            ok = freshness in FRESHNESS
            results.append(_criterion(cid, op, "PASS" if ok else "UNKNOWN", "response.structuredContent.freshness",
                                      sorted(FRESHNESS), freshness, "" if ok else "freshness label missing/unrecognized"))
        elif op == "transport_exchange":
            if call_started is None or call_succeeded is None:
                outcome, reason = "UNKNOWN", "capture does not include per-call protocol booleans"
            else:
                ok = bool(call_started and call_succeeded and not is_error)
                outcome, reason = ("PASS", "") if ok else ("FAIL", "call not completed or MCP isError=true")
            results.append(_criterion(cid, op, outcome, "call_started/call_succeeded/isError", True,
                                      {"started": call_started, "succeeded": call_succeeded, "isError": is_error}, reason))
        elif op == "source_provenance_shape":
            if freshness == "offline" and not sources:
                outcome, reason = "PASS", "explicit offline response; no live-source claim"
            elif source_ok:
                outcome, reason = "PASS", ""
            else:
                outcome, reason = "UNKNOWN", source_reason
            results.append(_criterion(cid, op, outcome, "response.structuredContent.sources", "HTTPS source records or explicit offline state",
                                      {"count": len(sources) if isinstance(sources, list) else None, "valid": source_ok}, reason))
        elif op == "unique_identity_shape":
            if not all_rows:
                outcome, reason = "UNKNOWN", "no returned collection rows; absence is not evidence of empty source"
            elif missing_identities:
                outcome, reason = "FAIL", f"rows_without_identity={missing_identities}"
            elif dupe_count:
                outcome, reason = "FAIL", f"duplicate_identity_count={dupe_count}"
            else:
                outcome, reason = "PASS", ""
            results.append(_criterion(cid, op, outcome, "response.structuredContent.data[*]", "identifiable unique rows",
                                      {"rows": len(all_rows), "distinct_ids": len(set(identity_values)),
                                       "rows_without_identity": missing_identities, "duplicates": dupe_count}, reason))
        elif op == "business_coverage_consistency":
            coverage = (payload or {}).get("coverage")
            if not isinstance(coverage, dict):
                outcome, reason = "UNKNOWN", "coverage object absent"
            else:
                outcome, reason = "PASS", "coverage claims are recorded; completeness requires independent Gold"
            results.append(_criterion(cid, op, outcome, "response.structuredContent.coverage", "object",
                                      coverage, reason, False))
        elif op == "document_extraction_content":
            data = (payload or {}).get("data", {})
            if name.endswith("read_document"):
                content = data.get("content")
                quality = data.get("extraction_quality")
                if content in (None, "", [], {}) or quality in {"encoding_suspect", "failed", "unavailable"}:
                    outcome, reason = "FAIL", "document returned no usable text or declared suspect extraction quality"
                else:
                    outcome, reason = "PASS", ""
                results.append(_criterion(cid, op, outcome, "response.structuredContent.data.content", "usable extracted text",
                                          {"content_present": content not in (None, "", [], {}), "extraction_quality": quality,
                                           "encoded_glyph_token_count": data.get("encoded_glyph_token_count")}, reason))
            else:
                results.append(_criterion(cid, op, "PASS", "response.structuredContent.data", "not applicable to this tool", "not_applicable", ""))
        elif op == "unsupported_evidence":
            if business_status != "not_supported":
                outcome, reason = "PASS", "tool did not report unsupported"
            else:
                sources_list = sources if isinstance(sources, list) else []
                good_source = any((s.get("url") or s.get("source_url")) and
                                  re.fullmatch(r"[0-9a-fA-F]{64}", str(s.get("sha256") or s.get("source_sha256") or ""))
                                  and s.get("observed_at") for s in sources_list if isinstance(s, dict))
                body_attached = any(isinstance(s, dict) and s.get("body_sha256") and s.get("independent_capture")
                                    for s in sources_list)
                outcome = "NOT_SUPPORTED_EVIDENCED" if good_source and body_attached else "NOT_SUPPORTED_UNVERIFIED"
                reason = "independent source body does not accompany this owner-generated record" if not body_attached else ""
            results.append(_criterion(cid, op, outcome, "response.structuredContent.sources", "independent source and checked scope",
                                      {"source_count": len(sources) if isinstance(sources, list) else None,
                                       "checked_scope": (payload or {}).get("coverage", {}).get("checked_scope")}, reason))
        else:
            results.append(_criterion(cid, op, "UNKNOWN", row.get("path", ""), row.get("expected"), None,
                                      "operator_not_implemented"))
    return results


def validate_packet(capture_path: Path, invocation_path: Path | None,
                    report_path: Path | None, manifest_path: Path | None,
                    zip_path: Path | None) -> dict[str, Any]:
    expected_names = {"result.json": capture_path, "invocations.jsonl": invocation_path, "report.md": report_path}
    canonical_names = {"result.json": "result.json", "invocations.jsonl": "invocations.jsonl", "report.md": "report.md"}
    files = {canonical_names[name]: {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
             for name, path in expected_names.items() if path is not None and path.is_file()}
    external = {}
    if manifest_path and manifest_path.is_file():
        for line in manifest_path.read_text(encoding="utf-8-sig").splitlines():
            match = re.fullmatch(r"([0-9a-fA-F]{64})\s+(.+)", line.strip())
            if match:
                external[Path(match.group(2).replace("\\", "/")).name] = match.group(1).lower()
    comparisons = {name: {"actual": info["sha256"], "manifest": external.get(name),
                          "match": external.get(name) == info["sha256"]}
                   for name, info in files.items()}
    zip_result: dict[str, Any] = {"present": False}
    internal_manifest = {}
    internal_match = None
    if zip_path and zip_path.is_file():
        with zipfile.ZipFile(zip_path) as archive:
            bad = archive.testzip()
            names = archive.namelist()
            if "MANIFEST_SHA256.txt" in names:
                for line in archive.read("MANIFEST_SHA256.txt").decode("utf-8-sig").splitlines():
                    match = re.fullmatch(r"([0-9a-fA-F]{64})\s+(.+)", line.strip())
                    if match:
                        internal_manifest[Path(match.group(2).replace("\\", "/")).name] = match.group(1).lower()
            member_hashes = {Path(name).name: hashlib.sha256(archive.read(name)).hexdigest()
                             for name in names if not name.endswith("/") and Path(name).name != "MANIFEST_SHA256.txt"}
            internal_match = all(internal_manifest.get(name) == digest for name, digest in member_hashes.items())
            external_copy_match = (not manifest_path or not manifest_path.is_file() or
                                   archive.read("MANIFEST_SHA256.txt") == manifest_path.read_bytes())
            zip_result = {"present": True, "crc_ok": bad is None, "bad_member": bad,
                          "members": len(names), "required_payloads_present": all(Path(n).name in member_hashes for n in expected_names),
                          "internal_member_hashes_match": internal_match,
                          "embedded_equals_external_manifest": external_copy_match}
    return {"files": files, "manifest_entries": external, "file_manifest_comparisons": comparisons,
            "all_external_file_hashes_match": bool(files) and all(v["match"] for v in comparisons.values()),
            "zip": zip_result, "all_checks_pass": bool(files) and all(v["match"] for v in comparisons.values())
            and (not zip_result.get("present") or (zip_result.get("crc_ok") and zip_result.get("internal_member_hashes_match")
                                                   and zip_result.get("embedded_equals_external_manifest")))}


CRITERION_STATUSES = (
    "PASS", "FAIL", "UNKNOWN", "GOLD_PENDING", "NOT_SUPPORTED_EVIDENCED",
    "NOT_SUPPORTED_UNVERIFIED", "NOT_APPLICABLE", "BLOCKED", "NOT_RUN",
)
CHECKED_CRITERION_STATUSES = {
    "PASS", "FAIL", "NOT_SUPPORTED_EVIDENCED", "NOT_SUPPORTED_UNVERIFIED",
}


def _criteria_accounting(criteria: list[dict[str, Any]]) -> tuple[dict[str, int], int]:
    counts = Counter(item["status"] for item in criteria)
    buckets = {status: counts[status] for status in CRITERION_STATUSES}
    buckets.update({status: count for status, count in counts.items() if status not in buckets})
    if sum(buckets.values()) != len(criteria):
        raise ValueError("criterion_status_count_mismatch")
    checked = sum(counts[status] for status in CHECKED_CRITERION_STATUSES)
    return buckets, checked


def evaluate(capture_path: Path, gold_path: Path, snapshot_root: Path,
             invocation_path: Path | None = None, report_path: Path | None = None,
             manifest_path: Path | None = None, zip_path: Path | None = None,
             plan_path: Path | None = None) -> dict[str, Any]:
    capture = json.loads(capture_path.read_text(encoding="utf-8-sig"))
    gold_data = json.loads(gold_path.read_text(encoding="utf-8-sig")) if gold_path.is_file() else {"records": []}
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig")) if plan_path and plan_path.is_file() else {}
    gold_by_tool: dict[str, list[dict[str, Any]]] = {}
    for record in gold_data.get("records", []):
        gold_by_tool.setdefault(record.get("tool", ""), []).append(record)
    raw_tools = capture.get("tools") or capture.get("tool_results") or capture.get("calls") or []
    selected_baseline = plan.get("banks", {}).get(capture.get("bank_id"), {})
    plan_by_name = {row["tool_name"]: row for row in selected_baseline.get("tools", [])}
    detail_rows, freshness_counts, business_counts = [], Counter(), Counter()
    ledger: list[dict[str, Any]] = []
    for item in raw_tools:
        name = str(item.get("tool") or item.get("tool_name") or item.get("name") or "")
        payload, is_error = _payload(item)
        business = str((payload or {}).get("status", "unknown")).lower()
        freshness = str((payload or {}).get("freshness", "unknown")).lower()
        business_counts[business if business in BUSINESS else "unknown"] += 1
        freshness_counts[freshness if freshness in FRESHNESS else "unknown"] += 1
        row = plan_by_name.get(name, {})
        executable = row.get("g03_criteria", [])
        if not executable:
            executable = [
                {"id": f"G03-{name}-ENV", "operator": "response_envelope", "gold_required": False},
                {"id": f"G03-{name}-BUS", "operator": "business_status", "gold_required": False},
                {"id": f"G03-{name}-FRESH", "operator": "freshness_label", "gold_required": False},
                {"id": f"G03-{name}-SOURCE", "operator": "source_provenance_shape", "gold_required": False},
                {"id": f"G03-{name}-IDENTITY", "operator": "unique_identity_shape", "gold_required": False},
                {"id": f"G03-{name}-COVERAGE", "operator": "business_coverage_consistency", "gold_required": False},
                {"id": f"G03-{name}-GOLD", "operator": "independent_reference_comparison", "gold_required": True},
            ]
        criteria = evaluate_structural(item, executable)
        records = gold_by_tool.get(name, [])
        gold_states = [evaluate_gold_record(rec, snapshot_root, capture.get("official_domains", [])) for rec in records]
        gold_ready = any(state == "READY" for state, _ in gold_states)
        response = item.get("response", item.get("result"))
        old_assertions = item.get("assertions", [])
        observed_ids = [r for key, values in _items(payload) for r in values]
        if response is not None and records:
            normalized = response if isinstance(response, dict) else {}
            if "structuredContent" not in normalized and payload:
                normalized = {"structuredContent": payload, "content": [], "isError": is_error}
            ready_assertions = [dict(record["expected"], id=record["criterion_id"])
                                for record, (state, _) in zip(records, gold_states) if state == "READY"]
            if ready_assertions:
                evaluated = evaluate_assertions(normalized, ready_assertions)
                for result in evaluated:
                    criteria.append(_criterion(result["id"], result["op"], "PASS" if result["passed"] else "FAIL",
                                               result["path"], result.get("expected"), result.get("observed"),
                                               result.get("error") or ("Gold assertion mismatch" if not result["passed"] else ""), True))
        criterion_status_counts, criteria_checked = _criteria_accounting(criteria)
        criterion_counts = Counter(c["status"] for c in criteria)
        protocol_call = item.get("call_succeeded")
        protocol = "UNKNOWN" if protocol_call is None else ("PASS" if protocol_call and not is_error else "FAIL")
        if business == "not_supported":
            semantic_status = "NOT_SUPPORTED_UNVERIFIED"
        elif name.endswith("read_document") and payload and ((payload.get("data") or {}).get("content") is None):
            semantic_status = "PARTIAL"
        elif any(c["status"] == "FAIL" and c["gold_required"] for c in criteria):
            semantic_status = "FAIL"
        elif gold_ready and all(c["status"] in {"PASS", "NOT_SUPPORTED_EVIDENCED"} for c in criteria if c["gold_required"]):
            semantic_status = "PASS"
        else:
            semantic_status = "GOLD_PENDING"
        sources = (payload or {}).get("sources", [])
        source_body = any(isinstance(s, dict) and s.get("body_sha256") and s.get("independent_capture") for s in sources)
        evidence_grade = "INDEPENDENT_SOURCE_BODY" if source_body else (
            "REPORTED_SOURCE_METADATA_ONLY" if sources else "NO_SOURCE_RECORD")
        detail = {"tool": name, "transport_axis": protocol,
                  "business_axis": business.upper(), "evidence_axis": {
                      "freshness_reported": freshness, "freshness_independently_proven": False,
                      "source_records": len(sources) if isinstance(sources, list) else None,
                      "evidence_grade": evidence_grade,
                      "source_body_available_in_capture": source_body},
                  "semantic_coverage_axis": semantic_status,
                  "required_criteria": len(criteria),
                  "criteria_checked": criteria_checked,
                  "criteria_passed": criterion_counts["PASS"], "criteria_failed": criterion_counts["FAIL"],
                  "criteria_unknown": criterion_counts["UNKNOWN"], "criteria_pending": criterion_counts["GOLD_PENDING"],
                  "criteria_not_supported_evidenced": criterion_counts["NOT_SUPPORTED_EVIDENCED"],
                  "criteria_not_supported_unverified": criterion_counts["NOT_SUPPORTED_UNVERIFIED"],
                  "criteria_status_counts": criterion_status_counts,
                  "criteria": criteria, "capture_assertion_rows": len(old_assertions),
                  "response_sha256": None, "raw_response_available": response is not None,
                  "semantic_status": semantic_status}
        if response is not None:
            detail["response_sha256"] = hashlib.sha256(json.dumps(response, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        detail_rows.append(detail)
        for c in criteria:
            ledger.append({"run_id": capture.get("run_id"), "profile": capture.get("profile_name"),
                           "runner_schema": "acceptance-replay-v2", "criterion_id": c["criterion_id"],
                           "status": c["status"],
                           "tool": name, "field_path": c["field_path"], "expected": c["expected"],
                           "observed": c["observed"], "source_ref": c["source_ref"],
                           "evidence_grade": c["evidence_grade"], "reason": c["failure_reason"],
                           "captured_at": capture.get("started_at_utc"), "gold_version": gold_data.get("schema_version", 1),
                           "response_sha256": detail["response_sha256"]})
    invocations = []
    if invocation_path and invocation_path.is_file():
        invocations = [json.loads(line) for line in invocation_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    call_lookup = Counter(row.get("tool") for row in invocations)
    invocation_by_tool = {row.get("tool"): row for row in invocations}
    response_hash_matches = []
    for detail in detail_rows:
        inv = invocation_by_tool.get(detail["tool"])
        response_hash_matches.append(bool(inv and inv.get("response_sha256") == detail.get("response_sha256")))
    expected_count = capture.get("expected_tool_count")
    aggregate_status_counts = Counter()
    for detail in detail_rows:
        aggregate_status_counts.update(detail["criteria_status_counts"])
    required_criteria = sum(d["required_criteria"] for d in detail_rows)
    if sum(aggregate_status_counts.values()) != required_criteria:
        raise ValueError("aggregate_criterion_status_count_mismatch")
    summary = {"tools_in_capture": len(raw_tools), "expected_tools": expected_count,
               "calls_started_in_capture": sum(bool(t.get("call_started")) for t in raw_tools),
               "responses_succeeded_in_capture": sum(bool(t.get("call_succeeded")) for t in raw_tools),
               "protocol_errors": sum(bool(_payload(t)[1]) for t in raw_tools),
               "business_status_counts": dict(business_counts), "freshness_reported_counts": dict(freshness_counts),
               "semantic_status_counts": dict(Counter(d["semantic_coverage_axis"] for d in detail_rows)),
               "required_criteria": required_criteria,
               "criteria_checked": sum(d["criteria_checked"] for d in detail_rows),
               "criteria_passed": sum(d["criteria_passed"] for d in detail_rows),
               "criteria_failed": sum(d["criteria_failed"] for d in detail_rows),
               "criteria_unknown": sum(d["criteria_unknown"] for d in detail_rows),
               "criteria_pending": sum(d["criteria_pending"] for d in detail_rows),
               "criteria_not_supported_evidenced": sum(d["criteria_not_supported_evidenced"] for d in detail_rows),
               "criteria_not_supported_unverified": sum(d["criteria_not_supported_unverified"] for d in detail_rows),
               "criteria_status_counts": dict(aggregate_status_counts),
               "criteria_accounting_reconciled": sum(aggregate_status_counts.values()) == required_criteria,
               "invocation_rows": len(invocations), "invocation_tool_counts": dict(call_lookup),
               "invocation_result_links_valid": (len(invocations) == len(raw_tools) and all(response_hash_matches)),
               "invocation_result_links_checked": len(response_hash_matches),
               "legacy_transport_ok_field": capture.get("summary", {}).get("transport_ok"),
               "legacy_transport_ok_differs_from_protocol_responses": (capture.get("summary", {}).get("transport_ok") is not None and
                 capture.get("summary", {}).get("transport_ok") != sum(bool(t.get("call_succeeded")) for t in raw_tools)),
               "legacy_summary_reconciled": (len(raw_tools) == expected_count and
                 sum(bool(t.get("call_started")) for t in raw_tools) == capture.get("summary", {}).get("calls_started") and
                 sum(bool(t.get("call_succeeded")) for t in raw_tools) == capture.get("summary", {}).get("responses_succeeded"))}
    packet = validate_packet(capture_path, invocation_path, report_path, manifest_path, zip_path)
    historical_assertions = [assertion for scenario in capture.get("content_scenarios", []) + capture.get("scenarios", [])
                             for assertion in scenario.get("content_assertions", [])]
    historical_counts = {"passed": sum(bool(item.get("passed")) for item in historical_assertions),
                         "total": len(historical_assertions)}
    return {"schema_version": 2, "evaluator_version": "g03-offline-2.1.0", "run_id": capture.get("run_id"),
            "mode": "OFFLINE_REPLAY_NO_SERVER_NO_NETWORK", "capture_sha256": hashlib.sha256(capture_path.read_bytes()).hexdigest(),
            "network_requests": 0, "server_started": False,
            "capture_schema_version": capture.get("schema_version"), "packet_integrity": packet,
            "axes": ["transport", "business_status", "evidence_validity_freshness_source", "semantic_correctness_coverage"],
            "summary": summary, "tools": detail_rows, "criterion_ledger": ledger,
            "historical_content_assertions": historical_counts,
            "replayability": "OFFLINE_ONLY; per-call payloads are replayed when present; scenario summary claims without payload remain historical claims",
            "replay_limitations": ["Owner capture contains response payloads but no independent raw source bodies.",
                                   "MCP-reported live freshness and source metadata are not independently validated by this replay.",
                                   "Semantic comparisons dependent on approved independent Gold remain GOLD_PENDING."]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--gold", type=Path, default=Path("__missing_gold_dataset__.json"))
    parser.add_argument("--snapshot-root", type=Path, default=Path("."))
    parser.add_argument("--invocations", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--evidence-zip", type=Path)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.capture, args.gold, args.snapshot_root, args.invocations,
                      args.report, args.manifest, args.evidence_zip, args.plan)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "network_requests": 0,
                      "tools": result["summary"]["tools_in_capture"],
                      "required_criteria": result["summary"]["required_criteria"],
                      "semantic_status_counts": result["summary"]["semantic_status_counts"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
