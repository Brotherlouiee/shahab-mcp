"""Outer real SDK -> authorized host -> existing inner SDK/worker, offline."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests_candidate")]

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from authorized_agent_mcp import AgentBinding, _AgentReadBridge, build_authorized_agent_server
from authorized_live_read_host import LiveReadBlocked
from authorized_live_read_host import AuthorizedLiveReadHost, ReadScope, ReviewedGrant
from test_mission_public_get import bundle, params
import unified_local_runtime as launcher


def fixture_server(root: Path, approval: str, mode: str) -> None:
    scope = ReadScope("fixture-principal", "isolated-retrieval")
    reviewed = ReviewedGrant(scope, "tourism", root / "tourism", approval)

    async def resolve_binding():
        if mode == "no-binding":
            return None
        if (root / "other-context").exists():
            return AgentBinding(ReadScope("fixture-principal", "other-context"), "tourism")
        return AgentBinding(scope, "tourism")

    async def resolve_grant(caller, bank, _tool):
        if mode == "no-grant" or caller != scope or bank != "tourism":
            return None
        return reviewed

    host = AuthorizedLiveReadHost(bank="tourism", resolve_grant=resolve_grant)
    with patch.object(launcher, "get_parameters", side_effect=lambda folder, row:
                      params(folder, row["approval"], changed_parent=True)):
        build_authorized_agent_server(host, resolve_binding=resolve_binding).run(transport="stdio")


class AuthorizedAgentMCPTests(unittest.TestCase):
    def exercise(self, test, mode="approved"):
        async def run(root):
            approval = bundle(root / "tourism", "tourism", "tb", fresh_parent=True)
            server = StdioServerParameters(command=sys.executable, args=[
                "-I", "-B", str(Path(__file__).resolve()), "--fixture", str(root), approval, mode,
            ], cwd=str(ROOT))
            async with Client(server, read_timeout_seconds=25) as client:
                self.assertEqual({t.name for t in (await client.list_tools()).tools},
                                 {"list_public_read_tools", "read_public_bank", "close_public_read"})

                async def call(name, status="ok", **arguments):
                    result = await client.call_tool(name, arguments)
                    self.assertFalse(result.is_error)
                    self.assertEqual(result.structured_content["status"], status)
                    return result.structured_content["data"]

                await test(root, call)
        with tempfile.TemporaryDirectory() as work:
            asyncio.run(run(Path(work).resolve()))

    def assert_no_dispatch(self, root):
        self.assertFalse((root / "tourism" / "dispatch.started").exists())
        self.assertFalse(list(root.glob("mixed-claimed-*")))
        self.assertFalse(list(root.glob(".host-get-*.json")))

    def test_actual_sdk_derives_session_for_two_agent_selected_reads(self):
        async def test(root, call):
            schema = await call("list_public_read_tools", bank="tourism")
            self.assertEqual(len(schema["tools"]), 15)
            self.assertTrue(schema["routing_only"])
            self.assert_no_dispatch(root)
            first = await call("read_public_bank", bank="tourism", tool="services", arguments={})
            self.assertEqual(first["technical"], "PENDING_SESSION_CLOSE")
            self.assertTrue(first["result"]["sources"])
            first_id = first["result"]["data"]["items"][0]["service_id"]

            changed = root / "other-context"
            changed.touch()
            try:
                for name, args in (
                    ("read_public_bank", dict(tool="service_details", arguments={"service_id": first_id})),
                    ("close_public_read", {}),
                ):
                    blocked = await call(name, "blocked", bank="tourism", **args)
                    self.assertEqual(blocked["reason"], "agent_binding_mismatch")
            finally:
                changed.unlink()

            detail = await call("read_public_bank", bank="tourism", tool="service_details",
                                arguments={"service_id": first_id})
            self.assertEqual(detail["session_id"], first["session_id"])
            self.assertTrue(detail["result"]["sources"])
            self.assertIn("tourism", detail["result"]["data"]["text"])
            receipt = await call("close_public_read", bank="tourism")
            self.assertEqual(receipt["technical"], "GET_ACCOUNTING_PASS")
            self.assertEqual(receipt["requests"], 2)
            self.assertFalse(list(root.glob(".host-get-*.json")))
            await call("read_public_bank", "blocked", bank="tourism", tool="services", arguments={})
            audit = (root / "tourism" / "audit.jsonl").read_text(encoding="utf-8")
            self.assertEqual(sum(json.loads(line).get("event") == "reserved"
                                 for line in audit.splitlines()), 2)
        self.exercise(test)

    def test_actual_sdk_no_grant_means_no_dispatch(self):
        async def test(root, call):
            await call("list_public_read_tools", bank="tourism")
            blocked = await call("read_public_bank", "blocked", bank="tourism",
                                 tool="services", arguments={})
            self.assertEqual(blocked["reason"], "independent_approval_required")
            self.assert_no_dispatch(root)
        self.exercise(test, "no-grant")

    def test_actual_sdk_unauthenticated_binding_never_opens(self):
        async def test(root, call):
            blocked = await call("read_public_bank", "blocked", bank="tourism",
                                 tool="services", arguments={})
            self.assertEqual(blocked["reason"], "agent_binding_required")
            self.assert_no_dispatch(root)
        self.exercise(test, "no-binding")


class AgentMethodSelectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_get_and_exact_reviewed_post_can_share_tool_name(self):
        scope = ReadScope("fixture-principal", "isolated-retrieval")
        posted = []

        class Routes:
            def available_get_tools(self, bank):
                return ("branches",)

            def select_post(self, bank, tool, arguments):
                if bank == "tourism" and tool == "branches" and arguments == {"city": "Tehran"}:
                    return ("catalog", "tourism_branches")
                return None

            async def dispatch_post(self, bank, selected, arguments):
                posted.append((bank, selected, arguments))
                return {"method": "POST", "items": ["post-result"]}

        class Host:
            async def run(self, read_scope, bank, interact):
                async def read(tool, arguments):
                    return {"method": "GET", "items": ["get-result"]}
                await interact(read)
                return type("Receipt", (), {"accounting": {"status": "GET_ACCOUNTING_PASS"}})()

        async def resolve(bank):
            return AgentBinding(scope, bank)

        bridge = _AgentReadBridge(Host(), resolve, 60, Routes())
        arguments = {"city": "Tehran"}
        post = await bridge.read("tourism", "branches", arguments, "POST")
        self.assertEqual(post["method"], "POST")
        self.assertEqual(len(posted), 1)
        with self.assertRaises(LiveReadBlocked):
            await bridge.read("tourism", "branches", {"city": "Qazvin"}, "POST")
        get = await bridge.read("tourism", "branches", arguments, "GET")
        self.assertEqual(get["method"], "GET")
        self.assertEqual(await bridge.close("tourism"), {"status": "GET_ACCOUNTING_PASS"})


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--fixture":
        fixture_server(Path(sys.argv[2]), sys.argv[3], sys.argv[4])
    else:
        unittest.main()
