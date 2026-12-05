"""Normalize MCP Python SDK results for the C05 acceptance collector.

The SDK model exposes Python attributes ``is_error`` and
``structured_content``; its JSON wire aliases are ``isError`` and
``structuredContent``. This function deliberately reads the model attributes
and emits one stable, JSON-safe collector shape.
"""
from __future__ import annotations

from typing import Any, Literal


def serialize_call_result(
    result: Any,
    *,
    provenance: Literal["offline_mocktransport", "live_tls_get", "unknown"],
) -> dict[str, Any]:
    if not hasattr(result, "model_dump"):
        raise TypeError("result_must_be_an_mcp_sdk_model")
    if provenance not in {"offline_mocktransport", "live_tls_get", "unknown"}:
        raise ValueError("collector_provenance_invalid")
    wire = result.model_dump(mode="json", by_alias=True)
    return {
        "provenance": provenance,
        "is_error": bool(result.is_error),
        "structured_content": result.structured_content,
        "content": wire.get("content", []),
    }
