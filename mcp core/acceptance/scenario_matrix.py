"""Build a provenance-pinned 45-contract / 225-scenario G03 matrix.

No bank process is started. Contracts are read from the pinned Saman source
capture, the pinned Core 0.2.4 wheel used by Tourism PR3, or marked unavailable.
"""
from __future__ import annotations

import ast
import csv
import hashlib
import json
import os
import re
import sys
import types
import zipfile
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
ACCEPTANCE = Path(__file__).resolve().parent
PLAN_PATH = ACCEPTANCE / "TOOL_ACCEPTANCE_PLAN.json"
BASELINES = ("saman", "tourism", "tourism_0_2_8")
CLASSES = ("valid_smoke", "invalid_input", "empty_result", "pagination", "dependent_call")
SAMAN_SOURCE_COMMIT = "d7ad683cb29246ac12710976fcdc8b460cef7bab"
TOURISM_PR3_COMMIT = "59768dd94d186ee09b270f7a95525f74644cd3f8"
TOURISM_PYPROJECT_SHA = "d857a67741aea2c13cb154e05bb2c20e99ca50c8"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _module_from_wheel(wheel: Path, module_path: str, name: str) -> types.ModuleType:
    with zipfile.ZipFile(wheel) as archive:
        code = compile(archive.read(module_path), f"{wheel.name}:{module_path}", "exec")
    module = types.ModuleType(name)
    sys.modules[name] = module
    exec(code, module.__dict__)
    return module


def _mcp_response_schema_from_saman(source: Path) -> dict:
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "MCPResponse")
    props: dict[str, Any] = {}
    required: list[str] = []
    for field in node.body:
        if not isinstance(field, ast.AnnAssign) or not isinstance(field.target, ast.Name):
            continue
        name = field.target.id
        ann = ast.unparse(field.annotation)
        if ann.startswith("Literal["):
            vals = re.findall(r"['\"]([^'\"]+)['\"]", ann)
            schema = {"type": "string", "enum": vals}
        elif ann.startswith("list["):
            schema = {"type": "array", "items": {"type": "object" if "dict" in ann else "string"}}
        elif ann.startswith("dict["):
            schema = {"type": "object"}
        elif ann.endswith("| None") or ann.startswith("Optional["):
            base = ann.split("|")[0].strip()
            schema = {"anyOf": [{"type": "object" if base.startswith("dict[") else "string"}, {"type": "null"}]}
        elif ann == "Any":
            schema = {}
        else:
            schema = {"type": "string"}
        props[name] = schema
        if field.value is None:
            required.append(name)
    return {"type": "object", "properties": props, "required": required}


def _saman_contracts(plan: dict) -> tuple[dict[str, dict], dict[str, str], dict]:
    report_path = ACCEPTANCE / "../.." / "saman-mcp/reports/profile_acceptance_g2_online.json"
    server_path = ROOT / "saman-mcp/src/saman_mcp/server.py"
    manifest_path = ROOT / "saman-mcp/PROJECT_FILE_MANIFEST.csv"
    profile_path = ACCEPTANCE / "profiles/saman.json"
    report_bytes, server_bytes, manifest_bytes, profile_bytes = (
        report_path.resolve().read_bytes(), server_path.read_bytes(), manifest_path.read_bytes(), profile_path.read_bytes())
    manifest = {row["relative_path"]: row["sha256"] for row in csv.DictReader(manifest_bytes.decode("utf-8-sig").splitlines())}
    server_hash = sha(server_bytes)
    if manifest.get("src/saman_mcp/server.py") != server_hash:
        raise ValueError("saman_source_manifest_mismatch")
    report = json.loads(report_bytes)
    captured = {row["name"]: row["schema"] for row in report.get("tools", [])}
    source_tree = ast.parse(server_bytes.decode("utf-8-sig"))
    source_tools = {node.name: node for node in source_tree.body if isinstance(node, ast.FunctionDef) and node.name.startswith("sb_")}
    rows = plan["banks"]["saman"]["tools"]
    if len(captured) != 15 or len(source_tools) != 15:
        raise ValueError("saman_tool_schema_inventory_not_15")
    response_schema = _mcp_response_schema_from_saman(server_path)
    contracts = {}
    for row in rows:
        name = row["tool_name"]
        short = name.removeprefix("sb_")
        node = source_tools.get(name)
        schema = captured.get(name)
        if node is None or not isinstance(schema, dict):
            raise ValueError(f"saman_schema_missing:{name}")
        params = [x.arg for x in node.args.args if x.arg not in {"self", "cls"}]
        if set(params) != set(schema.get("properties", {})):
            raise ValueError(f"saman_schema_source_parameter_mismatch:{name}")
        defaults = [ast.unparse(x) for x in node.args.defaults]
        required_from_source = set(params[:len(params) - len(defaults)])
        if required_from_source != set(schema.get("required", [])):
            raise ValueError(f"saman_schema_required_source_mismatch:{name}")
        contracts[name] = {"tool_name": name, "logical_tool": row["logical_tool"],
            "input_schema": schema, "output_schema": response_schema,
            "source": {"kind": "runtime_tools_list_capture_plus_source_crosscheck", "ref": SAMAN_SOURCE_COMMIT,
                "code_path": "saman-mcp/src/saman_mcp/server.py", "code_sha256": server_hash,
                "manifest_path": "saman-mcp/PROJECT_FILE_MANIFEST.csv", "manifest_sha256": sha(manifest_bytes),
                "schema_capture_path": "saman-mcp/reports/profile_acceptance_g2_online.json",
                "schema_capture_sha256": sha(report_bytes), "profile_sha256": sha(profile_bytes)}}
    hashes = {"saman_server": server_hash, "saman_manifest": sha(manifest_bytes),
              "saman_schema_capture": sha(report_bytes), "saman_profile": sha(profile_bytes)}
    return contracts, hashes, response_schema


