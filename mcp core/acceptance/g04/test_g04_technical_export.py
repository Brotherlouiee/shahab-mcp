"""Production-boundary tests for the G04 technical-only handoff."""
from __future__ import annotations

import asyncio
import contextlib
import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
import warnings
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

G04 = Path(__file__).resolve().parent
ACCEPTANCE = G04.parent
REPO = ACCEPTANCE.parents[1]
sys.path.insert(0, str(G04))
sys.path.insert(0, str(ACCEPTANCE))

import g04_runner
import g04_r3_replay
from g04_technical_export import (
    TechnicalExportError, build_capture_payload, build_workflow_payload,
    canonical, load_capture, main, sha256, write_json_atomic,
)


def _record(call_id: str, *, attempted: bool, call_kind: str = "required", status: str | None = None) -> dict:
    base = {
        "call_id": "synthetic-run:" + call_id,
        "plan_call_id": call_id,
        "tool": "unknown_tool",
        "group": "unclassified",
        "question_ids": ["QX"],
        "call_kind": call_kind,
        "attempted": attempted,
    }
    if attempted:
        raw = {"content": [{"type": "text", "text": "فارسی‌نمونه\n"}], "isError": False}
        structured = {"status": "partial", "data": {"none": None, "false": False, "zero": 0, "nested": ["x", "x"]}}
        base.update({
            "status": status or "RESPONSE_RECEIVED",
            "transport_status": status or "RESPONSE_RECEIVED",
            "business_status": "partial",
            "arguments": {"q": "نیم‌فاصله", "nullable": None, "flag": False, "number": 0},
            "raw_response": raw,
            "structured": structured,
            "response_sha256": sha256(canonical(raw)),
            "response_bytes": len(canonical(raw)),
            "structured_sha256": sha256(canonical(structured)),
            "structured_bytes": len(canonical(structured)),
        })
    else:
        base.update({"status": "NOT_RUN", "reason": "conditional token absent"})
    return base


def _capture(tmp: Path, *, bad: str | None = None, envelope: str = "calls") -> Path:
    plan = {
        "calls": [
            {"call_id": "first", "tool": "unknown_tool", "group": "unclassified", "call_kind": "required", "question_ids": ["QX"], "arguments": {}},
            {"call_id": "second", "tool": "unknown_tool", "group": "unclassified", "call_kind": "conditional", "question_ids": ["QX"], "arguments": {}},
        ],
        "question_to_call_ids": {"QX": ["first", "second"]},
    }
    questions = {"questions": [{"id": "QX", "text": "سؤال نمونه"}]}
    contract = {"tools": [{"name": "bank_unknown_tool", "inputSchema": {"type": "object"}}]}
    rows = [_record("first", attempted=True), _record("second", attempted=False, call_kind="conditional")]
    if bad == "wrong_plan_call_id":
        rows[0]["plan_call_id"] = "wrong"
    elif bad == "duplicate_call_id":
        rows[1]["plan_call_id"] = "first"
    elif bad == "missing_arguments":
        rows[0].pop("arguments")
    elif bad == "bad_response_hash":
        rows[0]["response_sha256"] = "0" * 64
    elif bad == "bad_response_size":
        rows[0]["response_bytes"] += 1
    elif bad == "missing_record":
        rows.pop()
    result = {"run_id": "synthetic-run", "mode": "replay", "calls": rows,
              "semantic_acceptance": "GOLD_PENDING", "semantic_scores": None, "questions": [{"id": "old"}],
              "extra": {"unknown": [None, False, 0, "  exact whitespace  "]}}
    if bad == "duplicate_json_key":
        result_bytes = b'{"run_id":"synthetic-run","run_id":"other","mode":"replay","calls":[]}'
    elif bad == "nonfinite":
        result_bytes = b'{"run_id":"synthetic-run","mode":"replay","calls":[],"value":NaN}'
    else:
        result_bytes = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if bad == "missing_required_member":
        contract_file = False
    else:
        contract_file = True
    if bad == "jsonl_mismatch":
        rows_jsonl = [rows[1], rows[0]]
    else:
        rows_jsonl = rows
    contents = {
        "plan.json": json.dumps(plan, ensure_ascii=False).encode(),
        "questions.json": json.dumps(questions, ensure_ascii=False).encode(),
        "result.json": result_bytes,
        "invocations.jsonl": ("\n".join(json.dumps(row, ensure_ascii=False) for row in rows_jsonl) + "\n").encode(),
        "report.md": b"local test only",
    }
    if contract_file:
        contents["contract.json"] = json.dumps(contract, ensure_ascii=False).encode()
    if bad == "member_hash":
        contents["contract.json"] += b" "
    manifest_lines = []
    for name, value in contents.items():
        digest = hashlib.sha256(value).hexdigest()
        if bad == "manifest_hash" and name == "contract.json":
            digest = "0" * 64
        elif bad == "member_hash" and name == "contract.json":
            digest = hashlib.sha256(value[:-1]).hexdigest()
        manifest_lines.append(f"{digest}  {name}\n")
    if bad == "manifest_missing":
        manifest_lines.pop()
    if bad == "manifest_duplicate":
        manifest_lines.append(manifest_lines[0])
    manifest = "".join(manifest_lines).encode()
    path = tmp / f"{bad or envelope}.zip"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(path, "w") as archive:
            for name, value in contents.items():
                archive.writestr("../escape" if bad == "traversal" and name == "report.md" else name, value)
            archive.writestr("MANIFEST_SHA256.txt", manifest)
            if bad == "duplicate_member":
                archive.writestr("plan.json", contents["plan.json"])
    if bad == "crc":
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo("result.json")
            with path.open("r+b") as stream:
                stream.seek(info.header_offset + 26)
                name_length = int.from_bytes(stream.read(2), "little")
                extra_length = int.from_bytes(stream.read(2), "little")
                stream.seek(info.header_offset + 30 + name_length + extra_length)
                byte = stream.read(1)
                stream.seek(-1, 1)
                stream.write(bytes([byte[0] ^ 1]))
    return path


