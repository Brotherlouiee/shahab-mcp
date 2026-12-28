"""G49 Launcher protocol concurrency diagnostics (no bank traffic)."""
import asyncio
import unittest
from mcp import Client
from mcp.client._memory import InMemoryTransport
from unified_local_runtime import build_server


class BackendBoundary:
    concurrent_sessions = True

    def __init__(self):
        self.entered = asyncio.Event()
        self.release = asyncio.Event()
        self.closed = []
        self.shutdown_calls = 0

    def inventory(self):
        return {"active_get_sessions": [{"session_id": "a", "bank_id": "alpha"}, {"session_id": "b", "bank_id": "beta"}]}

    async def start(self, handle, bank):
        return {"session_id": handle, "bank_id": bank}

    async def call_get(self, handle, bank, tool, args):
        if handle == "a":
            self.entered.set()
            await self.release.wait()
        return {"session_id": handle, "bank_id": bank, "tool": tool}

    async def close(self, handle=None, bank=None):
        self.closed.append((handle, bank))
        return {"session_id": handle, "bank_id": bank}

    async def call_post(self, bank, tool, args, handle=None):
        return {"session_id": handle, "bank_id": bank, "tool": tool}

    async def shutdown(self):
        self.shutdown_calls += 1


class LauncherRouting(unittest.IsolatedAsyncioTestCase):
    async def test_delayed_bank_does_not_block_independent_bank_or_discovery(self):
        runtime = BackendBoundary()
        async with Client(InMemoryTransport(build_server(runtime))) as client:
            async def call(name, args=None):
                result = await client.call_tool(name, args or {})
                self.assertFalse(result.is_error)
                return result.structured_content

            slow = asyncio.create_task(call("call_get", {"session_id": "a", "bank_id": "alpha", "tool": "a_index", "arguments": {}}))
            try:
                await asyncio.wait_for(runtime.entered.wait(), 2)
                fast = await asyncio.wait_for(call("call_get", {"session_id": "b", "bank_id": "beta", "tool": "b_index", "arguments": {}}), 2)
                self.assertEqual(fast["data"]["session_id"], "b")
                self.assertFalse(slow.done())
                inventory = await asyncio.wait_for(call("list_routes"), 2)
                self.assertEqual(len(inventory["data"]["active_get_sessions"]), 2)
                partial = await call("close_get", {"session_id": "b"})
                self.assertEqual(partial["status"], "blocked")
                self.assertEqual(runtime.closed, [])
                closed = await asyncio.wait_for(call("close_get", {"session_id": "b", "bank_id": "beta"}), 2)
                self.assertEqual(closed["data"]["bank_id"], "beta")
                self.assertEqual(runtime.closed, [("b", "beta")])
                post = await call("call_post", {"session_id": "b", "bank_id": "beta", "tool": "branches", "arguments": {}})
                self.assertEqual(post["data"]["session_id"], "b")
            finally:
                runtime.release.set()
                first = await slow
            self.assertEqual(first["data"]["session_id"], "a")
        self.assertEqual(runtime.shutdown_calls, 1)


    async def test_one_carrier_request_dispatches_independent_operations_and_preserves_failure(self):
        runtime = BackendBoundary()
        fast_done = asyncio.Event()
        original_get = runtime.call_get

        async def observed_get(handle, bank, tool, args):
            value = await original_get(handle, bank, tool, args)
            if handle == "b":
                fast_done.set()
            return value

        async def failed_post(bank, tool, args, handle=None):
            raise ValueError("controlled failure in one bank")

        runtime.call_get, runtime.call_post = observed_get, failed_post
        async with Client(InMemoryTransport(build_server(runtime))) as client:
            operations = [
                {"session_id": "a", "bank_id": "alpha", "mode": "get", "tool": "a_index", "arguments": {}},
                {"session_id": "b", "bank_id": "beta", "mode": "get", "tool": "b_index", "arguments": {}},
                {"session_id": "c", "bank_id": "gamma", "mode": "post", "tool": "branches", "arguments": {"city": 4}},
            ]
            carrier = asyncio.create_task(client.call_tool("call_parallel", {"operations": operations}))
            try:
                await asyncio.wait_for(runtime.entered.wait(), 2)
                await asyncio.wait_for(fast_done.wait(), 2)
                self.assertFalse(carrier.done())
            finally:
                runtime.release.set()
                response = await carrier
            self.assertFalse(response.is_error)
            rows = response.structured_content["data"]["results"]
            self.assertEqual([(r["session_id"], r["bank_id"], r["status"]) for r in rows], [("a", "alpha", "ok"), ("b", "beta", "ok"), ("c", "gamma", "blocked")])
            self.assertEqual(rows[1]["data"]["session_id"], "b")
            self.assertEqual(rows[2]["data"]["reason"], "scope_or_execution_denied")


if __name__ == "__main__":
    unittest.main()
