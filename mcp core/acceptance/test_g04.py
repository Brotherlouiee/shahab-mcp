"""Regression and offline integration tests for the G04 20-question runner."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
G04 = ROOT / "g04"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(G04))
from g04_adapter import MCPStdioAdapter
from g04_runner import execute, read_json, server_config, tool_map
from g04_workflow import DependencyBlocked, WorkflowEngine, WorkflowError, resolve, validate_plan
from runner import load_profile


class G04ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = read_json(G04 / "tourism_20q_plan.json")
        cls.questions = read_json(G04 / "questions.json")
        cls.profile = load_profile(ROOT / "profiles" / "tourism-0.2.8.json")
        cls.contract = read_json(G04 / "tourism-0.2.8-owner-contract.json")
        cls.aliases = tool_map(cls.profile)
        cls.schemas = {row["name"]: row["inputSchema"] for row in cls.contract["tools"]}

    def test_fixed_plan_questions_tools_and_budgets(self):
        self.assertEqual(len(self.questions["questions"]), 20)
        self.assertEqual([q["id"] for q in self.questions["questions"]], [f"Q{i:02}" for i in range(1, 21)])
        self.assertEqual(len(self.aliases), 15)
        self.assertEqual(len(self.plan["question_to_call_ids"]), 20)
        checked = validate_plan(self.plan, self.questions, self.aliases, self.schemas, "live")
        self.assertEqual(checked["schema_validation"], "PASS")
        self.assertEqual(checked["tools_covered"], 15)

    def test_bad_budget_and_non_prior_dependency_are_rejected(self):
        bad = json.loads(json.dumps(self.plan))
        bad["budgets"]["max_calls_per_group"] = 16
        with self.assertRaisesRegex(WorkflowError, "fixed_limits"):
            validate_plan(bad, self.questions, self.aliases, self.schemas, "live")
        bad = json.loads(json.dumps(self.plan))
        selector = {"$select": {"from_call_id": "not-yet-run", "path": "items", "value_field": "id",
                                "match": {"contains": "نمونه"}}}
        bad["calls"][1]["arguments"]["live"] = {"page_id": selector}
        with self.assertRaisesRegex(WorkflowError, "prior_call"):
            validate_plan(bad, self.questions, self.aliases, self.schemas, "live")

    def test_selector_missing_ambiguous_and_normalized(self):
        spec = {"$select": {"from_call_id": "catalog", "path": "items", "value_field": "id",
                            "match": {"contains": "حساب جاری", "fields": ["title"]}}}
        with self.assertRaisesRegex(DependencyBlocked, "selector_missing"):
            resolve(spec, {"catalog": {"items": [{"title": "سپرده کوتاه", "id": "1"}]}})
        with self.assertRaisesRegex(DependencyBlocked, "selector_ambiguous"):
            resolve(spec, {"catalog": {"items": [{"title": "حساب جاري", "id": "1"},
                                                  {"title": "حساب جاری ویژه", "id": "2"}]}})
        self.assertEqual(resolve(spec, {"catalog": {"items": [{"title": "حساب جاري", "id": "1"}]}}), "1")

    def test_partial_not_found_unsupported_sdk_error_budget_and_deadline(self):
        class Adapter:
            tools = {}
            def __init__(self): self.sent = []
            async def call_tool(self, name, arguments):
                self.sent.append(name)
                if name == "sdk_error":
                    return {"transport_status": "SDK_ERROR", "is_error": True,
                            "error": "ProtocolError: fixture failure", "raw": {"error": "fixture failure"}}
                payload = {"partial": {"status": "partial"}, "missing": {"status": "not_found"},
                           "unsupported": {"status": "not_supported"}}[name]
                return {"transport_status": "RESPONSE_RECEIVED", "is_error": False,
                        "structured": payload, "raw": payload}
        import asyncio, time
        async def run():
            adapter = Adapter()
            plan = {"calls": [{"call_id": name, "tool": name, "group": name,
                               "question_ids": [], "arguments": {"live": {}}}
                              for name in ("partial", "missing", "unsupported", "sdk_error")]}
            result = await WorkflowEngine(max_calls=4, max_per_group=1, deadline_seconds=20).run(plan, adapter, "live")
            return adapter, result
        adapter, result = asyncio.run(run())
        self.assertEqual(adapter.sent, ["partial", "missing", "unsupported", "sdk_error"])
        self.assertEqual([x.get("business_status") for x in result["results"][:3]],
                         ["partial", "not_found", "not_supported"])
        self.assertEqual(result["results"][3]["status"], "SDK_ERROR")
        self.assertEqual(result["results"][3]["raw_response"], {"error": "fixture failure"})
        async def bounded():
            capped = Adapter()
            plan = {"calls": [{"call_id": str(i), "tool": "partial", "group": "same",
                               "question_ids": [], "arguments": {"live": {}}} for i in range(2)]}
            return capped, await WorkflowEngine(max_calls=2, max_per_group=1).run(plan, capped, "live")
        capped, bounded_result = asyncio.run(bounded())
        self.assertEqual(capped.sent, ["partial"])
        self.assertEqual(bounded_result["results"][1]["status"], "NOT_RUN")
        async def expired():
            stopped = Adapter()
            plan = {"calls": [{"call_id": "late", "tool": "partial", "group": "g",
                               "question_ids": [], "arguments": {"live": {}}}]}
            result = await WorkflowEngine(deadline_seconds=1).run(plan, stopped, "live", time.monotonic()-2)
            return stopped, result
        stopped, expired_result = asyncio.run(expired())
        self.assertEqual(stopped.sent, [])
        self.assertEqual(expired_result["results"][0]["status"], "NOT_RUN")

    def test_live_preflight_fails_closed_before_files_or_transport(self):
        from g04_runner import _live_preflight
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            with self.assertRaisesRegex(WorkflowError, "external_egress_control_not_confirmed"):
                _live_preflight(profile_path=base/"profile.json", plan={}, plan_sha="x",
                    contract_path=base/"contract.json", approval_path=base/"approval.json",
                    egress_path=base/"egress.json", owner_egress_controlled=False,
                    bank_root=base/"bank", bank_python=base/"python.exe")

    def test_reusable_engine_with_real_adapter_on_small_synthetic_live_plan(self):
        async def run():
            fixture_profile = load_profile(ROOT / "profiles" / "fixture.json")
            command, args, cwd, env, aliases = server_config(
                fixture_profile, mode="offline", bank_root=None, bank_python=None,
                run_dir=Path(tempfile.gettempdir()) / "g04-reusable-small-plan", fixture_profile=fixture_profile)
            adapter = MCPStdioAdapter(command=command, args=args, cwd=cwd, env=env, tool_aliases=aliases)
            await adapter.start()
            try:
                small_plan = {"calls": [{"call_id": "one", "tool": "categories", "group": "reuse",
                                         "question_ids": [], "arguments": {"live": {}, "offline": {}}}]}
                result = await WorkflowEngine(max_calls=1, max_per_group=1, deadline_seconds=30,
                                              call_timeout_seconds=10).run(small_plan, adapter, "live")
                self.assertEqual(result["attempted"], 1)
                self.assertEqual(result["results"][0]["status"], "RESPONSE_RECEIVED")
            finally:
                await adapter.close()
        import asyncio
        asyncio.run(run())

    def test_live_synthetic_execution_uses_same_plan_without_bank_claim(self):
        async def run(out):
            fixture_profile = load_profile(ROOT / "profiles" / "fixture.json")
            command, args, cwd, env, aliases = server_config(
                fixture_profile, mode="offline", bank_root=None, bank_python=None, run_dir=out, fixture_profile=fixture_profile)
            adapter = MCPStdioAdapter(command=command, args=args, cwd=cwd, env=env, tool_aliases=aliases)
            await adapter.start()
            try:
                return await execute(plan=self.plan, questions=self.questions, adapter=adapter,
                    mode="live", output=out, profile_meta={},
                    contract_meta={"contract_sha256": "synthetic-test", "project_version": "test", "core_version": "test"},
                    synthetic_live_test=True)
            finally:
                await adapter.close()
        with tempfile.TemporaryDirectory(prefix="g04-synthetic-live-") as temp:
            report = __import__("asyncio").run(run(Path(temp) / "run"))
            self.assertEqual(report["mode"], "live")
            self.assertEqual(report["result_kind"], "NOT_A_BANK_RESULT")
            self.assertEqual(report["semantic_acceptance"], "GOLD_PENDING")
            self.assertGreater(report["budget"]["actual_calls"], 0)
            self.assertEqual(report["network"]["bank_http_requests"], 0)

    def test_actual_stdio_fixture_emits_traceable_synthetic_package(self):
        with tempfile.TemporaryDirectory(prefix="G04 پذیرش ") as temp:
            out = Path(temp) / "run"
            cmd = [sys.executable, "-B", str(G04 / "g04_runner.py"),
                   "--plan", str(G04 / "tourism_20q_plan.json"),
                   "--questions", str(G04 / "questions.json"),
                   "--profile", str(ROOT / "profiles" / "tourism-0.2.8.json"),
                   "--contract", str(G04 / "tourism-0.2.8-owner-contract.json"),
                   "--mode", "offline", "--output", str(out)]
            proc = subprocess.run(cmd, cwd=ROOT.parents[1], text=True, capture_output=True, timeout=90)
            self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
            self.assertTrue(proc.stdout.isascii(), proc.stdout)
            result = read_json(out / "result.json")
            self.assertEqual(result["result_kind"], "NOT_A_BANK_RESULT")
            self.assertEqual(result["semantic_acceptance"], "GOLD_PENDING")
            self.assertIsNone(result["semantic_scores"])
            self.assertEqual(len(result["questions"]), 20)
            self.assertEqual(result["budget"]["actual_calls"], 23)
            self.assertEqual(len({x["tool"] for x in result["calls"]}), 15)
            call_ids = {x["call_id"] for x in result["calls"]}
            self.assertTrue(all(set(q["call_ids"]) <= call_ids for q in result["questions"]))
            self.assertTrue(all(q["score"] is None for q in result["questions"]))
            with zipfile.ZipFile(out / "evidence.zip") as zf:
                self.assertIsNone(zf.testzip())
                members = {Path(x).name for x in zf.namelist()}
                self.assertTrue({"questions.json", "plan.json", "result.json", "invocations.jsonl",
                                 "report.md", "MANIFEST_SHA256.txt", "contract.json"} <= members)
                manifest = zf.read("MANIFEST_SHA256.txt").decode("utf-8").splitlines()
                for line in manifest:
                    digest, name = line.split("  ", 1)
                    self.assertEqual(hashlib.sha256(zf.read(name)).hexdigest(), digest, name)


if __name__ == "__main__":
    unittest.main()
