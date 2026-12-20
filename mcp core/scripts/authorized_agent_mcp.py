"""MCP adapter for a host-bound, independently authorized read.

The composition root must supply a trusted, authenticated transport binding.
This is not a standalone CLI or a way to authorize the existing tunnel.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

from mcp.server.auth.provider import TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from authorized_live_read_host import (
    AuthorizedLiveReadHost, LiveReadBlocked, Read, ReadScope, RetrievalResult,
)
from unified_local_runtime import Result, SPECS, identifier
from jsonschema import Draft202012Validator


@dataclass(frozen=True)
class AgentBinding:
    """Trusted transport identity; never deserialized from tool input."""

    scope: ReadScope
    bank: str


ResolveBinding = Callable[[], Awaitable[AgentBinding | None]]
ResolveBankBinding = Callable[[str], Awaitable[AgentBinding | None]]


_PUBLIC_REASONS = frozenset({
    "agent_binding_required", "agent_binding_mismatch", "read_scope_denied",
    "invalid_read_proposal", "independent_approval_required", "reviewed_read_unavailable",
    "retrieval_not_active", "retrieval_did_not_complete", "read_already_finished",
    "read_accounting_incomplete", "reviewed_post_unavailable",
})


@dataclass
class _Read:
    name: str
    arguments: dict[str, Any]
    reply: asyncio.Future[dict[str, Any]]


class _Lease:
    def __init__(self, host: AuthorizedLiveReadHost, binding: AgentBinding, seconds: int) -> None:
        self.binding = binding
        self.queue: asyncio.Queue[_Read | None] = asyncio.Queue(maxsize=1)
        self.task = asyncio.create_task(self._run(host, seconds))
        # Expiry can occur between MCP calls; retain the outcome without a
        # background "exception was never retrieved" or private error logs.
        self.task.add_done_callback(self._observe)

    @staticmethod
    def _observe(task: asyncio.Task[Any]) -> None:
        if not task.cancelled():
            task.exception()

    async def _run(self, host: AuthorizedLiveReadHost, seconds: int) -> RetrievalResult[None]:
        async def interact(read: Read) -> None:
            while (request := await self.queue.get()) is not None:
                result = await read(request.name, request.arguments)
                if not request.reply.done():
                    request.reply.set_result(result)
        async with asyncio.timeout(seconds):
            return await host.run(self.binding.scope, self.binding.bank, interact)

    async def read(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if self.task.done():
            self.task.result()  # Propagate the original reason, not a retry.
            raise LiveReadBlocked("read_already_finished")
        reply = asyncio.get_running_loop().create_future()
        self.queue.put_nowait(_Read(tool, arguments, reply))
        try:
            done, _ = await asyncio.wait((reply, self.task), return_when=asyncio.FIRST_COMPLETED)
            if self.task in done:
                self.task.result()
                raise LiveReadBlocked("read_already_finished")
            return reply.result()
        finally:
            if not reply.done():
                reply.cancel()

    async def close(self) -> dict[str, Any]:
        if not self.task.done():
            self.queue.put_nowait(None)
        result = await asyncio.shield(self.task)
        if result.accounting is None:
            raise LiveReadBlocked("read_accounting_incomplete")
        return result.accounting

    async def abort(self) -> None:
        if not self.task.done():
            self.task.cancel()
        await asyncio.gather(self.task, return_exceptions=True)


class _AgentReadBridge:
    def __init__(
        self, host: AuthorizedLiveReadHost | Mapping[str, AuthorizedLiveReadHost],
        resolve_binding: ResolveBankBinding, seconds: int,
        standing_routes=None,
    ) -> None:
        self.host = host
        self.standing_routes = standing_routes
        self.resolve_binding = resolve_binding
        self.seconds = seconds
        self.lock = asyncio.Lock()
        self.lease: _Lease | None = None

    async def binding(self, bank: str) -> AgentBinding:
        identifier(bank)
        binding = await self.resolve_binding(bank)
        if not isinstance(binding, AgentBinding) or binding.bank != bank:
            raise LiveReadBlocked("agent_binding_required")
        if self.lease is not None and self.lease.binding != binding:
            raise LiveReadBlocked("agent_binding_mismatch")
        return binding

    async def read(self, bank: str, tool: str, arguments: dict[str, Any],
                   method: str = "GET") -> dict[str, Any]:
        async with self.lock:
            binding = await self.binding(bank)
            if (method not in {"GET", "POST"} or tool not in SPECS or type(arguments) is not dict
                    or not Draft202012Validator(SPECS[tool].json_schema()).is_valid(arguments)):
                raise LiveReadBlocked("invalid_read_proposal")
            if method == "POST":
                if self.standing_routes is None:
                    raise LiveReadBlocked("independent_approval_required")
                selected = self.standing_routes.select_post(bank, tool, arguments)
                if selected is None:
                    raise LiveReadBlocked("independent_approval_required")
                # POST is an individually reviewed action. The existing
                # launcher requires GET settlement before execution.
                previous = None
                if self.lease is not None:
                    try:
                        previous = await self.lease.close()
                    finally:
                        await self.abort()
                result = await self.standing_routes.dispatch_post(bank, selected, arguments)
                if previous is not None:
                    result = dict(result, previous_get_accounting=previous)
                return result
            if (self.standing_routes is not None
                    and tool not in self.standing_routes.available_get_tools(bank)):
                raise LiveReadBlocked("independent_approval_required")
            if self.lease is None:
                host = self.host.get(bank) if isinstance(self.host, Mapping) else self.host
                if host is None:
                    raise LiveReadBlocked("read_scope_denied")
                self.lease = _Lease(host, binding, self.seconds)
            try:
                return await self.lease.read(tool, arguments)
            except asyncio.CancelledError:
                await self.abort()
                raise
            except Exception:
                # The existing host may already have consumed the grant. Do
                # not replay the failed call or replace the worker here.
                await self.abort()
                raise

    async def close(self, bank: str) -> dict[str, Any]:
        async with self.lock:
            await self.binding(bank)
            if self.lease is None:
                return {"status": "no_active_read"}
            try:
                return await self.lease.close()
            finally:
                await self.abort()

    async def abort(self) -> None:
        lease, self.lease = self.lease, None
        if lease is not None:
            await lease.abort()

    async def shutdown(self) -> None:
        async with self.lock:
            await self.abort()


def build_abri_transport_probe() -> MCPServer:
    """Connection-only responder; no host, bank methods, or auth assertions."""
    server = MCPServer(
        "Shahab ABRI transport probe",
        instructions="Use abri_connection_status to check transport only. No bank access.",
    )

    async def abri_connection_status() -> dict[str, str | bool]:
        """Return ABRI's connection-only status. No data or identity is read."""
        return {"service": "ABRI", "mode": "TRANSPORT_PROBE",
                "bank_dispatch_enabled": False, "caller_verified": False}

    server.add_tool(abri_connection_status, structured_output=True, annotations=ToolAnnotations(
        readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False,
    ))
    return server