def _new_plan() -> tuple[dict, dict, list[dict]]:
    plan = {
        "calls": [
            {"call_id": "ok", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "arguments": {}},
            {"call_id": "sdk", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "arguments": {}},
            {"call_id": "timeout", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "arguments": {}},
            {"call_id": "dependency", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "arguments": {}},
            {"call_id": "execution", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "arguments": {}},
            {"call_id": "conditional", "tool": "mystery", "group": "g", "call_kind": "conditional", "question_ids": ["QX"], "arguments": {}},
        ],
        "question_to_call_ids": {"QX": ["ok", "sdk", "timeout", "dependency", "execution", "conditional"]},
    }
    questions = {"questions": [{"id": "QX", "text": "سؤال"}]}
    ok = _record("ok", attempted=True)
    ok["tool"] = "mystery"
    ok["group"] = "g"
    sdk = {"call_id": "new:sdk", "plan_call_id": "sdk", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "attempted": True, "status": "SDK_ERROR", "transport_status": "SDK_ERROR", "reason": "synthetic SDK failure", "raw_response": None, "response_sha256": None, "response_bytes": 0, "structured": None, "structured_sha256": None, "structured_bytes": 0, "arguments": {}}
    sdk["call_id"] = "new:sdk"
    timeout = {"call_id": "new:timeout", "plan_call_id": "timeout", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "attempted": True, "status": "TIMEOUT", "transport_status": "TIMEOUT", "reason": "synthetic timeout", "raw_response": None, "response_sha256": None, "response_bytes": 0, "structured": None, "structured_sha256": None, "structured_bytes": 0, "arguments": {}}
    dependency = {"call_id": "new:dependency", "plan_call_id": "dependency", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "attempted": False, "status": "DEPENDENCY_BLOCKED", "reason": "synthetic selector unavailable"}
    execution = {"call_id": "new:execution", "plan_call_id": "execution", "tool": "mystery", "group": "g", "call_kind": "required", "question_ids": ["QX"], "attempted": False, "status": "EXECUTION_ERROR", "reason": "synthetic schema failure"}
    skip = {"call_id": "new:conditional", "plan_call_id": "conditional", "tool": "mystery", "group": "g", "call_kind": "conditional", "question_ids": ["QX"], "attempted": False, "status": "NOT_RUN", "reason": "conditional dependency unavailable"}
    ok["call_id"] = "new:ok"
    ok["plan_call_id"] = "ok"
    return plan, questions, [ok, sdk, timeout, dependency, execution, skip]


