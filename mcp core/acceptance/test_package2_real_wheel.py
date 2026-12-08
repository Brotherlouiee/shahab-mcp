"""Installed-candidate STDIO contract checks used by package 2 CI only.

All calls are invalid according to the advertised input schema. The server's
HTTP client is replaced in the child process by an independent MockTransport
observer; a rejected tool call must create no dispatch event.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


EXPECTED_VERSION = "0.2.5.dev13"
EXPECTED_WHEEL_SHA256 = "c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9"
EXPECTED_TOOLS = {
    "sitemap", "categories", "services", "list_pages", "read_page",
    "service_details", "search", "documents", "read_document",
    "digital_systems", "contact", "branches", "news", "rss", "faq",
}


def _wrong_value(schema: dict) -> list[object]:
    choices: list[object] = []
    enum = schema.get("enum")
    if isinstance(enum, list):
        choices.append("__package2_invalid_enum_value__")
    declared = schema.get("type")
    if isinstance(declared, list):
        allowed = set(declared)
    elif isinstance(declared, str):
        allowed = {declared}
    else:
        allowed = set()
    by_type = {
        "string": 17,
        "integer": "not-an-integer",
        "number": "not-a-number",
        "boolean": "not-a-boolean",
        "array": {"not": "an-array"},
        "object": ["not", "an-object"],
        "null": "not-null",
    }
    choices.extend(v for kind, v in by_type.items() if kind not in allowed)
    choices.extend([None, [], {}, 0, "__package2_invalid__"])
    return choices


def invalid_arguments(schema: dict) -> dict:
    """Return a dict that fails the exact schema, or fail the test explicitly."""
    validator = Draft202012Validator(schema)
    candidates: list[dict] = []
    if schema.get("type") == "object":
        if schema.get("required"):
            candidates.append({})
        if schema.get("additionalProperties") is False:
            candidates.append({"__package2_unexpected_property__": True})
        for name, property_schema in (schema.get("properties") or {}).items():
            for wrong in _wrong_value(property_schema if isinstance(property_schema, dict) else {}):
                candidates.append({name: wrong})
    candidates.extend([{}, {"__package2_unexpected_property__": True}])
    for candidate in candidates:
        if list(validator.iter_errors(candidate)):
            return candidate
    raise AssertionError("tools_list_schema_has_no_synthesizable_invalid_object")


_SERVER = r'''import json, sys
from pathlib import Path
import httpx
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.server import run_stdio
from shahab_mcp_core.source import SourceClient
observer = Path(sys.argv[2])
def guarded_http(self):
    if self._client is None:
        def record(request):
            row = {"method": request.method, "url": str(request.url), "body_bytes": len(request.content)}
            with observer.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(row, separators=(",", ":")) + "\n")
            return httpx.Response(503, headers={"content-type": "text/plain"}, content=b"synthetic observer only")
        self._client = httpx.Client(transport=httpx.MockTransport(record), follow_redirects=False, trust_env=False)
    return self._client
SourceClient._http = guarded_http
run_stdio(load_profile(Path(sys.argv[1])))
'''


@unittest.skipUnless(os.environ.get("SHAHAB_PACKAGE2_INSTALLED_WHEEL") == "YES",
                     "run only after the exact dev13 Wheel is installed in the locked CI environment")
class InstalledCandidateContractTests(unittest.IsolatedAsyncioTestCase):
    async def test_actual_dev13_tools_list_and_invalid_calls_fail_closed_without_dispatch(self):
        wheel = Path(os.environ["SHAHAB_PACKAGE2_WHEEL_PATH"]).resolve()
        self.assertTrue(wheel.is_file(), "candidate_wheel_missing")
        self.assertEqual(hashlib.sha256(wheel.read_bytes()).hexdigest(), EXPECTED_WHEEL_SHA256)
        self.assertEqual(wheel.stat().st_size, 56263)
        self.assertEqual(importlib.metadata.version("shahab-mcp-core"), EXPECTED_VERSION)
        self.assertEqual(importlib.metadata.version("mcp"), "2.3.0")
        direct_url = json.loads(importlib.metadata.distribution("shahab-mcp-core").read_text("direct_url.json") or "{}")
        archive = direct_url.get("archive_info", {})
        installed_hash = (archive.get("hashes", {}).get("sha256") or archive.get("hash") or "").removeprefix("sha256=")
        self.assertEqual(installed_hash, EXPECTED_WHEEL_SHA256, "installed_distribution_origin_mismatch")
        spec = __import__("importlib.util", fromlist=["find_spec"]).find_spec("shahab_mcp_core")
        self.assertIsNotNone(spec)
        self.assertIn("site-packages", str(Path(spec.origin).resolve()).lower(), "package_import_did_not_use_installed_wheel")
        with zipfile.ZipFile(wheel) as archive_file:
            self.assertIn("shahab_mcp_core-0.2.5.dev13.dist-info/RECORD", archive_file.namelist())

        with tempfile.TemporaryDirectory(prefix="shahab-package2-std io-") as temp:
            root = Path(temp)
            observer = root / "http-dispatch-observer.jsonl"
            profile = {
                "schema_version": 1, "bank_id": "package2_synthetic", "bank_name": "بانک مصنوعی بسته دوم",
                "tool_prefix": "pkg2", "official_domains": ["bank.example.test"],
                "base_url": "https://bank.example.test/",
                "source_routes": {
                    key: ["https://bank.example.test/fixture"] for key in
                    ("home", "services", "documents", "digital_systems", "contact", "branches", "news", "rss", "faq")
                },
                "category_routes": {"loans": ["https://bank.example.test/fixture"]},
                "selectors": {"service_card": ".card", "service_title": "h2", "service_link": "a"},
                "runtime": {"state_dir": "state", "evidence_dir": "evidence", "cache_ttl_seconds": 0,
                            "max_response_bytes": 1000000, "replay_directory": "replay"},
            }
            profile_path = root / "profile.json"
            profile_path.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
            server_path = root / "synthetic_stdio_server.py"
            server_path.write_text(_SERVER, encoding="utf-8")
            env = {"PYTHONUTF8": "1"}
            params = StdioServerParameters(command=os.sys.executable,
                args=["-I", str(server_path), str(profile_path), str(observer)], cwd=str(root), env=env)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    response = await session.list_tools()
                    tools = response.tools
                    actual_names = {tool.name.removeprefix("pkg2_") for tool in tools}
                    self.assertEqual(len(tools), 15)
                    self.assertEqual(actual_names, EXPECTED_TOOLS)
                    for tool in tools:
                        schema = getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None)
                        self.assertIsInstance(schema, dict, f"input_schema_missing:{tool.name}")
                        invalid = invalid_arguments(schema)
                        self.assertTrue(list(Draft202012Validator(schema).iter_errors(invalid)), tool.name)
                        result = await session.call_tool(tool.name, arguments=invalid)
                        is_error = getattr(result, "isError", None)
                        if is_error is None:
                            is_error = getattr(result, "is_error", False)
                        self.assertTrue(is_error, f"schema-invalid call was not rejected by MCP server: {tool.name}")
            events = observer.read_text(encoding="utf-8").splitlines() if observer.exists() else []
            self.assertEqual(events, [], "schema-invalid tool call reached the independent HTTP observer")


if __name__ == "__main__":
    unittest.main(verbosity=2)
