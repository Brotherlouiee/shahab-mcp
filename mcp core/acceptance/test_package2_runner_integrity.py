"""Regression tests for the production package-2 evaluator, not toy predicates."""
from __future__ import annotations
import hashlib
import io
import json
import re
import tempfile
from types import SimpleNamespace
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import package2_runner as runner


def fake_suite(name: str, ids: set[str], status: str = "PASS") -> dict:
    rows=[{"suite":name,"id":i,"status":status,"started":True,"subtests":[]} for i in sorted(ids)]
    counts=Counter(runner.canonical_status(r["status"]) for r in rows)
    keys=("PASS","FAIL","ERROR","SKIP","EXPECTED_FAILURE","UNEXPECTED_SUCCESS","NOT_RUN","RUNNING","UNRECORDED","UNKNOWN")
    return {"suite":name,"status":"PASS","planned":len(rows),"started":len(rows),"completed":len(rows),"counts":{**{k:counts.get(k,0) for k in keys},"OTHER":0},"test_rows":rows,"return_code":0,"validation_errors":[],"raw_log_bytes":1,"raw_log_sha256":"0"*64}


def all_evidence():
    ids={"acceptance":set(),"installed_core_runtime":set()}
    for pairs in runner.EV_REQUIRED.values():
        for suite,tid in pairs: ids[suite].add(tid)
    ids["acceptance"].add(runner.EV_G5_TEST[1])
    reports={n:fake_suite(n,s) for n,s in ids.items()}
    return ids,reports


