from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import venv
import zipfile
from datetime import datetime, timezone
from email.parser import Parser
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]
REPO = CORE.parent
sys.path.insert(0, str(CORE))
LOCK = CORE / "requirements.lock"
CANDIDATE = REPO / "experiments/task04-digital-systems/artifacts/shahab_mcp_core-0.2.5.dev13-py3-none-any.whl"
CANDIDATE_SHA256 = "c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9"
EXPECTED_TOOLS = {
    "sitemap", "categories", "list_pages", "read_page", "services", "service_details",
    "search", "documents", "read_document", "digital_systems", "contact", "branches",
    "news", "rss", "faq",
}
TOOL_ARGUMENTS = {
    "sitemap": {}, "categories": {}, "list_pages": {"category_id": "missing"},
    "read_page": {"page_id": "missing"}, "services": {},
    "service_details": {"service_id": "missing"}, "search": {"query": "synthetic"},
    "documents": {}, "read_document": {"document_id": "missing"},
    "digital_systems": {}, "contact": {}, "branches": {}, "news": {}, "rss": {}, "faq": {},
}
TOOL_OWNER = {
    **{name: "CatalogMixin" for name in ("sitemap", "categories", "list_pages", "read_page", "services", "service_details", "search")},
    **{name: "ContentMixin" for name in ("documents", "read_document", "digital_systems", "contact", "branches", "news", "rss", "faq")},
}
RUN_ORDER = (
    "services", "service_details", "sitemap", "categories", "list_pages", "read_page",
    "search", "documents", "read_document", "digital_systems", "contact", "branches",
    "news", "rss", "faq",
)
HOST_SCRIPT = r'''import json, os, sys
from pathlib import Path
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.adapter_base import AdapterBase
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.server import run_stdio
from bank_project.adapter import BankAdapter

trace_path = Path(os.environ["SHAHAB_P3_TRACE_FILE"])
original = AdapterBase.call
def traced(self, tool_name, arguments):
    method_name = "_" + tool_name
    owner = next((cls.__name__ for cls in type(self).__mro__ if method_name in cls.__dict__), None)
    result = original(self, tool_name, arguments)
    row = {"tool": tool_name, "owner": owner, "shared_adapter": isinstance(self, GenericBankAdapter), "status": result.status}
    with trace_path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    return result
AdapterBase.call = traced
profile = load_profile(Path(sys.argv[1]))
run_stdio(profile, BankAdapter(profile))
'''


def run(command: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True, timeout=600)
    if result.returncode:
        raise AssertionError(f"command failed ({result.returncode}): {command!r}\n{result.stdout}\n{result.stderr}")
    return result.stdout


def python_in(venv_root: Path) -> Path:
    return venv_root / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def write_replay(profile: dict, directory: Path, url: str, operation: str, body: bytes, suffix: str) -> None:
    from shahab_mcp_core.source import DEFAULT_ACCEPT, SourceClient

    digest = hashlib.sha256(body).hexdigest()
    (directory / f"{suffix}.body").write_bytes(body)
    request_hash = SourceClient.request_digest("GET", url, DEFAULT_ACCEPT)
    observation = {
        "bank_id": profile["bank_id"], "requested_url": url, "url": url,
        "method": "GET", "operation": operation, "request_sha256": request_hash,
        "status_code": 200, "content_type": "text/html", "response_bytes": len(body),
        "sha256": digest, "observed_at": "2026-12-08T05:00:00+00:00",
    }
    (directory / f"{suffix}.json").write_text(json.dumps(observation), encoding="utf-8")


