from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SDK_V2_AVAILABLE = importlib.util.find_spec("mcp.server.mcpserver") is not None


@unittest.skipUnless(SDK_V2_AVAILABLE, "locked MCP SDK 2.3.0 MCPServer module unavailable in this interpreter")
class StdioEvidenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_stdio_returns_evidence_and_blocks_unapproved_url(self):
        from mcp import Client
        from mcp.client.stdio import StdioServerParameters

        url = "https://bank.example.test/digital"
        body = ('<main><h1>Digital services</h1><p>banking services</p>'
                '<a href="https://bank.example.test/mobile">Mobile banking</a>'
                '<a href="https://bank.example.test/next">next page</a></main>').encode()
        digest = hashlib.sha256(body).hexdigest()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            replay = root / "replay"
            replay.mkdir()
            (replay / "digital.body").write_bytes(body)
            (replay / "digital.json").write_text(json.dumps({
                "requested_url": url, "url": url, "status_code": 200,
                "content_type": "text/html", "response_bytes": len(body),
                "sha256": digest, "observed_at": "2026-12-07T08:00:00+00:00",
            }), encoding="utf-8")
            config = {
                "schema_version": 1, "bank_id": "tourism", "bank_name": "Tourism",
                "tool_prefix": "tb", "official_domains": ["bank.example.test"],
                "base_url": "https://bank.example.test/",
                "source_routes": {"digital_systems": [url]}, "category_routes": {}, "selectors": {},
                "runtime": {"state_dir": "state", "evidence_dir": "evidence",
                            "replay_directory": "replay", "max_redirects": 0},
            }
            profile_path = root / "config" / "bank_profile.json"
            profile_path.parent.mkdir()
            profile_path.write_text(json.dumps(config), encoding="utf-8")
            authorization = [{"bank_id": "tourism", "exact_url": url, "method": "GET",
                              "max_http_requests": 2, "max_bytes": 4096,
                              "authorized_at_utc": "2026-12-07T08:00:00+00:00",
                              "authorization_ref": "test-fixture-approval"}]
            auth_path = root / "authorization.json"
            auth_path.write_text(json.dumps(authorization), encoding="utf-8")
            module_paths = [str(ROOT / "mcp core" / "src"),
                            str(Path(__file__).resolve().parents[1] / "src")]
            params = StdioServerParameters(
                command=sys.executable,
                args=["-m", "task04_digital_systems.stdio_server", "--profile", str(profile_path),
                      "--authorization-file", str(auth_path)],
                cwd=ROOT, env={"PYTHONPATH": ":".join(module_paths)},
            )
            async with Client(params, read_timeout_seconds=20) as client:
                tools = await client.list_tools()
                self.assertEqual([x.name for x in tools.tools], ["tb_digital_systems_discover"])
                accepted = (await client.call_tool("tb_digital_systems_discover", {"source_url": url})).structured_content
                self.assertEqual(accepted["status"], "ok")
                self.assertEqual(accepted["freshness"], "offline")
                self.assertEqual(accepted["coverage"]["destination_fetches"], 0)
                self.assertTrue(accepted["sources"][0]["sha256"])
                self.assertIn("Digital services", accepted["data"]["content"]["text"])
                self.assertEqual(len(accepted["data"]["references"]), 2)
                denied = (await client.call_tool("tb_digital_systems_discover",
                                                 {"source_url": "https://bank.example.test/next"})).structured_content
                self.assertEqual(denied["status"], "blocked")
                self.assertEqual(denied["warnings"], ["mission_authorization_missing"])


if __name__ == "__main__":
    unittest.main()
