"""Ephemeral harness authority v1/v2/v3. Trusted local operator, one host per approved run."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, unquote
from uuid import uuid4

from shahab_mcp_core import authorization
from shahab_mcp_core.authorization import ReadAuthorization, ReadAuthorizationProvider
from shahab_mcp_core.source import SourceClient, SourceError

SELECTED = "read_selected_destination"
SEED = "read_source"
VERSION = 1


def _catalog_observation_time():
    # Match SourceClient's UTC observation clock and timestamp representation.
    # In particular, do not mix datetime.now with time.time for these bounds.
    return datetime.now(timezone.utc).timestamp()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, reason="invalid host policy"):
    if not condition:
        raise ValueError(reason)


def number(n):
    return type(n) in (int, float) and math.isfinite(n) and n > 0


def expiry_timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.tzinfo is not None, "expired grant")
    return dt.timestamp()


def expiry(value):
    # Admission and new grants still require future authority.
    timestamp = expiry_timestamp(value)
    require(timestamp > time.time(), "expired grant")
    return timestamp


# Optional bounded GET scopes; exact catalog and selected reads remain unchanged.
CATALOG_SCOPE_FIELDS = {"scope_id","ref","bank","tool","bucket","id_arg",
                        "parent","host","path_prefix","query","operation",
                        "method","parent_evidence","expires","max_bytes"}
CATALOG_BUCKETS = {"services": ("service", "service_id"),
                   "documents": ("document", "document_id")}
SELECTED_SCOPE_FIELDS = {"scope_id","ref","bank","tool","producer","parent","host",
                         "path","path_kind","query","operation","method",
                         "parent_evidence","expires","max_bytes"}


def _safe_scope_path(path):
    if not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
        return False
    if (re.search(r"%2f|%5c|%2e|%25|%00", path, re.I)
            or re.search(r"%(?![0-9a-fA-F]{2})", path) or chr(92) in path):
        return False
    try:
        decoded = unquote(path, errors="strict")
    except UnicodeError:
        return False
    return (not any(x in (".", "..") for x in decoded.split("/"))
            and "//" not in decoded and not any(c in decoded for c in ("?", "#", ";", chr(92)))
            and not any(ord(c)<32 or ord(c)==127 for c in decoded))


def catalog_redirect_pair(policy, hop):
    """Exact reviewed hop, between scopes for one observed catalog entity."""
    scopes = policy.get("catalog_scopes", [])
    pairs = [(a,b) for a in scopes for b in scopes
             if catalog_scope_matches(a, hop["from"]) and catalog_scope_matches(b, hop["to"])
             and all(a[k] == b[k] for k in ("bank","tool","bucket","id_arg","parent","host"))
             and hop["from"] != hop["to"]]
    return pairs[0] if len(pairs) == 1 else None


def catalog_scope_matches(rule, url):
    """Match only the bounded URL class; never grants a reserve."""
    try:
        p = urlsplit(url)
        return bool(p.scheme == "https" and p.hostname == rule["host"]
                    and p.port in (None, 443) and p.username is None and p.password is None
                    and not p.fragment and not p.query and "?" not in url and "#" not in url
                    and rule["query"] == "none" and url == SourceClient.canonical_url(url)
                    and rule["path_prefix"] != "/" and rule["path_prefix"].endswith("/")
                    and _safe_scope_path(rule["path_prefix"]) and _safe_scope_path(p.path)
                    and p.path.startswith(rule["path_prefix"]))
    except (TypeError, ValueError, KeyError):
        return False


def selected_scope_matches(rule, url):
    """Bounded path match only; no authority without independent witness."""
    try:
        p = urlsplit(url)
        path, kind = rule["path"], rule["path_kind"]
        return bool(p.scheme == "https" and p.hostname == rule["host"]
                    and p.port in (None,443) and p.username is None and p.password is None
                    and not p.fragment and not p.query and "?" not in url and "#" not in url
                    and rule["query"] == "none" and url == SourceClient.canonical_url(url)
                    and path != "/" and _safe_scope_path(path) and _safe_scope_path(p.path)
                    and not any(c in path or c in p.path for c in "*?#")
                    and ((kind == "exact" and p.path == path) or
                         (kind == "prefix" and path.endswith("/") and p.path.startswith(path))))
    except (TypeError, ValueError, KeyError, SourceError):
        return False


def read_grant(rule, bank, session):
    options = {}
    if rule["method"] == "POST":
        require(rule["effect"] == "public_read_only" and rule["evidence"].strip())
        options = dict(request_body=rule["body"].encode(), request_schema=rule["schema"],
                       request_body_sha256=rule["body_sha256"], repeat_safe=rule["repeat_safe"],
                       read_only_evidence_ref=rule["evidence"])
    grant = ReadAuthorization(bank, session, SELECTED, rule["url"], rule["method"],
                              rule["ref"], rule["expires"], rule["max_bytes"], **options)
    require(grant.valid_for(bank_id=bank, session_id=session, operation=SELECTED,
                            exact_url=rule["url"], method=rule["method"]), "invalid read grant")
    return grant


def validate(policy, plan, profile, plan_path, profile_path):
    p = policy
    require(type(p["version"]) is int and p["version"] in (VERSION, 2, 3, 4))
    for key in ("run_id", "mission_id", "approval_ref", "module", "bank_sha256", "mode"):
        require(isinstance(p[key], str) and p[key].strip() and p[key] == plan[key], key)
    require(p["status"] == plan["status"] == "APPROVED")
    require(re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", p["run_id"]))
    from shahab_mcp_core.profile import SiteProfile
    discovery = isinstance(profile, SiteProfile)
    require(p["mode"] in ("live", "offline") and p["bank_id"] == (profile.site_id if discovery else profile.bank_id))
    require(p["plan_sha256"] == digest(plan_path) and p["profile_sha256"] == digest(profile_path))
    require(p["core_sha256"] == plan["core_wheel"]["sha256"])
    require(p["launcher_sha256"] == digest(__file__), "launcher mismatch")
    require(p["units"] == "dispatch/decoded_bytes/seconds")
    require(number(plan["deadline_seconds"]) and number(p["seconds"]))
    require(number(plan.get("budgets",{}).get("deadline_seconds",plan["deadline_seconds"])))
    require(type(p.get("reads")) is list)
    require(set(p) - {"catalog_reads", "catalog_scopes", "selected_scopes", "discovery_scope"} == set("version status approval_ref bank_id mode module mission_id run_id profile_sha256 launcher_sha256 units domains requests total_bytes response_bytes seconds expires seeds reads redirects cache replay plan_sha256 core_sha256 bank_sha256".split()), "policy fields")
    expiry(p["expires"])
    for k in ("requests", "total_bytes", "response_bytes"):
        require(type(p[k]) is int and p[k] > 0, k)
    require(profile.runtime.max_response_bytes <= p["response_bytes"] <= p["total_bytes"])
    require(type(p["domains"]) is list and p["domains"] and set(p["domains"]) <= set(profile.official_domains))
    if discovery:
        root = SourceClient.canonical_url(profile.base_url)
        scope = p.get("discovery_scope")
        from shahab_mcp_core.discovery import _safe_observation
        from shahab_mcp_core.discovery_config import validate_configured_gets
        require(isinstance(scope, dict) and scope.get("root") == root
                and p["mode"] == "live" and set(p["domains"]) == set(profile.official_domains))
        if scope.get("mode") == "reviewed_public_post":
            require(set(scope) == {"root","mode","seed"} and p["version"] in (3,4)
                    and p["module"] == "public_read_contract"
                    and _safe_observation(scope["seed"],root,set(p["domains"])) == (scope["seed"],True)
                    and p["seeds"] == [scope["seed"]] and len(p["reads"]) == 1
                    and not profile.configured_gets and profile.browser_render is None and not profile.bank_profile_candidate
                    and profile.source_routes == {"public_form":[scope["seed"]]}
                    and profile.read_contracts == {p["reads"][0]["operation"]:p["reads"][0]["contract"]}
                    and p["reads"][0]["effect"] == "public_read_only"
                    and p["reads"][0]["steps"][-1]["method"] == "POST"
                    and not any(p.get(k) for k in ("redirects","cache","replay","catalog_reads","catalog_scopes","selected_scopes")),
                    "invalid reviewed transient public POST")
            seeds = {scope["seed"]}
        else:
            require(set(scope) <= {"root","mode","reviewed_api_gets","reviewed_configured_gets","browser_render","bank_profile_candidate","tls_trust_store","reviewed_display_selectors","public_search_contracts","public_ocr","public_referrer_pairs","ordinary_browser"}
                    and {"root","mode"} <= set(scope)
                    and scope.get("browser_render") == profile.browser_render
                    and scope.get("bank_profile_candidate", False) is profile.bank_profile_candidate
                    and scope.get("tls_trust_store", "certifi") == profile.tls_trust_store
                    and scope.get("reviewed_display_selectors", []) == profile.reviewed_display_selectors
                    and scope.get("public_search_contracts", {}) == profile.public_search_contracts
                    and scope.get("public_ocr") == profile.public_ocr
                    and scope.get("ordinary_browser") == profile.ordinary_browser
                    and scope.get("public_referrer_pairs", []) == profile.public_referrer_pairs
                    and scope.get("reviewed_configured_gets", []) == profile.configured_gets
                    and validate_configured_gets(profile.configured_gets, root, set(p["domains"])) == profile.configured_gets
                    and scope.get("mode") == "observed_public_get"
                    and isinstance(scope.get("reviewed_api_gets", []), list)
                    and all(_safe_observation(u, root, set(p["domains"])) == (u, True)
                            for u in scope.get("reviewed_api_gets", []))
                    and len(set(scope.get("reviewed_api_gets", []))) == len(scope.get("reviewed_api_gets", []))
                    and p["version"] == 1
                    and p["module"] == "public_get_session"
                    and p["seeds"] == [root]
                    and not profile.source_routes and not profile.read_contracts
                    and not any(p.get(k) for k in ("reads","redirects","cache","replay","catalog_reads","catalog_scopes","selected_scopes")),
                    "invalid ephemeral discovery authorization")
            seeds = {root}
    else:
        require("discovery_scope" not in p, "discovery policy requires neutral SiteProfile")
        seeds = {SourceClient.canonical_url(u) for routes in (profile.source_routes, profile.category_routes)
                 for urls in routes.values() for u in urls}

    def url(u):
        a = urlsplit(u)
        require(a.scheme == "https" and a.hostname in p["domains"] and a.port in (None, 443)
                and a.username is None and not a.fragment and u == SourceClient.canonical_url(u))

    for k in ("seeds", "reads", "redirects", "cache", "replay"):
        require(type(p[k]) is list)
    require(p["seeds"] and set(p["seeds"]) <= seeds, "unapproved seed")
    for u in p["seeds"]:
        url(u)
    require(not p["replay"] if p["mode"] == "live" else not p["cache"])
    destinations = set()
    if p["version"] in (2, 3, 4):
        require(p["mode"] == "live" and p["reads"] and not any(
            p.get(k) for k in ("catalog_reads","catalog_scopes","selected_scopes","redirects","cache","replay")))
    for r in p["reads"]:
        if p["version"] in (2, 3, 4):
            from shahab_mcp_core.read_flow import validate_rule
            require(("steps" in r) == (p["version"] in (3, 4)))
            require(("resources" in r) == (p["version"] == 4))
            validate_rule(r, p["domains"], profile.runtime.max_response_bytes)
            if p["version"] in (3,4):
                from shahab_mcp_core.read_plan import document_get
                if document_get(r) and r["operation"]=="read_document":
                    from shahab_mcp_core.parsers import entity_id
                    require(r["filters"]["document_id"]==entity_id(profile.bank_id,"document",r["steps"][-1]["url"]),
                            "document identity does not match approved destination")
            if p["version"] in (3, 4):
                from shahab_mcp_core.read_plan import count
                require(count(r) <= p["requests"])
            require(r["contract"] not in destinations
                    and profile.read_contracts.get(r["operation"]) == r["contract"]
                    and expiry(r["expires"]) <= expiry(p["expires"]))
            destinations.add(r["contract"])
            continue
        url(r["url"])
        require(r["url"] not in destinations and r["parent"] in p["seeds"])
        destinations.add(r["url"])
        require(re.fullmatch("[a-f0-9]{64}", r["parent_sha256"]))
        require(type(r["max_bytes"]) is int and 0 < r["max_bytes"] <= p["response_bytes"])
        require(expiry(r["expires"]) <= expiry(p["expires"]))
        require(r["method"] in ("GET", "POST") and r["operation"] == SELECTED)
        fields = set("operation method url parent parent_sha256 ref expires max_bytes".split())
        if r["method"] == "POST":
            fields.update(("body","body_sha256","schema","repeat_safe","effect","evidence"))
        require(set(r) == fields)
        if r["method"] == "GET":
            require(not set(r).intersection({"body","schema","body_sha256","effect","repeat_safe"}))
        read_grant(r, p["bank_id"], "preflight")
    catalog = p.get("catalog_reads", [])
    require(type(catalog) is list and (not catalog or p["mode"] == "live"))
    targets = set()
    for r in catalog:
        fields = {"operation","method","url","parent","ref","expires","max_bytes"}
        fresh = "parent_evidence" in r
        if fresh:
            require(set(r) == fields | {"parent_evidence"}
                    and r["parent_evidence"] == "same_session"
                    and p["version"] == 1 and p["module"] == "public_get_session"
                    and not any(p[k] for k in ("reads","redirects","cache","replay")),
                    "invalid same-session catalog rule")
        else:
            require(set(r) == fields | {"parent_sha256"}, "invalid pinned catalog rule")
        require(r["operation"] == SEED and r["method"] == "GET" and r["ref"].strip())
        url(r["url"])
        require(r["url"] not in seeds and r["url"] not in targets and r["parent"] in p["seeds"])
        if not fresh:
            require(re.fullmatch("[a-f0-9]{64}", r["parent_sha256"]))
        require(type(r["max_bytes"]) is int and profile.runtime.max_response_bytes <= r["max_bytes"] <= p["response_bytes"])
        require(expiry(r["expires"]) <= expiry(p["expires"]))
        targets.add(r["url"])
    scopes = p.get("catalog_scopes", [])
    require(type(scopes) is list)
    if scopes:
        require(p["mode"] == "live" and p["version"] == 1
                and p["module"] == "public_get_session"
                and not any(p[k] for k in ("reads","cache","replay")))
    scope_ids = set()
    for r in scopes:
        require(type(r) is dict and set(r) == CATALOG_SCOPE_FIELDS, "invalid catalog scope fields")
        require(all(isinstance(r[k], str) and r[k].strip() for k in
                    ("scope_id","ref","tool","id_arg","parent","host","path_prefix")))
        require(r["scope_id"] not in scope_ids and r["bank"] == p["bank_id"]
                and r["bucket"] in CATALOG_BUCKETS and r["operation"] == SEED
                and r["method"] == "GET" and r["parent_evidence"] == "same_session"
                and r["parent"] in p["seeds"] and r["host"] in p["domains"]
                and urlsplit(r["parent"]).hostname == r["host"] and r["query"] == "none")
        prefix = r["path_prefix"]
        require(prefix != "/" and prefix.endswith("/") and _safe_scope_path(prefix)
                and not any(c in prefix for c in "*?#") and
                SourceClient.canonical_url("https://"+r["host"]+prefix) == "https://"+r["host"]+prefix,
                "catalog scope must be a non-root canonical path prefix")
        require(type(r["max_bytes"]) is int and profile.runtime.max_response_bytes <= r["max_bytes"] <= p["response_bytes"]
                and expiry(r["expires"]) <= expiry(p["expires"]))
        scope_ids.add(r["scope_id"])
    selected = p.get("selected_scopes", [])
    require(type(selected) is list)
    if selected:
        require(p["mode"] == "live" and p["version"] == 1 and p["module"] == "public_get_session"
                and not any(p[k] for k in ("reads","cache","replay"))
                and (not p["redirects"] or bool(scopes)))
    selected_ids = set()
    for r in selected:
        require(type(r) is dict and set(r) == SELECTED_SCOPE_FIELDS, "invalid selected scope fields")
        require(all(isinstance(r[k], str) and r[k].strip() for k in
                    ("scope_id","ref","parent","host","path","path_kind")))
        require(r["scope_id"] not in selected_ids and r["bank"] == p["bank_id"]
                and r["tool"] == "read_page" and r["producer"] == "digital_systems"
                and r["operation"] == SELECTED and r["method"] == "GET"
                and r["parent_evidence"] == "same_session" and r["query"] == "none"
                and r["parent"] in p["seeds"] and r["host"] in p["domains"]
                and urlsplit(r["parent"]).hostname == r["host"]
                and r["parent"] in {SourceClient.canonical_url(u) for u in profile.source_routes.get(r["producer"], [])})
        prefix = r["path"]
        require(prefix != "/" and _safe_scope_path(prefix) and not any(c in prefix for c in "*?#")
                and (r["path_kind"] == "exact" or (r["path_kind"] == "prefix" and prefix.endswith("/")))
                and SourceClient.canonical_url("https://"+r["host"]+prefix) == "https://"+r["host"]+prefix)
        require(type(r["max_bytes"]) is int and 0 < r["max_bytes"] <= p["response_bytes"]
                and expiry(r["expires"]) <= expiry(p["expires"]))
        selected_ids.add(r["scope_id"])
    redirect_origins = set()
    for r in p["redirects"]:
        require(set(r)=={"from","to","status"} and type(r["status"]) is int)
        url(r["from"])
        url(r["to"])
        require(r["status"] in (301,302,303,307,308))
        if scopes:
            require(r["from"] not in p["seeds"] and r["from"] not in redirect_origins
                    and catalog_redirect_pair(p, r) is not None, "invalid catalog redirect")
            redirect_origins.add(r["from"])
        else:
            require(r["from"] in p["seeds"])
    for r in p["cache"] + p["replay"]:
        require(set(r)=={"url","sha256","request_sha256"})
        require(r["url"] in p["seeds"] and re.fullmatch("[a-f0-9]{64}", r["sha256"])
                and re.fullmatch("[a-f0-9]{64}", r["request_sha256"]))


def mailbox_io(operation, until):
    """Retry only a failed filesystem primitive, never a message or a dispatch."""
    stop = min(until, time.monotonic() + 0.15)
    for attempt in range(6):
        try:
            return operation()
        except OSError as exc:
            # Windows CRT open() can expose EACCES without a winerror.
            sharing = getattr(exc, "winerror", None) in (5, 32, 33) or (
                os.name == "nt" and isinstance(exc, PermissionError) and exc.errno == 13)
            if not sharing or attempt == 5 or time.monotonic() + .01 >= stop:
                raise
            time.sleep(.01)
            if time.monotonic() >= stop:
                raise


def publish(path, data, until=0):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, allow_nan=False), encoding="utf8")
    mailbox_io(lambda: tmp.replace(path), until)


class Host:
    """Single writer. Used bytes + outstanding unconsumed reservations <= total."""
    def __init__(self, policy, audit, seconds, *, loaded=None, resource_runtime=None):
        require(type(policy["version"]) is int and policy["version"] in (1,2,3,4))
        self.loaded = loaded
        # Trusted local controller only, never populated from policy JSON or IPC.
        # No default backend: R2 admission fails closed until an independently
        # verified runtime controller is wired into the launcher.
        self.resource_runtime=resource_runtime
        self.p = policy
        self.audit = audit
        self.end = time.monotonic() + min(seconds, policy["seconds"], expiry(policy["expires"]) - time.time())
        self.active, self.pending, self.sessions = {}, {}, {}
        self.flows = {}
        # Private Host-owned continuation records. Never exported through MCP.
        self.read_checkpoints = {}
        self.resume_intents = set()
        # Only successful parent reads by this Host/worker can support a fresh rule.
        self.catalog_parents = {}
        # Only Backend may restore already-settled same-logical-session
        # observations after a technical generation retires. No reservation,
        # request budget, cookies, or authorization carries over.
        self.discovery_history = {}
        # Trusted in-process Backend only, never registered via worker RPC.
        self.ordinary_browser_bindings = {}
        self.browser_started = set()
        self.browser_parent_sources = {}
        self.browser_selected_urls = {}
        self.browser_static_edges = {}
        self.browser_static_approved = set()
        self.browser_projections = set()
        self.spent = set()
        self.requests = self.used = self.reserved = 0
        self.stopped = threading.Event()
        self.lock = threading.RLock()
        self.pins = {}
        self.workers = []
        self.failure = None
        self.ipc_state = None
        self.expired_idle = False

    def log(self, event, **info):
        with self.audit.open("a", encoding="utf8") as f:
            print(json.dumps(dict(event=event, run=self.p["run_id"], timestamp=time.time(),
                                  remaining=self.p["requests"]-self.requests, consumed=self.used,
                                  outstanding=self.reserved, available=self.p["total_bytes"]-self.used-self.reserved,
                                  **info)), file=f)

    def remaining(self):
        # A previously admitted grant can end normally. The live deadline
        # observer must return zero, not throw the admission-time exception.
        # Neither the monotonic nor the absolute deadline can be extended.
        return max(0.0, min(self.end-time.monotonic(),
                            expiry_timestamp(self.p["expires"])-time.time()))

    def retire_idle_generation(self):
        """Fence a naturally elapsed GET worker only when no IPC or grant is unresolved."""
        with self.lock:
            if (self.p["version"] != 1 or self.resource_runtime is not None
                    or self.remaining() > 0 or self.failure or self.active
                    or self.reserved or self.pending or self.flows
                    or any(not b["closed"] for b in self.ordinary_browser_bindings.values())
                    or any((Path(folder.name)/name).exists()
                           for _, folder in self.workers
                           for name in ("request.json", "response.json"))):
                return False
            self.expired_idle = True
            self.stopped.set()
            self.log("generation_expired_idle", unsettled=0)
            return True

    def request_read_resume(self, *, bank_id, session_id, operation, contract, filters):
        """Record a fresh, explicit Host decision for one exact continuation context."""
        key=(bank_id,session_id,operation,contract,hashlib.sha256(
            json.dumps(filters,sort_keys=True,separators=(",",":")).encode()).hexdigest())
        with self.lock:
            envelope=self.read_checkpoints.get(key)
            if not envelope:
                return False
            self.resume_intents.add(key)
            self.spent.discard(contract)
            return True

    def channel(self):
        # EV04 file IPC, private mailbox per worker with strictly ordered RPCs.
        folder = tempfile.TemporaryDirectory(prefix="mcp-host-")
        path = Path(folder.name)
        owner=uuid4().hex
        # The private worker channel inherits this Host's existing approved
        # deadline. It is not a new grant, independent timeout or resource cap.
        publish(path/"host.deadline.json", {"until": self.end}, self.end)
        if self.resource_runtime is not None:
            self.resource_runtime.prepare(owner,path)
        thread = threading.Thread(target=self.serve, args=(path, owner,), daemon=True)
        self.workers.append((thread, folder))
        thread.start()
        return path

    def close(self):
        self.stopped.set()
        for thread, folder in self.workers:
            thread.join()
            folder.cleanup()
        if self.resource_runtime is not None and hasattr(self.resource_runtime,"close"):
            try:
                evidence=self.resource_runtime.close()
                self.log("resource_runtime_closed",evidence=evidence)
                if self.resource_runtime.active is not None or self.resource_runtime.failure:
                    self.failure=self.failure or "resource_runtime_unresolved"
            except Exception:
                self.failure=self.failure or "resource_runtime_cleanup_failed"
        if any(s["phase"]=="resource_unresolved" for s in self.flows.values()):
            self.failure=self.failure or "resource_receipt_unresolved"
        # No successful reconciliation can be fabricated for a lost worker.
        # Independently recorded decoded bytes stay consumed; outstanding
        # uncertain reservation remains charged. Native memory cleanup above
        # is a separate resource dimension.
        for row in self.active.values():
            state=self.flows.get(row["owner"])
            if state is not None and "resource_policy_v1" in state["rule"]:
                self.log("resource_dispatch_unresolved",index=row["index"],
                         known_decoded_bytes=row["limit"]-row["left"],
                         unresolved_reserved_bytes=row["left"],codec_consumption="unknown")
        for state in self.flows.values():
            if "resource_policy_v1" in state["rule"]:
                self.log("resource_flow_unresolved",contract=state["rule"]["contract"],
                         phase=state["phase"],codec_consumption="unknown_or_unreconciled",
                         known_dispatches=len(state.get("resource_dispatches",[])))
        for owner, pending in list(self.pending.items()):
            if len(pending) == 7:  # R3 one-use selected grant; never carry it to another generation.
                self.pending.pop(owner, None)
                self.log("selected_pending_discarded", worker=owner)
        for owner in self.ordinary_browser_bindings:
            self.close_ordinary_browser_binding(owner=owner)
        self.log("closed", failure=self.failure, unsettled=len(self.active))

    def serve(self, path, owner):
        seq = 0
        try:
            while not self.stopped.wait(.003):
                if self.remaining() <= 0:
                    if self.retire_idle_generation():
                        break
                    require(False, "deadline")
                if self.resource_runtime is not None:
                    if not self.resource_runtime.attach_ready(owner):
                        continue
                request = path/"request.json"
                if not request.exists():
                    continue
                message = json.loads(mailbox_io(request.read_bytes, self.end))
                require(number(message["until"]) and message["until"] <= self.end, "invalid channel deadline")
                until = min(message["until"], time.monotonic() + self.remaining())
                require(time.monotonic() < until, "channel expired")
                mailbox_io(request.unlink, until)
                seq += 1
                require(message["seq"] == seq and time.monotonic() < until)
                with self.lock:
                    require(not self.stopped.is_set())
                    require(all(digest(f) == pin for f,pin in self.pins.items()), "input changed")
                    require(self.remaining() > 0 and time.monotonic() < until, "channel expired")
                    value = self.handle(owner, message["method"], message["args"])
                    self.log(message["method"] if value else "denied", action=message["method"],
                             worker=owner, sequence=seq)
                    require(self.remaining() > 0 and time.monotonic() < until, "channel expired")
                    publish(path/"response.json", dict(seq=seq, value=value), until)
        except Exception as e:
            self.failure = self.failure or type(e).__name__
            self.stopped.set()
            try:
                remaining = round(self.remaining(), 3)
            except Exception:
                remaining = None
            self.ipc_state = (seq, e.__traceback__.tb_lineno, getattr(e, "winerror", None), remaining)
            self.log("ipc_error_or_expiry", reason=self.failure)

    def browser_allowed(self, url, limit, timeout, *, owner, context, verb="GET", browser_cors=None):
        """Every browser-induced GET remains an exact signed Host reservation."""
        from shahab_mcp_core.browser_render import policy_allows, cors_rule, cors_dispatch_headers
        from shahab_mcp_core.parsers import entity_id
        if self.loaded is None or not isinstance(context, tuple) or len(context) != 6:
            return False
        marker, site, tool, identifier, generation, call_number = context
        scope = self.p.get("discovery_scope") or {}
        policy = scope.get("browser_render")
        if (marker != "site_browser" or site != self.p["bank_id"] or tool != "render_page"
                or generation != self.p["run_id"] or type(call_number) is not int or call_number <= 0
                or policy != self.loaded.profile.browser_render
                or limit > self.p["response_bytes"] or timeout > self.remaining()):
            return False
        try:
            root = scope["root"]
            if identifier is None:
                selected_url = root
            else:
                if not isinstance(identifier,str) or not re.fullmatch(r"[a-f0-9]{24}",identifier):
                    return False
                cfg = self.loaded.profile.runtime
                state = self.loaded.resolve_project_path(cfg.state_dir)/"public-catalog.json"
                catalog = json.loads(state.read_bytes())
                row = catalog["pages"][identifier]
                selected_url = row["url"]
                if (catalog["bank_id"] != site or row["bank_id"] != site
                        or row["page_id"] != identifier or entity_id(site,"page",selected_url) != identifier):
                    return False
                if row.get("evidence_status") == "rendered_link":
                    digest = row["rendered_projection_sha256"]
                    if digest not in self.browser_projections or not re.fullmatch(r"[a-f0-9]{64}", digest):
                        return False
                    path = self.loaded.resolve_project_path(cfg.evidence_dir)/"rendered"/(digest+".json")
                    if path.resolve()!=path or path.is_symlink():
                        return False
                    data = path.read_bytes()
                    if hashlib.sha256(data).hexdigest()!=digest:
                        return False
                    projection=json.loads(data)
                    if not any(link.get("url")==selected_url for link in projection["links"]):
                        return False
                elif selected_url != root and not self.discovery_allowed(selected_url,limit,timeout,owner=owner,
                        context=("site_discovery",site,"read_page",identifier,generation)):
                    return False
            if not policy_allows(policy, selected_url, root,self.p["domains"]):
                return False
            # The selected document, not an unprompted child resource, must
            # be the first dispatch of this exact Backend tool call.
            if (owner,context) not in self.browser_started:
                return verb=="GET" and browser_cors is None and url==selected_url and policy_allows(policy,url,root,self.p["domains"])
            if browser_cors is not None:
                public_source=self.browser_public_client_source(owner,context,browser_cors) if "public_client_source" in browser_cors else None
                return cors_dispatch_headers(policy,url,verb,browser_cors,root,set(self.p["domains"]),public_source) is not None
            if verb!="GET" or cors_rule(policy,url,root,self.p["domains"]) is not None:
                return False
            if policy_allows(policy,url,root,self.p["domains"]):
                return True
            return self._browser_static_allowed(url,owner,context,policy)
        except (ValueError,TypeError,KeyError,OSError,SourceError):
            return False

    def browser_public_client_source(self, owner, context, binding):
        """Independently bind a public config *from this browser call*, never a prior cache."""
        try:
            ref=binding["public_client_source"]
            if set(ref)!={"url","sha256"} or not re.fullmatch(r"[a-f0-9]{64}",ref["sha256"]):
                return None
            url,digest=ref["url"],ref["sha256"]
            record=self.browser_parent_sources.get((owner,context),{}).get(url)
            if not record:
                return None
            raw=self.loaded.resolve_project_path(self.loaded.profile.runtime.evidence_dir)/"raw"
            meta=raw/(digest+".json");body=raw/(digest+".body")
            if raw.resolve()!=raw or raw.is_symlink() or any(p.resolve()!=p or p.is_symlink() or not p.is_file() for p in (meta,body)):
                return None
            if body.stat().st_size!=record["count"]:
                return None
            exact=body.read_bytes()
            if hashlib.sha256(exact).hexdigest()!=digest:
                return None
            for obs in json.loads(meta.read_bytes()).get("observations",[]):
                mime=obs.get("content_type","").split(";",1)[0].strip().lower()
                if (obs.get("requested_url")!=url or obs.get("url")!=url or obs.get("sha256")!=digest
                        or obs.get("bank_id")!=self.p["bank_id"] or obs.get("status_code")!=200
                        or obs.get("method")!="GET" or obs.get("operation")!=SEED or obs.get("redirect_chain")
                        or obs.get("freshness")!="live" or obs.get("cache_origin")!="network"
                        or obs.get("tls_verification")!="verified" or obs.get("response_bytes")!=record["count"]
                        or not (mime=="application/json" or mime.endswith("+json"))):
                    continue
                observed=datetime.fromisoformat(obs["observed_at"])
                if observed.tzinfo is not None and record["started"]<=observed.timestamp()<=record["ended"]:
                    return exact
            return None
        except (KeyError,ValueError,TypeError,OSError,AttributeError):
            return None

    def _browser_static_allowed(self, url, owner, context, policy):
        """Re-derive a static dependency from this call's independently settled raw bytes."""
        from shahab_mcp_core.browser_dependencies import static_edges
        if not policy.get("observed_static"):
            return False
        raw=self.loaded.resolve_project_path(self.loaded.profile.runtime.evidence_dir)/"raw"
        if raw.is_symlink() or not raw.is_dir() or raw.resolve()!=raw:
            return False
        parents=self.browser_parent_sources.get((owner,context),{})
        # Only the current browser tool call's successful Host settlements can
        # become parents. No prior cached source or worker-supplied URL grant.
        for path in raw.glob("*.json"):
            digest=path.stem
            if not re.fullmatch(r"[a-f0-9]{64}",digest) or path.is_symlink() or path.resolve()!=path:
                continue
            body_path=raw/(digest+".body")
            if not body_path.is_file() or body_path.is_symlink() or body_path.resolve()!=body_path:
                continue
            metadata=json.loads(path.read_bytes())
            for obs in metadata.get("observations",[]):
                parent=obs.get("url"); record=parents.get(parent)
                if not record or obs.get("sha256")!=digest or obs.get("bank_id")!=self.p["bank_id"]:
                    continue
                if (obs.get("status_code")!=200 or obs.get("method")!="GET" or obs.get("operation")!=SEED
                        or obs.get("freshness")!="live" or obs.get("cache_origin")!="network"
                        or obs.get("tls_verification")!="verified" or obs.get("response_bytes")!=record["count"]
                        or body_path.stat().st_size!=record["count"]):
                    continue
                observed=datetime.fromisoformat(obs["observed_at"])
                if observed.tzinfo is None or not record["started"]<=observed.timestamp()<=record["ended"]:
                    continue
                mime=obs["content_type"].split(";",1)[0].strip().lower()
                if mime in ("text/html","application/xhtml+xml") and obs.get("requested_url")!=self.browser_selected_urls.get((owner,context)):
                    continue
                key=(owner,context,parent,digest,record["index"])
                edges=self.browser_static_edges.get(key)
                if edges is None:
                    body=body_path.read_bytes()
                    if hashlib.sha256(body).hexdigest()!=digest:
                        continue
                    edges=static_edges(body,obs["content_type"],parent,policy,set(self.p["domains"]))
                    self.browser_static_edges[key]=edges
                if url in edges:
                    self.browser_static_approved.add((context[5],url))
                    self.log("browser_static_dependency_authorized",worker=owner,source_index=record["index"],
                             source_sha256=digest,destination=hashlib.sha256(url.encode()).hexdigest(),
                             types=sorted(edges[url]))
                    return True
        return False

    def discovery_referrer(self, url, context):
        # Called only after discovery_allowed independently proves the actual visible link.
        scope=self.p.get("discovery_scope") or {}
        pairs=scope.get("public_referrer_pairs",[])
        if not pairs or not isinstance(context,tuple) or len(context)!=5 or context[0]!="site_discovery" or context[2]!="read_page":
            return None
        try:
            from shahab_mcp_core.public_referral import derive_public_referrer
            if pairs!=self.loaded.profile.public_referrer_pairs:
                return None
            cfg=self.loaded.profile.runtime
            raw=self.loaded.resolve_project_path(cfg.evidence_dir)/"raw"
            state=self.loaded.resolve_project_path(cfg.state_dir)/"public-catalog.json"
            row=json.loads(state.read_bytes())["pages"][context[3]]
            digest=row["source_sha256"]
            body=raw/(digest+".body");meta=raw/(digest+".json")
            if not re.fullmatch(r"[a-f0-9]{64}",digest) or body.is_symlink() or meta.is_symlink():
                return None
            data=body.read_bytes()
            if hashlib.sha256(data).hexdigest()!=digest or row["url"]!=url:
                return None
            matching=[o for o in json.loads(meta.read_bytes())["observations"] if o["bank_id"]==context[1]
                      and o["url"]==row["source_url"] and o["sha256"]==digest and o["observed_at"]==row["observed_at"]
                      and o["freshness"]=="live" and o["tls_verification"]=="verified"]
            if len(matching)!=1:return None
            return derive_public_referrer(data,row["source_url"],url,matching[0].get("response_referrer_policy"),pairs,set(self.p["domains"]))
        except (KeyError,ValueError,TypeError,OSError):
            return None

    def bind_ordinary_browser(self, *, owner, context_id, verified_scope_sha256, isolation_proof_sha256):
        """Trusted in-process Backend only, after independent OCI proof and C02 verification."""
        with self.lock:
            scope=(self.p.get("discovery_scope") or {}).get("ordinary_browser")
            if (not isinstance(scope,dict) or self.loaded is None
                    or scope!=self.loaded.profile.ordinary_browser
                    or self.remaining()<=0 or expiry_timestamp(scope["expires_at"])<=time.time()
                    or self.p.get("mode")!="live" or self.failure
                    or owner in self.ordinary_browser_bindings or not isinstance(context_id,str) or not context_id
                    or not isinstance(isolation_proof_sha256,str) or not re.fullmatch("[a-f0-9]{64}",isolation_proof_sha256)):
                return False
            expected=hashlib.sha256(json.dumps(scope,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            if verified_scope_sha256!=expected:return False
            self.ordinary_browser_bindings[owner]=dict(context=context_id,scope_sha256=expected,
                proof=isolation_proof_sha256,pending={},seen=set(),active=set(),wire_active={},wire_used=0,wire_reserved=0,peer_proven=False,
                closed=False)
            return True

    def prepare_ordinary_browser_request(self, *, owner, context_id, request_id, url, verb, resource_type,
                                         navigation_authorization=None):
        """One-shot trusted CDP event admission, never called through agent/worker RPC.

        New document targets require an actual approved visible-link authorization;
        only the signed public root is eligible for ordinary browser bootstrap.
        """
        with self.lock:
            state=self.ordinary_browser_bindings.get(owner)
            scope=(self.p.get("discovery_scope") or {}).get("ordinary_browser")
            if (not state or state["closed"] or self.remaining()<=0 or self.failure or scope is None
                    or expiry_timestamp(scope["expires_at"])<=time.time()
                    or state["context"]!=context_id or not isinstance(request_id,str) or not request_id
                    or request_id in state["seen"]):
                return False
            from shahab_mcp_core.ordinary_browser_policy import ordinary_browser_allows_request
            if not ordinary_browser_allows_request(scope,url,verb,resource_type):return False
            if resource_type=="Document" and url!=scope["initial_url"]:
                from shahab_mcp_core.public_navigation_adapter import BrowserClickAuthorization
                if (type(navigation_authorization) is not BrowserClickAuthorization
                        or navigation_authorization.context_id!=context_id
                        or not navigation_authorization.host_admitted_exact_destination(url,scope["public_ip"])):
                    return False
            state["seen"].add(request_id)
            state["pending"][request_id]=(url,verb,resource_type)
            return True

    def cancel_ordinary_browser_request(self, *, owner, context_id, request_id):
        """Discard a never-dispatched event, without reusing its identity."""
        with self.lock:
            state=self.ordinary_browser_bindings.get(owner)
            if not state or state["context"]!=context_id or request_id in state["active"]:
                return False
            return state["pending"].pop(request_id,None) is not None

    def ordinary_browser_allowed(self,url,limit,timeout,*,owner,context,verb,size):
        state=self.ordinary_browser_bindings.get(owner)
        scope=(self.p.get("discovery_scope") or {}).get("ordinary_browser")
        if (not state or state["closed"] or scope is None or not isinstance(context,tuple) or len(context)!=4
                or context[:3]!=("site_ordinary_browser",self.p["bank_id"],state["context"]) or size!=0
                or limit>self.p["response_bytes"] or self.remaining()<=0
                or expiry_timestamp(scope["expires_at"])<=time.time()):
            return False
        rid=context[3]
        selected=state["pending"].pop(rid,None)
        if selected is None or selected[:2]!=(url,verb):return False
        from shahab_mcp_core.ordinary_browser_policy import ordinary_browser_allows_request
        return ordinary_browser_allows_request(scope,url,verb,selected[2])

    def reserve_ordinary_wire(self, *, owner, context_id, request_id, host, public_ip, max_wire_bytes):
        """Independent encrypted-stream budget from the signed policy, not HTTP bytes."""
        with self.lock:
            state=self.ordinary_browser_bindings.get(owner)
            scope=(self.p.get("discovery_scope") or {}).get("ordinary_browser")
            if (not state or state["closed"] or self.failure or self.remaining()<=0 or scope is None
                    or expiry_timestamp(scope["expires_at"])<=time.time()
                    or state["context"]!=context_id or request_id not in state["seen"] or request_id not in state["active"]
                    or host!=scope["origin"].removeprefix("https://") or public_ip!=scope["public_ip"]
                    or type(max_wire_bytes) is not int or not 0<max_wire_bytes<=scope["wire_budget"]["per_connection_bytes"]
                    or state["wire_used"]+state["wire_reserved"]+max_wire_bytes>scope["wire_budget"]["total_bytes"]):
                return None
            token=uuid4().hex
            state["wire_active"][token]=dict(max_bytes=max_wire_bytes,connected=False)
            state["wire_reserved"]+=max_wire_bytes
            self.log("ordinary_browser_wire_reserved",worker=owner,ceiling=max_wire_bytes)
            return token

    def record_ordinary_wire_peer(self, *, owner, context_id, token, public_ip):
        """Called only by trusted Host gateway after actual pinned socket connect."""
        with self.lock:
            state=self.ordinary_browser_bindings.get(owner)
            scope=(self.p.get("discovery_scope") or {}).get("ordinary_browser")
            row=state["wire_active"].get(token) if state else None
            if (not state or not row or not scope or row["connected"] or state["closed"] or self.failure
                    or state["context"]!=context_id or self.remaining()<=0 or public_ip!=scope["public_ip"]
                    or expiry_timestamp(scope["expires_at"])<=time.time()):
                self.failure=self.failure or "ordinary_browser_peer_unverified"
                return False
            row["connected"]=True
            state["peer_proven"]=True
            self.log("ordinary_browser_pinned_peer_verified",worker=owner)
            return True

    def settle_ordinary_wire(self, *, owner, context_id, token, sent, received, outcome):
        with self.lock:
            state=self.ordinary_browser_bindings.get(owner)
            if (not state or state["context"]!=context_id or token not in state["wire_active"]
                    or type(sent) is not int or type(received) is not int or min(sent,received)<0
                    or sent+received>state["wire_active"][token]["max_bytes"]
                    or (sent+received>0 and not state["wire_active"][token]["connected"])
                    or outcome not in {"complete","denied","expired","closed","transport_error","wire_budget_exhausted"}):
                self.failure=self.failure or "ordinary_browser_wire_settlement_invalid"
                return False
            maximum=state["wire_active"].pop(token)["max_bytes"]
            state["wire_reserved"]-=maximum
            state["wire_used"]+=sent+received
            self.log("ordinary_browser_wire_settled",worker=owner,sent=sent,received=received,outcome=outcome)
            return True

    def close_ordinary_browser_binding(self,*,owner):
        with self.lock:
            state=self.ordinary_browser_bindings.get(owner)
            if not state:return True
            state["closed"]=True
            if state["active"] or state["wire_active"] or state["wire_reserved"] or state["pending"]:
                self.failure=self.failure or "ordinary_browser_unresolved"
                return False
            return True

    def discovery_allowed(self, url, limit, timeout, *, owner, context):
        """Trust only the in-process Backend's selected tool/ID; recheck raw parent."""
        scope = self.p.get("discovery_scope")
        if isinstance(context,tuple) and context and context[0]=="site_browser":
            return self.browser_allowed(url,limit,timeout,owner=owner,context=context)
        if isinstance(context, tuple) and context and context[0] == "site_search":
            if not scope or self.loaded is None or len(context) != 7 or limit > self.p["response_bytes"]:
                return False
            _, site, tool, identifier, generation, search_id, arguments_json = context
            if site != self.p["bank_id"] or generation != self.p["run_id"] or tool != "search_public":
                return False
            try:
                from shahab_mcp_core.profile import _draft_json
                from shahab_mcp_core.public_search_contract import PublicSearchContract, project_public_search_url
                signed = scope.get("public_search_contracts", {})
                if signed != self.loaded.profile.public_search_contracts or search_id not in signed:
                    return False
                contract = PublicSearchContract.from_dict(signed[search_id])
                cfg = self.loaded.profile.runtime
                state = self.loaded.resolve_project_path(cfg.state_dir) / "public-catalog.json"
                raw = self.loaded.resolve_project_path(cfg.evidence_dir) / "raw"
                if state.is_symlink() or raw.is_symlink():
                    return False
                catalog = json.loads(state.read_bytes())
                row = catalog["pages"][identifier]
                if (catalog["bank_id"] != site or row["bank_id"] != site or row["page_id"] != identifier
                        or row.get("evidence_status") != "fetched" or row.get("content_source_url") != contract.source_url):
                    return False
                stamp = row["content_observed_at"]
                digest = row["content_source_sha256"]
                if not re.fullmatch(r"[a-f0-9]{64}",digest):
                    return False
                proof = self.catalog_parents.get((owner,contract.source_url)) or self.discovery_history.get((contract.source_url,digest,stamp))
                body_path=raw/(digest+".body")
                meta_path=raw/(digest+".json")
                if not proof or body_path.is_symlink() or meta_path.is_symlink():
                    return False
                body=body_path.read_bytes()
                if proof["count"] != len(body) or hashlib.sha256(body).hexdigest() != digest:
                    return False
                at=datetime.fromisoformat(stamp)
                if at.tzinfo is None or not proof["started"] <= at.timestamp() <= proof["ended"]:
                    return False
                if not any(o["bank_id"]==site and o["url"]==contract.source_url and o["sha256"]==digest
                           and o["observed_at"]==stamp and o["method"]=="GET" and o["status_code"]==200
                           and o["freshness"]=="live" and o["tls_verification"]=="verified" and o["cache_origin"]=="network"
                           and o["operation"]==SEED and o["response_bytes"]==len(body)
                           and o["content_type"].split(";",1)[0].strip().lower() in ("text/html","application/xhtml+xml")
                           for o in json.loads(meta_path.read_bytes())["observations"]):
                    return False
                return project_public_search_url(body,contract.source_url,contract,_draft_json(arguments_json),observed_source_sha256=digest) == url
            except (ValueError, TypeError, KeyError, OSError):
                return False
        if not scope or self.loaded is None or not isinstance(context, tuple) or len(context) != 5:
            return False
        marker, site, tool, identifier, generation = context
        if marker != "site_discovery" or site != self.p["bank_id"] or generation != self.p["run_id"]:
            return False
        if tool == "open_site":
            return identifier is None and url == scope["root"]
        if tool != "read_page" or not isinstance(identifier, str) or not re.fullmatch(r"[a-f0-9]{24}", identifier):
            return False
        cfg = self.loaded.profile.runtime
        state = self.loaded.resolve_project_path(cfg.state_dir) / "public-catalog.json"
        raw = self.loaded.resolve_project_path(cfg.evidence_dir) / "raw"
        try:
            from shahab_mcp_core.discovery import _asset_observations, _safe_observation, _script_observations
            from shahab_mcp_core.parsers import entity_id, parse_html, parse_sitemap_xml
            from shahab_mcp_core.discovery_config import configured_candidates, configured_origin_only, proof_matches
            recipes = scope.get("reviewed_configured_gets", [])
            restricted = configured_origin_only(url, scope["root"], recipes)
            safe, eligible = _safe_observation(url, scope["root"], set(self.p["domains"]))
            if not eligible or safe != url or limit > self.p["response_bytes"]:
                return False
            if state.is_symlink() or raw.is_symlink():
                return False
            catalog = json.loads(state.read_bytes())
            row = catalog["pages"][identifier]
            if (catalog["bank_id"] != site or row["bank_id"] != site or row["page_id"] != identifier
                    or row["url"] != url or entity_id(site,"page",url) != identifier):
                return False
            parent, sha = row["source_url"], row["source_sha256"]

            def trusted_script_proof(proof):
                # Verify each dependency independently against a live Host
                # receipt, including across already settled technical generations.
                proof_row = catalog["pages"][entity_id(site,"page",proof["url"])]
                stamp_value = proof_row.get("content_observed_at")
                if (proof_row.get("bank_id") != site
                        or proof_row.get("content_source_url") != proof["url"]
                        or proof_row.get("content_source_sha256") != proof["sha256"]
                        or not isinstance(stamp_value,str)):
                    return False
                p_body = raw/(proof["sha256"]+".body")
                p_meta = raw/(proof["sha256"]+".json")
                if p_body.is_symlink() or p_meta.is_symlink():
                    return False
                contents = p_body.read_bytes()
                if not proof_matches(contents, proof):
                    return False
                witnesses = (self.catalog_parents.get((owner,proof["url"])),
                             self.discovery_history.get((proof["url"],proof["sha256"],stamp_value)))
                proof_stamp = datetime.fromisoformat(stamp_value)
                if proof_stamp.tzinfo is None:
                    return False
                if not any(w and w["count"] == len(contents)
                           and w["started"] <= proof_stamp.timestamp() <= w["ended"] for w in witnesses):
                    return False
                return any(o["bank_id"] == site and o["sha256"] == proof["sha256"]
                           and o["observed_at"] == stamp_value and o["url"] == proof["url"]
                           and o["status_code"] == 200 and o["method"] == "GET" and o["operation"] == SEED
                           and o["freshness"] == "live" and o["cache_origin"] == "network"
                           and o["tls_verification"] == "verified" and o["response_bytes"] == len(contents)
                           and o["content_type"].split(";",1)[0].strip().lower() in (
                               "application/javascript","text/javascript","application/ecmascript","text/ecmascript")
                           and (o["requested_url"] == proof["url"] or o["redirect_chain"])
                           for o in json.loads(p_meta.read_bytes())["observations"])

            current_witness = self.catalog_parents.get((owner,parent))
            prior_witness = self.discovery_history.get((parent, sha, row["observed_at"]))
            if not (current_witness or prior_witness) or not re.fullmatch(r"[a-f0-9]{64}",sha):
                return False
            body_path, meta_path = raw/(sha+".body"), raw/(sha+".json")
            if body_path.is_symlink() or meta_path.is_symlink():
                return False
            body = body_path.read_bytes()
            if hashlib.sha256(body).hexdigest() != sha:
                return False
            meta = json.loads(meta_path.read_bytes())
            for obs in meta["observations"]:
                if not (obs["bank_id"]==site and obs["sha256"]==sha and obs["observed_at"]==row["observed_at"]
                        and obs["status_code"]==200 and obs["method"]=="GET" and obs["operation"]==SEED
                        and obs["freshness"]=="live" and obs["cache_origin"]=="network"
                        and obs["tls_verification"]=="verified"
                        and obs["response_bytes"]==len(body) and obs["url"]==parent
                        and (obs["requested_url"]==parent or obs["redirect_chain"])):
                    continue
                stamp = datetime.fromisoformat(obs["observed_at"])
                if stamp.tzinfo is None:
                    continue
                witness = next((w for w in (current_witness, prior_witness) if w
                                and w["count"] == len(body)
                                and w["started"] <= stamp.timestamp() <= w["ended"]), None)
                if witness is None:
                    continue
                mime=obs["content_type"].split(";",1)[0].strip().lower()
                if restricted and mime not in ("application/json",) and not mime.endswith("+json"):
                    continue
                if mime in ("text/html","application/xhtml+xml"):
                    links = parse_html(body,url=parent,allowed_domains=set(self.p["domains"]),max_text=0,source_encoding=obs.get("response_charset"))["link_occurrences"]
                    exact = any(link["occurrence_id"] == row.get("link_occurrence_id")
                                and link["visibility_status"] != "hidden_or_nonvisible_markup"
                                and link["url"] and _safe_observation(link["url"],parent,set(self.p["domains"])) == (url,True)
                                for link in links)
                    if not exact:
                        exact = any(asset["occurrence_id"] == row.get("link_occurrence_id")
                                    and asset["eligible"] and asset["url"] == url
                                    for asset in _asset_observations(body, parent, set(self.p["domains"]),
                                                                      obs.get("response_charset")))
                elif mime in ("application/javascript","text/javascript","application/ecmascript","text/ecmascript"):
                    exact = any(
                        asset["occurrence_id"] == row.get("link_occurrence_id") and asset["url"] == url
                        and (asset["eligible"] or (asset.get("requires_review") and (
                             (asset["kind"] == "api_literal" and url in scope.get("reviewed_api_gets", []))
                             or (asset["kind"] == "configuration_get" and any(r["config_url"] == url for r in recipes)))))
                        for asset in _script_observations(body, parent, set(self.p["domains"]), obs.get("response_charset"))
                    )
                elif mime == "application/json" or mime.endswith("+json"):
                    options, _ = configured_candidates(body,parent,row["observed_at"],recipes,set(self.p["domains"]))
                    exact = any(asset["url"] == url and asset["occurrence_id"] == row.get("link_occurrence_id")
                                and any(r["config_url"] == parent
                                        and r["base_url"].rstrip("/") + r["operation_path"] == url.split("?")[0]
                                        and all(trusted_script_proof(proof) for proof in r["script_proofs"])
                                        for r in recipes)
                                for asset in options)
                elif mime in ("application/xml","text/xml"):
                    exact = any(_safe_observation(link,parent,set(self.p["domains"])) == (url,True)
                                for link in parse_sitemap_xml(body,base_url=parent,allowed_domains=set(self.p["domains"]),limit=len(body)))
                else:
                    exact = False
                # Previously read root may be revisited through its explicit root tool,
                # not by inventing a linked page or bypassing the actual observation.
                if exact and time.time()+timeout <= expiry(self.p["expires"]) and timeout <= self.remaining():
                    self.log("discovery_witness_verified",worker=owner,parent_index=witness["index"],
                             parent_run=witness.get("source_run",generation),
                             source_sha256=sha,entity_id=identifier,receipt_binding="GET_V1_ACCOUNTING_ONLY")
                    return True
        except (OSError, KeyError, TypeError, ValueError, AttributeError):
            return False
        return False

    def catalog_allowed(self, url, limit, timeout, *, owner=None, context=None):
        # Core reports a URL, not a tool ID. Verify its stored discovery witness
        # and the parent observation in the fresh, plan-bound run directory.
        if self.loaded is None:
            return False
        rule = next((r for r in self.p.get("catalog_reads", []) if r["url"] == url), None)
        entity = None
        if not rule:
            # Supplied only by trusted in-process Backend, never mailbox IPC.
            if not isinstance(context, tuple) or len(context) != 6:
                return False
            scope_id, bank, tool, identifier, parent, generation = context
            scope = next((r for r in self.p.get("catalog_scopes", []) if r["scope_id"] == scope_id), None)
            if (not scope or bank != self.p["bank_id"] or generation != self.p["run_id"]
                    or scope["tool"] != tool or scope["parent"] != parent
                    or not isinstance(identifier, str) or not re.fullmatch(r"[a-f0-9]{24}", identifier)
                    or not catalog_scope_matches(scope, url)):
                return False
            entity = (scope["bucket"], identifier)
            # Transient exact check; never write the pinned policy.
            rule = dict(scope, url=url)
        if limit > rule["max_bytes"]:
            return False
        cfg = self.loaded.profile.runtime
        state = self.loaded.resolve_project_path(cfg.state_dir) / "public-catalog.json"
        raw = self.loaded.resolve_project_path(cfg.evidence_dir) / "raw"
        if rule.get("parent_evidence") == "same_session":
            return self.fresh_catalog_allowed(rule, state, raw, timeout, owner, entity=entity)
        sha = rule["parent_sha256"]
        parent = rule["parent"]
        bank = self.p["bank_id"]
        try:
            catalog = json.loads(state.read_bytes())
            if catalog["bank_id"] != bank or digest(raw / (sha+".body")) != sha:
                return False
            metadata = json.loads((raw / (sha+".json")).read_bytes())
            times = {o["observed_at"] for o in metadata["observations"]
                     if o["bank_id"] == bank and o["sha256"] == sha and o["status_code"] == 200
                     and o["method"] == "GET" and o["operation"] == SEED and o["freshness"] == "live"
                     and o["requested_url"] == o["url"] == parent}
            for bucket in ("services", "documents"):
                for row in catalog[bucket].values():
                    if (row.get("bank_id") == bank and row.get("source_sha256") == sha
                            and row.get("source_url") == parent and row.get("observed_at") in times
                            and SourceClient.canonical_url(row["url"]) == url):
                        return time.time()+timeout <= expiry(rule["expires"]) and timeout <= self.remaining()
        except (OSError, KeyError, TypeError, ValueError):
            return False
        return False

    def fresh_catalog_allowed(self, rule, state, raw, timeout, owner, *, entity=None):
        """Check the exact reviewed destination against this run's settled parent.

        V1 accounting cannot cryptographically bind a response receipt to its
        bytes. Do not claim that: this checks trusted private Worker evidence,
        actual raw bytes, matching registry/HTML link and Host accounting.
        """
        parent, url = rule["parent"], rule["url"]
        bank = self.p["bank_id"]
        settled = self.catalog_parents.get((owner, parent))
        if not settled:
            return False
        try:
            if time.time()+timeout > expiry(rule["expires"]) or timeout > self.remaining():
                return False
            if state.is_symlink() or raw.is_symlink():
                return False
            catalog = json.loads(state.read_bytes())
            if catalog["bank_id"] != bank:
                return False
            for bucket in ((entity[0],) if entity else ("services", "documents")):
                for key, row in catalog[bucket].items():
                    if entity is not None:
                        from shahab_mcp_core.parsers import entity_id
                        kind, id_field = CATALOG_BUCKETS[bucket]
                        if (key != entity[1] or row.get(id_field) != key
                                or entity_id(bank, kind, row.get("url", "")) != key):
                            continue
                    sha = row.get("source_sha256")
                    if (row.get("bank_id") != bank or row.get("source_url") != parent
                            or not isinstance(sha, str) or not re.fullmatch("[a-f0-9]{64}", sha)
                            or SourceClient.canonical_url(row["url"]) != url):
                        continue
                    body_path, meta_path = raw / (sha+".body"), raw / (sha+".json")
                    if (body_path.is_symlink() or meta_path.is_symlink()
                            or not body_path.is_file() or not meta_path.is_file()
                            or body_path.stat().st_size != settled["count"]):
                        continue
                    body = body_path.read_bytes()
                    if len(body) != settled["count"] or hashlib.sha256(body).hexdigest() != sha:
                        continue
                    metadata = json.loads(meta_path.read_bytes())
                    for o in metadata["observations"]:
                        if not (o["bank_id"] == bank and o["sha256"] == sha and o["status_code"] == 200
                                and o["method"] == "GET" and o["operation"] == SEED
                                and o["freshness"] == "live" and o["cache_origin"] == "network"
                                and o["tls_verification"] == "verified" and not o["redirect_chain"]
                                and o["response_bytes"] == len(body)
                                and o["requested_url"] == o["url"] == parent
                                and o["observed_at"] == row.get("observed_at")):
                            continue
                        observed = datetime.fromisoformat(o["observed_at"])
                        if observed.tzinfo is None or not settled["started"] <= observed.timestamp() <= settled["ended"]:
                            continue
                        # Independently confirm the destination actually occurs in
                        # the fresh HTML, not merely in a registry row.
                        if not o["content_type"].startswith(("text/html","application/xhtml+xml")):
                            continue
                        from bs4 import BeautifulSoup
                        from shahab_mcp_core.parsers import safe_link
                        for anchor in BeautifulSoup(body,"html.parser").select("a[href]"):
                            link = safe_link(parent, anchor.get("href"), set(self.p["domains"]))
                            if link and SourceClient.canonical_url(link) == url:
                                if time.time()+timeout > expiry(rule["expires"]) or timeout > self.remaining():
                                    return False
                                self.log("catalog_witness_verified", worker=owner,
                                         parent_index=settled["index"], source_sha256=sha,
                                         parent=hashlib.sha256(parent.encode()).hexdigest(),
                                         destination=hashlib.sha256(url.encode()).hexdigest(),
                                         receipt_binding="GET_V1_ACCOUNTING_ONLY",
                                         **({"scope_id": rule["scope_id"], "entity_id": entity[1]} if entity else {}))
                                return True
        except (OSError, KeyError, TypeError, ValueError, AttributeError):
            return False
        return False

    def selected_allowed(self, owner, args, context):
        """Independent selected reference validation; only a transient exact rule."""
        if self.loaded is None or not isinstance(context, dict) or not self.p.get("selected_scopes"):
            return None
        try:
            ref = args["reference"]
            session = args["session_id"]
            url, raw_url = args["exact_url"], ref["url"]
            scope = next((r for r in self.p["selected_scopes"] if r["scope_id"] == context["scope_id"]), None)
            if (not scope or context["generation"] != self.p["run_id"]
                    or context["bank"] != self.p["bank_id"] or context["tool"] != "read_page"
                    or context["producer"] != scope["producer"] or context["parent"] != scope["parent"]
                    or context["target"] != url or context["raw_url"] != raw_url
                    or context["session"] != session or not re.fullmatch(r"[a-f0-9]{32}", session)
                    or ref["bank_id"] != self.p["bank_id"] or ref["session_id"] != session
                    or ref["reference_id"] != context["reference_id"]
                    or ref["parent_source_url"] != context["parent"]
                    or ref["parent_source_sha256"] != context["parent_sha256"]
                    or ref["observed_at"] != context["observed_at"]
                    or ref["occurrence_id"] != context["occurrence_id"]
                    or ref["href_raw"] != context["href_raw"]
                    or SourceClient.canonical_url(raw_url) != url or not selected_scope_matches(scope, url)
                    or url in self.spent or owner in self.pending):
                return None
            parent, sha, observed_at = context["parent"], context["parent_sha256"], context["observed_at"]
            settled = self.catalog_parents.get((owner,parent))
            if (not settled or not re.fullmatch(r"[a-f0-9]{64}", sha)
                    or not re.fullmatch(r"[a-f0-9]{24}", context["occurrence_id"])
                    or not re.fullmatch(r"[a-f0-9]{24}", context["reference_id"])):
                return None
            raw = self.loaded.resolve_project_path(self.loaded.profile.runtime.evidence_dir) / "raw"
            body_path, meta_path = raw / (sha+".body"), raw / (sha+".json")
            if (raw.is_symlink() or body_path.is_symlink() or meta_path.is_symlink()
                    or not body_path.is_file() or not meta_path.is_file()
                    or body_path.stat().st_size != settled["count"]):
                return None
            body = body_path.read_bytes()
            if len(body) != settled["count"] or hashlib.sha256(body).hexdigest() != sha:
                return None
            metadata = json.loads(meta_path.read_bytes())
            observed = datetime.fromisoformat(observed_at)
            if observed.tzinfo is None or not settled["started"] <= observed.timestamp() <= settled["ended"]:
                return None
            if not any(o["bank_id"] == self.p["bank_id"] and o["sha256"] == sha and o["status_code"] == 200
                       and o["method"] == "GET" and o["operation"] == SEED and o["freshness"] == "live"
                       and o["cache_origin"] == "network" and o["tls_verification"] == "verified"
                       and not o["redirect_chain"] and o["response_bytes"] == len(body)
                       and o["requested_url"] == o["url"] == parent and o["observed_at"] == observed_at
                       and o["content_type"].startswith(("text/html","application/xhtml+xml"))
                       for o in metadata["observations"]):
                return None
            # Reuse the Core parser's untouched-DOM occurrence identity. Do not
            # authorize from a worker assertion or an arbitrary same-domain link.
            from shahab_mcp_core.parsers import parse_html
            page = parse_html(body, url=parent, allowed_domains=set(self.p["domains"]))
            occurrences = [link for link in page["link_occurrences"] if
                           link["classification"] == "internal_allowed"
                           and link["occurrence_id"] == context["occurrence_id"]
                           and link["href_raw"] == context["href_raw"] and link["url"] == raw_url]
            identity = hashlib.sha256("\0".join((self.p["bank_id"],session,sha,
                                                context["occurrence_id"],raw_url)).encode("utf-8")).hexdigest()[:24]
            if len(occurrences) != 1 or identity != context["reference_id"]:
                return None
            until = min(expiry(scope["expires"]), time.time()+self.remaining())
            if (until <= time.time() or self.stopped.is_set() or self.requests >= self.p["requests"]
                    or self.used+self.reserved+scope["max_bytes"] > self.p["total_bytes"]):
                return None
            rule = dict(operation=SELECTED,method="GET",url=url,parent=parent,parent_sha256=sha,
                        ref=scope["ref"],expires=datetime.fromtimestamp(until,timezone.utc).isoformat(),
                        max_bytes=scope["max_bytes"])
            read_grant(rule,self.p["bank_id"],session)
            self.log("selected_witness_verified",worker=owner,parent_index=settled["index"],
                     source_sha256=sha,scope_id=scope["scope_id"],reference_id=identity,
                     occurrence_id=context["occurrence_id"],destination=hashlib.sha256(url.encode()).hexdigest(),
                     receipt_binding="GET_V1_ACCOUNTING_ONLY")
            return rule
        except (OSError, KeyError, TypeError, ValueError, AttributeError, SourceError):
            return None

    def _flow(self, owner, method, a):
        from shahab_mcp_core.read_flow import (mapped, first_page, scope_for,
                                               step_spec, validate_rule, wire_digest)
        p = self.p
        if p["mode"] != "live" or self.remaining() <= 0 or self.stopped.is_set():
            return False
        state = self.flows.get(owner)
        if method == "open_flow":
            if set(a) != {"bank_id","session_id","operation","contract","filters"}:
                return False
            session = a["session_id"]
            if (not session or a["bank_id"] != p["bank_id"] or self.sessions.setdefault(owner, session) != session
                    or state and state["phase"] in ("held","active","resource_unresolved")
                    or any(x["phase"]=="resource_unresolved" for x in self.flows.values())):
                return False
            for r in p["reads"]:
                if (r["contract"] == a["contract"] and r["operation"] == a["operation"]
                        and r["contract"] not in self.spent and expiry(r["expires"]) > time.time()
                        and json.dumps(r["filters"], sort_keys=True) == json.dumps(a["filters"], sort_keys=True)):
                    admission=None
                    if "resource_policy_v1" in r:
                        from shahab_mcp_core.read_resources import validate_resource_policy,resource_policy_digest
                        policy=validate_resource_policy(r)
                        # The guard must already cover the actual execution context.
                        # Missing controller or unverifiable capability is a denial.
                        if self.resource_runtime is None or self.resource_runtime.admit(
                            owner=owner,run=p["run_id"],contract=r["contract"],policy=policy) is not True:
                            self.log("resource_runtime_denied",contract=r["contract"])
                            return False
                        remaining=min(self.remaining(),expiry(r["expires"])-time.time(),r["ttl"])
                        if remaining<=0:
                            return False
                        admission=dict(run=p["run_id"],contract=r["contract"],
                                       policy_sha256=resource_policy_digest(policy),
                                       backend=policy["runtime_memory"]["backend"],deadline_seconds=remaining)
                    self.spent.add(r["contract"])
                    flow_until=expiry(r["expires"])
                    if "ttl" in r:
                        flow_until=min(flow_until,time.time()+r["ttl"])
                    self.flows[owner] = dict(rule=r, index=0, parent=None, phase="ready",
                                             until=flow_until, times={},outbound=0,raw=0,streams=0)
                    from shahab_mcp_core.read_paging import get_page_enabled
                    if get_page_enabled(r):
                        self.flows[owner].update(get_page_start=r["paging"]["start"],get_prior_pages=0)
                    if admission is not None:self.flows[owner]["resource_dispatches"]=[]
                    key=(p["bank_id"],session,r["operation"],r["contract"],hashlib.sha256(
                        json.dumps(r["filters"],sort_keys=True,separators=(",",":")).encode()).hexdigest())
                    envelope=self.read_checkpoints.get(key)
                    result=dict(rule=r,run=p["run_id"],
                                **({"resource_admission":admission} if admission is not None else {}))
                    if envelope is not None:
                        if key not in self.resume_intents:
                            result["read_resume_required"]=True
                        else:
                            from shahab_mcp_core.read_checkpoint import digest
                            payload=envelope.get("payload",{})
                            if envelope.get("digest")!=digest(payload):
                                return False
                            result["read_resume_v1"]={"explicit":True,"approved":True,
                                "run":p["run_id"],"previous_run":payload.get("run"),
                                "checkpoint":envelope}
                            self.flows[owner]["parent"]=payload.get("parent")
                            if get_page_enabled(r):
                                from shahab_mcp_core.read_paging import validate_get_checkpoint
                                try:validate_get_checkpoint(r,payload)
                                except (ValueError,TypeError,KeyError):return False
                                self.flows[owner].update(get_page_start=payload["page"],get_prior_pages=payload["committed_pages"])
                            self.resume_intents.remove(key)
                    return result
            return False
        if method == "read_checkpoint":
            if (not state or state["phase"] in ("active","resource_unresolved")
                    or set(a)!={"session_id","run","contract","consumed_digest","checkpoint"}
                    or a["session_id"]!=self.sessions.get(owner) or a["run"]!=p["run_id"]
                    or a["contract"]!=state["rule"]["contract"]):
                return False
            rule=state["rule"]
            key=(p["bank_id"],a["session_id"],rule["operation"],rule["contract"],hashlib.sha256(
                json.dumps(rule["filters"],sort_keys=True,separators=(",",":")).encode()).hexdigest())
            current=self.read_checkpoints.get(key)
            current_digest=current.get("digest") if current else None
            if a["consumed_digest"]!=current_digest:
                return False
            if a["checkpoint"] is None:
                self.read_checkpoints.pop(key,None)
                return True
            envelope=a["checkpoint"]
            from shahab_mcp_core.read_checkpoint import digest
            if (type(envelope) is not dict or set(envelope)!={"payload","digest"}
                    or envelope["digest"]!=digest(envelope["payload"])):
                return False
            payload=envelope["payload"]
            if (payload.get("run")!=a["run"] or payload.get("session_id")!=a["session_id"]
                    or payload.get("contract")!=a["contract"]
                    or payload.get("operation")!=rule["operation"]
                    or payload.get("bank_id")!=p["bank_id"]):
                return False
            from shahab_mcp_core.read_checkpoint import context as checkpoint_context
            if (payload.get("context")!=checkpoint_context(bank_id=p["bank_id"],session_id=a["session_id"],rule=rule)
                    or payload.get("rule_sha256")!=digest(rule)):
                return False
            from shahab_mcp_core.read_paging import get_page_enabled,validate_get_checkpoint
            if get_page_enabled(rule):
                try:validate_get_checkpoint(rule,payload)
                except (ValueError,TypeError,KeyError):return False
                settled_pages=max(0,state["index"]-len(rule["steps"])+1)
                if payload["committed_pages"]!=state["get_prior_pages"]+settled_pages:
                    return False
            self.read_checkpoints[key]=envelope
            return True
        if method == "close_flow":
            if not state or state["phase"] in ("active","resource_unresolved"):
                return False
            expected=dict(session_id=self.sessions[owner],contract=state["rule"]["contract"])
            if "resource_policy_v1" in state["rule"]:
                from shahab_mcp_core.read_resources import resource_policy_digest
                policy=state["rule"]["resource_policy_v1"]
                receipt=a.get("resource_receipt_v1")
                if {k:v for k,v in a.items() if k!="resource_receipt_v1"}!=expected:
                    return False
                # Seal the flow before any external cleanup/verification. An
                # incomplete receipt must never authorize another operation.
                state["phase"]="resource_unresolved"
                if type(receipt) is not dict or (receipt.get("run")!=p["run_id"] or
                    receipt.get("contract")!=expected["contract"] or
                    receipt.get("policy_sha256")!=resource_policy_digest(policy)):
                    self.log("resource_receipt_missing_or_invalid",contract=expected["contract"])
                    return False
                # A partial logical receipt is not a native/lifetime proof.
                # Preserve the state and deny continuation on ambiguous loss.
                self.log("resource_receipt",contract=expected["contract"],receipt=receipt)
                if self.resource_runtime is None:return False
                from resource_reconcile import reconcile_completed
                consistent=reconcile_completed(policy,receipt,state["resource_dispatches"],allow_empty=state.get("p16_verified_local_delivery") is True)
                self.log("resource_receipt_reconciliation",contract=expected["contract"],consistent=consistent)
                # No release on a claimed-complete but contradictory receipt.
                # Incomplete receipts still obtain native diagnostic evidence.
                if not consistent and receipt.get("evidence_complete") is True:return False
                verified=self.resource_runtime.finish(
                    owner=owner,run=p["run_id"],contract=expected["contract"],receipt=receipt)
                native=getattr(self.resource_runtime,"last_flow_evidence",None)
                if native is not None:self.log("resource_runtime_at_settlement",contract=expected["contract"],evidence=native)
                if verified is not True or not consistent:return False
                if receipt.get("evidence_complete") is not True or receipt.get("managed_verified") is not True:
                    return False
            elif a!=expected:
                return False
            del self.flows[owner]
            self.pending.pop(owner, None)
            return True
        if (not state or state["until"] <= time.time()
                or any(x["phase"]=="resource_unresolved" for x in self.flows.values())):
            return False
        rule, i = state["rule"], state["index"]
        v3 = p["version"] in (3, 4)
        destination=None
        dynamic=False
        get_query=False
        if v3:
            from shahab_mcp_core.read_plan import count, at, metadata
            if i >= count(rule):
                return False
            from shahab_mcp_core import read_destination
            dynamic=read_destination.pending(rule,i)
            if dynamic:
                if method=="bind_step":
                    if state["phase"]!="ready" or not state["parent"]:
                        return False
                    scope=a.get("scope")
                    if not (type(scope) is list and len(scope)==12 and type(scope[11]) is dict):
                        return False
                    candidate=scope[11].get("destination_v1")
                    try:
                        destination=read_destination.resolve(rule,candidate)
                    except (ValueError,TypeError,KeyError,OverflowError):
                        return False
                    if candidate!=destination or destination in state.get("destinations",set()) or destination==rule["steps"][-1]["url"]:
                        return False
                else:
                    destination=state.get("resolved_destination")
                    if destination is None:
                        return False
            from shahab_mcp_core.read_paging import get_page_enabled,get_page_url
            get_query=get_page_enabled(rule) and i>=len(rule["steps"])-1
            if get_query:
                try:
                    destination=get_page_url(rule,state["get_page_start"]+i-len(rule["steps"])+1)
                except (ValueError,TypeError,KeyError):return False
            step = at(rule, i, destination)
            for b in step["bindings"]:
                if time.time() >= state["times"][b["from"]] + b["ttl"]:
                    return False
        verb, url, accept = step_spec(rule, i, destination)
        if method == "bind_step":
            if (state["phase"] != "ready" or (not v3 and i >= rule["pages"] + int(bool(rule["form"])))
                    or set(a) != {"scope","size","mime","body_hash","headers","identity"}):
                return False
            scope = scope_for(p["bank_id"], self.sessions[owner], p["run_id"], rule, i, state["parent"],destination)
            if a["scope"] != scope or type(a["size"]) is not int:
                return False
            expected_commitment=None
            if v3:
                mime, extra = metadata(step)
                if p["version"]==4:
                    from shahab_mcp_core.read_plan import application_headers
                    extra.update(application_headers(step))
                else:
                    extra.update(step["headers"])
                expected = b""
                if verb == "POST":
                    minimum = 0 if step["codec"].get("format") in ("absent","empty","cbor-seq") else 1
                    if not minimum <= a["size"] <= rule["max_request_bytes"]:
                        return False
                    expected = None
                    if not step["bindings"] and (dynamic or not (i >= len(rule["steps"])-1 and rule["paging"])):
                        from shahab_mcp_core.read_plan import encode_step
                        if "resource_policy_v1" in rule:
                            if self.resource_runtime is None:return False
                            expected_commitment=self.resource_runtime.verify_static(rule,step)
                        else:
                            expected = encode_step(rule, step, {
                                v:rule["filters"][k] for k,v in step["mapping"].items()})[0]
            else:
                mime, extra = validate_rule(rule, p["domains"], p["response_bytes"])
                expected = b""
                if verb == "GET":
                    mime, extra = None, {}
                else:
                    if not 0 < a["size"] <= rule["max_request_bytes"]:
                        return False
                    # Dynamic bytes are validated in the trusted worker. Only their commitment
                    # crosses the mailbox. For static content independently recompute it here.
                    if rule["csrf"] or i > int(bool(rule["form"])):
                        expected = None
                    else:
                        expected = mapped(rule, page=first_page(rule))[0]
            if expected_commitment is not None and expected_commitment!=dict(size=a["size"],sha256=a["body_hash"]):
                return False
            if expected is not None and (len(expected) != a["size"] or
                    hashlib.sha256(expected).hexdigest() != a["body_hash"]):
                return False
            protected = {k:authorization.header_commitment(v) for k,v in extra.items()}
            if v3:
                if "provider" in step:
                    from shahab_mcp_core.authorization import provider_headers
                    for key in provider_headers(step["provider"]):
                        protected[key]=a["headers"].get(key)
                    if isinstance(step["provider"],dict) and step["provider"].get("kind")=="Message-Signature":
                        from shahab_mcp_core.read_signing import content_digest
                        algorithms=step["provider"]["digest_algorithms"]
                        if expected is not None:
                            digest=content_digest(expected,algorithms)
                        elif algorithms==["sha-256"]:
                            import base64
                            digest="sha-256=:"+base64.b64encode(bytes.fromhex(a["body_hash"])).decode()+":"
                        else:
                            digest=None
                        # Static content checked independently by Host;
                        # dynamic content checked again at actual transport.
                        if digest is not None and protected["Content-Digest"]!=hashlib.sha256(digest.encode()).hexdigest():
                            return False
                for binding in step["bindings"]:
                    if binding["to"] == "header":
                        name = binding["name"]
                        protected[name] = a["headers"].get(name)
            use_cookie = step["send"] if v3 else verb == "POST" and rule["cookie"]
            if v3 and use_cookie and "Cookie" not in a["headers"]:
                from shahab_mcp_core.read_cookies import mode, slot
                if not all(mode(slot(rule,k))=="optional" for k in use_cookie):
                    return False
            elif use_cookie:
                protected["Cookie"] = a["headers"].get("Cookie")
            if (a["mime"] != mime or a["headers"] != protected
                    or not all(isinstance(h,str) and re.fullmatch("[0-9a-f]{64}",h)
                               for h in [a["body_hash"], *protected.values()])
                    or a["identity"] != wire_digest(verb,url,mime,accept,a["body_hash"],protected,scope)):
                return False
            grant = uuid4().hex
            state.update(phase="held", grant=grant, identity=a["identity"], size=a["size"])
            if dynamic or get_query:
                state["resolved_destination"]=destination
                if dynamic:state.setdefault("destinations",set()).add(destination)
            return grant
        if (method != "reserve" or state["phase"] != "held"
                or set(a) != set("bank_id operation exact_url method request_bytes max_response_bytes deadline_seconds grant identity".split())
                or (a["grant"],a["identity"],a["bank_id"],a["operation"],a["exact_url"],a["method"],
                    a["request_bytes"],a["max_response_bytes"]) != (state["grant"],state["identity"],
                    p["bank_id"],rule["operation"],url,verb,state["size"],rule["max_bytes"])
                or not number(a["deadline_seconds"]) or a["deadline_seconds"] > self.remaining()):
            return False
        if p["version"]==4:
            raw_limit=step.get("wire",{}).get("raw_limit",rule["max_bytes"])
            quota=rule.get("quota",dict(outbound=100_000_000,raw=100_000_000,streams=4096))
            if (state["outbound"]+state["size"]>quota["outbound"]
                    or state["raw"]+raw_limit>quota["raw"] or state["streams"]>=quota["streams"]):
                return False
            state["raw_limit"]=raw_limit
        state["phase"] = "closed"
        self.pending[owner] = (rule["operation"],url,verb,state["size"],rule["max_bytes"],state["until"])
        return True

    def handle(self, owner, method, a, *, catalog_context=None, selected_context=None):
        with self.lock:
            return self._handle(owner, method, a, catalog_context=catalog_context, selected_context=selected_context)

    def _handle(self, owner, method, a, *, catalog_context=None, selected_context=None):
        v2 = self.p.get("version") in (2, 3, 4)
        if v2 and method not in ("record","settle"):
            decision = self._flow(owner, method, a)
            if method != "reserve" or not decision:
                return decision
            a = {k:v for k,v in a.items() if k not in ("grant","identity")}

        p = self.p
        if method in ("record", "settle"):
            token = a["token"]
            row = self.active.get(token)
            if not row or row["owner"] != owner:
                return False
            if method == "record":
                n = a["count"]
                if type(n) is not int or not 0 <= n <= row["left"]:
                    return False
                row["left"] -= n
                self.reserved -= n
                self.used += n
                self.log("bytes", index=row["index"], count=n)
            else:
                n = a["response_bytes"]
                if type(n) is not int or n != row["limit"]-row["left"]:
                    self.log("ambiguous_settlement",index=row["index"])
                    require(False, "ambiguous settlement")
                require(a["outcome"] in ("response","transport_error","retry","redirect"))
                # Validate the entire settlement before mutating reservations.
                # A contradictory raw count or digest must not refund bytes.
                state=self.flows[owner] if v2 else None
                step=None
                step_id=None
                csrf_until=None
                if v2:
                    if p["version"]==4:
                        raw=a["raw_bytes"]
                        require(type(raw) is int and 0<=raw<=state["raw_limit"])
                        if "resource_dispatches" in state:
                            from shahab_mcp_core.read_plan import at
                            step=at(state["rule"],state["index"],state.get("resolved_destination"))
                    if a["outcome"]=="response":
                        require(re.fullmatch("[a-f0-9]{64}",a["response_sha256"]))
                        if p["version"] in (3,4):
                            from shahab_mcp_core.read_plan import at
                            step_id=(step if step is not None else
                                     at(state["rule"],state["index"],state.get("resolved_destination")))["id"]
                        elif not state["index"] and state["rule"]["csrf"]:
                            csrf_until=min(state["until"],time.time()+state["rule"]["csrf"]["ttl"])
                self.reserved -= row["left"]
                if v2:
                    state["phase"] = "closed"
                    if p["version"]==4:
                        state["raw"]+=raw
                        if "resource_dispatches" in state:
                            state["resource_dispatches"].append(dict(index=state["index"],step=step,
                                outbound=state["size"],raw=raw,decoded=n,outcome=a["outcome"]))
                        self.log("wire_accounting",index=row["index"],encoded_response=raw,
                                 outbound=state["size"],streams=state["streams"])
                    if a["outcome"]=="response":
                        if step_id is not None:
                            state["times"][step_id]=time.time()
                            state.pop("resolved_destination",None)
                        elif csrf_until is not None:state["until"]=csrf_until
                        state.update(phase="ready",parent=a["response_sha256"],index=state["index"]+1)
                        self.log("redacted_response",index=row["index"],sha256=a["response_sha256"],
                                 request_sha256=state["identity"],redacted=True,replay=False)
                if row.get("catalog_parent"):
                    key = (owner,row["catalog_parent"])
                    if a["outcome"] == "response":
                        self.catalog_parents[key] = dict(index=row["index"], count=n,
                                                         started=row["started"], ended=_catalog_observation_time())
                        context=row.get("catalog_context")
                        if isinstance(context,tuple) and context and context[0]=="site_browser":
                            self.browser_parent_sources.setdefault((owner,context),{})[row["catalog_parent"]]=dict(self.catalog_parents[key])
                    else:
                        self.catalog_parents.pop(key, None)
                # A catalog hop is usable only after the actual source
                # reservation settles as a redirect. Never grant a second hop
                # on a failed or ambiguous source dispatch.
                expected = self.pending.get(owner)
                if expected and len(expected) == 7 and isinstance(expected[6], dict):
                    hop = expected[6]
                    if hop.get("kind") == "catalog_redirect" and hop["source_token"] == token:
                        if a["outcome"] == "redirect":
                            hop["source_token"] = None
                        else:
                            self.pending.pop(owner, None)
                if "ordinary_browser_request_id" in row:
                    self.ordinary_browser_bindings[owner]["active"].discard(row["ordinary_browser_request_id"])
                del self.active[token]
                self.log("settled", index=row["index"], count=n, outcome=a["outcome"])
            return True

        if a["bank_id"] != p["bank_id"]:
            return False
        op = a["operation"]
        if method == "reserve":
            fields=set("bank_id operation exact_url method request_bytes max_response_bytes deadline_seconds".split())
            require(set(a) in (fields,fields|{"browser_cors"},fields|{"public_referrer"}))
            browser_cors=a.get("browser_cors")
            public_referrer=a.get("public_referrer")
            if "public_referrer" in a and (v2 or not isinstance(public_referrer,str) or not p.get("discovery_scope")):
                return False
            if "browser_cors" in a and (browser_cors is None or v2):
                return False
            if p["mode"] != "live":
                return False
            url, verb, size = a["exact_url"], a["method"], a["request_bytes"]
            limit, timeout = a["max_response_bytes"], a["deadline_seconds"]
            # A trusted ordinary CDP event uses the existing Host deadline;
            # clamp to the current signed remaining time, not an extra cap or
            # a fractional guard timer. No other request contract changes.
            remaining=self.remaining()
            if (isinstance(catalog_context,tuple) and catalog_context and catalog_context[0]=="site_ordinary_browser"
                    and number(timeout)):
                timeout=min(timeout,remaining)
            if not (type(size) is int and type(limit) is int and 0 < limit <= p["response_bytes"]
                    and number(timeout) and timeout <= remaining
                    and self.requests < p["requests"] and self.used+self.reserved+limit <= p["total_bytes"]):
                return False
            expected = self.pending.get(owner)
            hop = (expected[6] if expected and len(expected) == 7
                   and isinstance(expected[6], dict) and expected[6].get("kind") == "catalog_redirect" else None)
            if p.get("discovery_scope"):
                if isinstance(catalog_context,tuple) and catalog_context and catalog_context[0]=="site_ordinary_browser":
                    direct=(not v2 and op==SEED and browser_cors is None and public_referrer is None
                            and self.ordinary_browser_allowed(url,limit,timeout,owner=owner,context=catalog_context,verb=verb,size=size))
                    if not direct:return False
                elif isinstance(catalog_context,tuple) and catalog_context and catalog_context[0]=="site_browser":
                    direct=(not v2 and op==SEED and size==0 and self.browser_allowed(
                        url,limit,timeout,owner=owner,context=catalog_context,verb=verb,browser_cors=browser_cors))
                else:
                    direct=(browser_cors is None and not v2 and op==SEED and verb=="GET" and size==0
                            and self.discovery_allowed(url,limit,timeout,owner=owner,context=catalog_context))
            elif browser_cors is not None:
                return False
            else:
                direct = (not v2 and op == SEED and verb == "GET" and size == 0
                          and (url in p["seeds"] or self.catalog_allowed(url, limit, timeout, owner=owner, context=catalog_context)))
            if browser_cors is not None and (hop is not None or not direct):
                return False
            if p.get("discovery_scope") and isinstance(catalog_context,tuple) and catalog_context and catalog_context[0]=="site_discovery":
                expected_referrer=self.discovery_referrer(url,catalog_context) if direct else None
                if expected_referrer!=public_referrer or (public_referrer is not None and hop is not None):return False
            elif public_referrer is not None:return False
            if hop is not None or not direct:
                expected = self.pending.pop(owner, None)
                if not expected or expected[:4] != (op,url,verb,size) or limit > expected[4]:
                    return False
                if hop is not None:
                    if hop["source_token"] is not None or hop["context"] != catalog_context:
                        return False
                elif len(expected) == 7 and expected[6] != selected_context:
                    return False
                if time.time() + (0 if v2 else timeout) > expected[5]:
                    return False
            self.pending.pop(owner, None)
            token = uuid4().hex
            if v2:
                self.flows[owner]["phase"] = "active"
                if p["version"]==4:
                    state=self.flows[owner]
                    state["outbound"]+=size
                    state["streams"]+=1
            self.requests += 1
            if isinstance(catalog_context,tuple) and catalog_context and catalog_context[0]=="site_browser":
                self.browser_selected_urls.setdefault((owner,catalog_context),url)
                self.browser_started.add((owner,catalog_context))
            self.reserved += limit
            self.active[token] = dict(owner=owner, index=self.requests, left=limit, limit=limit)
            if isinstance(catalog_context,tuple) and catalog_context and catalog_context[0]=="site_ordinary_browser":
                rid=catalog_context[3]
                self.active[token]["ordinary_browser_request_id"]=rid
                self.ordinary_browser_bindings[owner]["active"].add(rid)

            if public_referrer is not None:self.active[token]["public_referrer"]=True
            if not v2 and op == SEED and catalog_context is not None:
                self.active[token].update(catalog_url=url, catalog_context=catalog_context,
                                          discovery_hops=hop.get("discovery_hops",0) if hop else 0)
            if hop is not None:
                self.log("catalog_redirect_followed", worker=owner, index=self.requests,
                         source_index=hop["source_index"], source=hop["source"],
                         destination=hashlib.sha256(url.encode()).hexdigest(), http_status=hop["http_status"])
            legacy_parent = (url in p["seeds"] and any(
                r.get("parent_evidence") == "same_session" and r["parent"] == url
                for r in (*p.get("catalog_reads", []), *p.get("catalog_scopes", []), *p.get("selected_scopes", []))))
            if not v2 and op == SEED and verb == "GET" and size == 0 and (p.get("discovery_scope") or legacy_parent) and "ordinary_browser_request_id" not in self.active[token]:
                self.catalog_parents.pop((owner,url), None)
                self.active[token].update(catalog_parent=url, started=_catalog_observation_time())
            self.log("reserved", index=self.requests, worker=owner, operation=op, method=verb,
                     destination=hashlib.sha256(url.encode()).hexdigest(), ceiling=limit,
                     **({"browser_cors_sha256":SourceClient.request_digest(verb,url,"*/*",browser_cors=browser_cors)}
                        if browser_cors is not None else {}),
                     **({"public_referrer_sha256":SourceClient.request_digest(verb,url,"text/html, application/xhtml+xml, application/json, application/xml, text/xml, application/pdf, text/plain, */*",public_referrer=public_referrer)} if public_referrer is not None else {}))
            return token

        session = a["session_id"]
        if not session or self.sessions.setdefault(owner, session) != session:
            return False
        if method == "read" and op == SELECTED and p["mode"] == "live":
            ref = a["reference"]
            for r in p["reads"]:
                url = r["url"]
                if (url == a["exact_url"] == SourceClient.canonical_url(ref["url"]) and url not in self.spent
                    and ref["bank_id"] == p["bank_id"] and ref["session_id"] == session
                    and ref["parent_source_url"] == r["parent"] and ref["parent_source_sha256"] == r["parent_sha256"]):
                    g = read_grant(r, p["bank_id"], session)
                    self.spent.add(url)
                    self.pending[owner] = (op,url,g.method,len(g.request_body or b""),g.max_bytes,expiry(r["expires"]))
                    return r
            if not v2 and p.get("selected_scopes"):
                rule = self.selected_allowed(owner,a,selected_context)
                if rule:
                    g = read_grant(rule,p["bank_id"],session)
                    self.spent.add(rule["url"])
                    self.pending[owner] = (op,rule["url"],"GET",0,g.max_bytes,expiry(rule["expires"]),dict(selected_context))
                    return rule
        if op != SEED or a.get("method") != "GET":
            return False
        if method == "redirect":
            if p.get("discovery_scope"):
                from shahab_mcp_core.discovery import _safe_observation
                current,target=a["current_url"],a["target_url"]
                status=a["status_code"]
                safe,eligible=_safe_observation(target,current,set(p["domains"]))
                reviewed_api = p["discovery_scope"].get("reviewed_api_gets", [])
                from shahab_mcp_core.discovery_config import configured_origin_only
                recipes = p["discovery_scope"].get("reviewed_configured_gets", [])
                if (configured_origin_only(current,p["discovery_scope"]["root"],recipes)
                        or configured_origin_only(target,p["discovery_scope"]["root"],recipes)
                        or any(r["config_url"] == current for r in recipes)):
                    return False
                if current in reviewed_api and target not in reviewed_api:
                    return False
                active=[(token,row) for token,row in self.active.items()
                        if row["owner"]==owner and row.get("catalog_url")==current]
                if (len(active)!=1 or owner in self.pending or not eligible or safe!=target
                        or status not in (301,302,303,307,308)):
                    return False
                token,row=active[0]
                if row.get("public_referrer"):return False
                context=row.get("catalog_context")
                hops=row.get("discovery_hops",0)+1
                if (not isinstance(context,tuple) or context[0] not in ("site_discovery","site_browser")
                        or hops>self.loaded.profile.runtime.max_redirects):
                    return False
                if context[0]=="site_browser":
                    from shahab_mcp_core.browser_render import policy_allows
                    if not policy_allows(p["discovery_scope"].get("browser_render"),target,p["discovery_scope"]["root"],p["domains"]):
                        return False
                source=hashlib.sha256(current.encode()).hexdigest()
                self.pending[owner]=(op,target,"GET",0,p["response_bytes"],expiry(p["expires"]),
                    dict(kind="catalog_redirect",context=context,source_token=token,
                         source_index=row["index"],source=source,http_status=status,discovery_hops=hops))
                self.log("catalog_redirect_authorized",worker=owner,index=row["index"],source=source,
                         destination=hashlib.sha256(target.encode()).hexdigest(),http_status=status)
                return True
            for r in p["redirects"]:
                if (r["from"],r["to"],r["status"]) != (a["current_url"],a["target_url"],a["status_code"]):
                    continue
                pair = catalog_redirect_pair(p,r)
                if pair:
                    source_scope, target_scope = pair
                    active = [(token,row) for token,row in self.active.items()
                              if row["owner"] == owner and row.get("catalog_url") == r["from"]]
                    if len(active) != 1 or owner in self.pending:
                        return False
                    token,row = active[0]
                    context = row.get("catalog_context")
                    if (not isinstance(context, tuple) or len(context) != 6
                            or context[0] != source_scope["scope_id"]
                            or context[1] != p["bank_id"] or context[2] != source_scope["tool"]
                            or context[4] != source_scope["parent"] or context[5] != p["run_id"]):
                        return False
                    target_context = (target_scope["scope_id"], *context[1:])
                    until = min(expiry(source_scope["expires"]), expiry(target_scope["expires"]), expiry(p["expires"]))
                    if time.time() >= until:
                        return False
                    source = hashlib.sha256(r["from"].encode()).hexdigest()
                    self.pending[owner] = (op,r["to"],"GET",0,target_scope["max_bytes"],until,
                        dict(kind="catalog_redirect",context=target_context,source_token=token,
                             source_index=row["index"],source=source,http_status=r["status"]))
                    self.log("catalog_redirect_authorized",worker=owner,index=row["index"],source=source,
                             destination=hashlib.sha256(r["to"].encode()).hexdigest(),http_status=r["status"])
                    return True
                if r["from"] in p["seeds"]:
                    self.pending[owner] = (op,r["to"],"GET",0,p["response_bytes"],expiry(p["expires"]))
                    return True
        if method in ("cache","replay"):
            artifact = a["source" if method == "cache" else "artifact"]
            return any(r["url"] == artifact["requested_url"] == a.get("exact_url",r["url"])
                       and r["sha256"] == artifact["sha256"] and r["request_sha256"] == a["request_sha256"]
                       for r in p[method])
        return False


class Provider(getattr(authorization, "ReadFlowProvider", ReadAuthorizationProvider)):
    durable_read_checkpoint_v1 = True

    def __init__(self, path):
        self.path = Path(path)
        grant = json.loads((self.path/"host.deadline.json").read_text(encoding="utf-8"))
        require(set(grant)=={"until"} and number(grant["until"])
                and time.monotonic()<grant["until"], "invalid or expired channel deadline")
        self.deadline = grant["until"]
        self.read_cancel_event = threading.Event()
        self.seq = 0
        self.lock = threading.Lock()
        self.failed = False

    def rpc(self, action, **args):
        with self.lock:
            require(not self.failed, "host channel closed")
            self.failed = True
            self.seq += 1
            end = self.deadline
            require(time.monotonic() < end, "channel expired")
            publish(self.path/"request.json", dict(seq=self.seq, until=end, method=action, args=args), end)
            reply = self.path/"response.json"
            while time.monotonic() < end and self.path.is_dir():
                if reply.exists():
                    result = json.loads(mailbox_io(reply.read_bytes, end))
                    mailbox_io(reply.unlink, end)
                    require(result["seq"] == self.seq and time.monotonic() < end)
                    self.failed = False
                    return result["value"]
                time.sleep(.003)
            raise TimeoutError("host unavailable")

    def open_flow(self, **selection):
        return self.rpc("open_flow", **selection)

    def close_flow(self, **selection):
        return self.rpc("close_flow", **selection)

    def commit_read_checkpoint(self, **checkpoint):
        return self.rpc("read_checkpoint", **checkpoint) is True

    def bind_step(self, **identity):
        return self.rpc("bind_step", **identity)

    def reserve_dispatch(self, **args):
        return self.rpc("reserve", **args) or None

    def record_response_bytes(self, reservation, count):
        return self.rpc("record", token=reservation, count=count) is True

    def settle_dispatch(self, reservation, *, response_bytes, outcome, **evidence):
        if not self.rpc("settle", token=reservation, response_bytes=response_bytes, outcome=outcome, **evidence):
            self.failed = True
            raise ValueError("invalid settlement")

    def authorize_read(self, **args):
        rule = self.rpc("read", **args)
        return read_grant(rule, args["bank_id"], args["session_id"]) if rule else None

    def authorize_redirect(self, **args):
        return self.rpc("redirect", **args) is True

    def authorize_cache(self, **args):
        return self.rpc("cache", **args) is True

    def authorize_replay(self, **args):
        return self.rpc("replay", **args) is True


def verify_bank(plan, probe):
    import zipfile
    from email.parser import BytesParser
    module = plan["module"]
    require(re.fullmatch("[a-zA-Z_][a-zA-Z_0-9]*",module), "invalid bank module")
    wheel = Path(plan["bank_wheel"])
    require(wheel.is_absolute() and wheel.suffix == ".whl" and digest(wheel) == plan["bank_sha256"],
            "bank wheel mismatch")
    with zipfile.ZipFile(wheel) as z:
        meta, = [name for name in z.namelist() if name.endswith(".dist-info/METADATA")]
        data = BytesParser().parsebytes(z.read(meta))
        require(data["Name"] == plan["bank_distribution"] and data["Version"] == plan["bank_version"]
                and probe["bank_distributions"] == {data["Name"]:data["Version"]}, "bank distribution mismatch")
        installed = Path(probe["bank_origin"]).resolve()
        require(installed.name == "__init__.py" and installed.parent.name == module)
        files = {n:z.read(n) for n in z.namelist() if n.startswith(module+"/") and not n.endswith("/")}
        actual = {f.relative_to(installed.parent.parent).as_posix():f.read_bytes()
                  for f in installed.parent.rglob("*") if f.is_file() and "__pycache__" not in f.parts}
        require(files == actual and module+"/__main__.py" in files, "installed bank differs from wheel")
        probe.update(bank_wheel_sha256=digest(wheel), bank_files_verified=len(files),
                     launcher_sha256=digest(__file__), launcher_version=VERSION)


def entry(module):
    import importlib
    import inspect
    main = importlib.import_module(module+".__main__").main
    parameter = inspect.signature(main).parameters.get("authorization_provider")
    require(parameter and parameter.kind == inspect.Parameter.KEYWORD_ONLY, "incompatible bank entrypoint")
    return main


if __name__ == "__main__":
    import sys
    if sys.argv[1] == "probe":
        entry(sys.argv[2])
    else:
        _, module, folder, profile, expected = sys.argv
        require(digest(profile) == expected, "profile changed")
        sys.argv = [module,"--profile",profile]
        entry(module)(authorization_provider=Provider(folder))
