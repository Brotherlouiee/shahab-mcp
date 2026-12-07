"""MCP adapter using the existing Core ToolSpec, response and server contracts."""
from __future__ import annotations

from shahab_mcp_core.contracts import ToolSpec
from shahab_mcp_core.models import response
from shahab_mcp_core.server import build_server
from shahab_mcp_core.source import SourceClient

from .pipeline import BankSources, ExplicitAuthorization, RequestBudget, read_selected


DISCOVER_SPEC = ToolSpec(
    "digital_systems_discover",
    "Read one exact configured seed URL and return observed text, links and provenance. Never follows links.",
    (("source_url", str, ..., "Exact configured seed URL with host-injected GET authorization."),),
)
READ_SELECTED_SPEC = ToolSpec(
    "digital_systems_read_selected",
    "Read one exact URL previously observed in a successful discovery and separately authorized by the host. Never follows links.",
    (("destination_url", str, ..., "Exact previously observed destination URL with host-injected GET authorization."),),
)
TOOL_SPECS = (DISCOVER_SPEC, READ_SELECTED_SPEC)


class AuthorizedDiscoveryAdapter:
    """The host injects exact approvals and budgets; callers cannot create them."""

    def __init__(self, config: BankSources, client: SourceClient,
                 authorizations: dict[str, ExplicitAuthorization]):
        self.config = config
        self.client = client
        self.authorizations = dict(authorizations)
        self.budget = RequestBudget()
        self.observed_references: dict[str, dict] = {}
        self.tool_specs = TOOL_SPECS
        self.tool_names = {spec.name for spec in TOOL_SPECS}

    def call(self, tool_name: str, arguments: dict):
        if tool_name not in self.tool_names:
            return response("not_supported", warnings=["unknown_tool"])
        field = "source_url" if tool_name == DISCOVER_SPEC.name else "destination_url"
        url = arguments.get(field)
        if not isinstance(url, str):
            return response("blocked", warnings=["exact_url_required"],
                            error={"code": "exact_url_required", "origin": "mission_policy"})
        authorization = self.authorizations.get(url)
        if authorization is None:
            return response("blocked", warnings=["mission_authorization_missing"],
                            error={"code": "authorization_pending", "origin": "mission_policy"})
        if tool_name == DISCOVER_SPEC.name and url not in self.config.selected_source_urls:
            return response("blocked", warnings=["source_url_not_configured_seed"],
                            error={"code": "source_url_not_configured_seed", "origin": "mission_policy"})
        observed = None
        if tool_name == READ_SELECTED_SPEC.name:
            observed = self.observed_references.get(url)
            if observed is None:
                return response("blocked", warnings=["destination_not_previously_observed"],
                                error={"code": "destination_not_previously_observed", "origin": "mission_policy"})
        result = read_selected(self.config, url, authorization, self.client,
                               observed_reference=observed, budget=self.budget,
                               authorized_reference_urls=frozenset(self.authorizations))
        if result.get("status") in {"ok", "partial"}:
            if tool_name == DISCOVER_SPEC.name:
                source = (result.get("sources") or [{}])[0]
                for reference in (result.get("data") or {}).get("references", []):
                    evidence = reference.get("evidence") or [{}]
                    parent = evidence[0]
                    self.observed_references[reference["url"]] = {
                        "url": reference["url"],
                        "parent_source_url": parent.get("parent_source_url", source.get("final_url")),
                        "parent_source_sha256": parent.get("parent_source_sha256", source.get("sha256")),
                    }
            else:
                result["authorization"] = result.get("authorization") or {
                    "ref": authorization.authorization_ref, "method": authorization.method,
                    "exact_url": authorization.exact_url, "authorized_at_utc": authorization.authorized_at_utc,
                }
        data = result.get("data")
        if result.get("authorization"):
            data = {**(data if isinstance(data, dict) else {}),
                    "authorization": result["authorization"]}
        if isinstance(data, dict) and "request_accounting" not in data and "request_accounting" in result.get("coverage", {}):
            data = {**data, "request_accounting": result["coverage"]["request_accounting"]}
        return response(result["status"], data, sources=result.get("sources"),
                        freshness=result.get("freshness", "offline"),
                        coverage=result.get("coverage"), warnings=result.get("warnings"),
                        error=result.get("error"))


def build_experimental_server(profile, adapter: AuthorizedDiscoveryAdapter):
    """Use the already-versioned MCP Core server builder, without editing Core."""
    return build_server(profile, adapter, tool_specs=adapter.tool_specs)
