"""Offline synthetic tests for the standalone Gold candidate pipeline."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).with_name("gold_pipeline.py")
spec = importlib.util.spec_from_file_location("gold_pipeline", MODULE)
gp = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(gp)


class GoldPipelineTests(unittest.TestCase):
    def setUp(self):
        self.protected = [gp.HERE / "gold" / n for n in ("saman.json", "tourism.json")] + [gp.HERE / n for n in ("GOLD_CANDIDATE_REGISTER.json", "GOLD_DATASET_REGISTER.json")]
        self.before_protected = {p: p.read_bytes() for p in self.protected}
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.workspace = self.root / "workspace"
        self.bundle = self.workspace / "snapshot"
        self.bundle.mkdir(parents=True)
        self.baseline = "saman"
        criteria = gp.gold_criteria(self.baseline)
        self.criterion = next(iter(criteria.values()))
        _, self.hosts, plan_sha = gp.criteria_index(self.baseline)
        self.host = sorted(self.hosts)[0]
        self.body = f"Source quote for {self.criterion['id']} and alpha.".encode()
        (self.bundle / "body.txt").write_bytes(self.body)
        self.stamp = gp.now_utc().isoformat()
        self.manifest_path = self.bundle / "snapshot_manifest.json"
        self._write_manifest()
        self.draft = {"baseline_id": self.baseline, "criterion_id": self.criterion["id"],
                      "tool": self.criterion["target"], "scope": self.criterion["domain"],
                      "source_kind": "synthetic_fixture", "snapshot_id": "snap-1",
                      "quote": f"Source quote for {self.criterion['id']}", "operator": "contains",
                      "expected": "alpha", "candidate_at": self.stamp}

    def tearDown(self):
        for path, content in self.before_protected.items():
            self.assertEqual(content, path.read_bytes(), f"protected Gold/register changed: {path.name}")
        self.tmp.cleanup()

    def _write_manifest(self, **overrides):
        _, _, plan_sha = gp.criteria_index(self.baseline)
        row = {"snapshot_id": "snap-1", "capture_kind": "synthetic_fixture", "method": "LOCAL_FIXTURE",
               "network_requests": 0, "requested_url": f"https://{self.host}/sample",
               "final_url": f"https://{self.host}/sample", "hops": [], "status": 200,
               "tls_verified": False, "observed_at": self.stamp, "body_path": "body.txt",
               "body_bytes": len(self.body), "body_sha256": gp.sha256_bytes(self.body)}
        row.update(overrides)
        gp.write_json(self.manifest_path, {"schema_version": 1, "baseline_id": self.baseline,
                       "plan_sha256": plan_sha, "snapshots": [row]})

    def _build_frozen(self):
        candidate = gp.extract_candidate(self.workspace, self.baseline, self.draft, self.bundle)
        gp.review_candidate(self.workspace, candidate["candidate_sha256"], "fixture-reviewer", "approve",
                            candidate["candidate_sha256"], "synthetic_test")
        frozen = gp.freeze(self.workspace, self.baseline, self.bundle)
        return candidate, frozen

    def test_synthetic_freeze_and_replay_stays_fixture_only(self):
        c, frozen = self._build_frozen()
        result = gp.replay(self.workspace, self.bundle, [{"baseline_id": self.baseline,
            "criterion_id": c["criterion_id"], "tool": c["tool"], "actual": "alpha"}])
        self.assertTrue(frozen["fixture_only"])
        self.assertEqual("FIXTURE_ONLY", gp.read_json(self.workspace / gp.DATASET)["status"])
        self.assertEqual("NOT_A_BANK_RESULT", result["semantic_claim"])
        self.assertEqual({"PASS": 1, "FAIL": 0, "NOT_RUN": 0}, result["counts"])
        self.assertFalse((gp.HERE / "gold" / "saman.json").read_bytes() == gp.canonical_json(gp.read_json(self.workspace / gp.DATASET)))

    def test_coverage_reports_actual_plan_membership(self):
        report = gp.coverage(self.baseline)
        self.assertEqual(102, report["criterion_count"])
        self.assertEqual(102, report["counts"]["MISSING"])
        self.assertEqual(min(gp.gold_criteria(self.baseline)), report["criteria"][0]["criterion_id"])

    def test_rejects_nonofficial_host_and_body_hash_mutation(self):
        self._write_manifest(requested_url="https://evil.example/x")
        with self.assertRaisesRegex(ValueError, "official_host"):
            gp.verify_snapshot(self.bundle, self.baseline)
        self._write_manifest()
        (self.bundle / "body.txt").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "hash_or_size"):
            gp.verify_snapshot(self.bundle, self.baseline)

    def test_rejects_missing_exact_quote_wrong_scope_and_mcp_source(self):
        d = dict(self.draft, quote="invented text")
        with self.assertRaisesRegex(ValueError, "quote_not_exactly"):
            gp.extract_candidate(self.workspace, self.baseline, d, self.bundle)
        d = dict(self.draft, scope="other")
        with self.assertRaisesRegex(ValueError, "scope_mismatch"):
            gp.extract_candidate(self.workspace, self.baseline, d, self.bundle)
        d = dict(self.draft, source_kind="mcp_response")
        with self.assertRaisesRegex(ValueError, "mcp_output"):
            gp.extract_candidate(self.workspace, self.baseline, d, self.bundle)

    def test_rejects_nonmember_and_non_gold_criterion(self):
        d = dict(self.draft, criterion_id="NO-SUCH-ID")
        with self.assertRaisesRegex(ValueError, "not_gold_required"):
            gp.extract_candidate(self.workspace, self.baseline, d, self.bundle)
        allc, _, _ = gp.criteria_index(self.baseline)
        non_gold = next(c for c in allc.values() if not c.get("gold_required"))
        d = dict(self.draft, criterion_id=non_gold["id"], tool=non_gold["target"], scope=non_gold["domain"])
        with self.assertRaisesRegex(ValueError, "not_gold_required"):
            gp.extract_candidate(self.workspace, self.baseline, d, self.bundle)

    def test_requires_typed_hash_and_review_scope(self):
        c = gp.extract_candidate(self.workspace, self.baseline, self.draft, self.bundle)
        with self.assertRaisesRegex(ValueError, "typed_candidate_hash"):
            gp.review_candidate(self.workspace, c["candidate_sha256"], "fixture-reviewer", "approve", "wrong", "synthetic_test")
        with self.assertRaisesRegex(ValueError, "fixture_requires_synthetic"):
            gp.review_candidate(self.workspace, c["candidate_sha256"], "fixture-reviewer", "approve", c["candidate_sha256"], "human")

    def test_rejects_future_timestamp_and_mcp_as_manifest_source_kind(self):
        future = gp.now_utc().replace(year=gp.now_utc().year + 1).isoformat()
        self._write_manifest(observed_at=future)
        with self.assertRaisesRegex(ValueError, "timestamp_in_future"):
            gp.verify_snapshot(self.bundle, self.baseline)
        self._write_manifest()
        d = dict(self.draft, source_kind="runner_output")
        with self.assertRaisesRegex(ValueError, "mcp_output"):
            gp.extract_candidate(self.workspace, self.baseline, d, self.bundle)

    def test_replay_rejects_post_freeze_mutation(self):
        self._build_frozen()
        with (self.bundle / "body.txt").open("ab") as f: f.write(b" changed")
        with self.assertRaisesRegex(ValueError, "snapshot_body_hash_or_size_mismatch|frozen_hash_mismatch"):
            gp.replay(self.workspace, self.bundle, [])

    def test_freeze_requires_review_and_refuses_production_gold_destination(self):
        gp.extract_candidate(self.workspace, self.baseline, self.draft, self.bundle)
        with self.assertRaisesRegex(ValueError, "ledger_missing"):
            gp.freeze(self.workspace, self.baseline, self.bundle)
        with self.assertRaisesRegex(ValueError, "production_gold"):
            gp.freeze(gp.HERE / "gold", self.baseline, self.bundle)

    def test_missing_observation_is_not_run(self):
        c, _ = self._build_frozen()
        result = gp.replay(self.workspace, self.bundle, [])
        self.assertEqual("NOT_RUN", result["results"][0]["status"])

    def test_import_collector_output_is_offline_and_rechecks_snapshot_bytes(self):
        collection = self.root / "collector-output"
        collection.mkdir()
        body = b"Independent official snapshot body"
        (collection / "reference-01.body").write_bytes(body)
        requested = f"https://{self.host}/sample"
        record = {"status": 200, "method": "GET", "mode": "reference", "tls_verified": True,
                  "requested_url": requested, "final_url": requested, "hops": [],
                  "observed_at": gp.now_utc().isoformat(), "body_path": "reference-01.body",
                  "body_bytes": len(body), "body_sha256": gp.sha256_bytes(body)}
        gp.write_json(collection / "reference_manifest.json", {"schema_version": 2, "records": [record]})
        output = self.root / "imported-snapshot"
        result = gp.import_collection(collection, output, self.baseline)
        self.assertEqual(0, result["network_requests"])
        self.assertEqual(1, result["snapshots_imported"])
        verified = gp.verify_snapshot(output, self.baseline)
        self.assertFalse(verified["fixture_only"])
        imported = verified["snapshots"][0]
        self.assertEqual(gp.sha256_bytes(body), imported["body_sha256"])

    def test_collector_import_rejects_modified_body(self):
        collection = self.root / "bad-collector"
        collection.mkdir()
        (collection / "reference-01.body").write_bytes(b"mutated")
        record = {"status": 200, "method": "GET", "mode": "reference", "tls_verified": True,
                  "requested_url": f"https://{self.host}/sample", "final_url": f"https://{self.host}/sample",
                  "hops": [], "observed_at": gp.now_utc().isoformat(), "body_path": "reference-01.body",
                  "body_bytes": 6, "body_sha256": "0" * 64}
        gp.write_json(collection / "reference_manifest.json", {"schema_version": 2, "records": [record]})
        with self.assertRaisesRegex(ValueError, "collector_body_hash_or_size_mismatch"):
            gp.import_collection(collection, self.root / "bad-import", self.baseline)


if __name__ == "__main__":
    unittest.main()
