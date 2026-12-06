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
from g04_workflow import DependencyBlocked, WorkflowEngine, WorkflowError, canonical, resolve, sha256, validate_plan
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

    def test_owner_capture_replay_proves_old_selector_repairs_without_new_network(self):
        replay=read_json(G04/"replay-owner-capture.json")
        self.assertEqual(replay["fixture_kind"],"OWNER_CAPTURE_REPLAY_EXTRACT")
        self.assertEqual(replay["source_archive_sha256"],"be872e2a5df96f8379e68b55955768f2ba8df546bb9d4349b5b411e2462b6a5a")
        services=replay["calls"]["services_catalog"]["data"]["services"]
        docs=replay["calls"]["documents_catalog"]["data"]["documents"]
        specs={
            "normal":{"aliases":["سپرده کوتاه مدت عادی"],"family_id":"deposits","service_type":"deposit_product"},
            "special":{"aliases":["سپرده کوتاه مدت ویژه"],"family_id":"deposits","service_type":"deposit_product"},
            "long":{"aliases":["سپرده بلندمدت"],"family_id":"deposits","service_type":"deposit_product"},
            "repair":{"aliases":["تعمیر و بازسازی مسکن"],"family_id":"loans","service_type":"loan_product"}}
        selected={}
        for name,match in specs.items():
            selected[name]=resolve({"$select":{"from_call_id":"capture","path":"data.services","value_field":"service_id","match":{"fields":["title","link_text"],**match}}},{"capture":{"data":{"services":services}}})
        self.assertEqual(len(set(selected.values())),4)
        account=resolve({"$select":{"from_call_id":"capture","path":"data.documents","value_field":"document_id","match":{"fields":["title"],"exact":"برگ درخواست افتتاح حساب.pdf"}}},{"capture":{"data":{"documents":docs}}})
        fx=resolve({"$select":{"from_call_id":"capture","path":"data.documents","value_field":"document_id","match":{"fields":["title"],"exact":"برگ درخواست افتتاح حساب سپرده ارزی.pdf"}}},{"capture":{"data":{"documents":docs}}})
        self.assertNotEqual(account,fx)
        self.assertEqual(len(replay["historical_call_statuses"]),23)
        self.assertEqual(sum(r["status"]=="DEPENDENCY_BLOCKED" for r in replay["historical_call_statuses"]),7)
        self.assertEqual(replay["calls"]["sitemap"]["data"]["nodes"][0]["node_type"],"category")
        self.assertEqual(len(replay["calls"]["categories"]["data"]["categories"]),3)

    def test_live_launcher_splats_arguments_to_python_argv(self):
        launcher=(G04/"Run-G04-20Q.ps1").read_text(encoding="utf-8-sig")
        self.assertIn("$pythonArgs += @('--run-id',$RunId,'--bank-project-root'", launcher)
        self.assertNotIn("$args += @('--bank-project-root'", launcher)

    def test_selector_uses_exact_alias_family_and_trace(self):
        spec={"$select":{"from_call_id":"catalog","path":"data.services","value_field":"service_id",
            "match":{"fields":["title"],"aliases":["سپرده کوتاه‌مدت عادی"],"family_id":"deposits","service_type":"deposit_product"}}}
        rows={"catalog":{"data":{"services":[
            {"title":"سپرده کوتاه مدت عادی","service_id":"normal","family_id":"deposits","service_type":"deposit_product"},
            {"title":"سپرده کوتاه مدت ویژه","service_id":"special","family_id":"deposits","service_type":"deposit_product"}]}}}
        trace=[]
        self.assertEqual(resolve(spec,rows,trace),"normal")
        self.assertEqual(trace[0]["selected_id"],"normal")
        with self.assertRaisesRegex(DependencyBlocked,"negative_index"):
            resolve({"$select":{"from_call_id":"catalog","path":"data.services.-1","value_field":"service_id","match":{"contains":"عادی"}}},rows)

    def test_selector_missing_ambiguous_and_normalized(self):
        spec = {"$select": {"from_call_id": "catalog", "path": "items", "value_field": "id",
                            "match": {"contains": "حساب جاری", "fields": ["title"]}}}
        with self.assertRaisesRegex(DependencyBlocked, "selector_missing"):
            resolve(spec, {"catalog": {"items": [{"title": "سپرده کوتاه", "id": "1"}]}})
        with self.assertRaisesRegex(DependencyBlocked, "selector_ambiguous"):
            resolve(spec, {"catalog": {"items": [{"title": "حساب جاري", "id": "1"},
                                                  {"title": "حساب جاری ویژه", "id": "2"}]}})
        self.assertEqual(resolve(spec, {"catalog": {"items": [{"title": "حساب جاري", "id": "1"}]}}), "1")

    def test_engine_timeout_exception_oversize_and_blocked_dependency_are_isolated(self):
        import asyncio
        class Adapter:
            tools={}
            async def call_tool(self,name,args):
                if name=="timeout": await asyncio.sleep(.05)
                if name=="raise": raise RuntimeError("fixture exception")
                if name=="oversize": return {"structured":{"data":{"payload":"x"*200}},"raw":{"payload":"x"*200},"transport_status":"RESPONSE_RECEIVED"}
                return {"structured":{"status":"not_found","data":{"items":[]}},"raw":{"status":"not_found"},"transport_status":"RESPONSE_RECEIVED"}
        async def run():
            plan={"calls":[{"call_id":n,"tool":n,"group":"g","question_ids":[],"arguments":{"live":{}}} for n in ("timeout","raise","oversize","missing")]}
            plan["calls"].append({"call_id":"dependent","tool":"ok","group":"g","question_ids":[],"arguments":{"live":{"id":{"$select":{"from_call_id":"missing","path":"data.items","value_field":"id","match":{"exact":"x","fields":["id"]}}}}}})
            result=await WorkflowEngine(max_calls=5,max_per_group=5,deadline_seconds=2,call_timeout_seconds=.01,max_response_bytes=100).run(plan,Adapter(),"live")
            return result
        r=asyncio.run(run()); rows={x["call_id"]:x for x in r["results"]}
        self.assertEqual(rows["timeout"]["status"],"TIMEOUT")
        self.assertEqual(rows["raise"]["status"],"SDK_ERROR")
        self.assertEqual(rows["oversize"]["status"],"RESPONSE_OVERSIZE")
        self.assertNotIn("structured",rows["oversize"])
        self.assertIsNotNone(rows["oversize"]["structured_sha256"])
        self.assertEqual(rows["dependent"]["status"],"DEPENDENCY_BLOCKED")

    def test_plan_rejects_missing_schema_and_over_49_r1_cap(self):
        missing=dict(self.schemas); missing.pop(next(iter(missing)))
        with self.assertRaisesRegex(WorkflowError,"input_schema_missing"):
            validate_plan(self.plan,self.questions,self.aliases,missing,"live")
        bad=json.loads(json.dumps(self.plan));bad["budgets"]["max_calls"]=50
        with self.assertRaisesRegex(WorkflowError,"plan_call_budget_invalid"):
            validate_plan(bad,self.questions,self.aliases,self.schemas,"live")

    def test_news_window_top_five_topic_date_and_source_provenance(self):
        from g04_runner import _question_statuses
        anchor="2026-12-06T12:00:00+00:00"
        def item(day,title,*,url=None,source_sha="sha-news",observed=None,summary="خدمات حساب و تسهیلات"):
            return {"published_at":day,"date_verified":True,"title":title,"summary":summary,"url":url or "https://example.invalid/news/"+str(day),"source_sha256":source_sha,"observed_at":observed}
        q18_rows=[item(d,"خبر خدمات "+d,observed=anchor) for d in ("2026-12-06","2026-12-05","2026-12-04","2026-12-03","2026-12-02","2026-12-01")]
        q18_rows += [item("not-a-date","خبر تاریخ نامعتبر"),item("2026-12-07","خبر آینده")]
        q19_rows=[item("2026-12-06","تسهیلات امروز"),item("2026-11-07","حساب مرز آغاز"),item("2026-11-06","سپرده خارج پنجره"),item("2026-11-20","خبر عمومی بدون موضوع",summary="اطلاعیهٔ عمومی"),item("2026-12-07","تسهیلات آینده"),item("bad-date","سپرده نامعتبر")]
        calls=[]
        for call_id,rows,status in (("latest_news",q18_rows,"RESPONSE_RECEIVED"),("news_page_2",[],"NOT_RUN"),("news_last_30_days",q19_rows,"RESPONSE_RECEIVED"),("news_last_30_days_page_2",[],"NOT_RUN")):
            calls.append({"plan_call_id":call_id,"call_id":"run-news:"+call_id,"status":status,"call_kind":"conditional" if "page_2" in call_id else "required","business_status":"ok","structured":{"data":{"news":rows,"next_page_token":None},"sources":[{"url":"https://example.invalid/news","sha256":"source-index-sha"}],"observed_at":anchor}})
        qrecords=_question_statuses(self.questions,self.plan,calls,"live",anchor)
        q18=next(q for q in qrecords if q["id"]=="Q18"); q19=next(q for q in qrecords if q["id"]=="Q19")
        self.assertEqual(q18["news_filter"]["selected_count"],5)
        self.assertEqual(q18["news_filter"]["invalid_date_excluded"],1)
        self.assertEqual(q18["news_filter"]["future_date_excluded"],1)
        chosen18=[x["value"] for x in q18["evidence_fields"] if x["path"].startswith("derived.news.") and x["path"].endswith("published_at")]
        self.assertEqual(chosen18,["2026-12-06","2026-12-05","2026-12-04","2026-12-03","2026-12-02"])
        self.assertEqual(q18["news_filter"]["pagination_status"],"STOPPED_NO_TOKEN")
        self.assertEqual(q19["news_filter"]["window_start_utc"],"2026-11-07")
        self.assertEqual(q19["news_filter"]["window_end_utc"],"2026-12-06")
        self.assertEqual(q19["news_filter"]["selected_count"],2)
        self.assertEqual(q19["news_filter"]["invalid_date_excluded"],1)
        self.assertEqual(q19["news_filter"]["future_date_excluded"],1)
        self.assertTrue(any("topic_selection_rule" in x["path"] for x in q19["evidence_fields"]))
        for q in (q18,q19):
            news_fields=[x for x in q["evidence_fields"] if x["path"].startswith("derived.news.")]
            self.assertTrue(news_fields)
            self.assertTrue(all(x["verification"]=="reported_unverified" for x in news_fields))
            self.assertTrue(all(x["source_url"] and x["source_sha256"] and x["observed_at"] for x in news_fields if x["path"].endswith("published_at")))
            self.assertIn("not a completeness claim",q["news_filter"]["coverage"])

    def test_application_only_preflight_is_fresh_plan_bound_and_fail_closed(self):
        from datetime import datetime, timezone
        from unittest.mock import patch
        from g04_runner import _live_preflight
        from contract_capture import validate_capture
        profile_path=ROOT/"profiles"/"tourism-0.2.8.json"; contract_path=G04/"tourism-0.2.8-owner-contract.json"
        profile=load_profile(profile_path); captured=validate_capture(contract_path,profile_path)
        profile_sha=hashlib.sha256(profile_path.read_bytes()).hexdigest(); contract_file_sha=hashlib.sha256(contract_path.read_bytes()).hexdigest()
        plan_sha=sha256(canonical(self.plan)); run_id="g04-owner-live-r1-unit-approval"; approval_id="owner-approved-unit-1"
        domains=sorted(profile.get("official_domains",[]))
        approval={"schema_version":1,"owner_approved":True,"baseline":self.plan["baseline"],"plan_sha256":plan_sha,"question_set_sha256":self.plan["question_set_sha256"],"profile_sha256":profile_sha,"contract_sha256":captured["contract_sha256"],"contract_file_sha256":contract_file_sha,"max_mcp_calls":len(self.plan["calls"]),"max_calls_per_group":15,"deadline_seconds":600,"call_timeout_seconds":30,"max_response_bytes":1048576,"max_retries":0,"allowed_domains":domains,"allowed_http_methods":["GET"],"tls_required":True,"external_egress_control_confirmed":False,"run_id":run_id,"owner_application_only_exception":True,"approval_id":approval_id,"approved_at_utc":datetime.now(timezone.utc).isoformat()}
        egress={"status":"OWNER_APPROVED_APPLICATION_ONLY","external_egress_control_confirmed":False,"approval_id":approval_id,"plan_sha256":plan_sha,"run_id":run_id,"control_id":"synthetic-unit-control","limitation":"unit test only; no external egress control is asserted","retry_limitation":"Core internal retry may occur; HTTP request count is unknown","allowed_domains":domains,"allowed_methods":["GET"],"tls_only":True}
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp); ap=base/"approval.json"; ep=base/"egress.json"; ap.write_text(json.dumps(approval),encoding="utf-8");ep.write_text(json.dumps(egress),encoding="utf-8")
            with patch("g04_runner._installed_identity",return_value={"sdk":"2.3.0"}):
                result=_live_preflight(profile_path=profile_path,plan=self.plan,plan_sha=plan_sha,contract_path=contract_path,approval_path=ap,egress_path=ep,owner_egress_controlled=False,bank_root=base,bank_python=base/"python.exe",run_id=run_id)
                self.assertEqual(result[2]["egress_status"],"OWNER_APPROVED_APPLICATION_ONLY")
                self.assertIs(result[2]["external_egress_control_confirmed"],False)
                approval["plan_sha256"]="stale-plan"; ap.write_text(json.dumps(approval),encoding="utf-8")
                with self.assertRaisesRegex(WorkflowError,"live_approval_mismatch:plan_sha256"):
                    _live_preflight(profile_path=profile_path,plan=self.plan,plan_sha=plan_sha,contract_path=contract_path,approval_path=ap,egress_path=ep,owner_egress_controlled=False,bank_root=base,bank_python=base/"python.exe",run_id=run_id)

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
            with self.assertRaises(FileNotFoundError):
                _live_preflight(profile_path=base/"profile.json", plan={}, plan_sha="x",
                    contract_path=base/"contract.json", approval_path=base/"approval.json",
                    egress_path=base/"egress.json", owner_egress_controlled=False,
                    bank_root=base/"bank", bank_python=base/"python.exe",run_id="fresh-test-run")

    def test_full_cli_synthetic_live_uses_approved_plan_args_without_bank(self):
        import contextlib,io
        with tempfile.TemporaryDirectory(prefix="G04 synthetic-live ") as temp:
            out=Path(temp)/"اجرای آزمون"
            stdout=io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code=__import__("g04_runner").main(["--plan",str(G04/"tourism_20q_plan.json"),
                    "--questions",str(G04/"questions.json"),"--profile",str(ROOT/"profiles"/"tourism-0.2.8.json"),
                    "--contract",str(G04/"tourism-0.2.8-owner-contract.json"),"--mode","live",
                    "--synthetic-live-test","--output",str(out)])
            self.assertEqual(code,0)
            self.assertTrue(stdout.getvalue().isascii())
            result=read_json(out/"result.json")
            self.assertEqual(result["result_kind"],"NOT_A_BANK_RESULT")
            self.assertEqual(result["mode"],"live")
            self.assertEqual(result["budget"]["actual_calls"],42)
            self.assertEqual(sum(x.get("call_kind")=="conditional" and x.get("status")=="NOT_RUN" for x in result["calls"]),2)
            self.assertEqual(result["network"]["bank_http_requests"],0)
            self.assertEqual(result["semantic_acceptance"],"GOLD_PENDING")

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
            self.assertEqual(result["budget"]["actual_calls"], 42)
            self.assertEqual(len({x["tool"] for x in result["calls"]}), 15)
            self.assertEqual(len(result["calls"]), len(self.plan["calls"]))
            self.assertEqual(sum(x.get("attempted",False) for x in result["calls"]), 42)
            self.assertEqual(sum(x.get("call_kind")=="conditional" and x.get("status")=="NOT_RUN" for x in result["calls"]), 2)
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
