"""Exercise the actual Q01-Q09 verifier with synthetic Git commits and pinned evidence."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from mission_gate import Candidate, GateError, L3_CHECKS, L3_CHECKS_V4, assess, digest


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


class MissionGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "نامزد candidate"
        self.repo.mkdir()
        self.evidence = self.root / "شواهد reviewer"
        self.evidence.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "commit.gpgsign", "false")
        self.write("test.py", b"assert result == expected\n")
        self.write("oracle.bin", b"\x00\xff\x01")
        self.write("runner.json", b'{"mode":"strict"}\n')
        self.write("src.py", b"def sample():\n    return 1\n")
        self.doc = {
            "schema_version": 2, "mission_id": "SYNTHETIC-ONLY", "revision": "1",
            "approval_ref": "fixture-only-not-owner-approval",
            "frozen_files": {name: digest((self.repo / name).read_bytes())
                             for name in ("test.py", "oracle.bin", "runner.json")},
            "runner_files": ["runner.json"], "artifact_ids": ["example-artifact"],
            "requirements": [
                {"id": "R1", "applicability": "REQUIRED", "description": "Two required behaviors",
                 "reason": None, "behaviors": [
                     {"id": "B1", "description": "First behavior", "tests": ["T1"],
                      "effectiveness": {"method": "INDEPENDENT_ALTERNATIVE",
                                        "rationale": "Synthetic independent comparison", "specification": "runner.json", "cases": []}},
                     {"id": "B2", "description": "Second behavior", "tests": ["T2"],
                      "effectiveness": {"method": "INDEPENDENT_ALTERNATIVE",
                                        "rationale": "Synthetic independent comparison", "specification": "runner.json", "cases": []}}]},
                {"id": "R2", "applicability": "NOT_APPLICABLE", "description": "Excluded by fixture",
                 "reason": "Explicit synthetic scope exclusion", "behaviors": []}],
            "tests": [
                {"id": "T1", "file": "test.py", "assertion": "assert exact data",
                 "expected": "reference bytes", "oracle_files": ["oracle.bin"],
                 "lanes": ["linux", "windows"], "required_subtests": {"linux": ["unicode"], "windows": ["unicode"]}},
                {"id": "T2", "file": "test.py", "assertion": "assert boundary",
                 "expected": "expected boundary", "oracle_files": ["oracle.bin"],
                 "lanes": ["linux"], "required_subtests": {"linux": []}}]}
        self.pin = self.save_contract()
        self.candidate = self.commit()
        self.identity = {"mission_id": self.doc["mission_id"], "contract_sha256": self.pin,
                         "candidate_commit": self.candidate.commit}
        self.execution = {"identity": self.identity.copy(), "artifacts": {
            "example-artifact": self.ev("artifact.whl", b"synthetic artifact")},
            "runs": [
                {"id": lane, "return_code": 0, "raw_log": self.ev(lane + ".log", b"synthetic test execution\n"),
                 "test_rows": [{"id": tid, "status": "PASS", "started": True,
                                "subtests": [{"id": "unicode", "status": "PASS"}] if tid == "T1" else []}
                               for tid in ids]}
                for lane, ids in (("linux", ["T1", "T2"]), ("windows", ["T1"]))], "faults": []}
        self.review = {"identity": self.identity.copy(), "execution_sha256": digest(encoded(self.execution)),
                       "reviewer_ref": "synthetic reviewer only",
                       "behaviors": [{"id": bid, "L1": "PASS", "L3": "PASS",
                                      "implementation_refs": [{"path": "src.py", "start_line": 1, "end_line": 2}],
                                      "assessment_refs": [{"path": "test.py", "start_line": 1, "end_line": 1},
                                                          {"path": "runner.json", "sha256": self.doc["frozen_files"]["runner.json"]},
                                                          {"path": "oracle.bin", "sha256": self.doc["frozen_files"]["oracle.bin"]}],
                                      "rationale": "Synthetic fixture, not a real review",
                                      "checks": {name: {"status": "PASS", "rationale": "Synthetic review only"}
                                                 for name in L3_CHECKS},
                                      "effectiveness_evidence": [self.ev(bid + ".txt", b"synthetic evidence")]} 
                                     for bid in ("B1", "B2")]}
        self.bind_review_axes()

    def bind_review_axes(self):
        for row in self.review["behaviors"]:
            bid = row["id"]
            behavior = next(b for req in self.doc["requirements"] for b in req["behaviors"] if b["id"] == bid)
            tests = [t for t in self.doc["tests"] if t["id"] in behavior["tests"]]
            lanes = {lane for t in tests for lane in t["lanes"]}
            refs = [r["raw_log"] for r in self.execution["runs"] if r["id"] in lanes]
            contract_ref = {"path": "approval.json", "sha256": self.pin}
            for axis, check in row["checks"].items():
                check.update(criterion={"requirement": "R1", "behavior": bid, "axis": axis,
                                        "contract_sha256": self.pin},
                             source_refs=[contract_ref, *row["implementation_refs"], *row["assessment_refs"]],
                             evidence_refs=[*refs, *row["effectiveness_evidence"],
                                            *(f["raw_log"] for f in self.execution["faults"]
                                              if f["id"] in {c["id"] for c in behavior["effectiveness"]["cases"]})])

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE)

    def write(self, path, data):
        dest = self.repo / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)

    def ev(self, path, data):
        (self.evidence / path).write_bytes(data)
        return {"path": path, "sha256": digest(data)}

    def save_contract(self):
        data = encoded(self.doc)
        self.write("approval.json", data)
        return digest(data)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "synthetic fixture")
        return Candidate(self.repo, self.git("rev-parse", "HEAD").decode().strip())

    def preflight(self, candidate=None, pin=None):
        return assess(candidate or self.candidate, "approval.json", self.pin if pin is None else pin)

    def full(self, *, execution=None, review=None, execution_pin=None, review_pin=None, owner=False, decision=None):
        execution = self.execution if execution is None else execution
        review = copy.deepcopy(self.review if review is None else review)
        eraw = encoded(execution)
        epin = execution_pin or digest(eraw)
        # Independent fixture author deliberately binds the supplied result to the review.
        review["execution_sha256"] = epin
        rraw = encoded(review)
        rpin = review_pin or digest(rraw)
        opts = dict(execution=eraw, execution_pin=epin, review=rraw, review_pin=rpin,
                    evidence_root=self.evidence)
        if owner:
            owner_doc = {"identity": self.identity.copy(), "execution_sha256": epin,
                         "independent_review_sha256": rpin, "decision": "APPROVED",
                         "owner_ref": "synthetic decision only", "semantic_review": {
                             "decision": "CONFIRMED_ALL_CLAIMS", "review_sha256": rpin,
                             "behavior_ids": ["B1", "B2"], "axes": list(L3_CHECKS)}} if decision is None else decision
            opts.update(decision=encoded(owner_doc), decision_pin=digest(encoded(owner_doc)))
        return assess(self.candidate, "approval.json", self.pin, **opts)

    def bind(self):
        self.pin = self.save_contract()
        self.candidate = self.commit()
        self.identity = {"mission_id": self.doc["mission_id"], "contract_sha256": self.pin,
                         "candidate_commit": self.candidate.commit}
        self.execution["identity"] = self.identity.copy()
        self.review["identity"] = self.identity.copy()
        if self.doc["schema_version"] == 2:
            self.bind_review_axes()

    def install_fault_case(self, weak=False):
        # Real isolated Python assertion: valid implementation returns 1; mutant returns 2.
        # The weak variant proves that a green baseline alone cannot establish effectiveness.
        test = ("from src import sample\n"
                "assert sample() == 1\n" if not weak else
                "from src import sample\nsample()\nassert True\n")
        self.write("test.py", test.encode())
        self.write("fault.txt", b"Replace return value 1 with 2; T2 must fail its value assertion.\n")
        self.doc["frozen_files"]["test.py"] = digest((self.repo / "test.py").read_bytes())
        self.doc["frozen_files"]["fault.txt"] = digest((self.repo / "fault.txt").read_bytes())
        self.doc["requirements"][0]["behaviors"][1]["effectiveness"] = {
            "method": "FAULT_CASES", "rationale": "Detect incorrect value with independent expected value",
            "specification": None,
            "cases": [{"id": "F1", "description": "Wrong result", "lane": "linux",
                       "tests": ["T2"], "changed_paths": ["src.py"], "specification": "fault.txt"}]}
        self.bind()
        self.review["behaviors"][1]["assessment_refs"].append({"path": "fault.txt", "sha256": self.doc["frozen_files"]["fault.txt"]})
        base = subprocess.run([sys.executable, "-B", "test.py"], cwd=self.repo, capture_output=True)
        self.assertEqual(base.returncode, 0, base.stderr)
        # Record the actual test output alongside the other synthetic fixture rows.
        self.execution["runs"][0]["raw_log"] = self.ev("linux.log",
            b"Baseline test.py return code 0\n" + base.stdout + base.stderr)
        self.write("src.py", b"def sample():\n    return 2\n")
        mutant = self.commit()
        result = subprocess.run([sys.executable, "-B", "test.py"], cwd=self.repo, capture_output=True)
        status = "PASS" if result.returncode == 0 else (
            "FAIL" if b"AssertionError" in result.stderr else "ERROR")
        delta = self.candidate.git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                                   "--binary", "--full-index", self.candidate.commit, mutant.commit, "--")
        self.execution["faults"] = [{
            "id": "F1", "mutant_commit": mutant.commit, "diff_sha256": digest(delta),
            "return_code": result.returncode,
            "raw_log": self.ev("fault.log", b"Mutant execution\n" + result.stdout + result.stderr),
            "test_rows": [{"id": "T2", "status": status, "started": True, "subtests": []}]}]
        self.assertEqual(status, "PASS" if weak else "FAIL")
        self.bind_review_axes()
        return mutant

    def test_actual_mutant_detected_by_real_assertion(self):
        self.install_fault_case()
        result = self.full()
        self.assertEqual(result["status"], "OWNER_SEMANTIC_REVIEW_REQUIRED")
        self.assertEqual(result["rows"][1]["effectiveness"], "CLAIM_SUPPORTED_STRUCTURALLY")

    def test_actual_surviving_mutant_blocks_green_baseline(self):
        self.install_fault_case(weak=True)
        result = self.full()
        self.assertEqual(result["status"], "NOT_ACCEPTABLE")
        self.assertEqual(result["rows"][1]["L2"], "PASS")
        self.assertEqual(result["rows"][1]["L3"], "FAIL")
        with self.assertRaisesRegex(GateError, "cannot_approve"):
            self.full(owner=True)

    def test_missing_fault_or_fake_crash_or_diff_rejected(self):
        self.install_fault_case()
        evidence = copy.deepcopy(self.execution)
        evidence["faults"] = []
        with self.assertRaisesRegex(GateError, "fault_inventory_mismatch"):
            self.full(execution=evidence)
        evidence = copy.deepcopy(self.execution)
        evidence["faults"][0]["test_rows"][0]["status"] = "ERROR"
        self.assertEqual(self.full(execution=evidence)["status"], "NOT_ACCEPTABLE")
        evidence = copy.deepcopy(self.execution)
        evidence["faults"][0]["diff_sha256"] = "0" * 64
        with self.assertRaisesRegex(GateError, "fault_diff_mismatch"):
            self.full(execution=evidence)

    def test_fault_cannot_modify_frozen_assertions(self):
        self.install_fault_case()
        self.write("test.py", b"assert False\n")
        mutant = self.commit()
        self.execution["faults"][0]["mutant_commit"] = mutant.commit
        with self.assertRaisesRegex(GateError, "fault_changed_paths_mismatch"):
            self.full()

    def test_l3_cannot_omit_dimensions_or_approve_failed_dimension(self):
        review = copy.deepcopy(self.review)
        review["behaviors"][0]["checks"].pop("oracle")
        with self.assertRaisesRegex(GateError, "l3_check_inventory"):
            self.full(review=review)
        review = copy.deepcopy(self.review)
        review["behaviors"][0]["checks"]["oracle"]["status"] = "UNVERIFIED"
        with self.assertRaisesRegex(GateError, "l3_check_not_passed"):
            self.full(review=review)

    def test_alternative_requires_independent_evidence(self):
        review = copy.deepcopy(self.review)
        review["behaviors"][0]["effectiveness_evidence"] = []
        with self.assertRaisesRegex(GateError, "alternative_evidence_missing"):
            self.full(review=review)

    def test_alternative_requires_frozen_specification(self):
        self.doc["requirements"][0]["behaviors"][0]["effectiveness"]["specification"] = "src.py"
        self.bind()
        with self.assertRaisesRegex(GateError, "alternative_specification_missing"):
            self.preflight()

    def test_fault_specification_must_be_reviewed(self):
        self.install_fault_case()
        review = copy.deepcopy(self.review)
        review["behaviors"][1]["assessment_refs"].pop()
        with self.assertRaisesRegex(GateError, "review_missing_test_or_oracle_reference"):
            self.full(review=review)

    def test_legacy_contract_read_only_not_accepted(self):
        self.doc["schema_version"] = 1
        for behavior in self.doc["requirements"][0]["behaviors"]:
            behavior.pop("effectiveness")
        self.bind()
        self.assertEqual(self.preflight()["acceptance"], "NOT_ASSESSED")
        with self.assertRaisesRegex(GateError, "legacy_contract_requires_approved_v2"):
            self.full()

    def test_preflight_is_not_acceptance(self):
        result = self.preflight()
        self.assertEqual(result["status"], "CONTRACT_INTEGRITY_OK")
        self.assertEqual(result["acceptance"], "NOT_ASSESSED")
        self.assertEqual((result["required_requirements"], result["not_applicable_requirements"],
                          result["required_behaviors"], result["required_test_lane_pairs"]), (1, 1, 2, 3))

    def test_changed_assertion_rejected(self):
        self.write("test.py", b"assert True\n")
        with self.assertRaisesRegex(GateError, "frozen_file_changed:test.py"):
            self.preflight(self.commit())

    def test_delete_oracle_or_runner_rejected(self):
        for path in ("oracle.bin", "runner.json"):
            with self.subTest(path=path):
                old = (self.repo / path).read_bytes()
                (self.repo / path).unlink()
                with self.assertRaisesRegex(GateError, "missing_or_ambiguous_git_file"):
                    self.preflight(self.commit())
                self.write(path, old)
                self.commit()

    def test_self_rehash_and_remove_requirement_rejected(self):
        self.write("test.py", b"assert True\n")
        self.doc["frozen_files"]["test.py"] = digest(b"assert True\n")
        self.doc["requirements"].pop(0)
        self.save_contract()
        with self.assertRaisesRegex(GateError, "hash_mismatch:contract"):
            self.preflight(self.commit())

    def test_uncovered_required_behavior_rejected_even_in_new_pin(self):
        self.doc["requirements"][0]["behaviors"][0]["tests"] = []
        pin = self.save_contract()
        with self.assertRaisesRegex(GateError, "inventory:B1"):
            self.preflight(self.commit(), pin)

    def test_duplicate_json_rejected(self):
        self.write("approval.json", b'{"mission_id":"a","mission_id":"b"}')
        candidate = self.commit()
        with self.assertRaisesRegex(GateError, "duplicate_json_key"):
            self.preflight(candidate, digest(candidate.read("approval.json")))

    def test_candidate_commit_not_worktree(self):
        self.write("test.py", b"assert True\n")
        self.assertEqual(self.preflight()["acceptance"], "NOT_ASSESSED")
        with self.assertRaisesRegex(GateError, "full_sha"):
            Candidate(self.repo, "HEAD")

    def test_engineering_changes_and_additional_tests_allowed(self):
        self.write("src.py", b"def sample():\n    return 2\n")
        self.write("additional_test.py", b"assert True\n")
        self.assertEqual(self.preflight(self.commit())["status"], "CONTRACT_INTEGRITY_OK")

    def test_all_levels_require_separate_owner_decision(self):
        self.assertEqual(self.full()["status"], "OWNER_SEMANTIC_REVIEW_REQUIRED")
        self.assertEqual(self.full(owner=True)["status"], "OWNER_DECISION_PIN_VERIFIED")

    def test_level3_not_inferred_from_test_pass(self):
        self.review["behaviors"][0]["L3"] = "PARTIAL"
        result = self.full()
        self.assertEqual(result["status"], "NOT_ACCEPTABLE")
        self.assertEqual(result["rows"][0]["L2"], "PASS")
        self.assertEqual(result["rows"][0]["L3"], "PARTIAL")
        with self.assertRaisesRegex(GateError, "cannot_approve"):
            self.full(owner=True)

    def test_level1_not_inferred_from_review_or_test_pass(self):
        self.review["behaviors"][0]["L1"] = "UNVERIFIED"
        self.assertEqual(self.full()["status"], "NOT_ACCEPTABLE")

    def test_missing_lane_or_required_test_or_subtest(self):
        for mode in ("lane", "test", "subtest"):
            with self.subTest(mode=mode):
                result = copy.deepcopy(self.execution)
                if mode == "lane":
                    result["runs"].pop()
                elif mode == "test":
                    result["runs"][0]["test_rows"].pop()
                else:
                    result["runs"][0]["test_rows"][0]["subtests"] = []
                with self.assertRaisesRegex(GateError, "required_lane|missing_required_test|missing_required_subtest"):
                    self.full(execution=result)

    def test_nonpass_status_and_subtests_fail(self):
        for status in ("SKIP", "XFAIL", "EXPECTED_FAILURE", "NOT_RUN", "UNKNOWN", "ERROR"):
            with self.subTest(status=status):
                result = copy.deepcopy(self.execution)
                result["runs"][0]["test_rows"][0]["status"] = status
                self.assertEqual(self.full(execution=result)["status"], "NOT_ACCEPTABLE")
        result = copy.deepcopy(self.execution)
        result["runs"][0]["test_rows"][0]["subtests"][0]["status"] = "FAIL"
        self.assertEqual(self.full(execution=result)["status"], "NOT_ACCEPTABLE")
        result = copy.deepcopy(self.execution)
        result["runs"][0]["return_code"] = 1
        self.assertEqual(self.full(execution=result)["status"], "NOT_ACCEPTABLE")

    def test_mixed_suite_preserves_individual_results(self):
        execution = copy.deepcopy(self.execution)
        execution["runs"][0]["return_code"] = 1
        execution["runs"][0]["test_rows"][1]["status"] = "FAIL"
        result = self.full(execution=execution)
        self.assertEqual(result["status"], "NOT_ACCEPTABLE")
        self.assertEqual([r["L2"] for r in result["rows"]], ["PASS", "FAIL"])
        self.assertEqual([r["status"] for r in result["suite_gates"]], ["FAIL", "PASS"])
        self.assertEqual([t["raw_status"] for t in result["test_outcomes"]], ["PASS", "FAIL", "PASS"])
        with self.assertRaisesRegex(GateError, "cannot_approve"):
            self.full(execution=execution, owner=True)

    def test_nonzero_process_or_extra_failure_blocks_without_relabeling(self):
        for extra in (False, True):
            execution = copy.deepcopy(self.execution)
            if extra:
                execution["runs"][0]["test_rows"].append({"id": "SUPPLEMENT", "status": "FAIL", "started": True, "subtests": []})
            else:
                execution["runs"][0]["return_code"] = 1
            result = self.full(execution=execution)
            self.assertEqual(result["status"], "NOT_ACCEPTABLE")
            self.assertEqual([r["L2"] for r in result["rows"]], ["PASS", "PASS"])
            self.assertEqual(result["suite_gates"][0]["status"], "FAIL")

    def test_unstarted_skip_and_unknown_not_false_fail(self):
        for status, started, expected in (("SKIP", True, "NOT_RUN"), ("PASS", False, "NOT_RUN"),
                                          ("XFAIL", True, "UNVERIFIED")):
            execution = copy.deepcopy(self.execution)
            execution["runs"][0]["test_rows"][1].update(status=status, started=started)
            result = self.full(execution=execution)
            self.assertEqual(result["rows"][1]["L2"], expected)
            self.assertEqual(result["rows"][0]["L2"], "PASS")
            self.assertEqual(result["status"], "NOT_ACCEPTABLE")

    def test_axis_evidence_not_just_reason(self):
        review = copy.deepcopy(self.review)
        review["behaviors"][0]["checks"]["scope"] = {"status": "PASS", "rationale": "fabricated"}
        with self.assertRaisesRegex(GateError, "fields:l3_check:scope"):
            self.full(review=review)
        review = copy.deepcopy(self.review)
        review["behaviors"][0]["checks"]["oracle"]["source_refs"] = [{"path": "src.py", "start_line": 1, "end_line": 1}]
        with self.assertRaisesRegex(GateError, "l3_axis_source_coverage"):
            self.full(review=review)
        review = copy.deepcopy(self.review)
        review["behaviors"][0]["checks"]["assertions"]["evidence_refs"] = [self.execution["artifacts"]["example-artifact"]]
        with self.assertRaisesRegex(GateError, "l3_axis_execution_coverage"):
            self.full(review=review)
        review = copy.deepcopy(self.review)
        review["behaviors"][0]["checks"]["scope"]["criterion"]["behavior"] = "B2"
        with self.assertRaisesRegex(GateError, "l3_criterion_mismatch"):
            self.full(review=review)

    def test_self_pinned_semantic_claim_remains_unverified(self):
        review = copy.deepcopy(self.review)
        for row in review["behaviors"]:
            row["rationale"] = "Intentionally false fixture claim"
            for c in row["checks"].values():
                c["rationale"] = "Intentionally false fixture rationale"
        result = self.full(review=review)
        self.assertEqual(result["status"], "OWNER_SEMANTIC_REVIEW_REQUIRED")
        self.assertEqual(result["acceptance"], "NOT_ACCEPTED")
        self.assertFalse(result["semantic_truth_verified_by_machine"])
        self.assertTrue(all(r["L3"] == "UNVERIFIED" and r["L3_claim"] == "PASS" for r in result["rows"]))

    def test_ordinary_approval_cannot_replace_semantic_adjudication(self):
        decision = {"identity": self.identity.copy(), "execution_sha256": digest(encoded(self.execution)),
                    "independent_review_sha256": digest(encoded(self.review)), "decision": "APPROVED",
                    "owner_ref": "synthetic owner"}
        with self.assertRaisesRegex(GateError, "fields:owner_decision"):
            self.full(owner=True, decision=decision)
        decision["semantic_review"] = {"decision": "CONFIRMED_ALL_CLAIMS", "review_sha256": digest(encoded(self.review)),
                                       "behavior_ids": ["B1"], "axes": list(L3_CHECKS)}
        with self.assertRaisesRegex(GateError, "owner_semantic_review_mismatch"):
            self.full(owner=True, decision=decision)

    def test_frozen_direct_comparison_catches_false_pass(self):
        self.doc["tests"][1]["comparisons"] = {"linux": [{"id": "exact", "expected_file": "oracle.bin"}]}
        self.bind()
        row = self.execution["runs"][0]["test_rows"][1]
        row["comparisons"] = [{"id": "exact", "actual": self.ev("observed.bin", b"wrong")}]
        result = self.full()
        self.assertEqual(result["status"], "NOT_ACCEPTABLE")
        self.assertEqual(result["rows"][1]["L2"], "FAIL")
        self.assertEqual(result["rows"][1]["L3"], "FAIL")
        self.assertEqual(result["test_outcomes"][1]["raw_status"], "PASS")
        self.assertEqual(result["test_outcomes"][1]["comparisons"][0]["status"], "FAIL")
        row["comparisons"][0]["actual"] = self.ev("observed.bin", b"\x00\xff\x01")
        self.assertEqual(self.full()["status"], "OWNER_SEMANTIC_REVIEW_REQUIRED")
        row["comparisons"] = []
        with self.assertRaisesRegex(GateError, "comparison_inventory_mismatch"):
            self.full()

    def test_no_missing_review_rows_or_oracle(self):
        review = copy.deepcopy(self.review)
        review["behaviors"].pop()
        with self.assertRaisesRegex(GateError, "review_behavior_inventory"):
            self.full(review=review)
        review = copy.deepcopy(self.review)
        review["behaviors"][0]["assessment_refs"].pop()
        with self.assertRaisesRegex(GateError, "review_missing_test_or_oracle"):
            self.full(review=review)

    def test_pin_and_commit_binding(self):
        with self.assertRaisesRegex(GateError, "hash_mismatch:execution"):
            self.full(execution_pin="0" * 64)
        with self.assertRaisesRegex(GateError, "hash_mismatch:independent_review"):
            self.full(review_pin="0" * 64)
        result = copy.deepcopy(self.execution)
        result["identity"]["candidate_commit"] = "0" * 40
        with self.assertRaisesRegex(GateError, "execution_identity_mismatch"):
            self.full(execution=result)

    def test_tampered_artifact_or_raw_evidence_rejected(self):
        (self.evidence / "artifact.whl").write_bytes(b"changed")
        with self.assertRaisesRegex(GateError, "evidence_hash_mismatch:artifact.whl"):
            self.full()
        (self.evidence / "artifact.whl").write_bytes(b"synthetic artifact")
        (self.evidence / "linux.log").write_bytes(b"changed")
        with self.assertRaisesRegex(GateError, "evidence_hash_mismatch:linux.log"):
            self.full()

    def test_owner_decision_wrong_identity_rejected(self):
        decision = {"identity": {**self.identity, "candidate_commit": "0" * 40},
                    "execution_sha256": digest(encoded(self.execution)),
                    "independent_review_sha256": digest(encoded(self.review)),
                    "decision": "APPROVED", "owner_ref": "synthetic only", "semantic_review": {}}
        with self.assertRaisesRegex(GateError, "owner_decision_mismatch"):
            self.full(owner=True, decision=decision)

    def test_git_symlink_and_path_traversal_rejected(self):
        with self.assertRaisesRegex(GateError, "invalid_relative_path"):
            self.candidate.read("../outside")
        oid = self.git("hash-object", "-w", "src.py").decode().strip()
        self.git("update-index", "--add", "--cacheinfo", "120000," + oid + ",link")
        self.git("commit", "-qm", "add git symlink")
        candidate = Candidate(self.repo, self.git("rev-parse", "HEAD").decode().strip())
        with self.assertRaisesRegex(GateError, "not_regular_git_file"):
            candidate.read("link")

    def test_cli_exit_codes_and_no_fake_acceptance(self):
        cmd = [sys.executable, str(Path(__file__).with_name("mission_gate.py")), "preflight",
               "--repo", str(self.repo), "--commit", self.candidate.commit,
               "--contract", "approval.json", "--contract-sha256"]
        ok = subprocess.run(cmd + [self.pin], capture_output=True, check=False)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        self.assertEqual(json.loads(ok.stdout)["acceptance"], "NOT_ASSESSED")
        bad = subprocess.run(cmd + ["0" * 64], capture_output=True, check=False)
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(json.loads(bad.stdout)["status"], "REJECTED")


    def real_control_fixture(self, variant="correct", *, deferred=False):
        """One independent, offline miniature mission; actual subprocess outputs, no product code."""
        good = b"def sample(n):\n    return 1 if n > 0 else 0\n"
        wrong = b"def sample(n):\n    return 1\n"
        if variant == "missing":
            (self.repo / "src.py").unlink()
        else:
            self.write("src.py", wrong if variant == "wrong" else good)
        self.write("positive.bin", b"1\n")
        self.write("zero.bin", b"0\n")
        self.write("test.py", b"import pathlib, sys\nfrom src import sample\nn = int(sys.argv[1])\nexpected = pathlib.Path(sys.argv[2]).read_bytes()\nactual = (str(sample(n)) + '\\n').encode('ascii')\nsys.stdout.buffer.write(actual)\nif actual != expected:\n    raise AssertionError('output differs from frozen oracle')\n")
        self.write("fault.txt", b"Change the zero-input output from 0 to 1. The test must detect this specific fault.\n")
        cases = [("positive", 1)] if variant == "weak" else [("positive", 1), ("zero", 0)]
        tids = [name for name, _ in cases]
        fault_tid = tids[-1]
        self.doc = {"schema_version": 2, "mission_id": "PR21-CONTROLS-SYNTHETIC-ONLY", "revision": "1",
                    "approval_ref": "test-fixture-only-not-owner-approval", "runner_files": ["test.py"],
                    "artifact_ids": [], "frozen_files": {p: digest((self.repo / p).read_bytes())
                        for p in ("test.py", "positive.bin", "zero.bin", "fault.txt")},
                    "requirements": [{"id": "R1", "applicability": "REQUIRED", "reason": None,
                        "description": "Return 1 for positive input and 0 for zero input.", "behaviors": [{
                            "id": "B1", "description": "Both approved input classes must return exact values.",
                            "tests": tids, "effectiveness": {"method": "FAULT_CASES",
                                "rationale": "Zero input must be distinguished from positive input.",
                                "specification": None, "cases": [{"id": "F1", "description": "Wrong zero result",
                                    "lane": "local", "tests": [fault_tid], "changed_paths": ["src.py"],
                                    "specification": "fault.txt"}]}}]}],
                    "tests": [{"id": name, "file": "test.py", "assertion": "Compare actual value with frozen bytes",
                        "expected": "Exact oracle bytes", "oracle_files": [name + ".bin"], "lanes": ["local"],
                        "required_subtests": {"local": []}, "comparisons": {"local": [{"id": "value",
                            "expected_file": name + ".bin"}]}} for name, _ in cases]}
        if deferred:
            # Design/approval precedes executable creation, not merely execution.
            self.doc["schema_version"] = 3
            test_bytes = (self.repo / "test.py").read_bytes()
            del self.doc["frozen_files"]["test.py"]
            (self.repo / "test.py").unlink()
            self.pin = self.save_contract()
            design = self.commit()
            with self.assertRaisesRegex(GateError, "missing_or_ambiguous_git_file:test.py"):
                design.read("test.py")
            preflight = self.preflight(design)
            self.assertEqual(preflight["status"], "CONTRACT_INTEGRITY_OK")
            self.assertEqual(preflight["acceptance"], "NOT_ASSESSED")
            self.assertEqual(preflight["test_implementation"], "DEFERRED_TO_EXECUTION_AND_REVIEW")
            # Executor supplies code against the unchanged design, with no new approval pin.
            self.write("test.py", test_bytes)
            self.candidate = self.commit()
            self.assertEqual(digest(self.candidate.read("approval.json")), self.pin)
        else:
            self.pin = self.save_contract()
            self.candidate = self.commit()
        self.identity = {"mission_id": self.doc["mission_id"], "contract_sha256": self.pin,
                         "candidate_commit": self.candidate.commit}

        def observe(name, value, prefix, comparison=True):
            p = subprocess.run([sys.executable, "-B", "test.py", str(value), name + ".bin"],
                               cwd=self.repo, capture_output=True, timeout=20)
            status = "PASS" if p.returncode == 0 else ("FAIL" if b"AssertionError: output differs" in p.stderr else "ERROR")
            row = {"id": name, "started": True, "status": status, "subtests": []}
            if comparison:
                row["comparisons"] = [{"id": "value", "actual": self.ev(prefix + "-" + name + ".bin", p.stdout)}]
            log = (name + " return_code=" + str(p.returncode) + " status=" + status + "\n").encode() + p.stdout + p.stderr
            return row, p.returncode, log

        baseline = [observe(name, value, "baseline") for name, value in cases]
        baseline_ref = self.ev("real-baseline.log", b"\n".join(x[2] for x in baseline))
        # For a baseline already returning 1 on zero, a different incorrect result
        # preserves a real nonempty diff; the weak test still cannot see the defect.
        mutant_src = b"def sample(n):\n    return 1 if n > 0 else 2\n" if variant == "wrong" else wrong
        self.write("src.py", mutant_src)
        mutant = self.commit()
        fault = observe(fault_tid, dict(cases)[fault_tid], "mutant", False)
        fault_ref = self.ev("real-fault.log", fault[2])
        if variant == "weak":
            # The omitted approved input really is wrong on the mutant, despite the green narrow test.
            omitted = observe("zero", 0, "omitted", False)
            self.assertEqual(omitted[0]["status"], "FAIL")
            self.ev("omitted-behavior.log", omitted[2])
        delta = self.candidate.git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                                   "--binary", "--full-index", self.candidate.commit, mutant.commit, "--")
        self.execution = {"identity": self.identity.copy(), "artifacts": {}, "runs": [{"id": "local",
            "return_code": int(any(x[1] != 0 for x in baseline)), "raw_log": baseline_ref,
            "test_rows": [x[0] for x in baseline]}], "faults": [{"id": "F1", "mutant_commit": mutant.commit,
            "diff_sha256": digest(delta), "return_code": fault[1], "raw_log": fault_ref, "test_rows": [fault[0]]}]}
        # Check implementation existence against the exact baseline Git object, not the mutant worktree.
        if variant == "missing":
            with self.assertRaisesRegex(GateError, "missing_or_ambiguous_git_file:src.py"):
                self.candidate.read("src.py")
        else:
            self.assertIn(b"def sample(n):", self.candidate.read("src.py"))
        complete_claim = variant != "missing"
        self.review = {"identity": self.identity.copy(), "execution_sha256": digest(encoded(self.execution)),
            "reviewer_ref": "synthetic independent fixture, not a real owner", "behaviors": [{"id": "B1",
                "L1": "PASS" if complete_claim else "FAIL", "L3": "PASS" if complete_claim else "FAIL",
                "implementation_refs": [{"path": "src.py", "sha256": digest(self.candidate.read("src.py"))}] if complete_claim else [],
                "assessment_refs": [{"path": p, "sha256": self.doc["frozen_files"][p]} for p in self.doc["frozen_files"]],
                "rationale": "Synthetic adversarial claim" if complete_claim else "Implementation file absent in exact Git commit",
                "checks": {axis: {"status": "PASS" if complete_claim else "FAIL", "rationale": "Fixture-only assessment"}
                           for axis in L3_CHECKS}, "effectiveness_evidence": []}]}
        if deferred:
            manifest = {"test.py": digest(self.candidate.read("test.py"))}
            self.execution["test_implementation"] = manifest.copy()
            self.review["test_implementation"] = manifest.copy()
            self.review["behaviors"][0]["assessment_refs"].append({"path": "test.py", "sha256": manifest["test.py"]})
        self.bind_review_axes()
        self.assertEqual([x[0]["status"] for x in baseline],
                         ["ERROR"] * len(cases) if variant == "missing" else
                         ["PASS", "FAIL"] if variant == "wrong" else ["PASS"] * len(cases))
        self.assertEqual(fault[0]["status"], "PASS" if variant == "weak" else "FAIL")

    def real_control_cli(self, *, release=False, decision=None, execution_pin=None, review_pin=None):
        """Exercise the production CLI from the trusted test directory, not candidate code."""
        eraw = encoded(self.execution)
        epin = digest(eraw)
        review = copy.deepcopy(self.review)
        review["execution_sha256"] = epin
        rraw = encoded(review)
        rpin = digest(rraw)
        (self.evidence / "execution.json").write_bytes(eraw)
        (self.evidence / "review.json").write_bytes(rraw)
        cmd = [sys.executable, "-I", "-B", str(Path(__file__).with_name("mission_gate.py")),
               "release-check" if release else "review", "--repo", str(self.repo), "--commit", self.candidate.commit,
               "--contract", "approval.json", "--contract-sha256", self.pin,
               "--execution", str(self.evidence / "execution.json"), "--execution-sha256", execution_pin or epin,
               "--review", str(self.evidence / "review.json"), "--review-sha256", review_pin or rpin,
               "--evidence-root", str(self.evidence)]
        if decision is not None:
            owner = {"identity": self.identity.copy(), "execution_sha256": epin,
                     "independent_review_sha256": rpin, "decision": "APPROVED", "owner_ref": "synthetic test ONLY",
                     "semantic_review": {"decision": "CONFIRMED_ALL_CLAIMS", "review_sha256": rpin,
                                         "behavior_ids": ["B1"], "axes": list(L3_CHECKS)}}
            if decision == "incomplete":
                owner["semantic_review"]["axes"].pop()
            raw = encoded(owner)
            (self.evidence / "decision.json").write_bytes(raw)
            cmd += ["--decision", str(self.evidence / "decision.json"), "--decision-sha256", digest(raw)]
        p = subprocess.run(cmd, capture_output=True, timeout=60)
        result = json.loads(p.stdout)
        return p.returncode, result

    def test_closure_01_missing_implementation(self):
        self.real_control_fixture("missing")
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"], result["rows"][0]["L1"]), (1, "NOT_ACCEPTABLE", "FAIL"))
        # A false presence assertion cannot point to a nonexistent source in the exact commit.
        row = self.review["behaviors"][0]
        row["L1"] = "PASS"
        row["implementation_refs"] = [{"path": "src.py", "start_line": 1, "end_line": 2}]
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"]), (1, "REJECTED"))
        self.assertIn("missing_or_ambiguous_git_file:src.py", result["reason"])

    def test_closure_02_actual_failed_test_and_false_pass(self):
        self.real_control_fixture("wrong")
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"], result["rows"][0]["L2"]), (1, "NOT_ACCEPTABLE", "FAIL"))
        self.assertEqual([r["outcome"] for r in result["test_outcomes"]], ["PASS", "FAIL"])
        # Even re-labeling the failed test and process as successful does not change observed bytes.
        self.execution["runs"][0]["return_code"] = 0
        self.execution["runs"][0]["test_rows"][1]["status"] = "PASS"
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"], result["rows"][0]["L2"], result["rows"][0]["L3"]),
                         (1, "NOT_ACCEPTABLE", "FAIL", "FAIL"))
        self.assertEqual(result["test_outcomes"][1]["comparisons"][0]["status"], "FAIL")

    def test_closure_03_green_but_inadequate_tests(self):
        self.real_control_fixture("weak")
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"]), (1, "NOT_ACCEPTABLE"))
        self.assertEqual((result["rows"][0]["L1"], result["rows"][0]["L2"], result["rows"][0]["L3"]),
                         ("PASS", "PASS", "FAIL"))
        rc, result = self.real_control_cli(release=True, decision="complete")
        self.assertEqual((rc, result["status"], result["reason"]), (1, "REJECTED", "cannot_approve_incomplete_levels"))

    def test_closure_04_incomplete_or_self_certified_review(self):
        self.real_control_fixture()
        original = copy.deepcopy(self.review)
        for corruption in ("axis", "evidence", "behavior"):
            self.review = copy.deepcopy(original)
            if corruption == "axis":
                self.review["behaviors"][0]["checks"].pop("oracle")
            elif corruption == "evidence":
                self.review["behaviors"][0]["checks"]["oracle"]["evidence_refs"] = []
            else:
                self.review["behaviors"] = []
            rc, result = self.real_control_cli()
            self.assertEqual((rc, result["status"]), (1, "REJECTED"), corruption)
        self.review = original
        self.review["behaviors"][0]["rationale"] = "Deliberately unsupported self-certified claim"
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"], result["acceptance"], result["rows"][0]["L3"]),
                         (2, "OWNER_SEMANTIC_REVIEW_REQUIRED", "NOT_ACCEPTED", "UNVERIFIED"))
        rc, result = self.real_control_cli(release=True)
        self.assertEqual((rc, result["status"], result["reason"]), (1, "REJECTED", "owner_decision_required"))
        rc, result = self.real_control_cli(release=True, decision="incomplete")
        self.assertEqual((rc, result["status"], result["reason"]), (1, "REJECTED", "owner_semantic_review_mismatch"))

    def test_closure_05_valid_positive_control(self):
        self.real_control_fixture()
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"], result["rows"][0]["L3"]),
                         (2, "OWNER_SEMANTIC_REVIEW_REQUIRED", "UNVERIFIED"))
        self.assertEqual([r["outcome"] for r in result["test_outcomes"]], ["PASS", "PASS"])
        # Synthetic decision proves the happy path; never a real owner approval.
        rc, result = self.real_control_cli(release=True, decision="complete")
        self.assertEqual((rc, result["status"], result["rows"][0]["L3"]),
                         (0, "OWNER_DECISION_PIN_VERIFIED", "PASS"))
        self.assertFalse(result["semantic_truth_verified_by_machine"])

    def test_v3_preflight_only_requires_approved_specification(self):
        self.doc["schema_version"] = 3
        # The independent effectiveness specification is design, not runner code.
        self.write("effectiveness.txt", b"Compare independently specified reference and observed output.\n")
        self.doc["frozen_files"]["effectiveness.txt"] = digest((self.repo / "effectiveness.txt").read_bytes())
        for behavior in self.doc["requirements"][0]["behaviors"]:
            behavior["effectiveness"]["specification"] = "effectiveness.txt"
        for path in ("test.py", "runner.json"):
            self.doc["frozen_files"].pop(path)
            (self.repo / path).unlink()
        self.pin = self.save_contract()
        self.candidate = self.commit()
        result = self.preflight()
        self.assertEqual((result["status"], result["acceptance"]),
                         ("CONTRACT_INTEGRITY_OK", "NOT_ASSESSED"))
        self.assertEqual(result["test_implementation"], "DEFERRED_TO_EXECUTION_AND_REVIEW")
        self.doc["tests"][0]["expected"] = "weakened expected result"
        self.save_contract()
        with self.assertRaisesRegex(GateError, "hash_mismatch:contract"):
            self.preflight(self.commit())

    def test_v3_preflight_still_requires_frozen_oracle(self):
        self.doc["schema_version"] = 3
        del self.doc["frozen_files"]["test.py"]
        (self.repo / "test.py").unlink()
        self.pin = self.save_contract()
        self.write("oracle.bin", b"tampered reference")
        with self.assertRaisesRegex(GateError, "frozen_file_changed:oracle.bin"):
            self.preflight(self.commit())

    def test_v3_preflight_protects_historical_test_and_planned_runner(self):
        self.doc["schema_version"] = 3
        # Existing approved executable remains frozen in V3.
        self.pin = self.save_contract()
        self.write("test.py", b"assert True\n")
        with self.assertRaisesRegex(GateError, "frozen_file_changed:test.py"):
            self.preflight(self.commit())
        # A new executable is not yet frozen but must not be a fault target.
        del self.doc["frozen_files"]["runner.json"]
        self.write("effectiveness.txt", b"Compare independently specified reference and observed output.\n")
        self.doc["frozen_files"]["effectiveness.txt"] = digest((self.repo / "effectiveness.txt").read_bytes())
        self.doc["requirements"][0]["behaviors"][0]["effectiveness"]["specification"] = "effectiveness.txt"
        self.doc["frozen_files"]["test.py"] = digest(b"assert True\n")
        self.doc["requirements"][0]["behaviors"][1]["effectiveness"] = {
            "method": "FAULT_CASES", "rationale": "fixture",
            "specification": None,
            "cases": [{"id": "F", "description": "alter planned runner", "lane": "linux",
                       "tests": ["T2"], "changed_paths": ["runner.json"], "specification": "oracle.bin"}]}
        self.pin = self.save_contract()
        with self.assertRaisesRegex(GateError, "fault_changes_frozen_file:F"):
            self.preflight(self.commit())

    def test_v3_real_deferred_tests_complete_three_levels(self):
        self.real_control_fixture(deferred=True)
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"], result["acceptance"], result["rows"][0]["L3"]),
                         (2, "OWNER_SEMANTIC_REVIEW_REQUIRED", "NOT_ACCEPTED", "UNVERIFIED"))
        self.assertEqual(result["test_implementation"], "FINAL_GIT_BYTES_VERIFIED")
        rc, result = self.real_control_cli(release=True, decision="complete")
        self.assertEqual((rc, result["status"], result["rows"][0]["L3"]),
                         (0, "OWNER_DECISION_PIN_VERIFIED", "PASS"))
        self.assertFalse(result["semantic_truth_verified_by_machine"])

    def test_v3_missing_or_mismatched_test_bytes_and_review_are_rejected(self):
        self.real_control_fixture(deferred=True)
        original = copy.deepcopy(self.execution)
        for corruption, reason in (
            ("missing", "test_implementation_inventory_mismatch"),
            ("bad_hash", "test_implementation_hash_mismatch:test.py"),
            ("missing_helper", "missing_or_ambiguous_git_file:helper.py"),
        ):
            self.execution = copy.deepcopy(original)
            if corruption == "missing":
                self.execution["test_implementation"] = {}
            elif corruption == "bad_hash":
                self.execution["test_implementation"]["test.py"] = "0" * 64
            else:
                self.execution["test_implementation"]["helper.py"] = "0" * 64
            rc, result = self.real_control_cli()
            self.assertEqual((rc, result["status"], result["reason"]), (1, "REJECTED", reason))
        self.execution = original
        self.review["test_implementation"] = {}
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"], result["reason"]),
                         (1, "REJECTED", "independent_test_implementation_mismatch"))
        self.review["test_implementation"] = original["test_implementation"].copy()
        # Even a claimed manifest cannot satisfy final review if the file is absent in Git.
        self.git("reset", "--hard", self.candidate.commit)
        (self.repo / "test.py").unlink()
        self.candidate = self.commit()
        self.identity["candidate_commit"] = self.candidate.commit
        self.execution["identity"] = self.identity.copy()
        self.review["identity"] = self.identity.copy()
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["status"], result["reason"]),
                         (1, "REJECTED", "missing_or_ambiguous_git_file:test.py"))

    def test_v3_weak_executor_tests_and_real_false_pass_still_rejected(self):
        self.real_control_fixture("weak", deferred=True)
        rc, result = self.real_control_cli()
        self.assertEqual((rc, result["rows"][0]["L2"], result["rows"][0]["L3"]),
                         (1, "PASS", "FAIL"))
        rc, result = self.real_control_cli(release=True, decision="complete")
        self.assertEqual((rc, result["reason"]), (1, "cannot_approve_incomplete_levels"))


    def v4_contract(self):
        """Independent design fixture; tests may be supplied by the executor later."""
        self.doc["schema_version"] = 4
        self.doc["validity_audit"] = {}
        for bid, tid in (("B1", "T1"), ("B2", "T2")):
            self.doc["validity_audit"][bid] = {
                "basis_files": ["oracle.bin"],
                "directions": {
                    "ACCEPT_VALID": {"applicability": "REQUIRED", "reason": None,
                        "tests": [tid], "fault_ids": [], "alternative_specification": "runner.json"},
                    "REJECT_INVALID": {"applicability": "NOT_APPLICABLE",
                        "reason": "Synthetic exact-output behavior has no separate rejected input class",
                        "tests": [], "fault_ids": [], "alternative_specification": None}},
                "restrictions": [{"id": "BOUNDARY", "description": "Fixture-only valid output",
                    "scope": "Synthetic behavior only", "category": "STANDARD",
                    "rationale": "Frozen independent value", "authority_files": ["oracle.bin"],
                    "valid_tests": [tid], "invalid_tests": []}]}
        return self.doc["validity_audit"]["B1"]

    def test_v4_preflight_rejects_missing_valid_domain_and_unjustified_limits(self):
        plan = self.v4_contract()
        original = copy.deepcopy(self.doc)
        for corruption, reason in (
            ("missing_direction", "validity_direction_inventory"),
            ("unmapped_positive", "direction_test_not_mapped"),
            ("no_effectiveness", "direction_effectiveness_missing_or_ambiguous"),
            ("na_no_reason", "direction_na_without_reason_or_with_tests"),
            ("unfrozen_authority", "restriction_authority_not_frozen"),
            ("unjustified", "restriction_justification_missing"),
            ("no_boundary", "restriction_boundary_uncovered"),
            ("missing_behavior", "validity_behavior_inventory")):
            self.doc = copy.deepcopy(original)
            plan = self.doc["validity_audit"]["B1"]
            if corruption == "missing_direction":
                del plan["directions"]["ACCEPT_VALID"]
            elif corruption == "unmapped_positive":
                plan["directions"]["ACCEPT_VALID"]["tests"] = ["T2"]
            elif corruption == "no_effectiveness":
                plan["directions"]["ACCEPT_VALID"]["alternative_specification"] = None
            elif corruption == "na_no_reason":
                plan["directions"]["REJECT_INVALID"]["reason"] = ""
            elif corruption == "unfrozen_authority":
                plan["restrictions"][0]["authority_files"] = ["src.py"]
            elif corruption == "unjustified":
                plan["restrictions"][0]["rationale"] = ""
            elif corruption == "no_boundary":
                plan["restrictions"][0]["valid_tests"] = []
            else:
                del self.doc["validity_audit"]["B2"]
            self.pin = self.save_contract()
            with self.assertRaisesRegex(GateError, reason, msg=corruption):
                self.preflight(self.commit())
        self.doc = original
        self.pin = self.save_contract()
        self.candidate = self.commit()
        self.assertEqual(self.preflight()["validity_audit"], "DECLARED_NOT_SEMANTICALLY_VERIFIED")

    def test_r17_explicit_v4_gate_does_not_silently_accept_old_contract(self):
        historical = self.preflight()
        self.assertEqual(historical["validity_audit"], "HISTORICAL_NO_V4_VALIDITY_AUDIT")
        with self.assertRaisesRegex(GateError, "approved_v4_validity_audit_required"):
            assess(self.candidate, "approval.json", self.pin, require_validity_audit=True)
        self.v4_contract()
        self.pin = self.save_contract()
        self.candidate = self.commit()
        self.assertEqual(assess(self.candidate, "approval.json", self.pin,
                                require_validity_audit=True)["acceptance"], "NOT_ASSESSED")

    def v4_real_two_directions(self, weak=False):
        """Real baseline, a false acceptance mutant, and a false rejection mutant.

        The weak test intentionally omits the valid variant's assertion; an actual
        surviving mutant must block acceptance even when the baseline is green.
        """
        self.write("src.py", b"def sample(s):\n    return s in ('a', 'b')\n")
        self.write("test.py", (
            "from src import sample\nimport sys\n"
            "which = sys.argv[1]\n"
            "if which == 'valid':\n    assert sample('a')\n" +
            ("" if weak else "    assert sample('b')\n") +
            "else:\n    assert not sample('x')\n").encode())
        self.write("basis.txt", b"Fixture domain: a and b are valid, x is invalid. No other claims.\n")
        self.write("false-accept.txt", b"Accept x incorrectly. The invalid-input assertion must fail.\n")
        self.write("false-reject.txt", b"Add an unjustified restriction rejecting b. The valid-input assertion must fail.\n")
        frozen = {p: digest((self.repo / p).read_bytes()) for p in
                  ("basis.txt", "false-accept.txt", "false-reject.txt")}
        cases = [
            {"id": "FA", "description": "Accept invalid x", "lane": "local", "tests": ["invalid"],
             "changed_paths": ["src.py"], "specification": "false-accept.txt"},
            {"id": "FR", "description": "Reject valid b", "lane": "local", "tests": ["valid"],
             "changed_paths": ["src.py"], "specification": "false-reject.txt"}]
        self.doc = {"schema_version": 4, "mission_id": "SYNTHETIC-V4-ONLY", "revision": "1",
                    "approval_ref": "fixture-only", "frozen_files": frozen, "runner_files": ["test.py"],
                    "artifact_ids": [], "requirements": [
                        {"id": "R1", "applicability": "REQUIRED", "description": "Synthetic domain",
                         "reason": None, "behaviors": [{"id": "B1", "description": "Accept a and b; reject x",
                         "tests": ["valid", "invalid"], "effectiveness": {"method": "FAULT_CASES",
                         "rationale": "Both error directions matter", "specification": None, "cases": cases}}]}],
                    "tests": [{"id": tid, "file": "test.py", "assertion": "Assert domain behavior",
                               "expected": "Independent basis.txt", "oracle_files": ["basis.txt"],
                               "lanes": ["local"], "required_subtests": {"local": []}}
                              for tid in ("valid", "invalid")],
                    "validity_audit": {"B1": {"basis_files": ["basis.txt"], "directions": {
                        "ACCEPT_VALID": {"applicability": "REQUIRED", "reason": None, "tests": ["valid"],
                                         "fault_ids": ["FR"], "alternative_specification": None},
                        "REJECT_INVALID": {"applicability": "REQUIRED", "reason": None, "tests": ["invalid"],
                                           "fault_ids": ["FA"], "alternative_specification": None}},
                        "restrictions": [{"id": "R-domain", "description": "Reject x", "scope": "Fixture",
                            "category": "OWNER_SCOPE", "rationale": "Independent fixture domain",
                            "authority_files": ["basis.txt"], "valid_tests": ["valid"], "invalid_tests": ["invalid"]}]}}}
        self.pin = self.save_contract()
        self.candidate = self.commit()
        self.identity = {"mission_id": self.doc["mission_id"], "contract_sha256": self.pin,
                         "candidate_commit": self.candidate.commit}

        def run(tid):
            p = subprocess.run([sys.executable, "-B", "test.py", tid], cwd=self.repo,
                               capture_output=True, timeout=20)
            status = "PASS" if p.returncode == 0 else ("FAIL" if b"AssertionError" in p.stderr else "ERROR")
            return {"id": tid, "status": status, "started": True, "subtests": []}, p

        baseline = [run(tid) for tid in ("valid", "invalid")]
        self.assertTrue(all(p.returncode == 0 for _, p in baseline))
        log = self.ev("v4-baseline.log", b"\n".join(
            row["id"].encode() + b":" + str(p.returncode).encode() + b"\n" + p.stdout + p.stderr for row, p in baseline))
        mutants = []
        for fid, tid, code in (("FA", "invalid", b"def sample(s):\n    return True\n"),
                               ("FR", "valid", b"def sample(s):\n    return s == 'a'\n")):
            self.git("reset", "--hard", self.candidate.commit)
            self.write("src.py", code)
            mutant = self.commit()
            row, p = run(tid)
            self.assertEqual(row["status"], "PASS" if weak and fid == "FR" else "FAIL")
            delta = self.candidate.git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                                       "--binary", "--full-index", self.candidate.commit, mutant.commit, "--")
            mutants.append({"id": fid, "mutant_commit": mutant.commit, "diff_sha256": digest(delta),
                            "return_code": p.returncode, "raw_log": self.ev(fid + ".log", row["id"].encode() +
                            b"\n" + str(p.returncode).encode() + b"\n" + p.stdout + p.stderr),
                            "test_rows": [row]})
        manifest = {"test.py": digest(self.candidate.read("test.py"))}
        self.execution = {"identity": self.identity.copy(), "artifacts": {}, "test_implementation": manifest,
                          "runs": [{"id": "local", "return_code": 0, "raw_log": log,
                                    "test_rows": [row for row, _ in baseline]}], "faults": mutants}
        refs = [{"path": p, "sha256": digest(self.candidate.read(p))}
                for p in ("approval.json", "src.py", "test.py", *frozen)]
        all_logs = [log, *(m["raw_log"] for m in mutants)]
        verdict = {"status": "PASS", "rationale": "Synthetic independent claim only",
                   "source_refs": refs, "evidence_refs": all_logs}
        row = {"id": "B1", "L1": "PASS", "L3": "PASS", "rationale": "Synthetic fixture",
               "implementation_refs": [refs[1]], "assessment_refs": refs,
               "checks": {axis: {"status": "PASS", "rationale": "Synthetic axis", "criterion":
                   {"requirement": "R1", "behavior": "B1", "axis": axis, "contract_sha256": self.pin},
                   "source_refs": refs, "evidence_refs": all_logs} for axis in L3_CHECKS_V4},
               "effectiveness_evidence": [], "validity_review": {
                   "directions": {d: copy.deepcopy(verdict) for d in ("ACCEPT_VALID", "REJECT_INVALID")},
                   "restrictions": [{"id": "R-domain", **copy.deepcopy(verdict)}], "unlisted_restrictions": []}}
        self.review = {"identity": self.identity.copy(), "execution_sha256": digest(encoded(self.execution)),
                       "reviewer_ref": "synthetic independent fixture", "test_implementation": manifest,
                       "behaviors": [row]}

    def test_v4_two_real_opposite_faults_and_release(self):
        self.v4_real_two_directions()
        result = self.full()
        self.assertEqual(result["status"], "OWNER_SEMANTIC_REVIEW_REQUIRED")
        self.assertFalse(result["semantic_truth_verified_by_machine"])
        eraw = encoded(self.execution)
        self.review["execution_sha256"] = digest(eraw)
        rpin = digest(encoded(self.review))
        decision = {"identity": self.identity.copy(), "execution_sha256": digest(eraw),
                    "independent_review_sha256": rpin, "decision": "APPROVED", "owner_ref": "synthetic fixture",
                    "semantic_review": {"decision": "CONFIRMED_ALL_CLAIMS", "review_sha256": rpin,
                                        "behavior_ids": ["B1"], "axes": list(L3_CHECKS_V4)}}
        self.assertEqual(self.full(owner=True, decision=decision)["status"], "OWNER_DECISION_PIN_VERIFIED")
        decision["semantic_review"]["axes"] = list(L3_CHECKS)
        with self.assertRaisesRegex(GateError, "owner_semantic_review_mismatch"):
            self.full(owner=True, decision=decision)

    def test_v4_false_rejection_mutant_survives_weak_positive_test(self):
        self.v4_real_two_directions(weak=True)
        result = self.full()
        self.assertEqual(result["status"], "NOT_ACCEPTABLE")
        self.assertEqual((result["rows"][0]["L2"], result["rows"][0]["L3"]), ("PASS", "FAIL"))

    def test_v4_unresolved_or_unreviewed_limits_and_missing_direction_evidence(self):
        self.v4_real_two_directions()
        original = copy.deepcopy(self.review)
        for corruption, reason in (
            ("unlisted", "unresolved_unlisted_restrictions"),
            ("missing_restriction", "restriction_review_inventory"),
            ("missing_direction", "validity_review_direction_inventory"),
            ("no_fault_log", "validity_review_execution_coverage"),
            ("no_authority", "validity_review_source_coverage"),
            ("axis", "l3_check_inventory"),
            ("failed_review", "validity_review_not_passed")):
            self.review = copy.deepcopy(original)
            row = self.review["behaviors"][0]
            v = row["validity_review"]
            if corruption == "unlisted":
                v["unlisted_restrictions"] = ["A newly discovered unsupported length cap"]
            elif corruption == "missing_restriction":
                v["restrictions"] = []
            elif corruption == "missing_direction":
                v["directions"].pop("ACCEPT_VALID")
            elif corruption == "no_fault_log":
                v["directions"]["ACCEPT_VALID"]["evidence_refs"] = [self.execution["runs"][0]["raw_log"]]
            elif corruption == "no_authority":
                v["restrictions"][0]["source_refs"] = [r for r in v["restrictions"][0]["source_refs"]
                                                        if r["path"] != "basis.txt"]
            elif corruption == "axis":
                row["checks"].pop("criterion_validity")
            else:
                v["directions"]["ACCEPT_VALID"]["status"] = "UNVERIFIED"
            with self.assertRaisesRegex(GateError, reason, msg=corruption):
                self.full()


if __name__ == "__main__":
    unittest.main()
