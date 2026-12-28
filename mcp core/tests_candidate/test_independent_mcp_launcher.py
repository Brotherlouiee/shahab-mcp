"""External SDK client tests for the independent offline Launcher."""
import asyncio
import json
import os
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from shahab_mcp_core.contracts import TOOLS
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.server import build_server

from test_read_flow import FILTERS
from test_r01_launcher import artifact

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "scripts" / "independent_mcp_launcher.py"


def command(work, pins=None, *, seconds=60):
    args = ["-I", "-B", str(LAUNCHER), "--work", str(work),
            "--seconds", str(seconds)]
    for key, value in (artifact() if pins is None else pins).items():
        args.extend(["--" + key, value])
    return args


def read_summary(work):
    return json.loads((work / "launcher-summary.json").read_text(encoding="utf-8"))


def reviewed_metadata(folder, *, execution=False):
    """Test-only reviewed metadata; never grants permission to use a real site."""
    from test_read_flow import fixture, write, host
    from r01_fixture import configure
    import run_post_candidate as runner
    folder = folder.resolve()
    folder.mkdir()
    pins = artifact()
    policy, plan, _, plan_path, profile = fixture(
        folder, core=pins["wheel"])
    rule = configure(policy, "json", "single", "json")
    # Public-looking name is metadata only; no DNS or HTTP call.
    def replace_domain(value):
        return json.loads(json.dumps(value).replace(
            "alpha.example.test", "alpha.example.org"))
    policy = replace_domain(policy)
    bank = replace_domain(json.loads(profile.read_bytes()))
    rule = policy["reads"][0]
    rule["evidence"] = "test-read-review-reference"
    plan.update(approval_ref="test-review-only",
                authorization_ref="test-review-only",
                read_only_ref=rule["evidence"],
                bank_sha256=host.digest(runner.HERE))
    policy.update(approval_ref=plan["approval_ref"],
                  bank_sha256=plan["bank_sha256"],
                  profile_sha256=host.digest(write(profile, bank)),
                  plan_sha256=host.digest(write(plan_path, plan)))
    policy_path = write(folder / "policy.json", policy)
    approval = write(folder / "approval.json", dict(
        status="APPROVED", purpose="candidate-public-read",
        artifact=pins, authorization_ref=policy["approval_ref"],
        policy_sha256=host.digest(policy_path),
        runner_sha256=host.digest(runner.HERE)))
    pin = host.digest(approval)
    extra_doc = dict(
        status="APPROVED", purpose=("independent-mcp-public-read-execute" if execution else
                 "independent-mcp-public-read-preflight"),
        candidate_approval_sha256=pin,
        launcher_sha256=host.digest(LAUNCHER),
        artifact=pins, authorization_ref=policy["approval_ref"])
    if execution:
        extra_doc["bundle_path"] = str(folder)
    extra = write(folder / "launcher-approval.json", extra_doc)
    launcher_pin = host.digest(extra)
    return pins, pin, launcher_pin, (profile, plan_path, policy_path, approval, extra)


