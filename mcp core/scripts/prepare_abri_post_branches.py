"""Prepare the historical Tourism public branch contract for fresh owner review.

Never dispatch or replay captured tokens/cookies. The existing generic batch
review seals the exact current-artifact inputs only after separate owner pins.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inspect_abri_history as history
import owner_branches as owner
import mission_batch as batch
from prepare_abri_stability import ARTIFACT, artifact_setup, require

HISTORICAL_AUDIT = "9980a60ca88cd04ca1e2bb1744bc79b28113e687185cbd2c84b7028a6bd1d292"


def source(root, bundle):
    folder = (root / bundle).resolve(strict=True)
    require(folder.is_relative_to(root), "historical bundle outside private root")
    row = history.inspect(folder, root, "POST")
    require(row["audit_sha256"] == HISTORICAL_AUDIT and row["bank"] == "tourism"
            and row["operation"] == "branches" and row["requests"] == 3,
            "historical audited branch scope not matched")
    path = history.private_regular(folder / "policy.json", root)
    require(history.sha(path) == row["policy_sha256"], "historical policy changed")
    rule = history.read(path)["reads"][0]
    steps = rule["steps"]
    require(rule["filters"] == {"province":"8","city":"1110"}
            and [s["method"] for s in steps] == ["GET","GET","POST"],
            "historical read scope not matched")
    pairs = steps[-1]["codec"]["pairs"]
    require(len(pairs) == 57 and all(p["name"] == "SearchBtn" for p in pairs[-2:]),
            "historical form shape not matched")
    return owner.page(steps[0]["url"]), owner.page(steps[-1]["url"]), owner.submits(
        [p["value"] for p in pairs[-2:]]), "pr23-settled-audit-" + HISTORICAL_AUDIT


def prepare(ns):
    root = ns.history_root.resolve(strict=True)
    artifact_setup(ns.artifact_core.resolve(strict=True))
    initial, target, labels, evidence = source(root, ns.historical_bundle)
    run_id = uuid4().hex
    # Fresh form and nonce are retrieved by the existing runtime when approved
    # and executed. Only the two public submit labels are reused from history.
    docs = owner.build(initial, target, labels,
                       str(int(datetime.now(timezone.utc).timestamp()*1000)),
                       evidence, run_id, seconds=100*60)
    owner.configure_session(docs, "observed-v1")
    bank, plan, policy = docs
    scope = Path(tempfile.mkdtemp(prefix="abri-v2-mixed-", dir=root)).resolve(strict=True)
    mission = scope / "tourism-branches"
    mission.mkdir()
    draft = mission / "draft"
    draft.mkdir()
    for name, doc in zip(("bank.json","plan.json","policy.json"), docs, strict=True):
        batch.exclusive(draft/name, batch.encoded(doc))
    spec = dict(version=1,status="DRAFT",mission_id=policy["mission_id"],
                expires=policy["expires"],artifact=ARTIFACT,
                budget=dict(actions=1,requests=policy["requests"],
                            decoded_bytes=policy["total_bytes"],seconds=policy["seconds"]),
                actions=[dict(action_id="tourism-branches-tehran",draft_dir="draft",bundle="reviewed")])
    path = mission / "batch-draft.json"
    batch.exclusive(path, batch.encoded(spec))
    preview = batch.build_preview(path)
    review = dict(status="DRAFT_REVIEW_ONLY",review=preview["review"],
                  candidate_review_sha256=preview["candidate_pin"],
                  launcher_review_sha256=preview["launcher_pin"],
                  mission_sha256=preview["mission_pin"])
    review_path = mission / "batch-review.json"
    batch.exclusive(review_path, batch.encoded(review))
    print(json.dumps(dict(status="DRAFT_REVIEW_ONLY",standing_root=str(scope),
                          post_mission=str(mission),batch_draft=str(path),
                          review_path=str(review_path),
                          candidate_review_sha256=preview["candidate_pin"],
                          launcher_review_sha256=preview["launcher_pin"],
                          mission_sha256=preview["mission_pin"],
                          expires=policy["expires"],
                          bank_network_calls=0,approvals_created=0),ensure_ascii=True,indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history-root",required=True,type=Path)
    parser.add_argument("--historical-bundle",required=True,type=Path)
    parser.add_argument("--artifact-core",required=True,type=Path)
    prepare(parser.parse_args())


if __name__ == "__main__":
    main()
