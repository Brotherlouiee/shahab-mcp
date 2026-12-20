"""Actual MCP HTTP entry point with a synthetic OAuth authority; no bank calls."""

import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from authorized_agent_mcp import build_abri_transport_probe
from run_abri_discovery import ABRITokenVerifier, DiscoveryConfig, SCOPE, discovery_server

CONFIG = DiscoveryConfig(
    "https://issuer.example", "https://resource.example/mcp",
    "https://issuer.example/introspect", "resource", "fixture-secret", "operator", "client",
)
VALID = {
    "active": True, "iss": CONFIG.issuer, "sub": CONFIG.expected_subject,
    "client_id": CONFIG.expected_client, "aud": [CONFIG.resource], "scope": SCOPE,
}


class ABRIDiscoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_transport_mode_only_exposes_static_marker(self):
        app = build_abri_transport_probe().streamable_http_app(
            stateless_http=True, json_response=True,
        )
        headers = {"Accept":"application/json, text/event-stream", "MCP-Protocol-Version":"2025-11-25"}
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1:18083",
        ) as client:
            async def rpc(method, params=None):
                r = await client.post("/mcp", headers=headers, json={
                    "jsonrpc":"2.0", "id":1, "method":method, "params":params or {},
                })
                return r.json()
            listed = await rpc("tools/list")
            self.assertEqual([x["name"] for x in listed["result"]["tools"]], ["abri_connection_status"])
            status = await rpc("tools/call", {"name":"abri_connection_status","arguments":{}})
            self.assertEqual(status["result"]["structuredContent"], {
                "service":"ABRI", "mode":"TRANSPORT_PROBE",
                "bank_dispatch_enabled":False, "caller_verified":False,
            })
            blocked = await rpc("tools/call", {"name":"read_public_bank","arguments":{}})
            self.assertTrue("error" in blocked or blocked["result"].get("isError"))

    async def test_real_mcp_http_catalog_and_identity_gate(self):
        requests = []
        def issuer(request):
            requests.append(request)
            valid = request.content == b"token=allowed&token_type_hint=access_token"
            return httpx.Response(200, json=dict(VALID, active=valid, exp=int(time.time()) + 600))

        app = discovery_server(config=CONFIG, transport=httpx.MockTransport(issuer)).streamable_http_app(
            stateless_http=True, json_response=True,
        )
        common = {"Accept":"application/json, text/event-stream", "MCP-Protocol-Version":"2025-11-25"}
        good = dict(common, Authorization="Bearer allowed")
        def rpc(method, params=None):
            return {"jsonrpc":"2.0", "id":1, "method":method, "params":params or {}}

        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1:18083",
        ) as client:
            metadata = await client.get("/.well-known/oauth-protected-resource/mcp")
            self.assertEqual(metadata.status_code, 200)
            self.assertEqual(metadata.json()["resource"], CONFIG.resource)
            self.assertEqual(metadata.json()["authorization_servers"], [CONFIG.issuer])
            self.assertEqual((await client.post("/mcp", headers=common, json=rpc("tools/list"))).status_code, 401)
            self.assertEqual(len(requests), 0)
            self.assertEqual((await client.post(
                "/mcp", headers=dict(common, Authorization="Bearer refused"), json=rpc("tools/list")
            )).status_code, 401)
            init = await client.post("/mcp", headers=good, json=rpc("initialize", {
                "protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"fixture","version":"1"},
            }))
            self.assertEqual(init.json()["result"]["serverInfo"]["name"], "Shahab authorized public bank read")
            tools = await client.post("/mcp", headers=good, json=rpc("tools/list"))
            self.assertEqual([x["name"] for x in tools.json()["result"]["tools"]], ["list_public_read_tools"])
            listed = await client.post("/mcp", headers=good, json=rpc("tools/call", {
                "name":"list_public_read_tools","arguments":{"bank":"tourism"},
            }))
            result = listed.json()["result"]["structuredContent"]
            self.assertEqual(result["status"],"ok")
            self.assertTrue(result["data"]["routing_only"])
            self.assertEqual(len(result["data"]["tools"]), 15)

        self.assertEqual(len(requests), 4)
        self.assertTrue(all(str(r.url) == CONFIG.introspection_url for r in requests))

    async def test_strict_verifier(self):
        expires = int(time.time()) + 300
        for changes in (
            {"active":1}, {"iss":"https://other.example"}, {"sub":"other"}, {"client_id":"other"},
            {"aud":["https://other.example/mcp"]}, {"exp":0}, {"exp":True}, {"scope":"bank:write"},
        ):
            with self.subTest(changes=changes):
                verifier = ABRITokenVerifier(CONFIG, httpx.MockTransport(
                    lambda r: httpx.Response(200, json=dict(dict(VALID, exp=expires), **changes))
                ))
                self.assertIsNone(await verifier.verify_token("test"))
        for response in (
            httpx.Response(302, headers={"Location":"https://other.example"}),
            httpx.Response(200, content=b"x" * 32769), httpx.Response(200, json=[]),
            httpx.Response(503),
        ):
            self.assertIsNone(await ABRITokenVerifier(
                CONFIG, httpx.MockTransport(lambda r: response)
            ).verify_token("test"))

    def test_missing_config_fails_closed(self):
        with patch.dict("os.environ", {}, clear=True), self.assertRaises(KeyError):
            DiscoveryConfig.from_env()
        with self.assertRaises(ValueError):
            DiscoveryConfig("http://issuer.example", CONFIG.resource, CONFIG.introspection_url,
                            "resource", "fixture-secret", "operator", "client")
