"""Local-only MCP agent interface over existing, independently approved reads.

No remote transport, tunnels, arbitrary URL/command, software installation,
or caller-created approvals. Requires a trusted, authorized local environment.
The caller chooses a bank, tool and arguments; no semantic choice is made here.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any
from pydantic import BaseModel, ConfigDict, Field

# -I excludes the script directory. Resolve only the reviewed sibling modules.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mission_catalog import open_catalog, require, digest, parse


class InventoryResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str
    actions: list[dict[str, Any]] = Field(default_factory=list)


class MissionReadResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str
    action_id: str | None = None
    bank_id: str | None = None
    tool: str | None = None
    arguments: dict[str, Any] | None = None
    freshness: str | None = None
    result: dict[str, Any] | None = None
    technical: dict[str, Any] | None = None
    reason: str | None = None
    error_type: str | None = None


def private_save(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False)


def verify_result(bundle, artifact, action, result):
    """Reuse the PR23 evidence contract, without asserting semantic acceptance."""
    summary = parse((bundle / "launcher-summary.json").read_bytes())
    raw = (bundle / "audit.jsonl").read_bytes()
    rows = [parse(line) for line in raw.splitlines()]
    reserved = [r for r in rows if r.get("event") == "reserved"]
    settled = [r for r in rows if r.get("event") == "settled"]
    receipts = [r for r in rows if r.get("redacted") is True]
    closed = [r for r in rows if r.get("event") == "closed"]
    require(summary.get("mode") == "local_approved_read"
            and summary.get("status") == "STDIO_CLOSED"
            and summary.get("artifact") == artifact and not summary.get("host_failure")
            and summary.get("outstanding") == 0 and summary.get("audit_sha256") == digest(raw),
            "lifecycle/audit incomplete")
    require((bundle / "dispatch.started").read_text(encoding="ascii") == action.approval,
            "dispatch marker mismatch")
    sources = result.get("sources")
    require(result.get("status") in ("ok", "not_found") and result.get("freshness") == "live"
            and isinstance(sources, list), "live result incomplete")
    require(0 < len(sources) == len(receipts) == len(reserved) == len(settled)
            == summary["requests"] <= action.requests, "request count mismatch")
    require(type(summary["decoded_bytes"]) is int and
            0 <= summary["decoded_bytes"] <= action.decoded_bytes, "byte budget mismatch")
    require(len(closed) == 1 and closed[0].get("unsettled") == 0
            and closed[0].get("outstanding") == 0
            and all(r.get("outcome") == "response" for r in settled), "unsettled requests")
    def pair(row):
        from mission_catalog import pin
        return pin(row.get("request_sha256")), pin(row.get("sha256"))
    require([pair(s) for s in sources] == [pair(r) for r in receipts],
            "receipt mismatch")
    require(all(s.get("freshness") == "live" and s.get("tls_verification") == "verified"
                and type(s.get("status_code")) is int and 200 <= s["status_code"] < 300
                for s in sources), "missing HTTP/TLS evidence")
    return dict(status="LOCAL_TECHNICAL_CHECKS_PASS",
                requests=summary["requests"], decoded_bytes=summary["decoded_bytes"],
                audit_sha256=digest(raw), semantic_acceptance="NOT_EVALUATED",
                remote_agent_acceptance="NOT_EVALUATED")


async def execute_local(catalog, action):
    """Only an action claimed by the local mission service is accepted."""
    import independent_mcp_launcher as launcher
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters
    from shahab_mcp_core.contracts import TOOLS

    catalog._check_mission()
    require(action in catalog.actions and
            catalog._marker(action).read_text(encoding="ascii") == catalog.expected_digest
            and not (action.bundle / "dispatch.started").exists(), "missing claim")
    # Existing reviewed_bundle verifies actual installation, policy, runner,
    # exact launcher and approval pins. The child independently repeats it.
    catalog._validate_action(action)
    artifact = dict(catalog.artifact)
    args = ["-I", "-B", str(launcher.HERE), "--local-approved-read", str(action.bundle),
            "--approval-sha256", action.approval,
            "--launcher-approval-sha256", action.launcher_approval]
    for k,v in artifact.items():
        args.extend(["--" + k, v])
    _, loaded, _ = launcher.reviewed_bundle(action.bundle, artifact,
                          action.approval, action.launcher_approval, execution=True)
    expected = {loaded.profile.tool_prefix + "_" + spec.name for spec in TOOLS}
    seconds = min(action.seconds,
                  (action.expires - datetime.now(timezone.utc)).total_seconds(),
                  (catalog.expires - datetime.now(timezone.utc)).total_seconds())
    require(seconds > 0, "execution expired")
    path = catalog.path.parent / ("response-" + action.action_id + ".json")
    require(not path.exists() and not path.is_symlink(), "existing response")
    async with asyncio.timeout(seconds):
        async with Client(StdioServerParameters(command=sys.executable, args=args,
                                cwd=str(launcher.ROOT), env=launcher.worker_environment()),
                          read_timeout_seconds=action.seconds) as client:
            inventory = (await client.list_tools()).tools
            require(len(inventory) == len(expected) and
                    {t.name for t in inventory} == expected and action.tool in expected,
                    "tool inventory mismatch")
            require((action.bundle / "dispatch.started").read_text(encoding="ascii") ==
                    action.approval, "dispatch marker mismatch")
            audit = action.bundle / "audit.jsonl"
            if audit.exists():
                require(not any(parse(line).get("event") == "reserved"
                                for line in audit.read_bytes().splitlines()),
                        "dispatch during discovery")
            # Exactly one call; the external caller chose this reviewed route.
            response = await client.call_tool(action.tool, action.arguments())
            result = response.structured_content
            require(isinstance(result, dict), "structured result missing")
            private_save(path, result)
            require(not getattr(response, "is_error", getattr(response, "isError", False)),
                    "MCP tool returned an error")
        # Closing the SDK session is part of acceptance. No implicit retry.
        until = time.monotonic() + 5
        while not (action.bundle / "launcher-summary.json").is_file():
            require(time.monotonic() < until, "missing launcher summary")
            await asyncio.sleep(.05)
        technical = verify_result(action.bundle, artifact, action, result)
    return dict(status="ok", action_id=action.action_id, bank_id=action.bank_id, tool=action.tool,
                result=result, technical=technical)


def build_local_server(catalog, *, execute=execute_local):
    """The production entrypoint is stdio; injected executor is for tests only."""
    from mcp.server.mcpserver import MCPServer
    from mcp.types import ToolAnnotations

    server = MCPServer("Shahab local mission",
        instructions="Only independently reviewed public reads in this local mission. "
                     "Choose a bank and operation yourself. Do not repeat failed calls. "
                     "No authorization or configuration can be created through tools.")
    lock = asyncio.Lock()

    async def list_authorized_reads(bank_id: str | None = None) -> InventoryResult:
        """List remaining reviewed operations. No network or approval consumption."""
        try:
            return InventoryResult(status="ok", actions=catalog.discover(bank_id))
        except (ValueError, OSError):
            return InventoryResult(status="blocked", actions=[])

    async def call_authorized_read(bank_id: str, tool: str, arguments: dict[str, Any]) -> MissionReadResult:
        """Select and invoke one exact reviewed read. No automatic retry."""
        async with lock:
            try:
                action = catalog.claim(bank_id, tool, arguments)
            except (ValueError, OSError):
                return MissionReadResult(status="blocked", reason="selection_or_claim_denied")
            try:
                return MissionReadResult.model_validate(await execute(catalog, action))
            except Exception as exc:
                # Do not reveal private paths, secrets or raw exception strings.
                # A claim remains spent even when startup/transport fails.
                return MissionReadResult(status="blocked", action_id=action.action_id,
                        reason="execution_or_evidence_incomplete",
                        error_type=type(exc).__name__)
    server.add_tool(list_authorized_reads, structured_output=True,
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                   idempotentHint=True, openWorldHint=False))
    server.add_tool(call_authorized_read, structured_output=True,
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                   idempotentHint=False, openWorldHint=True))
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mission", required=True, type=Path)
    parser.add_argument("--mission-sha256", required=True)
    args = parser.parse_args()
    try:
        # This local process is not an authorization or remote access service.
        import independent_mcp_launcher as launcher
        catalog = open_catalog(args.mission, args.mission_sha256)
        launcher.runner.verify(**dict(catalog.artifact))
        build_local_server(catalog).run(transport="stdio")
        return 0
    except Exception as exc:
        print("Local mission stopped: " + type(exc).__name__, file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
