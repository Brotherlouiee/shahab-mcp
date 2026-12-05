"""E2E coverage for the deterministic offline Full suite planner."""
from __future__ import annotations

import asyncio
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import json

import full_suite


class FullSuiteTests(unittest.TestCase):
    def test_plan_is_deterministic_pinned_and_batched(self):
        first, second = full_suite.build_plan(), full_suite.build_plan()
        self.assertEqual(first, second)
        self.assertEqual(first["planned"], 225)
        self.assertEqual(first["counts"], {"applicable": 108, "not_applicable": 42, "blocked": 75})
        self.assertEqual(first["classification_counts"], {"READY": 108, "NOT_APPLICABLE": 42,
                         "BLOCKED_CONTRACT": 75, "BLOCKED_INPUT": 0, "BLOCKED_DEPENDENCY": 0})
        self.assertEqual(len(first["batches"]), 15)
        self.assertTrue(all(b["size"] <= 15 for b in first["batches"]))
        self.assertTrue(all(b["call_budget"] <= 15 for b in first["batches"]))
        self.assertTrue(all(set(row["criteria_ids"]) <= set(first["criteria_catalog"])
                            for row in first["scenarios"]))
        self.assertEqual(len(first["criteria_catalog"]), 633)
        self.assertEqual(first["plan_sha256"], second["plan_sha256"])
        self.assertIn("tool_acceptance_plan", first["sources"])

    def test_missing_028_contract_is_explicit_and_known_refs_are_ready(self):
        plan = full_suite.build_plan()
        blocked = [r for r in plan["scenarios"] if r["status"] == "blocked"]
        self.assertEqual(len(blocked), 75)
        self.assertTrue(all(r["classification"] == "BLOCKED_CONTRACT" and "0.2.3" in r["reason"] for r in blocked))
        self.assertEqual(sum(r["status"] == "applicable" and r["scenario_class"] == "dependent_call" for r in plan["scenarios"]), 8)
        self.assertTrue(all(r["gold_status"] == "GOLD_PENDING" for r in plan["scenarios"]))

    def test_e2e_runs_only_offline_fixture_and_marks_semantics_pending(self):
        plan = full_suite.build_plan(); full_suite.validate_plan(plan)
        with tempfile.TemporaryDirectory() as temp:
            result = asyncio.run(full_suite._run_fixture(plan, Path(temp)))
            self.assertEqual(result["fixture_calls"], 128)
            self.assertEqual(len(result["results"]), 108)
            self.assertEqual((result["planned"], result["applicable"], result["scenarios_attempted"], result["attempted"],
                              result["succeeded"], result["failed"], result["blocked"], result["not_applicable"], result["not_run"]),
                             (225, 108, 108, 128, 108, 0, 75, 42, 0))
            self.assertTrue(all(r["fixture_only"] for r in result["results"]))
            self.assertTrue(all(r["criteria_status"] == "GOLD_PENDING" for r in result["results"]))
            self.assertEqual(result["live_requests"], 0)
            self.assertEqual(result["reference_requests"], 0)
            self.assertFalse(result["real_banks_executed"])
            self.assertTrue((Path(temp) / "result.json").exists())
            self.assertTrue((Path(temp) / "invocations.jsonl").exists())
            self.assertTrue((Path(temp) / "report.md").exists())
            manifest = (Path(temp) / "MANIFEST_SHA256.txt").read_text(encoding="utf-8")
            self.assertEqual(len(manifest.strip().splitlines()), 4)

    def test_tampering_or_source_drift_rejected(self):
        plan = full_suite.build_plan(); plan["scenarios"][0]["tool"] = "wrong"
        with self.assertRaisesRegex(ValueError, "plan_digest_mismatch"):
            full_suite.validate_plan(plan)
        unsigned = dict(plan); unsigned.pop("plan_sha256", None)
        plan["plan_sha256"] = full_suite.sha(full_suite.canonical(unsigned))
        with self.assertRaisesRegex(ValueError, "plan_content_not_equal"):
            full_suite.validate_plan(plan)

    def test_live_mode_rejects_fixture_flag_before_any_dispatch(self):
        plan = full_suite.build_plan()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp); plan_path = path / "plan.json"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            result = subprocess.run([sys.executable, str(full_suite.ACCEPTANCE / "full_suite.py"),
                "run", "--plan", str(plan_path), "--output", str(path / "out"), "--mode", "live",
                "--fixture-only", "--baseline", "saman", "--approval-file", str(path / "approval.json"),
                "--bank-project-root", str(path), "--bank-python", sys.executable, "--owner-egress-controlled", "YES"],
                capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertIn("live_requires_baseline_approval_owner_paths", result.stderr)
            self.assertFalse((path / "out").exists())

    def test_live_approval_mismatch_fails_before_owner_process_start(self):
        plan = full_suite.build_plan()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "approval.json"; path.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "live_approval_mismatch:schema_version"):
                full_suite.validate_live_approval(plan, path, "saman", Path(temp), Path(sys.executable))

    def test_shared_full_dispatch_path_has_guarded_fixture_only_live_probe(self):
        plan = full_suite.build_plan()
        test_config = {"synthetic_test_only": True, "baseline": "saman", "budget": 128,
                       "deadline_seconds": 300, "approval_id": "test-only"}
        with tempfile.TemporaryDirectory() as temp, patch.dict("os.environ", {"SHAHAB_ACCEPTANCE_TEST_ONLY_FULL_LIVE_FIXTURE": "YES"}):
            result = asyncio.run(full_suite._run_fixture(plan, Path(temp), live_config=test_config))
        self.assertEqual(result["execution_mode"], "synthetic_live_path_test")
        self.assertFalse(result["real_banks_executed"])
        self.assertEqual(result["live_mcp_calls"], 0)
        self.assertGreater(result["synthetic_fixture_calls"], 0)
        self.assertTrue(all(row["status"] == "NOT_A_BANK_RESULT" and row["fixture_only"] for row in result["results"]))

    def test_one_tool_error_does_not_skip_later_scenarios(self):
        plan = full_suite.build_plan()
        with tempfile.TemporaryDirectory() as temp, patch.dict("os.environ", {"FIXTURE_FAIL_TOOL": "search"}):
            result = asyncio.run(full_suite._run_fixture(plan, Path(temp)))
        self.assertEqual(result["attempted"], 128)
        self.assertEqual(result["failed"], 2)
        self.assertEqual(result["succeeded"], 106)
        self.assertEqual(result["not_run"], 0)
        search_rows = [row for row in result["results"] if row["tool"].endswith("_search")]
        errors = [row for row in search_rows if row["status"] == "FIXTURE_ERROR"]
        self.assertEqual(len(errors), 2)
        self.assertEqual(len(search_rows), 6)
        self.assertEqual(sum(row["status"] == "FIXTURE_SCENARIO_PASS" for row in search_rows), 2)
        self.assertEqual(sum(row["status"] == "EXPECTED_REJECTION_PASS" for row in search_rows), 2)
        self.assertTrue(all(row["status"] == "FIXTURE_ERROR" for row in errors))
        self.assertTrue(all(row["transport_status"] == "PASS" for row in errors))
        self.assertTrue(all(row["business_status"] == "ERROR" for row in errors))

    def test_resume_skips_completed_and_marks_in_progress_as_uncertain_without_retry(self):
        plan = full_suite.build_plan()
        applicable = [r for r in plan["scenarios"] if r["status"] == "applicable"]
        completed = applicable[0]
        interrupted = next(r for r in applicable if r["scenario_id"] == "saman:valid_smoke:search")
        prior_outputs = {"sitemap": {"status":"ok","data":{"nodes":[{"node_id":"fixture-node"}]}},
                         "categories": {"status":"ok","data":{"categories":[{"category_id":"fixture-category"}]}},
                         "pages": {"status":"ok","data":{"pages":[{"page_id":"fixture-page"}]}},
                         "services": {"status":"ok","data":{"services":[{"service_id":"fixture-service"}]}},
                         "documents": {"status":"ok","data":{"documents":[{"document_id":"fixture-document"}]}}}
        prior = {"scenario_id": completed["scenario_id"], "batch_id": "saman:valid_smoke",
                 "baseline": completed["baseline"], "tool": completed["tool"],
                 "arguments": completed["arguments"], "status": "FIXTURE_SCENARIO_PASS", "fixture_only": True, "call_count": 1,
                 "transport_status": "PASS", "business_status": "FIXTURE_ONLY",
                 "evidence_status": "SYNTHETIC_NO_SOURCE", "semantic_status": "GOLD_PENDING",
                 "criteria_status": "GOLD_PENDING", "response_sha256": "a" * 64,
                 "dependency_outputs": prior_outputs}
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            (output / "checkpoint.json").write_text(json.dumps({"schema_version": 1,
                "plan_sha256": plan["plan_sha256"], "results": [prior],
                "in_progress": [interrupted["scenario_id"]]}), encoding="utf-8")
            result = asyncio.run(full_suite._run_fixture(plan, output, resume=True))
            self.assertEqual(result["attempted"], 128)
            self.assertEqual(result["succeeded"], 107)
            self.assertEqual(result["uncertain_not_retried"], 1)
            self.assertEqual(result["not_run"], 0)
            ids = [row["scenario_id"] for row in result["results"]]
            self.assertEqual(len(ids), len(set(ids)))
            uncertain = [row for row in result["results"] if row["status"] == "INTERRUPTED_UNKNOWN"]
            self.assertEqual([row["scenario_id"] for row in uncertain], [interrupted["scenario_id"]])


if __name__ == "__main__":
    unittest.main()
