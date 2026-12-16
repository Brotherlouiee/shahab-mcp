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
L3_CHECKS_V4 = L3_CHECKS + ("criterion_validity", "false_rejection")
VALIDITY_DIRECTIONS = ("ACCEPT_VALID", "REJECT_INVALID")


def l3_checks(doc):
    return L3_CHECKS_V4 if doc["schema_version"] == 4 else L3_CHECKS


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
        self._read_cache = {}

    def git(self, *args):
        try:
            return subprocess.run(
                ["git", "--no-replace-objects", "--literal-pathspecs", "-C", str(self.repo), *args],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
        except (OSError, subprocess.CalledProcessError) as exc:
            raise GateError("git_object_unavailable") from exc

    def read(self, rel):
        rel = path_name(rel)
        if rel in self._read_cache:
            return self._read_cache[rel]
        entries = self.git("ls-tree", "-z", "--full-tree", self.commit, "--", rel)
        parts = entries.split(b"\x00")
        require(len(parts) == 2 and parts[1] == b"" and b"\t" in parts[0],
                "missing_or_ambiguous_git_file:" + rel)
        header, name = parts[0].split(b"\t", 1)
        mode, kind, oid = header.split()
        require(mode in (b"100644", b"100755") and kind == b"blob"
                and name == rel.encode("utf-8"), "not_regular_git_file:" + rel)
        raw = self.git("cat-file", "blob", oid.decode("ascii"))
        self._read_cache[rel] = raw
        return raw


def evidence_bytes(root, ref, *, allow_empty=False):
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
    require((allow_empty or bool(raw)) and digest(raw) == ref["sha256"], "evidence_hash_mismatch:" + rel)
    return raw


def inventory(rows, where):
    require(type(rows) is list, "invalid_rows:" + where)
    require(all(type(row) is dict and nonempty(row.get("id")) for row in rows),
            "invalid_row:" + where)
    unique([row["id"] for row in rows], where, empty=True)
    return {row["id"]: row for row in rows}


def implementation_paths(doc):
    """Declared executable delivery paths; criteria/oracles are frozen separately."""
    return set(doc["runner_files"]) | {test["file"] for test in doc["tests"]}


def protected_paths(doc):
    # Never allow a fault injection to alter the tests or the runner that judges it.
    return set(doc["frozen_files"]) | implementation_paths(doc)


def verify_test_implementation(candidate, doc, manifest):
    """V3: seal the executor-authored tests against the exact final Git object."""
    require(type(manifest) is dict and implementation_paths(doc) <= manifest.keys(),
            "test_implementation_inventory_mismatch")
    for path, expected in manifest.items():
        path_name(path)
        require(sha(expected), "test_implementation_hash_invalid:" + path)
        raw = candidate.read(path)
        require(bool(raw) and digest(raw) == expected,
                "test_implementation_hash_mismatch:" + path)


def contract(candidate, rel, pin):
    doc = pinned(candidate.read(rel), pin, "contract")
    fields(doc, "schema_version mission_id revision approval_ref frozen_files runner_files artifact_ids requirements tests"
           + (" validity_audit" if doc.get("schema_version") == 4 else ""), "contract")
    require(type(doc["schema_version"]) is int and doc["schema_version"] in (1, 2, 3, 4)
            and all(nonempty(doc[k]) for k in ("mission_id", "revision", "approval_ref")),
            "contract_identity")
    require(type(doc["frozen_files"]) is dict and bool(doc["frozen_files"]), "missing_frozen_files")
    for file, expected in doc["frozen_files"].items():
        require(sha(expected) and digest(candidate.read(file)) == expected, "frozen_file_changed:" + file)
    runner_paths = unique(doc["runner_files"], "runner_files", empty=True)
    if doc["schema_version"] in (3, 4):
        for path in runner_paths:
            path_name(path)
            require(path != rel, "contract_is_runner_file")
    else:
        require(runner_paths <= doc["frozen_files"].keys(), "runner_file_not_frozen")
    unique(doc["artifact_ids"], "artifact_ids", empty=True)
    tests = inventory(doc["tests"], "tests")
    lanes = {}
    for tid, test in tests.items():
        fields(test, "id file assertion expected oracle_files lanes required_subtests"
               + (" comparisons" if "comparisons" in test else ""), "test:" + tid)
        if doc["schema_version"] in (3, 4):
            path_name(test["file"])
            require(test["file"] != rel and nonempty(test["assertion"]) and nonempty(test["expected"]),
                    "test_specification_undefined:" + tid)
        else:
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
        # Optional, independently approved direct byte comparisons. Use a frozen
        # canonical representation for structured data; no universal serialization.
        comparisons = test.get("comparisons", {})
        require(type(comparisons) is dict and set(comparisons) <= test_lanes,
                "comparison_lane_inventory:" + tid)
        for lane, planned in comparisons.items():
            for cid, comparison in inventory(planned, tid + ":comparisons:" + lane).items():
                fields(comparison, "id expected_file", "comparison:" + cid)
                require(comparison["expected_file"] in test["oracle_files"],
                        "comparison_oracle_not_frozen:" + cid)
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
            fields(behavior, "id description tests effectiveness" if doc["schema_version"] in (2, 3, 4) else
                   "id description tests", "behavior:" + bid)
            require(bid not in behaviors and nonempty(behavior["description"]),
                    "duplicate_or_undefined_behavior:" + bid)
            assigned = unique(behavior["tests"], bid + ":tests")
            require(assigned <= tests.keys(), "unknown_test:" + bid)
            used |= assigned
            behaviors[bid] = (rid, assigned)
    require(bool(behaviors) and used == tests.keys(), "missing_or_unmapped_tests")
    if doc["schema_version"] in (2, 3, 4):
        cases, _ = effectiveness_plan(doc, behaviors, lanes)
        if doc["schema_version"] == 4:
            validity_plan(doc, behaviors, cases)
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
                require(not (changed & protected_paths(doc)), "fault_changes_frozen_file:" + fid)
                require(fault["specification"] in doc["frozen_files"], "fault_specification_not_frozen:" + fid)
                cases[fid] = (bid, fault)
    return cases, plans



def validity_plan(doc, behaviors, cases):
    """V4: independently pinned valid/invalid domain and restriction inventory.

    This validates structure, references and coverage, not the truth of a claim
    that a restriction is necessary or that the inventory is exhaustive.
    """
    audit = doc["validity_audit"]
    require(type(audit) is dict and set(audit) == set(behaviors), "validity_behavior_inventory")
    frozen = set(doc["frozen_files"])
    for bid, item in audit.items():
        fields(item, "basis_files directions restrictions", "validity:" + bid)
        require(unique(item["basis_files"], bid + ":basis") <= frozen, "validity_basis_not_frozen:" + bid)
        directions = item["directions"]
        require(type(directions) is dict and set(directions) == set(VALIDITY_DIRECTIONS),
                "validity_direction_inventory:" + bid)
        selected_faults = set()
        direction_tests = {}
        for direction, spec in directions.items():
            label = bid + ":" + direction
            fields(spec, "applicability reason tests fault_ids alternative_specification", "direction:" + label)
            require(spec["applicability"] in ("REQUIRED", "NOT_APPLICABLE"), "direction_applicability:" + label)
            tests = unique(spec["tests"], label + ":tests", empty=True)
            fault_ids = unique(spec["fault_ids"], label + ":faults", empty=True)
            direction_tests[direction] = tests
            alternative = spec["alternative_specification"]
            if spec["applicability"] == "NOT_APPLICABLE":
                require(nonempty(spec["reason"]) and not tests and not fault_ids and alternative is None,
                        "direction_na_without_reason_or_with_tests:" + label)
                continue
            require(spec["reason"] is None and bool(tests) and tests <= behaviors[bid][1],
                    "direction_test_not_mapped:" + label)
            require(bool(fault_ids) != (alternative is not None), "direction_effectiveness_missing_or_ambiguous:" + label)
            if alternative is not None:
                require(isinstance(alternative, str) and alternative in frozen,
                        "direction_alternative_not_frozen:" + label)
            for fid in fault_ids:
                require(fid in cases and cases[fid][0] == bid and set(cases[fid][1]["tests"]) <= tests,
                        "direction_fault_not_mapped:" + label + ":" + fid)
            require(not (selected_faults & fault_ids), "direction_fault_reused:" + label)
            selected_faults |= fault_ids
        for rid, restriction in inventory(item["restrictions"], bid + ":restrictions").items():
            fields(restriction, "id description scope category rationale authority_files valid_tests invalid_tests",
                   "restriction:" + rid)
            require(all(nonempty(restriction[k]) for k in ("description", "scope", "category", "rationale")),
                    "restriction_justification_missing:" + bid + ":" + rid)
            require(unique(restriction["authority_files"], rid + ":authority") <= frozen,
                    "restriction_authority_not_frozen:" + rid)
            for name, direction in (("valid_tests", "ACCEPT_VALID"), ("invalid_tests", "REJECT_INVALID")):
                ids = unique(restriction[name], rid + ":" + name, empty=True)
                require(ids <= direction_tests[direction] and
                        (bool(ids) or directions[direction]["applicability"] == "NOT_APPLICABLE"),
                        "restriction_boundary_uncovered:" + bid + ":" + rid + ":" + direction)


def validity_sources(item):
    return (set(item["basis_files"]) |
            {p for r in item["restrictions"] for p in r["authority_files"]} |
            {d["alternative_specification"] for d in item["directions"].values()
             if d["alternative_specification"] is not None})


def verify_validity_review(candidate, contract_path, doc, bid, row, tests, runs, faults, evidence_root):
    planned = doc["validity_audit"][bid]
    review = row["validity_review"]
    fields(review, "directions restrictions unlisted_restrictions", "validity_review:" + bid)
    unlisted = unique(review["unlisted_restrictions"], bid + ":unlisted_restrictions", empty=True)
    require(row["L3"] != "PASS" or not unlisted, "unresolved_unlisted_restrictions:" + bid)
    dirs = review["directions"]
    require(type(dirs) is dict and set(dirs) == set(VALIDITY_DIRECTIONS),
            "validity_review_direction_inventory:" + bid)
    restriction_rows = inventory(review["restrictions"], bid + ":restriction_review")
    restrictions = {r["id"]: r for r in planned["restrictions"]}
    require(set(restriction_rows) == set(restrictions), "restriction_review_inventory:" + bid)
    impl = {ref["path"] for ref in row["implementation_refs"]}

    def check_review(entry, label, required_sources, required_tests, fault_ids=(), alternative=None):
        require(entry["status"] in REVIEW_STATUSES and nonempty(entry["rationale"]),
                "invalid_validity_review:" + label)
        for key in ("source_refs", "evidence_refs"):
            require(type(entry[key]) is list, "validity_review_evidence_type:" + label)
        for ref in entry["source_refs"]:
            locator(candidate, ref)
        for ref in entry["evidence_refs"]:
            evidence_bytes(evidence_root, ref)
        require(row["L3"] != "PASS" or entry["status"] == "PASS", "validity_review_not_passed:" + label)
        if entry["status"] == "PASS":
            required_sources = required_sources | {contract_path} | impl
            for tid in required_tests:
                required_sources.add(tests[tid]["file"])
                required_sources.update(tests[tid]["oracle_files"])
            if alternative is not None:
                required_sources.add(alternative)
                require(bool(entry["evidence_refs"]), "direction_alternative_evidence_missing:" + label)
            require(required_sources <= {r["path"] for r in entry["source_refs"]},
                    "validity_review_source_coverage:" + label)
            required_logs = {(runs[lane]["raw_log"]["path"], runs[lane]["raw_log"]["sha256"])
                             for tid in required_tests for lane in tests[tid]["lanes"]}
            required_logs.update((faults[fid]["raw_log"]["path"], faults[fid]["raw_log"]["sha256"])
                                 for fid in fault_ids)
            recorded = {(r["path"], r["sha256"]) for r in entry["evidence_refs"]}
            require(required_logs <= recorded, "validity_review_execution_coverage:" + label)

    for direction, spec in planned["directions"].items():
        entry = dirs[direction]
        fields(entry, "status rationale source_refs evidence_refs", "direction_review:" + direction)
        check_review(entry, bid + ":" + direction, set(planned["basis_files"]), set(spec["tests"]),
                     spec["fault_ids"], spec["alternative_specification"])
    for rid, restriction in restrictions.items():
        entry = restriction_rows[rid]
        fields(entry, "id status rationale source_refs evidence_refs", "restriction_review:" + rid)
        check_review(entry, bid + ":" + rid, set(restriction["authority_files"]),
                     set(restriction["valid_tests"]) | set(restriction["invalid_tests"]))


def identity(candidate, pin, doc):
    return {"mission_id": doc["mission_id"], "contract_sha256": pin, "candidate_commit": candidate.commit}


def verified_execution(candidate, pin, doc, lanes, raw, expected, evidence_root):
    execution = pinned(raw, expected, "execution")
    fields(execution, "identity artifacts runs faults test_implementation" if doc["schema_version"] in (3, 4) else
           "identity artifacts runs faults" if doc["schema_version"] == 2 else "identity artifacts runs", "execution")
    require(execution["identity"] == identity(candidate, pin, doc), "execution_identity_mismatch")
    if doc["schema_version"] in (3, 4):
        verify_test_implementation(candidate, doc, execution["test_implementation"])
    artifacts = execution["artifacts"]
    require(type(artifacts) is dict and set(artifacts) == set(doc["artifact_ids"]),
            "artifact_inventory_mismatch")
    for ref in artifacts.values():
        evidence_bytes(evidence_root, ref)
    tests = {t["id"]: t for t in doc["tests"]}
    runs = inventory(execution["runs"], "runs")
    require(set(runs) == set(lanes), "required_lane_inventory_mismatch")
    results, outcomes, suite_gates = {}, {}, {}
    for lane, run in runs.items():
        fields(run, "id return_code raw_log test_rows", "run:" + lane)
        require(type(run["return_code"]) is int, "invalid_return_code:" + lane)
        evidence_bytes(evidence_root, run["raw_log"])
        rows = inventory(run["test_rows"], "test_rows:" + lane)
        require(lanes[lane] <= rows.keys(), "missing_required_test:" + lane)
        suite_ok = run["return_code"] == 0
        for tid, row in rows.items():
            fields(row, "id status started subtests" + (" comparisons" if "comparisons" in row else ""),
                   "test_result:" + tid)
            require(type(row["started"]) is bool and nonempty(row["status"]), "invalid_test_result:" + tid)
            sub = inventory(row["subtests"], "subtests:" + tid)
            for subrow in sub.values():
                fields(subrow, "id status", "subtest")
                require(nonempty(subrow["status"]), "invalid_subtest")
            if tid in lanes[lane]:
                require(set(tests[tid]["required_subtests"][lane]) <= sub.keys(),
                        "missing_required_subtest:" + tid)
            planned = inventory(tests.get(tid, {}).get("comparisons", {}).get(lane, []), "planned_comparisons")
            actual = inventory(row.get("comparisons", []), "observed_comparisons")
            require(set(planned) == set(actual), "comparison_inventory_mismatch:" + lane + ":" + tid)
            comparisons = []
            for cid, comparison in planned.items():
                ref = actual[cid]
                fields(ref, "id actual", "observed_comparison:" + cid)
                actual_bytes = evidence_bytes(evidence_root, ref["actual"], allow_empty=True)
                expected_bytes = candidate.read(comparison["expected_file"])
                comparisons.append({"id": cid, "expected_file": comparison["expected_file"],
                                    "expected_sha256": digest(expected_bytes), "actual": ref["actual"],
                                    "status": "PASS" if actual_bytes == expected_bytes else "FAIL"})
            raw_pass = row["started"] is True and row["status"] in ("PASS", "OK") and all(
                subrow["status"] in ("PASS", "OK") for subrow in sub.values())
            comparison_ok = all(c["status"] == "PASS" for c in comparisons)
            passed = raw_pass and comparison_ok
            statuses = [row["status"], *(sr["status"] for sr in sub.values())]
            if not row["started"]:
                outcome = "NOT_RUN"
            elif any(v in ("FAIL", "ERROR") for v in statuses) or not comparison_ok:
                outcome = "FAIL"
            elif passed:
                outcome = "PASS"
            elif any(v in ("SKIP", "SKIPPED", "NOT_RUN") for v in statuses):
                outcome = "NOT_RUN"
            else:
                outcome = "UNVERIFIED"
            results[lane, tid] = passed
            outcomes[lane, tid] = {"lane": lane, "test": tid, "raw_status": row["status"],
                                   "started": row["started"], "subtests": row["subtests"],
                                   "comparisons": comparisons, "outcome": outcome,
                                   "required": tid in lanes[lane]}
            suite_ok = suite_ok and passed
        # Preserve each observed test outcome. A nonzero process or supplemental
        # failure blocks the whole lane, not the already observed successful tests.
        suite_gates[lane] = {"lane": lane, "return_code": run["return_code"],
                             "status": "PASS" if suite_ok else "FAIL"}
    return results, execution, outcomes, suite_gates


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
                and not paths & (protected_paths(doc) | set(execution.get("test_implementation", {}))),
                "fault_changed_paths_mismatch:" + fid)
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


