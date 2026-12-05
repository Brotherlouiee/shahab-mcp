"""Synthetic MCP server used only by the acceptance harness tests."""
from __future__ import annotations

import os
import time
import json
import inspect
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

try:
    from pydantic import Field
except ImportError:  # Existing fixture-only tests do not need constrained fields.
    Field = None

try:  # MCP SDK 2.x renamed FastMCP and moved its import path.
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # Keep local compatibility with existing SDK 1.x environments.
    from mcp.server.fastmcp import FastMCP

mcp = FastMCP("synthetic-bank-acceptance-fixture")
SUFFIXES = ("sitemap", "categories", "list_pages", "read_page", "services", "service_details",
            "search", "documents", "read_document", "digital_systems", "contact", "branches",
            "news", "rss", "faq")


def make_tool(suffix: str):
    def tool(query: str = ""):
        if os.environ.get("FIXTURE_DELAY_TOOL") == suffix:
            time.sleep(float(os.environ.get("FIXTURE_DELAY_SECONDS", "1")))
        if os.environ.get("FIXTURE_FAIL_TOOL") == suffix and os.environ.get("FIXTURE_FAIL_SCENARIO_CLASS", "valid_smoke") == os.environ.get("FIXTURE_SCENARIO_CLASS", "valid_smoke"):
            raise RuntimeError("synthetic failure for isolated-tool resilience")
        if os.environ.get("FIXTURE_UNSUPPORTED") == suffix:
            return {"status": "not_supported", "data": [], "sources": [], "coverage": {}, "warnings": []}
        return {"status": "ok", "data": {"tool": suffix, "text": "سلام بانک آزمایشی", "items": [{"id": "fixture-1"}], "run_id": os.environ.get("SHAHAB_RUN_ID")},
                "sources": [{"url": "https://example.invalid/synthetic", "freshness": "offline"}],
                "freshness": "offline", "echo": query}
    tool.__name__ = "fx_" + suffix
    tool.__doc__ = "Synthetic offline fixture; contains no real bank data."
    return tool


def _python_type(schema: dict):
    options = schema.get("anyOf") or schema.get("oneOf") or []
    non_null = [item for item in options if item.get("type") != "null"]
    base = non_null[0] if non_null else schema
    type_name = base.get("type", "string")
    py_type = {"integer": int, "number": float, "boolean": bool, "object": dict,
               "array": list, "string": str}.get(type_name, Any)
    if base.get("enum"):
        py_type = Literal[tuple(base["enum"])]
    constraints = {}
    if "minimum" in base: constraints["ge"] = base["minimum"]
    if "maximum" in base: constraints["le"] = base["maximum"]
    if constraints and Field is not None and py_type in (int, float):
        py_type = Annotated[py_type, Field(**constraints)]
    if options and any(item.get("type") == "null" for item in options):
        py_type = py_type | None
    return py_type


def make_contract_tool(full_name: str, suffix: str, schema: dict):
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    parameters, annotations = [], {}
    for key, spec in properties.items():
        default = inspect.Parameter.empty if key in required else spec.get("default", None)
        parameters.append(inspect.Parameter(key, inspect.Parameter.KEYWORD_ONLY,
                                            default=default, annotation=_python_type(spec)))
        annotations[key] = _python_type(spec)
    signature = inspect.Signature(parameters)

    async def tool(**kwargs):
        if os.environ.get("FIXTURE_DELAY_TOOL") == suffix:
            time.sleep(float(os.environ.get("FIXTURE_DELAY_SECONDS", "1")))
        if os.environ.get("FIXTURE_FAIL_TOOL") == suffix and os.environ.get("FIXTURE_FAIL_SCENARIO_CLASS", "valid_smoke") == os.environ.get("FIXTURE_SCENARIO_CLASS", "valid_smoke"):
            raise RuntimeError("synthetic failure for isolated-tool resilience")
        if os.environ.get("FIXTURE_UNSUPPORTED") == suffix:
            return {"status": "not_supported", "data": [], "sources": [], "coverage": {}, "warnings": []}
        mode = os.environ.get("FIXTURE_SCENARIO_CLASS", "valid_smoke")
        values = {"sitemap": {"nodes": [{"node_id": "fixture-node"}], "next_page_token": None},
                  "categories": {"categories": [{"category_id": "fixture-category"}]},
                  "list_pages": {"pages": [{"page_id": "fixture-page", "category_id": "fixture-category"}], "next_page_token": None},
                  "services": {"services": [{"service_id": "fixture-service"}], "next_page_token": None},
                  "documents": {"documents": [{"document_id": "fixture-document"}]},
                  "rss": {"feeds": [{"feed_id": "fixture-feed"}]}}
        if mode == "empty_result":
            data = {"items": [], "categories": [], "pages": [], "services": [], "documents": [], "feeds": [], "next_page_token": None}
            status = "not_found"
        elif mode == "pagination" and "page_token" in kwargs:
            if kwargs.get("page_token") in (None, "", "0"):
                data = {"items": [{"id": suffix + "-page-1"}], "next_page_token": "fixture-page-2"}
            elif kwargs.get("page_token") == "fixture-page-2":
                data = {"items": [{"id": suffix + "-page-2"}], "next_page_token": None}
            else:
                data = {"items": [], "next_page_token": None}
            status = "ok"
        else:
            data = values.get(suffix, {"items": [{"id": "fixture-" + suffix}]})
            if "page_token" in kwargs:
                data = {**data, "next_page_token": None}
            status = "ok"
        now = datetime.now(timezone.utc).isoformat()
        return {"status": status, "data": data,
                "sources": [{"url": "https://example.invalid/synthetic", "freshness": "offline"}],
                "observed_at": now, "freshness": "offline",
                "warnings": [], "coverage": {"fixture_only": True}}

    tool.__name__ = full_name
    tool.__doc__ = "Synthetic offline fixture driven by a pinned input contract; no bank data."
    tool.__signature__ = signature.replace(return_annotation=dict[str, Any])
    tool.__annotations__ = {**annotations, "return": dict[str, Any]}
    return tool


PREFIX = os.environ.get("FIXTURE_TOOL_PREFIX", "fx")
contract_path = os.environ.get("FIXTURE_INPUT_SCHEMAS_PATH")
if contract_path:
    schemas = json.loads(open(contract_path, encoding="utf-8").read())
    for _name, _schema in schemas.items():
        _suffix = _name.split("_", 1)[-1]
        _handler = make_contract_tool(_name, _suffix, _schema)
        if hasattr(mcp, "add_tool"):
            mcp.add_tool(_handler, name=_name, description="Synthetic offline fixture driven by pinned contract", structured_output=True)
        else:
            mcp.tool(name=_name, description="Synthetic offline fixture driven by pinned contract")(_handler)
else:
    for _suffix in SUFFIXES:
        mcp.tool(name=PREFIX + "_" + _suffix, description="Synthetic offline acceptance fixture")(make_tool(_suffix))


if __name__ == "__main__":
    mcp.run(transport="stdio")
