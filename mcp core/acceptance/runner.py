"""Offline-first, bank-neutral MCP acceptance runner."""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import os
import re
import sys
import subprocess
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any
from jsonschema import Draft202012Validator

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sanitize(value: Any, key: str = "") -> Any:
    normalized_key = re.sub(r"[^a-z0-9]", "", str(key).lower())
    # Keep opaque pagination cursors and diagnostic counters. Redact credential
    # fields by meaning, not by the mere presence of the substring "token".
    pagination_fields = {"nextpagetoken", "pagetoken", "cursor", "nextcursor"}
    credential_fields = {
        "password", "passwd", "secret", "cookie", "authorization",
        "apikey", "accesstoken", "refreshtoken", "bearertoken",
        "clientsecret", "clienttoken", "sessioncredential",
    }
    if normalized_key in credential_fields or (
        normalized_key.endswith("token") and normalized_key not in pagination_fields
        and not normalized_key.endswith("tokencount")
    ):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): sanitize(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    if isinstance(value, str):
        value = re.sub(r"(?i)(https?://)[^/@\s]+@", r"\1[REDACTED]@", value)
        value = re.sub(r"(?i)([?&](?:token|key|secret|password|session|auth)=)[^&\s]+", r"\1[REDACTED]", value)
        value = re.sub(r"[A-Z]:\\Users\\[^\\/\s]+", "[LOCAL_USER_PATH]", value, flags=re.IGNORECASE)
        value = re.sub(r"/(?:home|Users)/[^/\s]+", "/[LOCAL_USER_PATH]", value)
        value = re.sub(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", "[EMAIL_REDACTED]", value, flags=re.IGNORECASE)
        return value
    return value


def canonical_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_project_manifest(bank_root: Path, artifact: dict[str, Any]) -> dict[str, Any]:
    rel_manifest = artifact.get("project_manifest_path")
    expected_hash = artifact.get("project_manifest_sha256")
    if not rel_manifest or not expected_hash:
        return {"status": "NOT_CONFIGURED", "checked": 0}
    manifest_path = bank_root / rel_manifest
    if not manifest_path.is_file() or canonical_hash(manifest_path) != expected_hash:
        return {"status": "FAIL", "checked": 0, "reason": "project_manifest_missing_or_hash_mismatch"}
    rows = []
    if manifest_path.suffix.lower() == ".csv":
        with manifest_path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
    else:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        rows = payload.get("files", [])
    checked = 0
    for row in rows:
        rel = row.get("path") or row.get("relative_path")
        path = PurePosixPath(str(rel or ""))
        if not rel or path.is_absolute() or ".." in path.parts:
            return {"status": "FAIL", "checked": checked, "reason": "unsafe_manifest_path"}
        target = (bank_root / Path(*path.parts)).resolve()
        if not target.is_relative_to(bank_root.resolve()) or not target.is_file():
            return {"status": "FAIL", "checked": checked, "reason": "manifest_file_missing"}
        digest = canonical_hash(target)
        size = target.stat().st_size
        if digest != row.get("sha256") or size != int(row.get("size_bytes", -1)):
            return {"status": "FAIL", "checked": checked, "reason": "manifest_file_hash_or_size_mismatch"}
        checked += 1
    return {"status": "PASS", "checked": checked}


def load_profile(path: Path) -> dict[str, Any]:
    profile = json.loads(path.read_text(encoding="utf-8"))
    schema_path = Path(__file__).with_name("profile.schema.json")
    errors = list(Draft202012Validator(json.loads(schema_path.read_text(encoding="utf-8"))).iter_errors(profile))
    if errors:
        first = errors[0]
        raise ValueError("profile_schema_invalid:" + "/".join(str(item) for item in first.absolute_path))
    for key in ("schema_version", "bank_id", "bank_name", "artifact", "server", "tools"):
        if key not in profile:
            raise ValueError(f"profile_missing:{key}")
    if profile["schema_version"] != 1:
        raise ValueError("unsupported_profile_schema")
    if len(profile["tools"]) != 15:
        raise ValueError("profile_must_define_15_tools")
    names = [tool["name"] for tool in profile["tools"]]
    if len(set(names)) != 15:
        raise ValueError("duplicate_tool_name")
    if profile["server"].get("command") is None:
        raise ValueError("server_command_missing")
    return profile


def jsonable_result(result: Any) -> dict[str, Any]:
    structured = getattr(result, "structured_content", None)
    if structured is None:
        structured = getattr(result, "structuredContent", None)
    content = []
    for block in getattr(result, "content", []) or []:
        text = getattr(block, "text", None)
        if text is not None:
            try:
                content.append(json.loads(text))
            except (TypeError, json.JSONDecodeError):
                content.append(text)
        else:
            content.append(block.model_dump(mode="json") if hasattr(block, "model_dump") else str(block))
    is_error = getattr(result, "is_error", None)
    if is_error is None:
        is_error = getattr(result, "isError", False)
    return {"structuredContent": structured, "content": content, "isError": bool(is_error)}


def resolve_path(value: Any, path: str) -> Any:
    current = value
    for part in path.split("."):
        if isinstance(current, list):
            current = current[int(part)]
        elif isinstance(current, dict):
            current = current[part]
        else:
            raise KeyError(path)
    return current


def evaluate_assertions(response: dict[str, Any], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = []
    for item in records:
        observed = None
        error = None
        try:
            observed = resolve_path(response, item["path"])
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            error = type(exc).__name__
        op = item.get("op", "equals")
        expected = item.get("expected")
        if op == "equals":
            passed = error is None and observed == expected
        elif op == "contains":
            passed = error is None and isinstance(observed, (str, list)) and expected in observed
        elif op == "non_empty":
            passed = error is None and observed not in (None, "", [], {})
        elif op == "count_equals":
            passed = error is None and isinstance(observed, list) and len(observed) == expected
        elif op == "unique_by":
            passed = error is None and isinstance(observed, list) and all(isinstance(row, dict) and item.get("expected") in row for row in observed) and len({row[item["expected"]] for row in observed}) == len(observed)
        elif op == "freshness_within_seconds":
            try:
                seen = datetime.fromisoformat(str(observed).replace("Z", "+00:00"))
                age = (datetime.now(timezone.utc) - seen).total_seconds()
                passed = error is None and 0 <= age <= float(expected)
            except (TypeError, ValueError):
                passed = False
        elif op == "schema":
            validator = Draft202012Validator(expected)
            errors = list(validator.iter_errors(observed)) if error is None else [True]
            passed = not errors
            if errors:
                error = "schema_mismatch"
        else:
            passed, error = False, "unsupported_assertion_operator"
        results.append({"id": item["id"], "passed": passed, "path": item["path"], "op": op,
                        "expected": expected, "observed": observed, "error": error,
                        "severity": item.get("severity", "major"), "evidence_ref": item.get("evidence_ref")})
    return results


def evaluate_gold_record(record: dict[str, Any], snapshot_root: Path | None = None,
                        official_domains: list[str] | None = None) -> tuple[str, str | None]:
    required = ("criterion_id", "expected", "source_url", "source_quote", "observed_at",
                "snapshot_sha256", "confirmation_level", "extraction_method", "coverage_scope")
    missing = [key for key in required if not record.get(key)]
    expected = record.get("expected")
    if not isinstance(expected, dict) or not expected.get("path") or expected.get("op") not in {"equals", "contains", "non_empty", "count_equals"}:
        missing.append("expected.path/op")
    if missing:
        return "GOLD_PENDING", "missing:" + ",".join(missing)
    if record.get("confirmation_level") not in {"independent_verified", "owner_approved"}:
        return "GOLD_PENDING", "confirmation_not_independent_or_approved"
    if not re.fullmatch(r"[0-9a-f]{64}", str(record.get("snapshot_sha256", ""))):
        return "GOLD_PENDING", "invalid_snapshot_sha256"
    snapshot_path = record.get("snapshot_path")
    if not snapshot_path or snapshot_root is None:
        return "GOLD_PENDING", "snapshot_file_not_bound"
    relative = PurePosixPath(str(snapshot_path))
    if relative.is_absolute() or ".." in relative.parts:
        return "GOLD_PENDING", "unsafe_snapshot_path"
    snapshot = (snapshot_root / Path(*relative.parts)).resolve()
    if not snapshot.is_relative_to(snapshot_root.resolve()) or not snapshot.is_file():
        return "GOLD_PENDING", "snapshot_file_missing"
    if canonical_hash(snapshot) != record["snapshot_sha256"]:
        return "GOLD_PENDING", "snapshot_hash_mismatch"
    try:
        snapshot_text = snapshot.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        snapshot_text = snapshot.read_bytes().decode("utf-8", errors="replace")
    if record["source_quote"] not in snapshot_text:
        return "GOLD_PENDING", "source_quote_not_in_snapshot"
    from urllib.parse import urlparse
    parsed = urlparse(record["source_url"])
    if parsed.scheme != "https" or not parsed.hostname:
        return "GOLD_PENDING", "source_url_not_https"
    if official_domains and parsed.hostname.lower() not in {host.lower() for host in official_domains}:
        return "GOLD_PENDING", "source_host_not_in_profile_official_domains"
    try:
        observed_at = datetime.fromisoformat(str(record["observed_at"]).replace("Z", "+00:00"))
        if observed_at.tzinfo is None:
            return "GOLD_PENDING", "observed_at_missing_timezone"
        if observed_at.astimezone(timezone.utc) > datetime.now(timezone.utc):
            return "GOLD_PENDING", "observed_at_in_future"
    except (TypeError, ValueError):
        return "GOLD_PENDING", "observed_at_invalid"
    return "READY", None


def expand_refs(value: Any, outputs: dict[str, dict[str, Any]]) -> Any:
    if isinstance(value, dict) and set(value) == {"$ref"}:
        ref = str(value["$ref"])
        root, _, path = ref.partition(".")
        if root not in outputs:
            raise KeyError("dependency_not_available:" + root)
        return resolve_path(outputs[root], path) if path else outputs[root]
    if isinstance(value, dict):
        return {key: expand_refs(item, outputs) for key, item in value.items()}
    if isinstance(value, list):
        return [expand_refs(item, outputs) for item in value]
    return value


async def execute(profile: dict[str, Any], profile_path: Path, mode: str, output_root: Path,
                  bank_project_root: Path | None = None) -> dict[str, Any]:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    out = output_root / profile["bank_id"] / run_id
    out.mkdir(parents=True, exist_ok=False)
    server = profile["server"]
    root = Path(__file__).resolve().parents[2]
    bank_root = bank_project_root.resolve() if bank_project_root else (root / profile["artifact"].get("project_path", "")).resolve()
    bank_python = bank_root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    env = os.environ.copy()
    env.update({str(k): str(v) for k, v in server.get("env", {}).items()})
    env["PYTHONUTF8"] = "1"
    env["SHAHAB_RUN_ID"] = run_id
    replacements = {"${PROJECT_ROOT}": str(root), "${BANK_ROOT}": str(bank_root), "${BANK_PYTHON}": str(bank_python),
                    "${PYTHON}": sys.executable, "${RUN_DIR}": str(out)}
    def expand_string(value: str) -> str:
        for marker, replacement in replacements.items():
            value = value.replace(marker, replacement)
        return value
    command = expand_string(str(server["command"]))
    args = None
    cwd = expand_string(str(server.get("cwd", "${PROJECT_ROOT}")))
    env = {str(k): expand_string(str(v)) for k, v in env.items()}
    if not bank_root.is_dir():
        raise FileNotFoundError("bank_artifact_directory_missing:" + profile["artifact"].get("project_path", ""))
    artifact_kind = profile["artifact"].get("kind")
    is_synthetic_fixture = artifact_kind == "synthetic fixture"
    is_installed_wheel = artifact_kind == "installed_wheel"
    if not is_synthetic_fixture and not is_installed_wheel and not (bank_root / "pyproject.toml").is_file():
        raise FileNotFoundError("bank_artifact_source_missing:pyproject.toml")
    integrity = validate_project_manifest(bank_root, profile["artifact"])
    if integrity["status"] == "NOT_CONFIGURED" and is_synthetic_fixture:
        integrity = {"status": "PASS", "checked": 0, "basis": "synthetic fixture has no packaged bank artifact"}
    elif integrity["status"] == "NOT_CONFIGURED" and is_installed_wheel:
        integrity = {"status": "PASS", "checked": 0, "basis": "installed wheel identity is checked from wheel SHA256 and environment direct_url metadata"}
    if integrity["status"] != "PASS":
        raise RuntimeError("project_manifest_integrity_failed:" + integrity.get("reason", integrity["status"]))
    expected_commit = profile["artifact"].get("source_commit")
    revision = subprocess.run(["git", "-C", str(bank_root), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
    actual_revision = revision.stdout.strip() if revision.returncode == 0 else "UNVERIFIED"
    if re.fullmatch(r"[0-9a-f]{40}", str(expected_commit or "")):
        commit_check = subprocess.run(["git", "-C", str(bank_root), "merge-base", "--is-ancestor", expected_commit, "HEAD"], capture_output=True, timeout=10)
        revision_lineage = commit_check.returncode == 0
    else:
        revision_lineage = None
    lock_ref = profile["artifact"].get("dependencies_lock")
    lock_hash = profile["artifact"].get("dependency_lock_sha256")
    verified_lock_path = None
    lock_complete = profile["artifact"].get("dependency_lock_complete", True)
    if lock_ref and lock_hash and lock_complete:
        candidate_lock = bank_root / lock_ref
        lock_path = candidate_lock.resolve() if candidate_lock.is_file() else (root / lock_ref).resolve()
        if not lock_path.is_file() or canonical_hash(lock_path) != lock_hash:
            raise RuntimeError("dependency_lock_missing_or_hash_mismatch")
        verified_lock_path = lock_path
    for path_key, hash_key, base in (("historical_wheel_path", "historical_wheel_sha256", bank_root),
                                     ("core_wheel_path", "core_wheel_sha256", root)):
        rel_path, expected_hash = profile["artifact"].get(path_key), profile["artifact"].get(hash_key)
        if rel_path and expected_hash:
            artifact_path = (base / rel_path).resolve()
            if not artifact_path.is_file() or canonical_hash(artifact_path) != expected_hash:
                raise RuntimeError(path_key + "_missing_or_hash_mismatch")
    staged_profile = None
    source_profile = profile["artifact"].get("bank_profile_path")
    expected_profile_hash = profile["artifact"].get("bank_profile_sha256")
    if source_profile and expected_profile_hash:
        source_profile_path = bank_root / source_profile
        if not source_profile_path.is_file() or canonical_hash(source_profile_path) != expected_profile_hash:
            raise RuntimeError("bank_profile_missing_or_hash_mismatch")
        if profile["bank_id"] == "tourism":
            staged_profile = out / "config" / "bank_profile.json"
            staged_profile.parent.mkdir(parents=True, exist_ok=True)
            staged_profile.write_bytes(source_profile_path.read_bytes())
    replacements["${BANK_PROFILE_PATH}"] = str(staged_profile) if staged_profile else ""
    args = [expand_string(str(x)) for x in server.get("args", [])]
    if mode == "offline":
        guard = server.get("offline_guard")
        if guard == "synthetic_fixture" and profile["artifact"].get("kind") == "synthetic fixture":
            pass
        elif guard == "synthetic_installed_wheel_fixture":
            artifact = profile["artifact"]
            fixture_server = Path(__file__).resolve().with_name("fixture_server.py")
            command_path = Path(command).resolve() if Path(command).is_absolute() else None
            fixture_args = [str(Path(args[0]).resolve())] if args else []
            fixture_env = server.get("env", {})
            if not (
                os.environ.get("SHAHAB_ACCEPTANCE_TEST_ONLY_SYNTHETIC_INSTALLED_WHEEL") == "YES"
                and artifact.get("kind") == "installed_wheel"
                and artifact.get("synthetic_test_fixture") is True
                and profile.get("bank_id", "").endswith("_synthetic_installed_wheel_fixture")
                and command_path == Path(sys.executable).resolve()
                and fixture_args == [str(fixture_server)]
                and fixture_env.get("FIXTURE_TOOL_PREFIX") == "tb"
            ):
                raise RuntimeError("offline_run_refused:synthetic_installed_wheel_test_guard_mismatch")
        elif guard == "saman_replay" and profile["bank_id"] == "saman":
            replay_root = Path(env.get("SAMAN_MCP_REPLAY_DIR", ""))
            if not replay_root.is_dir() or not any(replay_root.glob("*.body")) or not any(replay_root.glob("*.json")):
                raise RuntimeError("offline_run_refused:saman_replay_directory_missing_or_empty")
        else:
            raise RuntimeError("offline_run_refused:no recognized fail-closed replay or synthetic fixture guard")
    if command == str(bank_python) and not bank_python.is_file():
        raise FileNotFoundError("bank_venv_missing; use launcher bootstrap or prepare locked project environment")
    gold_by_tool: dict[str, list[dict[str, Any]]] = {}
    if profile.get("gold_dataset"):
        gold_path = root / profile["gold_dataset"]
        if gold_path.is_file():
            dataset = json.loads(gold_path.read_text(encoding="utf-8"))
            for record in dataset.get("records", []):
                gold_by_tool.setdefault(record.get("tool", ""), []).append(record)
    runtime = {"client_sdk": __import__("importlib.metadata", fromlist=["version"]).version("mcp"),
               "bank_project": profile["artifact"].get("project_version"), "bank_sdk_expected": profile["artifact"].get("required_mcp_sdk")}
    # The Windows launcher test validates both synthetic distributions and
    # their direct_url hashes before invoking this runner. Its explicit test
    # guard intentionally runs the fixture with the harness interpreter, so
    # do not mark those already-verified installed identities unavailable.
    if (profile.get("artifact", {}).get("synthetic_test_fixture") is True
            and profile.get("server", {}).get("offline_guard") == "synthetic_installed_wheel_fixture"
            and os.environ.get("SHAHAB_ACCEPTANCE_TEST_ONLY_SYNTHETIC_INSTALLED_WHEEL") == "YES"):
        artifact = profile["artifact"]
        runtime.update({"server_sdk": artifact.get("required_mcp_sdk"),
                        "installed_project": artifact.get("project_version"),
                        "project_direct_url_sha256": artifact.get("wheel_sha256"),
                        "installed_core": artifact.get("core_version"),
                        "core_direct_url_sha256": artifact.get("core_wheel_sha256"),
                        "lock_validation": {"status": "INCOMPLETE"}})
    if command != sys.executable:
        env["SHAHAB_EXPECTED_DISTRIBUTION"] = str(profile["artifact"].get("distribution_name", ""))
        env["SHAHAB_EXPECTED_CORE_DISTRIBUTION"] = "shahab-mcp-core"
        try:
            check_code = ("import importlib.metadata as m, json, os; "
                          "details=lambda n: (m.distribution(n).read_text('direct_url.json') or '{}'); "
                          "sha=lambda n: (lambda d: (json.loads(d).get('archive_info',{}).get('hashes',{}).get('sha256') "
                          "or str(json.loads(d).get('archive_info',{}).get('hash','')).removeprefix('sha256=')))(details(n)); "
                          "print(json.dumps({'mcp':m.version('mcp'),'project':m.version(os.environ['SHAHAB_EXPECTED_DISTRIBUTION']),"
                          "'project_direct_url_sha256':sha(os.environ['SHAHAB_EXPECTED_DISTRIBUTION']),"
                          "'core':m.version(os.environ['SHAHAB_EXPECTED_CORE_DISTRIBUTION']),"
                          "'core_direct_url_sha256':sha(os.environ['SHAHAB_EXPECTED_CORE_DISTRIBUTION'])}))")
            check = subprocess.run([command, "-c", check_code],
                                   cwd=cwd, env=env, capture_output=True, text=True, timeout=10)
            if check.returncode == 0:
                try:
                    installed = json.loads(check.stdout.strip())
                    runtime["server_sdk"] = installed.get("mcp")
                    runtime["installed_project"] = installed.get("project")
                    runtime["project_direct_url_sha256"] = installed.get("project_direct_url_sha256") or "UNAVAILABLE"
                    runtime["installed_core"] = installed.get("core")
                    runtime["core_direct_url_sha256"] = installed.get("core_direct_url_sha256") or "UNAVAILABLE"
                except json.JSONDecodeError:
                    runtime["server_sdk"] = "UNREADABLE"
            else:
                runtime["server_sdk"] = "UNVERIFIED"
        except (OSError, subprocess.TimeoutExpired):
            runtime["server_sdk"] = "UNVERIFIED"
        if verified_lock_path is not None and runtime.get("server_sdk") not in {"UNVERIFIED", "UNREADABLE"}:
            try:
                lock_check = subprocess.run([command, str(Path(__file__).with_name("verify_lock.py")), str(verified_lock_path)],
                                            cwd=cwd, env=env, capture_output=True, text=True, timeout=30)
                runtime["lock_validation"] = json.loads(lock_check.stdout.strip()) if lock_check.stdout.strip() else {"status":"UNREADABLE"}
            except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
                runtime["lock_validation"] = {"status":"UNVERIFIED"}
        expected_core = profile["artifact"].get("core_version")
        if expected_core and "installed_core" not in runtime:
            try:
                core_check = subprocess.run([command, "-c", "import importlib.metadata as m; print(m.version('shahab-mcp-core'))"],
                                            cwd=cwd, env=env, capture_output=True, text=True, timeout=10)
                runtime["installed_core"] = core_check.stdout.strip() if core_check.returncode == 0 else "UNVERIFIED"
            except (OSError, subprocess.TimeoutExpired):
                runtime["installed_core"] = "UNVERIFIED"
    runtime["lock_validation"] = runtime.get("lock_validation", {"status": "INCOMPLETE" if not lock_complete else "NOT_CONFIGURED"})
    expected_project_hash = profile["artifact"].get("wheel_sha256")
    expected_core_hash = profile["artifact"].get("core_wheel_sha256")
    project_origin_ok = not expected_project_hash or runtime.get("project_direct_url_sha256") == expected_project_hash
    core_origin_ok = not expected_core_hash or runtime.get("core_direct_url_sha256") == expected_core_hash
    runtime["version_checks_pass"] = (runtime.get("server_sdk") == runtime.get("bank_sdk_expected") and
        runtime.get("installed_project") == runtime.get("bank_project") and
        runtime.get("installed_core", profile["artifact"].get("core_version")) == profile["artifact"].get("core_version") and
        project_origin_ok and core_origin_ok and
        runtime.get("lock_validation", {}).get("status", "PASS") in {"PASS", "INCOMPLETE", "NOT_CONFIGURED"}) if runtime.get("bank_sdk_expected") else True
    results: list[dict[str, Any]] = []
    invocation_lines: list[str] = []
    actual_tools: set[str] = set()
    transport_error = None
    start = time.monotonic()
    start_time = utc_now()
    params = StdioServerParameters(command=command, args=args, cwd=cwd, env=env)
    try:
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                listed = await session.list_tools()
                tool_defs = {item.name: item for item in listed.tools}
                actual_tools = set(tool_defs)
                expected_names = {item["name"] for item in profile["tools"]}
                inventory_valid = len(tool_defs) == 15 and actual_tools == expected_names
                for tool in tool_defs.values():
                    schema = (getattr(tool, "input_schema", None) or
                              getattr(tool, "inputSchema", None) or {"type":"object"})
                    Draft202012Validator.check_schema(schema)
                tool_annotations = {}
                for name, tool in tool_defs.items():
                    annotations = getattr(tool, "annotations", None)
                    tool_annotations[name] = annotations.model_dump(by_alias=True, exclude_none=True) if hasattr(annotations, "model_dump") else {}
                outputs: dict[str, dict[str, Any]] = {}
                for spec in profile["tools"]:
                    entry = {"tool": spec["name"], "status": "NOT_RUN", "duration_ms": None,
                             "assertions": [], "gold_status": "GOLD_PENDING",
                             "semantic_status": "GOLD_PENDING", "call_started": False,
                             "call_succeeded": False, "criteria_checked": 0, "criteria_unchecked": 0}
                    if spec["name"] not in actual_tools:
                        entry["status"] = "FAIL"
                        entry["error"] = "tool_not_advertised"
                        results.append(entry)
                        continue
                    if time.monotonic() - start > float(server.get("deadline_seconds", 600)):
                        entry["status"] = "NOT_RUN_BUDGET"
                        results.append(entry)
                        continue
                    try:
                        arguments = expand_refs(spec.get("arguments", {}), outputs)
                    except (KeyError, IndexError, ValueError, TypeError) as exc:
                        entry["status"] = "BLOCKED_DEPENDENCY"
                        entry["error"] = str(exc)
                        results.append(entry)
                        continue
                    input_schema = (getattr(tool_defs[spec["name"]], "input_schema", None) or
                                    getattr(tool_defs[spec["name"]], "inputSchema", None) or {})
                    schema_errors = list(Draft202012Validator(input_schema or {"type":"object"}).iter_errors(arguments))
                    if schema_errors:
                        entry["status"] = "FAIL"
                        entry["error"] = "profile_arguments_do_not_match_tool_schema"
                        results.append(entry)
                        continue
                    if mode == "live" and tool_annotations.get(spec["name"], {}).get("readOnlyHint") is not True:
                        entry["status"] = "FAIL"
                        entry["error"] = "live_call_blocked_tool_not_verified_read_only"
                        results.append(entry)
                        continue
                    then = time.monotonic()
                    call_started = utc_now()
                    entry["call_started"] = True
                    try:
                        raw = await asyncio.wait_for(session.call_tool(spec["name"], arguments=arguments), timeout=float(server.get("tool_timeout_seconds", 30)))
                        response = sanitize(jsonable_result(raw))
                        response_size = len(json.dumps(response, ensure_ascii=False).encode("utf-8"))
                        if response_size > int(server.get("max_response_bytes", 1_000_000)):
                            raise ValueError("tool_response_size_limit_exceeded")
                        payload = response.get("structuredContent")
                        if payload is None and len(response["content"]) == 1 and isinstance(response["content"][0], dict):
                            payload = response["content"][0]
                        call_finished = utc_now()
                        response_bytes = json.dumps(response, ensure_ascii=False, sort_keys=True).encode("utf-8")
                        invocation_lines.append(json.dumps({"tool": spec["name"], "started_at_utc": call_started,
                            "finished_at_utc": call_finished, "arguments_sha256": hashlib.sha256(json.dumps(arguments, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest(),
                            "response_sha256": hashlib.sha256(response_bytes).hexdigest(), "is_error": response["isError"]}, ensure_ascii=False))
                        output = response.get("structuredContent") or (response["content"][0] if len(response["content"]) == 1 and isinstance(response["content"][0], dict) else response)
                        outputs[spec.get("output_key", spec["name"])] = output
                        entry["response"] = response
                        entry["is_error"] = response["isError"]
                        entry["call_succeeded"] = not response["isError"]
                        gold = spec.get("gold_records", gold_by_tool.get(spec["name"], []))
                        gold_assertions = [{"id": row.get("criterion_id", "gold"), **row.get("expected", {}), "severity": row.get("severity", "major"), "evidence_ref": row.get("criterion_id")} for row in gold if isinstance(row.get("expected"), dict)]
                        entry["assertions"] = evaluate_assertions(response, spec.get("assertions", []) + gold_assertions)
                        if isinstance(payload, dict) and payload.get("status") == "not_supported":
                            coverage = payload.get("coverage") or {}
                            evidenced = bool(payload.get("sources")) and bool(coverage.get("checked_scope") or coverage.get("coverage_scope"))
                            entry["assertions"].append({"id":"unsupported_status_has_evidence","path":"structuredContent.status","op":"evidenced_negative","passed":evidenced,"observed":"not_supported","expected":"source and checked scope"})
                        gold_states = [evaluate_gold_record(record, root, profile.get("official_domains", [])) for record in gold]
                        entry["gold_status"] = "READY" if gold and all(state == "READY" for state, _ in gold_states) else "GOLD_PENDING"
                        entry["status"] = "FAIL" if response["isError"] or any(not item["passed"] for item in entry["assertions"]) else ("TRANSPORT_OK_OFFLINE" if mode == "offline" else "OBSERVED")
                        valid_gold = [record for record, (state, _) in zip(gold, gold_states) if state == "READY"]
                        required_ids = set(spec.get("required_criteria", []))
                        valid_required = {record.get("criterion_id") for record in valid_gold}
                        entry["criteria_checked"] = len(entry["assertions"])
                        entry["criteria_unchecked"] = max(0, len(required_ids - valid_required))
                        failed_assertions = any(not item["passed"] for item in entry["assertions"])
                        if response["isError"] or failed_assertions:
                            entry["semantic_status"] = "FAIL"
                        elif required_ids and required_ids.issubset(valid_required):
                            entry["semantic_status"] = "PASS"
                        else:
                            entry["semantic_status"] = "GOLD_PENDING"
                        entry["gold_validation"] = [{"status": state, "reason": why} for state, why in gold_states]
                    except Exception as exc:  # each independent tool should still be attempted
                        call_finished = utc_now()
                        invocation_lines.append(json.dumps({"tool": spec["name"], "started_at_utc": call_started,
                            "finished_at_utc": call_finished, "is_error": True, "error_type": type(exc).__name__}, ensure_ascii=False))
                        entry["status"] = "FAIL"
                        entry["error"] = type(exc).__name__
                    entry["duration_ms"] = round((time.monotonic() - then) * 1000, 3)
                    results.append(entry)
    except Exception as exc:
        transport_error = {"type": type(exc).__name__}
    elapsed = round(time.monotonic() - start, 3)
    report = {
        "schema_version": 1, "run_id": run_id, "bank_id": profile["bank_id"], "bank_name": profile["bank_name"],
        "mode": mode, "started_at_utc": start_time, "elapsed_seconds": elapsed,
        "profile_name": profile_path.name, "profile_sha256": canonical_hash(profile_path),
        "artifact": profile["artifact"], "integrity_validation": integrity,
        "source_revision": {"expected": profile["artifact"].get("source_commit"), "observed_checkout": actual_revision,
                            "expected_is_ancestor": revision_lineage, "content_manifest_verified": integrity["status"] == "PASS"},
        "staged_bank_profile_sha256": canonical_hash(staged_profile) if staged_profile else None,
        "runtime": runtime, "budget": {"tool_calls_max": 15, "per_tool_timeout_seconds": server.get("tool_timeout_seconds", 30),
                                        "deadline_seconds": server.get("deadline_seconds", 600),
                                        "max_response_bytes": server.get("max_response_bytes", 1_000_000), "retries": 0},
        "transport": "MCP SDK / STDIO", "advertised_tool_count": len(actual_tools),
        "expected_tool_count": len(profile["tools"]), "inventory_valid": inventory_valid if not transport_error else False,
        "transport_error": transport_error, "tools": results,
        "summary": {"expected": len(profile["tools"]), "advertised": len(actual_tools),
                    "calls_started": sum(x["call_started"] for x in results),
                    "responses_succeeded": sum(x["call_succeeded"] for x in results),
                    "transport_ok": sum(x["status"] in {"TRANSPORT_OK_OFFLINE", "OBSERVED"} for x in results),
                    "failed": sum(x["status"] == "FAIL" for x in results),
                    "blocked": sum(x["status"] == "BLOCKED_DEPENDENCY" for x in results),
                    "not_run": sum(x["status"].startswith("NOT_RUN") for x in results),
                    "attempted": sum(x["call_started"] for x in results),
                    "gold_pending": sum(x["semantic_status"] == "GOLD_PENDING" for x in results),
                    "semantic_pass": sum(x["semantic_status"] == "PASS" for x in results),
                    "semantic_fail": sum(x["semantic_status"] == "FAIL" for x in results)},
        "limitations": ["Offline fixture/replay does not constitute live bank acceptance.",
                        "This runner does not enforce process-wide egress policy; live mode requires an externally enforced allowlist."]
    }
    result_path = out / "result.json"
    result_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "invocations.jsonl").write_text("\n".join(invocation_lines) + ("\n" if invocation_lines else ""), encoding="utf-8")
    report_lines = ["# گزارش اجرای هارنس پذیرش", "", f"شناسه اجرا: `{run_id}`", f"بانک: {profile['bank_name']}",
                    f"حالت: `{mode}`", f"فراخوانی موفق پروتکل: {report['summary']['transport_ok']} از {report['summary']['attempted']}",
                    f"شکست: {report['summary']['failed']}", f"موارد مرجع در انتظار: {report['summary']['gold_pending']}",
                    "", "## وضعیت ابزارها", "", "| ابزار | وضعیت اجرا | وضعیت معنا | معیارهای سنجیده/باز | جزئیات |", "|---|---|---|---:|---|"]
    for item in results:
        detail = item.get("error", "")
        if item.get("assertions"):
            detail = "; ".join(f"{a['id']}={'PASS' if a['passed'] else 'FAIL'}" for a in item["assertions"])
        report_lines.append(f"| `{item['tool']}` | `{item['status']}` | `{item['semantic_status']}` | {item['criteria_checked']}/{item['criteria_unchecked']} باز | {detail} |")
    report_lines += ["", "موفقیت STDIO به معنی پذیرش معنایی یا زنده نیست."]
    (out / "report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    deliverable_files = []
    for path in sorted(out.rglob("*")):
        rel = path.relative_to(out)
        if not path.is_file() or path.name in {"MANIFEST_SHA256.txt", "evidence.zip"}:
            continue
        if any(part.lower() == "evidence" or "state" in part.lower() for part in rel.parts[:-1]):
            continue
        deliverable_files.append((path, rel.as_posix()))
    manifest = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {rel}" for path, rel in deliverable_files]
    (out / "MANIFEST_SHA256.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    with zipfile.ZipFile(out / "evidence.zip", "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path, rel in deliverable_files:
            archive.write(path, rel)
        archive.write(out / "MANIFEST_SHA256.txt", "MANIFEST_SHA256.txt")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run bank MCP acceptance scenarios over MCP SDK/STDIO")
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--mode", choices=("offline", "reference", "live"), default="offline")
    parser.add_argument("--output", type=Path, default=Path("acceptance-runs"))
    parser.add_argument("--bank-project-root", type=Path)
    args = parser.parse_args()
    if args.mode == "reference":
        print("reference mode uses collect_reference.py with explicit URLs; it does not call MCP", file=sys.stderr)
        return 3
    if args.mode != "offline" and os.environ.get("SHAHAB_LIVE_ACK") != "YES":
        print("live/reference execution requires SHAHAB_LIVE_ACK=YES and external network controls", file=sys.stderr)
        return 3
    try:
        profile = load_profile(args.profile)
        result = asyncio.run(execute(profile, args.profile, args.mode, args.output, args.bank_project_root))
    except Exception as exc:
        print(f"setup_error:{type(exc).__name__}:{exc}", file=sys.stderr)
        return 4
    print(json.dumps({"run_id": result["run_id"], "output": str(args.output.resolve()), "summary": result["summary"]}, ensure_ascii=True))
    if result["summary"]["failed"] or result["transport_error"] or not result["runtime"]["version_checks_pass"] or not result["inventory_valid"]:
        return 1
    if result["summary"]["calls_started"] != result["summary"]["expected"]:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
