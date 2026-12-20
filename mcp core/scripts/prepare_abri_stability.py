"""Prepare, but never activate, a fresh bounded private ABRI stability review.

Historical settled GET bundles are inputs only. No bank calls, tunnel launch,
approval environment variables, or modification of the installed environment.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inspect_abri_history as history

ARTIFACT = dict(version="0.2.7.dev15",
                wheel="ed8612f5e757b1143384c16283fc8ddb7bd0ff20c619c502bd9253d649be0f35",
                manifest="392b57f30822ba4826e8cbe49ae05e5c6174a5dae6f1e83ed42b0076ca66f72d",
                lock="b7c8583d125453e9a9245fc2f2f3063363514f7ba66191755b41afb66c96fa27")
IDENTITY = ("schema_version", "bank_id", "bank_name", "tool_prefix", "official_domains", "base_url")
LIMITS = {"tourism": 2, "saman": 3}
TOOLS = ["services", "service_details", "contact"]  # historical evidence scope
from shahab_mcp_core.contracts import TOOLS as SHARED_TOOL_SPECS
EXPOSED_TOOLS = [spec.name for spec in SHARED_TOOL_SPECS]
TUNNEL = re.compile(r"tunnel_[a-f0-9]{32}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, ensure_ascii=True, indent=2, allow_nan=False) + "\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)


def merge_mapping(base, extra):
    """No last-write-wins: disjoint keys or exact agreement only."""
    for key, value in extra.items():
        if key in base:
            require(base[key] == value, f"conflicting profile field: {key}")
        else:
            base[key] = deepcopy(value)


def combine(base, fragments):
    out = deepcopy(base)
    for extra in fragments:
        require(all(out.get(key) == extra.get(key) for key in IDENTITY),
                "profile identity mismatch")
        for key, value in extra.items():
            if key in IDENTITY:
                continue
            if key in ("source_routes", "category_routes", "selectors", "banking"):
                require(isinstance(value, dict), "not a profile mapping")
                merge_mapping(out.setdefault(key, {}), value)
            elif key == "content_extraction":
                for name, rules in value.items():
                    if name == "by_operation":
                        merge_mapping(out.setdefault(key, {}).setdefault(name, {}), rules)
                    else:
                        merge_mapping(out.setdefault(key, {}), {name: rules})
            elif key == "runtime":
                # All historical projections have their own fresh relative
                # state/evidence roots; no change of transport behavior.
                require(out.get(key) == value, "runtime projection conflict")
            elif key in out:
                require(out[key] == value, f"conflicting profile field: {key}")
            else:
                out[key] = deepcopy(value)
    return out


def load_bundle(root, relative, bank, tools, profile_pin, policy_pin):
    folder = (root / relative).resolve(strict=True)
    require(folder == root / relative and folder.is_relative_to(root), "historical path mismatch")
    row = history.inspect(folder, root, "GET")
    require(row["bank"] == bank and row["tools"] == tools
            and row["profile_sha256"] == profile_pin and row["policy_sha256"] == policy_pin
            and row["receipt_binding"] == "GET_V1_ACCOUNTING_ONLY", "historical pin/scope mismatch")
    raw = (folder / "bank.json").read_bytes()
    policy_raw = (folder / "policy.json").read_bytes()
    require(sha(raw) == profile_pin and sha(policy_raw) == policy_pin, "historical input changed")
    policy = json.loads(policy_raw)
    require(not any(policy[k] for k in ("reads", "redirects", "cache", "replay")),
            "not a historical fresh GET scope")
    return raw, json.loads(raw), policy, row


def artifact_setup(source):
    from run_post_candidate import candidate, verify
    for target, key in ((candidate.WHEEL, "wheel"), (candidate.MANIFEST, "manifest")):
        if not target.is_file():
            origin = source / target.relative_to(candidate.ROOT)
            raw = origin.read_bytes()
            require(sha(raw) == ARTIFACT[key], f"artifact {key} mismatch")
            target.parent.mkdir(parents=True, exist_ok=True)
            write(target, raw)
    verify(**ARTIFACT)


def tunnel_id(ns, root, repo):
    values = set()
    explicit = ns.tunnel_id or os.environ.get("ABRI_PRIVATE_TUNNEL_ID")
    if explicit:
        require(TUNNEL.fullmatch(explicit), "invalid private tunnel ID")
        values.add(explicit)
    name = "shahab-abri-live-stdio.yaml"
    candidates = [ns.tunnel_config] if ns.tunnel_config else [
        repo / "abri-runtime-profiles" / name,
        repo.parent / "abri-runtime-profiles" / name,
        repo.parent / "live-pr27-abri-8995bad" / "abri-runtime-profiles" / name,
        root / "abri-runtime-profiles" / name,
    ]
    identified = []
    for path in candidates:
        if path and path.is_file():
            require(path.stat().st_size <= 65536, "tunnel profile too large")
            ids = set(TUNNEL.findall(path.read_text(encoding="utf-8-sig")))
            if ids:
                require(len(ids) == 1, "ambiguous tunnel profile identity")
                values |= ids
                identified.append(str(path))
    require(len(values) == 1, "private tunnel ID unavailable or ambiguous; specify --tunnel-config or --tunnel-id locally")
    return values.pop(), identified


def row_for(bank, profile, chain, contact, profile_hash):
    from shahab_mcp_core.source import SourceClient
    from shahab_mcp_core.profile import BankProfile
    validated = BankProfile.model_validate(profile)
    require(validated.bank_id == bank and not validated.read_contracts and
            not validated.runtime.replay_directory and not validated.runtime.cache_ttl_seconds
            and not validated.runtime.max_redirects, "not a fresh GET profile")
    seeds = sorted(set(chain["seeds"]) | set(contact["seeds"]))
    rules = chain["catalog_reads"]
    require(len(rules) == 1 and not contact["catalog_reads"], "unexpected chain contract")
    rule = rules[0]
    require(rule["operation"] == "read_source" and rule["method"] == "GET"
            and rule.get("parent_evidence") == "same_session"
            and rule["parent"] in chain["seeds"], "catalog parent contract mismatch")
    # Keep only explicitly evidenced exact destination and parent. Do not copy
    # the historical expiry or approval identity as a new authority.
    selected = {k: rule[k] for k in ("url", "parent", "max_bytes")}
    selected["ref"] = "owner-review-pr27-stability"
    allowed = set(chain["domains"]) | set(contact["domains"])
    require(all(urlsplit(u).scheme == "https" and urlsplit(u).netloc in allowed
                and SourceClient.canonical_url(u) == u for u in seeds + [selected["url"]]),
            "historical source outside scope")
    require(chain["requests"] == LIMITS[bank] and contact["requests"] == 1,
            "historical request budget mismatch")
    return dict(profile=bank+".json", profile_sha256=profile_hash, tools=EXPOSED_TOOLS.copy(),
                requests=LIMITS[bank], response_bytes=4_000_000, total_bytes=8_000_000,
                max_calls=len(EXPOSED_TOOLS), max_sessions=2, seconds=60, domains=sorted(allowed),
                seeds=seeds, catalog_reads=[selected])


def reviewed_post_missions(root, paths, banks, *, budget=None):
    """Pin only fresh, independently reviewed POST mission catalogues.

    Mission contents and per-action bundle approvals are revalidated by the
    existing catalogue and standing-scope validators. This helper never
    creates a mission, approval, dispatch marker, or bank request.
    """
    from mission_catalog import open_catalog

    rows, seen = [], set()
    for supplied in paths or ():
        folder = Path(supplied).absolute()
        require(folder.resolve(strict=True) == folder and folder.parent == root
                and folder.is_dir() and not folder.is_symlink()
                and re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", folder.name),
                "POST mission must be one private child folder under standing root")
        mission = folder / "mission.json"
        require(mission.is_file() and not mission.is_symlink()
                and mission.resolve() == mission, "regular POST mission file required")
        pin = sha(mission.read_bytes())
        catalog = open_catalog(mission, pin)
        require(dict(catalog.artifact) == ARTIFACT, "POST mission artifact mismatch")
        require(all(action.bank_id in banks for action in catalog.actions),
                "POST mission bank outside standing scope")
        require(catalog.discover(), "POST mission has no fresh unconsumed actions")
        require(folder.name not in seen, "duplicate POST mission folder")
        seen.add(folder.name)
        rows.append(dict(folder=folder.name, sha256=pin))
        if budget is not None:
            for action in catalog.actions:
                budget["sessions"] += 1
                budget["requests"] += action.requests
                budget["decoded_bytes"] += action.decoded_bytes
                budget["seconds"] += action.seconds
    return rows


def prepare(ns):
    root = ns.history_root.resolve(strict=True)
    repo = Path(__file__).resolve().parents[2]
    # The operator's checkout is pinned by the invocation; do not install
    # or build an alternate wheel. Refuse modified tracked input.
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    require(head == ns.head and not subprocess.check_output(
        ["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True).strip(),
        "checkout not clean at specified SHA")
    require(not subprocess.check_output(["git","-C",str(repo),"status","--porcelain",
                                         "--untracked-files=all","--","mcp core/scripts"],text=True).strip(),
            "runtime scripts not clean")
    artifact_setup(ns.artifact_core.resolve(strict=True))
    tunnel, config_paths = tunnel_id(ns, root, repo)
    # Pin all historical inputs to independent hashes from the reviewed
    # inventory. The local run paths are operator arguments, never Git data.
    chain_pins = {
        "tourism": ("73035a9ce3bfe32e2f1131b587d59c17cfe5ce47aaf4150dc94107b65c84666d",
                    "143d039539aa1966d9db682a73d10cba9c8b525798ad1bb1117f7c24eeec9b9b"),
        "saman": ("b4143a6f2c7a4f2878823c8883a8d98f9838a9a1bebe40c8b08ce0a623f00468",
                  "77f4fec4cfc203d6b5ab176f69910e25f350c45308cc31900ffa8a9edc30de13"),
    }
    fragments = {
        "tourism": [("contact",ns.coverage_run,"ed52615d1e5f9b7db1c86636a34ed60636851bb62a629253ccfce3b7040e838b",
                     "d3100b89e3301b815128788c20741ba5b023bb48dbce295ad79913501efefe38")],
        "saman": [
            ("contact",ns.content_run,"458008a47459a5fcae7e5477136c54d838473d5c5804660bc47448694da772e2",
             "64315e330ec4f08ee98dd80c10e40684b3feca0f8037af7cb1ab91b654ec57a9"),
            ("documents",ns.content_run,"84a7910092313e26e4f14e0b232d9d043a770eaac990620148f8976be3e2b610",
             "d0f763e6dffa6f91957c3e2a29ccef42d0b88706059b5f616f67f5131f09e417"),
            ("digital_systems",ns.coverage_run,"0d50f022b31c73809090a7b606a07bd9c1d42fac7cd51ddb9760de65fe65a5c3",
             "1528acbdc7549136111d7d8659f6250639d9d9e798d872037fd1803cd8a35c7b"),
        ]
    }
    raws, rows, provenance = {}, {}, {}
    for bank, pins in chain_pins.items():
        raw, profile, chain, evidence = load_bundle(root, ns.chain_run / ("get-"+bank),
                                                    bank, TOOLS[:2], *pins)
        additions = []
        provenance[bank] = [evidence]
        for tool, directory, pp, ap in fragments[bank]:
            _, fragment, policy, evidence = load_bundle(root, directory / ("get-"+bank+"-"+tool.replace("_","-")),
                                                         bank,[tool],pp,ap)
            provenance[bank].append(evidence)
            additions.append(fragment)
            if tool == "contact":
                contact = policy
        if bank == "saman":
            profile = combine(profile, additions)
            raw = encode(profile)
        else:
            # Preserve the full proven Tourism profile byte-for-byte; the
            # StandingScope check will reject a contact seed absent from it.
            for family in ("source_routes", "category_routes"):
                for key, urls in additions[0][family].items():
                    require(set(urls) <= set(profile[family].get(key, [])),
                            "contact seed absent from full tourism profile")
        raws[bank] = raw
        rows[bank] = row_for(bank, profile, chain, contact, sha(raw))
    # A launcher approval binds the actual bundle path; never move or copy
    # an already reviewed mission. Its parent is the new standing root.
    if ns.output_root is None:
        require(not ns.post_mission, "POST missions require --output-root")
        out = Path(tempfile.mkdtemp(prefix="abri-v2-stability-",dir=root)).resolve(strict=True)
    else:
        out = ns.output_root.absolute()
        require(out.resolve(strict=True) == out and out.is_dir() and out.parent == root,
                "standing output root must be a private child of history root")
        require(all(not (out/name).exists() and not (out/name).is_symlink()
                    for name in ("standing-candidate.json", "review.json",
                                 *(bank+".json" for bank in rows))),
                "standing output already exists")
    budget = dict(sessions=sum(r["max_sessions"] for r in rows.values()),
                  requests=sum(r["max_sessions"]*r["requests"] for r in rows.values()),
                  decoded_bytes=sum(r["max_sessions"]*r["total_bytes"] for r in rows.values()),
                  seconds=sum(r["max_sessions"]*r["seconds"] for r in rows.values()))
    missions = reviewed_post_missions(out, ns.post_mission, set(rows), budget=budget)
    for bank, raw in raws.items():
        write(out/(bank+".json"),raw)
    candidate = dict(version=2,purpose="owner-approved-private-tunnel-public-read",
                     owner_ref="pr27-stability-"+out.name,
                     expires=(datetime.now(timezone.utc)+timedelta(minutes=110)).isoformat(),
                     tunnel_id=tunnel,artifact=ARTIFACT,banks=rows,
                     budget=budget,
                     post_missions=missions)
    raw = encode(candidate)
    path = out/"standing-candidate.json"
    write(path,raw)
    # Offline schema and artifact validation only. No slot reservation,
    # materialization, approval env, subprocess server or dispatch.
    from run_abri_tunnel_stdio import StandingScope
    validated = StandingScope(path,sha(raw),tunnel)
    require(all(set(validated.available_get_tools(bank)) == set(EXPOSED_TOOLS) for bank in rows),
            "candidate discovery mismatch")
    post_routes = {bank: validated.post_routes(bank) for bank in rows}
    review = dict(status="DRAFT_REVIEW_ONLY",head=head,artifact=ARTIFACT,
                  candidate_path=str(path),candidate_sha256=sha(raw),expires=candidate["expires"],
                  banks=rows,budget=candidate["budget"],post_missions=missions,
                  post_actions={bank: [route for _, route, _ in routes]
                                for bank, routes in post_routes.items()},
                  profile_provenance=provenance,tunnel_config_paths=config_paths,
                  bank_network_calls=0,approvals_created=0,deployment_changed=False,
                  scope_note=("All shared GET tool contracts are agent-visible; POST actions are "
                              "available only from the pinned, unconsumed reviewed mission catalogues."))
    write(out/"review.json",encode(review))
    summary = {k:v for k,v in review.items() if k != "profile_provenance"}
    print(json.dumps(dict(summary,review_path=str(out/"review.json"),review_sha256=sha(encode(review))),
                     ensure_ascii=True,indent=2,allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--head",required=True)
    parser.add_argument("--history-root",type=Path,required=True)
    parser.add_argument("--chain-run",type=Path,required=True)
    parser.add_argument("--coverage-run",type=Path,required=True)
    parser.add_argument("--content-run",type=Path,required=True)
    parser.add_argument("--artifact-core",type=Path,required=True)
    parser.add_argument("--tunnel-id")
    parser.add_argument("--tunnel-config",type=Path)
    parser.add_argument("--output-root",type=Path,
                        help="Fresh private standing root containing the already reviewed POST mission directories")
    parser.add_argument("--post-mission",type=Path,action="append",default=[],
                        help="Fresh private child folder containing an independently reviewed mission.json; repeatable")
    prepare(parser.parse_args())


if __name__ == "__main__":
    main()
