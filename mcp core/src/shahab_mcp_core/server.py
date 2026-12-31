from __future__ import annotations
import inspect
from typing import Annotated, get_args
from pydantic import Field
from .adapter import GenericBankAdapter
from .contracts import TOOLS, discovery_tools, POSITIVE_DELIVERY_FIELDS
from .models import MCPResponse
from .profile import LoadedProfile, LoadedSiteProfile
from .authorization import ReadAuthorizationProvider

READ_ONLY_ANNOTATIONS={"readOnlyHint":True,"destructiveHint":False,"idempotentHint":True,"openWorldHint":True}

def _handler_for(adapter, spec):
    tool_name, fields = spec.name, spec.fields
    read_contract=tool_name in (getattr(adapter.bank,"read_contracts",{}) or {})
    async def handler(**kwargs):
        import asyncio
        return await asyncio.to_thread(adapter.call,tool_name,kwargs)
    handler.__name__=tool_name
    handler.__doc__=spec.description
    params=[]; annotations={}
    for name,kind,default,description in fields:
        actual=kind if isinstance(kind,type) else str
        generic=isinstance(getattr(adapter, 'profile', None), LoadedSiteProfile)
        nullable=generic and type(None) in get_args(kind)
        if nullable:
            actual=next(item for item in get_args(kind) if item is not type(None))
        if actual is int and name in POSITIVE_DELIVERY_FIELDS:
            if read_contract and name=="limit":
                # Explicit null/omission retains authority-derived record
                # delivery. A supplied integer still follows the read contract.
                description += " Omit or null to use the approved record budget."
                actual=Annotated[int | None,Field(ge=1,description=description)]
                default=None
            else:
                actual=Annotated[int | None,Field(ge=1,description=description)] if nullable else Annotated[int,Field(ge=1,description=description)]
        elif actual is bool:
            actual=Annotated[bool,Field(description=description)]
        elif actual is str:
            actual=Annotated[str | None,Field(description=description)] if nullable else Annotated[str,Field(description=description)]
        annotations[name]=actual
        params.append(inspect.Parameter(name,inspect.Parameter.KEYWORD_ONLY,default=inspect.Parameter.empty if default is ... else default,annotation=actual))
    handler.__signature__=inspect.Signature(params,return_annotation=MCPResponse)
    handler.__annotations__={**annotations,"return":MCPResponse}
    return handler

def build_server(profile: LoadedProfile | LoadedSiteProfile, adapter=None, *, tool_specs=None,
                 authorization_provider: ReadAuthorizationProvider | None=None):
    try:
        from mcp.server.mcpserver import MCPServer
        from mcp.types import ToolAnnotations
    except ImportError as exc: raise RuntimeError("Install project dependencies to run MCP Core") from exc
    if isinstance(profile, LoadedSiteProfile):
        from .discovery import SiteDiscoveryAdapter
        server=MCPServer(profile.profile.site_name,instructions="Public site discovery. Choose observed pages explicitly. No authentication, writes, or automatic crawling.")
        prefix=profile.profile.site_id
        specs=tuple(tool_specs if tool_specs is not None else (adapter.tool_specs if adapter is not None else discovery_tools(profile.profile)))
        adapter=adapter or SiteDiscoveryAdapter(profile,tool_specs=specs,authorization_provider=authorization_provider)
    else:
        server=MCPServer(profile.profile.bank_name,instructions="Public read-only bank information. No authentication or writes.")
        prefix=profile.profile.tool_prefix
        specs=tuple(tool_specs if tool_specs is not None else (adapter.tool_specs if adapter is not None else TOOLS))
        adapter=adapter or GenericBankAdapter(profile,tool_specs=specs,authorization_provider=authorization_provider)
    if adapter is not None and authorization_provider is not None and adapter.authorization_provider is not authorization_provider:
        raise ValueError("server_authorization_provider_mismatch")
    if {spec.name for spec in specs} != adapter.tool_names:
        raise ValueError("server_adapter_tool_contract_mismatch")
    annotations=ToolAnnotations(**READ_ONLY_ANNOTATIONS)
    for spec in specs:
        server.add_tool(_handler_for(adapter,spec),name=f"{prefix}_{spec.name}",annotations=annotations,structured_output=True)
    return server

def run_stdio(profile: LoadedProfile | LoadedSiteProfile, adapter=None, *, tool_specs=None,
              authorization_provider: ReadAuthorizationProvider | None=None):
    build_server(profile,adapter,tool_specs=tool_specs,authorization_provider=authorization_provider).run(transport="stdio")
