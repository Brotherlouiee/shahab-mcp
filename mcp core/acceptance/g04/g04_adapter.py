"""Bank-agnostic MCP/STDIO transport adapter for G04."""
from __future__ import annotations

import asyncio
import inspect
import json
import time
from contextlib import AsyncExitStack
from datetime import datetime, timezone
from typing import Any


class AdapterError(RuntimeError):
    pass


def _dump(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", by_alias=True, exclude_none=False)
    if isinstance(value, dict):
        return {str(k): _dump(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_dump(v) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


class MCPStdioAdapter:
    """Generic SDK adapter. It knows transport and aliases, never bank questions."""

    def __init__(self, *, command: str, args: list[str], cwd: str | None,
                 env: dict[str, str], tool_aliases: dict[str, str],
                 expected_contract: dict[str, dict] | None = None):
        self.command, self.args, self.cwd, self.env = command, args, cwd, env
        self.tool_aliases = dict(tool_aliases)
        self.expected_contract = expected_contract or {}
        self._stack: AsyncExitStack | None = None
        self._session = None
        self.protocol_version = None
        self.tools: dict[str, dict] = {}

    async def start(self) -> dict:
        from mcp import ClientSession
        from mcp.client.stdio import StdioServerParameters, stdio_client
        from mcp.types import PaginatedRequestParams

        self._stack = AsyncExitStack()
        await self._stack.__aenter__()
        try:
            params = StdioServerParameters(command=self.command, args=self.args,
                                           cwd=self.cwd, env=self.env)
            read, write = await self._stack.enter_async_context(stdio_client(params))
            self._session = await self._stack.enter_async_context(ClientSession(read, write))
            initialized = await asyncio.wait_for(self._session.initialize(), timeout=30)
            self.protocol_version = getattr(initialized, "protocolVersion", None) or getattr(initialized, "protocol_version", None)
            observed: dict[str, dict] = {}
            cursor = None
            cursors = set()
            for _ in range(4):
                method = self._session.list_tools
                if "cursor" in inspect.signature(method).parameters:
                    response = await asyncio.wait_for(method(cursor=cursor), timeout=30)
                else:
                    response = await asyncio.wait_for(method(params=PaginatedRequestParams(cursor=cursor)), timeout=30)
                for tool in response.tools:
                    name = str(tool.name)
                    if name in observed:
                        raise AdapterError("duplicate_tools_list_name:" + name)
                    annotations = getattr(tool, "annotations", None)
                    annotations = _dump(annotations) if annotations is not None else {}
                    row = {"name": name,
                           "inputSchema": getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None),
                           "outputSchema": getattr(tool, "outputSchema", None) or getattr(tool, "output_schema", None),
                           "annotations": annotations,
                           "description": getattr(tool, "description", None)}
                    if not isinstance(row["inputSchema"], dict):
                        raise AdapterError("tool_input_schema_missing:" + name)
                    observed[name] = row
                cursor = getattr(response, "nextCursor", None) or getattr(response, "next_cursor", None)
                if not cursor:
                    break
                if cursor in cursors:
                    raise AdapterError("tools_list_cursor_cycle")
                cursors.add(cursor)
            else:
                raise AdapterError("tools_list_page_cap_exceeded")
            if set(observed) != set(self.tool_aliases.values()) or len(observed) != len(self.tool_aliases):
                raise AdapterError("tools_list_inventory_mismatch")
            for name, expected in self.expected_contract.items():
                if name not in observed or observed[name]["inputSchema"] != expected.get("inputSchema"):
                    raise AdapterError("runtime_contract_input_schema_mismatch:" + name)
                if expected.get("outputSchema_status") == "ADVERTISED" and observed[name]["outputSchema"] != expected.get("outputSchema"):
                    raise AdapterError("runtime_contract_output_schema_mismatch:" + name)
                if observed[name]["annotations"].get("readOnlyHint") is not True:
                    raise AdapterError("live_tool_not_verified_read_only:" + name)
            self.tools = observed
            return {"protocol_version": self.protocol_version,
                    "tools": observed, "tool_names": sorted(observed)}
        except BaseException:
            await self.close()
            raise

    async def call_tool(self, logical_name: str, arguments: dict) -> dict:
        if self._session is None:
            raise AdapterError("adapter_not_started")
        if logical_name not in self.tool_aliases:
            raise AdapterError("unknown_tool_alias:" + logical_name)
        name = self.tool_aliases[logical_name]
        start = datetime.now(timezone.utc).isoformat()
        tick = time.monotonic()
        try:
            result = await asyncio.wait_for(self._session.call_tool(name, arguments=arguments), timeout=30)
            raw = _dump(result)
            structured = getattr(result, "structuredContent", None)
            if structured is None:
                structured = getattr(result, "structured_content", None)
            return {"call_started_at_utc": start,
                    "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                    "duration_ms": round((time.monotonic() - tick) * 1000, 3),
                    "tool_name": name, "logical_tool": logical_name,
                    "is_error": bool(getattr(result, "isError", getattr(result, "is_error", False))),
                    "structured": _dump(structured), "raw": raw,
                    "transport_status": "RESPONSE_RECEIVED"}
        except asyncio.TimeoutError:
            return {"call_started_at_utc": start, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                    "duration_ms": round((time.monotonic() - tick) * 1000, 3),
                    "tool_name": name, "logical_tool": logical_name,
                    "is_error": True, "structured": None, "raw": None,
                    "transport_status": "TIMEOUT", "error": "TimeoutError: tool call exceeded 30 seconds"}
        except Exception as exc:
            return {"call_started_at_utc": start, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
                    "duration_ms": round((time.monotonic() - tick) * 1000, 3),
                    "tool_name": name, "logical_tool": logical_name,
                    "is_error": True, "structured": None, "raw": None,
                    "transport_status": "SDK_ERROR",
                    "error": type(exc).__name__ + ": " + str(exc)}

    async def close(self) -> None:
        if self._stack is not None:
            stack, self._stack = self._stack, None
            self._session = None
            await stack.aclose()