class IndependentLauncherTests(unittest.TestCase):
    def test_external_client_owns_tool_calls(self):
        async def exercise(work):
            async with Client(
                StdioServerParameters(command=sys.executable, args=command(work)),
                read_timeout_seconds=15,
            ) as client:
                tools = (await client.list_tools()).tools
                self.assertEqual(len(tools), 15)
                self.assertEqual({t.name for t in tools}, {"alpha_" + t.name for t in TOOLS})
                baseline = await build_server(load_profile(work / "bank.json")).list_tools()
                def inventory(items):
                    return {t.name: t.model_dump(mode="json", by_alias=True, exclude_none=True)
                            for t in items}
                self.assertEqual(inventory(tools), inventory(baseline))
                # Discovering tools must not dispatch any HTTP request.
                audit = work / "audit.jsonl"
                self.assertFalse(audit.exists() and any(
                    json.loads(line).get("event") == "reserved"
                    for line in audit.read_text(encoding="utf-8").splitlines()
                ))
                # A listed tool is not necessarily authorized.
                wrong = await client.call_tool("alpha_branches", {"province": "wrong"})
                self.assertEqual(wrong.structured_content["status"], "blocked")
                other = await client.call_tool("alpha_contact", {})
                self.assertEqual(other.structured_content["status"], "blocked")
                spec, = [t for t in TOOLS if t.name == "branches"]
                args = {k: v for k, v in FILTERS.items()
                        if k in spec.json_schema()["properties"]}
                result = (await client.call_tool("alpha_branches", args)).structured_content
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["data"]["items"], [{"code": "01"}])
                self.assertEqual(len(result["sources"]), 1)
                again = (await client.call_tool("alpha_branches", args)).structured_content
                self.assertEqual(again["status"], "blocked")
                return result

        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "independent"
            result = asyncio.run(exercise(work))
            # The SDK may close a pipe before waiting for a subprocess.
            # Only inspect evidence once the launcher has finished cleanup.
            deadline = time.monotonic() + 5
            while not (work / "launcher-summary.json").exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            summary = read_summary(work)
            self.assertEqual(summary["mode"], "synthetic_offline")
            self.assertEqual(summary["status"], "STDIO_CLOSED")
            self.assertEqual(summary["requests"], 1)
            self.assertEqual(summary["outstanding"], 0)
            self.assertIsNone(summary["host_failure"])
            rows = [json.loads(line) for line in
                    (work / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(sum(r.get("event") == "reserved" for r in rows), 1)
            receipts = [r for r in rows if r.get("redacted")]
            self.assertEqual(len(receipts), 1)
            self.assertEqual(receipts[0]["request_sha256"],
                             result["sources"][0]["request_sha256"])
            self.assertEqual(receipts[0]["sha256"], result["sources"][0]["sha256"])

    def test_wrong_artifact_is_rejected_before_start(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "rejected"
            result = subprocess.run(
                [sys.executable, *command(work, artifact() | {"wheel": "0" * 64})],
                input=b"", capture_output=True, timeout=15,
            )
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertFalse(work.exists())

    def test_work_directory_cannot_be_reused(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "used"
            work.mkdir()
            marker = work / "existing"
            marker.write_bytes(b"untouched")
            result = subprocess.run(
                [sys.executable, *command(work)],
                input=b"", capture_output=True, timeout=15,
            )
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertEqual(list(work.iterdir()), [marker])
            self.assertEqual(marker.read_bytes(), b"untouched")


    def test_idle_deadline_stops_worker_without_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "deadline"
            proc = subprocess.Popen(
                [sys.executable, *command(work, seconds=3)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            try:
                # Keep the caller's STDIO open without sending any request.
                # A bounded lifetime must not depend on the caller disconnecting.
                self.assertEqual(proc.wait(timeout=20), 2)
                out, _ = proc.communicate(timeout=5)
                self.assertEqual(out, b"")
                summary = read_summary(work)
                self.assertEqual(summary["status"], "BLOCKED")
                self.assertEqual(summary["requests"], 0)
                self.assertEqual(summary["outstanding"], 0)
                self.assertIn(summary["stop_reason"], {"deadline", "host_stopped"})
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
                for stream in (proc.stdin, proc.stdout, proc.stderr):
                    if stream and not stream.closed:
                        stream.close()

    def test_invalid_deadline_rejected_before_start(self):
        with tempfile.TemporaryDirectory() as td:
            for seconds in (0, 61):
                with self.subTest(seconds=seconds):
                    work = Path(td) / ("invalid-" + str(seconds))
                    result = subprocess.run(
                        [sys.executable, *command(work, seconds=seconds)],
                        input=b"", capture_output=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, b"")
                    self.assertFalse(work.exists())

    def test_policy_mutation_before_dispatch_fails_closed(self):
        async def exercise(work):
            call_attempted = False
            try:
                async with Client(
                    StdioServerParameters(command=sys.executable, args=command(work)),
                    read_timeout_seconds=15,
                ) as client:
                    self.assertEqual(len((await client.list_tools()).tools), 15)
                    policy = work / "policy.json"
                    before = policy.read_bytes()
                    policy.write_bytes(before + b" ")
                    spec, = [t for t in TOOLS if t.name == "branches"]
                    args = {k: v for k, v in FILTERS.items()
                            if k in spec.json_schema()["properties"]}
                    call_attempted = True
                    result = await client.call_tool("alpha_branches", args)
                    self.assertNotEqual((result.structured_content or {}).get("status"), "ok")
            except AssertionError:
                raise
            except Exception:
                # The host can terminate the child before an MCP error reaches
                # the caller. The required proof is independent audit evidence.
                if not call_attempted:
                    raise
            self.assertTrue(call_attempted)

        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "changed"
            asyncio.run(exercise(work))
            deadline = time.monotonic() + 5
            while not (work / "launcher-summary.json").exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            summary = read_summary(work)
            self.assertEqual(summary["status"], "BLOCKED")
            self.assertEqual(summary["requests"], 0)
            self.assertEqual(summary["outstanding"], 0)
            rows = [json.loads(line) for line in
                    (work / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertFalse(any(row.get("event") == "reserved" for row in rows))
            self.assertTrue(any(row.get("event") == "ipc_error_or_expiry" for row in rows))


    def test_worker_crash_after_handshake_is_not_restarted(self):
        # Test-only instrumentation exposes the PID of the real worker to
        # this local test process. No fault injection option in the launcher.
        fault_driver = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
pid_file = Path(sys.argv.pop(1))
import independent_mcp_launcher as launcher
# Record the real interpreter PID, not the Windows venv redirector.
import os
pid_file.with_name("supervisor.pid").write_text(str(os.getpid()), encoding="ascii")
real_release = launcher.release_worker
def observe(*args, **kwargs):
    pid = real_release(*args, **kwargs)
    pid_file.write_text(str(pid), encoding="ascii")
    return pid
launcher.release_worker = observe
raise SystemExit(launcher.main())
"""
        async def exercise(work, pid_file):
            args = ["-I", "-B", "-c", fault_driver, str(LAUNCHER.parent),
                    str(pid_file), *command(work)[3:]]
            reached = False
            try:
                async with Client(
                    StdioServerParameters(command=sys.executable, args=args),
                    read_timeout_seconds=15,
                ) as client:
                    self.assertEqual(len((await client.list_tools()).tools), 15)
                    pid = int(pid_file.read_text(encoding="ascii"))
                    os.kill(pid, signal.SIGTERM)
                    reached = True
                    # Keep the caller alive while the supervisor records exit.
                    deadline = time.monotonic() + 5
                    while not (work / "launcher-summary.json").exists() and time.monotonic() < deadline:
                        await asyncio.sleep(0.02)
            except Exception:
                if not reached:
                    raise
            self.assertTrue(reached)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            work = root / "crash"
            asyncio.run(exercise(work, root / "worker.pid"))
            summary = read_summary(work)
            self.assertEqual(summary["status"], "BLOCKED")
            self.assertEqual(summary["stop_reason"], "worker_failed")
            self.assertEqual(summary["requests"], 0)
            self.assertEqual(summary["outstanding"], 0)
            audit = work / "audit.jsonl"
            previous = audit.read_bytes()
            rows = [json.loads(line) for line in previous.splitlines()]
            self.assertEqual(sum(r.get("event") == "closed" for r in rows), 1)
            retry = subprocess.run(
                [sys.executable, *command(work)],
                input=b"", capture_output=True, timeout=15,
            )
            self.assertEqual(retry.returncode, 2)
            self.assertEqual(retry.stdout, b"")
            self.assertEqual(audit.read_bytes(), previous)

    def test_ipc_fault_before_reservation_denies_dispatch(self):
        # Inject a failure into the actual Host thread, not into MCP or the
        # fixture result. The SDK still launches the real offline Worker.
        fault_driver = """
import sys
sys.path.insert(0, sys.argv.pop(1))
import independent_mcp_launcher as launcher
def fault(self, owner, method, args):
    raise OSError("synthetic host IPC failure")
launcher.authority.Host.handle = fault
raise SystemExit(launcher.main())
"""
        async def exercise(work):
            args = ["-I", "-B", "-c", fault_driver, str(LAUNCHER.parent),
                    *command(work)[3:]]
            attempted = False
            try:
                async with Client(
                    StdioServerParameters(command=sys.executable, args=args),
                    read_timeout_seconds=15,
                ) as client:
                    self.assertEqual(len((await client.list_tools()).tools), 15)
                    spec, = [t for t in TOOLS if t.name == "branches"]
                    values = {k: v for k, v in FILTERS.items()
                              if k in spec.json_schema()["properties"]}
                    attempted = True
                    result = await client.call_tool("alpha_branches", values)
                    self.assertNotEqual((result.structured_content or {}).get("status"), "ok")
            except AssertionError:
                raise
            except Exception:
                if not attempted:
                    raise
            self.assertTrue(attempted)

        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "ipc-fault"
            asyncio.run(exercise(work))
            deadline = time.monotonic() + 5
            while not (work / "launcher-summary.json").exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            summary = read_summary(work)
            self.assertEqual(summary["status"], "BLOCKED")
            self.assertEqual(summary["host_failure"], "OSError")
            self.assertEqual(summary["requests"], 0)
            self.assertEqual(summary["outstanding"], 0)
            rows = [json.loads(line) for line in
                    (work / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertTrue(any(r.get("event") == "ipc_error_or_expiry" and
                                r.get("reason") == "OSError" for r in rows))
            self.assertFalse(any(r.get("event") == "reserved" for r in rows))
            self.assertEqual(sum(r.get("event") == "closed" for r in rows), 1)


    def test_live_preflight_only_and_reviewed_bundle_integrity(self):
        # Synthetic metadata exercises the real approval verifier.  No network
        # operation is permitted, and no server/worker should be started.
        from test_read_flow import fixture, write, host
        from r01_fixture import configure
        import run_post_candidate as runner
        import independent_mcp_launcher as launcher
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            folder = Path(td) / "reviewed"
            pins, pin, launcher_pin, paths = reviewed_metadata(folder)
            profile, plan_path, policy_path, approval, extra = paths
            def check(first=pin, second=launcher_pin):
                return launcher.live_preflight(folder, pins, first, second)
            with (
                patch.object(launcher.authority, "Host") as start_host,
                patch.object(launcher.subprocess, "Popen") as start_worker,
                patch.object(runner, "mark_dispatch") as consume,
                patch("socket.getaddrinfo", side_effect=AssertionError("network forbidden")),
            ):
                self.assertEqual(check()["status"], "PREFLIGHT_ONLY")
                self.assertFalse(check()["live_dispatch_enabled"])
                for first, second in ((None, launcher_pin), (pin, None),
                                      ("0"*64, launcher_pin), (pin, "0"*64)):
                    with self.subTest(first=first, second=second), self.assertRaises(ValueError):
                        check(first, second)
                for file in (profile, plan_path, policy_path, approval, extra):
                    original = file.read_bytes()
                    file.write_bytes(original + b" ")
                    try:
                        with self.subTest(file=file.name), self.assertRaises(ValueError):
                            check()
                    finally:
                        file.write_bytes(original)
                original = extra.read_bytes()
                bad = json.loads(original)
                bad["launcher_sha256"] = "0"*64
                write(extra, bad)
                try:
                    with self.assertRaises(ValueError):
                        check(pin, host.digest(extra))
                finally:
                    extra.write_bytes(original)
                # Reuse of a spent bundle or stale runtime is blocked.
                for name in ("dispatch.started", "state"):
                    marker = folder / name
                    marker.write_text("test-only")
                    try:
                        with self.assertRaises(ValueError):
                            check()
                    finally:
                        marker.unlink()
                start_host.assert_not_called()
                start_worker.assert_not_called()
                consume.assert_not_called()
            self.assertEqual({p.name for p in folder.iterdir()},
                             {"bank.json", "plan.json", "policy.json",
                              "approval.json", "launcher-approval.json"})



    def test_supervisor_forced_exit_terminates_real_worker(self):
        # Raw STDIO avoids the SDK's own process-tree cleanup masking a
        # launcher defect. Observe the actual child before killing its parent.
        import queue
        import threading
        fault_driver = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
pid_file = Path(sys.argv.pop(1))
import independent_mcp_launcher as launcher
# Record the real interpreter PID, not the Windows venv redirector.
import os
pid_file.with_name("supervisor.pid").write_text(str(os.getpid()), encoding="ascii")
real_release = launcher.release_worker
def observe(*args, **kwargs):
    pid = real_release(*args, **kwargs)
    pid_file.write_text(str(pid), encoding="ascii")
    return pid
launcher.release_worker = observe
raise SystemExit(launcher.main())
"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            work = root / "forced"
            pid_file = root / "worker.pid"
            temp = root / "temp"
            temp.mkdir()
            env = dict(os.environ, TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
            args = ["-I", "-B", "-c", fault_driver, str(LAUNCHER.parent),
                    str(pid_file), *command(work)[3:]]
            proc = subprocess.Popen([sys.executable, *args], env=env,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE)
            worker_pid = None
            handle = None
            observed_exit = False
            try:
                request = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                           "params": {"protocolVersion": "2024-11-05",
                                      "capabilities": {},
                                      "clientInfo": {"name": "containment-test", "version": "1"}}}
                proc.stdin.write((json.dumps(request) + "\n").encode())
                proc.stdin.flush()
                responses = queue.Queue()
                threading.Thread(target=lambda: responses.put(proc.stdout.readline()),
                                 daemon=True).start()
                response = json.loads(responses.get(timeout=15))
                self.assertEqual(response["id"], 1)
                self.assertIn("serverInfo", response["result"])
                worker_pid = int(pid_file.read_text(encoding="ascii"))
                if sys.platform == "win32":
                    import win32api
                    import win32event
                    handle = win32api.OpenProcess(0x00100000, False, worker_pid)
                    self.assertEqual(win32event.WaitForSingleObject(handle, 0), 258)
                else:
                    self.assertEqual(sys.platform, "linux")
                    self.assertTrue(Path(f"/proc/{worker_pid}/stat").is_file())
                # Kill the actual supervisor interpreter, not merely its
                # Windows venv redirector, while STDIO is still open.
                supervisor_pid = int(pid_file.with_name("supervisor.pid").read_text(
                    encoding="ascii"))
                if sys.platform == "win32":
                    supervisor_handle = win32api.OpenProcess(0x00100001, False, supervisor_pid)
                    try:
                        win32api.TerminateProcess(supervisor_handle, 125)
                        self.assertEqual(win32event.WaitForSingleObject(
                            supervisor_handle, 5000), 0)
                    finally:
                        supervisor_handle.Close()
                else:
                    self.assertEqual(supervisor_pid, proc.pid)
                    proc.kill()
                proc.wait(timeout=5)
                if handle is not None:
                    observed_exit = win32event.WaitForSingleObject(handle, 5000) == 0
                else:
                    deadline = time.monotonic() + 5
                    stat = Path(f"/proc/{worker_pid}/stat")
                    while time.monotonic() < deadline:
                        try:
                            state = stat.read_text().rsplit(")", 1)[1].split()[0]
                        except FileNotFoundError:
                            observed_exit = True
                            break
                        if state == "Z":
                            observed_exit = True
                            break
                        time.sleep(0.02)
                self.assertTrue(observed_exit, "worker survived supervisor death")
                self.assertFalse((work / "launcher-summary.json").exists(),
                                 "forced exit must not fabricate a clean summary")
                audit = work / "audit.jsonl"
                if audit.exists():
                    self.assertFalse(any(json.loads(line).get("event") == "reserved"
                                         for line in audit.read_text().splitlines()))
                retry = subprocess.run([sys.executable, *command(work)],
                                       input=b"", capture_output=True, timeout=15)
                self.assertEqual(retry.returncode, 2)
                self.assertEqual(retry.stdout, b"")
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
                # Cleanup only the recorded test worker on a failing case.
                if worker_pid is not None and not observed_exit:
                    try:
                        os.kill(worker_pid, signal.SIGTERM)
                    except (ProcessLookupError, OSError):
                        pass
                if handle is not None:
                    handle.Close()
                for stream in (proc.stdin, proc.stdout, proc.stderr):
                    if stream and not stream.closed:
                        stream.close()

    def test_existing_dispatch_marker_is_atomic_and_single_use(self):
        # Reuse the actual runner primitive; no approved bank inputs,
        # no host startup and no network traffic.
        from concurrent.futures import ThreadPoolExecutor
        import run_post_candidate as runner
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            pin = "a" * 64
            def attempt(_):
                try:
                    runner.mark_dispatch(folder, pin)
                    return True
                except FileExistsError:
                    return False
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(attempt, range(4)))
            self.assertEqual(results.count(True), 1)
            self.assertEqual(results.count(False), 3)
            self.assertEqual((folder / "dispatch.started").read_text(encoding="ascii"), pin)
            with self.assertRaises(FileExistsError):
                runner.mark_dispatch(folder, "b" * 64)
            self.assertEqual((folder / "dispatch.started").read_text(encoding="ascii"), pin)


    def test_local_execution_consumes_separate_path_bound_approval_before_worker(self):
        # This checks the actual execution entrypoint and marker, not the
        # real network. The common worker lifecycle is exercised separately
        # by the external-client fixture test.
        from unittest.mock import patch
        from shutil import copytree
        from test_read_flow import host
        import independent_mcp_launcher as launcher

        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            preflight = root / "preflight"
            reviewed = root / "execution"
            a, p, q, _ = reviewed_metadata(preflight)
            pins, pin, launcher_pin, _ = reviewed_metadata(reviewed, execution=True)
            copied = root / "copy"
            copytree(reviewed, copied)
            def stop_before_worker(work, artifact, policy, loaded, inputs, *, fixture):
                self.assertEqual(work, reviewed)
                self.assertFalse(fixture)
                marker = work / "dispatch.started"
                self.assertEqual(marker.read_text(encoding="ascii"), pin)
                self.assertEqual(inputs[marker], host.digest(marker))
                self.assertEqual(artifact, pins)
                # A crash after consuming approval must not restore authority.
                raise OSError("test-only failure before worker startup")

            with (
                patch.object(launcher, "supervise", side_effect=stop_before_worker) as start,
                patch.object(launcher.authority, "Host") as start_host,
                patch.object(launcher.subprocess, "Popen") as start_worker,
                patch("socket.getaddrinfo", side_effect=AssertionError("network forbidden")),
                patch("socket.socket.connect", side_effect=AssertionError("network forbidden")),
            ):
                with self.assertRaises(ValueError):
                    launcher.serve_local(preflight, a, p, q)
                with self.assertRaises(ValueError):
                    launcher.serve_local(copied, pins, pin, launcher_pin)
                with self.assertRaises(ValueError):
                    launcher.serve_local(reviewed, pins, pin, "0"*64)
                self.assertFalse((reviewed / "dispatch.started").exists())
                start.assert_not_called()
                with self.assertRaisesRegex(OSError, "test-only failure"):
                    launcher.serve_local(reviewed, pins, pin, launcher_pin)
                start.assert_called_once()
                with self.assertRaises(ValueError):
                    launcher.serve_local(reviewed, pins, pin, launcher_pin)
                self.assertEqual(start.call_count, 1)
                self.assertEqual((reviewed / "dispatch.started").read_text(
                    encoding="ascii"), pin)
                self.assertFalse((preflight / "dispatch.started").exists())
                self.assertFalse((copied / "dispatch.started").exists())
                start_host.assert_not_called()
                start_worker.assert_not_called()


    def test_worker_loss_during_reserved_dispatch_preserves_accounting(self):
        # Stall the actual offline transport after Host reservation. No real
        # HTTP traffic, and no fabricated reservation or settlement.
        fault_driver = r"""
import sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
pid_file = Path(sys.argv.pop(1))
import independent_mcp_launcher as launcher
old = "        def observe(req):\n            nonlocal page"
new = old + "\n            Path('transport-entered').write_text('fixture', encoding='ascii')\n            __import__('time').sleep(20)"
# The production worker string is not modified on disk.
import inspect
worker = inspect.getsource(launcher.runner._worker)
assert worker.count(old) == 1
worker = worker.replace(old, new)
marker = 'runpy.run_path(str(runner_path), run_name="__main__")'
assert launcher.RUNNER_ENTRY.count(marker) == 1
launcher.RUNNER_ENTRY = launcher.RUNNER_ENTRY.replace(marker, "exec(" + repr(worker + "\n_worker()") + ")")
real_release = launcher.release_worker
def observe(*args, **kwargs):
    pid = real_release(*args, **kwargs)
    pid_file.write_text(str(pid), encoding="ascii")
    return pid
launcher.release_worker = observe
raise SystemExit(launcher.main())
"""
        async def exercise(work, pid_file):
            args = ["-I", "-B", "-c", fault_driver, str(LAUNCHER.parent),
                    str(pid_file), *command(work)[3:]]
            killed = False
            try:
                async with Client(
                    StdioServerParameters(command=sys.executable, args=args),
                    read_timeout_seconds=15,
                ) as client:
                    self.assertEqual(len((await client.list_tools()).tools), 15)
                    spec, = [t for t in TOOLS if t.name == "branches"]
                    values = {k: v for k, v in FILTERS.items()
                              if k in spec.json_schema()["properties"]}
                    call = asyncio.create_task(client.call_tool("alpha_branches", values))
                    try:
                        until = time.monotonic() + 10
                        while not (work / "transport-entered").is_file():
                            self.assertFalse(call.done(), "fixture did not enter transport")
                            self.assertLess(time.monotonic(), until)
                            await asyncio.sleep(0.02)
                        rows = [json.loads(line) for line in
                                (work / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
                        reserved = [row for row in rows if row["event"] == "reserved"]
                        self.assertEqual(len(reserved), 1)
                        self.assertGreater(reserved[0]["outstanding"], 0)
                        pid = int(pid_file.read_text(encoding="ascii"))
                        os.kill(pid, signal.SIGTERM)
                        killed = True
                        try:
                            result = await asyncio.wait_for(call, timeout=5)
                        except Exception:
                            pass
                        else:
                            self.assertNotEqual((result.structured_content or {}).get("status"), "ok")
                    finally:
                        if not call.done():
                            call.cancel()
            except AssertionError:
                raise
            except Exception:
                if not killed:
                    raise
            self.assertTrue(killed)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            work = root / "in-flight"
            asyncio.run(exercise(work, root / "worker.pid"))
            until = time.monotonic() + 5
            while not (work / "launcher-summary.json").exists() and time.monotonic() < until:
                time.sleep(0.02)
            summary = read_summary(work)
            audit = work / "audit.jsonl"
            before = audit.read_bytes()
            rows = [json.loads(line) for line in before.splitlines()]
            reserved = [r for r in rows if r["event"] == "reserved"]
            closed = [r for r in rows if r["event"] == "closed"]
            self.assertEqual(len(reserved), 1)
            self.assertEqual(len(closed), 1)
            self.assertEqual(closed[0]["unsettled"], 1)
            self.assertEqual(summary["status"], "BLOCKED")
            self.assertEqual(summary["requests"], 1)
            self.assertEqual(summary["decoded_bytes"], 0)
            self.assertGreater(reserved[0]["ceiling"], 0)
            self.assertEqual(summary["outstanding"], reserved[0]["ceiling"])
            self.assertEqual(closed[0]["outstanding"], reserved[0]["ceiling"])
            self.assertFalse(any(r["event"] == "settled" or r.get("redacted") for r in rows))
            retry = subprocess.run([sys.executable, *command(work)],
                                   input=b"", capture_output=True, timeout=15)
            self.assertEqual(retry.returncode, 2)
            self.assertEqual(retry.stdout, b"")
            self.assertEqual(audit.read_bytes(), before)


    def test_approved_entrypoint_end_to_end_with_network_denied(self):
        # Exercise the actual approved entrypoint, containment, Host, Provider,
        # MCP and installed Core together. Replace ONLY the worker's transport
        # in this isolated test driver; never use the real site or DNS.
        fault_driver = r"""
import sys
sys.path.insert(0, sys.argv.pop(1))
import independent_mcp_launcher as launcher
import inspect, textwrap
worker = inspect.getsource(launcher.runner._worker)
guard = 'if mode=="fixture":'
assert worker.count(guard) == 2
worker = worker.replace(guard, 'if mode in ("fixture", "approved"):', 1)
old = '    elif mode!="approved":\n        raise ValueError("mode")'
new = '''elif mode=="approved":
    import httpx
    def approved_fixture(req):
        assert req.method == "POST"
        assert str(req.url) == "https://alpha.example.org/search"
        assert req.headers["Origin"] == "https://alpha.example.org"
        assert req.headers["accept"] == "application/json"
        assert req.headers["X-Requested-With"] == "XMLHttpRequest"
        assert req.headers["Referer"] == "https://alpha.example.org/form"
        assert json.loads(req.content)["province"] == "P"
        assert json.loads(req.content)["city"] == "C"
        return httpx.Response(200, json={"data":{"فهرست":[{"کد":"A17"}]}, "next":None})
    transport = httpx.MockTransport(approved_fixture)
else:
    raise ValueError("mode")'''
assert worker.count(old) == 1
worker = worker.replace(old, textwrap.indent(new, "    "))
marker = 'runpy.run_path(str(runner_path), run_name="__main__")'
assert launcher.RUNNER_ENTRY.count(marker) == 1
launcher.RUNNER_ENTRY = launcher.RUNNER_ENTRY.replace(marker, "exec(" + repr(worker + "\n_worker()") + ")")
raise SystemExit(launcher.main())
"""
        async def exercise(folder, pins, pin, launcher_pin):
            args = ["-I", "-B", "-c", fault_driver, str(LAUNCHER.parent),
                    "--local-approved-read", str(folder),
                    "--approval-sha256", pin, "--launcher-approval-sha256", launcher_pin]
            for key, value in pins.items():
                args.extend(["--" + key, value])
            async with Client(
                StdioServerParameters(command=sys.executable, args=args),
                read_timeout_seconds=15,
            ) as client:
                self.assertEqual(len((await client.list_tools()).tools), 15)
                self.assertEqual((folder / "dispatch.started").read_text(
                    encoding="ascii"), pin)
                denied = await client.call_tool("alpha_contact", {})
                self.assertEqual(denied.structured_content["status"], "blocked")
                spec, = [t for t in TOOLS if t.name == "branches"]
                values = {k: v for k, v in FILTERS.items()
                          if k in spec.json_schema()["properties"]}
                result = (await client.call_tool("alpha_branches", values)).structured_content
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["data"]["items"], [{"code": "A17"}])
                self.assertEqual(len(result["sources"]), 1)
                repeat = await client.call_tool("alpha_branches", values)
                self.assertEqual(repeat.structured_content["status"], "blocked")
                return result

        with tempfile.TemporaryDirectory() as td:
            folder = Path(td).resolve() / "approved-integrated"
            pins, pin, launcher_pin, _ = reviewed_metadata(folder, execution=True)
            result = asyncio.run(exercise(folder, pins, pin, launcher_pin))
            until = time.monotonic() + 5
            while not (folder / "launcher-summary.json").exists() and time.monotonic() < until:
                time.sleep(0.02)
            summary = read_summary(folder)
            self.assertEqual(summary["mode"], "local_approved_read")
            self.assertEqual(summary["status"], "STDIO_CLOSED")
            self.assertEqual(summary["acceptance"], "NOT_EVALUATED")
            self.assertEqual(summary["requests"], 1)
            self.assertEqual(summary["outstanding"], 0)
            rows = [json.loads(line) for line in
                    (folder / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(sum(r["event"] == "reserved" for r in rows), 1)
            receipts = [r for r in rows if r.get("redacted")]
            self.assertEqual(len(receipts), 1)
            self.assertEqual(receipts[0]["request_sha256"],
                             result["sources"][0]["request_sha256"])
            self.assertEqual(receipts[0]["sha256"], result["sources"][0]["sha256"])


    def test_owner_preparation_only_reviews_fresh_inputs_without_dispatch(self):
        from unittest.mock import patch
        from test_read_flow import host
        import owner_branches as owner
        import independent_mcp_launcher as launcher

        with tempfile.TemporaryDirectory() as td:
            folder = Path(td).resolve() / "owner-prepared"
            pins, pin, _, paths = reviewed_metadata(folder)
            profile, plan, policy, approval, extra = paths
            extra.unlink()
            def accept(prompt):
                return prompt.split("Type ", 1)[1].split(" : ", 1)[0]
            def mutate(prompt):
                profile.write_bytes(profile.read_bytes() + b" ")
                return accept(prompt)
            with (
                patch.object(launcher.authority, "Host") as start_host,
                patch.object(launcher.subprocess, "Popen") as start_worker,
                patch.object(launcher, "serve_local") as serve,
                patch.object(launcher.runner, "mark_dispatch") as consume,
                patch("socket.getaddrinfo", side_effect=AssertionError("network forbidden")),
                patch("socket.socket.connect", side_effect=AssertionError("network forbidden")),
            ):
                with self.assertRaises(PermissionError):
                    owner.review_independent(folder, pins, pin, ask=lambda _: "")
                self.assertFalse(extra.exists())
                original = profile.read_bytes()
                with self.assertRaises(ValueError):
                    owner.review_independent(folder, pins, pin, ask=mutate)
                self.assertFalse(extra.exists())
                profile.write_bytes(original)
                result = owner.review_independent(folder, pins, pin, ask=accept)
                self.assertEqual(result["status"], "REVIEWED_LOCAL_INPUTS_ONLY")
                self.assertFalse(result["dispatch_started"])
                self.assertEqual(result["launcher_approval_sha256"], host.digest(extra))
                self.assertEqual(result["bundle"], str(folder))
                self.assertFalse((folder / "dispatch.started").exists())
                with self.assertRaises(ValueError):
                    owner.review_independent(folder, pins, pin, ask=accept)
                start_host.assert_not_called()
                start_worker.assert_not_called()
                serve.assert_not_called()
                consume.assert_not_called()


if __name__ == "__main__":
    unittest.main()
