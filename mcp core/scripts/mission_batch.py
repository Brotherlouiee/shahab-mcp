"""Trusted local operator's bank-neutral batch review.

No MCP tool calls this module. Preview writes no approvals and sends no
requests. Seal requires two separately supplied review digests for the
entire exact batch; each existing PR23 per-read approval is still bound to
its own immutable files, path, scope, artifact and expiry.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

# -I excludes the script directory. Resolve only the reviewed sibling modules.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mission_catalog import (canonical, digest, expiry, identifier, open_catalog,
                              parse, pin, positive, require, safe_bundle)


def encoded(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def exclusive(path, data):
    with path.open("xb") as stream:
        stream.write(data)


def build_preview(path):
    import independent_mcp_launcher as launcher
    runner = launcher.runner
    authority = launcher.authority
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path and path.is_file()
            and not path.is_symlink(), "invalid private draft path")
    root = path.parent
    raw = path.read_bytes()
    spec = parse(raw)
    require(type(spec) is dict and set(spec) == {
        "version","status","mission_id","expires","artifact","budget","actions"
    } and type(spec["version"]) is int and spec["version"] == 1
        and spec["status"] == "DRAFT", "invalid batch draft")
    mission_id = identifier(spec["mission_id"])
    deadline = expiry(spec["expires"])
    require(deadline > datetime.now(timezone.utc), "expired batch")
    artifact = spec["artifact"]
    runner.verify(**artifact)
    budget = spec["budget"]
    require(type(budget) is dict and set(budget) == {
        "actions","requests","decoded_bytes","seconds"}, "invalid budget")
    for v in budget.values():
        positive(v)
    actions = spec["actions"]
    require(type(actions) is list and 0 < len(actions) <= budget["actions"],
            "invalid batch size")
    mission_path = root / "mission.json"
    require(not mission_path.exists() and not mission_path.is_symlink(),
            "existing mission")
    out, review, rows = {}, [], []
    names, targets, drafts, runs, routes = set(), set(), set(), set(), set()
    totals = dict(requests=0, decoded_bytes=0, seconds=0)
    for a in actions:
        require(type(a) is dict and set(a) == {"action_id","draft_dir","bundle"},
                "invalid draft row")
        name = identifier(a["action_id"])
        src = safe_bundle(root, a["draft_dir"])
        target = root / identifier(a["bundle"])
        require(name not in names and src not in drafts and target not in targets
                and not target.exists() and not target.is_symlink(),
                "duplicate or existing run")
        names.add(name); drafts.add(src); targets.add(target)
        keys = ("bank.json","plan.json","policy.json")
        require({p.name for p in src.iterdir()} == set(keys) and
                all((src/k).is_file() and not (src/k).is_symlink() for k in keys),
                "invalid draft files")
        bank, plan, policy = [parse((src/k).read_bytes()) for k in keys]
        require(all(type(d) is dict and d.get("status") == "DRAFT"
                    for d in (bank,plan,policy)), "inputs must be drafts")
        require(plan["mission_id"] == policy["mission_id"] == mission_id
                and plan["run_id"] == policy["run_id"]
                and plan["approval_ref"] == policy["approval_ref"]
                and plan["authorization_ref"] == policy["approval_ref"]
                and isinstance(policy["approval_ref"],str)
                and policy["approval_ref"].strip()
                and policy["approval_ref"] != "fixture-only",
                "draft identity mismatch")
        run_id = identifier(plan["run_id"])
        require(run_id not in runs, "duplicate run identity")
        runs.add(run_id)
        require(policy["mode"] == plan["mode"] == "live"
                and policy["version"] in (3,4) and len(policy["reads"]) == 1,
                "one approved contract per contained run")
        rule = policy["reads"][0]
        require(rule.get("effect") == "public_read_only"
                and isinstance(rule.get("evidence"),str) and rule["evidence"].strip()
                and rule["evidence"] != "synthetic-search-reviewed"
                and plan["read_only_ref"] == rule["evidence"], "read evidence required")
        until = expiry(policy["expires"])
        require(datetime.now(timezone.utc) < expiry(rule["expires"]) <= until <= deadline
                and 0 < positive(policy["seconds"]) <= 60, "invalid read expiry")
        bank_id = identifier(bank["bank_id"])
        require(bank_id == policy["bank_id"], "bank mismatch")
        tool = identifier(bank["tool_prefix"] + "_" + rule["operation"])
        args = runner.selection(rule)
        route = (bank_id, tool, canonical(args))
        require(route not in routes, "ambiguous route")
        routes.add(route)
        # Same identity binding as the historical owner preparation, now
        # parameterized by the draft rather than a particular bank website.
        del bank["status"]
        plan.update(status="APPROVED",core_wheel={"sha256":artifact["wheel"]},
                    bank_sha256=authority.digest(runner.HERE))
        policy.update(status="APPROVED",core_sha256=artifact["wheel"],
                      bank_sha256=plan["bank_sha256"],
                      launcher_sha256=authority.digest(authority.__file__),
                      profile_sha256=digest(encoded(bank)),
                      plan_sha256=digest(encoded(plan)))
        approval = dict(status="APPROVED",purpose="candidate-public-read",
                        artifact=artifact,authorization_ref=policy["approval_ref"],
                        runner_sha256=authority.digest(runner.HERE),
                        policy_sha256=digest(encoded(policy)))
        ap = digest(encoded(approval))
        extra = dict(status="APPROVED",purpose="independent-mcp-public-read-execute",
                     candidate_approval_sha256=ap,launcher_sha256=authority.digest(launcher.HERE),
                     artifact=artifact,authorization_ref=policy["approval_ref"],
                     bundle_path=str(target))
        lp = digest(encoded(extra))
        out[target] = {k:encoded(v) for k,v in zip(
            (*keys,"approval.json","launcher-approval.json"),(bank,plan,policy,approval,extra),
            strict=True)}
        row = dict(action_id=name,bundle=target.name,approval=ap,launcher_approval=lp,
                   bank_id=bank_id,tool=tool,arguments=args,run_id=run_id,
                   expires=policy["expires"],requests=positive(policy["requests"]),
                   decoded_bytes=positive(policy["total_bytes"]),seconds=policy["seconds"])
        rows.append(row)
        for k in totals:
            totals[k] += row[k]
        review.append(dict(action=row, official_domains=policy["domains"],
                           evidence=rule["evidence"], plan=plan, policy=policy,
                           bank=bank))
    require(all(totals[k] <= budget[k] for k in totals), "aggregate budget exceeded")
    doc = dict(version=1,mission_id=mission_id,expires=spec["expires"],
               artifact=artifact,budget=budget,actions=rows)
    manifest = encoded(doc)
    candidate_pin = digest(canonical(dict(root=str(root),draft_sha256=digest(raw),
        candidates=[dict(bundle=p.name,files={k:digest(v) for k,v in files.items()
                    if k!="launcher-approval.json"}) for p,files in out.items()])).encode())
    launcher_pin = digest(canonical(dict(candidate_batch_sha256=candidate_pin,
        manifest_sha256=digest(manifest),
        launchers=[dict(bundle=p.name,sha256=digest(files["launcher-approval.json"]))
                   for p,files in out.items()])).encode())
    return dict(root=root,output=out,manifest=manifest,review=review,
                candidate_pin=candidate_pin,launcher_pin=launcher_pin,
                mission_pin=digest(manifest),artifact=artifact)


def seal(path, candidate_pin, launcher_pin):
    import independent_mcp_launcher as launcher
    batch = build_preview(path)
    require(pin(candidate_pin)==batch["candidate_pin"]
            and pin(launcher_pin)==batch["launcher_pin"], "batch review pin mismatch")
    # A separately supplied trusted local review is mandatory. Never expose
    # this function as an MCP tool. Partial directories on failure are kept;
    # a second attempt may not overwrite or silently repair them.
    rows = parse(batch["manifest"])["actions"]
    for row in rows:
        target = batch["root"]/row["bundle"]
        target.mkdir(exist_ok=False)
        for name,data in batch["output"][target].items():
            exclusive(target/name,data)
        launcher.reviewed_bundle(target,batch["artifact"],row["approval"],
                                 row["launcher_approval"],execution=True)
    # Publish only after all independent per-read preconditions passed.
    mission_path = batch["root"]/"mission.json"
    exclusive(mission_path,batch["manifest"])
    catalog = open_catalog(mission_path,batch["mission_pin"])
    require(len(catalog.discover())==len(rows), "batch is not fresh")
    return dict(status="REVIEWED_LOCAL_MISSION_ONLY",mission_sha256=batch["mission_pin"],
                actions=len(rows),dispatch_started=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft",required=True,type=Path)
    parser.add_argument("--candidate-review-sha256")
    parser.add_argument("--launcher-review-sha256")
    args=parser.parse_args()
    try:
        if args.candidate_review_sha256 or args.launcher_review_sha256:
            result=seal(args.draft,args.candidate_review_sha256,args.launcher_review_sha256)
        else:
            preview=build_preview(args.draft)
            result=dict(status="DRAFT_REVIEW_ONLY",review=preview["review"],
                        candidate_review_sha256=preview["candidate_pin"],
                        launcher_review_sha256=preview["launcher_pin"],
                        warning="Owner must independently verify all source evidence and exact scopes. No dispatch.")
        # Trusted private local terminal only, not the server's STDOUT.
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except Exception as exc:
        print("Batch stopped: "+type(exc).__name__,file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
