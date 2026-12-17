"""Bank-neutral, offline-only profile development and MCP tool diagnostics.

No bank network, subprocess, installation or arbitrary file access is exposed.
A locally trusted manifest pins profile and fixture data; no caller supplies a
path, URL to fetch, command, or authority. The actual installed Core processes
fixtures using one registry per bank. Mock results never count as live evidence.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import sys
import tempfile
from typing import Any

import httpx
from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mission_catalog import digest, parse, pin, positive, require, identifier
from mission_catalog import expiry
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.contracts import TOOLS
from shahab_mcp_core.profile import BankProfile, load_profile
from shahab_mcp_core.source import SourceClient

MAX_MANIFEST_BYTES = 8_000_000
MAX_FIXTURES = 200
MAX_BANKS = 32
MAX_CALLS = 200
MAX_REQUESTS = 400
MAX_BYTES = 40_000_000
MEDIA = {"text/html", "text/plain", "text/csv", "application/json",
         "application/xml", "text/xml", "application/rss+xml", "application/atom+xml"}


def deny_network(event, args):
    # CPython's Windows asyncio loopback socketpair is IPC, not a bank read.
    if (event == "socket.connect" and args[1][0] in ("127.0.0.1", "::1")
            and sys._getframe(1).f_code is socket._fallback_socketpair.__code__):
        return
    if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.gethostbyname"):
        raise PermissionError("offline development: network denied")


def offline_provenance(value):
    """Tag all nested Core provenance, not just the envelope."""
    if isinstance(value, dict):
        out = {k:offline_provenance(v) for k,v in value.items()}
        if "freshness" in out:
            out["freshness"] = "offline"
        if "tls_verification" in out:
            out["tls_verification"] = "not_applicable_fixture"
        if "cache_origin" in out:
            out["cache_origin"] = "synthetic_fixture"
        if "network_attempts" in out:
            out["network_attempts"] = 0
        return out
    if isinstance(value, list):
        return [offline_provenance(v) for v in value]
    return value


class BankFixture:
    def __init__(self, work, row, budget):
        require(type(row) is dict and set(row) == {"profile", "fixtures"},
                "invalid bank development row")
        profile = BankProfile.model_validate(row["profile"])
        require(not profile.read_contracts and not profile.runtime.replay_directory,
                "GET fixture development only")
        # Work paths are internally assigned and never supplied by a caller.
        data = profile.model_dump(mode="json")
        data["runtime"].update(state_dir="state", evidence_dir="evidence",
                               cache_ttl_seconds=0, max_redirects=0)
        self.root = work / profile.bank_id / "profile"
        self.root.mkdir(parents=True, exist_ok=False)
        path = self.root / "bank.json"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        loaded = load_profile(path)
        self.bank_id = profile.bank_id
        self.prefix = profile.tool_prefix
        self.specs = {self.prefix+"_"+s.name:s for s in TOOLS}
        self.fixtures = {}
        rows = row["fixtures"]
        require(type(rows) is list and 0 < len(rows) <= MAX_FIXTURES,
                "invalid fixture count")
        self.fixture_bytes = 0
        for f in rows:
            require(type(f) is dict and set(f) == {"url","content_type","body"},
                    "invalid fixture row")
            url, media, body = f["url"], f["content_type"], f["body"]
            require(type(url) is str and type(body) is str and media in MEDIA,
                    "invalid fixture data")
            from urllib.parse import urlsplit
            parts = urlsplit(url)
            require(parts.scheme == "https" and parts.hostname in profile.official_domains
                    and parts.port in (None,443) and parts.username is None
                    and not parts.fragment and SourceClient.canonical_url(url) == url
                    and url not in self.fixtures, "invalid fixture URL")
            raw = body.encode("utf-8")
            require(0 < len(raw) <= profile.runtime.max_response_bytes,
                    "fixture response too large")
            self.fixture_bytes += len(raw)
            require(self.fixture_bytes <= MAX_BYTES,"fixture input budget exceeded")
            self.fixtures[url] = (media, raw)
        self.budget = budget
        self.sent = 0
        self.client = SourceClient(loaded, transport=httpx.MockTransport(self.respond))
        self.adapter = GenericBankAdapter(loaded, client=self.client)

    def respond(self, req):
        # No fallback whatsoever, including for discovered links.
        if self.budget["requests_used"] >= self.budget["requests"]:
            raise httpx.TransportError("fixture request budget exceeded")
        self.budget["requests_used"] += 1
        if req.method != "GET" or str(req.url) not in self.fixtures:
            raise httpx.TransportError("fixture missing or method denied")
        media, body = self.fixtures[str(req.url)]
        if self.budget["bytes_used"] + len(body) > self.budget["decoded_bytes"]:
            raise httpx.TransportError("fixture byte budget exceeded")
        self.budget["bytes_used"] += len(body)
        self.sent += 1
        return httpx.Response(200, content=body, headers={"content-type":media})

    def inventory(self):
        return [{"name":name, "description":s.description, "input_schema":s.json_schema()}
                for name,s in self.specs.items()]

    def call(self, tool, arguments):
        require(tool in self.specs and type(arguments) is dict, "unknown tool or arguments")
        spec = self.specs[tool]
        require(Draft202012Validator(spec.json_schema()).is_valid(arguments),
                "invalid tool arguments")
        require(self.budget["calls_used"] < self.budget["calls"], "tool call budget exceeded")
        require(self.budget["requests_used"] < self.budget["requests"],
                "fixture request budget exhausted")
        self.budget["calls_used"] += 1
        values = {k:v for k,_,v,_ in spec.fields if v is not ...} | arguments
        before = self.sent
        result = self.adapter.call(spec.name, values).model_dump(mode="json")
        return {"bank_id":self.bank_id, "tool":tool, "mode":"offline_fixture",
                "result":offline_provenance(result), "fixture_responses":self.sent-before,
                "live_acceptance":"NOT_EVALUATED", "semantic_acceptance":"NOT_EVALUATED"}

    def close(self):
        self.client.close()


class DevelopmentSession:
    def __init__(self, path, expected_digest, *, work):
        path = Path(path)
        require(path.is_absolute() and path.resolve() == path and path.is_file()
                and not path.is_symlink() and path.stat().st_size <= MAX_MANIFEST_BYTES,
                "invalid private development manifest")
        self.path, self.expected_digest = path, pin(expected_digest)
        raw = path.read_bytes()
        require(len(raw) <= MAX_MANIFEST_BYTES and digest(raw) == self.expected_digest,
                "development manifest pin mismatch")
        doc = parse(raw)
        require(type(doc) is dict and set(doc) == {
            "version","mode","expires","artifact","budget","banks"
        } and type(doc["version"]) is int and doc["version"] == 1
                and doc["mode"] == "offline_fixture", "invalid development manifest")
        self.expires = expiry(doc["expires"])
        self.check()
        import run_post_candidate as runner
        runner.verify(**doc["artifact"])
        budget = doc["budget"]
        require(type(budget) is dict and set(budget) == {"calls","requests","decoded_bytes"},
                "invalid development budget")
        for k, limit in (("calls",MAX_CALLS),("requests",MAX_REQUESTS),("decoded_bytes",MAX_BYTES)):
            require(positive(budget[k]) <= limit,"development budget exceeds hard cap")
        self.budget = dict(budget, calls_used=0, requests_used=0, bytes_used=0)
        rows = doc["banks"]
        require(type(rows) is list and 0 < len(rows) <= MAX_BANKS,"invalid bank count")
        self.banks = {}
        try:
            for row in rows:
                bank = BankFixture(work,row,self.budget)
                require(bank.bank_id not in self.banks,"duplicate bank")
                self.banks[bank.bank_id] = bank
            require(sum(b.fixture_bytes for b in self.banks.values()) <= MAX_BYTES,
                    "aggregate fixture input budget exceeded")
        except BaseException:
            self.close()
            raise

    def check(self):
        require(datetime.now(timezone.utc) < self.expires,"development expired")
        require(digest(self.path.read_bytes()) == self.expected_digest,"development manifest changed")

    def inventory(self, bank_id=None):
        self.check()
        if bank_id is not None:
            identifier(bank_id)
        return [{"bank_id":b.bank_id, "tools":b.inventory()}
                for b in self.banks.values() if bank_id is None or b.bank_id == bank_id]

    def call(self, bank_id, tool, arguments):
        self.check()
        require(bank_id in self.banks,"unknown bank")
        return self.banks[bank_id].call(tool,arguments)

    def close(self):
        for bank in self.banks.values():
            bank.close()


class DevelopmentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str
    data: dict[str, Any]


def build_server(session):
    from mcp.server.mcpserver import MCPServer
    from mcp.types import ToolAnnotations
    server = MCPServer("Shahab offline profile development",
        instructions="Synthetic fixture results only. Choose bank and tool; use returned IDs for dependent calls. No live network or commands.")
    lock = asyncio.Lock()

    async def development_inventory(bank_id: str | None = None) -> DevelopmentResult:
        """Discover actual installed tool schemas for pinned profiles."""
        try:
            return DevelopmentResult(status="ok",data={"banks":session.inventory(bank_id),
                "mode":"offline_fixture"})
        except (ValueError,OSError):
            return DevelopmentResult(status="blocked",data={"mode":"offline_fixture"})

    async def development_call(bank_id: str, tool: str, arguments: dict[str, Any]) -> DevelopmentResult:
        """Run a selected installed Core tool against fixtures, retaining bank-local registry."""
        async with lock:
            try:
                return DevelopmentResult(status="ok",data=session.call(bank_id,tool,arguments))
            except (ValueError,OSError):
                return DevelopmentResult(status="blocked",data={"mode":"offline_fixture"})

    for fn in (development_inventory,development_call):
        server.add_tool(fn,structured_output=True,annotations=ToolAnnotations(
            readOnlyHint=True,destructiveHint=False,idempotentHint=False,openWorldHint=False))
    return server


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--manifest-sha256",required=True)
    args=p.parse_args()
    try:
        require(sys.flags.isolated and not sys.flags.optimize, "isolated Python required")
        sys.addaudithook(deny_network)
        # All internal evidence is disposable fixture scratch, not live proof.
        with tempfile.TemporaryDirectory(prefix="shahab-offline-development-") as td:
            session=DevelopmentSession(args.manifest,args.manifest_sha256,work=Path(td).resolve())
            try:
                build_server(session).run(transport="stdio")
            finally:
                session.close()
        return 0
    except Exception as exc:
        print("Offline development stopped: "+type(exc).__name__,file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