def _core_024_contracts(plan: dict) -> tuple[dict[str, dict], dict[str, str], dict]:
    wheel = ROOT / "mcp core/dist/shahab_mcp_core-0.2.4-py3-none-any.whl"
    wheel_bytes = wheel.read_bytes()
    wheel_hash = sha(wheel_bytes)
    expected = plan["banks"]["tourism"]["artifact"].get("core_wheel_sha256")
    if expected != wheel_hash:
        raise ValueError("tourism_core_024_wheel_sha_mismatch")
    with zipfile.ZipFile(wheel) as archive:
        metadata_name = next(n for n in archive.namelist() if n.endswith(".dist-info/METADATA"))
        metadata = archive.read(metadata_name).decode("utf-8")
        contracts_bytes = archive.read("shahab_mcp_core/contracts.py")
        models_bytes = archive.read("shahab_mcp_core/models.py")
        catalog_bytes = archive.read("shahab_mcp_core/catalog.py")
        content_bytes = archive.read("shahab_mcp_core/content.py")
    if "Version: 0.2.4" not in metadata or "Name: shahab-mcp-core" not in metadata:
        raise ValueError("tourism_core_024_metadata_mismatch")
    tmp_contract = types.ModuleType("_g03_contracts_024")
    sys.modules[tmp_contract.__name__] = tmp_contract
    exec(compile(contracts_bytes, "core-0.2.4:contracts.py", "exec"), tmp_contract.__dict__)
    tmp_model = types.ModuleType("_g03_models_024")
    sys.modules[tmp_model.__name__] = tmp_model
    exec(compile(models_bytes, "core-0.2.4:models.py", "exec"), tmp_model.__dict__)
    schemas = {spec.name: spec.json_schema() for spec in tmp_contract.TOOLS}
    output_schema = tmp_model.MCPResponse.model_json_schema()
    pyproject_sha = TOURISM_PYPROJECT_SHA
    contracts = {}
    for row in plan["banks"]["tourism"]["tools"]:
        name = row["tool_name"].removeprefix("tb_")
        if name not in schemas:
            raise ValueError(f"core_024_contract_missing:{name}")
        tool_name = row["tool_name"]
        contracts[tool_name] = {"tool_name": tool_name, "logical_tool": row["logical_tool"],
            "input_schema": schemas[name], "output_schema": output_schema,
            "source": {"kind": "pinned_core_wheel_used_by_tourism_distribution", "ref": TOURISM_PR3_COMMIT,
                "pyproject_path": "Gardeshgari-MCP/pyproject.toml", "pyproject_blob_sha": pyproject_sha,
                "dependency": "shahab-mcp-core==0.2.4", "core_wheel_path": "mcp core/dist/shahab_mcp_core-0.2.4-py3-none-any.whl",
                "core_wheel_sha256": wheel_hash, "contracts_sha256": sha(contracts_bytes),
                "models_sha256": sha(models_bytes), "pagination_sources": {
                    "catalog.py": sha(catalog_bytes), "content.py": sha(content_bytes)}}}
    hashes = {"tourism_pr3_pyproject_blob": pyproject_sha, "core_024_wheel": wheel_hash,
              "core_024_contracts": sha(contracts_bytes), "core_024_models": sha(models_bytes),
              "core_024_catalog": sha(catalog_bytes), "core_024_content": sha(content_bytes)}
    return contracts, hashes, output_schema


