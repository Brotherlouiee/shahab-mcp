"""Focused regression coverage for the R3 historical-capture reader."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from g04_r3_replay import canonical, load_capture, project, sha


def _archive(tmp_path: Path, legacy: bool = False) -> Path:
    plan = {"calls": [
        {"call_id": "detail", "tool": "detail", "question_ids": ["Q01"], "call_kind": "required", "arguments": {}},
        {"call_id": "next", "tool": "detail", "question_ids": ["Q01"], "call_kind": "conditional", "arguments": {"token": {"$value": {"from_call_id": "detail", "path": "data.next_page_token"}}}},
    ]}
    questions = {"questions": [{"id": "Q01", "text": "coverage?", "score": None}]}
    structured = {"status": "partial", "data": {"items": ["evidence"], "next_page_token": None}, "coverage": {"complete_site_coverage": False}}
    response = {"content": [{"type": "text", "text": "fixture"}], "structuredContent": structured, "isError": False}
    call = {"call_id": "detail", "plan_call_id": "detail", "tool": "detail", "question_ids": ["Q01"], "call_kind": "required", "attempted": True, "status": "RESPONSE_RECEIVED", "transport_status": "RESPONSE_RECEIVED", "business_status": "partial", "structured": structured, "raw_response": response, "response_sha256": sha(canonical(response)), "structured_sha256": sha(canonical(structured))}
    skipped = {"call_id": "next", "plan_call_id": "next", "tool": "detail", "question_ids": ["Q01"], "call_kind": "conditional", "attempted": False, "status": "NOT_RUN", "transport_status": "NOT_RUN", "business_status": None}
    if legacy:
        call.pop("plan_call_id")
        skipped.pop("plan_call_id")
        result = {"run_id": "legacy", "workflow": {"results": [call, skipped]}}
        invocations = [{k: v for k, v in call.items() if k != "call_id"} | {"call_id": "detail"}, {k: v for k, v in skipped.items() if k != "call_id"} | {"call_id": "next"}]
    else:
        result = {"run_id": "current", "calls": [call, skipped]}
        invocations = [call, skipped]
    contents = {
        "plan.json": json.dumps(plan, ensure_ascii=False).encode(),
        "questions.json": json.dumps(questions, ensure_ascii=False).encode(),
        "result.json": json.dumps(result, ensure_ascii=False).encode(),
        "invocations.jsonl": ("\n".join(json.dumps(x, ensure_ascii=False) for x in invocations) + "\n").encode(),
        "contract.json": b"{}",
        "report.md": b"fixture",
    }
    manifest = "".join(f"{sha(value)}  {key}\n" for key, value in contents.items()).encode()
    path = tmp_path / ("legacy.zip" if legacy else "current.zip")
    with zipfile.ZipFile(path, "w") as archive:
        for key, value in contents.items():
            archive.writestr(key, value)
        archive.writestr("MANIFEST_SHA256.txt", manifest)
    return path


def test_current_and_legacy_envelopes_normalize_to_same_call_inventory(tmp_path):
    current = load_capture(_archive(tmp_path))
    legacy = load_capture(_archive(tmp_path, legacy=True))
    assert [x["plan_call_id"] for x in current["calls"]] == ["detail", "next"]
    assert [x["plan_call_id"] for x in legacy["calls"]] == ["detail", "next"]
    assert current["calls"][0]["response_sha256"] == legacy["calls"][0]["response_sha256"]


def test_projection_keeps_partial_and_reports_coverage_without_gold(tmp_path):
    capture = load_capture(_archive(tmp_path))
    actual = project("synthetic", capture)
    observed = actual["records"][0]["observations"]
    assert {x["code"] for x in observed} == {"PARTIAL_REPORTED", "LIMITED_COVERAGE"}
    assert all(x["primary_component"] == "UNKNOWN" for x in observed)
    assert all(x["evidence"][0]["response_sha256"] for x in observed)
    assert actual["questions"][0]["answer"] is None
    assert actual["questions"][0]["score"] is None
    assert actual["questions"][0]["semantic_acceptance"] == "GOLD_PENDING"


def test_conditional_child_of_non_error_stays_a_healthy_skip(tmp_path):
    capture = load_capture(_archive(tmp_path))
    actual = project("synthetic", capture)
    assert actual["records"][1]["outcome"] == "CONDITIONAL_SKIP"


def test_manifest_tamper_fails_closed(tmp_path):
    path = _archive(tmp_path)
    with zipfile.ZipFile(path, "a") as archive:
        archive.writestr("extra.txt", b"tampered")
    try:
        load_capture(path)
    except ValueError as exc:
        assert "manifest" in str(exc) or "member" in str(exc)
    else:
        raise AssertionError("tampered archive must be rejected")


def test_jsonl_result_divergence_fails_closed(tmp_path):
    path = _archive(tmp_path)
    with zipfile.ZipFile(path) as archive:
        members = {name: archive.read(name) for name in archive.namelist() if name != "MANIFEST_SHA256.txt"}
    rows = [json.loads(row) for row in members["invocations.jsonl"].decode().splitlines()]
    rows[0]["business_status"] = "ok"
    members["invocations.jsonl"] = ("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n").encode()
    manifest = "".join(f"{sha(value)}  {name}\n" for name, value in members.items()).encode()
    with zipfile.ZipFile(path, "w") as archive:
        for name, value in members.items():
            archive.writestr(name, value)
        archive.writestr("MANIFEST_SHA256.txt", manifest)
    try:
        load_capture(path)
    except ValueError as exc:
        assert "jsonl_result_mismatch" in str(exc)
    else:
        raise AssertionError("JSONL/result divergence must be rejected")


class R3ReplayTests(unittest.TestCase):
    def run_with_tmp(self, function):
        with tempfile.TemporaryDirectory() as directory:
            function(Path(directory))

    def test_current_and_legacy_envelopes(self):
        self.run_with_tmp(test_current_and_legacy_envelopes_normalize_to_same_call_inventory)

    def test_partial_and_unknown_semantics(self):
        self.run_with_tmp(test_projection_keeps_partial_and_reports_coverage_without_gold)

    def test_healthy_conditional_skip(self):
        self.run_with_tmp(test_conditional_child_of_non_error_stays_a_healthy_skip)

    def test_tamper_fails_closed(self):
        self.run_with_tmp(test_manifest_tamper_fails_closed)

    def test_jsonl_result_mismatch_fails_closed(self):
        self.run_with_tmp(test_jsonl_result_divergence_fails_closed)
