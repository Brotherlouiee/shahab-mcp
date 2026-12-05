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

ROOT = Path(__file__).resolve().parents[2]
ACC = ROOT / "mcp core" / "acceptance"


class SemanticChecks(unittest.TestCase):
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

    def test_tourism_artifact_absence_is_not_reported_as_bank_failure(self):
        tourism = ACC / "profiles" / "tourism.json"
        result = self._run(Path(tempfile.mkdtemp()) / "runs", profile=tourism)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("bank_artifact_source_missing", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