def verified_review(candidate, contract_path, pin, doc, behaviors, execution_pin, raw, expected,
                    evidence_root, execution):
    review = pinned(raw, expected, "independent_review")
    fields(review, "identity execution_sha256 reviewer_ref behaviors test_implementation"
           if doc["schema_version"] in (3, 4) else "identity execution_sha256 reviewer_ref behaviors", "review")
    require(review["identity"] == identity(candidate, pin, doc) and
            review["execution_sha256"] == execution_pin and nonempty(review["reviewer_ref"]),
            "review_identity_mismatch")
    if doc["schema_version"] in (3, 4):
        require(review["test_implementation"] == execution["test_implementation"],
                "independent_test_implementation_mismatch")
    rows = inventory(review["behaviors"], "review_behaviors")
    require(set(rows) == set(behaviors), "review_behavior_inventory_mismatch")
    tests = {t["id"]: t for t in doc["tests"]}
    runs = {r["id"]: r for r in execution["runs"]}
    fault_cases = {r["id"]: r for r in execution["faults"]}
    for bid, row in rows.items():
        fields(row, ("id L1 L3 implementation_refs assessment_refs rationale checks effectiveness_evidence"
               if doc["schema_version"] in (2, 3, 4) else "id L1 L3 implementation_refs assessment_refs rationale")
               + (" validity_review" if doc["schema_version"] == 4 else ""), "review:" + bid)
        for level in ("L1", "L3"):
            require(row[level] in ("PASS", "FAIL", "PARTIAL", "BLOCKED", "UNVERIFIED", "NOT_RUN"),
                    "invalid_review_status:" + bid)
        require(nonempty(row["rationale"]), "missing_review_rationale:" + bid)
        for key, level in (("implementation_refs", "L1"), ("assessment_refs", "L3")):
            require(type(row[key]) is list and (row[level] != "PASS" or bool(row[key])),
                    "missing_review_evidence:" + bid)
            for ref in row[key]:
                locator(candidate, ref)
        if doc["schema_version"] in (2, 3, 4):
            checks = row["checks"]
            require(type(checks) is dict and set(checks) == set(l3_checks(doc)), "l3_check_inventory:" + bid)
            for name, check in checks.items():
                fields(check, "status rationale criterion source_refs evidence_refs", "l3_check:" + name)
                require(check["status"] in REVIEW_STATUSES and nonempty(check["rationale"]),
                        "invalid_l3_check:" + name)
                require(check["criterion"] == {"requirement": behaviors[bid][0], "behavior": bid,
                                               "axis": name, "contract_sha256": pin},
                        "l3_criterion_mismatch:" + bid + ":" + name)
                for key in ("source_refs", "evidence_refs"):
                    require(type(check[key]) is list and (check["status"] != "PASS" or bool(check[key])),
                            "l3_axis_evidence_missing:" + bid + ":" + name + ":" + key)
                for ref in check["source_refs"]:
                    locator(candidate, ref)
                for ref in check["evidence_refs"]:
                    evidence_bytes(evidence_root, ref, allow_empty=True)
                if check["status"] == "PASS":
                    assigned = behaviors[bid][1]
                    implementation = {ref["path"] for ref in row["implementation_refs"]}
                    test_paths = {tests[tid]["file"] for tid in assigned}
                    oracle_paths = {path for tid in assigned for path in tests[tid]["oracle_files"]}
                    required_paths = {"scope": {contract_path}, "implementation": implementation,
                                      "assertions": test_paths, "oracle": oracle_paths,
                                      "limits_and_interactions": implementation | {contract_path},
                                      "effectiveness": test_paths}
                    if doc["schema_version"] == 4:
                        basis = validity_sources(doc["validity_audit"][bid])
                        required_paths.update(criterion_validity=basis | {contract_path},
                                              false_rejection=basis | {contract_path} | implementation | test_paths | oracle_paths)
                    required_paths = required_paths[name]
                    require(bool(required_paths) and required_paths <= {ref["path"] for ref in check["source_refs"]},
                            "l3_axis_source_coverage:" + bid + ":" + name)
                    # Source paths alone are insufficient: bind all relevant independent
                    # lane logs to each passing axis. Reuse the same legitimate log.
                    required_logs = { (runs[lane]["raw_log"]["path"], runs[lane]["raw_log"]["sha256"])
                                     for tid in assigned for lane in tests[tid]["lanes"] }
                    recorded = {(ref["path"], ref["sha256"]) for ref in check["evidence_refs"]}
                    require(required_logs <= recorded, "l3_axis_execution_coverage:" + bid + ":" + name)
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
            if checks["effectiveness"]["status"] == "PASS":
                recorded = {(ref["path"], ref["sha256"]) for ref in checks["effectiveness"]["evidence_refs"]}
                required_refs = refs if method == "INDEPENDENT_ALTERNATIVE" else [
                    fault_cases[f["id"]]["raw_log"] for f in plan["cases"]]
                require({(ref["path"], ref["sha256"]) for ref in required_refs} <= recorded,
                        "l3_axis_effectiveness_coverage:" + bid)
        if doc["schema_version"] == 4:
            verify_validity_review(candidate, contract_path, doc, bid, row, tests, runs, fault_cases, evidence_root)
        # L3 must explicitly cover every frozen test file and oracle for this behavior.
        if row["L3"] == "PASS":
            assigned = behaviors[bid][1]
            relevant = [t for t in doc["tests"] if t["id"] in assigned]
            required_paths = {t["file"] for t in relevant}
            required_paths.update(p for t in relevant for p in t["oracle_files"])
            if doc["schema_version"] in (2, 3, 4):
                if method == "INDEPENDENT_ALTERNATIVE":
                    required_paths.add(plan["specification"])
                else:
                    required_paths.update(f["specification"] for f in plan["cases"])
            if doc["schema_version"] == 4:
                required_paths.update(validity_sources(doc["validity_audit"][bid]))
            require(required_paths <= {ref["path"] for ref in row["assessment_refs"]},
                    "review_missing_test_or_oracle_reference:" + bid)
    return rows


