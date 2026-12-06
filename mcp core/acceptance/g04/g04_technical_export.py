"""Faithful, bank-agnostic export of G04 capture or workflow evidence.

This module transports and validates technical evidence only. It does not
evaluate bank meaning and never consults acceptance fixtures or an oracle.
"""
from __future__ import annotations

import argparse
import collections
import copy
import hashlib
import io
import json
import os
import re
import stat
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


LEGACY_FIELDS = {
    "questions", "diagnostics", "assessments", "question_facts",
    "semantic_scores", "semantic_acceptance",
}
REQUIRED_MEMBERS = {"plan.json", "questions.json", "contract.json", "result.json", "invocations.jsonl", "MANIFEST_SHA256.txt"}
MAX_MEMBER_BYTES = 32 * 1024 * 1024
MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
ROOT_FIELDS = {
    "schema_version", "bank", "run_id", "mode", "origin", "plan", "questions",
    "contract", "run_metadata", "calls", "legacy_excluded_fields",
    "technical_validation", "semantic_review",
}


class TechnicalExportError(ValueError):
    """Invalid or incomplete evidence that cannot be safely handed off."""


def canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise TechnicalExportError("payload_not_strict_json:" + str(exc)) from exc


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise TechnicalExportError("duplicate_json_key:" + key)
        result[key] = value
    return result


