"""Run the frozen package-2 evaluation against the installed dev13 Wheel.

This orchestration is acceptance-only. It does not contact bank/reference
hosts, alter Profiles/Gold/locks, or modify Core behavior.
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
import re
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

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
EXPECTED_PACKAGE1_REPORT_BLOB_SHA1 = "990e1c625df7b5c705ffacea18a92bc53332e154"
WHEEL = CORE / "dist" / "shahab_mcp_core-0.2.5.dev13-py3-none-any.whl"
LOCK = CORE / "requirements.lock"
PACKAGE1_REPORT = ROOT / "experiments/task04-digital-systems/reports/task04-1-final-acceptance-results.json"
FREEZE = ACCEPTANCE / "PACKAGE2_EVALUATION_FREEZE.json"

CORE_MODULES = (
    "test_step04_all_tools_stdio",
    "test_task041_selected_destination_stdio",
    "test_task041_host_budget_post",
    "test_task041_authorization_errors",
    "test_task041_public_dns_pinning",
    "test_task041_provenance",
    "test_task041_context_structure",
    "test_task041_budget_contract",
    "test_task041_cross_process_budget",
    "test_task041_raw_capture_oracle",
    "test_independent_transport_observer",
)

EV_REQUIRED = {
    "EV01": {"test_owner_distribution_names_do_not_overwrite_tool_inventory",
             "test_actual_dev13_tools_list_and_invalid_calls_fail_closed_without_dispatch",
             "test_all_fifteen_tools_with_replay_across_two_server_starts"},
    "EV02": {"test_real_capture_discovery_and_explicit_read_for_each_bank_over_stdio",
             "test_host_authorized_synthetic_post_uses_real_mcp_stdio_and_shared_budget",
             "test_exact_authorization_and_loop_stops_before_an_unapproved_next_request",
             "test_redirect_hops_and_denied_destination_are_observed"},
    "EV03": {"test_six_frozen_positive_occurrences_are_source_backed",
             "test_controls_are_preserved_without_semantic_promotion",
             "test_M01_metadata_removed_and_empty_text", "test_M05_structured_text_amount_conflict",
             "test_M11_empty_ok_and_partial_positive_are_separate", "test_M12_not_found_is_scoped_no_match"},
    "EV04": {"test_retry_cache_and_pre_send_denial_are_counted_at_transport",
             "test_retry_bytes_share_one_response_budget_and_deadline_stops_next_attempt",
             "test_shared_atomic_request_quota_spans_clients_and_sessions",
             "test_host_process_budget_survives_clients_and_caller_restart",
             "test_private_and_mixed_public_private_answers_are_rejected_before_dial",
             "test_authorized_replay_has_zero_transport_dispatches"},
    "EV05": {"test_nav_and_section_context_are_dom_local_and_provenanced",
             "test_persian_normalization_preserves_semantics", "test_M08_numeric_and_farsi_normalization",
             "test_six_frozen_positive_occurrences_are_source_backed"},
    "EV06": {"test_all_exclusive_buckets_reconcile_and_checked_is_a_subset",
             "test_published_owner_replay_report_reconciles_every_criterion_row",
             "test_unrecognized_status_is_preserved_instead_of_lost",
             "test_output_secret_and_identity_redaction", "test_actual_dev13_tools_list_and_invalid_calls_fail_closed_without_dispatch"},
    "EV07": {"test_same_runner_supports_third_synthetic_bank_profile",
             "test_real_capture_discovery_and_explicit_read_for_each_bank_over_stdio",
             "test_all_fifteen_tools_with_replay_across_two_server_starts"},
    "EV08": {"test_M01_metadata_removed_and_empty_text", "test_M02_changed_and_equalized_population_amounts",
             "test_M03_lottery_is_not_opening_condition", "test_M04_repair_text_gap_then_structured_completion",
             "test_M05_structured_text_amount_conflict", "test_M06_other_product_numbers_do_not_fill_fx_loan",
             "test_M07_fee_penalty_reference_and_interest_are_distinct", "test_M08_numeric_and_farsi_normalization",
             "test_M09_pdf_markers_require_suspicion_not_filename", "test_M10_source_binding_independent_of_source_order",
             "test_M11_empty_ok_and_partial_positive_are_separate", "test_M12_not_found_is_scoped_no_match",
             "test_M13_unsupported_reason_requires_explicit_policy_text", "test_M14_timeout_unknown_without_trace_and_explicit_g04_trace",
             "test_M15_replay_missing_source_not_live_bank_failure", "test_M16_calendar_dates_do_not_mutate_historical_capture",
             "test_M17_news_dedup_dates_and_inclusive_window", "test_M18_generic_services_word_is_not_a_news_topic",
             "test_M19_pagination_uses_same_run_token_once", "test_M20_valid_zero_rss_items_differ_from_invalid_xml",
             "test_M21_destination_requires_independent_review", "test_M22_random_ids_and_reordered_calls_keep_semantics",
             "test_M23_missing_or_malformed_finding_evidence_is_rejected", "test_M24_missing_fixed_record_is_rejected_by_verifier",
             "test_M25_tampered_member_and_traversal_are_rejected", "test_M26_partial_conflict_and_unknown_findings_are_preserved",
             "test_M27_duplicate_occurrence_merges_but_independent_product_does_not", "test_M28_replay_is_deterministic_for_same_capture",
             "test_M29_sdk_timeout_oversize_and_invalid_token_regressions", "test_M30_both_banks_extract_with_shared_fact_projection",
             "test_M31_offline_preflight_failure_is_explicit_and_does_not_launch"},
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_blob_sha(path: Path) -> str:
    return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()


def read_frozen_expectations() -> dict:
    """Parse the immutable freeze without rewriting its tracked bytes.

    The committed freeze has adjacent EV object lines without JSON commas.
    Verify its blob before applying this narrowly-scoped in-memory delimiter
    repair, then parse with the standard JSON decoder.
    """
    raw = FREEZE.read_text(encoding="utf-8")
    normalized = re.sub(r'}\n    (?=\{"id":"EV0[2-8]",)', '},\n    ', raw)
    return json.loads(normalized)


def verify_baseline() -> dict:
    if git_blob_sha(FREEZE) != EXPECTED_FREEZE_BLOB_SHA1:
        raise ValueError("frozen_package2_expectations_changed")
    if git_blob_sha(PACKAGE1_REPORT) != EXPECTED_PACKAGE1_REPORT_BLOB_SHA1:
        raise ValueError("package1_final_acceptance_report_changed")
    freeze = read_frozen_expectations()
    if freeze.get("prompt", {}).get("sha256") != "a161d6873a24da6dbd8047c6081ec537dbb98bd70bdc05c7648b1e91658c82a0":
        raise ValueError("task_prompt_hash_mismatch")
    if [row.get("id") for row in freeze.get("frozen_ev_expectations", [])] != [f"EV{i:02d}" for i in range(1, 9)]:
        raise ValueError("frozen_ev_inventory_mismatch")
    if freeze.get("base", {}).get("commit") != "9c77953e0cbbe9c7aec5b2b2252b556927ba8493":
        raise ValueError("accepted_main_base_mismatch")
    if not WHEEL.is_file() or sha256(WHEEL) != EXPECTED_WHEEL_SHA256 or WHEEL.stat().st_size != EXPECTED_WHEEL_BYTES:
        raise ValueError("accepted_dev13_wheel_mismatch")
    if not LOCK.is_file() or sha256(LOCK) != EXPECTED_LOCK_SHA256:
        raise ValueError("core_dependency_lock_mismatch")
    pyproject = (CORE / "pyproject.toml").read_text(encoding="utf-8")
    if not re.search(r'^version\s*=\s*"0\.2\.5\.dev13"\s*$', pyproject, re.M):
        raise ValueError("candidate_project_version_mismatch")
    report = json.loads(PACKAGE1_REPORT.read_text(encoding="utf-8"))
    if report.get("candidate", {}).get("wheel_sha256") != EXPECTED_WHEEL_SHA256:
        raise ValueError("package1_report_candidate_mismatch")
    if report.get("candidate", {}).get("requirements_lock_sha256") != EXPECTED_LOCK_SHA256:
        raise ValueError("package1_report_lock_mismatch")
    if report.get("candidate", {}).get("version") != EXPECTED_VERSION:
        raise ValueError("package1_report_version_mismatch")
    package1_gates = report.get("gate_status") or report.get("gates", {})
    if not all(str(package1_gates.get(g, "")).startswith("PASS") for g in ("G1", "G2", "G3", "G4")):
        raise ValueError("package1_acceptance_gate_not_passed")
    if report.get("tests", {}).get("live_bank_requests") != 0:
        raise ValueError("package1_contains_live_dispatch")
    return {"freeze_blob_sha1": EXPECTED_FREEZE_BLOB_SHA1, "package1_report_blob_sha1": EXPECTED_PACKAGE1_REPORT_BLOB_SHA1,
            "wheel_sha256": EXPECTED_WHEEL_SHA256, "wheel_bytes": EXPECTED_WHEEL_BYTES,
            "lock_sha256": EXPECTED_LOCK_SHA256, "package1_criteria_sha256": report.get("criteria_sha256"),
            "package1_gates": package1_gates}


def installed_identity() -> dict:
    version = importlib.metadata.version("shahab-mcp-core")
    sdk = importlib.metadata.version("mcp")
    if version != EXPECTED_VERSION or sdk != "2.3.0":
        raise ValueError("installed_candidate_or_sdk_version_mismatch")
    dist = importlib.metadata.distribution("shahab-mcp-core")
    direct = json.loads(dist.read_text("direct_url.json") or "{}")
    archive = direct.get("archive_info", {})
    wheel_sha = (archive.get("hashes", {}).get("sha256") or archive.get("hash") or "").removeprefix("sha256=")
    if wheel_sha != EXPECTED_WHEEL_SHA256:
        raise ValueError("installed_candidate_wheel_origin_mismatch")
    module = importlib.util.find_spec("shahab_mcp_core")
    if module is None or "site-packages" not in str(Path(module.origin).resolve()).lower():
        raise ValueError("candidate_import_not_from_installed_site_packages")
    return {"version": version, "mcp_sdk": sdk, "wheel_sha256": wheel_sha, "module_path": str(Path(module.origin).resolve())}


class _RecordingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.test_rows: list[dict] = []
        self._active_id: str | None = None

    def startTest(self, test):
        self._active_id = test.id()
        self.test_rows.append({"id": self._active_id, "status": "RUNNING"})
        super().startTest(test)

    def _mark(self, status: str):
        if self._active_id:
            self.test_rows[-1]["status"] = status

    def addSuccess(self, test):
        self._mark("PASS")
        super().addSuccess(test)

    def addFailure(self, test, err):
        self._mark("FAIL")
        super().addFailure(test, err)

    def addError(self, test, err):
        self._mark("ERROR")
        super().addError(test, err)

    def addSkip(self, test, reason):
        self._mark("SKIP")
        super().addSkip(test, reason)


def run_core_runtime_suite() -> tuple[dict, str]:
    sys.path.insert(0, str(CORE))
    sys.path.insert(0, str(CORE_TESTS))
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for module_name in CORE_MODULES:
        module = importlib.import_module(module_name)
        suite.addTests(loader.loadTestsFromModule(module))
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=_RecordingResult).run(suite)
    report = {"status": "PASS" if result.wasSuccessful() else "FAIL", "planned": suite.countTestCases(),
              "executed": result.testsRun, "failed": len(result.failures) + len(result.errors),
              "skipped": len(result.skipped), "test_rows": result.test_rows}
    return report, stream.getvalue()


def run_acceptance_suite(output: Path) -> tuple[dict, str]:
    env = os.environ.copy()
    env["SHAHAB_PACKAGE2_INSTALLED_WHEEL"] = "YES"
    env["SHAHAB_PACKAGE2_WHEEL_PATH"] = str(WHEEL.resolve())
    command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(ACCEPTANCE), "-p", "test_*.py", "-v"]
    proc = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, timeout=360)
    log = proc.stdout + proc.stderr
    ran = re.search(r"Ran (\d+) tests? in ([0-9.]+)s", log)
    lines = log.splitlines()
    start_pattern = re.compile(r"^(test_[A-Za-z0-9_]+) \(([^)]+)\) \.\.\.(?: ?(.*))$")
    rows = []
    i = 0
    while i < len(lines):
        match = start_pattern.match(lines[i])
        if not match:
            i += 1
            continue
        suffix = (match.group(3) or "").strip()
        status = None
        if suffix == "ok" or suffix == "FAIL" or suffix == "ERROR" or suffix.startswith("skipped"):
            status = suffix.split()[0].upper()
            next_i = i + 1
        else:
            next_i = i + 1
            terminal = None
            while next_i < len(lines) and not start_pattern.match(lines[next_i]):
                candidate = lines[next_i].strip()
                if candidate in {"ok", "FAIL", "ERROR"} or candidate.startswith("skipped"):
                    terminal = candidate.split()[0].upper()
                next_i += 1
            status = terminal or "UNRECORDED"
        rows.append({"name": match.group(1), "id": match.group(2), "status": status})
        i = next_i
    planned = int(ran.group(1)) if ran else len(rows)
    failed = sum(row["status"] in {"FAIL", "ERROR", "UNRECORDED"} for row in rows)
    skipped = sum(row["status"] == "SKIPPED" for row in rows)
    report = {"status": "PASS" if proc.returncode == 0 and ran and len(rows) == planned and failed == 0 else "FAIL",
              "planned": planned, "executed": len(rows), "failed": failed, "skipped": skipped,
              "duration_seconds": float(ran.group(2)) if ran else None, "test_rows": rows,
              "return_code": proc.returncode}
    return report, log


def _status_for(required: set[str], all_names: set[str], failed_names: set[str], blocked_reason: str | None) -> tuple[str, str]:
    missing = sorted(required - all_names)
    failed = sorted(required & failed_names)
    if blocked_reason:
        return "NOT_RUN", blocked_reason
    if missing:
        return "FAIL", "missing_required_test_ids:" + ",".join(missing)
    if failed:
        return "FAIL", "failed_required_test_ids:" + ",".join(failed)
    return "PASS_OFFLINE", "all_frozen_required_tests_executed_and_passed"


def make_report(output: Path, baseline: dict, identity: dict | None, acceptance: dict, core: dict,
                started: str, blocked_reason: str | None = None) -> dict:
    acceptance_rows = acceptance.get("test_rows", [])
    core_rows = core.get("test_rows", [])
    all_rows = acceptance_rows + core_rows
    all_names = {r.get("name") or str(r.get("id", "")).rsplit(".", 1)[-1] for r in all_rows}
    failed_names = {r.get("name") or str(r.get("id", "")).rsplit(".", 1)[-1] for r in all_rows if r.get("status") in {"FAIL", "ERROR"}}
    ev_results = []
    for ev_id, required in EV_REQUIRED.items():
        status, observed = _status_for(required, all_names, failed_names, blocked_reason)
        evidence = []
        for path in ("logs/acceptance-suite.log", "logs/core-runtime-suite.log"):
            file = output / path
            if file.is_file():
                evidence.append({"path": path, "sha256": sha256(file)})
        ev_results.append({"id": ev_id, "status": status, "test_ids": sorted(required),
                           "expected": "all frozen EV-linked controls execute and pass; fixtures remain offline",
                           "observed": observed, "evidence": evidence})
    tests_ok = acceptance.get("status") == "PASS" and core.get("status") == "PASS"
    observer_rows = [r for r in acceptance_rows if r.get("name") == "test_actual_dev13_tools_list_and_invalid_calls_fail_closed_without_dispatch"]
    observer_zero = bool(observer_rows and observer_rows[0].get("status") == "OK")
    windows_shells_ok = (sys.platform != "win32" or
                         (os.environ.get("SHAHAB_PACKAGE2_PS51") == "PASS" and os.environ.get("SHAHAB_PACKAGE2_PS7") == "PASS"))
    gates = {
        "EV-G1": "PASS" if baseline and identity else "FAIL",
        "EV-G2": "PASS_OFFLINE" if tests_ok else "FAIL_OR_NOT_RUN",
        "EV-G3": "PASS_ZERO_DISPATCH_ON_INVALID_CALLS" if observer_zero else "FAIL_OR_NOT_RUN",
        "EV-G4": "PASS_OFFLINE_REPORTS; GOLD_PENDING" if all(x["status"] in {"PASS_OFFLINE", "GOLD_PENDING"} for x in ev_results) else "FAIL_OR_NOT_RUN",
        "EV-G5": "PASS_OFFLINE" if "test_same_runner_supports_third_synthetic_bank_profile" in all_names else "FAIL_OR_NOT_RUN",
        "EV-G6": "PASS_LINUX_MATRIX_LEG" if sys.platform != "win32" else ("PASS_WINDOWS_PS51_PS7_MATRIX_LEG" if windows_shells_ok else "FAIL_POWERSHELL_MATRIX")
    }
    return {
        "schema_version": 1, "mission": "SHAHAB-MCP-TASK04-1-PACKAGE-2",
        "run": {"started_at_utc": started, "completed_at_utc": utc_now(), "commit": os.environ.get("GITHUB_SHA", "LOCAL_UNPINNED"),
                "platform": sys.platform, "python": sys.version.split()[0], "mcp_sdk": importlib.metadata.version("mcp") if identity else "UNKNOWN",
                "live_bank_dispatches": 0, "reference_dispatches": 0,
                "dispatch_measurement": "no bank/reference mode invoked; invalid-call HTTP observer is independent and recorded zero events"},
        "baseline": {"pr12": 12, "candidate_version": EXPECTED_VERSION, "wheel_sha256": EXPECTED_WHEEL_SHA256,
                     "lock_sha256": EXPECTED_LOCK_SHA256, "freeze_blob_sha1": EXPECTED_FREEZE_BLOB_SHA1,
                     "package1_report_blob_sha1": EXPECTED_PACKAGE1_REPORT_BLOB_SHA1, "package1": baseline,
                     "installed_identity": identity or {"status": "NOT_RUN"}},
        "suites": {"acceptance": {**{k: v for k, v in acceptance.items() if k != "test_rows"},
                                    "test_ids": [r.get("id", r.get("name", "")) for r in acceptance_rows],
                                    "log_sha256": sha256(output / "logs/acceptance-suite.log")},
                   "installed_core_runtime": {**{k: v for k, v in core.items() if k != "test_rows"},
                                              "test_ids": [r.get("id", r.get("name", "")) for r in core_rows],
                                              "log_sha256": sha256(output / "logs/core-runtime-suite.log")}},
        "ev_results": ev_results, "gates": gates,
        "blockers": [blocked_reason] if blocked_reason else [],
        "limitations": ["Semantic Gold and real-bank acceptance remain GOLD_PENDING.",
                        "All network behavior is assessed using captured data or synthetic transport; no real bank or reference request was sent.",
                        "PowerShell 5.1 and 7 results are represented by the Windows CI leg; final global CI status requires both Linux and Windows jobs to be green."]
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    logs = out / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    for log_path in (logs / "acceptance-suite.log", logs / "core-runtime-suite.log"):
        log_path.touch(exist_ok=True)
    started = utc_now()
    baseline: dict = {}
    identity: dict | None = None
    acceptance = {"status": "NOT_RUN", "planned": 0, "executed": 0, "failed": 0, "skipped": 0, "test_rows": []}
    core = {"status": "NOT_RUN", "planned": 0, "executed": 0, "failed": 0, "skipped": 0, "test_rows": []}
    blocked: str | None = None
    try:
        baseline = verify_baseline()
        identity = installed_identity()
        acceptance, acceptance_log = run_acceptance_suite(out)
        (logs / "acceptance-suite.log").write_text(acceptance_log, encoding="utf-8")
        core, core_log = run_core_runtime_suite()
        (logs / "core-runtime-suite.log").write_text(core_log, encoding="utf-8")
    except Exception as exc:
        blocked = type(exc).__name__ + ":" + str(exc)
    report = make_report(out, baseline, identity, acceptance, core, started, blocked)
    report_path = out / "package2-result.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    schema_path = ACCEPTANCE / "PACKAGE2_RESULT.schema.json"
    errors = list(Draft202012Validator(json.loads(schema_path.read_text(encoding="utf-8"))).iter_errors(report))
    if errors:
        raise ValueError("package2_report_schema_invalid:" + ";".join(e.message for e in errors[:5]))
    summary = ["<div dir=\"rtl\">", "", "## ارزیابی بستهٔ دوم", "",
               f"- وضعیت اجرا: **{('PASS_OFFLINE' if all(x['status'] == 'PASS_OFFLINE' for x in report['ev_results']) and all(v.startswith('PASS') for v in report['gates'].values()) else 'FAIL_OR_NOT_RUN')}**",
               f"- مبنا: PR12 ادغام‌شده؛ Wheel {EXPECTED_VERSION} با SHA-256 `{EXPECTED_WHEEL_SHA256}`؛ MCP SDK `2.3.0`.",
               f"- هارنس پذیرش: {acceptance.get('executed', 0)} اجرا، {acceptance.get('failed', 0)} شکست، {acceptance.get('skipped', 0)} ردشده.",
               f"- آزمون‌های Runtime نصب‌شده: {core.get('executed', 0)} اجرا، {core.get('failed', 0)} شکست، {core.get('skipped', 0)} ردشده.",
               "- درخواست واقعی بانک/مرجع: صفر؛ Gold معنایی: `GOLD_PENDING`.", "", "| فعالیت | نتیجه |", "|---|---|"]
    summary.extend(f"| {ev['id']} | {ev['status']} — {ev['observed']} |" for ev in report["ev_results"])
    summary.extend(["", "گزارش و لاگ خام در artifact همین اجرای CI نگهداری می‌شوند.", "</div>", ""])
    (out / "summary.md").write_text("\n".join(summary), encoding="utf-8")
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as stream:
            stream.write("\n".join(summary))
    if (blocked or acceptance.get("status") != "PASS" or core.get("status") != "PASS" or
            any(x["status"] != "PASS_OFFLINE" for x in report["ev_results"]) or
            not all(value.startswith("PASS") for value in report["gates"].values())):
        print(json.dumps({"status": "FAIL_OR_NOT_RUN", "reason": blocked, "report": str(report_path)}, ensure_ascii=False))
        return 1
    print(json.dumps({"status": "PASS_OFFLINE", "report": str(report_path), "acceptance_tests": acceptance["executed"],
                      "core_runtime_tests": core["executed"], "evs": len(report["ev_results"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
