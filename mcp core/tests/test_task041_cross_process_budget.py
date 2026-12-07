from __future__ import annotations

import multiprocessing
import json
import tempfile
import time
import unittest
import uuid
from pathlib import Path

import httpx

from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient, SourceError


MIB = 1024 * 1024
CHUNK = MIB // 2
CAP = 5 * MIB


class IpcBudgetAuthority:
    """Independent test-host accounting authority accessed through locked IPC state."""

    def __init__(self, ipc_dir):
        self.ipc_dir = Path(ipc_dir)

    def _rpc(self, method, payload):
        request_id = uuid.uuid4().hex
        request_path = self.ipc_dir / f"request-{request_id}.json"
        temporary = request_path.with_suffix(".tmp")
        temporary.write_text(json.dumps({"id": request_id, "method": method, "payload": payload}),
                             encoding="utf-8")
        temporary.replace(request_path)
        response_path = self.ipc_dir / f"response-{request_id}.json"
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if response_path.exists():
                try:
                    response = json.loads(response_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    time.sleep(0.001)
                    continue
                response_path.unlink(missing_ok=True)
                if response.get("error"):
                    raise RuntimeError(response["error"])
                return response.get("value")
            time.sleep(0.002)
        raise TimeoutError(f"budget host did not answer {method}")

    def reserve_dispatch(self, *, bank_id, operation, exact_url, method, request_bytes,
                         max_response_bytes, deadline_seconds):
        return self._rpc("reserve_dispatch", {"bank_id": bank_id, "operation": operation,
            "exact_url": exact_url, "method": method, "request_bytes": request_bytes,
            "max_response_bytes": max_response_bytes, "deadline_seconds": deadline_seconds})

    def record_response_bytes(self, token, count):
        return self._rpc("record_response_bytes", {"token": token, "count": count}) is True

    def settle_dispatch(self, token, *, response_bytes, outcome):
        self._rpc("settle_dispatch", {"token": token, "response_bytes": response_bytes, "outcome": outcome})


def _budget_host_process(ipc_dir: str, state_path: str):
    """Separate host process: owns policy, quota state and IPC request handling."""
    folder = Path(ipc_dir)
    state = {"requests": 0, "bytes": 0, "reserved": 0, "reservations": {}, "settled": []}
    Path(state_path).write_text(json.dumps(state), encoding="utf-8")
    (folder / "host-ready").write_text("ready", encoding="utf-8")
    while not (folder / "host-stop").exists():
        requests = sorted(folder.glob("request-*.json"))
        if not requests:
            time.sleep(0.002)
            continue
        for request_path in requests:
            try:
                request = json.loads(request_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            method, payload = request["method"], request["payload"]
            value = None
            if method == "reserve_dispatch":
                valid_scope = (payload["bank_id"] == "observer_fixture" and
                    payload["operation"] == "read_source" and payload["method"] == "GET" and
                    payload["exact_url"].startswith("https://bank.example.test/") and
                    payload["request_bytes"] == 0 and payload["deadline_seconds"] > 0)
                ceiling = payload["max_response_bytes"]
                if (valid_scope and state["requests"] < 10 and
                        state["bytes"] + state["reserved"] + ceiling <= CAP):
                    token = str(state["requests"] + 1)
                    state["requests"] += 1
                    state["reserved"] += ceiling
                    state["reservations"][token] = {"max": ceiling, "used": 0}
                    value = token
            elif method == "record_response_bytes":
                row = state["reservations"].get(payload["token"])
                count = payload["count"]
                if (row is not None and row["used"] + count <= row["max"] and
                        state["bytes"] + count <= CAP):
                    row["used"] += count
                    state["bytes"] += count
                    value = True
                else:
                    value = False
            elif method == "settle_dispatch":
                row = state["reservations"].pop(payload["token"], None)
                if row is not None:
                    state["reserved"] -= row["max"]
                    state["settled"].append({"token": payload["token"],
                        "bytes": payload["response_bytes"], "outcome": payload["outcome"]})
                value = None
            else:
                request_path.unlink(missing_ok=True)
                continue
            Path(state_path).write_text(json.dumps(state, separators=(",", ":")), encoding="utf-8")
            response_path = folder / f"response-{request['id']}.json"
            response_tmp = response_path.with_suffix(".tmp")
            response_tmp.write_text(json.dumps({"value": value}), encoding="utf-8")
            response_tmp.replace(response_path)
            request_path.unlink(missing_ok=True)


def _independent_worker(root: str, demands: int, ipc_dir: str,
                        observer_path: str, results_path: str, race_barrier: str | None = None):
    """One caller process; all accounting and observation remain in host IPC."""
    authority = IpcBudgetAuthority(ipc_dir)
    root_path = Path(root)
    config = root_path / "config"
    config.mkdir(parents=True, exist_ok=True)
    profile_path = config / "bank_profile.json"
    profile_path.write_text(__import__("json").dumps({
        "schema_version": 1, "bank_id": "observer_fixture", "bank_name": "Observer Fixture",
        "tool_prefix": "observer", "official_domains": ["bank.example.test"],
        "base_url": "https://bank.example.test/", "source_routes": {}, "category_routes": {},
        "selectors": {}, "runtime": {"state_dir": "state", "evidence_dir": "evidence",
                                     "cache_ttl_seconds": 0, "max_redirects": 2,
                                     "timeout_seconds": 10, "max_response_bytes": CHUNK}},
    ), encoding="utf-8")
    profile = load_profile(profile_path)
    if race_barrier:
        barrier = Path(race_barrier)
        (barrier.parent / f"ready-{multiprocessing.current_process().pid}").write_text("ready", encoding="utf-8")
        deadline = time.monotonic() + 10
        while not (barrier.parent / "release").exists() and time.monotonic() < deadline:
            time.sleep(0.005)
        if not (barrier.parent / "release").exists():
            results_path_obj = Path(results_path)
            with results_path_obj.open("a", encoding="utf-8") as out:
                out.write(json.dumps({"pid": multiprocessing.current_process().pid,
                                      "error": "race_barrier_timeout"}) + "\n")
            return

    def respond(request):
        event = {"pid": multiprocessing.current_process().pid,
                 "url": str(request.url), "method": request.method}
        with open(observer_path, "a", encoding="utf-8") as out:
            out.write(json.dumps(event, separators=(",", ":")) + "\n")
        return httpx.Response(200, headers={"content-type": "application/octet-stream"},
                              content=b"x" * CHUNK)

    client = SourceClient(profile, transport=httpx.MockTransport(respond), budget_authority=authority)
    succeeded = 0
    denied = 0
    errors = []
    for index in range(demands):
        try:
            result = client.fetch(f"https://bank.example.test/cross-process/{index}/{multiprocessing.current_process().pid}",
                                  accept="application/octet-stream", max_bytes=CHUNK,
                                  force_refresh=True, ttl_seconds=0)
            if len(result.body) != CHUNK:
                errors.append("wrong_body_size")
                continue
            succeeded += 1
        except SourceError as exc:
            if exc.code == "request_budget_exhausted":
                denied += 1
            else:
                errors.append(exc.code)
    with open(results_path, "a", encoding="utf-8") as out:
        out.write(json.dumps({"pid": multiprocessing.current_process().pid,
                              "succeeded": succeeded, "denied": denied, "errors": errors}) + "\n")
    client.close()


class Task041CrossProcessBudgetTests(unittest.TestCase):
    def test_host_process_budget_survives_clients_and_caller_restart(self):
        ctx = multiprocessing.get_context("spawn")
        with tempfile.TemporaryDirectory() as td:
            state_path = Path(td) / "host-state.json"
            ipc_dir = Path(td) / "ipc"
            ipc_dir.mkdir()
            observer_path = Path(td) / "transport-events.jsonl"
            results_path = Path(td) / "caller-results.jsonl"
            host = ctx.Process(target=_budget_host_process, args=(str(ipc_dir), str(state_path)))
            host.start()
            ready_deadline = time.monotonic() + 10
            while not (ipc_dir / "host-ready").exists() and time.monotonic() < ready_deadline:
                time.sleep(0.01)
            self.assertTrue((ipc_dir / "host-ready").exists(), "independent budget host did not start")
            authority = IpcBudgetAuthority(str(ipc_dir))
            self.assertIsNone(authority.reserve_dispatch(bank_id="wrong_bank", operation="read_source",
                exact_url="https://bank.example.test/not-authorized", method="GET", request_bytes=0,
                max_response_bytes=CHUNK, deadline_seconds=60))
            roots = [Path(td) / f"caller-{i}" for i in range(3)]
            for root in roots:
                root.mkdir()
            # Demand is 3 + 4 + 4. The third caller is restarted after two
            # attempts; its final two calls race for the last host allowance.
            demands = [3, 4, 2]
            processes = []
            for root, demand in zip(roots, demands):
                process = ctx.Process(target=_independent_worker,
                                      args=(str(root), demand, str(ipc_dir), str(observer_path), str(results_path)))
                process.start()
                process.join(30)
                if process.is_alive():
                    process.terminate()
                    process.join(5)
                    self.fail("independent caller process exceeded 30 seconds")
                self.assertEqual(process.exitcode, 0)
                processes.append(process.pid)

            barrier = Path(td) / "race" / "barrier"
            barrier.parent.mkdir()
            contenders = []
            for index in range(2):
                root = Path(td) / f"caller-race-{index}"
                root.mkdir()
                process = ctx.Process(target=_independent_worker,
                    args=(str(root), 1, str(ipc_dir), str(observer_path), str(results_path), str(barrier)))
                process.start()
                contenders.append(process)
            ready_deadline = time.monotonic() + 10
            while len(list(barrier.parent.glob("ready-*"))) < 2 and time.monotonic() < ready_deadline:
                time.sleep(0.01)
            self.assertEqual(len(list(barrier.parent.glob("ready-*"))), 2, "racing callers did not reach barrier")
            (barrier.parent / "release").write_text("go", encoding="utf-8")
            for process in contenders:
                process.join(30)
                if process.is_alive():
                    process.terminate()
                    process.join(5)
                    self.fail("racing caller process exceeded 30 seconds")
                self.assertEqual(process.exitcode, 0)
                processes.append(process.pid)

            (ipc_dir / "host-stop").write_text("stop", encoding="utf-8")
            host.join(10)
            if host.is_alive():
                host.terminate()
                host.join(5)
                self.fail("independent budget host did not stop")
            self.assertEqual(host.exitcode, 0)

            state = json.loads(state_path.read_text(encoding="utf-8"))
            observer = [json.loads(line) for line in observer_path.read_text(encoding="utf-8").splitlines()]
            results = [json.loads(line) for line in results_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(state["requests"], 10)
            self.assertEqual(state["bytes"], CAP)
            self.assertEqual(state["reserved"], 0)
            self.assertEqual(len(state["settled"]), 10)
            self.assertEqual(len(observer), 10)
            self.assertEqual(len({event["pid"] for event in observer}), 4)
            self.assertEqual(len(processes), 5)
            self.assertEqual(sum(row.get("succeeded", 0) for row in results), 10)
            self.assertEqual(sum(row.get("denied", 0) for row in results), 1)
            self.assertFalse([row for row in results if row.get("errors")], results)
            self.assertEqual(len({event["url"] for event in observer}), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
