from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field

Status = Literal["ok", "partial", "not_found", "not_supported", "blocked", "error"]
Freshness = Literal["live", "cached", "offline", "mixed"]

class SourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    requested_url: str
    url: str
    sha256: str
    observed_at: str
    status_code: int
    content_type: str
    response_bytes: int
    latency_ms: float
    freshness: Freshness
    tls_verification: Literal["verified"] = "verified"

class MCPResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Status
    data: Any = None
    sources: list[dict[str, Any]] = Field(default_factory=list)
    observed_at: str
    responded_at: str
    freshness: Freshness
    coverage: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    error: dict[str, str] | None = None

def response(status: Status, data: Any = None, *, sources=None, freshness: Freshness = "offline",
             coverage=None, warnings=None, error=None) -> MCPResponse:
    now=datetime.now(timezone.utc).isoformat()
    return MCPResponse(status=status, data=data, sources=sources or [], observed_at=now, responded_at=now,
                       freshness=freshness, coverage=coverage or {}, warnings=warnings or [], error=error)