def strict_json(data: bytes, *, label: str) -> Any:
    try:
        return json.loads(
            data.decode("utf-8-sig"), object_pairs_hook=_unique_pairs,
            parse_constant=lambda value: (_ for _ in ()).throw(TechnicalExportError("nonfinite_json_number:" + value)),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TechnicalExportError("invalid_json:" + label + ":" + str(exc)) from exc


def _safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return bool(name) and not path.is_absolute() and ".." not in path.parts and "\\" not in name and not name.startswith("/")


def _read_manifest(data: bytes, members: set[str]) -> dict[str, str]:
    try:
        lines = data.decode("utf-8-sig").splitlines()
    except UnicodeDecodeError as exc:
        raise TechnicalExportError("manifest_not_utf8") from exc
    manifest: dict[str, str] = {}
    for line in lines:
        match = re.fullmatch(r"([0-9a-fA-F]{64})  (.+)", line)
        if not match:
            raise TechnicalExportError("manifest_line_invalid")
        digest, name = match.groups()
        if name in manifest:
            raise TechnicalExportError("manifest_duplicate_member:" + name)
        if name not in members or not _safe_member(name):
            raise TechnicalExportError("manifest_unexpected_member:" + name)
        manifest[name] = digest.lower()
    if set(manifest) != members - {"MANIFEST_SHA256.txt"}:
        raise TechnicalExportError("manifest_coverage_mismatch")
    return manifest


def _extract_rows(result: dict[str, Any]) -> list[dict[str, Any]]:
    top = result.get("calls")
    workflow = result.get("workflow")
    nested = workflow.get("results") if isinstance(workflow, dict) else None
    if top is not None and nested is not None and canonical(top) != canonical(nested):
        raise TechnicalExportError("result_calls_envelopes_disagree")
    rows = top if top is not None else nested
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise TechnicalExportError("call_inventory_missing_or_invalid")
    return rows


def _jsonl_rows(data: bytes) -> list[Any]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise TechnicalExportError("invocations_jsonl_not_utf8") from exc
    rows = []
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        row = strict_json(line.encode("utf-8"), label=f"invocations.jsonl:{line_number}")
        rows.append(row)
    return rows


def load_capture(path: Path) -> dict[str, Any]:
    """Validate and load an archive without extracting it to disk."""
    try:
        if path.stat().st_size > MAX_ARCHIVE_BYTES:
            raise TechnicalExportError("capture_archive_oversize")
        archive_bytes = path.read_bytes()
    except OSError as exc:
        raise TechnicalExportError("capture_read_failed:" + str(exc)) from exc
    if len(archive_bytes) > MAX_ARCHIVE_BYTES:
        raise TechnicalExportError("capture_archive_oversize")
    archive_sha = sha256(archive_bytes)
    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            infos = archive.infolist()
            names = [entry.filename for entry in infos]
            if len(names) != len(set(names)):
                raise TechnicalExportError("capture_duplicate_member")
            if not REQUIRED_MEMBERS <= set(names):
                raise TechnicalExportError("capture_required_members_missing")
            if any(not _safe_member(name) for name in names):
                raise TechnicalExportError("capture_unsafe_member_path")
            total = 0
            for entry in infos:
                if entry.file_size > MAX_MEMBER_BYTES:
                    raise TechnicalExportError("capture_member_oversize:" + entry.filename)
                total += entry.file_size
                if total > MAX_ARCHIVE_BYTES:
                    raise TechnicalExportError("capture_uncompressed_size_limit")
                mode = entry.external_attr >> 16
                if stat.S_ISLNK(mode):
                    raise TechnicalExportError("capture_symlink_member:" + entry.filename)
            bad = archive.testzip()
            if bad is not None:
                raise TechnicalExportError("capture_crc_failure:" + bad)
            raw_members = {name: archive.read(name) for name in names}
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise TechnicalExportError("capture_archive_invalid:" + str(exc)) from exc

    manifest = _read_manifest(raw_members["MANIFEST_SHA256.txt"], set(names))
    for name, digest in manifest.items():
        if sha256(raw_members[name]) != digest:
            raise TechnicalExportError("capture_member_hash_mismatch:" + name)
    plan = strict_json(raw_members["plan.json"], label="plan.json")
    questions = strict_json(raw_members["questions.json"], label="questions.json")
    contract = strict_json(raw_members["contract.json"], label="contract.json")
    result = strict_json(raw_members["result.json"], label="result.json")
    if not all(isinstance(item, dict) for item in (plan, questions, contract, result)):
        raise TechnicalExportError("capture_root_object_invalid")
    calls = _extract_rows(result)
    jsonl = _jsonl_rows(raw_members["invocations.jsonl"])
    if canonical(calls) != canonical(jsonl):
        raise TechnicalExportError("capture_jsonl_result_mismatch")
    if isinstance(result.get("workflow"), dict):
        workflow = copy.deepcopy(result["workflow"])
        workflow.pop("results", None)
        result = copy.deepcopy(result)
        result["workflow"] = workflow
    return {
        "bank": None,
        "run_id": result.get("run_id"),
        "mode": result.get("mode"),
        "origin": {"kind": "CAPTURE_REPLAY", "archive_sha256": archive_sha, "manifest": manifest},
        "plan": plan,
        "questions": questions,
        "contract": contract,
        "run_metadata": {key: value for key, value in result.items() if key not in LEGACY_FIELDS | {"calls"}},
        "calls": calls,
        "legacy_excluded_fields": sorted(key for key in result if key in LEGACY_FIELDS),
        "_archive_sha256": archive_sha,
        "_manifest": manifest,
        "_plan_bytes": raw_members["plan.json"],
        "_questions_bytes": raw_members["questions.json"],
        "_contract_bytes": raw_members["contract.json"],
        "_result": result,
        "_jsonl": jsonl,
        "_is_capture": True,
    }


def _payload_pair(row: dict[str, Any], value_key: str, hash_key: str, size_key: str, *, capture: bool) -> None:
    present = value_key in row and row[value_key] is not None
    if not present:
        if capture:
            raise TechnicalExportError("capture_payload_missing:" + str(row.get("plan_call_id", row.get("call_id"))) + ":" + value_key)
        if row.get(hash_key) is not None or row.get(size_key) is not None:
            oversize = row.get("status") == "RESPONSE_OVERSIZE" and "oversize" in str(row.get("reason", "")).casefold()
            explicit_empty = row.get(hash_key) is None and row.get(size_key) == 0
            if not explicit_empty and (not oversize or not isinstance(row.get(hash_key), str) or not re.fullmatch(r"[0-9a-f]{64}", row[hash_key]) or not isinstance(row.get(size_key), int) or row[size_key] <= 0):
                raise TechnicalExportError("missing_payload_has_unexplained_integrity_metadata:" + value_key)
        return
    data = canonical(row[value_key])
    if row.get(hash_key) != sha256(data):
        raise TechnicalExportError("payload_hash_mismatch:" + value_key + ":" + str(row.get("call_id")))
    if row.get(size_key) != len(data):
        raise TechnicalExportError("payload_size_mismatch:" + value_key + ":" + str(row.get("call_id")))


def _validate_linkage(plan: dict[str, Any], questions: dict[str, Any], calls: list[dict[str, Any]], *, capture: bool) -> None:
    plan_calls = plan.get("calls")
    question_rows = questions.get("questions")
    if not isinstance(plan_calls, list) or not isinstance(question_rows, list):
        raise TechnicalExportError("plan_or_question_inventory_invalid")
    if len(plan_calls) != len(calls):
        raise TechnicalExportError("plan_call_inventory_count_mismatch")
    plan_ids = [row.get("call_id") for row in plan_calls]
    record_ids = [row.get("plan_call_id", row.get("call_id")) for row in calls]
    if any(not isinstance(value, str) or not value for value in plan_ids) or len(set(plan_ids)) != len(plan_ids):
        raise TechnicalExportError("plan_call_ids_invalid_or_duplicate")
    if record_ids != plan_ids or len(set(record_ids)) != len(record_ids):
        raise TechnicalExportError("plan_call_id_linkage_or_order_mismatch")
    record_call_ids = [row.get("call_id") for row in calls]
    if any(not isinstance(value, str) or not value for value in record_call_ids) or len(set(record_call_ids)) != len(record_call_ids):
        raise TechnicalExportError("invocation_call_ids_invalid_or_duplicate")
    question_ids = [row.get("id") for row in question_rows]
    if len(set(question_ids)) != len(question_ids) or any(not isinstance(qid, str) for qid in question_ids):
        raise TechnicalExportError("question_ids_invalid_or_duplicate")
    question_set = set(question_ids)
    reverse: dict[str, set[str]] = {qid: set() for qid in question_set}
    for plan_row, row in zip(plan_calls, calls):
        for field in ("tool", "group", "call_kind", "question_ids"):
            left = plan_row.get(field, "required" if field == "call_kind" else None)
            right = row.get(field, "required" if field == "call_kind" else None)
            if field == "question_ids":
                if not isinstance(left, list) or not isinstance(right, list) or left != right:
                    raise TechnicalExportError("call_question_mapping_mismatch:" + str(plan_row.get("call_id")))
            elif left != right:
                raise TechnicalExportError("plan_record_linkage_mismatch:" + field + ":" + str(plan_row.get("call_id")))
        refs = row.get("question_ids", [])
        if not set(refs) <= question_set:
            raise TechnicalExportError("call_references_unknown_question:" + str(row.get("call_id")))
        for qid in refs:
            reverse[qid].add(row.get("plan_call_id", row.get("call_id")))
        if type(row.get("attempted")) is not bool:
            raise TechnicalExportError("attempted_not_boolean:" + str(row.get("call_id")))
        if row["attempted"] is False and (row.get("status") not in {"NOT_RUN", "DEPENDENCY_BLOCKED", "EXECUTION_ERROR"} or not row.get("reason")):
            raise TechnicalExportError("unattempted_call_without_explicit_reason:" + str(row.get("call_id")))
        if row["attempted"] is True and not isinstance(row.get("arguments"), dict):
            raise TechnicalExportError("attempted_call_arguments_missing_or_invalid:" + str(row.get("call_id")))
        require_payload = capture and row["attempted"]
        _payload_pair(row, "raw_response", "response_sha256", "response_bytes", capture=require_payload)
        _payload_pair(row, "structured", "structured_sha256", "structured_bytes", capture=require_payload)
    for index, plan_row in enumerate(plan_calls):
        prior = set(plan_ids[:index])

        def visit(value: Any) -> None:
            if isinstance(value, dict):
                for operator in ("$select", "$value"):
                    if operator in value:
                        spec = value[operator]
                        if not isinstance(spec, dict) or spec.get("from_call_id") not in prior:
                            raise TechnicalExportError("plan_dependency_not_prior:" + str(plan_row.get("call_id")))
                        if not isinstance(spec.get("path"), str) or not spec["path"]:
                            raise TechnicalExportError("plan_dependency_path_invalid:" + str(plan_row.get("call_id")))
                for child in value.values():
                    visit(child)
            elif isinstance(value, list):
                for child in value:
                    visit(child)

        visit(plan_row.get("arguments", {}))
        for trace in calls[index].get("selector_trace", []) if isinstance(calls[index].get("selector_trace", []), list) else []:
            source_id = trace.get("source_call_id") if isinstance(trace, dict) else None
            if source_id is not None and source_id not in prior:
                raise TechnicalExportError("selector_trace_source_not_prior:" + str(plan_row.get("call_id")))
    mapping = plan.get("question_to_call_ids")
    if not isinstance(mapping, dict) or set(mapping) != question_set:
        raise TechnicalExportError("question_to_call_map_invalid")
    for qid, refs in mapping.items():
        if not isinstance(refs, list) or len(refs) != len(set(refs)) or set(refs) != reverse[qid]:
            raise TechnicalExportError("question_to_call_map_not_bidirectional:" + qid)


def _status_counts(calls: list[dict[str, Any]], *, capture: bool) -> dict[str, int]:
    counts: collections.Counter[str] = collections.Counter()
    for row in calls:
        business = row.get("business_status")
        if business is not None:
            counts[str(business)] += 1
        elif capture:
            counts["NOT_RUN"] += 1
        elif row.get("attempted") is False:
            status = row.get("status")
            counts[str(status if status in {"NOT_RUN", "DEPENDENCY_BLOCKED", "EXECUTION_ERROR"} else "NOT_RUN")] += 1
        else:
            counts[str(row.get("status") or "UNKNOWN_STATUS")] += 1
    return dict(sorted(counts.items()))


def _technical_validation(source: dict[str, Any], bank: str) -> dict[str, Any]:
    capture = source["_is_capture"]
    calls = source["calls"]
    plan = source["plan"]
    questions = source["questions"]
    errors: list[str] = []
    try:
        _validate_linkage(plan, questions, calls, capture=capture)
    except TechnicalExportError as exc:
        errors.append(str(exc))
    attempted = sum(row.get("attempted") is True for row in calls)
    if capture:
        capture_integrity = "VERIFIED" if source.get("_archive_sha256") and source.get("_manifest") else "FAILED"
        record_integrity = "VERIFIED" if not errors else "FAILED"
        jsonl_consistency = "VERIFIED" if canonical(calls) == canonical(source.get("_jsonl")) else "FAILED"
    else:
        capture_integrity = "NOT_APPLICABLE"
        record_integrity = "VERIFIED" if not errors else "FAILED"
        jsonl_consistency = "VERIFIED" if canonical(calls) == canonical(source.get("_jsonl")) else "NOT_VERIFIED"
    plan_linkage = "VERIFIED" if not errors else "FAILED"
    inventory = plan.get("calls")
    if not isinstance(inventory, list) or len(inventory) != len(calls):
        if "plan_call_inventory_count_mismatch" not in errors:
            errors.append("plan_call_inventory_count_mismatch")
        plan_linkage = "FAILED"
    if capture and (capture_integrity != "VERIFIED" or jsonl_consistency != "VERIFIED"):
        errors.append("capture_integrity_or_jsonl_consistency_not_verified")
    if capture:
        status = "PASS" if not errors else "FAIL"
    else:
        status = "PASS" if not errors and jsonl_consistency == "VERIFIED" else "FAIL"
    return {
        "status": status,
        "capture_integrity": capture_integrity,
        "record_integrity": record_integrity,
        "jsonl_consistency": jsonl_consistency,
        "plan_linkage": plan_linkage,
        "record_count": len(calls),
        "attempted_count": attempted,
        "not_attempted_count": len(calls) - attempted,
        "business_status_counts": _status_counts(calls, capture=capture),
        "source_bytes_verification": "NOT_VERIFIED",
        "bank_content_accuracy": "NOT_ASSESSED",
        "external_egress_verification": "NOT_VERIFIED_BY_EXPORTER",
        "errors": errors,
    }


def _make_payload(source: dict[str, Any], bank: str) -> dict[str, Any]:
    if not isinstance(bank, str) or not bank.strip() or any(ord(char) < 32 for char in bank):
        raise TechnicalExportError("bank_identifier_invalid")
    bank = bank.strip()
    if not isinstance(source.get("run_id"), str) or not source["run_id"]:
        raise TechnicalExportError("run_id_missing")
    if not isinstance(source.get("mode"), str) or not source["mode"]:
        raise TechnicalExportError("mode_missing")
    _validate_linkage(source["plan"], source["questions"], source["calls"], capture=source["_is_capture"])
    result = {
        "schema_version": "1.0.0",
        "bank": bank,
        "run_id": source["run_id"],
        "mode": source["mode"],
        "origin": source["origin"],
        "plan": source["plan"],
        "questions": source["questions"],
        "contract": source["contract"],
        "run_metadata": source["run_metadata"],
        "calls": source["calls"],
        "legacy_excluded_fields": source["legacy_excluded_fields"],
        "technical_validation": _technical_validation(source, bank),
        "semantic_review": {"status": "NOT_PERFORMED", "answer": None, "score": None, "bank_gold": "GOLD_PENDING"},
    }
    if set(result) != ROOT_FIELDS:
        raise TechnicalExportError("output_root_contract_invalid")
    if result["technical_validation"]["status"] != "PASS":
        raise TechnicalExportError("technical_validation_failed:" + ";".join(result["technical_validation"]["errors"]))
    canonical(result)
    return result


def build_capture_payload(path: Path, bank: str) -> dict[str, Any]:
    source = load_capture(path)
    source["bank"] = bank
    return _make_payload(source, bank)


def build_workflow_payload(*, bank: str, run_id: str, mode: str, plan: dict[str, Any],
                           questions: dict[str, Any], contract: dict[str, Any],
                           run_metadata: dict[str, Any], calls: list[dict[str, Any]],
                           invocations_jsonl: bytes) -> dict[str, Any]:
    jsonl = _jsonl_rows(invocations_jsonl)
    if canonical(calls) != canonical(jsonl):
        raise TechnicalExportError("new_workflow_jsonl_snapshot_mismatch")
    source = {
        "bank": bank, "run_id": run_id, "mode": mode,
        "origin": {"kind": "NEW_WORKFLOW", "archive_sha256": None, "manifest": {}},
        "plan": copy.deepcopy(plan), "questions": copy.deepcopy(questions),
        "contract": copy.deepcopy(contract),
        "run_metadata": {key: value for key, value in copy.deepcopy(run_metadata).items() if key not in LEGACY_FIELDS | {"calls"}},
        "calls": copy.deepcopy(calls),
        "legacy_excluded_fields": sorted(key for key in run_metadata if key in LEGACY_FIELDS),
        "_archive_sha256": None, "_manifest": {}, "_jsonl": jsonl, "_is_capture": False,
    }
    return _make_payload(source, bank)


def write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise TechnicalExportError("output_already_exists:" + str(path))
    fd, temp_name = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)
    temp = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, path)
    except FileExistsError as exc:
        raise TechnicalExportError("output_already_exists:" + str(path)) from exc
    except OSError as exc:
        raise TechnicalExportError("atomic_output_write_failed:" + str(exc)) from exc
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def write_json_atomic(path: Path, value: Any) -> None:
    data = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8") + b"\n"
    write_bytes_atomic(path, data)


def _write_failure(target: Path, exc: BaseException) -> None:
    failure = target.with_name(target.name + ".failure.json")
    try:
        write_json_atomic(failure, {"status": "FAIL", "error_type": type(exc).__name__, "error": str(exc)})
    except Exception:
        return


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", required=True, type=Path)
    parser.add_argument("--bank", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        payload = build_capture_payload(args.capture, args.bank)
        write_json_atomic(args.output, payload)
        print(json.dumps({"status": "PASS", "bank": payload["bank"], "run_id": payload["run_id"], "records": len(payload["calls"]), "output": str(args.output.resolve())}, ensure_ascii=True))
        return 0
    except Exception as exc:
        _write_failure(args.output, exc)
        print(json.dumps({"status": "FAIL", "error_type": type(exc).__name__, "error": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
