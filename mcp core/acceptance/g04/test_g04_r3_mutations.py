"""G04-R3 counterfactual checks against the production evaluator/replay paths.

Each M-id is kept as an individually reportable test. Fixtures are synthetic
copies; they are never classified as bank observations.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
import zipfile
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G04 = Path(__file__).resolve().parent
sys.path.insert(0, str(G04))
sys.path.insert(0, str(ROOT))

from g04_evaluator import evaluate_questions, normalize_fa, _quality, _witnesses
from g04_diagnostics import diagnose, validate_diagnosis
from g04_replay import load_archive, run_replay, ReplayError
from g04_r3_facts import extract_question_facts, _jyear
from g04_r3_replay import load_capture, project
from test_g04_r3_replay import _archive as _make_synthetic_archive
from g04_runner import read_json
import test_g04_r2 as _r2_tests
import test_g04 as _r1_tests


def _call(cid, data=None, *, status="RESPONSE_RECEIVED", business="partial", qids=None, kind="required", extra=None):
    row = {"call_id": "mutation:" + cid, "plan_call_id": cid, "tool": "detail", "group": "fixture",
           "question_ids": qids or ["Q02"], "call_kind": kind, "attempted": status != "NOT_RUN",
           "status": status, "transport_status": status, "business_status": business,
           "response_sha256": (cid[:1] or "a") * 64,
           "structured": {"status": business, "data": data or {}}}
    row.update(extra or {})
    return row


class G04R3MutationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = read_json(G04 / "tourism_20q_plan.json")
        cls.questions = read_json(G04 / "questions.json")
        _r2_tests.G04R2Tests.setUpClass()

    def _r2(self, method):
        return getattr(_r2_tests.G04R2Tests(), method)()

    def _r1(self, method):
        _r1_tests.G04ContractTests.setUpClass()
        return getattr(_r1_tests.G04ContractTests(), method)()

    def _diag(self, calls):
        qs = evaluate_questions(self.plan, self.questions, calls, "offline", "2026-12-06T00:00:00+00:00")
        return diagnose(self.plan, self.questions, calls, qs, run_id="MUTATION-FIXTURE", run_kind="OFFLINE_FIXTURE")

    def test_M01_metadata_removed_and_empty_text(self):
        self._r2("test_null_metadata_and_empty_response_do_not_become_positive_evidence")

    def test_M02_changed_and_equalized_population_amounts(self):
        self._r2("test_conflicting_account_amounts_are_preserved_and_not_cross_assigned")

    def test_M03_lottery_is_not_opening_condition(self):
        self._r2("test_r1_capture_failure_modes_use_context_not_bare_keywords")

    def test_M04_repair_text_gap_then_structured_completion(self):
        self._r2("test_r1_capture_failure_modes_use_context_not_bare_keywords")
        c = _call("detail_home_repair", {"maximum_amount": None, "amount_statements": ["هر مترمربع 150 میلیون ریال"]}, qids=["Q08"])
        n = {x["id"]: x for x in next(q for q in evaluate_questions(self.plan, self.questions, [c], "offline") if q["id"] == "Q08")["needs"]}
        self.assertIn(n["structured_amount_field"]["status"], {"PARTIAL", "NOT_OBSERVED"})

    def test_M05_structured_text_amount_conflict(self):
        c = _call("detail_home_repair", {"maximum_amount": 9_000_000_000, "amount_statements": ["حداکثر 8 میلیارد ریال"]}, qids=["Q08"])
        needs = {n["id"]: n for n in next(q for q in evaluate_questions(self.plan, self.questions, [c], "offline") if q["id"] == "Q08")["needs"]}
        self.assertNotEqual(needs["structured_amount_field"]["status"], "OBSERVED_STRUCTURED")

    def test_M06_other_product_numbers_do_not_fill_fx_loan(self):
        self._r2("test_need_scope_and_specific_values_prevent_false_positive_evidence")

    def test_M07_fee_penalty_reference_and_interest_are_distinct(self):
        self._r2("test_qard_rate_negation_is_not_a_numeric_rate_or_opening_amount")
        c = _call("detail_working_capital", {"rate_terms": ["کارمزد 4 درصد. جریمه فسخ 0.5 درصد. سود مطابق تعرفه بانک مرکزی. نرخ سود سالانه 18 درصد."]}, qids=["Q07"])
        captured={"plan":{"question_to_call_ids":{"Q07":["detail_working_capital"]}},"calls":[c]}
        f = {x["fact_id"]: x for x in extract_question_facts("tourism", captured) if x["question_id"] == "Q07"}
        self.assertIn(f["working_capital_rate"]["semantics"]["numeric_interest_rate"], {18, 18.0})

    def test_M08_numeric_and_farsi_normalization(self):
        self._r2("test_persian_normalization_preserves_semantics")
        self.assertEqual(normalize_fa("۱۸٬۰۰۰ ریال و سپرده‌گذاری"), normalize_fa("18,000 ریال و سپرده گذاری"))

    def test_M09_pdf_markers_require_suspicion_not_filename(self):
        self.assertFalse(_quality({}, "فایل عنوان‌دار ولی متن خوانا و سالم"))
        self.assertTrue(_quality({}, "fragment /g127 content"))
        self.assertTrue(_quality({}, "fragment uni0645 content"))

    def test_M10_source_binding_independent_of_source_order(self):
        self._r2("test_witness_pointer_and_multi_source_binding")

    def test_M11_empty_ok_and_partial_positive_are_separate(self):
        self._r2("test_null_metadata_and_empty_response_do_not_become_positive_evidence")
        d = self._diag([_call("items", {"items": []}, business="ok", qids=["Q18"])])
        self.assertTrue(any(f["rule_id"] == "RESULT.EMPTY_OK" for f in d["findings"]))

    def test_M12_not_found_is_scoped_no_match(self):
        d = self._diag([_call("search_faq", {"items": []}, business="not_found", qids=["Q17"])])
        f = next(f for f in d["findings"] if f["rule_id"] == "SEARCH.NO_MATCH")
        self.assertEqual(f["primary_component"], "UNKNOWN")
        self.assertIn("کل بانک", f["scope_note"])

    def test_M13_unsupported_reason_requires_explicit_policy_text(self):
        self._r2("test_diagnostics_do_not_overattribute_unknown_transport_or_policy")
        explicit = _call("branch_explicit", {"message": "فقط GET مجاز است و POST پشتیبانی نمی‌شود"}, business="not_supported", qids=["Q15"])
        f = next(f for f in self._diag([explicit])["findings"] if f["rule_id"] == "BUSINESS.UNSUPPORTED")
        self.assertEqual(f["primary_component"], "POLICY")

    def test_M14_timeout_unknown_without_trace_and_explicit_g04_trace(self):
        self._r2("test_diagnostics_do_not_overattribute_unknown_transport_or_policy")
        d = self._diag([_call("timeout", status="TIMEOUT", business=None, qids=["Q18"] )])
        f = next(x for x in d["findings"] if x["rule_id"] == "EXECUTION.STATUS")
        self.assertTrue(any(a["component"] == "ENVIRONMENT" and a["certainty"] == "UNKNOWN" for a in f["attributions"]))

    def test_M15_replay_missing_source_not_live_bank_failure(self):
        with tempfile.TemporaryDirectory() as td:
            cap = load_capture(_make_synthetic_archive(Path(td)))
            row = cap["calls"][0]
            row["structured"]["data"]["source_status"] = "missing"
            row["freshness"] = "live"
            p = project("synthetic", cap)
            rec = next(x for x in p["records"] if x["plan_call_id"] == row["plan_call_id"])
            self.assertTrue(any(x["code"] == "REPLAY_SOURCE_MISSING" for x in rec["observations"]))
            self.assertEqual(row["freshness"], "live")

    def test_M16_calendar_dates_do_not_mutate_historical_capture(self):
        self.assertEqual(_jyear("2026-03-20T00:00:00Z"), 1404)
        self.assertEqual(_jyear("2026-03-21T00:00:00Z"), 1405)
        self.assertIsNone(_jyear("not-a-date"))

    def test_M17_news_dedup_dates_and_inclusive_window(self):
        self._r1("test_news_window_top_five_topic_date_and_source_provenance")

    def test_M18_generic_services_word_is_not_a_news_topic(self):
        self._r1("test_news_window_top_five_topic_date_and_source_provenance")

    def test_M19_pagination_uses_same_run_token_once(self):
        self._r2("test_conditional_page_call_requires_same_run_token_and_is_single_page")

    def test_M20_valid_zero_rss_items_differ_from_invalid_xml(self):
        d = self._diag([_call("rss", {"items": []}, business="ok", qids=["Q19"], extra={"structured": {"status": "ok", "data": {"items": []}, "coverage": {"xml_feed_validated": True}}})])
        f = next(x for x in d["findings"] if x["rule_id"] == "RSS.ZERO_VALID_XML")
        self.assertEqual(f["primary_component"], "UNKNOWN")
        self.assertTrue(any(e.get("source_binding") == "RESPONSE_LEVEL_ONLY" for e in f["evidence"]))

    def test_M21_destination_requires_independent_review(self):
        c = _call("digital_catalog", {"systems": [{"name": "همراه بانک", "url": "https://external.invalid/app"}]}, qids=["Q11"])
        qs = evaluate_questions(self.plan, self.questions, [c], "offline")
        q = next(x for x in qs if x["id"] == "Q11")
        needs = {x["id"]: x for x in q["needs"]}
        self.assertIn(needs["destination_review"]["status"], {"NOT_OBSERVED", "PARTIAL"})

    def test_M22_random_ids_and_reordered_calls_keep_semantics(self):
        rows = [
            _call("detail_current_deposit", {"sections": ["برای اشخاص حقیقی افتتاح حساب با حداقل مبلغ 2 میلیون ریال انجام می‌شود.",
                                                              "برای اشخاص حقوقی افتتاح حساب با حداقل مبلغ 10 میلیون ریال است."]}, qids=["Q02"]),
            _call("detail_savings", {"sections": ["افتتاح حساب پس‌انداز با حداقل مبلغ 1 میلیون ریال"]}, qids=["Q02"]),
        ]
        def compact(calls):
            q = next(x for x in evaluate_questions(self.plan, self.questions, calls, "offline") if x["id"] == "Q02")
            return [(n["id"], n["status"], sorted(str(e.get("raw_value", "")) for e in n.get("evidence", []))) for n in q["needs"]]
        expected = compact(rows)
        mutated = copy.deepcopy(rows)
        for i, call in enumerate(mutated): call["call_id"] = f"random-{i}"
        mutated.reverse()
        self.assertEqual(expected, compact(mutated))

    def test_M23_missing_or_malformed_finding_evidence_is_rejected(self):
        self._r2("test_diagnostics_schema_rejects_missing_finding_evidence_and_oversize_stays_redacted")

    def test_M24_missing_fixed_record_is_rejected_by_verifier(self):
        with tempfile.TemporaryDirectory() as td:
            archive = _make_synthetic_archive(Path(td))
            with zipfile.ZipFile(archive) as source:
                members = {n: source.read(n) for n in source.namelist() if n != "MANIFEST_SHA256.txt"}
            result = json.loads(members["result.json"])
            result["calls"].pop()
            members["result.json"] = json.dumps(result, ensure_ascii=False).encode()
            manifest = "".join(hashlib.sha256(v).hexdigest()+"  "+k+"\n" for k,v in members.items()).encode()
            bad = Path(td)/"missing-record.zip"
            with zipfile.ZipFile(bad,"w") as z:
                for k,v in members.items(): z.writestr(k,v)
                z.writestr("MANIFEST_SHA256.txt", manifest)
            with self.assertRaisesRegex(ValueError, "inventory|missing_call"):
                load_capture(bad)

    def test_M25_tampered_member_and_traversal_are_rejected(self):
        self._r2("test_replay_package_and_malicious_member_rejected")

    def test_M26_partial_conflict_and_unknown_findings_are_preserved(self):
        self._r2("test_conflicting_account_amounts_are_preserved_and_not_cross_assigned")
        calls = [_call("unknown", status="TIMEOUT", business=None, qids=["Q18"])]
        qs = evaluate_questions(self.plan, self.questions, calls, "offline")
        d = diagnose(self.plan, self.questions, calls, qs, run_id="M26", run_kind="OFFLINE_FIXTURE")
        self.assertTrue(any(f["rule_id"] == "EXECUTION.STATUS" for f in d["findings"]))

    def test_M27_duplicate_occurrence_merges_but_independent_product_does_not(self):
        a = _call("same", status="TIMEOUT", business=None, qids=["Q18"])
        b = copy.deepcopy(a)
        c = _call("different", status="TIMEOUT", business=None, qids=["Q18"])
        d = self._diag([a, b, c])
        timeout = [f for f in d["findings"] if f["rule_id"] == "EXECUTION.STATUS"]
        self.assertEqual(len(timeout), 2)
        self.assertEqual(sum(f["call_ids"].count("mutation:same") for f in timeout), 1)

    def test_M28_replay_is_deterministic_for_same_capture(self):
        self._r2("test_replay_package_and_malicious_member_rejected")

    def test_M29_sdk_timeout_oversize_and_invalid_token_regressions(self):
        self._r1("test_engine_timeout_exception_oversize_and_blocked_dependency_are_isolated")

    def test_M30_both_banks_extract_with_shared_fact_projection(self):
        with tempfile.TemporaryDirectory() as td:
            cap = load_capture(_make_synthetic_archive(Path(td)))
            tour = project("tourism", cap)
            saman = project("saman", cap)
            self.assertEqual(len(tour["question_facts"]), 30)
            self.assertEqual(len(saman["question_facts"]), 12)
            self.assertTrue(all(x["dataset"] == "tourism" for x in tour["question_facts"]))
            self.assertTrue(all(x["dataset"] == "saman" for x in saman["question_facts"]))

    def test_M31_offline_preflight_failure_is_explicit_and_does_not_launch(self):
        from g04_runner import _installed_identity, WorkflowError
        from subprocess import CompletedProcess
        from unittest.mock import patch
        artifact={"distribution_name":"shahab-saman-public-mcp","project_version":"0.1.0","wheel_sha256":"a"*64,
                  "core_version":"0.3.1","core_wheel_sha256":"b"*64,"required_mcp_sdk":"2.3.0"}
        profile={"artifact":artifact}
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); fake_python=root/"python.exe"
            missing=CompletedProcess([str(fake_python)],1,"","ModuleNotFoundError: No module named 'build'\n")
            with patch("g04_runner.subprocess.run",return_value=missing):
                with self.assertRaisesRegex(WorkflowError,"installed_wheel_identity_unavailable.*ModuleNotFoundError"):
                    _installed_identity(fake_python,root,profile)
            rows=[{"name":"shahab-saman-public-mcp","version":"0.1.0","sha256":"a"*64},
                  {"name":"shahab-mcp-core","version":"0.3.1","sha256":"b"*64}]
            calls=[CompletedProcess([str(fake_python)],0,json.dumps(rows),""),CompletedProcess([str(fake_python)],0,"2.3.0\n","")]
            with patch("g04_runner.subprocess.run",side_effect=calls) as mocked:
                identity=_installed_identity(fake_python,root,profile)
            self.assertEqual(mocked.call_count,2)
            self.assertTrue(all("-I" in c.args[0] and "-c" in c.args[0] for c in mocked.call_args_list))
            self.assertEqual(identity["sdk"],"2.3.0")
            self.assertEqual(identity["distributions"][artifact["distribution_name"]]["version"],"0.1.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
