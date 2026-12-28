from __future__ import annotations
import inspect
from typing import Annotated
from pydantic import Field
from .adapter import GenericBankAdapter
from .contracts import TOOLS
from .models import MCPResponse
from .profile import LoadedProfile
from .authorization import ReadAuthorizationProvider

READ_ONLY_ANNOTATIONS={"readOnlyHint":True,"destructiveHint":False,"idempotentHint":True,"openWorldHint":True}
INTEGER_LIMITS={"limit":(1,200),"max_chars":(1,40000),"max_rows":(1,1000)}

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
        if actual is int and name in INTEGER_LIMITS:
            low,high=INTEGER_LIMITS[name]
            if read_contract and name=="limit":
                # Explicit null/omission retains authority-derived record
                # delivery. A supplied integer still follows the read contract.
                description += " Omit or null to use the approved record budget."
                actual=Annotated[int | None,Field(ge=low,description=description)]
                default=None
            else:
                actual=Annotated[int,Field(ge=low,le=high,description=description)]
        elif actual is bool:
            actual=Annotated[bool,Field(description=description)]
        elif actual is str:
            actual=Annotated[str,Field(description=description)]
        annotations[name]=actual
        params.append(inspect.Parameter(name,inspect.Parameter.KEYWORD_ONLY,default=inspect.Parameter.empty if default is ... else default,annotation=actual))
    handler.__signature__=inspect.Signature(params,return_annotation=MCPResponse)
    handler.__annotations__={**annotations,"return":MCPResponse}
    return handler

def build_server(profile: LoadedProfile, adapter: GenericBankAdapter | None=None, *, tool_specs=None,
                 authorization_provider: ReadAuthorizationProvider | None=None):
    try:
        from mcp.server.mcpserver import MCPServer
        from mcp.types import ToolAnnotations
    except ImportError as exc: raise RuntimeError("Install project dependencies to run MCP Core") from exc
    server=MCPServer(profile.profile.bank_name,instructions="Public read-only bank information. No authentication or writes.")
    specs=tuple(tool_specs if tool_specs is not None else (adapter.tool_specs if adapter is not None else TOOLS))
    adapter=adapter or GenericBankAdapter(profile,tool_specs=specs,authorization_provider=authorization_provider)
    if adapter is not None and authorization_provider is not None and adapter.authorization_provider is not authorization_provider:
        raise ValueError("server_authorization_provider_mismatch")
    if {spec.name for spec in specs} != adapter.tool_names:
        raise ValueError("server_adapter_tool_contract_mismatch")
    annotations=ToolAnnotations(**READ_ONLY_ANNOTATIONS)
    for spec in specs:
        server.add_tool(_handler_for(adapter,spec),name=f"{profile.profile.tool_prefix}_{spec.name}",annotations=annotations,structured_output=True)
    return server

def run_stdio(profile: LoadedProfile, adapter: GenericBankAdapter | None=None, *, tool_specs=None,
              authorization_provider: ReadAuthorizationProvider | None=None):
    build_server(profile,adapter,tool_specs=tool_specs,authorization_provider=authorization_provider).run(transport="stdio")
