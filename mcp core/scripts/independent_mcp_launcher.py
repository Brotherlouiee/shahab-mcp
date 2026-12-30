"""Independent local STDIO lifecycle for one explicitly approved read.

Reuse the existing Worker, Host and Provider. The external local MCP client
owns initialize, tools/list and tools/call. Synthetic tests never enable live
network access. No remote transport, login or arbitrary command tool.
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


def worker_program():
    env = worker_environment()
    executable = sys.executable
    if sys.platform == "win32":
        # Same interpreter launch mechanism as CPython multiprocessing
        # on Windows: no intervening venv redirector creating its own job.
        # Derive the venv exclusively from the verified parent runtime.
        executable = sys._base_executable
        authority.require(Path(executable).is_file() and
                          sys.prefix != sys.base_prefix)
        env["__PYVENV_LAUNCHER__"] = sys.executable
    return executable, env


def stop_child(child):
    if child.poll() is not None:
        return
    child.terminate()
    try:
        child.wait(timeout=2)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait(timeout=2)



# The worker waits for the private start gate before importing MCP or
# entering the existing fixture Worker. On Linux the kernel delivers
# SIGKILL when its parent dies; on Windows the parent's non-inherited
# Job handle owns the worker's lifetime. Fail closed on other platforms.
WORKER_BOOTSTRAP = r'''
import math, os, sys, time
from pathlib import Path
parent = int(sys.argv.pop(1))
gate = Path(sys.argv.pop(1))
expected_venv = Path(sys.argv.pop(1)).resolve()
until = float(sys.argv.pop(1))
if not math.isfinite(until) or time.monotonic() >= until:
    raise SystemExit(125)
if (Path(sys.prefix).resolve() != expected_venv or sys.prefix == sys.base_prefix
        or not sys.flags.isolated or sys.flags.optimize
        or sys.version_info[:2] != (3, 12)):
    raise SystemExit(125)
if sys.platform == "linux":
    import ctypes, signal
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, int(signal.SIGKILL), 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "parent-death registration failed")
    if os.getppid() != parent:
        raise SystemExit(125)
elif sys.platform != "win32":
    raise SystemExit(125)
# Report the direct interpreter PID before any MCP or network code can run.
identity = gate.with_name("worker-identity")
temporary = gate.with_name("worker-identity.tmp")
with temporary.open("x", encoding="ascii") as f:
    f.write(f"{os.getpid()} {os.getppid()}")
os.replace(temporary, identity)
while not gate.is_file():
    if time.monotonic() >= until:
        raise SystemExit(125)
    time.sleep(0.01)
if time.monotonic() >= until or (sys.platform == "linux" and os.getppid() != parent):
    raise SystemExit(125)
'''


RUNNER_ENTRY = r'''
import hashlib, json, runpy
runner_path = Path(sys.argv[1]).resolve(strict=True) / "run_post_candidate.py"
expected = json.loads(sys.argv[4])[str(runner_path)]
if hashlib.sha256(runner_path.read_bytes()).hexdigest() != expected:
    raise SystemExit(125)
sys.argv = [str(runner_path), "--worker", *sys.argv[1:]]
runpy.run_path(str(runner_path), run_name="__main__")
'''


def containment_job():
    """Create a Windows kill-on-close Job; Linux uses the child bootstrap."""
    if sys.platform == "linux":
        return None
    authority.require(sys.platform == "win32", "unsupported containment platform")
    import win32job
    # pywin32 b312 declares the name as WCHAR*: use an empty string
    # for an unnamed job, not Python None.
    job = win32job.CreateJobObject(None, "")
    try:
        info = win32job.QueryInformationJobObject(
            job, win32job.JobObjectExtendedLimitInformation)
        info["BasicLimitInformation"]["LimitFlags"] |= (
            win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        win32job.SetInformationJobObject(
            job, win32job.JobObjectExtendedLimitInformation, info)
        return job
    except BaseException:
        job.Close()
        raise


def assign_job_process(job, pid):
    import win32api
    import win32con
    import win32job
    process = win32api.OpenProcess(
        win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE |
        win32con.PROCESS_QUERY_INFORMATION, False, pid)
    try:
        if not win32job.IsProcessInJob(process, job):
            win32job.AssignProcessToJobObject(job, process)
        authority.require(win32job.IsProcessInJob(process, job),
                          "worker outside containment job")
    finally:
        process.Close()


def release_worker(job, child, gate, deadline):
    if job is not None:
        assign_job_process(job, child.pid)
    # Require the actual interpreter to be our direct child. Do not assign
    # a second process into a potentially incompatible nested job hierarchy.
    identity = gate.with_name("worker-identity")
    until = deadline
    while not identity.is_file():
        authority.require(child.poll() is None and time.monotonic() < until,
                          "worker identity unavailable")
        time.sleep(0.01)
    pid, parent = map(int, identity.read_text(encoding="ascii").split())
    authority.require(pid == child.pid and parent == os.getpid() and
                      child.poll() is None and time.monotonic() < until,
                      "worker identity invalid or late")
    if job is not None:
        # Membership was assigned before the gate; check again without
        # performing a second job assignment.
        import win32api
        import win32con
        import win32job
        process = win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION,
                                       False, pid)
        try:
            authority.require(win32job.IsProcessInJob(process, job),
                              "worker outside containment job")
        finally:
            process.Close()
    # Gate cannot be reused, and is never created until containment is set.
    with gate.open("x", encoding="ascii") as f:
        f.write("ready")
    return pid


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
    return supervise(work, artifact, policy, loaded, pins, fixture=True)


def supervise(work, artifact, policy, loaded, pins, *, fixture):
    """Common lifecycle; only the trusted entrypoints select worker mode."""
    profile = loaded.path
    authority.require(fixture or (work / "dispatch.started").is_file(),
                      "execution approval not consumed")
    audit = work / "audit.jsonl"
    host = authority.Host(policy, audit, policy["seconds"], loaded=loaded)
    host.pins = pins
    child = None
    job = None
    outcome = "BLOCKED"
    stop_reason = "worker_exit"
    try:
        mailbox = host.channel()
        gate = mailbox / "launcher-ready"
        job = containment_job()
        # Reuse the existing worker. Synthetic mode retains its network-
        # denying audit hook and MockTransport; no test-only override here.
        executable, env = worker_program()
        args = [
            executable, "-I", "-B", "-c", WORKER_BOOTSTRAP + RUNNER_ENTRY,
            str(os.getpid()), str(gate), str(Path(sys.prefix).resolve()), str(host.end),
            str(HERE.parent), str(mailbox), str(profile),
            json.dumps({str(k): v for k, v in pins.items()}),
            "fixture" if fixture else "approved", "",
        ]
        # Inherit the external MCP client's pipe handles. Do not initialize,
        # list, call, parse, or write any protocol messages in this launcher.
        child = subprocess.Popen(args, cwd=work, env=env,
                                 shell=False)
        release_worker(job, child, gate, host.end)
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
            try:
                if job is not None:
                    job.Close()
            finally:
                host.close()
    if (host.failure or host.active or host.flows or host.reserved
            or any(authority.digest(p) != pin for p, pin in pins.items())):
        outcome = "BLOCKED"
    summary = {
        "mode": "synthetic_offline" if fixture else "local_approved_read",
        "status": outcome,
        "stop_reason": stop_reason,
        "requests": host.requests,
        "decoded_bytes": host.used,
        "outstanding": host.reserved,
        "host_failure": host.failure,
        "artifact": artifact,
        "audit_sha256": authority.digest(audit),
    }
    # A clean transport close is not evidence that a read occurred or that
    # its result is correct. Keep acceptance separate from lifecycle status.
    summary["acceptance"] = "NOT_EVALUATED"
    # No summary/log text on STDOUT: it belongs to MCP.
    with (work / "launcher-summary.json").open("x", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return 0 if outcome == "STDIO_CLOSED" else 2



def reviewed_bundle(folder, artifact, approval_pin, launcher_pin, *, execution=False):
    """Validate a fresh, operator-reviewed candidate bundle without dispatch.

    Existing candidate approval remains mandatory. A second independently
    supplied digest binds that approval to the exact independent launcher.
    This is a local trusted-operator contract, not remote authentication.
    """
    runner.verify(**artifact)
    folder = Path(folder).resolve(strict=True)
    require = authority.require
    require(folder.is_dir())
    files = ("bank.json", "plan.json", "policy.json", "approval.json",
             "launcher-approval.json")
    require({p.name for p in folder.iterdir()} == set(files),
            "bundle must be fresh and contain only reviewed inputs")
    require(all((folder / n).is_file() and not (folder / n).is_symlink()
                for n in files), "regular reviewed input required")
    require(not (folder / "dispatch.started").exists())
    policy = runner.approved(folder, approval_pin, artifact)
    loaded, profile, rule = runner.inputs(folder, policy, artifact["wheel"])
    require(policy["mode"] == "live" and 0 < policy["seconds"] <= 60)
    authority.expiry(policy["expires"])
    authority.expiry(rule["expires"])
    require(rule["evidence"] != "synthetic-search-reviewed" and
            all(not d.endswith((".test", ".invalid", ".localhost", ".example"))
                for d in policy["domains"]), "non-live destination")
    for value in (loaded.profile.runtime.state_dir,
                  loaded.profile.runtime.evidence_dir):
        target = loaded.resolve_project_path(value)
        require(target.is_relative_to(folder) and target != folder and
                not target.exists(), "fresh private state required")
    plan = folder / "plan.json"
    policy_path = folder / "policy.json"
    approval = folder / "approval.json"
    extra = folder / "launcher-approval.json"
    pins = {f: authority.digest(f) for f in (
        HERE, profile, plan, policy_path, approval, extra, runner.HERE,
        Path(authority.__file__), Path(runner.candidate.__file__),
        runner.candidate.WHEEL, runner.candidate.LOCK,
        runner.candidate.MANIFEST,
    )}
    if policy["version"] == 4:
        for f in (HERE.parent / "requirements-post-optional-v2.lock",
                  HERE.parent / "requirements-post-formats.lock",
                  runner.legacy_lock(rule)):
            if f is not None:
                pins[f] = authority.digest(f)
    require(pins[approval] == approval_pin and pins[extra] == launcher_pin)
    expected = dict(
        status="APPROVED",
        purpose=("independent-mcp-public-read-execute" if execution else
                 "independent-mcp-public-read-preflight"),
        candidate_approval_sha256=approval_pin,
        launcher_sha256=pins[HERE],
        artifact=artifact,
        authorization_ref=policy["approval_ref"],
    )
    if execution:
        # Prevent replay by copying an execution approval to a new run path.
        expected["bundle_path"] = str(folder)
    require(runner.strict_loads(extra.read_bytes()) == expected,
            "independent launcher approval mismatch")
    require(pins[profile] == policy["profile_sha256"] and
            pins[plan] == policy["plan_sha256"] and
            pins[runner.HERE] == policy["bank_sha256"] and
            pins[Path(authority.__file__)] == policy["launcher_sha256"] and
            runner.approved(folder, approval_pin, artifact) == policy and
            all(authority.digest(f) == pin for f, pin in pins.items()),
            "reviewed input changed")
    return policy, loaded, pins


def live_preflight(folder, artifact, approval_pin, launcher_pin):
    """Pure readiness check: no Host, Worker, network, or spent marker."""
    policy, _, pins = reviewed_bundle(folder, artifact, approval_pin, launcher_pin)
    return dict(status="PREFLIGHT_ONLY", bank_id=policy["bank_id"],
                launcher_sha256=pins[HERE], artifact=artifact,
                live_dispatch_enabled=False)


def serve_local(folder, artifact, approval_pin, launcher_pin):
    """Trusted local operator entrypoint for one approved public read.

    The caller cannot supply authority through an MCP Tool Call. An explicit
    execution-purpose approval, independently supplied pin and private fresh
    directory are required. No restart/retry after the marker is created.
    """
    folder = Path(folder).resolve(strict=True)
    policy, loaded, pins = reviewed_bundle(
        folder, artifact, approval_pin, launcher_pin, execution=True)
    authority.expiry(policy["expires"])
    authority.expiry(policy["reads"][0]["expires"])
    authority.require(all(authority.digest(f) == pin for f, pin in pins.items()),
                      "reviewed input changed")
    # Use the same candidate marker, so the existing runner cannot reuse
    # this directory. The trusted operator must preserve it even on failure.
    runner.mark_dispatch(folder, approval_pin)
    marker = folder / "dispatch.started"
    authority.require(marker.read_text(encoding="ascii") == approval_pin)
    pins[marker] = authority.digest(marker)
    return supervise(folder, artifact, policy, loaded, pins, fixture=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--live-preflight", type=Path, metavar="BUNDLE")
    parser.add_argument("--local-approved-read", type=Path, metavar="BUNDLE")
    parser.add_argument("--approval-sha256")
    parser.add_argument("--launcher-approval-sha256")
    parser.add_argument("--seconds", type=int, default=60,
                        help="Synthetic Host lifetime, at most 60 seconds")
    for name in ("version", "wheel", "manifest", "lock"):
        parser.add_argument("--" + name, required=True)
    ns = parser.parse_args()
    artifact = {k: getattr(ns, k) for k in ("version", "wheel", "manifest", "lock")}
    try:
        if ns.live_preflight is not None:
            authority.require(ns.work is None and ns.local_approved_read is None and
                              ns.seconds == 60 and
                              ns.approval_sha256 and ns.launcher_approval_sha256)
            result = live_preflight(ns.live_preflight, artifact,
                                    ns.approval_sha256, ns.launcher_approval_sha256)
            print(json.dumps(result), file=sys.stderr)
            return 0
        if ns.local_approved_read is not None:
            authority.require(ns.work is None and ns.seconds == 60 and
                              ns.approval_sha256 and ns.launcher_approval_sha256)
            return serve_local(ns.local_approved_read, artifact,
                               ns.approval_sha256, ns.launcher_approval_sha256)
        authority.require(ns.work is not None and not ns.approval_sha256 and
                          not ns.launcher_approval_sha256)
        return serve_offline(ns.work, artifact, seconds=ns.seconds)
    except (Exception, KeyboardInterrupt) as exc:
        # Keep raw paths, credentials and policy values out of the protocol.
        # Report only the local code location and numeric OS error, not
        # exception arguments, paths, policy contents or credentials.
        tb = exc.__traceback__
        while tb and tb.tb_next:
            tb = tb.tb_next
        location = (f"{tb.tb_frame.f_code.co_name}:{tb.tb_lineno}"
                    if tb else "unknown")
        print(f"Independent launcher stopped: {type(exc).__name__} "
              f"at {location} winerror={getattr(exc, 'winerror', None)}",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
