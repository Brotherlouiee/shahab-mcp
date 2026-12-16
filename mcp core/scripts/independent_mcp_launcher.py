"""Independent STDIO lifecycle proof, strictly synthetic/offline.

Reuse the candidate runner's existing Worker, Host and Provider.  The caller
owns MCP initialize, tools/list and tools/call. No live mode, arbitrary
profile, command execution tool, or bank network access is exposed here.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import run_post_candidate as runner
import test_host_authority as authority

ROOT = HERE.parents[1]
# Keep runtime credentials and Python path overrides out of the child.
ENV_KEYS = frozenset({
    "PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "TEMP", "TMP", "TMPDIR",
    "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "COMSPEC", "PATHEXT",
    "LANG", "LC_ALL", "LC_CTYPE",
})


def worker_environment():
    return {k: v for k, v in os.environ.items() if k.upper() in ENV_KEYS}


def stop_child(child):
    if child.poll() is not None:
        return
    child.terminate()
    try:
        child.wait(timeout=2)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait(timeout=2)


def serve_offline(work, artifact, *, seconds=60):
    """Own only the Host and worker lifecycle, with inherited STDIO.

    The synthetic fixture deliberately authorizes one operation; publishing
    the existing inventory is not authorization for every listed tool.
    """
    authority.require(type(seconds) is int and 1 <= seconds <= 60,
                      "invalid synthetic deadline")
    runner.verify(**artifact)
    work = Path(work).resolve()
    work.mkdir(parents=False, exist_ok=False)
    sys.path.insert(0, str(ROOT / "tests_candidate"))
    from test_read_flow import fixture, write
    from r01_fixture import configure

    policy, plan, _, plan_path, profile = fixture(
        work, core=artifact["wheel"]
    )
    rule = configure(policy, "json", "single", "json")
    policy["seconds"] = seconds
    plan.update(authorization_ref=policy["approval_ref"],
                read_only_ref=rule["evidence"])
    policy["bank_sha256"] = plan["bank_sha256"] = authority.digest(runner.HERE)
    policy["plan_sha256"] = authority.digest(write(plan_path, plan))
    policy_path = write(work / "policy.json", policy)
    loaded, profile, _ = runner.inputs(work, policy, artifact["wheel"])
    authority.require(policy["approval_ref"] == "fixture-only"
                      and policy["domains"] == ["alpha.example.test"]
                      and rule["evidence"] == "synthetic-search-reviewed")
    pins = {p: authority.digest(p) for p in (
        HERE, profile, plan_path, policy_path, runner.HERE,
        Path(authority.__file__), runner.candidate.WHEEL,
        runner.candidate.MANIFEST, runner.candidate.LOCK,
        ROOT / "tests_candidate" / "r01_fixture.py",
        ROOT / "tests_candidate" / "test_read_flow.py",
        ROOT / "tests_candidate" / "test_read_codec.py",
    )}
    audit = work / "audit.jsonl"
    host = authority.Host(policy, audit, policy["seconds"], loaded=loaded)
    host.pins = pins
    child = None
    outcome = "BLOCKED"
    stop_reason = "worker_exit"
    try:
        mailbox = host.channel()
        # This is the existing offline Worker, including its network-denying
        # audit hook and MockTransport. Never start it in approved/live mode.
        args = [
            sys.executable, "-I", "-B", "-c", runner.WORKER,
            str(HERE.parent), str(mailbox), str(profile),
            json.dumps({str(k): v for k, v in pins.items()}), "fixture", "",
        ]
        # Inherit the external MCP client's pipe handles. Do not initialize,
        # list, call, parse, or write any protocol messages in this launcher.
        child = subprocess.Popen(args, cwd=work, env=worker_environment(),
                                 shell=False)
        while child.poll() is None:
            if host.remaining() <= 0:
                stop_reason = "deadline"
                break
            if host.stopped.is_set():
                stop_reason = "host_stopped"
                break
            time.sleep(0.02)
        if stop_reason == "worker_exit" and child.poll() == 0:
            outcome = "STDIO_CLOSED"
        elif stop_reason == "worker_exit":
            stop_reason = "worker_failed"
    finally:
        try:
            if child is not None:
                stop_child(child)
        finally:
            host.close()
    if (host.failure or host.active or host.flows or host.reserved
            or any(authority.digest(p) != pin for p, pin in pins.items())):
        outcome = "BLOCKED"
    summary = {
        "mode": "synthetic_offline",
        "status": outcome,
        "stop_reason": stop_reason,
        "requests": host.requests,
        "decoded_bytes": host.used,
        "outstanding": host.reserved,
        "host_failure": host.failure,
        "artifact": artifact,
        "audit_sha256": authority.digest(audit),
    }
    # No summary/log text on STDOUT: it belongs to MCP.
    with (work / "launcher-summary.json").open("x", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return 0 if outcome == "STDIO_CLOSED" else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=60,
                        help="Synthetic Host lifetime, at most 60 seconds")
    for name in ("version", "wheel", "manifest", "lock"):
        parser.add_argument("--" + name, required=True)
    ns = parser.parse_args()
    artifact = {k: getattr(ns, k) for k in ("version", "wheel", "manifest", "lock")}
    try:
        return serve_offline(ns.work, artifact, seconds=ns.seconds)
    except (Exception, KeyboardInterrupt) as exc:
        # Keep raw paths, credentials and policy values out of the protocol.
        print("Independent launcher stopped: " + type(exc).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
