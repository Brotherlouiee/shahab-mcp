"""Private tunnel child for public GET only, using a preapproved host policy.

No listener, OAuth service, caller-supplied grants, or per-question approval files.
The tunnel administrator must restrict use before executing this child.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import public_get_session as get
from authorized_agent_mcp import AgentBinding, build_authorized_agent_server
from authorized_live_read_host import AuthorizedLiveReadHost, ReadScope, ReviewedGrant

BANKS = {"saman": "www.sb24.com", "tourism": "www.tourismbank.ir"}
PIN = re.compile(r"[a-f0-9]{64}")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_pin(path: Path, pin: str, limit: int) -> bytes:
    if not PIN.fullmatch(pin) or not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("pinned private file required")
    if path.is_symlink() or not path.is_file():
        raise ValueError("regular private file required")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    if len(raw) > limit or digest(raw) != pin:
        raise ValueError("policy input mismatch")
    return raw


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


class StandingScope:
    def __init__(self, path: Path, pin: str, tunnel: str):
        self.path, self.pin = path, pin
        self.raw = read_pin(path, pin, 65536)
        p = json.loads(self.raw, object_pairs_hook=unique)
        keys = {"version", "purpose", "owner_ref", "expires", "tunnel_id", "artifact", "banks"}
        if not isinstance(p, dict) or set(p) != keys or type(p["version"]) is not int or p["version"] != 1 or (
            p["purpose"] != "owner-approved-private-tunnel-public-get"
            or not isinstance(p["owner_ref"], str) or not re.fullmatch(r"[a-zA-Z0-9._:-]{8,100}", p["owner_ref"])
            or p["tunnel_id"] != tunnel or not re.fullmatch(r"tunnel_[a-f0-9]{32}", tunnel)
            or not isinstance(p["banks"], dict) or set(p["banks"]) != set(BANKS)
        ):
            raise ValueError("invalid standing scope")
        self.expires = datetime.fromisoformat(p["expires"])
        if self.expires.tzinfo is None or not datetime.now(timezone.utc) < self.expires <= (
            datetime.now(timezone.utc) + timedelta(hours=2)
        ):
            raise ValueError("standing scope expiry invalid")
        self.root, self.policy = path.parent, p
        get.runner.verify(**p["artifact"])
        self.profiles = {bank: self.load_bank(bank) for bank in BANKS}
        self.scope = ReadScope(tunnel, pin)
        self.active: dict[str, ReviewedGrant] = {}

    def load_bank(self, bank):
        row = self.policy["banks"][bank]
        if not isinstance(row, dict) or set(row) != {
            "profile", "profile_sha256", "tools", "requests", "response_bytes", "total_bytes", "max_calls"
        }:
            raise ValueError("bank scope fields")
        if not isinstance(row["profile"], str) or not re.fullmatch(r"[a-zA-Z0-9_-]+\.json", row["profile"]):
            raise ValueError("relative profile name required")
        p = self.root / row["profile"]
        raw = read_pin(p, row["profile_sha256"], 2**20)
        profile = get.load_profile(p).profile
        if profile.bank_id != bank or set(profile.official_domains) != {BANKS[bank]} or (
            profile.read_contracts or profile.runtime.replay_directory
            or profile.runtime.cache_ttl_seconds or profile.runtime.max_redirects
        ):
            raise ValueError("not a bank-scoped fresh public GET profile")
        # No catalogue-follow rules are implicitly added. Only pinned profile seeds.
        from shahab_mcp_core.source import SourceClient
        seeds = sorted({
            SourceClient.canonical_url(url)
            for family in (profile.source_routes, profile.category_routes)
            for urls in family.values() for url in urls
        })
        from urllib.parse import urlsplit
        if not seeds or any(
            urlsplit(s).scheme != "https" or urlsplit(s).netloc != BANKS[bank] for s in seeds
        ):
            raise ValueError("source outside the bank scope")
        tools = row["tools"]
        if not isinstance(tools, list) or not tools or not all(isinstance(t, str) and t in get.STANDARD for t in tools):
            raise ValueError("invalid tool scope")
        if len(set(tools)) != len(tools):
            raise ValueError("duplicate tools")
        for key, ceiling in (
            ("requests", min(30, get.MAX_REQUESTS)), ("response_bytes", 2**20),
            ("total_bytes", min(12 * 2**20, get.MAX_BYTES)), ("max_calls", min(60, get.MAX_CALLS)),
        ):
            if type(row[key]) is not int or not 1 <= row[key] <= ceiling:
                raise ValueError("budget exceeds pilot scope")
        if row["response_bytes"] > row["total_bytes"]:
            raise ValueError("response budget exceeds total")
        return raw, seeds

    def valid(self) -> bool:
        if datetime.now(timezone.utc) >= self.expires:
            return False
        return read_pin(self.path, self.pin, 65536) == self.raw

    def materialize(self, bank: str) -> ReviewedGrant:
        row = self.policy["banks"][bank]
        profile, seeds = self.profiles[bank]
        # A claim is irreversible and survives restarts; this approved pilot
        # can create at most one bounded session per bank even on failure.
        claim = self.root / f".abri-read-{self.pin}-{bank}.claim"
        with claim.open("xb") as f:
            f.write(self.pin.encode("ascii"))
        folder = Path(tempfile.mkdtemp(prefix=f"get-{bank}-", dir=self.root)).resolve(strict=True)
        (folder / "bank.json").write_bytes(profile)
        expires = min(self.expires, datetime.now(timezone.utc)+timedelta(minutes=3)).isoformat()
        ref = self.policy["owner_ref"]
        pins = self.policy["artifact"]
        plan = dict(run_id=folder.name, mission_id="abri-private-tunnel-get", approval_ref=ref,
                    module="public_get_session", bank_sha256=get.authority.digest(get.HERE),
                    mode="live", status="APPROVED", core_wheel={"sha256": pins["wheel"]},
                    deadline_seconds=60)

        def write(name, value):
            data = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
            (folder / name).write_bytes(data)
            return digest(data)

        plan_pin = write("plan.json", plan)
        policy = {k:v for k,v in plan.items() if k not in ("core_wheel","deadline_seconds")}
        policy.update(
            version=1, bank_id=bank, profile_sha256=digest(profile), plan_sha256=plan_pin,
            core_sha256=pins["wheel"], launcher_sha256=get.authority.digest(get.authority.__file__),
            units="dispatch/decoded_bytes/seconds", domains=[BANKS[bank]], requests=row["requests"],
            total_bytes=row["total_bytes"], response_bytes=row["response_bytes"], seconds=60,
            expires=expires, seeds=seeds, reads=[], redirects=[], cache=[], replay=[], catalog_reads=[],
        )
        policy_pin = write("policy.json", policy)
        approval = dict(version=1, status="APPROVED", purpose="local-public-get-session",
                        bundle_path=str(folder), artifact=pins, code=get.code_pins(),
                        inputs={"bank.json": digest(profile), "plan.json": plan_pin, "policy.json": policy_pin},
                        authorization_ref=ref, tools=row["tools"], max_calls=row["max_calls"], expires=expires)
        ap = write("get-session.json", approval)
        get.reviewed_session(folder, ap)
        return ReviewedGrant(self.scope, bank, folder, ap)

    async def resolve(self, scope, bank, tool):
        if scope != self.scope or bank not in BANKS or tool not in self.policy["banks"][bank]["tools"]:
            return None
        try:
            if not self.valid():
                return None
            if bank not in self.active:
                self.active[bank] = self.materialize(bank)
            return self.active[bank]
        except (OSError, ValueError):
            return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.parse_args()
    del args
    try:
        # Provisioned by the Windows operator, not accepted from MCP. There
        # is deliberately no unauthenticated HTTP listener in this mode.
        policy = StandingScope(Path(os.environ["ABRI_STANDING_POLICY"]),
                               os.environ["ABRI_STANDING_POLICY_SHA256"],
                               os.environ["ABRI_PRIVATE_TUNNEL_ID"])
    except (OSError, ValueError, TypeError, KeyError) as exc:
        missing = f": {exc.args[0]}" if isinstance(exc, KeyError) else ""
        parser.error("private tunnel or preapproved host policy unavailable" + missing)

    async def bind(bank):
        return AgentBinding(policy.scope, bank) if bank in BANKS and policy.valid() else None

    build_authorized_agent_server(
        {bank: AuthorizedLiveReadHost(bank=bank, resolve_grant=policy.resolve) for bank in BANKS},
        resolve_bank_binding=bind, isolated_stdio=True, seconds=60,
    ).run(transport="stdio")


if __name__ == "__main__":
    main()
