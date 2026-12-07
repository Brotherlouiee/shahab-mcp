"""MCP adapter using the existing Core server and ToolSpec contracts."""
from __future__ import annotations

from shahab_mcp_core.contracts import ToolSpec
from shahab_mcp_core.models import response
from shahab_mcp_core.server import build_server
from shahab_mcp_core.source import SourceClient

from .pipeline import BankSources, ExplicitAuthorization, read_selected


DISCOVER_SPEC = ToolSpec(
    "digital_systems_discover",
    "Read one mission-authorized public HTTPS page and return text, observed links and provenance. Never follows discovered links.",
    (("source_url", str, ..., "Exact source URL authorized for this mission."),),
)


class AuthorizedDiscoveryAdapter:
    """The mission host injects approvals; the MCP caller cannot create them."""

    def __init__(self, config: BankSources, client: SourceClient,
                 authorizations: dict[str, ExplicitAuthorization]):
        self.config = config
        self.client = client
        self.authorizations = dict(authorizations)
        self.tool_specs = (DISCOVER_SPEC,)
        self.tool_names = {DISCOVER_SPEC.name}

    def call(self, tool_name: str, arguments: dict):
        if tool_name != DISCOVER_SPEC.name:
            return response("not_supported", warnings=["unknown_tool"])
        url = arguments.get("source_url")
        authorization = self.authorizations.get(url) if isinstance(url, str) else None
        if authorization is None:
            return response("blocked", data=None, freshness="offline",
                            warnings=["mission_authorization_missing"],
                            error={"code": "authorization_pending"})
        result = read_selected(self.config, url, authorization, self.client)
        status = result["status"]
        return response(status, result.get("data"), sources=result.get("sources"),
                         freshness=result.get("freshness", "offline"),
                         coverage=result.get("coverage"), warnings=result.get("warnings"),
                         error=result.get("error"))


def build_experimental_server(profile, adapter: AuthorizedDiscoveryAdapter):
    """Use the already-versioned MCP Core server builder, without editing Core."""
    return build_server(profile, adapter, tool_specs=adapter.tool_specs)
