"""Product host contract over real launcher and worker, synthetic GET only."""
import asyncio
import json
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import authorized_live_read_host as product
from test_mission_public_get import bundle, params


class AuthorizedLiveReadHostTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.scope = product.ReadScope("verified-actor", "retrieval-context")
        self.folder = self.root / "tourism"
        approval = bundle(self.folder, "tourism", "tb", fresh_parent=True)
        self.grant = product.ReviewedGrant(self.scope, "tourism", self.folder, approval)
        self.resolve = AsyncMock(return_value=self.grant)
        self.host = product.AuthorizedLiveReadHost(bank="tourism", resolve_grant=self.resolve)

    def assert_no_dispatch(self):
        self.assertFalse((self.folder / "dispatch.started").exists())
        self.assertFalse((self.folder / "audit.jsonl").exists())
        self.assertFalse(list(self.root.glob("mixed-claimed-*")))
        self.assertFalse(list(self.root.glob(".host-get-*.json")))

    async def test_internal_evidence_no_resolution_or_worker(self):
        async def answer(_):
            return "existing evidence"
        out = await self.host.run(self.scope, "tourism", answer)
        self.assertEqual(out.value, "existing evidence")
        self.assertIsNone(out.accounting)
        self.resolve.assert_not_called()
        self.assert_no_dispatch()

    async def test_independent_approval_and_scope_precede_worker(self):
        async def plan(read):
            return await read("services", {})
        for grant, reason in (
            (None, "independent_approval_required"),
            (replace(self.grant, scope=replace(self.scope, principal="different")), "read_scope_denied"),
            (replace(self.grant, scope=replace(self.scope, context="different")), "read_scope_denied"),
            (replace(self.grant, bank="different"), "read_scope_denied"),
            (replace(self.grant, approval_sha256="0" * 64), "reviewed_read_unavailable"),
        ):
            with self.subTest(reason=reason, grant=grant):
                self.resolve.return_value = grant
                with self.assertRaisesRegex(product.LiveReadBlocked, reason):
                    await self.host.run(self.scope, "tourism", plan)
                self.assert_no_dispatch()

    async def test_invalid_tool_is_not_an_authority_request(self):
        async def plan(read):
            return await read("open_get", {"session_id": "untrusted"})
        with self.assertRaisesRegex(product.LiveReadBlocked, "invalid_read_proposal"):
            await self.host.run(self.scope, "tourism", plan)
        self.resolve.assert_not_called()
        self.assert_no_dispatch()

    async def test_manifest_is_automatic_and_same_session_settles_two_reads(self):
        async def plan(read):
            listing = await read("services", {})
            first = listing["result"]["data"]["items"][0]
            self.assertTrue(listing["result"]["sources"])
            self.assertEqual(listing["technical"], "PENDING_SESSION_CLOSE")
            details = await read("service_details", {"service_id": first["service_id"]})
            self.assertTrue(details["result"]["sources"])
            self.assertIn("tourism", details["result"]["data"]["text"])
            return details

        with patch.object(product.launcher, "get_parameters",
                          side_effect=lambda folder, row: params(folder, row["approval"],
                                                                changed_parent=True)) as workers:
            answer = await self.host.run(self.scope, "tourism", plan)
            self.assertEqual(answer.accounting["technical"], "GET_ACCOUNTING_PASS")
            self.assertEqual(answer.accounting["requests"], 2)
            self.assertEqual(workers.call_count, 1)
            self.assertEqual(self.resolve.await_count, 2)
            self.assertFalse(list(self.root.glob(".host-get-*.json")))
            with self.assertRaisesRegex(product.LiveReadBlocked, "reviewed_read_unavailable"):
                await self.host.run(self.scope, "tourism", plan)
            self.assertEqual(workers.call_count, 1)

    async def test_revocation_before_followup_closes_worker(self):
        async def plan(read):
            await read("services", {})
            self.resolve.return_value = None
            try:
                await read("faq", {})
            except product.LiveReadBlocked:
                # The product callback cannot turn a failed retrieval into a success.
                return "not a verified result"

        with patch.object(product.launcher, "get_parameters",
                          side_effect=lambda folder, row: params(folder, row["approval"])):
            with self.assertRaisesRegex(product.LiveReadBlocked, "retrieval_did_not_complete"):
                await self.host.run(self.scope, "tourism", plan)
        self.assertFalse(list(self.root.glob(".host-get-*.json")))
        self.assertTrue((self.folder / "get-session-summary.json").is_file())
        reservations = (self.folder / "audit.jsonl").read_text(encoding="utf-8")
        self.assertEqual(sum(json.loads(line).get("event") == "reserved"
                             for line in reservations.splitlines()), 1)

    async def test_cancelled_context_closes_worker_and_does_not_reopen(self):
        requested = asyncio.Event()
        async def plan(read):
            await read("services", {})
            requested.set()
            await asyncio.Future()
        with patch.object(product.launcher, "get_parameters",
                          side_effect=lambda folder, row: params(folder, row["approval"])) as workers:
            task = asyncio.create_task(self.host.run(self.scope, "tourism", plan))
            await asyncio.wait_for(requested.wait(), timeout=20)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            with self.assertRaisesRegex(product.LiveReadBlocked, "reviewed_read_unavailable"):
                await self.host.run(self.scope, "tourism", plan)
            self.assertEqual(workers.call_count, 1)
        self.assertFalse(list(self.root.glob(".host-get-*.json")))
        self.assertTrue((self.folder / "get-session-summary.json").is_file())