def assess(candidate, contract_path, contract_pin, *, execution=None, execution_pin=None,
           evidence_root=None, review=None, review_pin=None, decision=None, decision_pin=None,
           require_validity_audit=False):
    doc, behaviors, lanes = contract(candidate, contract_path, contract_pin)
    require(not require_validity_audit or doc["schema_version"] == 4, "approved_v4_validity_audit_required")
    out = {"identity": identity(candidate, contract_pin, doc), "status": "CONTRACT_INTEGRITY_OK",
           "required_requirements": sum(r["applicability"] == "REQUIRED" for r in doc["requirements"]),
           "not_applicable_requirements": sum(r["applicability"] == "NOT_APPLICABLE" for r in doc["requirements"]),
           "required_behaviors": len(behaviors), "required_test_lane_pairs": sum(map(len, lanes.values())),
           "acceptance": "NOT_ASSESSED", "contract_schema_version": doc["schema_version"],
           "effectiveness_plan": "DECLARED" if doc["schema_version"] in (2, 3, 4) else "LEGACY_INSPECTION_ONLY"}
    out["validity_audit"] = "DECLARED_NOT_SEMANTICALLY_VERIFIED" if doc["schema_version"] == 4 else "HISTORICAL_NO_V4_VALIDITY_AUDIT"
    if execution is None:
        require(all(v is None for v in (execution_pin, evidence_root, review, review_pin, decision, decision_pin)),
                "incomplete_review_inputs")
        if doc["schema_version"] in (3, 4):
            out["test_implementation"] = "DEFERRED_TO_EXECUTION_AND_REVIEW"
        return out
    require(all(v is not None for v in (execution_pin, evidence_root, review, review_pin)),
            "independent_execution_and_review_required")
    require(doc["schema_version"] in (2, 3, 4), "legacy_contract_requires_approved_v2_for_acceptance")
    results, observed, outcomes, suite_gates = verified_execution(
        candidate, contract_pin, doc, lanes, execution, execution_pin, evidence_root)
    if doc["schema_version"] in (3, 4):
        out["test_implementation"] = "FINAL_GIT_BYTES_VERIFIED"
    fault_outcome, plans = verify_faults(candidate, contract_path, doc, behaviors, lanes, observed, results, evidence_root)
    assessed = verified_review(candidate, contract_path, contract_pin, doc, behaviors, execution_pin,
                               review, review_pin, evidence_root, observed)
    if doc["schema_version"] == 4:
        out["validity_audit"] = "INDEPENDENT_REVIEW_STRUCTURE_VERIFIED_NOT_SEMANTIC_PROOF"
    rows = []
    for bid, (rid, assigned) in behaviors.items():
        members = [outcomes[lane, tid] for lane, ids in lanes.items() for tid in sorted(assigned & ids)]
        states = {m["outcome"] for m in members}
        l2 = "FAIL" if "FAIL" in states else "NOT_RUN" if "NOT_RUN" in states else (
            "UNVERIFIED" if "UNVERIFIED" in states else "PASS")
        row = assessed[bid]
        effectiveness = fault_outcome[bid] and row["checks"]["effectiveness"]["status"] == "PASS"
        contradicted = not fault_outcome[bid] or any(c["status"] == "FAIL" for m in members for c in m["comparisons"])
        l3_claim = row["L3"]
        l3 = "FAIL" if contradicted else ("UNVERIFIED" if l3_claim == "PASS" else l3_claim)
        rows.append({"requirement": rid, "behavior": bid, "L1": row["L1"], "L2": l2, "L3": l3,
                     "L3_claim": l3_claim, "semantic_adjudication": "PENDING" if l3_claim == "PASS" else "NOT_PASSED",
                     "effectiveness_method": plans[bid],
                     "effectiveness": "CLAIM_SUPPORTED_STRUCTURALLY" if effectiveness else "NOT_PASSED"})
    complete = (all(row["L1"] == row["L2"] == row["L3_claim"] == "PASS"
                    and row["L3"] == "UNVERIFIED" and row["effectiveness"] == "CLAIM_SUPPORTED_STRUCTURALLY"
                    for row in rows) and all(g["status"] == "PASS" for g in suite_gates.values()))
    # Structural validity is never an independent semantic PASS. Only a separate
    # owner decision over the exact complete claim inventory can adjudicate it.
    out.update(status="OWNER_SEMANTIC_REVIEW_REQUIRED" if complete else "NOT_ACCEPTABLE",
               acceptance="NOT_ACCEPTED" if complete else "NOT_ACCEPTABLE",
               rows=rows, test_outcomes=list(outcomes.values()), suite_gates=list(suite_gates.values()),
               execution_sha256=execution_pin, independent_review_sha256=review_pin,
               semantic_truth_verified_by_machine=False)
    if decision is not None or decision_pin is not None:
        require(complete, "cannot_approve_incomplete_levels")
        require(decision is not None, "missing_owner_decision")
        owner = pinned(decision, decision_pin, "owner_decision")
        fields(owner, "identity execution_sha256 independent_review_sha256 decision owner_ref semantic_review", "owner_decision")
        require(owner["identity"] == out["identity"] and owner["execution_sha256"] == execution_pin
                and owner["independent_review_sha256"] == review_pin
                and owner["decision"] == "APPROVED" and nonempty(owner["owner_ref"]),
                "owner_decision_mismatch")
        semantic = owner["semantic_review"]
        fields(semantic, "decision review_sha256 behavior_ids axes", "owner_semantic_review")
        require(semantic["decision"] == "CONFIRMED_ALL_CLAIMS" and semantic["review_sha256"] == review_pin
                and unique(semantic["behavior_ids"], "owner_behavior_ids") == set(behaviors)
                and unique(semantic["axes"], "owner_axes") == set(l3_checks(doc)), "owner_semantic_review_mismatch")
        for row in rows:
            row["L3"] = "PASS"  # owner-adjudicated, never a machine semantic proof
            row["semantic_adjudication"] = "OWNER_DECISION_PIN_VERIFIED"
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
    parser.add_argument("--require-validity-audit", action="store_true",
                        help="Require the R17 schema v4 for new or revised missions; legacy contracts are historical.")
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
                     decision=args.decision.read_bytes() if args.decision else None, decision_pin=args.decision_sha256,
                     require_validity_audit=args.require_validity_audit)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 2 if out["status"] == "OWNER_SEMANTIC_REVIEW_REQUIRED" else int(out["status"] == "NOT_ACCEPTABLE")
    except (GateError, OSError, TypeError, KeyError, ValueError) as exc:
        print(json.dumps({"status": "REJECTED", "reason": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
