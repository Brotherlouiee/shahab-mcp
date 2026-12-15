from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from shahab_mcp_core.source import SourceClient


CORE_ROOT = Path(__file__).resolve().parents[1]
expected_version = "0.2.6"
# Test-only opt-in for the same replay scenarios under the isolated candidate gate.
if os.environ.get("SHAHAB_TEST_POST_WHEEL") == "0.2.7.dev5":
    from scripts.post_candidate import MANIFEST, WHEEL, VERSION
    assert hashlib.sha256(WHEEL.read_bytes()).hexdigest() == json.loads(MANIFEST.read_bytes())["wheel"]["sha256"]
    expected_version = VERSION
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "task041" / "real"
HOST_SCRIPT = r'''import json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from importlib.metadata import version
from shahab_mcp_core.authorization import ReadAuthorization, ReadAuthorizationProvider
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.server import run_stdio

class TestHostAuthorization(ReadAuthorizationProvider):
    def __init__(self, path):
        self.allow=json.loads(path.read_text(encoding="utf-8"))
    def authorize_read(self, *, bank_id, session_id, operation, exact_url, reference):
        if (bank_id != self.allow["bank_id"] or operation != "read_selected_destination"
                or exact_url != self.allow["exact_url"]
                or reference.get("parent_source_sha256") != self.allow["parent_sha256"]):
            return None
        return ReadAuthorization(bank_id=bank_id, session_id=session_id, operation=operation,
            exact_url=exact_url, method="GET", authorization_ref="TEST_AUTHORIZATION",
            expires_at_utc=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat(), max_bytes=2000000)
    def reserve_dispatch(self, **kwargs):
        return {"reserved": True}
    def record_response_bytes(self, reservation, count):
        return reservation.get("reserved") is True
    def settle_dispatch(self, reservation, *, response_bytes, outcome):
        return None
    def authorize_replay(self, *, bank_id, session_id, operation, method, request_sha256, artifact):
        return (bank_id == self.allow["bank_id"] and operation in {"read_source", "read_selected_destination"}
                and method == "GET" and len(request_sha256) == 64 and len(artifact.get("sha256", "")) == 64)

if version("shahab-mcp-core") != sys.argv[2]:
    raise RuntimeError("candidate_wheel_version_mismatch")
root=Path(sys.argv[1])
profile=load_profile(root/"config"/"bank_profile.json")
run_stdio(profile, authorization_provider=TestHostAuthorization(root/"config"/"test_authorization.json"))
'''


def write_replay(replay: Path, slug: str, url: str, body: bytes, *, observed_at: str):
    digest = hashlib.sha256(body).hexdigest()
    (replay / f"{slug}.body").write_bytes(body)
    (replay / f"{slug}.json").write_text(json.dumps({
        "requested_url": url, "url": url, "status_code": 200,
        "content_type": "text/html", "response_bytes": len(body),
        "sha256": digest, "observed_at": observed_at,
    }, ensure_ascii=False), encoding="utf-8")
    return digest


