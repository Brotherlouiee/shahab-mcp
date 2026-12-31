"""Candidate: authorized local public GET session using the installed Core.

The operator independently pins an exact, fresh, private bundle. An external
local MCP client chooses the standard tools and their arguments. No caller can
create authorization, supply a destination directly, or enable other methods.
No remote transport, proxy configuration, authentication, or bank writes.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import independent_mcp_launcher as launcher
import run_post_candidate as runner
import test_host_authority as authority
from mission_catalog import digest, expiry, parse, pin, positive, require
from shahab_mcp_core.profile import load_profile, load_site_profile
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.contracts import TOOLS, SITE_DISCOVERY_TOOLS, BROWSER_DISCOVERY_TOOLS, discovery_tools

FILES = {"bank.json", "plan.json", "policy.json", "get-session.json"}
MAX_CALLS = 200
MAX_REQUESTS = 200
MAX_SECONDS = 60
MAX_BYTES = 100_000_000
STANDARD = frozenset(s.name for s in TOOLS)
DISCOVERY = frozenset(s.name for s in SITE_DISCOVERY_TOOLS)
BROWSER_DISCOVERY = frozenset(s.name for s in BROWSER_DISCOVERY_TOOLS)

def discovery_tool_names(profile):
    return frozenset(s.name for s in discovery_tools(profile))


def code_pins():
    paths = (HERE, launcher.HERE, runner.HERE, Path(authority.__file__),
             HERE.parent / "mission_catalog.py", Path(runner.candidate.__file__))
    return {p.name:authority.digest(p) for p in paths}


def reviewed_session(folder, approval_pin):
    """No worker, HTTP or marker during review. Local ACL is a prerequisite."""
    folder = Path(folder)
    require(folder.is_absolute() and folder.resolve(strict=True) == folder
            and folder.is_dir() and not folder.is_symlink(), "invalid private bundle")
    require({p.name for p in folder.iterdir()} == FILES, "bundle not fresh")
    require(all((folder/n).is_file() and not (folder/n).is_symlink() for n in FILES),
            "non-regular input")
    raw = (folder/"get-session.json").read_bytes()
    require(digest(raw) == pin(approval_pin), "approval mismatch")
    doc = parse(raw)
    require(type(doc) is dict and set(doc) == {
        "version","status","purpose","bundle_path","artifact","code",
        "inputs","authorization_ref","tools","max_calls","expires"
    } and type(doc["version"]) is int and doc["version"] == 1
            and doc["status"] == "APPROVED" and doc["purpose"] == "local-public-get-session"
            and doc["bundle_path"] == str(folder), "approval fields")
    require(doc["code"] == code_pins(), "reviewed code changed")
    require(type(doc["inputs"]) is dict and set(doc["inputs"]) == FILES-{"get-session.json"}
            and all(authority.digest(folder/n)==pin(v) for n,v in doc["inputs"].items()),
            "reviewed input changed")
    require(type(doc["tools"]) is list and doc["tools"]
            and all(type(n) is str and n in STANDARD for n in doc["tools"])
            and len(doc["tools"])==len(set(doc["tools"])), "invalid tool scope")
    require(positive(doc["max_calls"])<=MAX_CALLS,"call budget")
    runner.verify(**doc["artifact"])
    policy = parse((folder/"policy.json").read_bytes())
    plan = parse((folder/"plan.json").read_bytes())
    loaded = load_profile(folder/"bank.json")
    cfg = loaded.profile.runtime
    require(policy["version"]==1 and type(policy["version"]) is int
            and policy["mode"]=="live" and not any(policy[k] for k in ("reads","redirects","cache","replay")),
            "GET only; no selected-reference grants, redirects, cache or replay")
    require(not loaded.profile.read_contracts and not cfg.replay_directory
            and cfg.cache_ttl_seconds==0 and cfg.max_redirects==0,
            "fresh GET-only profile required")
    require(policy["domains"] and all(not d.endswith((".test",".invalid",".localhost",".example"))
            for d in policy["domains"]), "non-live destination")
    authority.validate(policy,plan,loaded.profile,folder/"plan.json",folder/"bank.json")
    require(policy["core_sha256"]==doc["artifact"]["wheel"]
            and policy["bank_sha256"]==authority.digest(HERE)
            and policy["approval_ref"]==doc["authorization_ref"]
            and isinstance(doc["authorization_ref"],str)
            and doc["authorization_ref"].strip() and doc["authorization_ref"]!="fixture-only",
            "approval identity mismatch")
    require(0<positive(policy["seconds"])<=MAX_SECONDS
            and policy["seconds"]<=plan["deadline_seconds"]
            and positive(policy["requests"])<=MAX_REQUESTS
            and positive(policy["total_bytes"])<=MAX_BYTES
            and expiry(policy["expires"])<=expiry(doc["expires"]),
            "session budget/expiry invalid")
    require(authority.expiry(policy["expires"])>time.time(),"expired")
    paths = [loaded.resolve_project_path(v) for v in (cfg.state_dir,cfg.evidence_dir)]
    require(all(p.is_relative_to(folder) and p!=folder and not p.exists() for p in paths)
            and paths[0]!=paths[1] and not paths[0].is_relative_to(paths[1])
            and not paths[1].is_relative_to(paths[0]), "private fresh state")
    # Known exact catalog destinations still require the original observed
    # parent witness in this same run, verified by Host.catalog_allowed.
    pins = {folder/n:authority.digest(folder/n) for n in FILES}
    pins.update({HERE.parent/n:v for n,v in doc["code"].items()})
    pins.update({p:authority.digest(p) for p in (runner.candidate.WHEEL,
                 runner.candidate.MANIFEST,runner.candidate.LOCK)})
    require(pins[folder/"get-session.json"]==approval_pin
            and all(authority.digest(p)==v for p,v in pins.items()),"input changed")
    return doc,policy,loaded,pins


def worker(folder, mailbox, pins, *, transport=None):
    """Worker entry; production never passes transport. Test injection is local only."""
    from shahab_mcp_core.adapter import GenericBankAdapter
    from shahab_mcp_core.server import run_stdio
    from shahab_mcp_core.models import response
    from jsonschema import Draft202012Validator

    require(all(authority.digest(p)==v for p,v in pins.items()),"input changed")
    doc = parse((folder/"get-session.json").read_bytes())
    policy = parse((folder/"policy.json").read_bytes())
    discovery = policy.get("discovery_scope") is not None
    if discovery:
        from shahab_mcp_core.discovery import SiteDiscoveryAdapter
        loaded = load_site_profile(folder/"bank.json")
        adapter_cls = SiteDiscoveryAdapter
        tool_specs = discovery_tools(loaded.profile)
        require(set(doc["tools"]) <= {s.name for s in tool_specs}, "invalid discovery tool scope")
    else:
        loaded = load_profile(folder/"bank.json")
        adapter_cls, tool_specs = GenericBankAdapter, TOOLS
    provider = authority.Provider(mailbox)
    source = SourceClient(loaded,transport=transport)
    specs = {s.name:s for s in tool_specs}
    lock = threading.Lock()
    calls = 0

    class ScopedAdapter(adapter_cls):
        def call(self, tool_name, arguments):
            nonlocal calls
            with lock:
                if (calls>=doc["max_calls"] or provider.failed
                        or tool_name not in doc["tools"]
                        or not Draft202012Validator(specs[tool_name].json_schema()).is_valid(arguments)):
                    return response("blocked",warnings=["session_scope_or_budget_denied"])
                if any(authority.digest(p)!=v for p,v in pins.items()):
                    return response("blocked",warnings=["reviewed_input_changed"])
                calls += 1
                result = super().call(tool_name,arguments)
                if provider.failed:
                    return response("blocked",warnings=["host_accounting_failed"])
                return result

    try:
        run_stdio(loaded,adapter=ScopedAdapter(loaded,client=source,tool_specs=tool_specs,authorization_provider=provider),
                  authorization_provider=provider)
    finally:
        source.close()


WORKER_ENTRY = r'''
import sys,json
from pathlib import Path
scripts,folder,mailbox,pins=sys.argv[1:]
sys.path.insert(0,scripts)
from public_get_session import worker
worker(Path(folder),Path(mailbox),json.loads(pins))
'''


def serve(folder, approval_pin):
    doc,policy,loaded,pins = reviewed_session(folder,approval_pin)
    folder=Path(folder)
    require(all(authority.digest(p)==v for p,v in pins.items()),"input changed")
    runner.mark_dispatch(folder,approval_pin)
    marker=folder/"dispatch.started"
    pins[marker]=authority.digest(marker)
    audit=folder/"audit.jsonl"
    host=authority.Host(policy,audit,policy["seconds"],loaded=loaded)
    host.pins=pins
    child=job=None
    status="BLOCKED"
    reason="startup"
    try:
        mailbox=host.channel()
        gate=mailbox/"launcher-ready"
        job=launcher.containment_job()
        exe,env=launcher.worker_program()
        args=[exe,"-I","-B","-c",launcher.WORKER_BOOTSTRAP+WORKER_ENTRY,
              str(os.getpid()),str(gate),str(Path(sys.prefix).resolve()),str(host.end),
              str(HERE.parent),str(folder),str(mailbox),json.dumps({str(p):v for p,v in pins.items()})]
        child=subprocess.Popen(args,cwd=folder,env=env,shell=False)
        launcher.release_worker(job,child,gate,host.end)
        reason="worker_exit"
        while child.poll() is None:
            if host.remaining()<=0:
                reason="deadline"
                break
            if host.stopped.is_set():
                reason="host_stopped"
                break
            time.sleep(.02)
        if reason=="worker_exit" and child.poll()==0:
            status="STDIO_CLOSED"
        elif reason=="worker_exit":
            reason="worker_failed"
    finally:
        try:
            if child is not None:
                launcher.stop_child(child)
        finally:
            try:
                if job is not None:
                    job.Close()
            finally:
                host.close()
    if (host.failure or host.active or host.reserved or host.flows
            or any(authority.digest(p)!=v for p,v in pins.items())):
        status="BLOCKED"
    summary=dict(mode="local_public_get",bank_id=policy["bank_id"],status=status,
                 stop_reason=reason,artifact=doc["artifact"],requests=host.requests,
                 decoded_bytes=host.used,outstanding=host.reserved,host_failure=host.failure,
                 audit_sha256=authority.digest(audit),acceptance="NOT_EVALUATED",
                 receipt_binding="GET_V1_ACCOUNTING_ONLY")
    with (folder/"get-session-summary.json").open("x",encoding="utf8") as f:
        json.dump(summary,f,ensure_ascii=False,indent=2)
    return 0 if status=="STDIO_CLOSED" else 2


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle",type=Path,required=True)
    p.add_argument("--approval-sha256",required=True)
    p.add_argument("--review-only",action="store_true")
    a=p.parse_args()
    try:
        if a.review_only:
            doc,policy,_,_=reviewed_session(a.bundle,a.approval_sha256)
            print(json.dumps(dict(status="REVIEW_ONLY",bank_id=policy["bank_id"],
                tools=doc["tools"],dispatch_started=False)))
            return 0
        return serve(a.bundle,a.approval_sha256)
    except Exception as exc:
        print("GET session stopped: "+type(exc).__name__,file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