def load_contracts(plan: dict | None = None, owner_contract_path: Path | None = None) -> tuple[dict[str, dict[str, dict]], dict[str, str]]:
    plan = plan or json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    saman, sh, saman_output = _saman_contracts(plan)
    tourism, th, tourism_output = _core_024_contracts(plan)
    rows_028 = {}
    profile_bytes = (ACCEPTANCE / "profiles/tourism-0.2.8.json").read_bytes()
    for row in plan["banks"]["tourism_0_2_8"]["tools"]:
        name = row["tool_name"]
        rows_028[name] = {"tool_name": name, "logical_tool": row["logical_tool"],
            "input_schema": None, "output_schema": None,
            "status": "BLOCKED_CONTRACT", "missing": [
                "exact Tourism 0.2.8 package source or installed tools/list inputSchema capture",
                "shahab-mcp-core 0.2.3 Wheel/source needed to pin exact tool and response schemas"],
            "source": {"kind": "contract_not_present_in_checkout", "profile_path": "profiles/tourism-0.2.8.json",
                "profile_sha256": sha(profile_bytes), "required_project_version": "0.2.8", "required_core_version": "0.2.3",
                "historical_wheel_recorded_sha256": plan["banks"]["tourism_0_2_8"]["artifact"].get("core_wheel_sha256")}}
    hashes = {**sh, **th, "tourism_0_2_8_profile": sha(profile_bytes)}
    imported_path = str(owner_contract_path) if owner_contract_path else os.environ.get("SHAHAB_OWNER_TOURISM_0_2_8_CONTRACT")
    if imported_path:
        from contract_capture import validate_capture
        capture_profile = ACCEPTANCE / "profiles/tourism-0.2.8.json"
        validated = validate_capture(Path(imported_path), capture_profile)
        capture = validated["capture"]
        if capture.get("capture_kind") != "owner_tools_list" or capture.get("tool_calls") != 0:
            raise ValueError("owner_contract_must_be_read_only_tools_list_capture")
        hashes["tourism_0_2_8_runtime_contract"] = validated["contract_sha256"]
        by_name = {item["name"]: item for item in capture["tools"]}
        for row in rows_028.values():
            observed = by_name[row["tool_name"]]
            row["input_schema"] = observed["inputSchema"]
            row["output_schema"] = observed.get("outputSchema")
            row["status"] = "RUNTIME_CONTRACT_IMPORTED"
            row["missing"] = ([] if row["output_schema"] else ["outputSchema_not_advertised; dependent output selectors remain unverified"])
            row["source"] = {"kind": "owner_tools_list_capture", "contract_sha256": validated["contract_sha256"],
                "capture_profile_sha256": capture["profile_sha256"], "capture_time_utc": capture["captured_at_utc"],
                "protocol_version": capture.get("protocol_version"), "tool_name": row["tool_name"]}
    hashes["mcp_response_contract_saman"] = sha(json.dumps(saman_output, ensure_ascii=False, sort_keys=True).encode())
    hashes["mcp_response_contract_tourism"] = sha(json.dumps(tourism_output, ensure_ascii=False, sort_keys=True).encode())
    return {"saman": saman, "tourism": tourism, "tourism_0_2_8": rows_028}, hashes


def _ref_paths(value: Any) -> list[str]:
    found = []
    if isinstance(value, dict):
        if set(value) == {"$ref"} and isinstance(value["$ref"], str):
            found.append(value["$ref"])
        else:
            for v in value.values(): found.extend(_ref_paths(v))
    elif isinstance(value, list):
        for v in value: found.extend(_ref_paths(v))
    return found


def _placeholder_refs(value: Any) -> Any:
    if isinstance(value, dict):
        if set(value) == {"$ref"}: return "fixture-id"
        return {k: _placeholder_refs(v) for k, v in value.items()}
    if isinstance(value, list): return [_placeholder_refs(v) for v in value]
    return value