class Task041SelectedDestinationStdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_capture_discovery_and_explicit_read_for_each_bank_over_stdio(self):
        banks = [
            {
                "id": "saman", "prefix": "sb", "domain": "www.sb24.com",
                "fixture_dir": "saman",
                "seed_url": "https://www.sb24.com/e-services/e-banking",
                "target_url": "https://www.sb24.com/e-services/e-banking/telephone-bank",
                "destination_fixture": "destination.body", "destination_synthetic": False,
                "expected_text": "تلفن بانک", "seed_time": "2026-12-07T10:15:25.608349+00:00",
                "destination_time": "2026-12-07T10:15:31.216861+00:00",
            },
            {
                "id": "tourism_0_2_8", "prefix": "tb", "domain": "www.tourismbank.ir",
                "fixture_dir": "tourism",
                "seed_url": "https://www.tourismbank.ir/",
                "target_url": "https://www.tourismbank.ir/fa/weblink/42898-همراه-بانک.html",
                "destination_fixture": None, "destination_synthetic": True,
                "expected_text": "OFFLINE SYNTHETIC DESTINATION BODY",
                "seed_time": "2026-12-07T10:15:38.241475+00:00",
                "destination_time": "2026-12-07T10:15:39+00:00",
            },
        ]
        for bank in banks:
            with self.subTest(bank=bank["id"]), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                config = root / "config"
                replay = root / "replay"
                config.mkdir(); replay.mkdir()
                seed_body = (FIXTURE_ROOT / bank["fixture_dir"] / "seed.body").read_bytes()
                seed_hash = write_replay(replay, "seed", bank["seed_url"], seed_body,
                                         observed_at=bank["seed_time"])
                if bank["destination_fixture"]:
                    destination_body = (FIXTURE_ROOT / bank["fixture_dir"] / bank["destination_fixture"]).read_bytes()
                else:
                    destination_body = ("<!doctype html><html><main><h1>OFFLINE SYNTHETIC DESTINATION BODY</h1>"
                                        "<p>This body is synthetic and is not a bank capture.</p></main></html>").encode()
                destination_hash = write_replay(replay, "destination", bank["target_url"], destination_body,
                                                observed_at=bank["destination_time"])
                profile = {
                    "schema_version": 1, "bank_id": bank["id"], "bank_name": bank["id"],
                    "tool_prefix": bank["prefix"], "official_domains": [bank["domain"]],
                    "base_url": f"https://{bank['domain']}/",
                    "source_routes": {"digital_systems": [bank["seed_url"]]},
                    "category_routes": {}, "selectors": {},
                    "runtime": {"state_dir": "state", "evidence_dir": "evidence",
                                "replay_directory": "replay", "cache_ttl_seconds": 0},
                }
                (config / "bank_profile.json").write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
                (config / "test_authorization.json").write_text(json.dumps({
                    "bank_id": bank["id"], "exact_url": SourceClient.canonical_url(bank["target_url"]), "parent_sha256": seed_hash,
                }, ensure_ascii=False), encoding="utf-8")
                env = {key: value for key, value in os.environ.items()
                       if key not in {"PYTHONPATH", "PYTHONHOME", "SHAHAB_BANK_PROFILE"}}
                params = StdioServerParameters(command=sys.executable,
                    args=["-I", "-c", HOST_SCRIPT, str(root), expected_version], cwd=str(root), env=env)
                async with Client(params, read_timeout_seconds=30) as client:
                    tools = (await client.list_tools()).tools
                    names = {tool.name for tool in tools}
                    self.assertEqual(len(tools), 15)
                    self.assertIn(f"{bank['prefix']}_digital_systems", names)
                    self.assertIn(f"{bank['prefix']}_read_page", names)
                    schemas = {tool.name: tool.input_schema for tool in tools}
                    read_schema = schemas[f"{bank['prefix']}_read_page"]
                    self.assertIn("reference_id", read_schema["properties"])
                    self.assertNotIn("reference_id", read_schema.get("required", []))
                    discovery_result = await client.call_tool(f"{bank['prefix']}_digital_systems", {})
                    self.assertFalse(discovery_result.is_error, str(discovery_result.content))
                    discovery = discovery_result.structured_content
                    self.assertEqual(discovery["sources"][0]["sha256"], seed_hash)
                    self.assertEqual(discovery["sources"][0]["requested_url"], bank["seed_url"])
                    ref = next(row for row in discovery["data"]["external_references"]
                               if row.get("url") == bank["target_url"])
                    self.assertEqual(ref["source_sha256"], seed_hash)
                    self.assertFalse(ref["destination_fetched"])
                    self.assertTrue(ref.get("reference_id"))
                    read_result = await client.call_tool(f"{bank['prefix']}_read_page", {
                        "reference_id": ref["reference_id"], "max_chars": 2000,
                    })
                    self.assertFalse(read_result.is_error, str(read_result.content))
                    read = read_result.structured_content
                    self.assertEqual(read["status"], "ok")
                    self.assertIn(bank["expected_text"], read["data"]["text"])
                    self.assertEqual(read["sources"][0]["sha256"], destination_hash)
                    self.assertEqual(read["sources"][0]["requested_url"], SourceClient.canonical_url(bank["target_url"]))
                    self.assertEqual(read["data"]["observed_reference"]["parent_source_sha256"], seed_hash)
                    self.assertTrue(read["data"]["authorization"]["ref"])
                    if bank["destination_synthetic"]:
                        self.assertIn("synthetic", read["data"]["text"].lower())
                    calls = [
                        ("sitemap", {}), ("categories", {}), ("list_pages", {"category_id": "missing"}),
                        ("read_page", {"page_id": "missing"}), ("services", {}),
                        ("service_details", {"service_id": "missing"}), ("search", {"query": "بانک"}),
                        ("documents", {}), ("read_document", {"document_id": "missing"}),
                        ("contact", {}), ("branches", {}), ("news", {}), ("rss", {}), ("faq", {}),
                    ]
                    for name, args in calls:
                        result = await client.call_tool(f"{bank['prefix']}_{name}", args)
                        self.assertFalse(result.is_error, f"{name}: {result.content}")
                        self.assertTrue(result.structured_content)
                    self.assertEqual(len(calls) + 2, 16)  # 15 unique tools plus the second read_page mode


if __name__ == "__main__":
    unittest.main(verbosity=2)