class Package3TemplateReuseTests(unittest.IsolatedAsyncioTestCase):
    async def test_two_independent_installed_generated_projects_reuse_all_15_core_tools(self) -> None:
        from mcp import Client
        from mcp.client.stdio import StdioServerParameters
        from scripts.new_bank import generate
        from shahab_mcp_core.contracts import TOOLS

        self.assertEqual(len(TOOLS), 15)
        self.assertEqual(hashlib.sha256(CANDIDATE.read_bytes()).hexdigest(), CANDIDATE_SHA256)
        with zipfile.ZipFile(CANDIDATE) as archive:
            metadata = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
            self.assertEqual(len(metadata), 1)
            fields = Parser().parsestr(archive.read(metadata[0]).decode("utf-8"))
            self.assertEqual(fields["Name"], "shahab-mcp-core")
            self.assertEqual(fields["Version"], "0.2.5.dev13")

        projects = [
            {"id": "alpha_bank", "prefix": "alphaban", "domain": "alpha.synthetic.test", "configured": True},
            {"id": "beta_bank", "prefix": "betabank", "domain": "beta.synthetic.test", "configured": False},
        ]
        all_traces: dict[str, list[dict]] = {}
        reports: list[dict] = []
        with tempfile.TemporaryDirectory(prefix="پروژهٔ مصنوعی Package 3 ") as temp_name:
            temp_root = Path(temp_name)
            build_environment = temp_root / "build-venv"
            venv.EnvBuilder(with_pip=True, clear=True).create(build_environment)
            build_python = python_in(build_environment)
            for entry in projects:
                with self.subTest(project=entry["id"]):
                    project = temp_root / ("بانک نمونه " + entry["id"])
                    generate(entry["id"], entry["id"], entry["domain"], project)
                    profile_path = project / "config" / "bank_profile.json"
                    profile = json.loads(profile_path.read_text(encoding="utf-8"))
                    profile["runtime"].update({"state_dir": "state", "evidence_dir": "evidence", "replay_directory": "replay", "cache_ttl_seconds": 0})
                    replay_dir = project / "replay"
                    replay_dir.mkdir()
                    if entry["configured"]:
                        service_url = f"https://{entry['domain']}/services"
                        detail_url = f"https://{entry['domain']}/services/sample"
                        profile["source_routes"] = {"services": [service_url]}
                        profile["selectors"] = {"service_card": ".card", "service_title": "h2", "service_link": "a"}
                        service_body = (f'<main><div class="card"><h2><a href="{detail_url}">خدمت مصنوعی نمونه</a></h2></div></main>').encode()
                        detail_body = "<main><h1>خدمت مصنوعی نمونه</h1><p>synthetic fixture detail only</p></main>".encode()
                        write_replay(profile, replay_dir, service_url, "read_source", service_body, "services")
                        write_replay(profile, replay_dir, detail_url, "read_source", detail_body, "service_detail")
                        write_replay(profile, replay_dir, detail_url, "read_page", detail_body, "detail_read_page")
                    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")

                    built = project / "dist"
                    built.mkdir()
                    run([str(build_python), "-m", "pip", "wheel", "--no-deps", "--wheel-dir", str(built), str(project)], cwd=project)
                    bank_wheels = list(built.glob("*.whl"))
                    self.assertEqual(len(bank_wheels), 1)
                    bank_wheel_sha256 = hashlib.sha256(bank_wheels[0].read_bytes()).hexdigest()
                    with zipfile.ZipFile(bank_wheels[0]) as archive:
                        paths = archive.namelist()
                        self.assertTrue(any(p.startswith("bank_project/") and p.endswith(".py") for p in paths))
                        self.assertFalse(any(p.startswith("shahab_mcp_core/") for p in paths))
                        bank_metadata = next(n for n in paths if n.endswith(".dist-info/METADATA"))
                        requires = Parser().parsestr(archive.read(bank_metadata).decode("utf-8")).get_all("Requires-Dist")
                        self.assertEqual(requires, ["shahab-mcp-core==0.2.5.dev13"])

                    env_dir = temp_root / (entry["id"] + "-venv")
                    venv.EnvBuilder(with_pip=True, clear=True).create(env_dir)
                    interpreter = python_in(env_dir)
                    run([str(interpreter), "-m", "pip", "install", "-r", str(LOCK)], cwd=project)
                    run([str(interpreter), "-m", "pip", "install", "--no-deps", str(CANDIDATE), str(bank_wheels[0])], cwd=project)
                    run([str(interpreter), "-m", "pip", "check"], cwd=project)
                    probe_code = "import importlib.metadata as m, json, sys, shahab_mcp_core, bank_project; print(json.dumps({'core':m.version('shahab-mcp-core'),'bank':m.version(sys.argv[1]),'core_origin':shahab_mcp_core.__file__,'bank_origin':bank_project.__file__}))"
                    bank_distribution = "bank-" + entry["id"].replace("_", "-") + "-mcp"
                    probe = run([str(interpreter), "-I", "-c", probe_code, bank_distribution], cwd=temp_root)
                    installed = json.loads(probe.strip())
                    self.assertEqual(installed["core"], "0.2.5.dev13")
                    self.assertIn(str(env_dir.resolve()), str(Path(installed["core_origin"]).resolve()))
                    self.assertIn(str(env_dir.resolve()), str(Path(installed["bank_origin"]).resolve()))

                    trace_path = temp_root / f"{entry['id']}-trace.jsonl"
                    child_env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME", "SHAHAB_BANK_PROFILE"}}
                    child_env["SHAHAB_P3_TRACE_FILE"] = str(trace_path)
                    async with Client(StdioServerParameters(
                        command=str(interpreter), args=["-I", "-c", HOST_SCRIPT, str(profile_path)], cwd=str(temp_root), env=child_env
                    ), read_timeout_seconds=45) as client:
                        tools = (await client.list_tools()).tools
                        names = {tool.name for tool in tools}
                        self.assertEqual(len(names), 15)
                        self.assertEqual(names, {entry["prefix"] + "_" + suffix for suffix in EXPECTED_TOOLS})
                        outputs = {}
                        for suffix in RUN_ORDER:
                            args = dict(TOOL_ARGUMENTS[suffix])
                            if suffix == "service_details" and "services" in outputs:
                                items = outputs["services"].get("data", {}).get("items", [])
                                if items:
                                    args["service_id"] = items[0]["service_id"]
                            if suffix == "read_page" and "services" in outputs:
                                page_items = outputs.get("sitemap", {}).get("data", {}).get("items", [])
                                if page_items:
                                    args["page_id"] = next((row["page_id"] for row in page_items if row.get("node_type") == "page"), "missing")
                            result = await client.call_tool(entry["prefix"] + "_" + suffix, args)
                            self.assertFalse(result.is_error, f"{entry['id']}:{suffix}: {result.content}")
                            payload = result.structured_content
                            self.assertIsInstance(payload, dict, f"{entry['id']}:{suffix} missing structured output")
                            self.assertIn(payload.get("status"), {"ok", "partial", "not_found", "not_supported", "blocked", "error"})
                            outputs[suffix] = payload
                            if suffix == "sitemap":
                                outputs["sitemap"] = payload
                        if entry["configured"]:
                            service = outputs["services"]
                            self.assertEqual(service["status"], "ok")
                            self.assertEqual(service["freshness"], "offline")
                            self.assertEqual(service["sources"][0]["requested_url"], f"https://{entry['domain']}/services")
                            self.assertEqual(len(service["sources"][0]["sha256"]), 64)
                            self.assertEqual(service["data"]["items"][0]["title"], "خدمت مصنوعی نمونه")
                            self.assertEqual(outputs["read_page"]["status"], "ok")
                            self.assertEqual(outputs["read_page"]["freshness"], "offline")
                            details = outputs["service_details"]
                            self.assertEqual(details["status"], "ok")
                            self.assertIn("synthetic fixture detail only", details["data"]["text"])
                            self.assertEqual(details["sources"][0]["requested_url"], f"https://{entry['domain']}/services/sample")
                        else:
                            for suffix in ("services", "contact", "branches", "news", "rss", "faq"):
                                self.assertEqual(outputs[suffix]["status"], "not_supported")
                            self.assertFalse(profile["source_routes"])
                    async with Client(StdioServerParameters(
                        command=str(interpreter), args=["-I", "-c", HOST_SCRIPT, str(profile_path)], cwd=str(temp_root), env=child_env
                    ), read_timeout_seconds=45) as restarted:
                        result = await restarted.call_tool(entry["prefix"] + "_search", {"query": "مصنوعی"})
                        self.assertFalse(result.is_error)
                        if entry["configured"]:
                            self.assertTrue(result.structured_content["data"]["items"])
                        else:
                            self.assertEqual(result.structured_content["status"], "not_found")
                    trace_rows = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]
                    first_run = trace_rows[:15]
                    self.assertEqual({row["tool"] for row in first_run}, EXPECTED_TOOLS)
                    self.assertTrue(all(row["shared_adapter"] and row["owner"] == TOOL_OWNER[row["tool"]] for row in first_run))
                    self.assertEqual(len(first_run), 15)
                    state_file = project / "state" / "public-catalog.json"
                    if entry["configured"]:
                        self.assertTrue(state_file.is_file())
                        self.assertEqual(json.loads(state_file.read_text(encoding="utf-8"))["bank_id"], entry["id"])
                    else:
                        self.assertFalse(state_file.exists())
                    self.assertEqual(len({item["id"] for item in projects}), 2)
                    all_traces[entry["id"]] = first_run
                    reports.append({
                        "bank_id": entry["id"],
                        "project_wheel_sha256": bank_wheel_sha256,
                        "core_version": "0.2.5.dev13",
                        "core_wheel_sha256": CANDIDATE_SHA256,
                        "mcp_sdk": "2.3.0",
                        "synthetic_replay_only": True,
                        "configured_services_route": entry["configured"],
                        "tools_listed": len(names),
                        "tool_calls": len(first_run),
                        "restart_search_calls": 1,
                        "reuse_trace": [{"tool": row["tool"], "shared_owner": row["owner"], "status": row["status"]} for row in first_run],
                    })

        self.assertEqual(len(all_traces), 2)
        self.assertNotEqual(all_traces[projects[0]["id"]], all_traces[projects[1]["id"]])
        report_dir = os.environ.get("SHAHAB_PACKAGE3_REPORT_DIR")
        if report_dir:
            target = Path(report_dir)
            target.mkdir(parents=True, exist_ok=True)
            (target / "synthetic-reuse-summary.json").write_text(
                json.dumps({"status": "PASS_OFFLINE", "bank_projects": reports}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
