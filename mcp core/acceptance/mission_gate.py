"""Q01-Q09: read-only verification against independently supplied approval pins.

Run this verifier from an owner-approved, immutable checkout, not the candidate.
A digest is an integrity check, not authentication or a semantic reviewer.
No candidate code, test, shell command, or network operation is executed here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath


L3_CHECKS = ("scope", "implementation", "assertions", "oracle", "limits_and_interactions", "effectiveness")
REVIEW_STATUSES = ("PASS", "FAIL", "PARTIAL", "BLOCKED", "UNVERIFIED", "NOT_RUN")


class GateError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise GateError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(value, length=64):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{%d}" % length, value) is not None


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def fields(obj, names, where):
    require(type(obj) is dict and set(obj) == set(names.split()), "fields:" + where)


def unique(values, where, *, empty=False):
    require(type(values) is list and (empty or bool(values)) and
            all(nonempty(v) for v in values) and len(values) == len(set(values)),
            "inventory:" + where)
    return set(values)


def path_name(value):
    require(nonempty(value) and not any(c in value for c in ("\\", ":", "\x00", "\r", "\n"))
            and not value.startswith("/") and
            all(p not in ("", ".", "..", ".git") for p in value.split("/")),
            "invalid_relative_path")
    return value


def decode(data):
    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate_json_key")
            result[key] = value
        return result

    def invalid_constant(value):
        raise GateError("nonfinite_json")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=object_pairs,
                          parse_constant=invalid_constant)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise GateError("invalid_json") from exc


def pinned(data, expected, label):
    require(sha(expected), "missing_or_invalid_independent_pin:" + label)
    require(digest(data) == expected, "hash_mismatch:" + label)
    return decode(data)


class Candidate:
    """Read the exact Git object, not mutable working-tree bytes."""
    def __init__(self, repo, commit):
        self.repo = Path(repo).resolve(strict=True)
        require(sha(commit, 40), "candidate_commit_must_be_full_sha")
        actual = self.git("rev-parse", "--verify", commit + "^{commit}").decode().strip()
        require(actual == commit, "candidate_commit_mismatch")
        self.commit = commit

    def git(self, *args):
        try:
            return subprocess.run(
                ["git", "--no-replace-objects", "--literal-pathspecs", "-C", str(self.repo), *args],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
        except (OSError, subprocess.CalledProcessError) as exc:
            raise GateError("git_object_unavailable") from exc

    def read(self, rel):
        rel = path_name(rel)
        entries = self.git("ls-tree", "-z", "--full-tree", self.commit, "--", rel)
        parts = entries.split(b"\x00")
        require(len(parts) == 2 and parts[1] == b"" and b"\t" in parts[0],
                "missing_or_ambiguous_git_file:" + rel)
        header, name = parts[0].split(b"\t", 1)
        mode, kind, oid = header.split()
        require(mode in (b"100644", b"100755") and kind == b"blob"
                and name == rel.encode("utf-8"), "not_regular_git_file:" + rel)
        return self.git("cat-file", "blob", oid.decode("ascii"))


def evidence_bytes(root, ref):
    fields(ref, "path sha256", "evidence")
    rel = path_name(ref["path"])
    require(sha(ref["sha256"]), "invalid_evidence_hash")
    root = Path(root).resolve(strict=True)
    target = root
    for component in PurePosixPath(rel).parts:
        target = target / component
        require(not target.is_symlink(), "evidence_symlink:" + rel)
    require(target.is_file() and target.resolve().is_relative_to(root),
            "evidence_missing:" + rel)
    raw = target.read_bytes()
    require(bool(raw) and digest(raw) == ref["sha256"], "evidence_hash_mismatch:" + rel)
    return raw


def inventory(rows, where):
    require(type(rows) is list, "invalid_rows:" + where)
    require(all(type(row) is dict and nonempty(row.get("id")) for row in rows),
            "invalid_row:" + where)
    unique([row["id"] for row in rows], where, empty=True)
    return {row["id"]: row for row in rows}


def contract(candidate, rel, pin):
    doc = pinned(candidate.read(rel), pin, "contract")
    fields(doc, "schema_version mission_id revision approval_ref frozen_files runner_files artifact_ids requirements tests",
           "contract")
    require(type(doc["schema_version"]) is int and doc["schema_version"] in (1, 2)
            and all(nonempty(doc[k]) for k in ("mission_id", "revision", "approval_ref")),
            "contract_identity")
    require(type(doc["frozen_files"]) is dict and bool(doc["frozen_files"]), "missing_frozen_files")
    for file, expected in doc["frozen_files"].items():
        require(sha(expected) and digest(candidate.read(file)) == expected, "frozen_file_changed:" + file)
    require(unique(doc["runner_files"], "runner_files", empty=True) <= doc["frozen_files"].keys(),
            "runner_file_not_frozen")
    unique(doc["artifact_ids"], "artifact_ids", empty=True)
    tests = inventory(doc["tests"], "tests")
    lanes = {}
    for tid, test in tests.items():
        fields(test, "id file assertion expected oracle_files lanes required_subtests", "test:" + tid)
        require(test["file"] in doc["frozen_files"] and nonempty(test["assertion"])
                and nonempty(test["expected"]), "test_not_frozen_or_undefined:" + tid)
        require(unique(test["oracle_files"], tid + ":oracles") <= doc["frozen_files"].keys(),
                "oracle_not_frozen:" + tid)
        test_lanes = unique(test["lanes"], tid + ":lanes")
        required_subtests = test["required_subtests"]
        require(type(required_subtests) is dict and set(required_subtests) == test_lanes,
                "subtest_lane_inventory:" + tid)
        for lane in test_lanes:
            unique(required_subtests[lane], tid + ":subtests:" + lane, empty=True)
            lanes.setdefault(lane, set()).add(tid)
    reqs = inventory(doc["requirements"], "requirements")
    require(bool(reqs), "empty_requirement_inventory")
    behaviors = {}
    used = set()
    for rid, req in reqs.items():
        fields(req, "id applicability description reason behaviors", "requirement:" + rid)
        require(nonempty(req["description"]), "missing_requirement_description:" + rid)
        if req["applicability"] == "NOT_APPLICABLE":
            require(nonempty(req["reason"]) and req["behaviors"] == [], "invalid_na:" + rid)
            continue
        require(req["applicability"] == "REQUIRED" and req["reason"] is None,
                "invalid_applicability:" + rid)
        members = inventory(req["behaviors"], "behaviors:" + rid)
        require(bool(members), "uncovered_requirement:" + rid)
        for bid, behavior in members.items():
            fields(behavior, "id description tests effectiveness" if doc["schema_version"] == 2 else
                   "id description tests", "behavior:" + bid)
            require(bid not in behaviors and nonempty(behavior["description"]),
                    "duplicate_or_undefined_behavior:" + bid)
            assigned = unique(behavior["tests"], bid + ":tests")
            require(assigned <= tests.keys(), "unknown_test:" + bid)
            used |= assigned
            behaviors[bid] = (rid, assigned)
    require(bool(behaviors) and used == tests.keys(), "missing_or_unmapped_tests")
    if doc["schema_version"] == 2:
        effectiveness_plan(doc, behaviors, lanes)
    return doc, behaviors, lanes


def effectiveness_plan(doc, behaviors, lanes):
    """Owner-pinned fault cases or an explicit alternative, never a universal score."""
    cases = {}
    plans = {}
    for req in doc["requirements"]:
        for behavior in req["behaviors"]:
            bid = behavior["id"]
            plan = behavior["effectiveness"]
            fields(plan, "method rationale specification cases", "effectiveness_plan:" + bid)
            require(nonempty(plan["rationale"]), "effectiveness_rationale_missing:" + bid)
            rows = inventory(plan["cases"], "fault_cases:" + bid)
            plans[bid] = plan["method"]
            if plan["method"] == "INDEPENDENT_ALTERNATIVE":
                require(not rows and plan["specification"] in doc["frozen_files"],
                        "alternative_specification_missing_or_faults_hidden:" + bid)
                continue
            require(plan["method"] == "FAULT_CASES" and bool(rows) and plan["specification"] is None,
                    "effectiveness_plan_missing:" + bid)
            for fid, fault in rows.items():
                fields(fault, "id description lane tests changed_paths specification", "fault:" + fid)
                require(fid not in cases and nonempty(fault["description"]), "duplicate_or_undefined_fault:" + fid)
                lane = fault["lane"]
                require(lane in lanes, "unknown_fault_lane:" + fid)
                required = unique(fault["tests"], fid + ":tests")
                require(required <= behaviors[bid][1] & lanes[lane], "fault_test_not_mapped:" + fid)
                changed = unique(fault["changed_paths"], fid + ":paths")
                for file in changed:
                    path_name(file)
                require(not (changed & doc["frozen_files"].keys()), "fault_changes_frozen_file:" + fid)
                require(fault["specification"] in doc["frozen_files"], "fault_specification_not_frozen:" + fid)
                cases[fid] = (bid, fault)
    return cases, plans


def identity(candidate, pin, doc):
    return {"mission_id": doc["mission_id"], "contract_sha256": pin, "candidate_commit": candidate.commit}


def verified_execution(candidate, pin, doc, lanes, raw, expected, evidence_root):
    execution = pinned(raw, expected, "execution")
    fields(execution, "identity artifacts runs faults" if doc["schema_version"] == 2 else
           "identity artifacts runs", "execution")
    require(execution["identity"] == identity(candidate, pin, doc), "execution_identity_mismatch")
    artifacts = execution["artifacts"]
    require(type(artifacts) is dict and set(artifacts) == set(doc["artifact_ids"]),
            "artifact_inventory_mismatch")
    for ref in artifacts.values():
        evidence_bytes(evidence_root, ref)
    tests = {t["id"]: t for t in doc["tests"]}
    runs = inventory(execution["runs"], "runs")
    require(set(runs) == set(lanes), "required_lane_inventory_mismatch")
    results = {}
    for lane, run in runs.items():
        fields(run, "id return_code raw_log test_rows", "run:" + lane)
        require(type(run["return_code"]) is int, "invalid_return_code:" + lane)
        evidence_bytes(evidence_root, run["raw_log"])
        rows = inventory(run["test_rows"], "test_rows:" + lane)
        require(lanes[lane] <= rows.keys(), "missing_required_test:" + lane)
        suite_ok = run["return_code"] == 0
        for tid, row in rows.items():
            fields(row, "id status started subtests", "test_result:" + tid)
            require(type(row["started"]) is bool and nonempty(row["status"]), "invalid_test_result:" + tid)
            sub = inventory(row["subtests"], "subtests:" + tid)
            for subrow in sub.values():
                fields(subrow, "id status", "subtest")
                require(nonempty(subrow["status"]), "invalid_subtest")
            if tid in lanes[lane]:
                require(set(tests[tid]["required_subtests"][lane]) <= sub.keys(),
                        "missing_required_subtest:" + tid)
            passed = row["started"] is True and row["status"] in ("PASS", "OK") and all(
                subrow["status"] in ("PASS", "OK") for subrow in sub.values())
            results[lane, tid] = passed
            suite_ok = suite_ok and passed
        # A failing extra test or failing process cannot be hidden by required rows.
        if not suite_ok:
            for tid in lanes[lane]:
                results[lane, tid] = False
    return results, execution


def verify_faults(candidate, contract_path, doc, behaviors, lanes, execution, baseline, evidence_root):
    cases, plans = effectiveness_plan(doc, behaviors, lanes)
    observed = inventory(execution["faults"], "fault_results")
    require(set(observed) == set(cases), "fault_inventory_mismatch")
    outcome = {bid: True for bid in behaviors}
    for fid, (bid, fault) in cases.items():
        row = observed[fid]
        fields(row, "id mutant_commit diff_sha256 return_code raw_log test_rows", "fault_result:" + fid)
        mutant = Candidate(candidate.repo, row["mutant_commit"])
        require(mutant.commit != candidate.commit, "fault_mutant_is_baseline:" + fid)
        # Inspect actual Git trees and exact diff; never execute candidate code here.
        changed = candidate.git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                                "--name-only", "-z", candidate.commit, mutant.commit, "--")
        paths = {p.decode("utf-8") for p in changed.split(b"\x00") if p}
        require(paths == set(fault["changed_paths"]) and contract_path not in paths
                and not paths & doc["frozen_files"].keys(), "fault_changed_paths_mismatch:" + fid)
        delta = candidate.git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                              "--binary", "--full-index", candidate.commit, mutant.commit, "--")
        require(bool(delta) and sha(row["diff_sha256"]) and digest(delta) == row["diff_sha256"],
                "fault_diff_mismatch:" + fid)
        evidence_bytes(evidence_root, row["raw_log"])
        require(type(row["return_code"]) is int and row["return_code"] >= 0, "fault_invalid_exit:" + fid)
        rows = inventory(row["test_rows"], "fault_tests:" + fid)
        require(set(rows) == set(fault["tests"]), "fault_test_inventory_mismatch:" + fid)
        good = row["return_code"] != 0
        for tid, result in rows.items():
            fields(result, "id status started subtests", "fault_test:" + tid)
            require(type(result["started"]) is bool and nonempty(result["status"]), "invalid_fault_test:" + tid)
            subs = inventory(result["subtests"], "fault_subtests:" + tid)
            for sub in subs.values():
                fields(sub, "id status", "fault_subtest")
                require(nonempty(sub["status"]), "invalid_fault_subtest")
            required_subs = next(t for t in doc["tests"] if t["id"] == tid)["required_subtests"][fault["lane"]]
            require(set(required_subs) <= subs.keys(), "fault_required_subtest_missing:" + tid)
            # Assertion failure is distinct from crash, skip, xfail or a surviving fault.
            good = good and baseline[fault["lane"], tid] and result["started"] is True
            good = good and result["status"] == "FAIL" and all(
                sub["status"] in ("PASS", "OK", "FAIL") for sub in subs.values())
        outcome[bid] = outcome[bid] and good
    return outcome, plans


def locator(candidate, ref):
    require(type(ref) is dict, "invalid_source_locator")
    if set(ref) == {"path", "sha256"}:
        require(sha(ref["sha256"]) and digest(candidate.read(ref["path"])) == ref["sha256"],
                "locator_blob_mismatch:" + ref["path"])
        return
    fields(ref, "path start_line end_line", "source_locator")
    raw = candidate.read(ref["path"])
    try:
        lines = raw.decode("utf-8").splitlines()
    except UnicodeError as exc:
        raise GateError("locator_not_text") from exc
    start, end = ref["start_line"], ref["end_line"]
    require(type(start) is int and type(end) is int and 1 <= start <= end <= len(lines),
            "invalid_source_range:" + ref["path"])


def verified_review(candidate, pin, doc, behaviors, execution_pin, raw, expected, evidence_root):
    review = pinned(raw, expected, "independent_review")
    fields(review, "identity execution_sha256 reviewer_ref behaviors", "review")
    require(review["identity"] == identity(candidate, pin, doc) and
            review["execution_sha256"] == execution_pin and nonempty(review["reviewer_ref"]),
            "review_identity_mismatch")
    rows = inventory(review["behaviors"], "review_behaviors")
    require(set(rows) == set(behaviors), "review_behavior_inventory_mismatch")
    for bid, row in rows.items():
        fields(row, "id L1 L3 implementation_refs assessment_refs rationale checks effectiveness_evidence"
               if doc["schema_version"] == 2 else "id L1 L3 implementation_refs assessment_refs rationale",
               "review:" + bid)
        for level in ("L1", "L3"):
            require(row[level] in ("PASS", "FAIL", "PARTIAL", "BLOCKED", "UNVERIFIED", "NOT_RUN"),
                    "invalid_review_status:" + bid)
        require(nonempty(row["rationale"]), "missing_review_rationale:" + bid)
        for key, level in (("implementation_refs", "L1"), ("assessment_refs", "L3")):
            require(type(row[key]) is list and (row[level] != "PASS" or bool(row[key])),
                    "missing_review_evidence:" + bid)
            for ref in row[key]:
                locator(candidate, ref)
        if doc["schema_version"] == 2:
            checks = row["checks"]
            require(type(checks) is dict and set(checks) == set(L3_CHECKS), "l3_check_inventory:" + bid)
            for name, check in checks.items():
                fields(check, "status rationale", "l3_check:" + name)
                require(check["status"] in REVIEW_STATUSES and nonempty(check["rationale"]),
                        "invalid_l3_check:" + name)
            require(row["L3"] != "PASS" or all(c["status"] == "PASS" for c in checks.values()),
                    "l3_check_not_passed:" + bid)
            plan = next(b["effectiveness"] for req in doc["requirements"]
                        for b in req["behaviors"] if b["id"] == bid)
            method = plan["method"]
            refs = row["effectiveness_evidence"]
            require(type(refs) is list and (method != "INDEPENDENT_ALTERNATIVE"
                    or row["L3"] != "PASS" or bool(refs)), "alternative_evidence_missing:" + bid)
            for ref in refs:
                evidence_bytes(evidence_root, ref)
        # L3 must explicitly cover every frozen test file and oracle for this behavior.
        if row["L3"] == "PASS":
            assigned = behaviors[bid][1]
            relevant = [t for t in doc["tests"] if t["id"] in assigned]
            required_paths = {t["file"] for t in relevant}
            required_paths.update(p for t in relevant for p in t["oracle_files"])
            if doc["schema_version"] == 2:
                if method == "INDEPENDENT_ALTERNATIVE":
                    required_paths.add(plan["specification"])
                else:
                    required_paths.update(f["specification"] for f in plan["cases"])
            require(required_paths <= {ref["path"] for ref in row["assessment_refs"]},
                    "review_missing_test_or_oracle_reference:" + bid)
    return rows


def assess(candidate, contract_path, contract_pin, *, execution=None, execution_pin=None,
           evidence_root=None, review=None, review_pin=None, decision=None, decision_pin=None):
    doc, behaviors, lanes = contract(candidate, contract_path, contract_pin)
    out = {"identity": identity(candidate, contract_pin, doc), "status": "CONTRACT_INTEGRITY_OK",
           "required_requirements": sum(r["applicability"] == "REQUIRED" for r in doc["requirements"]),
           "not_applicable_requirements": sum(r["applicability"] == "NOT_APPLICABLE" for r in doc["requirements"]),
           "required_behaviors": len(behaviors), "required_test_lane_pairs": sum(map(len, lanes.values())),
           "acceptance": "NOT_ASSESSED", "contract_schema_version": doc["schema_version"],
           "effectiveness_plan": "DECLARED" if doc["schema_version"] == 2 else "LEGACY_INSPECTION_ONLY"}
    if execution is None:
        require(all(v is None for v in (execution_pin, evidence_root, review, review_pin, decision, decision_pin)),
                "incomplete_review_inputs")
        return out
    require(all(v is not None for v in (execution_pin, evidence_root, review, review_pin)),
            "independent_execution_and_review_required")
    require(doc["schema_version"] == 2, "legacy_contract_requires_approved_v2_for_acceptance")
    results, observed = verified_execution(candidate, contract_pin, doc, lanes, execution, execution_pin, evidence_root)
    fault_outcome, plans = verify_faults(candidate, contract_path, doc, behaviors, lanes, observed, results, evidence_root)
    assessed = verified_review(candidate, contract_pin, doc, behaviors, execution_pin, review, review_pin, evidence_root)
    rows = []
    for bid, (rid, assigned) in behaviors.items():
        passed = all(results[lane, tid] for lane, ids in lanes.items() for tid in assigned & ids)
        row = assessed[bid]
        effectiveness = fault_outcome[bid] and row["checks"]["effectiveness"]["status"] == "PASS"
        l3 = "FAIL" if not fault_outcome[bid] else row["L3"]
        rows.append({"requirement": rid, "behavior": bid, "L1": row["L1"],
                     "L2": "PASS" if passed else "FAIL", "L3": l3,
                     "effectiveness_method": plans[bid], "effectiveness": "PASS" if effectiveness else "NOT_PASSED"})
    complete = all(all(row[k] == "PASS" for k in ("L1", "L2", "L3")) for row in rows)
    out.update(status="READY_FOR_OWNER_REVIEW" if complete else "NOT_ACCEPTABLE",
               acceptance="OWNER_DECISION_REQUIRED" if complete else "NOT_ACCEPTABLE",
               rows=rows, execution_sha256=execution_pin, independent_review_sha256=review_pin)
    if decision is not None or decision_pin is not None:
        require(complete, "cannot_approve_incomplete_levels")
        require(decision is not None, "missing_owner_decision")
        owner = pinned(decision, decision_pin, "owner_decision")
        fields(owner, "identity execution_sha256 independent_review_sha256 decision owner_ref", "owner_decision")
        require(owner["identity"] == out["identity"] and owner["execution_sha256"] == execution_pin
                and owner["independent_review_sha256"] == review_pin
                and owner["decision"] == "APPROVED" and nonempty(owner["owner_ref"]),
                "owner_decision_mismatch")
        out.update(status="OWNER_DECISION_PIN_VERIFIED", acceptance="OWNER_DECISION_PIN_VERIFIED",
                   owner_decision_sha256=decision_pin)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preflight", "review", "release-check"))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--contract", required=True, help="relative path in candidate commit")
    parser.add_argument("--contract-sha256", required=True, help="independently supplied owner pin")
    for name in ("execution", "review", "decision"):
        parser.add_argument("--" + name, type=Path)
        parser.add_argument("--" + name + "-sha256")
    parser.add_argument("--evidence-root", type=Path)
    args = parser.parse_args(argv)
    try:
        require(args.mode == "preflight" or all(v is not None for v in
                (args.execution, args.execution_sha256, args.review, args.review_sha256, args.evidence_root)),
                "review_inputs_required")
        require(args.mode != "release-check" or args.decision is not None and args.decision_sha256 is not None,
                "owner_decision_required")
        require(args.mode == "release-check" or args.decision is None and args.decision_sha256 is None,
                "decision_only_in_release_check")
        require(args.mode != "preflight" or all(v is None for v in (args.execution, args.execution_sha256,
                args.review, args.review_sha256, args.evidence_root)), "preflight_is_not_acceptance")
        out = assess(Candidate(args.repo, args.commit), args.contract, args.contract_sha256,
                     execution=args.execution.read_bytes() if args.execution else None,
                     execution_pin=args.execution_sha256, evidence_root=args.evidence_root,
                     review=args.review.read_bytes() if args.review else None, review_pin=args.review_sha256,
                     decision=args.decision.read_bytes() if args.decision else None, decision_pin=args.decision_sha256)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return int(out["status"] == "NOT_ACCEPTABLE")
    except (GateError, OSError, TypeError, KeyError, ValueError) as exc:
        print(json.dumps({"status": "REJECTED", "reason": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