class Package2RunnerIntegrityTests(unittest.TestCase):
    def test_all_required_pass(self):
        _,reports=all_evidence()
        for eid,required in runner.EV_REQUIRED.items():
            self.assertEqual(runner._status_for(required,reports)[0],"PASS_OFFLINE",eid)
        self.assertEqual(runner._status_for(runner.EV_REQUIRED["EV08"],reports)[0],"PASS_OFFLINE")
        # Both accepted terminal spellings use the same production normalizer.
        suite,tid=next(iter(runner.EV_REQUIRED["EV01"]))
        next(r for r in reports[suite]["test_rows"] if r["id"]==tid)["status"]="OK"
        self.assertEqual(runner._status_for(runner.EV_REQUIRED["EV01"],reports)[0],"PASS_OFFLINE")
        _,reports=all_evidence()
        baseline={"ok":True}; identity={"version":runner.EXPECTED_VERSION}
        # A synthetic all-pass report must also provide the Windows PowerShell
        # gate evidence when this regression itself runs on Windows CI.
        with patch.dict("os.environ", {"SHAHAB_PACKAGE2_PS51":"PASS", "SHAHAB_PACKAGE2_PS7":"PASS"}):
            report=runner.make_report(Path("."),baseline,identity,reports["acceptance"],reports["installed_core_runtime"],"now")
            self.assertEqual(runner.official_status(report),"PASS_OFFLINE_REMEDIATION")
            self.assertEqual(runner.official_exit_code(report),0)

    def test_skip_fails_in_each_suite(self):
        for suite,ev in (("acceptance","EV01"),("installed_core_runtime","EV01")):
            with self.subTest(suite=suite):
                _,reports=all_evidence(); required=runner.EV_REQUIRED[ev]; target=next(i for s,i in required if s==suite)
                reports[suite]=fake_suite(suite,{r["id"] for r in reports[suite]["test_rows"]})
                next(r for r in reports[suite]["test_rows"] if r["id"]==target)["status"]="SKIP"
                reports[suite]["counts"]["PASS"]-=1; reports[suite]["counts"]["SKIP"]+=1
                self.assertEqual(runner._status_for(required,reports)[0],"FAIL")

    def test_missing_running_unknown_and_expected_failure_fail(self):
        for status in ("RUNNING","UNRECORDED","MYSTERY","EXPECTED_FAILURE","NOT_RUN"):
            with self.subTest(status=status):
                _,reports=all_evidence(); suite,tid=next(iter(runner.EV_REQUIRED["EV01"]))
                next(r for r in reports[suite]["test_rows"] if r["id"]==tid)["status"]=status
                self.assertEqual(runner._status_for(runner.EV_REQUIRED["EV01"],reports)[0],"FAIL")
        _,reports=all_evidence(); suite,tid=next(iter(runner.EV_REQUIRED["EV01"]))
        reports[suite]["test_rows"]=[r for r in reports[suite]["test_rows"] if r["id"]!=tid]
        reports[suite]["planned"]-=1; reports[suite]["started"]-=1; reports[suite]["completed"]-=1; reports[suite]["counts"]["PASS"]-=1
        self.assertEqual(runner._status_for(runner.EV_REQUIRED["EV01"],reports)[0],"FAIL")

    def test_fail_error_subtest_and_unexpected_success_fail(self):
        class CallbackProbe(unittest.TestCase):
            def test_success(self): pass
            def test_subtest_failure(self):
                with self.subTest(case="negative"):
                    self.fail("subtest must propagate to parent")
            @unittest.expectedFailure
            def test_expected_failure(self): self.fail("expected failure is not a pass")
            @unittest.expectedFailure
            def test_unexpected_success(self): pass
            @unittest.skip("skip is not a pass")
            def test_skip(self): pass
        suite=unittest.TestSuite(CallbackProbe(name) for name in (
            "test_success","test_subtest_failure","test_expected_failure","test_unexpected_success","test_skip"))
        actual,raw=runner._run_structured(suite,"acceptance",io.StringIO())
        observed={r["id"].rsplit(".",1)[-1]:r["status"] for r in actual["test_rows"]}
        self.assertEqual(observed["test_success"],"PASS")
        self.assertEqual(observed["test_subtest_failure"],"FAIL")
        self.assertEqual(observed["test_expected_failure"],"EXPECTED_FAILURE")
        self.assertEqual(observed["test_unexpected_success"],"UNEXPECTED_SUCCESS")
        self.assertEqual(observed["test_skip"],"SKIP")
        self.assertTrue(raw)
        for status in ("FAIL","ERROR","UNEXPECTED_SUCCESS"):
            with self.subTest(status=status):
                _,reports=all_evidence(); suite,tid=next(iter(runner.EV_REQUIRED["EV01"]))
                next(r for r in reports[suite]["test_rows"] if r["id"]==tid)["status"]=status
                self.assertTrue(runner.validate_suite_report(reports[suite],suite))
                self.assertEqual(runner._status_for(runner.EV_REQUIRED["EV01"],reports)[0],"FAIL")
        _,reports=all_evidence(); suite,tid=next(iter(runner.EV_REQUIRED["EV01"]))
        row=next(r for r in reports[suite]["test_rows"] if r["id"]==tid); row["subtests"]=[{"id":"case=bad","status":"FAIL"}]
        self.assertEqual(runner._status_for(runner.EV_REQUIRED["EV01"],reports)[0],"FAIL")

    def test_duplicate_ambiguous_and_inventory_mismatch_fail(self):
        _,reports=all_evidence(); suite,tid=next(iter(runner.EV_REQUIRED["EV01"]))
        reports[suite]["test_rows"].append(dict(next(r for r in reports[suite]["test_rows"] if r["id"]==tid)))
        reports[suite]["planned"]+=1; reports[suite]["started"]+=1; reports[suite]["completed"]+=1; reports[suite]["counts"]["PASS"]+=1
        self.assertIn("duplicate_test_id",runner.validate_suite_report(reports[suite],suite))
        self.assertEqual(runner._status_for(runner.EV_REQUIRED["EV01"],reports)[0],"FAIL")
        r=fake_suite("acceptance",{"same.Test.test_reused"}); c=fake_suite("installed_core_runtime",{"same.Test.test_reused"})
        self.assertEqual(runner._status_for({("acceptance","same.Test.test_reused")},{"acceptance":r,"installed_core_runtime":c})[0],"PASS_OFFLINE")
        r["planned"]+=1
        self.assertIn("planned_inventory_row_mismatch",runner.validate_suite_report(r,"acceptance"))
        baseline=["baseline.A.test_one","baseline.B.test_two"]; added={"test_remediation.Test.test_added"}
        with patch.object(runner,"BASELINE_ACCEPTANCE_COUNT",2), patch.object(runner,"BASELINE_ACCEPTANCE_IDS_SHA256",runner.inventory_sha(baseline)), patch.object(runner,"REMEDIATION_TEST_IDS",added):
            self.assertEqual(runner.validate_pinned_inventory(baseline+list(added),"acceptance"),[])
            self.assertIn("acceptance_inventory_baseline_mismatch",runner.validate_pinned_inventory([baseline[0],"replacement.test",*added],"acceptance"))

    def test_third_synthetic_bank_controls_ev_g5(self):
        _,reports=all_evidence(); key=runner.EV_G5_TEST
        self.assertEqual(runner._status_for({key},reports)[0],"PASS_OFFLINE")
        passing=runner.make_report(Path("."),{"ok":True},{"version":runner.EXPECTED_VERSION},reports["acceptance"],reports["installed_core_runtime"],"now")
        self.assertEqual(passing["gates"]["EV-G5"],"PASS_OFFLINE")
        row=next(r for r in reports["acceptance"]["test_rows"] if r["id"]==key[1])
        for status in ("SKIP","FAIL"):
            with self.subTest(status=status):
                row["status"]=status
                self.assertEqual(runner._status_for({key},reports)[0],"FAIL")
                failed=runner.make_report(Path("."),{"ok":True},{"version":runner.EXPECTED_VERSION},reports["acceptance"],reports["installed_core_runtime"],"now")
                self.assertEqual(failed["gates"]["EV-G5"],"FAIL_OR_NOT_RUN")
                row["status"]="PASS"
        _,reports=all_evidence(); required=runner.EV_REQUIRED["EV07"]
        suite,tid=next((s,i) for s,i in required if i!=key[1])
        next(r for r in reports[suite]["test_rows"] if r["id"]==tid)["status"]="FAIL"
        failed=runner.make_report(Path("."),{"ok":True},{"version":runner.EXPECTED_VERSION},reports["acceptance"],reports["installed_core_runtime"],"now")
        self.assertEqual(failed["gates"]["EV-G5"],"FAIL_OR_NOT_RUN")

    def test_multiline_log_and_incomplete_evidence(self):
        _,reports=all_evidence(); suite="acceptance"
        with tempfile.TemporaryDirectory() as d:
            out=Path(d); (out/"logs").mkdir()
            worker=fake_suite("acceptance",{"fixture.test_multiline"})
            def run_worker(command,**kwargs):
                Path(command[-1]).write_text(json.dumps(worker),encoding="utf-8")
                return SimpleNamespace(returncode=0,stdout="diagnostic line one\ndiagnostic line two\n",stderr="")
            with patch.object(runner.subprocess,"run",side_effect=run_worker):
                good,log=runner.run_acceptance_suite(out)
            self.assertEqual(log.count("diagnostic line"),2)
            self.assertEqual(runner.validate_suite_report(good,suite),[])
            def empty_log_worker(command,**kwargs):
                Path(command[-1]).write_text(json.dumps(worker),encoding="utf-8")
                return SimpleNamespace(returncode=0,stdout="",stderr="")
            with patch.object(runner.subprocess,"run",side_effect=empty_log_worker):
                incomplete,incomplete_log=runner.run_acceptance_suite(out)
            self.assertEqual(incomplete_log,"")
            self.assertIn("raw_log_missing_or_empty",incomplete["validation_errors"])
        good=reports[suite]; self.assertEqual(runner.validate_suite_report(good,suite),[])
        good["test_rows"][0]["status"]="RUNNING"
        good["counts"]["PASS"]-=1; good["counts"]["RUNNING"]+=1; good["completed"]-=1
        report=runner.make_report(Path("."),{},None,good,reports["installed_core_runtime"],"now",None)
        self.assertEqual(runner.official_status(report),"FAIL_OR_NOT_RUN")
        self.assertEqual(runner.official_exit_code(report),1)

    def test_historical_freeze_preserved_and_v2_is_semantically_equal(self):
        old=runner.FREEZE_HISTORICAL.read_bytes(); new=runner.FREEZE_V2.read_bytes()
        git_sha=hashlib.sha1(b"blob "+str(len(old)).encode()+b"\0"+old).hexdigest()
        self.assertEqual(git_sha,runner.EXPECTED_FREEZE_BLOB_SHA1)
        parsed_new=json.loads(new)
        historical=old.decode("utf-8")
        migrated=re.sub(r'}\n    (?=\{"id":"EV0[2-8]",)', '},\n    ', historical)
        self.assertEqual(migrated.count('},\n    {"id":"EV'),7)
        self.assertEqual(json.loads(migrated),parsed_new)
        self.assertEqual(runner.load_frozen_expectations(),parsed_new)

    def test_tampered_freeze_variants_fail_closed(self):
        original=runner.FREEZE_V2.read_bytes()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"freeze.json"
            p.write_bytes(original+b" ")
            with self.assertRaisesRegex(ValueError,"sha256_mismatch"): runner.load_frozen_expectations(p)
            altered=original.replace(b"PR12 is merged",b"PR12 is missing",1)
            p.write_bytes(altered)
            with self.assertRaisesRegex(ValueError,"sha256_mismatch"): runner.load_frozen_expectations(p)
            p.write_bytes(original.replace(b'},\n    {"id":"EV02"',b'}\n    {"id":"EV02"',1))
            with self.assertRaisesRegex(ValueError,"sha256_mismatch"): runner.load_frozen_expectations(p)
            with self.assertRaises(json.JSONDecodeError): json.loads(p.read_text(encoding="utf-8"))
            p.write_text("{not json",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"sha256_mismatch"): runner.load_frozen_expectations(p)
            bad=json.loads(original); bad["schema_version"]=99; payload=json.dumps(bad).encode(); p.write_bytes(payload)
            with self.assertRaisesRegex(ValueError,"version_or_mission_mismatch"):
                runner.load_frozen_expectations(p,hashlib.sha256(payload).hexdigest())
            with self.assertRaisesRegex(ValueError,"sha256_mismatch"):
                runner.load_frozen_expectations(p,runner.EXPECTED_FREEZE_V2_SHA256)
