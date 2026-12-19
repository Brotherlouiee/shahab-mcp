"""Host-side seam for scoped public GET retrieval through the existing launcher.

The product supplies authenticated context and an independent grant resolver.
Neither the question nor a tool proposal can supply an approval, path or URL
override. This module prepares a launcher manifest, not an authorization.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
import json
import os
from pathlib import Path
import tempfile
from typing import Any, TypeVar

from jsonschema import Draft202012Validator

import unified_local_runtime as launcher

T = TypeVar("T")
Read = Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]


@dataclass(frozen=True)
class ReadScope:
    """An opaque, authenticated product identity and retrieval context."""

    principal: str
    context: str


@dataclass(frozen=True, repr=False)
class ReviewedGrant:
    """Reference from the host authority to a reviewed, private GET bundle."""

    scope: ReadScope
    bank: str
    bundle: Path
    approval_sha256: str


ResolveGrant = Callable[[ReadScope, str, str], Awaitable[ReviewedGrant | None]]
ReleaseGrant = Callable[[ReviewedGrant], None]


@dataclass(frozen=True)
class RetrievalResult[T]:
    value: T
    accounting: dict[str, Any] | None


class LiveReadBlocked(RuntimeError):
    """Stable error safe for callers. Private approval data is not included."""


def _prepare(grant: ReviewedGrant, requested_tool: str) -> tuple[Path, launcher.Runtime, str, str]:
    folder = grant.bundle
    name = launcher.identifier(folder.name)
    doc, policy, loaded, _ = launcher.get.reviewed_session(folder, grant.approval_sha256)
    if (loaded.profile.bank_id != grant.bank or requested_tool not in doc["tools"]
            or launcher.spent(folder)):
        raise ValueError("reviewed scope unavailable")

    # Project existing verified authorization into an immutable, GET-only
    # manifest. The same bundle keeps the same one-use marker identity.
    prefix = loaded.profile.tool_prefix
    row = dict(id=name, bundle=name, approval=grant.approval_sha256, bank_id=grant.bank,
               prefix=prefix, tools=doc["tools"], expires=policy["expires"],
               requests=policy["requests"], decoded_bytes=policy["total_bytes"],
               seconds=policy["seconds"], max_calls=doc["max_calls"])
    manifest = dict(version=1, purpose="local-mixed-public-read", expires=policy["expires"],
                    artifact=doc["artifact"], code=launcher.code_pins(),
                    budget=dict(sessions=1, requests=row["requests"],
                                decoded_bytes=row["decoded_bytes"], seconds=row["seconds"]),
                    get_sessions=[row], post_mission=None)
    raw = json.dumps(manifest, separators=(",", ":"), sort_keys=True).encode("utf-8")
    # Same private parent as the reviewed bundle, as required by the launcher.
    fd, filename = tempfile.mkstemp(prefix=".host-get-", suffix=".json", dir=folder.parent)
    path = Path(filename)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        return path, launcher.Runtime(path, launcher.digest(raw)), name, prefix
    except BaseException:
        path.unlink(missing_ok=True)
        raise


class AuthorizedLiveReadHost:
    """One bounded retrieval at a time; successive reads share its scoped worker.

    A single instance should be reused by its owning host. The host calls this
    only for the existing live retrieval path. Results from read() are
    provisional for follow-up selection until run() returns its receipt.
    """

    def __init__(self, *, bank: str, resolve_grant: ResolveGrant,
                 release_grant: ReleaseGrant | None = None) -> None:
        self._bank = launcher.identifier(bank)
        self._resolve_grant = resolve_grant
        self._release_grant = release_grant
        self._slot = asyncio.Lock()

    async def run(
        self,
        scope: ReadScope,
        bank: str,
        decide: Callable[[Read], Awaitable[T]],
    ) -> RetrievalResult[T]:
        if (bank != self._bank or not isinstance(scope, ReadScope)
                or not isinstance(scope.principal, str) or not scope.principal.strip()
                or not isinstance(scope.context, str) or not scope.context.strip()):
            raise LiveReadBlocked("read_scope_denied")
        async with self._slot:
            owner = asyncio.current_task()
            path = runtime = grant = None
            name = prefix = ""
            finished = failed = False
            receipt = None

            async def read(tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
                nonlocal path, runtime, grant, name, prefix, failed
                if finished or failed or asyncio.current_task() is not owner:
                    raise LiveReadBlocked("retrieval_not_active")
                try:
                    spec = launcher.SPECS.get(tool) if isinstance(tool, str) else None
                    if spec is None or type(arguments) is not dict:
                        raise LiveReadBlocked("invalid_read_proposal")
                    args = json.loads(json.dumps(arguments, allow_nan=False))
                    if not Draft202012Validator(spec.json_schema()).is_valid(args):
                        raise LiveReadBlocked("invalid_read_proposal")
                    candidate = await self._resolve_grant(scope, bank, tool)
                    if candidate is None:
                        raise LiveReadBlocked("independent_approval_required")
                    if (not isinstance(candidate, ReviewedGrant) or candidate.scope != scope
                            or candidate.bank != bank or (grant is not None and candidate != grant)):
                        raise LiveReadBlocked("read_scope_denied")
                    if runtime is None:
                        grant = candidate
                        path, runtime, name, prefix = _prepare(candidate, tool)
                        await runtime.start(name, bank)
                    return await runtime.call_get(name, bank, f"{prefix}_{tool}", args)
                except (LiveReadBlocked, asyncio.CancelledError):
                    failed = True
                    raise
                except Exception:
                    failed = True
                    raise LiveReadBlocked("reviewed_read_unavailable") from None

            async def settle() -> dict[str, Any] | None:
                try:
                    return await runtime.close() if runtime is not None else None
                finally:
                    if path is not None:
                        path.unlink(missing_ok=True)

            try:
                value = await decide(read)
            finally:
                finished = True
                try:
                    if path is not None:
                        cleanup = asyncio.create_task(settle())
                        try:
                            receipt = await asyncio.shield(cleanup)
                        except asyncio.CancelledError:
                            await cleanup
                            raise
                        except Exception:
                            raise LiveReadBlocked("read_accounting_incomplete") from None
                finally:
                    # Release only the in-memory retrieval binding. The durable
                    # approval/dispatch reservation is never refunded or reused.
                    if grant is not None and self._release_grant is not None:
                        self._release_grant(grant)
            if failed:
                raise LiveReadBlocked("retrieval_did_not_complete")
            if runtime is not None and (not isinstance(receipt, dict)
                    or receipt.get("technical") != "GET_ACCOUNTING_PASS"):
                raise LiveReadBlocked("read_accounting_incomplete")
            return RetrievalResult(value=value, accounting=receipt)
