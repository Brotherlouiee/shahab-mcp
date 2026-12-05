"""Owner-side, read-only MCP tools/list contract capture and offline validation."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import inspect
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from runner import load_profile, canonical_hash, validate_project_manifest, sanitize

ROOT = Path(__file__).resolve().parents[2]
ACCEPTANCE = Path(__file__).resolve().parent
MAX_TOOLS = 15
MAX_PAGES = 4
MAX_RESPONSE_BYTES = 1_000_000


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(value if isinstance(value, bytes) else canonical(value)).hexdigest()


def expected_names(profile: dict) -> list[str]:
    names = [str(x["name"]) for x in profile["tools"]]
    if len(names) != MAX_TOOLS or len(set(names)) != MAX_TOOLS:
        raise ValueError("profile_tool_inventory_must_contain_15_unique_names")
    return names


def validate_capture(path: Path, profile_path: Path) -> dict:
    profile_raw = profile_path.read_bytes()
    profile = load_profile(profile_path)
    capture = json.loads(path.read_text(encoding="utf-8"))
    supplied_digest = capture.get("contract_sha256")
    unsigned = dict(capture); unsigned.pop("contract_sha256", None)
    if supplied_digest != digest(unsigned):
        raise ValueError("contract_digest_mismatch")
    if capture.get("bank_id") != profile["bank_id"] or capture.get("profile_sha256") != digest(profile_raw):
        raise ValueError("contract_profile_identity_mismatch")
    artifact = profile["artifact"]
    identity = capture.get("artifact_identity", {})
    for key in ("project_version", "distribution_name", "wheel_sha256", "core_version", "core_wheel_sha256", "required_mcp_sdk"):
        wanted = artifact.get(key)
        if wanted is not None and identity.get(key) != wanted:
            raise ValueError("contract_artifact_identity_mismatch:" + key)
    tools = capture.get("tools")
    if not isinstance(tools, list) or len(tools) != MAX_TOOLS:
        raise ValueError("contract_tool_count_must_equal_15")
    names = [row.get("name") for row in tools]
    if len(set(names)) != MAX_TOOLS or set(names) != set(expected_names(profile)):
        raise ValueError("contract_tool_inventory_mismatch")
    for row in tools:
        schema = row.get("inputSchema")
        if not isinstance(schema, dict):
            raise ValueError("contract_input_schema_missing:" + str(row.get("name")))
        Draft202012Validator.check_schema(schema)
        if row.get("outputSchema_status") == "ADVERTISED":
            output_schema = row.get("outputSchema")
            if not isinstance(output_schema, dict):
                raise ValueError("contract_output_schema_missing:" + str(row.get("name")))
            Draft202012Validator.check_schema(output_schema)
        elif row.get("outputSchema_status") != "NOT_ADVERTISED":
            raise ValueError("contract_output_schema_status_invalid:" + str(row.get("name")))
    return {"status": "VALID", "bank_id": profile["bank_id"], "contract_sha256": supplied_digest,
            "tool_count": len(tools), "profile_sha256": digest(profile_raw), "capture": capture}


def _resolve_command(profile: dict, profile_path: Path, bank_root: Path, bank_python: Path, run_dir: Path):
    server = profile["server"]
    replacements = {"${PROJECT_ROOT}": str(ROOT), "${BANK_ROOT}": str(bank_root),
                    "${BANK_PYTHON}": str(bank_python), "${PYTHON}": sys.executable,
                    "${RUN_DIR}": str(run_dir), "${BANK_PROFILE_PATH}": ""}
    def expand(v: str) -> str:
        for key, value in replacements.items():
            v = v.replace(key, value)
        return v
    cmd = expand(str(server["command"]))
    args = [expand(str(x)) for x in server.get("args", [])]
    cwd = expand(str(server.get("cwd", str(bank_root))))
    env = os.environ.copy()
    env.update({str(k): expand(str(v)) for k, v in server.get("env", {}).items()})
    env["PYTHONUTF8"] = "1"
    return cmd, args, cwd, env


async def capture(profile_path: Path, output: Path, *, bank_root_arg: Path | None,
                  bank_python_arg: Path | None, fixture: bool, egress_confirmed: bool) -> dict:
    profile_raw = profile_path.read_bytes()
    profile = load_profile(profile_path)
    names = expected_names(profile)
    artifact = profile["artifact"]
    bank_root = bank_root_arg.resolve() if bank_root_arg else (ROOT / artifact.get("project_path", "")).resolve()
    if fixture:
        if profile.get("bank_id") != "fixture" or artifact.get("kind") != "synthetic fixture":
            raise ValueError("fixture_mode_requires_fixture_profile")
        cmd, args, cwd, env = _resolve_command(profile, profile_path, bank_root, Path(sys.executable), output.parent)
    else:
        if not egress_confirmed:
            raise ValueError("owner_external_egress_block_confirmation_required")
        if artifact.get("kind") != "installed_wheel":
            raise ValueError("owner_capture_requires_pinned_installed_wheel_profile")
        if not bank_root.is_dir():
            raise FileNotFoundError("owner_bank_project_root_missing")
        bank_python = (bank_python_arg.resolve() if bank_python_arg else
                       bank_root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
        if not bank_python.is_file():
            raise FileNotFoundError("owner_bank_python_missing")
        # Check both archived wheels before starting the process. Startup may use
        # the network, so an externally enforced host egress policy is mandatory.
        for path_key, hash_key, base in (("historical_wheel_path", "historical_wheel_sha256", bank_root),
                                         ("core_wheel_path", "core_wheel_sha256", ROOT)):
            rel, wanted = artifact.get(path_key), artifact.get(hash_key)
            if rel and wanted:
                actual_path = (base / rel).resolve()
                if not actual_path.is_file() or canonical_hash(actual_path) != wanted:
                    raise ValueError(path_key + "_identity_mismatch")
        if not validate_project_manifest(bank_root, artifact).get("status") in {"PASS", "NOT_CONFIGURED"}:
            raise ValueError("project_manifest_identity_failed")
        distribution_names = [artifact.get("distribution_name"), "shahab-mcp-core"]
        code = ("import importlib.metadata as m,json,sys; out=[]; "
                "forbidden=False; "
                "exec('for n in sys.argv[1:3]:\\n d=m.distribution(n); u=json.loads(d.read_text(\"direct_url.json\") or \"{}\"); a=u.get(\"archive_info\",{}); h=a.get(\"hashes\",{}).get(\"sha256\") or str(a.get(\"hash\",\"\")); h=h[7:] if h.startswith(\"sha256=\") else h; out.append({\"name\":n,\"version\":d.version,\"sha256\":h})'); "
                "print(json.dumps(out))")
        identity = subprocess.run([str(bank_python), "-I", "-c", code, *distribution_names], cwd=bank_root,
                                  capture_output=True, text=True, timeout=15)
        if identity.returncode:
            raise ValueError("installed_wheel_identity_unavailable")
        installed = {row["name"]: row for row in json.loads(identity.stdout.strip())}
        expected_identity = ((artifact.get("distribution_name"), artifact.get("project_version"), artifact.get("wheel_sha256")),
                             ("shahab-mcp-core", artifact.get("core_version"), artifact.get("core_wheel_sha256")))
        for name, version, wheel_hash in expected_identity:
            row = installed.get(name, {})
            if row.get("version") != version or row.get("sha256") != wheel_hash:
                raise ValueError("installed_distribution_identity_mismatch:" + str(name))
        cmd, args, cwd, env = _resolve_command(profile, profile_path, bank_root, bank_python, output.parent)
    if fixture:
        cmd, args, cwd, env = sys.executable, [str(ACCEPTANCE / "fixture_server.py")], str(ROOT), os.environ.copy()
        env.update({"PYTHONUTF8": "1", "FIXTURE_TOOL_PREFIX": "fx"})
    client_python = sys.executable if fixture else str(bank_python)
    client_sdk = subprocess.run([client_python, "-c", "import importlib.metadata as m; print(m.version('mcp'))"],
                                cwd=str(bank_root), capture_output=True, text=True, timeout=10)
    expected_sdk = artifact.get("required_mcp_sdk")
    if client_sdk.returncode or (expected_sdk and client_sdk.stdout.strip() != expected_sdk):
        raise ValueError("contract_capture_mcp_sdk_mismatch")
    params = StdioServerParameters(command=cmd, args=args, cwd=cwd, env=env)
    started = datetime.now(timezone.utc).isoformat()
    rows = []
    page_count = 0
    cursor = None
    seen_cursors = set()
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            initialized = await asyncio.wait_for(session.initialize(), timeout=30)
            while True:
                page_count += 1
                if page_count > MAX_PAGES:
                    raise ValueError("tools_list_page_cap_exceeded")
                list_tools_parameters = inspect.signature(session.list_tools).parameters
                if "cursor" in list_tools_parameters:
                    list_request = session.list_tools(cursor=cursor)
                else:
                    from mcp.types import PaginatedRequestParams
                    list_request = session.list_tools(params=PaginatedRequestParams(cursor=cursor))
                result = await asyncio.wait_for(list_request, timeout=30)
                for tool in result.tools:
                    input_schema = getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None)
                    if not isinstance(input_schema, dict):
                        raise ValueError("tools_list_input_schema_missing:" + str(tool.name))
                    output_schema = getattr(tool, "outputSchema", None) or getattr(tool, "output_schema", None)
                    row = {"name": tool.name, "description": getattr(tool, "description", None),
                           "inputSchema": input_schema,
                           "outputSchema_status": "ADVERTISED" if isinstance(output_schema, dict) else "NOT_ADVERTISED",
                           "annotations": getattr(getattr(tool, "annotations", None), "model_dump", lambda **_: None)(by_alias=True, exclude_none=True)}
                    if isinstance(output_schema, dict): row["outputSchema"] = output_schema
                    rows.append(row)
                    if len(canonical(rows)) > MAX_RESPONSE_BYTES:
                        raise ValueError("tools_list_response_size_cap_exceeded")
                cursor = getattr(result, "nextCursor", None) or getattr(result, "next_cursor", None)
                if not cursor: break
                if cursor in seen_cursors: raise ValueError("tools_list_cursor_cycle")
                seen_cursors.add(cursor)
                if len(rows) > MAX_TOOLS: raise ValueError("tools_list_tool_cap_exceeded")
    if len(rows) != MAX_TOOLS or {x["name"] for x in rows} != set(names):
        raise ValueError("tools_list_inventory_mismatch")
    for row in rows:
        Draft202012Validator.check_schema(row["inputSchema"])
        if row.get("outputSchema"): Draft202012Validator.check_schema(row["outputSchema"])
    capture_doc = {"schema_version": 1, "capture_kind": "synthetic_fixture" if fixture else "owner_tools_list",
        "bank_id": profile["bank_id"], "profile_sha256": digest(profile_raw),
        "artifact_identity": {k: artifact.get(k) for k in ("project_version", "distribution_name", "wheel_sha256",
            "core_version", "core_wheel_sha256", "required_mcp_sdk")},
        "protocol_version": getattr(initialized, "protocolVersion", None) or getattr(initialized, "protocol_version", None),
        "client_sdk": client_sdk.stdout.strip(), "server_sdk_expected": artifact.get("required_mcp_sdk"),
        "artifact_identity_status": "SYNTHETIC_FIXTURE" if fixture else "DIRECT_URL_AND_WHEEL_HASH_MATCH",
        "lock_status": "NOT_APPLICABLE_FIXTURE" if fixture else ("INCOMPLETE" if artifact.get("dependency_lock_complete") is False else "PROFILE_PINNED"),
        "captured_at_utc": started, "tool_count": len(rows), "tools_list_pages": page_count,
        "tools": rows, "tool_calls": 0, "network_requests_by_harness": 0,
        "external_egress_control": "fixture_no_bank_network" if fixture else "owner_asserted_externally_enforced",
        "limitations": ["tools/list is an observed runtime contract; output schema absence is not inferred from examples",
                        "this file does not establish semantic bank acceptance"]}
    capture_doc["contract_sha256"] = digest(capture_doc)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(capture_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"status": "CAPTURED", "contract_sha256": capture_doc["contract_sha256"], "tool_count": len(rows),
            "tool_calls": 0, "output": str(output.resolve()), "capture_kind": capture_doc["capture_kind"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("discover"); d.add_argument("--profile", type=Path, required=True); d.add_argument("--output", type=Path, required=True)
    d.add_argument("--bank-project-root", type=Path); d.add_argument("--bank-python", type=Path)
    d.add_argument("--fixture-only", action="store_true"); d.add_argument("--owner-egress-blocked", choices=("YES", "NO"), default="NO")
    v = sub.add_parser("validate"); v.add_argument("--profile", type=Path, required=True); v.add_argument("--contract", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "discover":
            result = asyncio.run(capture(args.profile, args.output, bank_root_arg=args.bank_project_root,
                bank_python_arg=args.bank_python, fixture=args.fixture_only, egress_confirmed=args.owner_egress_blocked == "YES"))
        else:
            result = validate_capture(args.contract, args.profile)
            result.pop("capture", None)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "BLOCKED", "error": f"{type(exc).__name__}:{exc}"}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
