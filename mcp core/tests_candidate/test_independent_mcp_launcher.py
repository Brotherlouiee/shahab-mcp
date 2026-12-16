"""External SDK client tests for the independent offline Launcher."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from shahab_mcp_core.contracts import TOOLS

from test_read_flow import FILTERS
from test_r01_launcher import artifact

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "scripts" / "independent_mcp_launcher.py"


def command(work, pins=None):
    args = ["-I", "-B", str(LAUNCHER), "--work", str(work)]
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
            import time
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


if __name__ == "__main__":
    unittest.main()
