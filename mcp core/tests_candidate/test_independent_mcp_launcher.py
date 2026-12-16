"""External SDK client tests for the independent offline Launcher."""
import asyncio
import json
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


if __name__ == "__main__":
    unittest.main()