def _invalid_case(schema: dict, args: dict) -> tuple[dict | None, str | None]:
    props = schema.get("properties", {})
    required = schema.get("required", [])
    if required:
        bad = dict(_placeholder_refs(args)); bad.pop(required[0], None)
        return bad, f"omit_required:{required[0]}"
    if props:
        key, spec = next(iter(props.items()))
        bad = dict(_placeholder_refs(args))
        bad[key] = [] if "string" in json.dumps(spec) else "__wrong_type__"
        return bad, f"wrong_type:{key}"
    if schema.get("additionalProperties") is False:
        return {"__unexpected__": "x"}, "forbidden_extra_property"
    return None, "schema_declares_no_invalid_input"


def _pagination_supported(schema: dict, source: dict) -> tuple[bool, str]:
    props = schema.get("properties", {})
    if "page_token" not in props or "limit" not in props:
        return False, "input_schema_lacks_page_token_or_limit"
    # The source contains the tool-specific next-cursor field, not just the input knob.
    if source.get("pagination_source_sha256"):
        return True, "input_and_tool_output_cursor_source_pinned"
    return False, "input_has_page_token_but_tool_specific_next_page_token_output_not_pinned"


def build_matrix(owner_contract_path: Path | None = None) -> dict:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    profiles = {base: json.loads((ACCEPTANCE / plan["banks"][base]["profile"]).read_text(encoding="utf-8")) for base in BASELINES}
    contracts, hashes = load_contracts(plan, owner_contract_path)
    scenario_rows, contract_rows = [], []
    for baseline in BASELINES:
        bank = plan["banks"][baseline]
        profile = profiles[baseline]
        profile_tools = {t["name"]: t for t in profile["tools"]}
        output_tools = {t.get("output_key"): t["name"] for t in profile["tools"] if t.get("output_key")}

        def dependency_chain(tool_name: str, seen: set[str] | None = None) -> set[str]:
            seen = set() if seen is None else seen
            if tool_name in seen:
                raise ValueError(f"dependency_cycle:{baseline}:{tool_name}")
            seen.add(tool_name)
            current = profile_tools[tool_name]
            for path in _ref_paths(current.get("arguments", {})):
                alias = path.split(".", 1)[0]
                upstream = output_tools.get(alias)
                if not upstream:
                    raise ValueError(f"dependency_output_key_missing:{baseline}:{path}")
                dependency_chain(upstream, seen)
            return seen

        for tool_plan in bank["tools"]:
            name = tool_plan["tool_name"]
            contract = contracts[baseline][name]
            tool_profile = profile_tools[name]
            contract_rows.append({"baseline": baseline, **contract})
            schema = contract.get("input_schema")
            args = tool_profile.get("arguments", {})
            refs = _ref_paths(args)
            if schema is not None:
                sample = _placeholder_refs(args)
                sample_valid = Draft202012Validator(schema).is_valid(sample)
            else:
                sample_valid = False
            source = contract.get("source", {})
            if baseline == "saman":
                code = (ROOT / "saman-mcp/src/saman_mcp/server.py").read_text(encoding="utf-8-sig")
                pagination_pinned = f"def {name}(" in code and "next_page_token" in code[code.index(f"def {name}("):code.find("\ndef ", code.index(f"def {name}(")+1) if "\ndef " in code[code.index(f"def {name}(")+1:] else None]
                if pagination_pinned: source["pagination_source_sha256"] = source["code_sha256"]
            elif baseline == "tourism":
                with zipfile.ZipFile(ROOT / "mcp core/dist/shahab_mcp_core-0.2.4-py3-none-any.whl") as z:
                    short = name.removeprefix("tb_")
                    source_texts = [z.read(f"shahab_mcp_core/{mod}.py").decode("utf-8") for mod in ("catalog", "content")]
                # Function-level evidence comes from exact wheel modules, scoped to the named handler.
                for mod_text in source_texts:
                    match = re.search(rf"(?s)def _{re.escape(short)}\b.*?(?=\n    def |\nclass |\Z)", mod_text)
                    if match and "next_page_token" in match.group(0):
                        source["pagination_source_sha256"] = sha(match.group(0).encode())
            for cls in CLASSES:
                row = {"scenario_id": f"{baseline}:{cls}:{tool_plan.get('logical_tool')}", "baseline": baseline,
                       "tool": name, "logical_tool": tool_plan.get("logical_tool"), "scenario_class": cls,
                       "output_key": tool_profile.get("output_key"),
                       "criteria_ids": [c.get("id") for c in tool_plan.get("g03_criteria", [])],
                       "arguments_template": args, "dependencies": refs,
                       "expected": None, "status": None, "reason": None, "call_budget": 1}
                if contract.get("status") == "BLOCKED_CONTRACT":
                    row.update(status="BLOCKED_CONTRACT", reason="missing_exact_input_and_output_contract: " + "; ".join(contract["missing"]))
                elif cls == "valid_smoke":
                    if not sample_valid:
                        row.update(status="BLOCKED_INPUT", reason="profile_arguments_do_not_validate_against_pinned_input_schema_after_typed_ref_placeholder")
                    else:
                        row.update(status="READY", reason="arguments validate against pinned input schema; typed refs are resolved at runtime" if refs else "profile arguments validate against pinned input schema",
                                   expected={"response_envelope": "MCPResponse", "semantic": "GOLD_PENDING"})
                elif cls == "invalid_input":
                    bad, why = _invalid_case(schema, args)
                    if bad is None:
                        row.update(status="NOT_APPLICABLE", reason=why)
                    else:
                        row.update(status="READY", reason=why, test_arguments=bad,
                                   expected={"rejection": "controlled schema/input rejection; no process crash", "semantic": "GOLD_PENDING"})
                elif cls == "empty_result":
                    row.update(status="READY", reason="synthetic fixture empty dataset; checks response envelope and empty result shape only; makes no claim that bank data is absent",
                               expected={"fixture_assertion": "not_found_or_empty_response_shape", "semantic": "GOLD_PENDING"})
                elif cls == "pagination":
                    supported, why = _pagination_supported(schema, source)
                    row.update(status="READY" if supported else ("BLOCKED_CONTRACT" if "but_tool_specific" in why else "NOT_APPLICABLE"),
                               reason=why, call_budget=2 if supported else 0,
                               expected={"fixture_assertion": "two non-overlapping pages; next cursor consumed once; final cursor stops"} if supported else None)
                elif cls == "dependent_call":
                    if not refs:
                        row.update(status="NOT_APPLICABLE", reason="plan relationship is none; no dependent identifier is declared")
                    elif contract.get("status") == "RUNTIME_CONTRACT_IMPORTED" and not contract.get("output_schema"):
                        row.update(status="BLOCKED_DEPENDENCY", reason="tools_list_did_not_advertise_output_schema; observed same-run selector not yet validated")
                    else:
                        chain_tools = sorted(dependency_chain(name), key=lambda x: list(profile_tools).index(x))
                        row.update(status="READY", reason="conditional: resolves declared same-baseline upstream selector; downstream skipped if absent or wrong type",
                                   dependency_chain=chain_tools, call_budget=len(chain_tools),
                                   expected={"dependency": "same-run same-baseline typed identifier", "failure_propagation": "no downstream call"})
                scenario_rows.append(row)
    counts = {status: sum(r["status"] == status for r in scenario_rows)
              for status in ("READY", "NOT_APPLICABLE", "BLOCKED_CONTRACT", "BLOCKED_INPUT", "BLOCKED_DEPENDENCY")}
    criteria_catalog = {}
    for bank in plan["banks"].values():
        for tool in bank.get("tools", []):
            for criterion in tool.get("g03_criteria", []):
                criteria_catalog[criterion["id"]] = criterion
    by_baseline_class = {}
    for b in BASELINES:
        by_baseline_class[b] = {}
        for c in CLASSES:
            rows = [r for r in scenario_rows if r["baseline"] == b and r["scenario_class"] == c]
            by_baseline_class[b][c] = {s: sum(r["status"] == s for r in rows) for s in counts}
    body = {"schema_version": 1, "plan_version": plan.get("schema_version"), "baselines": list(BASELINES),
            "classes": list(CLASSES), "contract_rows": len(contract_rows), "scenario_rows": len(scenario_rows),
            "criteria_catalog": dict(sorted(criteria_catalog.items())),
            "contract_source_hashes": hashes, "contracts": contract_rows, "scenarios": scenario_rows,
            "counts": counts, "by_baseline_class": by_baseline_class,
            "policy": {"no_live_or_reference_calls": True, "real_gold_created": 0,
                       "source_or_runtime_contract_required": True, "blocked_is_not_bank_failure": True}}
    body["matrix_sha256"] = sha(json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
    return body


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--owner-contract", type=Path)
    args = parser.parse_args()
    if args.owner_contract:
        os.environ["SHAHAB_OWNER_TOURISM_0_2_8_CONTRACT"] = str(args.owner_contract.resolve())
    matrix = build_matrix(args.owner_contract)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(matrix, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"matrix_sha256": matrix["matrix_sha256"], "contract_rows": matrix["contract_rows"],
                      "scenario_rows": matrix["scenario_rows"], "counts": matrix["counts"]}, ensure_ascii=False))
