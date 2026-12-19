"""Read-only inventory of historical Shahab public-bank execution evidence.

Run once on the Windows host, not through MCP. No network, approvals, policy
changes, raw response bodies, credentials, or deployment. Historical
accounting is not semantic acceptance and never authorizes fresh execution.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

BANKS = {"saman", "tourism"}
ROOT_PREFIXES = ("manual-pr23", "manual-pr24", "manual-pr25", "manual-pr26",
                 "pr23-local", "local-pr23")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require(condition):
    if not condition:
        raise ValueError("historical evidence mismatch")


def private_regular(path, root):
    require(path.is_file() and not path.is_symlink() and path.resolve() == path
            and path.is_relative_to(root))
    return path


def inspect(folder, root, kind):
    def f(name):
        return private_regular(folder / name, root)

    profile = read(f("bank.json"))
    policy = read(f("policy.json"))
    profile_pin = sha(f("bank.json"))
    policy_pin = sha(f("policy.json"))
    bank = profile["bank_id"]
    require(bank in BANKS and bank == policy["bank_id"]
            and policy["mode"] == "live" and policy["profile_sha256"] == profile_pin)
    summary = read(f("get-session-summary.json" if kind == "GET" else "launcher-summary.json"))
    approval_file = f("get-session.json" if kind == "GET" else "approval.json")
    approval = read(approval_file)
    require(f("dispatch.started").read_text(encoding="ascii").strip() == sha(approval_file)
            and approval["status"] == "APPROVED" and approval["artifact"] == summary["artifact"]
            and summary["status"] == "STDIO_CLOSED" and summary["outstanding"] == 0
            and not summary["host_failure"] and type(summary["requests"]) is int
            and summary["requests"] > 0 and summary["audit_sha256"] == sha(f("audit.jsonl")))
    if kind == "GET":
        require(approval["inputs"]["bank.json"] == profile_pin
                and approval["inputs"]["policy.json"] == policy_pin)
    else:
        require(approval["policy_sha256"] == policy_pin and len(policy["reads"]) == 1
                and policy["reads"][0].get("effect") == "public_read_only")
    row = dict(bank=bank, kind=kind, bundle=folder.relative_to(root).as_posix(),
               profile_sha256=profile_pin, policy_sha256=policy_pin,
               version=summary["artifact"]["version"], artifact=summary["artifact"],
               audit_sha256=summary["audit_sha256"], requests=summary["requests"],
               decoded_bytes=summary["decoded_bytes"],
               profile_route_counts={k:len(v) for k,v in profile.get("source_routes",{}).items()
                                     if type(v) is list},
               category_route_counts={k:len(v) for k,v in profile.get("category_routes",{}).items()
                                      if type(v) is list},
               selector_names=sorted(profile.get("selectors",{})),
               banking_rule_counts={k:len(v) for k,v in profile.get("banking",{}).items()
                                    if type(v) is list},
               extraction_operations=sorted(profile.get("content_extraction",{}).get("by_operation",{})),
               max_response_bytes=profile.get("runtime",{}).get("max_response_bytes"),
               catalog_rules=len(policy.get("catalog_reads",[])))
    if kind == "GET":
        row["tools"] = approval["tools"]
        row["receipt_binding"] = summary.get("receipt_binding")
        # Count only metadata, never serialize registry content or raw bodies.
        state = profile.get("runtime",{}).get("state_dir","state")
        registry = (folder/state/"public-catalog.json").resolve()
        if registry.is_relative_to(folder) and registry.is_file() and not registry.is_symlink():
            obj = read(private_regular(registry, root))
            if obj.get("bank_id") == bank:
                row["catalog_counts"] = {k:len(obj[k]) for k in ("services","pages","documents","feeds")
                                         if isinstance(obj.get(k),dict)}
    else:
        rule = policy["reads"][0]
        row["operation"] = rule["operation"]
        row["input_fields"] = sorted(rule.get("filters",{}))
        row["policy_version"] = policy["version"]
        # Exact argument values and body remain in the private historical
        # bundle; a future draft must go through existing mission_batch review.
    return row


def inventory(root):
    root = root.resolve(strict=True)
    require(root.is_dir())
    rows, skipped = [], 0
    for start in sorted(root.iterdir()):
        if (not start.is_dir() or start.is_symlink() or start.is_junction()
                or not start.name.lower().startswith(ROOT_PREFIXES)):
            continue
        for current, dirs, names in os.walk(start, followlinks=False):
            folder = Path(current)
            if folder.resolve() != folder or not folder.is_relative_to(root):
                dirs[:] = []
                continue
            dirs[:] = [d for d in dirs if d not in ("state","evidence",".venv","__pycache__")
                       and not (folder/d).is_symlink() and not (folder/d).is_junction()]
            if "bank.json" not in names or "policy.json" not in names:
                continue
            for kind, filename in (("GET","get-session-summary.json"),("POST","launcher-summary.json")):
                if filename in names:
                    try:
                        rows.append(inspect(folder,root,kind))
                    except (OSError,ValueError,TypeError,KeyError):
                        skipped += 1
    return dict(status="HISTORICAL_INPUTS_ONLY", historical_candidates=rows,
                rejected_or_incomplete=skipped, bank_network_calls=0,
                approvals_created=0, deployment_changed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history-root", type=Path,
                        default=Path(os.environ["LOCALAPPDATA"])/"Shahab" if "LOCALAPPDATA" in os.environ else None)
    args = parser.parse_args()
    if args.history_root is None:
        parser.error("--history-root required")
    print(json.dumps(inventory(args.history_root), ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
