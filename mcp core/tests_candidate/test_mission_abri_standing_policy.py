"""ABRI standing policy: real contained GET and catalogue POST, fixture-only HTTP.

Policy V1 remains one-use. V2 is a separately pinned finite approval, not a
permission upgrade or a replay of a failed or consumed launcher bundle.
"""
import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, AsyncMock

import run_abri_tunnel_stdio as tunnel
import authorized_live_read_host as product
import authorized_agent_mcp as abri
from test_mission_offline_development import fixture
from test_mission_public_get import params
from test_mission_catalog_integration import make_bundle
from test_mission_unified import POST_DRIVER, ROOT
from test_r01_launcher import artifact
from mission_catalog import digest

BANKS = {"saman": "saman.example.org", "tourism": "tourism.example.org"}
TUNNEL = "tunnel_" + "1" * 32


def write(path, doc):
    raw = json.dumps(doc, ensure_ascii=False).encode("utf-8")
    path.write_bytes(raw)
    return digest(raw)


def prepare(root, *, version=2, with_post=False):
    expires = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
    rows = {}
    for bank, prefix in (("saman", "sb"), ("tourism", "tourism")):
        data = json.loads(json.dumps(fixture(bank, prefix)).replace(".example.test", ".example.org"))
        profile = data["profile"]
        profile["runtime"].update(cache_ttl_seconds=0, max_redirects=0)
        name = bank + ".json"
        p = write(root / name, profile)
        tools = ["services", "service_details", "faq"]
        rows[bank] = dict(profile=name, profile_sha256=p, tools=tools, requests=4,
                          response_bytes=65536, total_bytes=300000, max_calls=10)
        if version == 2:
            base = profile["base_url"].rstrip("/")
            rows[bank].update(max_sessions=2, seconds=60, domains=profile["official_domains"],
                              seeds=sorted({u for urls in profile["source_routes"].values() for u in urls}),
                              catalog_reads=[dict(url=base+"/loan", parent=base+"/services",
                                                  ref="synthetic-review", max_bytes=65536)])
    doc = dict(version=version, purpose="owner-approved-private-tunnel-public-"+("read" if version == 2 else "get"),
               owner_ref="fixture-reviewed-scope", expires=expires, tunnel_id=TUNNEL,
               artifact=artifact(), banks=rows)
    action = None
    if version == 2:
        budget = dict(sessions=4, requests=16, decoded_bytes=1200000, seconds=240)
        missions = []
        if with_post:
            post = root / "post"
            post.mkdir()
            action = make_bundle(post, "tourism", 1, artifact())
            post_tool = action["tool"].removeprefix("tourism_")
            rows["tourism"]["tools"].append(post_tool)
            post_expiry = (datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat()
            mission = dict(version=1, mission_id="multibank-fixture", expires=post_expiry,
                           artifact=artifact(), actions=[action], budget=dict(
                               actions=1, requests=action["requests"],
                               decoded_bytes=action["decoded_bytes"], seconds=action["seconds"]))
            missions.append(dict(folder="post", sha256=write(post/"mission.json",mission)))
            budget["sessions"] += 1
            for key in ("requests", "decoded_bytes", "seconds"):
                budget[key] += action[key]
        doc.update(budget=budget, post_missions=missions)
    path = root / "standing.json"
    return path, write(path, doc), action


class StandingPolicyTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        b = patch.object(tunnel, "BANKS", BANKS)
        b.start()
        self.addCleanup(b.stop)

    def test_v1_not_implicitly_reusable(self):
        path, pin, _ = prepare(self.root, version=1)
        p = tunnel.StandingScope(path, pin, TUNNEL)
        p.reserve("saman")
        with self.assertRaises(ValueError):
            tunnel.StandingScope(path, pin, TUNNEL).reserve("saman")
        self.assertEqual(len(list(self.root.glob(".abri-read-*.claim"))), 1)

    def test_aggregate_and_catalogue_pin_precede_reservation(self):
        path, _, _ = prepare(self.root)
        doc = json.loads(path.read_bytes())
        doc["budget"]["sessions"] -= 1
        with self.assertRaisesRegex(ValueError, "aggregate"):
            tunnel.StandingScope(path, write(path, doc), TUNNEL)
        doc["budget"]["sessions"] += 1
        doc["banks"]["saman"]["catalog_reads"][0]["url"] = "https://tourism.example.org/loan"
        with self.assertRaises(ValueError):
            tunnel.StandingScope(path, write(path, doc), TUNNEL)
        self.assertFalse(list(self.root.glob(".abri-read-*.claim")))

    def test_v2_bank_list_comes_only_from_owner_pinned_profiles(self):
        path, _, _ = prepare(self.root)
        doc = json.loads(path.read_bytes())
        row = doc["banks"].pop("saman")
        profile = json.loads((self.root/row["profile"]).read_bytes())
        profile = json.loads(json.dumps(profile).replace("saman", "synthetic"))
        row = json.loads(json.dumps(row).replace("saman", "synthetic"))
        row["profile_sha256"] = write(self.root/row["profile"], profile)
        doc["banks"]["synthetic"] = row
        p = tunnel.StandingScope(path, write(path, doc), TUNNEL)
        self.assertEqual(set(p.banks), {"synthetic", "tourism"})
        self.assertTrue(p.available_get_tools("synthetic"))
        row["domains"] = ["other.example.org"]
        with self.assertRaises(ValueError):
            tunnel.StandingScope(path, write(path, doc), TUNNEL)
        self.assertFalse(list(self.root.glob(".abri-read-*.claim")))

    async def test_real_get_chain_two_sessions_and_restart(self):
        path, pin, _ = prepare(self.root)
        p = tunnel.StandingScope(path, pin, TUNNEL)
        host = product.AuthorizedLiveReadHost(bank="saman", resolve_grant=p.resolve, release_grant=p.release)

        async def interact(read):
            first = (await read("services", {}))["result"]["data"]["items"][0]
            r = await read("service_details", {"service_id": first["service_id"]})
            self.assertIn("saman", r["result"]["data"]["text"])

        with patch.object(product.launcher, "get_parameters", side_effect=lambda folder, row:
                          params(folder, row["approval"], changed_parent=True)):
            for _ in range(2):
                out = await host.run(p.scope, "saman", interact)
                self.assertEqual(out.accounting["technical"], "GET_ACCOUNTING_PASS")
                self.assertEqual(out.accounting["requests"], 2)
                self.assertFalse(p.active)
            with self.assertRaisesRegex(product.LiveReadBlocked, "independent_approval_required"):
                await host.run(p.scope, "saman", interact)
        self.assertEqual(len(list(self.root.glob("get-*/dispatch.started"))), 2)
        self.assertEqual(len(list(self.root.glob("get-*/get-session-summary.json"))), 2)
        self.assertEqual(len(list(self.root.glob(".abri-read-*.claim"))), 2)
        restarted = tunnel.StandingScope(path, pin, TUNNEL)
        self.assertIsNone(await restarted.resolve(restarted.scope, "saman", "services"))
        self.assertTrue(restarted.available_get_tools("tourism"))

    async def test_failed_preparation_spends_slot_and_releases_binding(self):
        path, pin, _ = prepare(self.root)
        p = tunnel.StandingScope(path, pin, TUNNEL)
        h = product.AuthorizedLiveReadHost(bank="saman", resolve_grant=p.resolve, release_grant=p.release)
        with patch.object(product, "_prepare", side_effect=ValueError("test")):
            with self.assertRaisesRegex(product.LiveReadBlocked,"reviewed_read_unavailable"):
                await h.run(p.scope, "saman", lambda read: read("services", {}))
        self.assertFalse(p.active)
        self.assertEqual(len(list(self.root.glob(".abri-read-*.claim"))), 1)
        self.assertIsNotNone(await p.resolve(p.scope, "saman", "services"))
        self.assertEqual(len(list(self.root.glob(".abri-read-*.claim"))), 2)

    async def test_post_routes_exact_claim_and_get_settlement(self):
        path, pin, action = prepare(self.root, with_post=True)
        p = tunnel.StandingScope(path, pin, TUNNEL)
        hosts = {b: product.AuthorizedLiveReadHost(bank=b, resolve_grant=p.resolve,
                    release_grant=p.release) for b in BANKS}
        bind = AsyncMock(side_effect=lambda bank: abri.AgentBinding(p.scope,bank))
        bridge = abri._AgentReadBridge(hosts, bind, 60, p)
        name = action["tool"].removeprefix("tourism_")
        self.assertIn(name, p.available_get_tools("tourism"))
        self.assertIsNone(p.select_post("saman", name, action["arguments"]))
        self.assertIsNone(p.select_post("tourism", name, action["arguments"] | {"unapproved":True}))
        self.assertEqual(len(p.post_routes("tourism")), 1)
        self.assertFalse(list(self.root.glob("**/dispatch.started")))
        from mcp.client.stdio import StdioServerParameters
        original = StdioServerParameters
        def post_parameters(**kwargs):
            a = kwargs["args"]
            if a[:3] != ["-I","-B",str(product.launcher.launcher.HERE)]:
                raise AssertionError("unexpected launcher")
            kwargs["args"] = ["-I","-B","-c",POST_DRIVER,str(ROOT/"scripts"),*a[3:]]
            return original(**kwargs)
        try:
            with patch.object(product.launcher, "get_parameters", side_effect=lambda folder, row:
                              params(folder, row["approval"], changed_parent=True)), \
                 patch("mcp.client.stdio.StdioServerParameters", side_effect=post_parameters):
                await bridge.read("tourism", "services", {})
                post = await bridge.read("tourism", name, action["arguments"], "POST")
                self.assertEqual(post["previous_get_accounting"]["technical"], "GET_ACCOUNTING_PASS")
                self.assertEqual(post["result"]["data"]["items"], [{"code":"SYNTHETIC"}])
                self.assertEqual(post["technical"]["status"], "LOCAL_TECHNICAL_CHECKS_PASS")
                self.assertIsNone(bridge.lease)
                self.assertFalse(p.post_routes("tourism"))
                with self.assertRaisesRegex(product.LiveReadBlocked,"independent_approval_required"):
                    await bridge.read("tourism", name, action["arguments"], "POST")
        finally:
            await bridge.shutdown()
        self.assertEqual(len(list((self.root/"post").glob("claimed-*"))), 1)
        self.assertEqual(len(list((self.root/"post").glob("*/dispatch.started"))), 1)
