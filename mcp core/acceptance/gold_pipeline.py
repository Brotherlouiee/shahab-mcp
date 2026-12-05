"""Offline, review-gated Gold candidate pipeline (no network calls).

Knowledge-gate rationale recorded before implementation:
- Engineering lessons §2: preserve exact source bytes, URL, time, status and hash;
  bind every extracted assertion to the captured artifact, and distinguish capture
  from extraction. A successful HTTP status alone is not valid evidence.
- Engineering lessons §8: separate harness/fixture success from live acceptance;
  fixtures and replay are not evidence of bank behavior.
- Bank playbook §4/§5: trace source -> snapshot -> candidate -> assertion, and
  keep correction/acceptance stages explicit; don't infer facts from history.
- REA audit §94/§128: bind exact hash to source/version; keep inventory,
  execution, parsing and semantic evidence distinct and time-bound.

This module is deliberately offline. Synthetic demo data is marked fixture-only,
never writes to the production gold registries, and can never be reported as bank
acceptance. Real candidate capture/review remains dependent on approved official
source URLs and a qualified human reviewer.

Quick start (from repo root):
  python 'mcp core/acceptance/gold_pipeline.py' demo --workspace /tmp/gold-demo
  python 'mcp core/acceptance/gold_pipeline.py' coverage --baseline saman
  python 'mcp core/acceptance/gold_pipeline.py' verify-snapshot --bundle PATH --baseline saman
  python 'mcp core/acceptance/gold_pipeline.py' freeze --workspace PATH --baseline saman
  python 'mcp core/acceptance/gold_pipeline.py' replay --workspace PATH
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN_PATH = HERE / "TOOL_ACCEPTANCE_PLAN.json"
CANDIDATES = "candidates.json"
REVIEWS = "reviews.json"
FREEZE = "freeze.json"
DATASET = "gold.dataset.json"
PROD_GOLD = {"saman.json", "tourism.json"}
SENSITIVE_QUERY = {"token", "key", "secret", "password", "session", "auth", "authorization"}


def canonical_json(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_json(value))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_time(value: str, *, allow_future_seconds: int = 0) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp_must_be_string")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp_invalid") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timestamp_timezone_required")
    if (dt - now_utc()).total_seconds() > allow_future_seconds:
        raise ValueError("timestamp_in_future")
    return dt.astimezone(timezone.utc)


def checked_url(url: str, allowlist: set[str]) -> str:
    if not isinstance(url, str):
        raise ValueError("url_invalid")
    p = urlsplit(url)
    host = (p.hostname or "").lower().rstrip(".")
    if p.scheme != "https" or not host or p.username or p.password or host not in allowlist:
        raise ValueError("url_not_https_or_official_host")
    if any(k.lower() in SENSITIVE_QUERY for k, _ in parse_qsl(p.query, keep_blank_values=True)):
        raise ValueError("url_sensitive_query_parameter")
    return host


def plan_data(path: Path = PLAN_PATH) -> dict[str, Any]:
    return read_json(path)


def criteria_index(baseline: str, plan_path: Path = PLAN_PATH) -> tuple[dict[str, dict[str, Any]], set[str], str]:
    plan = plan_data(plan_path)
    try:
        bank = plan["banks"][baseline]
    except KeyError as exc:
        raise ValueError("unknown_baseline") from exc
    indexed: dict[str, dict[str, Any]] = {}
    for tool in bank.get("tools", []):
        for criterion in tool.get("g03_criteria", []):
            cid = criterion.get("id")
            if not cid or cid in indexed:
                raise ValueError("plan_criterion_id_missing_or_duplicate")
            indexed[cid] = {**criterion, "tool_name": tool.get("tool_name")}
    profile_path = (HERE / bank["profile"]).resolve()
    if not profile_path.is_file() or HERE not in profile_path.parents:
        raise ValueError("profile_path_invalid")
    profile = read_json(profile_path)
    official = {str(x).lower().rstrip(".") for x in profile.get("official_domains", [])}
    if not official:
        raise ValueError("profile_official_domains_missing")
    return indexed, official, sha256_file(plan_path)


def gold_criteria(baseline: str, plan_path: Path = PLAN_PATH) -> dict[str, dict[str, Any]]:
    all_criteria, _, _ = criteria_index(baseline, plan_path)
    return {cid: c for cid, c in all_criteria.items() if c.get("gold_required") is True}


def safe_child(base: Path, rel: str) -> Path:
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
        raise ValueError("snapshot_path_invalid")
    resolved_base = base.resolve()
    path = (base / rel).resolve()
    if path != resolved_base and resolved_base not in path.parents:
        raise ValueError("snapshot_path_escape")
    if not path.is_file():
        raise ValueError("snapshot_body_missing")
    return path


def verify_snapshot(bundle: Path, baseline: str, plan_path: Path = PLAN_PATH) -> dict[str, Any]:
    bundle = bundle.resolve()
    manifest_path = bundle / "snapshot_manifest.json"
    if not manifest_path.is_file():
        raise ValueError("snapshot_manifest_missing")
    manifest = read_json(manifest_path)
    if manifest.get("schema_version") != 1 or manifest.get("baseline_id") != baseline:
        raise ValueError("snapshot_manifest_contract_invalid")
    _, official, plan_sha = criteria_index(baseline, plan_path)
    if manifest.get("plan_sha256") != plan_sha:
        raise ValueError("snapshot_plan_hash_mismatch")
    rows = manifest.get("snapshots")
    if not isinstance(rows, list) or not rows:
        raise ValueError("snapshot_rows_missing")
    ids: set[str] = set()
    out = []
    for row in rows:
        sid = row.get("snapshot_id")
        if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", sid) or sid in ids:
            raise ValueError("snapshot_id_invalid_or_duplicate")
        ids.add(sid)
        kind = row.get("capture_kind")
        if kind not in {"owner_reference", "synthetic_fixture"}:
            raise ValueError("snapshot_capture_kind_invalid")
        if kind == "owner_reference":
            if row.get("method") != "GET" or row.get("status") != 200 or row.get("tls_verified") is not True:
                raise ValueError("owner_snapshot_transport_unverified")
        else:
            if row.get("method") != "LOCAL_FIXTURE" or row.get("network_requests") != 0:
                raise ValueError("synthetic_snapshot_must_be_offline")
        checked_url(row.get("requested_url"), official)
        checked_url(row.get("final_url"), official)
        parse_time(row.get("observed_at"))
        hops = row.get("hops", [])
        if not isinstance(hops, list):
            raise ValueError("snapshot_hops_invalid")
        for hop in hops:
            checked_url(hop.get("url"), official)
            if hop.get("location"):
                checked_url(hop["location"], official)
        body = safe_child(bundle, row.get("body_path", ""))
        raw = body.read_bytes()
        if row.get("body_bytes") != len(raw) or row.get("body_sha256") != sha256_bytes(raw):
            raise ValueError("snapshot_body_hash_or_size_mismatch")
        out.append({**row, "_body_path": str(body)})
    return {"baseline_id": baseline, "plan_sha256": plan_sha, "manifest_sha256": sha256_file(manifest_path),
            "snapshots": out, "fixture_only": all(r["capture_kind"] == "synthetic_fixture" for r in rows)}


def import_collection(collection: Path, output_bundle: Path, baseline: str,
                      plan_path: Path = PLAN_PATH) -> dict[str, Any]:
    """Convert an existing collect_reference.py output to the pinned snapshot bundle.

    This function is offline. It verifies the collector's saved bytes and metadata;
    it never performs or retries HTTP requests.
    """
    collection, output_bundle = collection.resolve(), output_bundle.resolve()
    report_path = collection / "reference_manifest.json"
    if not report_path.is_file():
        raise ValueError("collector_reference_manifest_missing")
    report = read_json(report_path)
    if report.get("schema_version") != 2 or not isinstance(report.get("records"), list):
        raise ValueError("collector_manifest_contract_invalid")
    _, official, plan_sha = criteria_index(baseline, plan_path)
    if output_bundle.exists() and any(output_bundle.iterdir()):
        raise ValueError("snapshot_output_must_be_empty")
    output_bundle.mkdir(parents=True, exist_ok=True)
    body_root = output_bundle / "bodies"
    body_root.mkdir(exist_ok=True)
    snapshots, excluded = [], []
    for index, row in enumerate(report["records"], 1):
        if row.get("status") != 200:
            excluded.append({"record_index": index, "status": row.get("status"),
                             "reason": row.get("failure_layer") or "collector_status_not_200"})
            continue
        if row.get("method") != "GET" or row.get("mode") != "reference" or row.get("tls_verified") is not True:
            raise ValueError("collector_owner_snapshot_transport_unverified")
        checked_url(row.get("requested_url"), official)
        checked_url(row.get("final_url"), official)
        parse_time(row.get("observed_at"))
        hops = row.get("hops", [])
        if not isinstance(hops, list):
            raise ValueError("collector_redirect_hops_invalid")
        for hop in hops:
            checked_url(hop.get("url"), official)
            checked_url(hop.get("location"), official)
        source_body = safe_child(collection, row.get("body_path", ""))
        body = source_body.read_bytes()
        body_hash = sha256_bytes(body)
        if row.get("body_sha256") != body_hash or row.get("body_bytes") != len(body):
            raise ValueError("collector_body_hash_or_size_mismatch")
        relative = f"bodies/{body_hash}.body"
        shutil.copyfile(source_body, output_bundle / relative)
        snapshots.append({"snapshot_id": f"ref-{body_hash[:16]}", "capture_kind": "owner_reference",
                          "method": "GET", "status": 200, "tls_verified": True,
                          "requested_url": row["requested_url"], "final_url": row["final_url"],
                          "hops": hops, "observed_at": row["observed_at"], "body_path": relative,
                          "body_bytes": len(body), "body_sha256": body_hash,
                          "collector_manifest_sha256": sha256_file(report_path)})
    if not snapshots:
        raise ValueError("collector_has_no_verified_successful_bodies")
    manifest = {"schema_version": 1, "baseline_id": baseline, "plan_sha256": plan_sha,
                "import_mode": "OFFLINE_FROM_SAVED_COLLECTOR_OUTPUT", "network_requests": 0,
                "source_collector_manifest_sha256": sha256_file(report_path),
                "snapshots": snapshots, "excluded_records": excluded}
    write_json(output_bundle / "snapshot_manifest.json", manifest)
    verified = verify_snapshot(output_bundle, baseline, plan_path)
    return {"output_bundle": str(output_bundle), "snapshots_imported": len(verified["snapshots"]),
            "records_excluded": excluded, "network_requests": 0,
            "manifest_sha256": verified["manifest_sha256"]}


def extract_candidate(workspace: Path, baseline: str, draft: dict[str, Any], bundle: Path,
                      plan_path: Path = PLAN_PATH) -> dict[str, Any]:
    verified = verify_snapshot(bundle, baseline, plan_path)
    indexed, _, plan_sha = criteria_index(baseline, plan_path)
    cid = draft.get("criterion_id")
    criterion = indexed.get(cid)
    if not criterion or criterion.get("gold_required") is not True:
        raise ValueError("criterion_not_gold_required_member_of_plan")
    if draft.get("baseline_id") != baseline or draft.get("tool") != criterion.get("target"):
        raise ValueError("candidate_baseline_or_tool_mismatch")
    if draft.get("scope") != criterion.get("domain"):
        raise ValueError("candidate_scope_mismatch")
    if draft.get("source_kind") in {"mcp_response", "runner_output", "cached_mcp", "server_output"}:
        raise ValueError("mcp_output_cannot_be_gold_source")
    if draft.get("source_kind") not in {"independent_snapshot", "synthetic_fixture"}:
        raise ValueError("candidate_source_kind_invalid")
    snap = next((x for x in verified["snapshots"] if x["snapshot_id"] == draft.get("snapshot_id")), None)
    if not snap:
        raise ValueError("candidate_snapshot_not_in_bundle")
    if draft["source_kind"] == "synthetic_fixture" and snap["capture_kind"] != "synthetic_fixture":
        raise ValueError("synthetic_candidate_source_mismatch")
    if draft["source_kind"] == "independent_snapshot" and snap["capture_kind"] != "owner_reference":
        raise ValueError("independent_candidate_requires_owner_reference")
    quote = draft.get("quote")
    raw = Path(snap["_body_path"]).read_bytes()
    try:
        decoded = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("snapshot_not_utf8_for_quote_validation") from exc
    if not isinstance(quote, str) or not quote.strip() or quote not in decoded:
        raise ValueError("candidate_quote_not_exactly_in_source")
    created = draft.get("candidate_at") or now_utc().isoformat()
    candidate_dt = parse_time(created)
    observed_dt = parse_time(snap["observed_at"])
    if candidate_dt < observed_dt:
        raise ValueError("candidate_predates_source_snapshot")
    candidate = {
        "candidate_id": draft.get("candidate_id") or f"{baseline}:{cid}",
        "baseline_id": baseline, "criterion_id": cid, "tool": criterion["target"],
        "scope": criterion["domain"], "expected": draft.get("expected"),
        "operator": draft.get("operator"), "source_kind": draft["source_kind"],
        "snapshot_id": snap["snapshot_id"], "source_url": snap["final_url"],
        "source_observed_at": snap["observed_at"], "source_body_sha256": snap["body_sha256"],
        "quote": quote, "candidate_at": created, "status": "REVIEW_REQUIRED",
        "fixture_only": snap["capture_kind"] == "synthetic_fixture", "plan_sha256": plan_sha,
    }
    if candidate["operator"] not in {"equals", "contains", "non_empty", "count_equals", "reference_comparison"}:
        raise ValueError("candidate_operator_invalid")
    if candidate["expected"] is None:
        raise ValueError("candidate_expected_missing")
    candidate["candidate_sha256"] = sha256_bytes(canonical_json(candidate))
    workspace.mkdir(parents=True, exist_ok=True)
    path = workspace / CANDIDATES
    prior = read_json(path) if path.exists() else {"schema_version": 1, "candidates": []}
    if any(c["candidate_id"] == candidate["candidate_id"] for c in prior["candidates"]):
        raise ValueError("candidate_id_already_exists")
    prior["candidates"].append(candidate)
    write_json(path, prior)
    return candidate


def coverage(baseline: str, workspace: Path | None = None, plan_path: Path = PLAN_PATH) -> dict[str, Any]:
    gold = gold_criteria(baseline, plan_path)
    candidates = read_json(workspace / CANDIDATES).get("candidates", []) if workspace and (workspace / CANDIDATES).exists() else []
    reviews = read_json(workspace / REVIEWS).get("reviews", []) if workspace and (workspace / REVIEWS).exists() else []
    review_by_candidate = {r.get("candidate_sha256"): r for r in reviews}
    candidate_by_criterion = {c["criterion_id"]: c for c in candidates if c.get("baseline_id") == baseline}
    rows = []
    for cid, criterion in sorted(gold.items()):
        c = candidate_by_criterion.get(cid)
        if not c:
            status = "MISSING"
        else:
            review = review_by_candidate.get(c.get("candidate_sha256"))
            status = "APPROVED" if review and review.get("decision") == "approve" else ("REJECTED" if review and review.get("decision") == "reject" else "REVIEW_REQUIRED")
        rows.append({"criterion_id": cid, "tool": criterion["target"], "scope": criterion["domain"], "status": status})
    counts = {s: sum(r["status"] == s for r in rows) for s in ("MISSING", "REVIEW_REQUIRED", "APPROVED", "REJECTED")}
    return {"baseline_id": baseline, "criterion_count": len(rows), "counts": counts, "coverage_percent": round(100 * counts["APPROVED"] / len(rows), 2) if rows else 0, "criteria": rows}


def review_candidate(workspace: Path, candidate_sha: str, reviewer_id: str, decision: str,
                     confirm_sha: str, mode: str = "human") -> dict[str, Any]:
    path = workspace / CANDIDATES
    if not path.is_file():
        raise ValueError("candidate_ledger_missing")
    candidates = read_json(path)["candidates"]
    c = next((x for x in candidates if x.get("candidate_sha256") == candidate_sha), None)
    if not c:
        raise ValueError("candidate_hash_not_found")
    if confirm_sha != candidate_sha:
        raise ValueError("typed_candidate_hash_mismatch")
    if not reviewer_id.strip() or len(reviewer_id.strip()) < 3:
        raise ValueError("reviewer_identity_required")
    if decision not in {"approve", "reject"}:
        raise ValueError("review_decision_invalid")
    if mode not in {"human", "synthetic_test"}:
        raise ValueError("review_mode_invalid")
    if c["fixture_only"] and mode != "synthetic_test":
        raise ValueError("fixture_requires_synthetic_test_review")
    if not c["fixture_only"] and mode != "human":
        raise ValueError("real_candidate_requires_human_review")
    review = {"candidate_sha256": candidate_sha, "reviewer_id": reviewer_id.strip(), "decision": decision,
              "reviewed_at": now_utc().isoformat(), "mode": mode, "approval_scope": "fixture_only" if c["fixture_only"] else "official_source_candidate"}
    parse_time(review["reviewed_at"])
    reviews_path = workspace / REVIEWS
    ledger = read_json(reviews_path) if reviews_path.exists() else {"schema_version": 1, "reviews": []}
    if any(r.get("candidate_sha256") == candidate_sha and r.get("decision") == "approve" for r in ledger["reviews"]):
        raise ValueError("candidate_already_approved")
    ledger["reviews"].append(review)
    write_json(reviews_path, ledger)
    return review


def _hashes(workspace: Path, baseline: str, bundle: Path, plan_path: Path) -> dict[str, str]:
    verify_snapshot(bundle, baseline, plan_path)
    return {"plan_sha256": sha256_file(plan_path),
            "snapshot_manifest_sha256": sha256_file(bundle / "snapshot_manifest.json"),
            "snapshot_bundle_sha256": sha256_bytes(canonical_json([
                {"path": p.relative_to(bundle).as_posix(), "sha256": sha256_file(p)}
                for p in sorted(bundle.rglob("*")) if p.is_file()
            ])),
            "candidates_sha256": sha256_file(workspace / CANDIDATES),
            "reviews_sha256": sha256_file(workspace / REVIEWS)}


def freeze(workspace: Path, baseline: str, bundle: Path, plan_path: Path = PLAN_PATH) -> dict[str, Any]:
    workspace = workspace.resolve()
    # Guard against writing fixture content into the canonical production gold directory/files.
    gold_dir = (HERE / "gold").resolve()
    if workspace == gold_dir or gold_dir in workspace.parents or workspace.name in PROD_GOLD:
        raise ValueError("freeze_workspace_cannot_be_production_gold")
    if not (workspace / CANDIDATES).is_file() or not (workspace / REVIEWS).is_file():
        raise ValueError("candidate_or_review_ledger_missing")
    verified = verify_snapshot(bundle, baseline, plan_path)
    snapshots = {r["snapshot_id"]: r for r in verified["snapshots"]}
    candidates = read_json(workspace / CANDIDATES)["candidates"]
    reviews = read_json(workspace / REVIEWS)["reviews"]
    gold = gold_criteria(baseline, plan_path)
    approved = {r["candidate_sha256"]: r for r in reviews if r.get("decision") == "approve"}
    accepted = []
    for c in candidates:
        candidate_payload = {k: v for k, v in c.items() if k != "candidate_sha256"}
        if c.get("candidate_sha256") != sha256_bytes(canonical_json(candidate_payload)):
            raise ValueError("candidate_hash_mismatch")
        if c.get("baseline_id") != baseline:
            continue
        if c.get("criterion_id") not in gold or c.get("tool") != gold[c["criterion_id"]]["target"] or c.get("scope") != gold[c["criterion_id"]]["domain"]:
            raise ValueError("candidate_plan_membership_mismatch")
        if c.get("plan_sha256") != sha256_file(plan_path):
            raise ValueError("candidate_plan_hash_mismatch")
        if c.get("source_kind") in {"mcp_response", "runner_output", "cached_mcp", "server_output"}:
            raise ValueError("mcp_output_cannot_be_frozen")
        snap = snapshots.get(c.get("snapshot_id"))
        if not snap or c.get("source_body_sha256") != snap.get("body_sha256") or c.get("source_url") != snap.get("final_url") or c.get("source_observed_at") != snap.get("observed_at"):
            raise ValueError("candidate_snapshot_binding_mismatch")
        if c.get("source_kind") == "synthetic_fixture" and snap.get("capture_kind") != "synthetic_fixture":
            raise ValueError("synthetic_candidate_source_mismatch")
        if c.get("source_kind") == "independent_snapshot" and snap.get("capture_kind") != "owner_reference":
            raise ValueError("independent_candidate_requires_owner_reference")
        source_text = Path(snap["_body_path"]).read_bytes().decode("utf-8")
        if not c.get("quote") or c["quote"] not in source_text:
            raise ValueError("candidate_quote_not_exactly_in_source")
        parse_time(c.get("source_observed_at")); parse_time(c.get("candidate_at"))
        r = approved.get(c.get("candidate_sha256"))
        if r:
            if not isinstance(r.get("reviewer_id"), str) or len(r["reviewer_id"].strip()) < 3:
                raise ValueError("reviewer_identity_required")
            reviewed_dt = parse_time(r.get("reviewed_at"))
            if reviewed_dt < parse_time(c.get("candidate_at")):
                raise ValueError("review_predates_candidate")
            if r.get("approval_scope") != ("fixture_only" if c.get("fixture_only") else "official_source_candidate"):
                raise ValueError("review_scope_mismatch")
        if not r:
            continue
        if c.get("fixture_only") != (r.get("mode") == "synthetic_test"):
            raise ValueError("review_scope_mismatch")
        accepted.append(c)
    if not accepted:
        raise ValueError("no_approved_candidates_to_freeze")
    fixture_modes = {bool(c["fixture_only"]) for c in accepted}
    if len(fixture_modes) != 1:
        raise ValueError("cannot_mix_synthetic_and_owner_gold")
    # Dataset contains only approved candidates and keeps synthetic flag explicit.
    dataset = {"schema_version": 1, "baseline_id": baseline, "status": "FIXTURE_ONLY" if all(c["fixture_only"] for c in accepted) else "REVIEWED_CANDIDATES_NOT_BANK_ACCEPTANCE",
               "fixture_only": all(c["fixture_only"] for c in accepted), "records": accepted}
    write_json(workspace / DATASET, dataset)
    hashes = _hashes(workspace, baseline, bundle, plan_path)
    hashes["gold_dataset_sha256"] = sha256_file(workspace / DATASET)
    frozen = {"schema_version": 1, "baseline_id": baseline, "created_at": now_utc().isoformat(), "hashes": hashes,
              "approved_criterion_ids": sorted(c["criterion_id"] for c in accepted),
              "coverage": coverage(baseline, workspace, plan_path), "fixture_only": dataset["fixture_only"],
              "semantic_claim": "NOT_A_BANK_RESULT" if dataset["fixture_only"] else "NOT_RUN"}
    write_json(workspace / FREEZE, frozen)
    return frozen


def compare(expected: Any, operator: str, actual: Any) -> bool:
    if operator == "equals": return actual == expected
    if operator == "contains": return isinstance(actual, (str, list, dict)) and expected in actual
    if operator == "non_empty": return actual not in (None, "", [], {})
    if operator == "count_equals": return isinstance(actual, (list, dict, str)) and len(actual) == expected
    if operator == "reference_comparison": return actual == expected
    return False


def replay(workspace: Path, bundle: Path, observations: list[dict[str, Any]], plan_path: Path = PLAN_PATH) -> dict[str, Any]:
    workspace = workspace.resolve()
    frozen = read_json(workspace / FREEZE)
    baseline = frozen["baseline_id"]
    observed_hashes = _hashes(workspace, baseline, bundle, plan_path)
    observed_hashes["gold_dataset_sha256"] = sha256_file(workspace / DATASET)
    if observed_hashes != frozen.get("hashes"):
        raise ValueError("frozen_hash_mismatch_mutation_detected")
    dataset = read_json(workspace / DATASET)
    if dataset.get("fixture_only") != frozen.get("fixture_only"):
        raise ValueError("frozen_dataset_scope_mismatch")
    gold = gold_criteria(baseline, plan_path)
    obs = {(x.get("baseline_id"), x.get("criterion_id")): x for x in observations}
    results = []
    for cid in frozen["approved_criterion_ids"]:
        c = next(x for x in dataset["records"] if x["criterion_id"] == cid)
        row = obs.get((baseline, cid))
        if not row:
            status = "NOT_RUN"
        else:
            if row.get("tool") != gold[cid]["target"]:
                raise ValueError("replay_observation_tool_mismatch")
            status = "PASS" if compare(c["expected"], c["operator"], row.get("actual")) else "FAIL"
        results.append({"baseline_id": baseline, "criterion_id": cid, "tool": c["tool"], "status": status,
                        "fixture_only": bool(frozen["fixture_only"]), "semantic_acceptance": "NOT_A_BANK_RESULT" if frozen["fixture_only"] else "NOT_RUN"})
    return {"baseline_id": baseline, "frozen_hashes": frozen["hashes"], "results": results,
            "counts": {s: sum(r["status"] == s for r in results) for s in ("PASS", "FAIL", "NOT_RUN")},
            "fixture_only": frozen["fixture_only"], "semantic_claim": "NOT_A_BANK_RESULT" if frozen["fixture_only"] else "NOT_RUN"}


def make_demo(workspace: Path, baseline: str) -> dict[str, Any]:
    workspace = workspace.resolve()
    if workspace.exists() and any(workspace.iterdir()):
        raise ValueError("demo_workspace_must_be_empty")
    workspace.mkdir(parents=True, exist_ok=True)
    _, official, plan_sha = criteria_index(baseline)
    criterion = next(iter(gold_criteria(baseline).values()))
    domain = sorted(official)[0]
    bundle = workspace / "snapshot"
    (bundle / "bodies").mkdir(parents=True, exist_ok=True)
    body = f"Synthetic fixture for {criterion['id']}. Reference identity alpha.".encode("utf-8")
    body_path = bundle / "bodies" / "fixture.txt"
    body_path.write_bytes(body)
    stamp = now_utc().isoformat()
    manifest = {"schema_version": 1, "baseline_id": baseline, "plan_sha256": plan_sha, "snapshots": [{
        "snapshot_id": "demo-snapshot-001", "capture_kind": "synthetic_fixture", "method": "LOCAL_FIXTURE", "network_requests": 0,
        "requested_url": f"https://{domain}/fixture", "final_url": f"https://{domain}/fixture", "hops": [],
        "status": 200, "tls_verified": False, "observed_at": stamp, "body_path": "bodies/fixture.txt",
        "body_bytes": len(body), "body_sha256": sha256_bytes(body)}]}
    write_json(bundle / "snapshot_manifest.json", manifest)
    expected = criterion.get("expected")
    if expected == "identity_or_url_present": expected = "Reference identity alpha."
    draft = {"baseline_id": baseline, "criterion_id": criterion["id"], "tool": criterion["target"], "scope": criterion["domain"],
             "source_kind": "synthetic_fixture", "snapshot_id": "demo-snapshot-001", "quote": f"Synthetic fixture for {criterion['id']}.",
             "operator": "contains", "expected": f"Synthetic fixture for {criterion['id']}.", "candidate_at": stamp}
    c = extract_candidate(workspace, baseline, draft, bundle)
    review_candidate(workspace, c["candidate_sha256"], "synthetic-fixture-reviewer", "approve", c["candidate_sha256"], "synthetic_test")
    fr = freeze(workspace, baseline, bundle)
    observation = [{"baseline_id": baseline, "criterion_id": criterion["id"], "tool": criterion["target"], "actual": draft["expected"]}]
    result = replay(workspace, bundle, observation)
    return {"workspace": str(workspace), "baseline_id": baseline, "fixture_only": True, "coverage": fr["coverage"], "replay": result}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline, review-gated Gold pipeline; never makes HTTP requests")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("coverage"); p.add_argument("--baseline", required=True); p.add_argument("--workspace", type=Path)
    p = sub.add_parser("import-collection"); p.add_argument("--baseline", required=True); p.add_argument("--collection", type=Path, required=True); p.add_argument("--output-bundle", type=Path, required=True)
    p = sub.add_parser("verify-snapshot"); p.add_argument("--baseline", required=True); p.add_argument("--bundle", type=Path, required=True)
    p = sub.add_parser("candidate"); p.add_argument("--workspace", type=Path, required=True); p.add_argument("--baseline", required=True); p.add_argument("--bundle", type=Path, required=True); p.add_argument("--draft", type=Path, required=True)
    p = sub.add_parser("review"); p.add_argument("--workspace", type=Path, required=True); p.add_argument("--candidate-sha", required=True); p.add_argument("--confirm-sha", required=True); p.add_argument("--reviewer", required=True); p.add_argument("--decision", choices=("approve", "reject"), required=True); p.add_argument("--mode", choices=("human", "synthetic_test"), default="human")
    p = sub.add_parser("freeze"); p.add_argument("--workspace", type=Path, required=True); p.add_argument("--baseline", required=True); p.add_argument("--bundle", type=Path, required=True)
    p = sub.add_parser("replay"); p.add_argument("--workspace", type=Path, required=True); p.add_argument("--bundle", type=Path, required=True); p.add_argument("--observations", type=Path, required=True)
    p = sub.add_parser("demo"); p.add_argument("--workspace", type=Path, required=True); p.add_argument("--baseline", default="saman")
    args = parser.parse_args(argv)
    try:
        if args.command == "coverage": result = coverage(args.baseline, args.workspace)
        elif args.command == "import-collection": result = import_collection(args.collection, args.output_bundle, args.baseline)
        elif args.command == "verify-snapshot": result = verify_snapshot(args.bundle, args.baseline)
        elif args.command == "candidate": result = extract_candidate(args.workspace, args.baseline, read_json(args.draft), args.bundle)
        elif args.command == "review": result = review_candidate(args.workspace, args.candidate_sha, args.reviewer, args.decision, args.confirm_sha, args.mode)
        elif args.command == "freeze": result = freeze(args.workspace, args.baseline, args.bundle)
        elif args.command == "replay": result = replay(args.workspace, args.bundle, read_json(args.observations))
        else: result = make_demo(args.workspace, args.baseline)
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        return 0
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
