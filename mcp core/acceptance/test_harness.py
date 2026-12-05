from __future__ import annotations

import json
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import urllib.error

from runner import evaluate_assertions, evaluate_gold_record, jsonable_result, sanitize
from collect_reference import get_chain, validate_url
from reevaluate_capture import evaluate as reevaluate_saved_capture, evaluate_structural, validate_packet

ROOT = Path(__file__).resolve().parents[2]
ACC = ROOT / "mcp core" / "acceptance"


class SemanticChecks(unittest.TestCase):
    def test_g03_acceptance_plan_has_executable_45_row_contract(self):
        plan = json.loads((ACC / "TOOL_ACCEPTANCE_PLAN.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["schema_version"], 2)
        self.assertEqual(plan["criteria_version"], "G03-1.0.0")
        self.assertEqual(set(plan["banks"]), {"saman", "tourism", "tourism_0_2_8"})
        allowed_operators = {
            "response_envelope", "business_status", "transport_exchange",
            "freshness_label", "source_provenance_shape", "unique_identity_shape",
            "business_coverage_consistency", "document_extraction_content",
            "unsupported_evidence", "reference_comparison",
        }
        required_fields = {
            "id", "target", "logical_tool", "scenario", "input", "preconditions",
            "domain", "assertion_type", "operator", "expected", "severity",
            "gold_required", "reference", "not_observed", "limitations",
        }
        all_ids = []
        for baseline_id, baseline in plan["banks"].items():
            self.assertEqual(len(baseline["tools"]), 15, baseline_id)
            for tool in baseline["tools"]:
                self.assertGreater(len(tool["g03_criteria"]), 0)
                self.assertEqual(tool["tool_name"], tool["g03_criteria"][0]["target"])
                for criterion in tool["g03_criteria"]:
                    self.assertTrue(required_fields.issubset(criterion), criterion.get("id"))
                    self.assertIn(criterion["operator"], allowed_operators)
                    self.assertEqual(criterion["target"], tool["tool_name"])
                    all_ids.append(criterion["id"])
        self.assertEqual(len(all_ids), 633)
        self.assertEqual(len(all_ids), len(set(all_ids)))

    def test_sanitizer_preserves_pagination_and_diagnostic_counts(self):
        value = sanitize({"next_page_token":"cursor-secret-looking-but-not-auth",
                          "encoded_glyph_token_count":123,
                          "access_token":"actual-secret"})
        self.assertEqual(value["next_page_token"], "cursor-secret-looking-but-not-auth")
        self.assertEqual(value["encoded_glyph_token_count"], 123)
        self.assertEqual(value["access_token"], "[REDACTED]")

    def test_unsupported_without_optional_scope_is_unverified_not_failed(self):
        tool = {"tool":"tb_branches", "call_started":True, "call_succeeded":True,
                "response":{"isError":False,"structuredContent":{"status":"not_supported",
                    "data":{"branches":[]},"sources":[{"url":"https://www.tourismbank.ir/fa/page/100550.html",
                        "sha256":"9"*64,"observed_at":"2026-12-05T13:32:04Z","method":"GET"}],
                    "observed_at":"2026-12-05T13:32:04Z","freshness":"live",
                    "coverage":{"source_pages":1,"source_rows_parsed":0,"matched":0},
                    "warnings":["official branch form is POST only"]}}}
        criteria = [{"id":"branch-envelope","operator":"response_envelope"},
                    {"id":"branch-unsupported","operator":"unsupported_evidence"}]
        outcomes = evaluate_structural(tool, criteria)
        self.assertEqual([x["status"] for x in outcomes], ["PASS", "NOT_SUPPORTED_UNVERIFIED"])

    def test_null_document_text_is_an_observed_extraction_failure(self):
        tool = {"tool":"tb_read_document", "call_started":True,"call_succeeded":True,
                "response":{"isError":False,"structuredContent":{"status":"partial","freshness":"live",
                    "sources":[],"coverage":{},"data":{"content":None,"extraction_quality":"encoding_suspect",
                    "encoded_glyph_token_count":517}}}}
        results = evaluate_structural(tool,[{"id":"pdf-content","operator":"document_extraction_content"}])
        self.assertEqual(results[0]["status"],"FAIL")
        self.assertEqual(results[0]["observed"]["encoded_glyph_token_count"],517)

    def test_v2_evaluator_counts_required_criteria_and_keeps_axes_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            capture = root / "result.json"
            capture.write_text(json.dumps({"schema_version":1,"run_id":"offline-fixture","bank_id":"fixture",
                "expected_tool_count":1,"tools":[{"tool":"fx_search","call_started":True,"call_succeeded":True,
                  "response":{"isError":False,"structuredContent":{"status":"ok","freshness":"cached",
                    "data":{"items":[{"item_id":"x"}],"search_scope":"indexed only"},
                    "sources":[],"coverage":{},"warnings":[]}}}]}),encoding="utf-8")
            result = reevaluate_saved_capture(capture, root / "missing-gold.json", root)
            self.assertEqual(result["schema_version"],2)
            self.assertEqual(result["summary"]["tools_in_capture"],1)
            self.assertGreater(result["summary"]["required_criteria"],0)
            tool = result["tools"][0]
            self.assertEqual(tool["transport_axis"],"PASS")
            self.assertEqual(tool["business_axis"],"OK")
            self.assertEqual(tool["evidence_axis"]["freshness_reported"],"cached")
            self.assertEqual(tool["semantic_coverage_axis"],"GOLD_PENDING")

    def test_future_timestamp_fails_freshness(self):
        from datetime import datetime, timedelta, timezone
        future = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        result = evaluate_assertions({"data":{"observed_at":future}}, [{"id":"future","path":"data.observed_at","op":"freshness_within_seconds","expected":60}])
        self.assertFalse(result[0]["passed"])

    def test_sdk_python_and_json_field_aliases(self):
        class Result:
            structured_content = {"ok": True}
            content = []
            is_error = True
        normalized = jsonable_result(Result())
        self.assertEqual(normalized["structuredContent"], {"ok": True})
        self.assertTrue(normalized["isError"])

        class LegacyResult:
            structuredContent = {"legacy": True}
            content = []
            isError = False
        legacy = jsonable_result(LegacyResult())
        self.assertEqual(legacy["structuredContent"], {"legacy": True})
        self.assertFalse(legacy["isError"])

    def test_financial_and_coverage_errors_are_not_hidden(self):
        cases = [
            ({"data":{"rate":"24%"}}, {"id":"rate","path":"data.rate","op":"equals","expected":"18%"}),
            ({"data":{"products":[{"id":"a"}]}}, {"id":"omitted_product","path":"data.products","op":"count_equals","expected":2}),
            ({"data":{"amount_unit":None}}, {"id":"unit","path":"data.amount_unit","op":"equals","expected":"تومان"}),
            ({"data":{"id":"wrong"}}, {"id":"identity","path":"data.id","op":"equals","expected":"official-1"}),
            ({"status":200,"body":"unrelated"}, {"id":"unrelated_200","path":"data.product.name","op":"non_empty"}),
            ({"data":{"id":"x"}}, {"id":"schema","path":"data","op":"schema","expected":{"type":"object","required":["name"]}}),
            ({"data":{"items":[{"id":"a"},{"id":"a"}]}}, {"id":"duplicate","path":"data.items","op":"unique_by","expected":"id"}),
            ({"data":{"observed_at":"2020-01-01T00:00:00+00:00"}}, {"id":"stale","path":"data.observed_at","op":"freshness_within_seconds","expected":60}),
            ({"data":{"sources":[{"sha256":"changed"}]}}, {"id":"changed_source","path":"data.sources.0.sha256","op":"equals","expected":"expected-snapshot-hash"}),
            ({"data":{"product":{}}}, {"id":"identity_missing","path":"data.product","op":"schema","expected":{"type":"object","required":["id"]}}),
        ]
        for response, assertion in cases:
            with self.subTest(assertion=assertion["id"]):
                self.assertFalse(evaluate_assertions(response, [assertion])[0]["passed"])

    def test_gold_requires_independent_provenance(self):
        self.assertEqual(evaluate_gold_record({"criterion_id":"g1"})[0], "GOLD_PENDING")
        self.assertEqual(evaluate_gold_record({
            "criterion_id":"g1", "expected":{"path":"data.rate","op":"equals","expected":"18%"},
            "source_url":"https://bank.example/rate", "source_quote":"Rate 18%", "observed_at":"2026-01-01T00:00:00Z",
            "snapshot_sha256":"0"*64, "confirmation_level":"candidate", "extraction_method":"manual", "coverage_scope":"one rate"
        })[0], "GOLD_PENDING")

    def test_gold_snapshot_hash_and_quote_must_match_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            snapshot = root / "official.html"
            snapshot.write_text("<p>نرخ رسمی ۱۸ درصد</p>", encoding="utf-8")
            record = {
                "criterion_id":"rate-18", "tool":"rates", "expected":{"path":"data.rate","op":"equals","expected":"18%"},
                "source_url":"https://bank.example/rate", "source_quote":"نرخ رسمی ۱۸ درصد", "observed_at":"2026-12-05T00:00:00Z",
                "snapshot_path":"official.html", "snapshot_sha256":hashlib.sha256(snapshot.read_bytes()).hexdigest(),
                "confirmation_level":"owner_approved", "extraction_method":"manual review", "coverage_scope":"published rate"
            }
            self.assertEqual(evaluate_gold_record(record, root)[0], "READY")
            record["snapshot_sha256"] = "0" * 64
            self.assertEqual(evaluate_gold_record(record, root), ("GOLD_PENDING", "snapshot_hash_mismatch"))
            record["snapshot_sha256"] = hashlib.sha256(snapshot.read_bytes()).hexdigest()
            record["source_quote"] = "نرخ ۹۹ درصد"
            self.assertEqual(evaluate_gold_record(record, root), ("GOLD_PENDING", "source_quote_not_in_snapshot"))
            record["source_quote"] = "نرخ رسمی ۱۸ درصد"
            self.assertEqual(evaluate_gold_record(record, root, ["official.example"]),
                             ("GOLD_PENDING", "source_host_not_in_profile_official_domains"))
            self.assertEqual(evaluate_gold_record({**record, "snapshot_path":"missing.html"}, root)[0], "GOLD_PENDING")
            self.assertEqual(evaluate_gold_record({**record, "observed_at":"not-a-time"}, root)[0], "GOLD_PENDING")

    def test_reference_collector_requires_explicit_owner_approval_before_network(self):
        result = subprocess.run([sys.executable, str(ACC / "collect_reference.py"),
                                 "--profile", str(ACC / "profiles" / "tourism-0.2.8.json"),
                                 "--url", "https://www.tourismbank.ir/", "--output", "unused-reference-output"],
                                cwd=ROOT, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn("explicit owner approval is required", result.stderr)

    def test_historical_report_without_raw_responses_stays_pending(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            capture = root / "historical.json"
            capture.write_text(json.dumps({"tools":[{"name":"tb_sitemap"}],
                                           "content_scenarios":[{"id":"sitemap","steps":[{"tool":"tb_sitemap","status":"ok"}],
                                                                 "content_assertions":[{"passed":True}]}]},ensure_ascii=False),encoding="utf-8")
            gold = ACC / "gold" / "tourism.json"
            result = reevaluate_saved_capture(capture, gold, root)
            self.assertEqual(result["network_requests"], 0)
            self.assertEqual(result["tools"][0]["tool"], "tb_sitemap")
            self.assertFalse(result["tools"][0]["raw_response_available"])
            self.assertEqual(result["tools"][0]["semantic_status"], "GOLD_PENDING")
            self.assertEqual(result["historical_content_assertions"], {"passed":1,"total":1})

    def test_output_secret_and_identity_redaction(self):
        cleaned = sanitize({"access_token":"abc", "note":"C:\\Users\\alice\\x and a@example.com"})
        self.assertNotIn("abc", json.dumps(cleaned))
        self.assertNotIn("alice", json.dumps(cleaned))
        self.assertNotIn("a@example.com", json.dumps(cleaned))

    def test_reference_collector_rejects_non_allowlisted_and_private(self):
        with self.assertRaises(ValueError):
            validate_url("https://example.com/", {"www.sb24.com"})
        with self.assertRaises(ValueError):
            validate_url("http://www.sb24.com/", {"www.sb24.com"})
        with self.assertRaises(ValueError):
            validate_url("https://127.0.0.1/", {"127.0.0.1"})

    def test_redirect_is_revalidated_before_a_second_get(self):
        opener = type("FakeOpener", (), {"open": lambda self, request, timeout: (_ for _ in ()).throw(
            urllib.error.HTTPError(request.full_url, 302, "redirect", {"Location":"https://outside.example/"}, None))})()
        with patch("collect_reference.validate_url", side_effect=["www.sb24.com", ValueError("url_not_https_or_allowlisted")]) as check, \
             patch("collect_reference.urllib.request.build_opener", return_value=opener):
            with self.assertRaises(ValueError):
                get_chain("https://www.sb24.com/", {"www.sb24.com"}, max_bytes=1024, timeout=1, max_redirects=3)
            self.assertEqual(check.call_count, 2)

    def test_reference_http_request_budget_counts_redirect_hops(self):
        from collect_reference import RequestBudgetExhausted
        calls = []
        class FakeOpener:
            def open(self, request, timeout):
                calls.append(request.full_url)
                raise urllib.error.HTTPError(request.full_url, 302, "redirect",
                                             {"Location":"https://www.sb24.com/next"}, None)
        counter = {"count":0}
        with patch("collect_reference.validate_url", return_value="www.sb24.com"), \
             patch("collect_reference.urllib.request.build_opener", return_value=FakeOpener()):
            with self.assertRaises(RequestBudgetExhausted):
                get_chain("https://www.sb24.com/", {"www.sb24.com"}, max_bytes=1024, timeout=1,
                          max_redirects=3, request_counter=counter, request_limit=1)
        self.assertEqual(counter["count"],1)
        self.assertEqual(calls,["https://www.sb24.com/"])


class StdioAcceptance(unittest.TestCase):
    def _run(self, output: Path, extra_env: dict[str, str] | None = None, profile: Path | None = None):
        profile = profile or (ACC / "profiles" / "fixture.json")
        env = os.environ.copy()
        env.update(extra_env or {})
        return subprocess.run([sys.executable, str(ACC / "runner.py"), "--profile", str(profile),
                               "--mode", "offline", "--output", str(output)], cwd=ROOT, env=env,
                              text=True, capture_output=True, timeout=60)

    def test_all_15_tools_over_real_sdk_stdio_twice(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "runs"
            first = self._run(output)
            self.assertEqual(first.returncode, 0, first.stderr)
            first_meta = json.loads(first.stdout)
            first_dir = output / "fixture" / first_meta["run_id"]
            report = json.loads((first_dir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(report["advertised_tool_count"], 15)
            self.assertEqual(report["summary"]["transport_ok"], 15)
            self.assertEqual(report["summary"]["attempted"], 15)
            self.assertEqual(report["summary"]["gold_pending"], 15)
            self.assertTrue(any("سلام" in json.dumps(row, ensure_ascii=False) for row in report["tools"]))
            first_response = report["tools"][0]["response"]
            first_payload = first_response["structuredContent"] or first_response["content"][0]
            first_tool_run = first_payload["data"]["run_id"]
            second = self._run(output)
            self.assertEqual(second.returncode, 0, second.stderr)
            second_meta = json.loads(second.stdout)
            self.assertNotEqual(first_meta["run_id"], second_meta["run_id"])
            second_report = json.loads((output / "fixture" / second_meta["run_id"] / "result.json").read_text(encoding="utf-8"))
            second_response = second_report["tools"][0]["response"]
            second_payload = second_response["structuredContent"] or second_response["content"][0]
            second_tool_run = second_payload["data"]["run_id"]
            self.assertNotEqual(first_tool_run, second_tool_run)
            self.assertTrue((first_dir / "evidence.zip").is_file())

    def test_same_runner_supports_third_synthetic_bank_profile(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "runs"
            result = self._run(output, profile=ACC / "profiles" / "third-synthetic-bank.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            meta = json.loads(result.stdout)
            report = json.loads((output / "third-synthetic-bank" / meta["run_id"] / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["transport_ok"], 15)
            self.assertEqual(report["advertised_tool_count"], 15)

    def test_one_tool_error_does_not_skip_other_tools(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "runs"
            run = self._run(output, {"FIXTURE_FAIL_TOOL":"search"})
            self.assertEqual(run.returncode, 1)
            meta = json.loads(run.stdout)
            report = json.loads((output / "fixture" / meta["run_id"] / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["attempted"], 15)
            self.assertEqual(report["summary"]["failed"], 1)
            self.assertEqual(report["tools"][-1]["tool"], "fx_faq")
            self.assertEqual(report["tools"][6]["semantic_status"], "FAIL")

    def _assert_report_artifacts(self, output: Path, bank_id: str, run_id: str):
        run_dir = output / bank_id / run_id
        self.assertTrue((run_dir / "result.json").is_file())
        self.assertTrue((run_dir / "invocations.jsonl").is_file())
        self.assertTrue((run_dir / "evidence.zip").is_file())

    def test_missing_tool_and_invalid_arguments_still_emit_complete_reports(self):
        for case in ("missing", "invalid"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                profile_path = root / "profile.json"
                profile = json.loads((ACC / "profiles" / "fixture.json").read_text(encoding="utf-8"))
                if case == "missing":
                    profile["tools"][0]["name"] = "fx_not_advertised"
                else:
                    profile["tools"][6]["arguments"] = {"query": 17}
                profile_path.write_text(json.dumps(profile), encoding="utf-8")
                output = root / "runs"
                run = self._run(output, profile=profile_path)
                self.assertEqual(run.returncode, 1, run.stderr)
                run_id = json.loads(run.stdout)["run_id"]
                self._assert_report_artifacts(output, "fixture", run_id)
                report = json.loads((output / "fixture" / run_id / "result.json").read_text(encoding="utf-8"))
                self.assertEqual(report["summary"]["expected"], 15)
                if case == "missing":
                    self.assertLess(report["summary"]["calls_started"], 15)
                else:
                    self.assertEqual(report["tools"][6]["status"], "FAIL")
                    self.assertEqual(report["tools"][6]["error"], "profile_arguments_do_not_match_tool_schema")
                self.assertTrue(all("semantic_status" in tool for tool in report["tools"]))

    def test_unresolved_dependency_is_blocked_and_reports_are_complete(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profile_path = root / "profile.json"
            profile = json.loads((ACC / "profiles" / "fixture.json").read_text(encoding="utf-8"))
            profile["tools"][2]["arguments"] = {"category_id":{"$ref":"missing_tool.result.id"}}
            profile_path.write_text(json.dumps(profile), encoding="utf-8")
            output = root / "runs"
            run = self._run(output, profile=profile_path)
            self.assertEqual(run.returncode, 3, run.stderr)
            run_id = json.loads(run.stdout)["run_id"]
            self._assert_report_artifacts(output, "fixture", run_id)
            report = json.loads((output / "fixture" / run_id / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["calls_started"], 14)
            self.assertEqual(report["summary"]["blocked"], 1)
            self.assertEqual(report["tools"][2]["status"], "BLOCKED_DEPENDENCY")
            self.assertTrue(all("semantic_status" in tool for tool in report["tools"]))

    def test_exhausted_budget_is_incomplete_and_reports_are_complete(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profile_path = root / "profile.json"
            profile = json.loads((ACC / "profiles" / "fixture.json").read_text(encoding="utf-8"))
            profile["server"]["deadline_seconds"] = 0.000001
            profile_path.write_text(json.dumps(profile), encoding="utf-8")
            output = root / "runs"
            run = self._run(output, profile=profile_path)
            self.assertEqual(run.returncode, 3, run.stderr)
            run_id = json.loads(run.stdout)["run_id"]
            self._assert_report_artifacts(output, "fixture", run_id)
            report = json.loads((output / "fixture" / run_id / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["calls_started"], 0)
            self.assertEqual(report["summary"]["not_run"], 15)
            self.assertTrue(all("semantic_status" in tool for tool in report["tools"]))

    def test_real_tool_timeout_emits_report_and_zip(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profile_path = root / "profile.json"
            profile = json.loads((ACC / "profiles" / "fixture.json").read_text(encoding="utf-8"))
            profile["server"]["tool_timeout_seconds"] = 0.05
            profile_path.write_text(json.dumps(profile), encoding="utf-8")
            output = root / "runs"
            run = self._run(output, {"FIXTURE_DELAY_TOOL":"search", "FIXTURE_DELAY_SECONDS":"0.2"}, profile=profile_path)
            self.assertEqual(run.returncode, 1, run.stderr)
            run_id = json.loads(run.stdout)["run_id"]
            self._assert_report_artifacts(output, "fixture", run_id)
            report = json.loads((output / "fixture" / run_id / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["calls_started"], 15)
            search = next(tool for tool in report["tools"] if tool["tool"] == "fx_search")
            self.assertEqual(search["error"], "TimeoutError")
            self.assertGreaterEqual(report["summary"]["failed"], 1)

    def test_unsupported_without_source_and_scope_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "runs"
            run = self._run(output, {"FIXTURE_UNSUPPORTED":"faq"})
            self.assertEqual(run.returncode, 1)
            meta = json.loads(run.stdout)
            report = json.loads((output / "fixture" / meta["run_id"] / "result.json").read_text(encoding="utf-8"))
            faq = report["tools"][-1]
            self.assertEqual(faq["status"], "FAIL")
            self.assertFalse(faq["assertions"][-1]["passed"])

    def test_startup_or_restart_failure_is_reported_without_claiming_acceptance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profile_path = root / "bad_process.json"
            profile = json.loads((ACC / "profiles" / "fixture.json").read_text(encoding="utf-8"))
            profile["server"]["command"] = str(root / "missing-executable")
            profile_path.write_text(json.dumps(profile), encoding="utf-8")
            output = root / "runs"
            result = self._run(output, profile=profile_path)
            self.assertEqual(result.returncode, 1)
            meta = json.loads(result.stdout)
            report = json.loads((output / "fixture" / meta["run_id"] / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["failed"], 0)
            self.assertIsNotNone(report["transport_error"])
            self.assertEqual(report["summary"]["attempted"], 0)
            self.assertEqual(report["summary"]["gold_pending"], 0)
            self._assert_report_artifacts(output, "fixture", meta["run_id"])

    def test_tourism_artifact_absence_is_not_reported_as_bank_failure(self):
        tourism = ACC / "profiles" / "tourism.json"
        result = self._run(Path(tempfile.mkdtemp()) / "runs", profile=tourism)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("bank_artifact_source_missing", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
