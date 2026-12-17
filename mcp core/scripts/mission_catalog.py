"""Bank-neutral local mission catalogue for the existing PR23 launcher.

A trusted local operator pins a mission document independently. Each action
references an already reviewed, fresh PR23 bundle. Discovery is read-only.
This module grants no authority, installs no software, and opens no remote
listener. Existing per-read approval and Host enforcement remain mandatory.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType

ID = re.compile(r"[a-zA-Z0-9_-]{1,100}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
ARTIFACT_KEYS = frozenset(("version", "wheel", "manifest", "lock"))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def parse(raw):
    def invalid(_):
        raise ValueError("non-finite JSON")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def expiry(value):
    require(isinstance(value, str), "invalid expiry")
    result = datetime.fromisoformat(value)
    require(result.tzinfo is not None, "expiry offset required")
    return result.astimezone(timezone.utc)


def identifier(value):
    require(isinstance(value, str) and ID.fullmatch(value), "invalid identifier")
    return value


def pin(value):
    require(isinstance(value, str) and SHA.fullmatch(value), "invalid digest")
    return value


def positive(value):
    require(type(value) is int and value > 0, "invalid budget")
    return value


def safe_bundle(root, value):
    # One relative child directory, not arbitrary paths supplied by a caller.
    identifier(value)
    path = root / value
    require(path.is_dir() and not path.is_symlink() and path.resolve() == path,
            "invalid private bundle directory")
    return path


@dataclass(frozen=True)
class Action:
    action_id: str
    bank_id: str
    tool: str
    arguments_json: str
    bundle: Path
    approval: str
    launcher_approval: str
    requests: int
    decoded_bytes: int
    seconds: int

    def arguments(self):
        return parse(self.arguments_json)

    def describe(self):
        return dict(action_id=self.action_id, bank_id=self.bank_id,
                    tool=self.tool, arguments=self.arguments(),
                    max_requests=self.requests,
                    max_decoded_bytes=self.decoded_bytes, seconds=self.seconds)


class MissionCatalog:
    """Immutable selection plus revalidation; not a remote authentication layer."""
    def __init__(self, path, expected_digest, *, verify_bundle):
        path = Path(path)
        require(path.is_absolute() and path.is_file() and not path.is_symlink()
                and path.resolve() == path, "private absolute mission file required")
        raw = path.read_bytes()
        require(digest(raw) == pin(expected_digest), "mission pin mismatch")
        data = parse(raw)
        require(type(data) is dict and set(data) == {
            "version", "mission_id", "expires", "artifact", "budget", "actions"
        } and type(data["version"]) is int and data["version"] == 1,
                "invalid mission fields")
        self.path, self.expected_digest = path, expected_digest
        self.mission_id = identifier(data["mission_id"])
        self.expires = expiry(data["expires"])
        require(self.expires > datetime.now(timezone.utc), "mission expired")
        artifact = data["artifact"]
        require(type(artifact) is dict and set(artifact) == ARTIFACT_KEYS
                and isinstance(artifact["version"], str) and artifact["version"],
                "invalid artifact")
        for k in ("wheel", "manifest", "lock"):
            pin(artifact[k])
        self.artifact = MappingProxyType(artifact)
        budget = data["budget"]
        require(type(budget) is dict and set(budget) == {
            "actions", "requests", "decoded_bytes", "seconds"
        }, "invalid mission budget")
        for v in budget.values():
            positive(v)
        rows = data["actions"]
        require(type(rows) is list and 0 < len(rows) <= budget["actions"],
                "action budget exceeded")
        self._verify_bundle = verify_bundle
        actions, names, folders, routes, run_ids = [], set(), set(), set(), set()
        totals = dict(requests=0, decoded_bytes=0, seconds=0)
        for row in rows:
            require(type(row) is dict and set(row) == {
                "action_id", "bundle", "approval", "launcher_approval"
            }, "invalid action fields")
            name = identifier(row["action_id"])
            bundle = safe_bundle(path.parent, row["bundle"])
            ap, lp = pin(row["approval"]), pin(row["launcher_approval"])
            require(name not in names and bundle not in folders, "duplicate action or bundle")
            policy, loaded, _ = verify_bundle(bundle, dict(self.artifact), ap, lp,
                                               execution=True)
            # Bound to the same mission, but independent run identities.
            require(policy["mission_id"] == self.mission_id and
                    policy["run_id"] not in run_ids, "mission/run mismatch")
            require(expiry(policy["expires"]) <= self.expires,
                    "bundle expiry exceeds mission")
            require(len(policy["reads"]) == 1, "one read per contained worker")
            rule = policy["reads"][0]
            from run_post_candidate import selection
            args = canonical(selection(rule))
            bank = identifier(loaded.profile.bank_id)
            require(bank == policy["bank_id"], "bank mismatch")
            tool = identifier(loaded.profile.tool_prefix + "_" + rule["operation"])
            route = (bank, tool, args)
            require(route not in routes, "ambiguous action")
            action = Action(name, bank, tool, args, bundle, ap, lp,
                            positive(policy["requests"]), positive(policy["total_bytes"]),
                            positive(policy["seconds"]))
            actions.append(action)
            names.add(name); folders.add(bundle); routes.add(route)
            run_ids.add(policy["run_id"])
            totals["requests"] += action.requests
            totals["decoded_bytes"] += action.decoded_bytes
            totals["seconds"] += action.seconds
        require(all(totals[k] <= budget[k] for k in totals), "mission budget exceeded")
        self.actions = tuple(actions)
        self._check_mission()

    def _check_mission(self):
        require(self.expires > datetime.now(timezone.utc), "mission expired")
        require(digest(self.path.read_bytes()) == self.expected_digest, "mission changed")

    def discover(self, bank_id=None):
        self._check_mission()
        if bank_id is not None:
            identifier(bank_id)
        # No worker startup, no approval consumption, no HTTP.
        return [a.describe() for a in self.actions
                if (bank_id is None or a.bank_id == bank_id)
                and not (a.bundle / "dispatch.started").exists()
                and not (self.path.parent / ("claimed-" + a.action_id)).exists()]

    def select(self, bank_id, tool, arguments):
        self._check_mission()
        identifier(bank_id); identifier(tool)
        require(type(arguments) is dict, "arguments must be an object")
        target = canonical(arguments)
        matches = [a for a in self.actions if
                   (a.bank_id, a.tool, a.arguments_json) == (bank_id, tool, target)]
        require(len(matches) == 1, "operation outside reviewed mission")
        a = matches[0]
        require(not (a.bundle / "dispatch.started").exists()
                and not (self.path.parent / ("claimed-" + a.action_id)).exists(),
                "action already consumed")
        policy, loaded, _ = self._verify_bundle(a.bundle, dict(self.artifact),
                                  a.approval, a.launcher_approval, execution=True)
        from run_post_candidate import selection
        rule = policy["reads"][0]
        require(policy["mission_id"] == self.mission_id
                and loaded.profile.bank_id == a.bank_id
                and loaded.profile.tool_prefix + "_" + rule["operation"] == a.tool
                and canonical(selection(rule)) == a.arguments_json
                and (policy["requests"], policy["total_bytes"], policy["seconds"]) ==
                    (a.requests, a.decoded_bytes, a.seconds),
                "reviewed action changed")
        self._check_mission()
        return a

    def claim(self, bank_id, tool, arguments):
        """Reserve an independently approved action, never mint permission.

        Exclusive claim is durable across concurrent catalogue instances.
        A failed attempt stays consumed. The original launcher still checks
        every input and creates its own atomic dispatch marker before startup.
        The trusted private-directory/ACL assumption is unchanged.
        """
        a = self.select(bank_id, tool, arguments)
        with (self.path.parent / ("claimed-" + a.action_id)).open("x", encoding="ascii") as f:
            f.write(self.expected_digest)
        self._check_mission()
        return a


def open_catalog(path, expected_digest):
    # Real production-candidate verifier; fixtures may inject a fake verifier
    # only in unit tests. No manifest creation or execution authority here.
    import independent_mcp_launcher as launcher
    return MissionCatalog(path, expected_digest, verify_bundle=launcher.reviewed_bundle)