class TechnicalExportTests(unittest.TestCase):
    def test_generic_archive_preserves_unknown_nested_values_and_excludes_only_legacy_fields(self):
        with tempfile.TemporaryDirectory() as td:
            archive = _capture(Path(td))
            loaded = load_capture(archive)
            output = build_capture_payload(archive, "bank-new-unknown")
            self.assertEqual(output["bank"], "bank-new-unknown")
            self.assertEqual(output["calls"], loaded["calls"])
            self.assertEqual(output["run_metadata"]["extra"], {"unknown": [None, False, 0, "  exact whitespace  "]})
            self.assertEqual(output["legacy_excluded_fields"], ["questions", "semantic_acceptance", "semantic_scores"])
            self.assertEqual(output["semantic_review"], {"status": "NOT_PERFORMED", "answer": None, "score": None, "bank_gold": "GOLD_PENDING"})
            self.assertEqual(output["technical_validation"]["status"], "PASS")

    def test_nested_workflow_results_are_removed_from_metadata_but_preserved_as_calls(self):
        with tempfile.TemporaryDirectory() as td:
            path = _capture(Path(td))
            with zipfile.ZipFile(path) as source:
                files = {name: source.read(name) for name in source.namelist()}
            result = json.loads(files["result.json"])
            result.pop("calls")
            result["workflow"] = {"status": "done", "results": result.get("calls", [])}
            # Keep source calls available in the invocation log, as in historical R1 envelopes.
            rows = json.loads(files["invocations.jsonl"].splitlines()[0])
            rows2 = json.loads(files["invocations.jsonl"].splitlines()[1])
            result["workflow"]["results"] = [rows, rows2]
            files["result.json"] = json.dumps(result, ensure_ascii=False).encode()
            files["MANIFEST_SHA256.txt"] = "".join(f"{hashlib.sha256(v).hexdigest()}  {k}\n" for k, v in files.items() if k != "MANIFEST_SHA256.txt").encode()
            legacy = Path(td) / "legacy.zip"
            with zipfile.ZipFile(legacy, "w") as z:
                for name, data in files.items(): z.writestr(name, data)
            out = build_capture_payload(legacy, "unknown-bank")
            self.assertEqual(len(out["calls"]), 2)
            self.assertNotIn("results", out["run_metadata"]["workflow"])
            self.assertEqual(out["run_metadata"]["workflow"]["status"], "done")

    def test_capture_integrity_and_jsonl_mismatch_are_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            for mutation, expected in (("manifest_missing", "manifest_coverage_mismatch"), ("manifest_hash", "capture_member_hash_mismatch"), ("member_hash", "capture_member_hash_mismatch"), ("traversal", "capture_unsafe_member_path"), ("duplicate_member", "capture_duplicate_member"), ("missing_required_member", "capture_required_members_missing"), ("jsonl_mismatch", "capture_jsonl_result_mismatch"), ("duplicate_json_key", "duplicate_json_key"), ("nonfinite", "nonfinite_json_number"), ("wrong_plan_call_id", "plan_call_id_linkage_or_order_mismatch"), ("duplicate_call_id", "plan_call_id_linkage_or_order_mismatch"), ("missing_arguments", "attempted_call_arguments_missing_or_invalid"), ("bad_response_hash", "payload_hash_mismatch"), ("bad_response_size", "payload_size_mismatch"), ("missing_record", "plan_call_inventory_count_mismatch"), ("manifest_duplicate", "manifest_duplicate_member"), ("crc", "capture_crc_failure")):
                with self.subTest(mutation=mutation):
                    with self.assertRaisesRegex(TechnicalExportError, expected):
                        build_capture_payload(_capture(Path(td), bad=mutation), "unknown-bank")

    def test_r3_replay_entrypoint_writes_shared_handoff_before_projection(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            capture = _capture(root)
            output = root / "tourism-handoff.json"
            payload = g04_r3_replay.export_capture_handoff(capture, "tourism", output)
            persisted = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(persisted, payload)
            self.assertEqual(persisted["origin"]["kind"], "CAPTURE_REPLAY")
            self.assertEqual(persisted["bank"], "tourism")
            self.assertEqual(persisted["technical_validation"]["status"], "PASS")
            self.assertEqual(persisted["semantic_review"], {
                "status": "NOT_PERFORMED", "answer": None, "score": None, "bank_gold": "GOLD_PENDING"
            })

    def test_cli_failure_writes_separate_failure_record_and_never_a_pass_output(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            archive = _capture(root, bad="jsonl_mismatch")
            output = root / "handoff.json"
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = main(["--capture", str(archive), "--bank", "unknown", "--output", str(output)])
            self.assertEqual(code, 2)
            self.assertFalse(output.exists())
            failure = json.loads((root / "handoff.json.failure.json").read_text(encoding="utf-8"))
            self.assertEqual(failure["status"], "FAIL")
            self.assertIn("jsonl", failure["error"])

    def test_atomic_writer_refuses_overwrite_and_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "handoff.json"
            output.write_text('{"old":true}', encoding="utf-8")
            with self.assertRaisesRegex(TechnicalExportError, "output_already_exists"):
                write_json_atomic(output, {"new": True})
            self.assertEqual(output.read_text(encoding="utf-8"), '{"old":true}')

    def test_new_workflow_keeps_transport_errors_distinct_and_has_no_capture_claim(self):
        plan, questions, calls = _new_plan()
        metadata = {"run_id": "new", "mode": "offline", "semantic_acceptance": "GOLD_PENDING", "semantic_scores": None}
        lines = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in calls).encode()
        output = build_workflow_payload(bank="unknown-bank", run_id="new", mode="offline", plan=plan,
            questions=questions, contract={"tools": []}, run_metadata=metadata, calls=calls, invocations_jsonl=lines)
        self.assertEqual(output["origin"], {"kind": "NEW_WORKFLOW", "archive_sha256": None, "manifest": {}})
        self.assertEqual(output["technical_validation"]["capture_integrity"], "NOT_APPLICABLE")
        self.assertEqual(output["technical_validation"]["jsonl_consistency"], "VERIFIED")
        self.assertEqual(output["technical_validation"]["business_status_counts"], {"DEPENDENCY_BLOCKED": 1, "EXECUTION_ERROR": 1, "NOT_RUN": 1, "SDK_ERROR": 1, "TIMEOUT": 1, "partial": 1})
        self.assertEqual(output["technical_validation"]["source_bytes_verification"], "NOT_VERIFIED")
        self.assertEqual(output["semantic_review"]["score"], None)

    def test_new_workflow_oversize_payload_requires_explicit_omission_reason(self):
        plan, questions, calls = _new_plan()
        calls[0]["status"] = "RESPONSE_OVERSIZE"
        calls[0]["reason"] = "response_oversize_payload_omitted"
        calls[0]["raw_response"] = None
        calls[0]["structured"] = None
        # Both digest/size pairs remain visible, while the actual payload is not falsely reconstructed.
        lines = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in calls).encode()
        payload = build_workflow_payload(bank="other", run_id="new", mode="offline", plan=plan,
            questions=questions, contract={}, run_metadata={}, calls=calls, invocations_jsonl=lines)
        self.assertEqual(payload["calls"][0]["raw_response"], None)
        calls[0]["reason"] = "payload omitted"
        lines = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in calls).encode()
        with self.assertRaisesRegex(TechnicalExportError, "missing_payload_has_unexplained_integrity_metadata"):
            build_workflow_payload(bank="other", run_id="new", mode="offline", plan=plan,
                questions=questions, contract={}, run_metadata={}, calls=calls, invocations_jsonl=lines)

    def test_handoff_is_written_before_legacy_evaluator_failure(self):
        plan = g04_runner.read_json(G04 / "tourism_20q_plan.json")
        questions = g04_runner.read_json(G04 / "questions.json")
        profile = g04_runner.read_json(ACCEPTANCE / "profiles" / "tourism-0.2.8.json")
        contract = g04_runner.read_json(G04 / "tourism-0.2.8-owner-contract.json")
        tools = {row["name"]: row for row in contract["tools"]}
        adapter = type("FakeAdapter", (), {"tools": tools, "tool_aliases": g04_runner.tool_map(profile), "close": lambda self: asyncio.sleep(0)})()
        calls = []
        for item in plan["calls"]:
            row = _record(item["call_id"], attempted=True, call_kind=item.get("call_kind", "required"))
            row.update({"call_id": item["call_id"], "tool": item["tool"], "group": item["group"], "question_ids": item["question_ids"], "call_kind": item.get("call_kind", "required")})
            calls.append(row)
        started = datetime.now(timezone.utc)
        fake_workflow = {"started_at_utc": started.isoformat(), "finished_at_utc": started.isoformat(), "duration_seconds": 0.1,
                         "attempted": len(calls), "results": calls, "group_counts": {},
                         "status_counts": {"RESPONSE_RECEIVED": len(calls)}}
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "run"
            with mock.patch.object(g04_runner.WorkflowEngine, "run", new=mock.AsyncMock(return_value=fake_workflow)), \
                 mock.patch.object(g04_runner, "_question_statuses", side_effect=RuntimeError("legacy evaluator injected failure")):
                with self.assertRaisesRegex(RuntimeError, "legacy evaluator injected failure"):
                    asyncio.run(g04_runner.execute(plan=plan, questions=questions, adapter=adapter, mode="live", output=output,
                        profile_meta={"bank_id": "tourism", "profile_sha256": "synthetic"},
                        contract_meta={"contract_sha256": "synthetic", "project_version": "test", "core_version": "test"},
                        contract_document=contract, synthetic_live_test=True, run_id="handoff-before-evaluator"))
            self.assertTrue((output / "llm_handoff.json").is_file())
            handoff = json.loads((output / "llm_handoff.json").read_text(encoding="utf-8"))
            self.assertEqual(len(handoff["calls"]), len(plan["calls"]))
            self.assertEqual(handoff["semantic_review"]["answer"], None)
            self.assertFalse((output / "diagnosis.json").exists())

    def test_stdio_startup_failure_emits_complete_not_run_snapshot_and_exits_nonzero(self):
        plan = G04 / "tourism_20q_plan.json"
        questions = G04 / "questions.json"
        profile = ACCEPTANCE / "profiles" / "tourism-0.2.8.json"
        contract = G04 / "tourism-0.2.8-owner-contract.json"
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "startup-failed"
            stderr = io.StringIO()
            with mock.patch.object(g04_runner.MCPStdioAdapter, "start", new=mock.AsyncMock(side_effect=RuntimeError("synthetic startup failure"))), \
                 contextlib.redirect_stderr(stderr):
                code = g04_runner.main(["--plan", str(plan), "--questions", str(questions), "--profile", str(profile),
                    "--contract", str(contract), "--mode", "live", "--synthetic-live-test", "--output", str(output),
                    "--run-id", "startup-failure-test"])
            self.assertEqual(code, 2)
            handoff = json.loads((output / "llm_handoff.json").read_text(encoding="utf-8"))
            self.assertEqual(handoff["run_metadata"]["execution_status"], "STARTUP_FAILED")
            self.assertEqual(handoff["technical_validation"]["status"], "PASS")
            self.assertEqual(handoff["technical_validation"]["record_count"], 44)
            self.assertEqual(handoff["technical_validation"]["attempted_count"], 0)
            self.assertEqual(handoff["technical_validation"]["business_status_counts"], {"NOT_RUN": 44})
            self.assertTrue(all(call["status"] == "NOT_RUN" and not call["attempted"] for call in handoff["calls"]))
            self.assertIn("synthetic startup failure", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