def build_authorized_agent_server(
    host: AuthorizedLiveReadHost | Mapping[str, AuthorizedLiveReadHost],
    *,
    resolve_binding: ResolveBinding | None = None,
    resolve_bank_binding: ResolveBankBinding | None = None,
    seconds: int = 60,
    auth: AuthSettings | None = None,
    token_verifier: TokenVerifier | None = None,
    discovery_only: bool = False,
    isolated_stdio: bool = False,
    standing_routes=None,
) -> MCPServer:
    """Build for one isolated transport; live policy stays in host.resolve_grant.

    The binding resolver must validate each invocation independently. Do not
    attach this to transport shared across identities with a static binding.
    """
    if type(seconds) is not int or not 1 <= seconds <= 120:
        raise ValueError("invalid agent read lifetime")
    if discovery_only and (auth is None or token_verifier is None):
        raise ValueError("discovery transport requires authentication")
    if (resolve_binding is None) == (resolve_bank_binding is None):
        raise ValueError("configure exactly one trusted binding resolver")
    if isolated_stdio and (auth is not None or token_verifier is not None or discovery_only):
        raise ValueError("isolated stdio is a separate private pipe mode")
    if standing_routes is not None and not isolated_stdio:
        raise ValueError("standing routes require a private isolated stdio transport")
    if isinstance(host, Mapping) and (
        resolve_bank_binding is None or not isolated_stdio and (auth is None or token_verifier is None)
    ):
        raise ValueError("multi-bank live transport requires trusted bank bindings")

    async def resolve(bank: str) -> AgentBinding | None:
        if resolve_bank_binding is not None:
            return await resolve_bank_binding(bank)
        assert resolve_binding is not None
        return await resolve_binding()

    bridge = _AgentReadBridge(host, resolve, seconds, standing_routes)

    @asynccontextmanager
    async def lifespan(_: MCPServer):
        try:
            yield {}
        finally:
            await bridge.shutdown()

    server = MCPServer(
        "Shahab authorized public bank read",
        auth=auth,
        token_verifier=token_verifier,
        instructions=(
            "Use list_public_read_tools to verify the authenticated connection. "
            "Bank dispatch is disabled."
        ) if discovery_only else (
            "Use list_public_read_tools for the standard tool schemas. Choose a bank and a "
            "tool for each authorized public read. Follow up using returned identifiers in "
            "the same GET retrieval. No tool grants approval. A reviewed POST action, when "
            "listed, requires its exact arguments and settles any preceding GET first. "
            "Close a GET read and check the accounting receipt before using provisional "
            "evidence in the final answer. POST returns its own technical receipt."
        ),
        lifespan=lifespan,
    )

    async def response(fn, *args) -> Result:
        try:
            return Result(status="ok", data=await fn(*args))
        except LiveReadBlocked as exc:
            reason = exc.args[0] if exc.args and isinstance(exc.args[0], str) else None
            return Result(status="blocked", data={
                "reason": reason if reason in _PUBLIC_REASONS else "agent_read_unavailable"
            })
        except TimeoutError:
            return Result(status="blocked", data={"reason": "read_lifetime_elapsed"})
        except Exception:
            return Result(status="blocked", data={"reason": "agent_read_unavailable"})

    async def contracts(bank: str) -> dict[str, Any]:
        async with bridge.lock:
            await bridge.binding(bank)
            if standing_routes is not None:
                get_tools = set(standing_routes.available_get_tools(bank))
                post = standing_routes.post_routes(bank)
                post_tools = {name for _, _, name in post}
                return {"bank_id": bank, "mode": "MIXED" if post_tools else "GET",
                        "routing_only": True, "tools": [
                    {"name": name, "description": spec.description,
                     "input_schema": spec.json_schema(),
                     "methods": (["GET"] if name in get_tools else [])
                                + (["POST"] if name in post_tools else [])}
                    for name, spec in sorted(SPECS.items()) if name in get_tools | post_tools
                ], "reviewed_post_actions": [
                    {"tool": name, "arguments": route["arguments"]}
                    for _, route, name in post
                ]}
            return {"bank_id": bank, "mode": "GET", "routing_only": True, "tools": [
                {"name": name, "description": spec.description, "input_schema": spec.json_schema()}
                for name, spec in sorted(SPECS.items())
            ]}

    async def list_public_read_tools(bank: str) -> Result:
        """Show the tool schemas; discovery neither opens nor approves a read."""
        return await response(contracts, bank)

    async def read_public_bank(bank: str, tool: str, arguments: dict[str, Any],
                               method: str = "GET") -> Result:
        """Read with an explicit method selected from the reviewed route inventory."""
        return await response(bridge.read, bank, tool, arguments, method)

    async def close_public_read(bank: str) -> Result:
        """Close the current retrieval and return its accounting evidence."""
        return await response(bridge.close, bank)

    enabled = (list_public_read_tools,) if discovery_only else (
        list_public_read_tools, read_public_bank, close_public_read,
    )
    for fn in enabled:
        server.add_tool(fn, structured_output=True, annotations=ToolAnnotations(
            readOnlyHint=True, destructiveHint=False,
            idempotentHint=fn is list_public_read_tools,
            openWorldHint=fn is read_public_bank,
        ))
    return server
