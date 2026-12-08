"""Run the frozen package-2 evaluation against the installed dev13 Wheel.

The runner treats a test as evidence only when its exact suite and full ID have
one explicit terminal PASS/OK result. It never contacts bank/reference hosts.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import importlib.util
import io
import json
import os
import subprocess
import sys
import unittest
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
ACCEPTANCE = Path(__file__).resolve().parent
CORE = ROOT / "mcp core"
CORE_TESTS = CORE / "tests"
EXPECTED_VERSION = "0.2.5.dev13"
EXPECTED_WHEEL_SHA256 = "c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9"
EXPECTED_WHEEL_BYTES = 56263
EXPECTED_LOCK_SHA256 = "37294d602fe5b50dde5fea39a2cce2009a01e29b77776934d9a99b17d083570e"
EXPECTED_FREEZE_BLOB_SHA1 = "7376e8410fd5a317452a692dc4bff534e61e44a5"
EXPECTED_FREEZE_V2_SHA256 = "6e2429eab58f452491469fa449e7ffd7f5474f9ae4551b523e40511dc41bb3ac"
EXPECTED_PACKAGE1_REPORT_BLOB_SHA1 = "990e1c625df7b5c705ffacea18a92bc53332e154"
EXPECTED_PROMPT_SHA256 = "a161d6873a24da6dbd8047c6081ec537dbb98bd70bdc05c7648b1e91658c82a0"
WHEEL = CORE / "dist" / "shahab_mcp_core-0.2.5.dev13-py3-none-any.whl"
LOCK = CORE / "requirements.lock"
PACKAGE1_REPORT = ROOT / "experiments/task04-digital-systems/reports/task04-1-final-acceptance-results.json"
FREEZE_HISTORICAL = ACCEPTANCE / "PACKAGE2_EVALUATION_FREEZE.json"
FREEZE_V2 = ACCEPTANCE / "PACKAGE2_EVALUATION_FREEZE_V2.json"

CORE_MODULES = (
    "test_step04_all_tools_stdio", "test_task041_selected_destination_stdio",
    "test_task041_host_budget_post", "test_task041_authorization_errors",
    "test_task041_public_dns_pinning", "test_task041_provenance",
    "test_task041_context_structure", "test_task041_budget_contract",
    "test_task041_cross_process_budget", "test_task041_raw_capture_oracle",
    "test_independent_transport_observer",
)
# Full unittest IDs, explicitly qualified by the suite that discovered them.
EV_REQUIRED: dict[str, set[tuple[str, str]]] = {
 "EV01": {("acceptance", "test_package2_real_wheel.InstalledCandidateContractTests.test_actual_dev13_tools_list_and_invalid_calls_fail_closed_without_dispatch"), ("installed_core_runtime", "test_step04_all_tools_stdio.AllToolsStdioTests.test_all_fifteen_tools_with_replay_across_two_server_starts"), ("acceptance", "test_contract_capture.ContractCaptureTests.test_owner_distribution_names_do_not_overwrite_tool_inventory")},
 "EV02": {("installed_core_runtime", "test_independent_transport_observer.IndependentTransportObserverTests.test_exact_authorization_and_loop_stops_before_an_unapproved_next_request"), ("installed_core_runtime", "test_task041_host_budget_post.Task041HostBudgetPostStdioTests.test_host_authorized_synthetic_post_uses_real_mcp_stdio_and_shared_budget"), ("installed_core_runtime", "test_task041_selected_destination_stdio.Task041SelectedDestinationStdioTests.test_real_capture_discovery_and_explicit_read_for_each_bank_over_stdio"), ("installed_core_runtime", "test_independent_transport_observer.IndependentTransportObserverTests.test_redirect_hops_and_denied_destination_are_observed")},
 "EV03": {("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M01_metadata_removed_and_empty_text"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M05_structured_text_amount_conflict"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M11_empty_ok_and_partial_positive_are_separate"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M12_not_found_is_scoped_no_match"), ("installed_core_runtime", "test_task041_raw_capture_oracle.Task041FrozenRawCaptureOracleTests.test_controls_are_preserved_without_semantic_promotion"), ("installed_core_runtime", "test_task041_raw_capture_oracle.Task041FrozenRawCaptureOracleTests.test_six_frozen_positive_occurrences_are_source_backed")},
 "EV04": {("installed_core_runtime", "test_independent_transport_observer.IndependentTransportObserverTests.test_authorized_replay_has_zero_transport_dispatches"), ("installed_core_runtime", "test_task041_cross_process_budget.Task041CrossProcessBudgetTests.test_host_process_budget_survives_clients_and_caller_restart"), ("installed_core_runtime", "test_task041_public_dns_pinning.PublicDNSPinningTests.test_private_and_mixed_public_private_answers_are_rejected_before_dial"), ("installed_core_runtime", "test_independent_transport_observer.IndependentTransportObserverTests.test_retry_bytes_share_one_response_budget_and_deadline_stops_next_attempt"), ("installed_core_runtime", "test_independent_transport_observer.IndependentTransportObserverTests.test_retry_cache_and_pre_send_denial_are_counted_at_transport"), ("installed_core_runtime", "test_task041_budget_contract.Task041BudgetContractTests.test_shared_atomic_request_quota_spans_clients_and_sessions")},
 "EV05": {("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M08_numeric_and_farsi_normalization"), ("installed_core_runtime", "test_task041_context_structure.Task041StructuralContextTests.test_nav_and_section_context_are_dom_local_and_provenanced"), ("acceptance", "test_g04_r2.G04R2Tests.test_persian_normalization_preserves_semantics"), ("installed_core_runtime", "test_task041_raw_capture_oracle.Task041FrozenRawCaptureOracleTests.test_six_frozen_positive_occurrences_are_source_backed")},
 "EV06": {("acceptance", "test_package2_real_wheel.InstalledCandidateContractTests.test_actual_dev13_tools_list_and_invalid_calls_fail_closed_without_dispatch"), ("acceptance", "test_criteria_accounting.CriteriaAccountingTests.test_all_exclusive_buckets_reconcile_and_checked_is_a_subset"), ("acceptance", "test_harness.SemanticChecks.test_output_secret_and_identity_redaction"), ("acceptance", "test_criteria_accounting.CriteriaAccountingTests.test_published_owner_replay_report_reconciles_every_criterion_row"), ("acceptance", "test_criteria_accounting.CriteriaAccountingTests.test_unrecognized_status_is_preserved_instead_of_lost")},
 "EV07": {("installed_core_runtime", "test_step04_all_tools_stdio.AllToolsStdioTests.test_all_fifteen_tools_with_replay_across_two_server_starts"), ("installed_core_runtime", "test_task041_selected_destination_stdio.Task041SelectedDestinationStdioTests.test_real_capture_discovery_and_explicit_read_for_each_bank_over_stdio"), ("acceptance", "test_harness.StdioAcceptance.test_same_runner_supports_third_synthetic_bank_profile")},
 "EV08": {("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M01_metadata_removed_and_empty_text"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M02_changed_and_equalized_population_amounts"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M03_lottery_is_not_opening_condition"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M04_repair_text_gap_then_structured_completion"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M05_structured_text_amount_conflict"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M06_other_product_numbers_do_not_fill_fx_loan"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M07_fee_penalty_reference_and_interest_are_distinct"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M08_numeric_and_farsi_normalization"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M09_pdf_markers_require_suspicion_not_filename"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M10_source_binding_independent_of_source_order"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M11_empty_ok_and_partial_positive_are_separate"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M12_not_found_is_scoped_no_match"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M13_unsupported_reason_requires_explicit_policy_text"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M14_timeout_unknown_without_trace_and_explicit_g04_trace"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M15_replay_missing_source_not_live_bank_failure"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M16_calendar_dates_do_not_mutate_historical_capture"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M17_news_dedup_dates_and_inclusive_window"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M18_generic_services_word_is_not_a_news_topic"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M19_pagination_uses_same_run_token_once"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M20_valid_zero_rss_items_differ_from_invalid_xml"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M21_destination_requires_independent_review"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M22_random_ids_and_reordered_calls_keep_semantics"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M23_missing_or_malformed_finding_evidence_is_rejected"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M24_missing_fixed_record_is_rejected_by_verifier"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M25_tampered_member_and_traversal_are_rejected"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M26_partial_conflict_and_unknown_findings_are_preserved"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M27_duplicate_occurrence_merges_but_independent_product_does_not"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M28_replay_is_deterministic_for_same_capture"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M29_sdk_timeout_oversize_and_invalid_token_regressions"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M30_both_banks_extract_with_shared_fact_projection"), ("acceptance", "g04.test_g04_r3_mutations.G04R3MutationTests.test_M31_offline_preflight_failure_is_explicit_and_does_not_launch")},
}
EV_G5_TEST = ("acceptance", "test_harness.StdioAcceptance.test_same_runner_supports_third_synthetic_bank_profile")
BASELINE_ACCEPTANCE_COUNT = 135
BASELINE_ACCEPTANCE_IDS_SHA256 = "ac98e2f30138588ba3530412578f01d55784a40eed83c0326b96cfef1a068d93"
BASELINE_CORE_COUNT = 28
BASELINE_CORE_IDS_SHA256 = "a34a0e053d3165e4396dd84671f4c6506b6d897fd20f06792ce6b5eb7d2c8446"
REMEDIATION_TEST_IDS = {f"test_package2_runner_integrity.Package2RunnerIntegrityTests.test_{name}" for name in (
 "all_required_pass", "skip_fails_in_each_suite", "missing_running_unknown_and_expected_failure_fail",
 "fail_error_subtest_and_unexpected_success_fail", "duplicate_ambiguous_and_inventory_mismatch_fail",
 "third_synthetic_bank_controls_ev_g5", "multiline_log_and_incomplete_evidence",
 "historical_freeze_preserved_and_v2_is_semantically_equal", "tampered_freeze_variants_fail_closed")}
TERMINAL_PASS = {"PASS", "OK"}
TERMINAL_FAILURES = {"FAIL", "ERROR", "SKIP", "EXPECTED_FAILURE", "UNEXPECTED_SUCCESS"}
COUNT_KEYS = ("PASS","FAIL","ERROR","SKIP","EXPECTED_FAILURE","UNEXPECTED_SUCCESS","NOT_RUN","RUNNING","UNRECORDED","UNKNOWN","OTHER")
def empty_counts() -> dict[str,int]: return {key:0 for key in COUNT_KEYS}


def utc_now() -> str: return datetime.now(timezone.utc).isoformat()
def sha256(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()
def git_blob_sha(path: Path) -> str: return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()
def inventory_sha(ids: list[str]) -> str: return hashlib.sha256(("\n".join(sorted(ids)) + "\n").encode()).hexdigest()
def validate_pinned_inventory(ids: list[str], suite: str) -> list[str]:
    errors=[]
    if len(ids)!=len(set(ids)): errors.append(f"{suite}:duplicate_inventory_id")
    if suite=="acceptance":
        baseline=[i for i in ids if i not in REMEDIATION_TEST_IDS]
        added=set(ids)-set(baseline)
        if len(baseline)!=BASELINE_ACCEPTANCE_COUNT or inventory_sha(baseline)!=BASELINE_ACCEPTANCE_IDS_SHA256:
            errors.append("acceptance_inventory_baseline_mismatch")
        if added!=REMEDIATION_TEST_IDS or len(ids)!=BASELINE_ACCEPTANCE_COUNT+len(REMEDIATION_TEST_IDS):
            errors.append("acceptance_remediation_inventory_mismatch")
    elif suite=="installed_core_runtime":
        if len(ids)!=BASELINE_CORE_COUNT or inventory_sha(ids)!=BASELINE_CORE_IDS_SHA256:
            errors.append("core_runtime_inventory_baseline_mismatch")
    else: errors.append(f"unknown_suite:{suite}")
    return errors
def canonical_status(value: Any) -> str:
    if not isinstance(value, str): return "UNKNOWN"
    value = value.strip().upper().replace("-", "_").replace(" ", "_")
    return {"OK":"PASS", "PASSED":"PASS", "SUCCESS":"PASS", "SUCCEEDED":"PASS", "SKIPPED":"SKIP", "EXPECTEDFAILURE":"EXPECTED_FAILURE", "UNEXPECTEDSUCCESS":"UNEXPECTED_SUCCESS"}.get(value, value)


def load_frozen_expectations(path: Path = FREEZE_V2, expected_sha256: str = EXPECTED_FREEZE_V2_SHA256) -> dict:
    """Fail closed on byte drift and parse the valid V2 JSON directly."""
    if not path.is_file(): raise ValueError("freeze_v2_missing")
    if sha256(path) != expected_sha256: raise ValueError("freeze_v2_sha256_mismatch")
    try: data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc: raise ValueError("freeze_v2_invalid_json") from exc
    if data.get("schema_version") != 1 or data.get("mission") != "SHAHAB-MCP-TASK04-1-PACKAGE-2":
        raise ValueError("freeze_v2_version_or_mission_mismatch")
    if [r.get("id") for r in data.get("frozen_ev_expectations", [])] != [f"EV{i:02d}" for i in range(1, 9)]:
        raise ValueError("freeze_v2_ev_inventory_mismatch")
    return data


def verify_baseline() -> dict:
    if git_blob_sha(FREEZE_HISTORICAL) != EXPECTED_FREEZE_BLOB_SHA1: raise ValueError("historical_freeze_blob_sha1_mismatch")
    freeze = load_frozen_expectations()
    if git_blob_sha(PACKAGE1_REPORT) != EXPECTED_PACKAGE1_REPORT_BLOB_SHA1: raise ValueError("package1_final_acceptance_report_changed")
    if freeze.get("prompt", {}).get("sha256") != EXPECTED_PROMPT_SHA256: raise ValueError("task_prompt_hash_mismatch")
    if freeze.get("base", {}).get("commit") != "9c77953e0cbbe9c7aec5b2b2252b556927ba8493": raise ValueError("accepted_main_base_mismatch")
    if not WHEEL.is_file() or sha256(WHEEL) != EXPECTED_WHEEL_SHA256 or WHEEL.stat().st_size != EXPECTED_WHEEL_BYTES: raise ValueError("accepted_dev13_wheel_mismatch")
    if not LOCK.is_file() or sha256(LOCK) != EXPECTED_LOCK_SHA256: raise ValueError("core_dependency_lock_mismatch")
    pyproject=(CORE/"pyproject.toml").read_text(encoding="utf-8")
    import re
    if not re.search(r'^version\s*=\s*"0\.2\.5\.dev13"\s*$',pyproject,re.M): raise ValueError("candidate_project_version_mismatch")
    report=json.loads(PACKAGE1_REPORT.read_text(encoding="utf-8"))
    if report.get("candidate",{}).get("wheel_sha256")!=EXPECTED_WHEEL_SHA256 or report.get("candidate",{}).get("requirements_lock_sha256")!=EXPECTED_LOCK_SHA256 or report.get("candidate",{}).get("version")!=EXPECTED_VERSION: raise ValueError("package1_report_candidate_mismatch")
    gates=report.get("gate_status") or report.get("gates",{})
    if not all(str(gates.get(g,"")).startswith("PASS") for g in ("G1","G2","G3","G4")): raise ValueError("package1_acceptance_gate_not_passed")
    if report.get("tests",{}).get("live_bank_requests")!=0: raise ValueError("package1_contains_live_dispatch")
    return {"historical_freeze_blob_sha1":EXPECTED_FREEZE_BLOB_SHA1,"freeze_v2_sha256":EXPECTED_FREEZE_V2_SHA256,"package1_report_blob_sha1":EXPECTED_PACKAGE1_REPORT_BLOB_SHA1,"wheel_sha256":EXPECTED_WHEEL_SHA256,"wheel_bytes":EXPECTED_WHEEL_BYTES,"lock_sha256":EXPECTED_LOCK_SHA256,"package1_criteria_sha256":report.get("criteria_sha256"),"package1_gates":gates}


def installed_identity() -> dict:
    version=importlib.metadata.version("shahab-mcp-core"); sdk=importlib.metadata.version("mcp")
    if version!=EXPECTED_VERSION or sdk!="2.3.0": raise ValueError("installed_candidate_or_sdk_version_mismatch")
    dist=importlib.metadata.distribution("shahab-mcp-core"); direct=json.loads(dist.read_text("direct_url.json") or "{}")
    archive=direct.get("archive_info",{}); wheel_sha=(archive.get("hashes",{}).get("sha256") or archive.get("hash") or "").removeprefix("sha256=")
    module=importlib.util.find_spec("shahab_mcp_core")
    if wheel_sha!=EXPECTED_WHEEL_SHA256 or module is None or "site-packages" not in str(Path(module.origin).resolve()).lower(): raise ValueError("candidate_import_or_wheel_origin_mismatch")
    return {"version":version,"mcp_sdk":sdk,"wheel_sha256":wheel_sha,"module_path":str(Path(module.origin).resolve())}


def flatten(suite: unittest.TestSuite) -> list[unittest.case.TestCase]:
    out=[]
    for item in suite:
        if isinstance(item,unittest.TestSuite): out.extend(flatten(item))
        else: out.append(item)
    return out

class RecordingResult(unittest.TextTestResult):
    def __init__(self,*args, suite_name: str, inventory: list[str], **kwargs):
        super().__init__(*args,**kwargs); self.suite_name=suite_name; self.rows={i:{"suite":suite_name,"id":i,"status":"NOT_RUN","started":False,"subtests":[]} for i in inventory}; self._active={}
    def startTest(self,test):
        tid=test.id(); self._active[id(test)]=tid
        if tid in self.rows: self.rows[tid]["started"]=True; self.rows[tid]["status"]="RUNNING"
        super().startTest(test)
    def _mark(self,test,status):
        tid=self._active.get(id(test),test.id()); row=self.rows.setdefault(tid,{"suite":self.suite_name,"id":tid,"status":"UNKNOWN","started":False,"subtests":[]})
        old=row["status"]
        # A terminal callback must replace RUNNING/NOT_RUN; later success must
        # never erase an already observed failure, error, or rejected outcome.
        rank={"NOT_RUN":0,"RUNNING":0,"UNRECORDED":0,"UNKNOWN":0,"PASS":1,"OK":1,"SKIP":2,"FAIL":3,"EXPECTED_FAILURE":3,"ERROR":4,"UNEXPECTED_SUCCESS":5}
        if rank.get(status,8)>=rank.get(old,0): row["status"]=status
    def addSuccess(self,test): self._mark(test,"PASS"); super().addSuccess(test)
    def addFailure(self,test,err): self._mark(test,"FAIL"); super().addFailure(test,err)
    def addError(self,test,err): self._mark(test,"ERROR"); super().addError(test,err)
    def addSkip(self,test,reason): self._mark(test,"SKIP"); super().addSkip(test,reason)
    def addExpectedFailure(self,test,err): self._mark(test,"EXPECTED_FAILURE"); super().addExpectedFailure(test,err)
    def addUnexpectedSuccess(self,test): self._mark(test,"UNEXPECTED_SUCCESS"); super().addUnexpectedSuccess(test)
    def addSubTest(self,test,subtest,err):
        tid=self._active.get(id(test),test.id()); row=self.rows.setdefault(tid,{"suite":self.suite_name,"id":tid,"status":"UNKNOWN","started":True,"subtests":[]})
        if err is None: status="PASS"
        else:
            exc=err[0]; status="SKIP" if issubclass(exc,unittest.SkipTest) else ("FAIL" if issubclass(exc,AssertionError) else "ERROR")
            self._mark(test,status)
        row["subtests"].append({"id":str(subtest),"status":status})
        super().addSubTest(test,subtest,err)


def _suite_report(name: str, tests: list[unittest.case.TestCase], result: RecordingResult, return_code: int, duration: float | None = None) -> dict:
    rows=[result.rows.get(t.id(),{"suite":name,"id":t.id(),"status":"NOT_RUN","started":False,"subtests":[]}) for t in tests]
    statuses=Counter(canonical_status(r.get("status")) for r in rows)
    started=sum(bool(r.get("started")) for r in rows); completed=sum(s in TERMINAL_PASS|TERMINAL_FAILURES for s in (canonical_status(r.get("status")) for r in rows))
    known=("PASS","FAIL","ERROR","SKIP","EXPECTED_FAILURE","UNEXPECTED_SUCCESS","NOT_RUN","RUNNING","UNRECORDED","UNKNOWN")
    counts={k:statuses.get(k,0) for k in known}
    counts["OTHER"]=sum(v for k,v in statuses.items() if k not in known)
    report={"suite":name,"status":"PASS" if return_code==0 else "FAIL","planned":len(tests),"started":started,"completed":completed,"counts":counts,"test_rows":rows,"return_code":return_code}
    if duration is not None: report["duration_seconds"]=duration
    errors=validate_suite_report(report,name)
    report["validation_errors"]=errors
    if errors: report["status"]="FAIL"
    return report


def validate_suite_report(report: dict, expected_suite: str | None = None) -> list[str]:
    errors=[]
    if not isinstance(report,dict): return ["suite_report_not_object"]
    suite=report.get("suite")
    if expected_suite and suite!=expected_suite: errors.append("suite_origin_mismatch")
    rows=report.get("test_rows"); rows=rows if isinstance(rows,list) else []
    planned=report.get("planned"); started=report.get("started"); completed=report.get("completed")
    if not all(isinstance(x,int) and x>=0 for x in (planned,started,completed)): errors.append("invalid_suite_counters"); planned=started=completed=-1
    ids=[r.get("id") for r in rows if isinstance(r,dict)]
    if len(rows)!=len(ids) or any(not isinstance(i,str) or not i for i in ids): errors.append("invalid_result_row_or_id")
    if len(ids)!=len(set(ids)): errors.append("duplicate_test_id")
    if any(r.get("suite")!=suite for r in rows if isinstance(r,dict)): errors.append("result_row_suite_origin_mismatch")
    if planned!=len(rows): errors.append("planned_inventory_row_mismatch")
    start_actual=sum(bool(r.get("started")) for r in rows if isinstance(r,dict))
    if started!=start_actual: errors.append("started_count_mismatch")
    status_list=[canonical_status(r.get("status")) for r in rows if isinstance(r,dict)]
    complete_actual=sum(s in TERMINAL_PASS|TERMINAL_FAILURES for s in status_list)
    if completed!=complete_actual: errors.append("completed_count_mismatch")
    counts=Counter(status_list); recorded=report.get("counts")
    if not isinstance(recorded,dict): errors.append("missing_status_counts")
    else:
        known=("PASS","FAIL","ERROR","SKIP","EXPECTED_FAILURE","UNEXPECTED_SUCCESS","NOT_RUN","RUNNING","UNRECORDED","UNKNOWN")
        for status in known:
            if recorded.get(status)!=counts.get(status,0): errors.append(f"status_count_mismatch:{status}")
        expected_other=sum(v for k,v in counts.items() if k not in known)
        if recorded.get("OTHER")!=expected_other: errors.append("status_count_mismatch:OTHER")
    if not rows: errors.append("empty_test_inventory")
    if any(s not in TERMINAL_PASS for s in status_list):
        for r,s in zip(rows,status_list):
            if s not in TERMINAL_PASS: errors.append(f"nonpassing_test:{suite}::{r.get('id')}:{s}")
    if report.get("status")!="PASS": errors.append("suite_status_not_pass")
    if report.get("return_code")!=0: errors.append("suite_process_return_code_nonzero")
    if any(canonical_status(sub.get("status")) not in TERMINAL_PASS for r in rows if isinstance(r,dict) for sub in r.get("subtests",[]) if isinstance(sub,dict)):
        errors.append("nonpassing_subtest")
    return sorted(set(errors))


def _discover_acceptance() -> unittest.TestSuite:
    return unittest.TestLoader().discover(str(ACCEPTANCE),pattern="test_*.py",top_level_dir=str(ACCEPTANCE))

def _discover_core() -> unittest.TestSuite:
    sys.path.insert(0,str(CORE)); sys.path.insert(0,str(CORE_TESTS)); loader=unittest.TestLoader(); suite=unittest.TestSuite()
    for name in CORE_MODULES: suite.addTests(loader.loadTestsFromModule(importlib.import_module(name)))
    return suite

def _run_structured(suite: unittest.TestSuite, name: str, stream) -> tuple[dict,str]:
    tests=flatten(suite); ids=[t.id() for t in tests]
    if len(ids)!=len(set(ids)):
        return ({"suite":name,"status":"FAIL","planned":len(ids),"started":0,"completed":0,"counts":empty_counts(),"test_rows":[{"suite":name,"id":i,"status":"NOT_RUN","started":False,"subtests":[]} for i in ids],"return_code":2,"validation_errors":["duplicate_inventory_id"]},"")
    runner=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=lambda *a,**kw:RecordingResult(*a,suite_name=name,inventory=ids,**kw))
    result=runner.run(suite); return _suite_report(name,tests,result,0 if result.wasSuccessful() else 1),stream.getvalue()

def run_core_runtime_suite() -> tuple[dict,str]: return _run_structured(_discover_core(),"installed_core_runtime",io.StringIO())

def run_acceptance_suite(output: Path) -> tuple[dict,str]:
    env=os.environ.copy(); env["SHAHAB_PACKAGE2_INSTALLED_WHEEL"]="YES"; env["SHAHAB_PACKAGE2_WHEEL_PATH"]=str(WHEEL.resolve())
    result_path=output/"logs"/"acceptance-suite-structured.json"
    command=[sys.executable,"-B",str(Path(__file__).resolve()),"--worker-acceptance",str(result_path)]
    proc=subprocess.run(command,cwd=ROOT,env=env,capture_output=True,text=True,timeout=360)
    log=proc.stdout+proc.stderr
    try: report=json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError):
        return ({"suite":"acceptance","status":"FAIL","planned":0,"started":0,"completed":0,"counts":empty_counts(),"test_rows":[],"return_code":proc.returncode or 1,"validation_errors":["structured_worker_report_missing_or_invalid"]},log)
    report["worker_return_code"]=proc.returncode
    if proc.returncode!=0: report["status"]="FAIL"
    report["raw_log_bytes"]=len(log.encode("utf-8")); report["raw_log_sha256"]=hashlib.sha256(log.encode("utf-8")).hexdigest()
    if not log.strip(): report["validation_errors"].append("raw_log_missing_or_empty")
    if report["validation_errors"]: report["status"]="FAIL"
    report["validation_errors"]=sorted(set(report.get("validation_errors",[])+validate_suite_report(report,"acceptance")))
    if report["validation_errors"]: report["status"]="FAIL"
    return report,log

def _status_for(required: set[tuple[str,str]], reports: dict[str,dict], blocked_reason: str|None=None) -> tuple[str,str]:
    if blocked_reason: return "NOT_RUN",blocked_reason
    all_rows=[]
    for suite,rep in reports.items(): all_rows.extend((suite,r) for r in rep.get("test_rows",[]) if isinstance(r,dict))
    lookup=Counter((suite,r.get("id")) for suite,r in all_rows)
    failures=[]; missing=[]
    for suite,tid in sorted(required):
        if lookup[(suite,tid)]==0: missing.append(f"{suite}::{tid}"); continue
        if lookup[(suite,tid)]!=1: failures.append(f"duplicate:{suite}::{tid}"); continue
        row=next(r for s,r in all_rows if s==suite and r.get("id")==tid)
        if canonical_status(row.get("status")) not in TERMINAL_PASS or any(canonical_status(sub.get("status")) not in TERMINAL_PASS for sub in row.get("subtests",[]) if isinstance(sub,dict)):
            failures.append(f"{suite}::{tid}:{canonical_status(row.get('status'))}")
    if missing: return "FAIL","missing_required_test_ids:"+";".join(missing)
    if failures: return "FAIL","nonpassing_or_ambiguous_required_test_ids:"+";".join(failures)
    # Every relevant report must itself have a reconciled passing inventory.
    for suite in {s for s,_ in required}:
        errors=validate_suite_report(reports.get(suite,{}),suite)
        if errors: return "FAIL",f"invalid_suite_evidence:{suite}:"+";".join(errors)
    return "PASS_OFFLINE","all_exact_suite_and_full_test_ids_passed"


def make_report(output:Path,baseline:dict,identity:dict|None,acceptance:dict,core:dict,started:str,blocked_reason:str|None=None)->dict:
    reports={"acceptance":acceptance,"installed_core_runtime":core}; ev=[]
    for eid,required in EV_REQUIRED.items():
        status,observed=_status_for(required,reports,blocked_reason)
        ev.append({"id":eid,"status":status,"test_ids":[{"suite":s,"id":i} for s,i in sorted(required)],"expected":"all exact frozen controls pass with reconciled suite evidence","observed":observed,"evidence":[]})
    acc_rows=acceptance.get("test_rows",[]); core_rows=core.get("test_rows",[])
    invalid_id="test_package2_real_wheel.InstalledCandidateContractTests.test_actual_dev13_tools_list_and_invalid_calls_fail_closed_without_dispatch"
    invalid=[r for r in acc_rows if r.get("id")==invalid_id and canonical_status(r.get("status")) in TERMINAL_PASS]
    third=[r for r in acc_rows if r.get("id")==EV_G5_TEST[1] and canonical_status(r.get("status")) in TERMINAL_PASS]
    tests_ok=not validate_suite_report(acceptance,"acceptance") and not validate_suite_report(core,"installed_core_runtime")
    windows_ok=sys.platform!="win32" or (os.environ.get("SHAHAB_PACKAGE2_PS51")=="PASS" and os.environ.get("SHAHAB_PACKAGE2_PS7")=="PASS")
    ev_by_id={x["id"]:x["status"] for x in ev}
    gates={"EV-G1":"PASS" if baseline and identity else "FAIL","EV-G2":"PASS_OFFLINE" if tests_ok else "FAIL_OR_NOT_RUN","EV-G3":"PASS_ZERO_DISPATCH_ON_INVALID_CALLS" if len(invalid)==1 else "FAIL_OR_NOT_RUN","EV-G4":"PASS_OFFLINE_REPORTS; GOLD_PENDING" if all(x["status"]=="PASS_OFFLINE" for x in ev) else "FAIL_OR_NOT_RUN","EV-G5":"PASS_OFFLINE" if len(third)==1 and ev_by_id.get("EV07")=="PASS_OFFLINE" else "FAIL_OR_NOT_RUN","EV-G6":"PASS_LINUX_MATRIX_LEG" if sys.platform!="win32" else ("PASS_WINDOWS_PS51_PS7_MATRIX_LEG" if windows_ok else "FAIL_POWERSHELL_MATRIX")}
    row_origin_errors=[f"result_row_suite_origin_mismatch:{r.get('id')}:{r.get('suite')}" for r in [*acc_rows,*core_rows] if r.get("suite") not in reports]
    blockers=([blocked_reason] if blocked_reason else [])+row_origin_errors
    return {"schema_version":2,"mission":"SHAHAB-MCP-TASK04-1-PACKAGE-2","run":{"started_at_utc":started,"completed_at_utc":utc_now(),"commit":os.environ.get("GITHUB_SHA","LOCAL_UNPINNED"),"platform":sys.platform,"python":sys.version.split()[0],"mcp_sdk":importlib.metadata.version("mcp") if identity else "UNKNOWN","live_bank_dispatches":0,"reference_dispatches":0,"dispatch_measurement":"offline-only run; no bank/reference dispatch"},"baseline":{"pr12":12,"candidate_version":EXPECTED_VERSION,"wheel_sha256":EXPECTED_WHEEL_SHA256,"lock_sha256":EXPECTED_LOCK_SHA256,"historical_freeze_blob_sha1":EXPECTED_FREEZE_BLOB_SHA1,"freeze_v2_sha256":EXPECTED_FREEZE_V2_SHA256,"package1_report_blob_sha1":EXPECTED_PACKAGE1_REPORT_BLOB_SHA1,"package1":baseline,"installed_identity":identity or {"status":"NOT_RUN"}},"suites":{"acceptance":{k:v for k,v in acceptance.items() if k!="test_rows"}|{"test_ids":[r.get("id") for r in acc_rows]},"installed_core_runtime":{k:v for k,v in core.items() if k!="test_rows"}|{"test_ids":[r.get("id") for r in core_rows]}},"ev_results":ev,"gates":gates,"blockers":blockers,"limitations":["Semantic Gold and real-bank acceptance remain GOLD_PENDING.","No real bank or reference request was sent.","Final global CI acceptance requires Linux and Windows jobs plus the PowerShell 5.1/7 controls to pass."]}


def official_status(report:dict)->str:
    if report.get("blockers") or any(x.get("status")!="PASS_OFFLINE" for x in report.get("ev_results",[])) or any(not str(v).startswith("PASS") for v in report.get("gates",{}).values()): return "FAIL_OR_NOT_RUN"
    for name,suite in report.get("suites",{}).items():
        # Summary suite counters are validated in worker before conversion; recheck core retained counters.
        if suite.get("status")!="PASS" or suite.get("validation_errors"): return "FAIL_OR_NOT_RUN"
    return "PASS_OFFLINE_REMEDIATION"

def official_exit_code(report:dict)->int: return 0 if official_status(report)=="PASS_OFFLINE_REMEDIATION" else 1

def _worker_acceptance(report_path:Path)->int:
    stream=io.StringIO(); report,log=_run_structured(_discover_acceptance(),"acceptance",stream); sys.stdout.write(log)
    report_path.parent.mkdir(parents=True,exist_ok=True); report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return 0 if not report["validation_errors"] and report["status"]=="PASS" else 1

def main(argv:list[str]|None=None)->int:
    parser=argparse.ArgumentParser(); parser.add_argument("--output",type=Path); parser.add_argument("--worker-acceptance",type=Path); args=parser.parse_args(argv)
    if args.worker_acceptance: return _worker_acceptance(args.worker_acceptance.resolve())
    if args.output is None: parser.error("--output is required")
    out=args.output.resolve(); logs=out/"logs"; logs.mkdir(parents=True,exist_ok=True)
    for p in (logs/"acceptance-suite.log",logs/"core-runtime-suite.log"): p.touch(exist_ok=True)
    started=utc_now(); baseline={}; identity=None; postrun_errors=[]
    acceptance={"suite":"acceptance","status":"NOT_RUN","planned":0,"started":0,"completed":0,"counts":empty_counts(),"test_rows":[],"return_code":1,"validation_errors":["not_run"]}
    core={"suite":"installed_core_runtime","status":"NOT_RUN","planned":0,"started":0,"completed":0,"counts":empty_counts(),"test_rows":[],"return_code":1,"validation_errors":["not_run"]}; blocked=None
    # Freeze and all artifacts are checked before starting dependent suites.
    try:
        baseline=verify_baseline(); identity=installed_identity()
    except Exception as exc: blocked=f"{type(exc).__name__}:{exc}"
    if not blocked:
        try:
            acceptance,alog=run_acceptance_suite(out); (logs/"acceptance-suite.log").write_text(alog,encoding="utf-8")
            core,clog=run_core_runtime_suite(); (logs/"core-runtime-suite.log").write_text(clog,encoding="utf-8")
            core["raw_log_bytes"]=len(clog.encode("utf-8")); core["raw_log_sha256"]=hashlib.sha256(clog.encode("utf-8")).hexdigest()
            if not clog.strip(): core["validation_errors"]=sorted(set(core.get("validation_errors",[])+["raw_log_missing_or_empty"])); core["status"]="FAIL"
            # Compare pre-run inventory to the frozen baseline plus exactly nine regression tests.
            ids=acceptance.get("test_ids",[]) if "test_ids" in acceptance else [r.get("id") for r in acceptance.get("test_rows",[])]
            postrun_errors.extend(("acceptance",e) for e in validate_pinned_inventory(ids,"acceptance"))
            coreids=core.get("test_ids") or [r.get("id") for r in core.get("test_rows",[])]
            postrun_errors.extend(("installed_core_runtime",e) for e in validate_pinned_inventory(coreids,"installed_core_runtime"))
        except Exception as exc: blocked=f"{type(exc).__name__}:{exc}"
    for report,filename in ((acceptance,"acceptance-suite.log"),(core,"core-runtime-suite.log")):
        log_path=logs/filename
        raw=log_path.read_bytes() if log_path.exists() else b""
        report.setdefault("raw_log_bytes",len(raw)); report.setdefault("raw_log_sha256",hashlib.sha256(raw).hexdigest())
    for suite_name,error in postrun_errors:
        suite_report=acceptance if suite_name=="acceptance" else core
        suite_report["validation_errors"]=sorted(set(suite_report.get("validation_errors",[])+[error])); suite_report["status"]="FAIL"
    report=make_report(out,baseline,identity,acceptance,core,started,blocked)
    report["blockers"].extend(error for _suite,error in postrun_errors)
    report["overall_status"]=official_status(report)
    reportpath=out/"package2-result.json"; reportpath.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    schema=json.loads((ACCEPTANCE/"PACKAGE2_RESULT.schema.json").read_text(encoding="utf-8")); errs=list(Draft202012Validator(schema).iter_errors(report))
    if errs: raise ValueError("package2_report_schema_invalid:"+";".join(e.message for e in errs[:5]))
    status=official_status(report)
    summary=["<div dir=\"rtl\">","","## ارزیابی بستهٔ دوم","",f"- وضعیت اجرا: **{status}**",f"- مبنا: Wheel {EXPECTED_VERSION} با SHA-256 `{EXPECTED_WHEEL_SHA256}`؛ MCP SDK `2.3.0`.",f"- هارنس پذیرش: {acceptance.get('completed',0)}/{acceptance.get('planned',0)} نتیجهٔ نهایی؛ شمار وضعیت‌ها: `{json.dumps(acceptance.get('counts',{}),ensure_ascii=False)}`.",f"- Runtime: {core.get('completed',0)}/{core.get('planned',0)} نتیجهٔ نهایی؛ شمار وضعیت‌ها: `{json.dumps(core.get('counts',{}),ensure_ascii=False)}`.","- درخواست بانک/مرجع: صفر؛ Gold معنایی: `GOLD_PENDING`.","","| گیت | نتیجه |","|---|---|"]
    summary.extend(f"| {g} | {v} |" for g,v in report["gates"].items()); summary.extend(["","گزارش و لاگ خام در artifact همین اجرای CI نگهداری می‌شوند.","</div>",""])
    (out/"summary.md").write_text("\n".join(summary),encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf-8") as f:f.write("\n".join(summary))
    print(json.dumps({"status":status,"report":str(reportpath),"acceptance_planned":acceptance.get("planned"),"acceptance_completed":acceptance.get("completed"),"core_planned":core.get("planned"),"core_completed":core.get("completed")},ensure_ascii=False))
    return official_exit_code(report)

if __name__=="__main__": raise SystemExit(main())
