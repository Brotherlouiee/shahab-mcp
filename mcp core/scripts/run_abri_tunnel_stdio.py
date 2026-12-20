"""Private tunnel child for policy-bound public reads using the existing launcher.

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
from authorized_live_read_host import AuthorizedLiveReadHost, ReadScope, ReviewedGrant, LiveReadBlocked
from mission_catalog import open_catalog, safe_bundle, canonical, positive
from local_mission_server import execute_local
from jsonschema import Draft202012Validator
from unified_local_runtime import SPECS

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
        if not isinstance(p, dict) or type(p.get("version")) is not int or p["version"] not in (1, 2):
            raise ValueError("invalid standing scope")
        self.version = p["version"]
        # Never reinterpret a previously approved one-use pilot as a
        # multi-use grant. V2 requires a new independently pinned policy.
        if self.version == 2:
            keys |= {"budget", "post_missions"}
        if set(p) != keys or (
            p["purpose"] != ("owner-approved-private-tunnel-public-get" if self.version == 1
                             else "owner-approved-private-tunnel-public-read")
            or not isinstance(p["owner_ref"], str) or not re.fullmatch(r"[a-zA-Z0-9._:-]{8,100}", p["owner_ref"])
            or p["tunnel_id"] != tunnel or not re.fullmatch(r"tunnel_[a-f0-9]{32}", tunnel)
            or not isinstance(p["banks"], dict) or not p["banks"]
            or any(not re.fullmatch(r"[a-z][a-z0-9_]{1,31}", bank) for bank in p["banks"])
            or (self.version == 1 and set(p["banks"]) != set(BANKS))
        ):
            raise ValueError("invalid standing scope")
        self.expires = datetime.fromisoformat(p["expires"])
        if self.expires.tzinfo is None or not datetime.now(timezone.utc) < self.expires <= (
            datetime.now(timezone.utc) + timedelta(hours=2)
        ):
            raise ValueError("standing scope expiry invalid")
        self.root, self.policy = path.parent, p
        get.runner.verify(**p["artifact"])
        self.banks = tuple(p["banks"])
        self.profiles = {bank: self.load_bank(bank) for bank in self.banks}
        self.scope = ReadScope(tunnel, pin)
        self.active: dict[str, ReviewedGrant] = {}
        self.catalogs = ()
        if self.version == 2:
            self.catalogs = self.load_post_missions()
            self.validate_budget()

    def load_bank(self, bank):
        row = self.policy["banks"][bank]
        fields = {"profile", "profile_sha256", "tools", "requests", "response_bytes",
                  "total_bytes", "max_calls"}
        if self.version == 2:
            fields |= {"max_sessions", "seconds", "domains", "seeds", "catalog_reads"}
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("bank scope fields")
        if not isinstance(row["profile"], str) or not re.fullmatch(r"[a-zA-Z0-9_-]+\.json", row["profile"]):
            raise ValueError("relative profile name required")
        p = self.root / row["profile"]
        raw = read_pin(p, row["profile_sha256"], 2**20)
        profile = get.load_profile(p).profile
        domains = set(profile.official_domains)
        approved = row["domains"] if self.version == 2 else [BANKS[bank]]
        from urllib.parse import urlsplit
        if (not isinstance(approved, list) or not approved
                or any(not isinstance(d, str) or d not in domains for d in approved)
                or len(set(approved)) != len(approved)
                or urlsplit(profile.base_url).hostname not in approved):
            raise ValueError("invalid independently approved bank domains")
        if profile.bank_id != bank or (
            self.version == 1 and domains != {BANKS[bank]}
        ) or (
            profile.read_contracts or profile.runtime.replay_directory
            or profile.runtime.cache_ttl_seconds or profile.runtime.max_redirects
        ):
            raise ValueError("not a bank-scoped fresh public GET profile")
        # No catalogue-follow rules are implicitly added. V2 explicitly pins
        # the permitted seed subset and exact destinations independently.
        from shahab_mcp_core.source import SourceClient
        seeds = sorted({
            SourceClient.canonical_url(url)
            for family in (profile.source_routes, profile.category_routes)
            for urls in family.values() for url in urls
        })
        if self.version == 2:
            selected = row["seeds"]
            if (not isinstance(selected, list) or not selected
                    or any(not isinstance(s, str) or s not in seeds for s in selected)
                    or len(selected) != len(set(selected))):
                raise ValueError("invalid approved seed subset")
            seeds = sorted(selected)
        if not seeds or any(
            urlsplit(s).scheme != "https" or urlsplit(s).netloc not in approved for s in seeds
        ):
            raise ValueError("source outside the bank scope")
        tools = row["tools"]
        if not isinstance(tools, list) or not tools or not all(isinstance(t, str) and t in get.STANDARD for t in tools):
            raise ValueError("invalid tool scope")
        if len(set(tools)) != len(tools):
            raise ValueError("duplicate tools")
        limits = (
            ("requests", min(30, get.MAX_REQUESTS)), ("response_bytes", 2**20),
            ("total_bytes", min(12 * 2**20, get.MAX_BYTES)), ("max_calls", min(60, get.MAX_CALLS)),
        ) if self.version == 1 else (
            ("requests", get.MAX_REQUESTS), ("response_bytes", get.MAX_BYTES),
            ("total_bytes", get.MAX_BYTES), ("max_calls", get.MAX_CALLS),
            ("seconds", get.MAX_SECONDS),
        )
        for key, ceiling in limits:
            if type(row[key]) is not int or not 1 <= row[key] <= ceiling:
                raise ValueError("budget exceeds existing read-session ceiling")
        if not profile.runtime.max_response_bytes <= row["response_bytes"] <= row["total_bytes"]:
            raise ValueError("profile response budget mismatch")
        if self.version == 2:
            positive(row["max_sessions"])
            rules = row["catalog_reads"]
            if not isinstance(rules, list):
                raise ValueError("invalid catalogue scope")
            seen = set()
            for rule in rules:
                if not isinstance(rule, dict) or set(rule) != {"url", "parent", "ref", "max_bytes"}:
                    raise ValueError("invalid catalogue rule")
                url = rule["url"]
                if (not isinstance(url, str) or SourceClient.canonical_url(url) != url
                        or urlsplit(url).scheme != "https" or urlsplit(url).netloc not in approved
                        or url in seen or url in seeds or rule["parent"] not in seeds
                        or not isinstance(rule["ref"], str) or not rule["ref"].strip()
                        or type(rule["max_bytes"]) is not int
                        or not profile.runtime.max_response_bytes <= rule["max_bytes"] <= row["response_bytes"]):
                    raise ValueError("invalid approved catalogue destination")
                seen.add(url)
        return raw, seeds, profile.tool_prefix

    def load_post_missions(self):
        rows = self.policy["post_missions"]
        if not isinstance(rows, list):
            raise ValueError("invalid POST mission scope")
        catalogs, roots = [], set()
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"folder", "sha256"}:
                raise ValueError("invalid POST mission pin")
            folder = safe_bundle(self.root, row["folder"])
            if folder in roots:
                raise ValueError("duplicate POST mission")
            roots.add(folder)
            catalog = open_catalog(folder / "mission.json", row["sha256"])
            if dict(catalog.artifact) != self.policy["artifact"] or catalog.expires > self.expires:
                raise ValueError("POST mission scope mismatch")
            for action in catalog.actions:
                if action.bank_id not in self.profiles:
                    raise ValueError("POST bank outside standing scope")
                bank = self.policy["banks"][action.bank_id]
                # Catalog already verifies the independently pinned bundle.
                # A separately reviewed POST must also remain in this
                # standing authority's approved official-domain subset.
                if not catalog._consumed(action) and action.expires > datetime.now(timezone.utc):
                    file = action.bundle / "policy.json"
                    if file.is_symlink() or file.resolve() != file or not file.is_file():
                        raise ValueError("invalid POST policy input")
                    post_policy = json.loads(file.read_bytes())
                    if not set(post_policy["domains"]) <= set(bank["domains"]):
                        raise ValueError("POST domains outside standing scope")
                    reads = post_policy.get("reads")
                    if (not isinstance(reads, list) or len(reads) != 1
                            or reads[0].get("method") != "POST"):
                        raise ValueError("POST mission does not contain one POST read")
                prefix = self.profiles[action.bank_id][2] + "_"
                names = {prefix + name: name for name in SPECS}
                name = names.get(action.tool)
                # One standard tool may have both a GET projection and an
                # exact reviewed POST action. Method selection is explicit
                # at the agent boundary, and POST still requires catalog match.
                if (name is None
                        or not Draft202012Validator(SPECS[name].json_schema()).is_valid(action.arguments())):
                    raise ValueError("POST tool is outside the standard contract")
            catalogs.append(catalog)
        return tuple(catalogs)

    def validate_budget(self):
        budget = self.policy["budget"]
        if not isinstance(budget, dict) or set(budget) != {"sessions", "requests", "decoded_bytes", "seconds"}:
            raise ValueError("invalid aggregate standing budget")
        for value in budget.values():
            positive(value)
        total = dict(sessions=0, requests=0, decoded_bytes=0, seconds=0)
        # Charge the entire maximum before a session; never refund on failure,
        # restart, or a smaller actual dispatch. POST grants count even spent.
        for row in self.policy["banks"].values():
            n = row["max_sessions"]
            total["sessions"] += n
            total["requests"] += n * row["requests"]
            total["decoded_bytes"] += n * row["total_bytes"]
            total["seconds"] += n * row["seconds"]
        for catalog in self.catalogs:
            for action in catalog.actions:
                total["sessions"] += 1
                total["requests"] += action.requests
                total["decoded_bytes"] += action.decoded_bytes
                total["seconds"] += action.seconds
        if any(total[k] > budget[k] for k in total):
            raise ValueError("aggregate standing budget exceeded")

    def get_claims(self, bank):
        row = self.policy["banks"][bank]
        if self.version == 1:
            yield self.root / f".abri-read-{self.pin}-{bank}.claim"
        else:
            for index in range(row["max_sessions"]):
                yield self.root / f".abri-read-{self.pin}-{bank}-{index}.claim"

    def reserve(self, bank):
        for claim in self.get_claims(bank):
            try:
                with claim.open("xb") as f:
                    f.write(self.pin.encode("ascii"))
                    f.flush()
                    os.fsync(f.fileno())
                return
            except FileExistsError:
                continue
        raise ValueError("standing session budget exhausted")

    def release(self, grant):
        if self.version == 2 and self.active.get(grant.bank) == grant:
            self.active.pop(grant.bank)
        # Do not delete the claim or the one-use launcher markers.

    def available_get_tools(self, bank):
        if not self.valid():
            raise LiveReadBlocked("independent_approval_required")
        if bank in self.active or any(not p.exists() and not p.is_symlink() for p in self.get_claims(bank)):
            return tuple(self.policy["banks"][bank]["tools"])
        return ()

    def post_routes(self, bank):
        if not self.valid():
            raise LiveReadBlocked("independent_approval_required")
        prefix = self.profiles[bank][2] + "_"
        return [(catalog, route, route["tool"][len(prefix):])
                for catalog in self.catalogs if catalog.expires > datetime.now(timezone.utc)
                for route in catalog.discover(bank)]

    def select_post(self, bank, name, arguments):
        target = canonical(arguments)
        for catalog, route, tool in self.post_routes(bank):
            if name == tool and target == canonical(route["arguments"]):
                return catalog, route["tool"]
        return None

    async def dispatch_post(self, bank, selected, arguments):
        # Only the existing independently reviewed catalogue can consume an
        # exact action. No POST bundle, URL, body or approval is minted here.
        if not self.valid():
            raise LiveReadBlocked("independent_approval_required")
        catalog, tool = selected
        try:
            action = catalog.claim(bank, tool, arguments)
            return await execute_local(catalog, action)
        except Exception:
            raise LiveReadBlocked("reviewed_post_unavailable") from None

    def valid(self) -> bool:
        if datetime.now(timezone.utc) >= self.expires:
            return False
        return read_pin(self.path, self.pin, 65536) == self.raw

    def materialize(self, bank: str) -> ReviewedGrant:
        row = self.policy["banks"][bank]
        profile, seeds, _ = self.profiles[bank]
        # Reserve one of the independently approved slots durably, before
        # producing any bundle. Even a failed preparation spends that slot.
        self.reserve(bank)
        seconds = row["seconds"] if self.version == 2 else 60
        folder = Path(tempfile.mkdtemp(prefix=f"get-{bank}-", dir=self.root)).resolve(strict=True)
        (folder / "bank.json").write_bytes(profile)
        expires = min(self.expires, datetime.now(timezone.utc)+timedelta(minutes=3)).isoformat()
        ref = self.policy["owner_ref"]
        pins = self.policy["artifact"]
        plan = dict(run_id=folder.name, mission_id="abri-private-tunnel-get", approval_ref=ref,
                    module="public_get_session", bank_sha256=get.authority.digest(get.HERE),
                    mode="live", status="APPROVED", core_wheel={"sha256": pins["wheel"]},
                    deadline_seconds=seconds)

        def write(name, value):
            data = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
            (folder / name).write_bytes(data)
            return digest(data)

        plan_pin = write("plan.json", plan)
        policy = {k:v for k,v in plan.items() if k not in ("core_wheel","deadline_seconds")}
        policy.update(
            version=1, bank_id=bank, profile_sha256=digest(profile), plan_sha256=plan_pin,
            core_sha256=pins["wheel"], launcher_sha256=get.authority.digest(get.authority.__file__),
            units="dispatch/decoded_bytes/seconds",
            domains=row["domains"] if self.version == 2 else [BANKS[bank]], requests=row["requests"],
            total_bytes=row["total_bytes"], response_bytes=row["response_bytes"], seconds=seconds,
            expires=expires, seeds=seeds, reads=[], redirects=[], cache=[], replay=[],
            catalog_reads=[dict(rule, operation="read_source", method="GET",
                                parent_evidence="same_session", expires=expires)
                           for rule in row.get("catalog_reads", [])],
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
        if scope != self.scope or bank not in self.banks or tool not in self.policy["banks"][bank]["tools"]:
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
    parser.add_argument("--review-only", action="store_true",
                        help="Validate the pinned policy and list available routes without dispatch.")
    args = parser.parse_args()
    try:
        # Provisioned by the Windows operator, not accepted from MCP. There
        # is deliberately no unauthenticated HTTP listener in this mode.
        policy = StandingScope(Path(os.environ["ABRI_STANDING_POLICY"]),
                               os.environ["ABRI_STANDING_POLICY_SHA256"],
                               os.environ["ABRI_PRIVATE_TUNNEL_ID"])
    except (OSError, ValueError, TypeError, KeyError) as exc:
        missing = f": {exc.args[0]}" if isinstance(exc, KeyError) else ""
        parser.error("private tunnel or preapproved host policy unavailable" + missing)

    if args.review_only:
        print(json.dumps({"status": "REVIEW_ONLY", "version": policy.version,
                          "banks": {bank: {"get_tools": policy.available_get_tools(bank),
                                           "post_actions": [route["tool"] for _, route, _ in policy.post_routes(bank)]}
                                    for bank in policy.banks}, "bank_network_calls": 0}, ensure_ascii=True))
        return

    async def bind(bank):
        return AgentBinding(policy.scope, bank) if bank in policy.banks and policy.valid() else None

    build_authorized_agent_server(
        {bank: AuthorizedLiveReadHost(bank=bank, resolve_grant=policy.resolve,
                                      release_grant=policy.release) for bank in policy.banks},
        resolve_bank_binding=bind, isolated_stdio=True, seconds=get.MAX_SECONDS,
        standing_routes=policy if policy.version == 2 else None,
    ).run(transport="stdio")


if __name__ == "__main__":
    main()
