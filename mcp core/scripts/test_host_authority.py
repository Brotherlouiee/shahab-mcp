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
from urllib.parse import urlsplit
from uuid import uuid4

from shahab_mcp_core import authorization
from shahab_mcp_core.authorization import ReadAuthorization, ReadAuthorizationProvider
from shahab_mcp_core.source import SourceClient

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


def expiry(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.tzinfo is not None and dt.timestamp() > time.time(), "expired grant")
    return dt.timestamp()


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
    require(p["mode"] in ("live", "offline") and p["bank_id"] == profile.bank_id)
    require(p["plan_sha256"] == digest(plan_path) and p["profile_sha256"] == digest(profile_path))
    require(p["core_sha256"] == plan["core_wheel"]["sha256"])
    require(p["launcher_sha256"] == digest(__file__), "launcher mismatch")
    require(p["units"] == "dispatch/decoded_bytes/seconds")
    require(number(plan["deadline_seconds"]) and number(p["seconds"]))
    require(number(plan.get("budgets",{}).get("deadline_seconds",plan["deadline_seconds"])))
    require(type(p.get("reads")) is list)
    require(set(p) - {"catalog_reads"} == set("version status approval_ref bank_id mode module mission_id run_id profile_sha256 launcher_sha256 units domains requests total_bytes response_bytes seconds expires seeds reads redirects cache replay plan_sha256 core_sha256 bank_sha256".split()), "policy fields")
    expiry(p["expires"])
    for k in ("requests", "total_bytes", "response_bytes"):
        require(type(p[k]) is int and p[k] > 0, k)
    require(profile.runtime.max_response_bytes <= p["response_bytes"] <= p["total_bytes"])
    require(type(p["domains"]) is list and p["domains"] and set(p["domains"]) <= set(profile.official_domains))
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
            p.get(k) for k in ("catalog_reads","redirects","cache","replay")))
    for r in p["reads"]:
        if p["version"] in (2, 3, 4):
            from shahab_mcp_core.read_flow import validate_rule
            require(("steps" in r) == (p["version"] in (3, 4)))
            require(("resources" in r) == (p["version"] == 4))
            validate_rule(r, p["domains"], profile.runtime.max_response_bytes)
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
    for r in p["redirects"]:
        require(set(r)=={"from","to","status"} and type(r["status"]) is int)
        url(r["from"])
        url(r["to"])
        require(r["from"] in p["seeds"] and r["status"] in (301,302,303,307,308))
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
    def __init__(self, policy, audit, seconds, *, loaded=None):
        require(type(policy["version"]) is int and policy["version"] in (1,2,3,4))
        self.loaded = loaded
        self.p = policy
        self.audit = audit
        self.end = time.monotonic() + min(seconds, policy["seconds"], expiry(policy["expires"]) - time.time())
        self.active, self.pending, self.sessions = {}, {}, {}
        self.flows = {}
        # Only successful parent reads by this Host/worker can support a fresh rule.
        self.catalog_parents = {}
        self.spent = set()
        self.requests = self.used = self.reserved = 0
        self.stopped = threading.Event()
        self.lock = threading.RLock()
        self.pins = {}
        self.workers = []
        self.failure = None
        self.ipc_state = None

    def log(self, event, **info):
        with self.audit.open("a", encoding="utf8") as f:
            print(json.dumps(dict(event=event, run=self.p["run_id"], timestamp=time.time(),
                                  remaining=self.p["requests"]-self.requests, consumed=self.used,
                                  outstanding=self.reserved, available=self.p["total_bytes"]-self.used-self.reserved,
                                  **info)), file=f)

    def remaining(self):
        return min(self.end-time.monotonic(), expiry(self.p["expires"])-time.time())

    def _c02(self, ref, op, verb, url, size, limit, timeout, body_hash):
        """One negative-only check inside the locked host reservation.

        The operator pins the backend public key in the reviewed policy.
        The private audit directory is shared only with the local backend.
        No worker selects a path, key, or network endpoint.
        """
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

            if not re.fullmatch(r"c02-v1:[0-9a-f]{64}", ref):
                return False
            key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(ref[7:]))
            until = time.monotonic() + min(1.0, self.remaining(), timeout)
            with tempfile.TemporaryDirectory(dir=self.audit.parent, prefix="c02-") as folder:
                root = Path(folder)
                challenge = dict(protocol="c02-v1", nonce=uuid4().hex,
                                 run=self.p["run_id"], mission=self.p["mission_id"],
                                 bank=self.p["bank_id"], index=self.requests+1,
                                 operation=op, method=verb, size=size, ceiling=limit, body_hash=body_hash,
                                 destination=hashlib.sha256(url.encode()).hexdigest())
                publish(root/"check.json", challenge, until)
                reply = root/"continue.sig"
                while not reply.exists():
                    if self.stopped.is_set() or time.monotonic() >= until:
                        return False
                    time.sleep(0.005)
                with reply.open("rb") as stream:
                    signature = stream.read(65)
                key.verify(signature, json.dumps(challenge, sort_keys=True, separators=(",", ":")).encode())
            return time.monotonic() < until and not self.stopped.is_set()
        except Exception:
            return False

    def channel(self):
        # EV04 file IPC, private mailbox per worker with strictly ordered RPCs.
        folder = tempfile.TemporaryDirectory(prefix="mcp-host-")
        path = Path(folder.name)
        thread = threading.Thread(target=self.serve, args=(path, uuid4().hex,), daemon=True)
        self.workers.append((thread, folder))
        thread.start()
        return path

    def close(self):
        self.stopped.set()
        for thread, folder in self.workers:
            thread.join()
            folder.cleanup()
        self.log("closed", failure=self.failure, unsettled=len(self.active))

    def serve(self, path, owner):
        seq = 0
        try:
            while not self.stopped.wait(.003):
                require(self.remaining() > 0, "deadline")
                request = path/"request.json"
                if not request.exists():
                    continue
                message = json.loads(mailbox_io(request.read_bytes, self.end))
                mailbox_io(request.unlink, message["until"])
                seq += 1
                require(message["seq"] == seq and time.monotonic() < message["until"])
                with self.lock:
                    require(not self.stopped.is_set())
                    require(all(digest(f) == pin for f,pin in self.pins.items()), "input changed")
                    require(self.remaining() > 0)
                    value = self.handle(owner, message["method"], message["args"])
                    self.log(message["method"] if value else "denied", action=message["method"],
                             worker=owner, sequence=seq)
                    publish(path/"response.json", dict(seq=seq, value=value), message["until"])
        except Exception as e:
            self.failure = type(e).__name__
            self.ipc_state = (seq, e.__traceback__.tb_lineno, getattr(e, "winerror", None),
                              round(self.remaining(), 3))
            self.stopped.set()
            self.log("ipc_error_or_expiry", reason=self.failure)

    def catalog_allowed(self, url, limit, timeout, *, owner=None):
        # Core reports a URL, not a tool ID. Verify its stored discovery witness
        # and the parent observation in the fresh, plan-bound run directory.
        if self.loaded is None:
            return False
        rule = next((r for r in self.p.get("catalog_reads", []) if r["url"] == url), None)
        if not rule or limit > rule["max_bytes"]:
            return False
        cfg = self.loaded.profile.runtime
        state = self.loaded.resolve_project_path(cfg.state_dir) / "public-catalog.json"
        raw = self.loaded.resolve_project_path(cfg.evidence_dir) / "raw"
        if rule.get("parent_evidence") == "same_session":
            return self.fresh_catalog_allowed(rule, state, raw, timeout, owner)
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

    def fresh_catalog_allowed(self, rule, state, raw, timeout, owner):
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
            for bucket in ("services", "documents"):
                for row in catalog[bucket].values():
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
                                         receipt_binding="GET_V1_ACCOUNTING_ONLY")
                                return True
        except (OSError, KeyError, TypeError, ValueError, AttributeError):
            return False
        return False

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
                    or state and state["phase"] in ("held","active")):
                return False
            for r in p["reads"]:
                if (r["contract"] == a["contract"] and r["operation"] == a["operation"]
                        and r["contract"] not in self.spent and expiry(r["expires"]) > time.time()
                        and json.dumps(r["filters"], sort_keys=True) == json.dumps(a["filters"], sort_keys=True)):
                    self.spent.add(r["contract"])
                    self.flows[owner] = dict(rule=r, index=0, parent=None, phase="ready",
                                             until=min(expiry(r["expires"]), time.time()+r.get("ttl", 300)), times={},outbound=0,raw=0,streams=0)
                    return dict(rule=r, run=p["run_id"])
            return False
        if method == "close_flow":
            if (not state or state["phase"] == "active"
                    or a != dict(session_id=self.sessions[owner], contract=state["rule"]["contract"])):
                return False
            del self.flows[owner]
            self.pending.pop(owner, None)
            return True
        if not state or state["until"] <= time.time():
            return False
        rule, i = state["rule"], state["index"]
        v3 = p["version"] in (3, 4)
        destination=None
        dynamic=False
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
            if expected is not None and (len(expected) != a["size"] or
                    hashlib.sha256(expected).hexdigest() != a["body_hash"]):
                return False
            protected = {k:hashlib.sha256(v.encode()).hexdigest() for k,v in extra.items()}
            if v3:
                if "provider" in step:
                    from shahab_mcp_core.authorization import provider_headers
                    for key in provider_headers(step["provider"]):
                        protected[key]=a["headers"].get(key)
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
            state.update(phase="held", grant=grant, identity=a["identity"], size=a["size"], body_hash=a["body_hash"])
            if dynamic:
                state["resolved_destination"]=destination
                state.setdefault("destinations",set()).add(destination)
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

    def handle(self, owner, method, a):
        with self.lock:
            return self._handle(owner, method, a)

    def _handle(self, owner, method, a):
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
                self.reserved -= row["left"]
                if v2:
                    state = self.flows[owner]
                    state["phase"] = "closed"
                    if self.p["version"]==4:
                        raw=a["raw_bytes"]
                        require(type(raw) is int and 0<=raw<=state["raw_limit"])
                        state["raw"]+=raw
                        self.log("wire_accounting",index=row["index"],encoded_response=raw,
                                 outbound=state["size"],streams=state["streams"])
                    if a["outcome"] == "response":
                        require(re.fullmatch("[0-9a-f]{64}", a["response_sha256"]))
                        if self.p["version"] in (3, 4):
                            from shahab_mcp_core.read_plan import at
                            state["times"][at(state["rule"], state["index"], state.get("resolved_destination"))["id"]] = time.time()
                            state.pop("resolved_destination",None)
                        elif not state["index"] and state["rule"]["csrf"]:
                            state["until"] = min(state["until"], time.time()+state["rule"]["csrf"]["ttl"])
                        state.update(phase="ready", parent=a["response_sha256"], index=state["index"]+1)
                        self.log("redacted_response", index=row["index"], sha256=a["response_sha256"],
                                 request_sha256=state["identity"], redacted=True, replay=False)
                if row.get("catalog_parent"):
                    key = (owner,row["catalog_parent"])
                    if a["outcome"] == "response":
                        self.catalog_parents[key] = dict(index=row["index"], count=n,
                                                         started=row["started"], ended=_catalog_observation_time())
                    else:
                        self.catalog_parents.pop(key, None)
                del self.active[token]
                self.log("settled", index=row["index"], count=n, outcome=a["outcome"])
            return True

        if a["bank_id"] != p["bank_id"]:
            return False
        op = a["operation"]
        if method == "reserve":
            require(set(a)==set("bank_id operation exact_url method request_bytes max_response_bytes deadline_seconds".split()))
            if p["mode"] != "live":
                return False
            url, verb, size = a["exact_url"], a["method"], a["request_bytes"]
            limit, timeout = a["max_response_bytes"], a["deadline_seconds"]
            if not (type(size) is int and type(limit) is int and 0 < limit <= p["response_bytes"]
                    and number(timeout) and timeout <= self.remaining()
                    and self.requests < p["requests"] and self.used+self.reserved+limit <= p["total_bytes"]):
                return False
            expected = None
            if v2 or not (op == SEED and verb == "GET" and size == 0 and (url in p["seeds"] or self.catalog_allowed(url, limit, timeout, owner=owner))):
                expected = self.pending.pop(owner, None)
                if not expected or expected[:4] != (op,url,verb,size) or limit > expected[4]:
                    return False
                if time.time() + (0 if v2 else timeout) > expected[5]:
                    return False
            self.pending.pop(owner, None)
            ref = p.get("approval_ref", "")
            if str(ref).strip().lower().startswith("c02"):
                if not v2 and (verb != "GET" or size != 0):
                    return False
                body_hash = self.flows[owner]["body_hash"] if v2 else hashlib.sha256(b"").hexdigest()
                if (not self._c02(ref, op, verb, url, size, limit, timeout, body_hash)
                        or timeout > self.remaining()
                        or (expected and time.time() + (0 if v2 else timeout) > expected[5])
                        or (not expected and url not in p["seeds"]
                            and not self.catalog_allowed(url, limit, timeout, owner=owner))):
                    self.log("c02_denied", index=self.requests+1)
                    return False
            token = uuid4().hex
            if v2:
                self.flows[owner]["phase"] = "active"
                if p["version"]==4:
                    state=self.flows[owner]
                    state["outbound"]+=size
                    state["streams"]+=1
            self.requests += 1
            self.reserved += limit
            self.active[token] = dict(owner=owner, index=self.requests, left=limit, limit=limit)
            if (not v2 and op == SEED and verb == "GET" and size == 0 and url in p["seeds"]
                    and any(r.get("parent_evidence") == "same_session" and r["parent"] == url
                            for r in p.get("catalog_reads", []))):
                self.catalog_parents.pop((owner,url), None)
                self.active[token].update(catalog_parent=url, started=_catalog_observation_time())
            self.log("reserved", index=self.requests, worker=owner, operation=op, method=verb,
                     destination=hashlib.sha256(url.encode()).hexdigest(), ceiling=limit)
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
        if op != SEED or a.get("method") != "GET":
            return False
        if method == "redirect":
            for r in p["redirects"]:
                if (r["from"],r["to"],r["status"]) == (a["current_url"],a["target_url"],a["status_code"]):
                    self.pending[owner] = (op,r["to"],"GET",0,p["response_bytes"],expiry(p["expires"]))
                    return True
        if method in ("cache","replay"):
            artifact = a["source" if method == "cache" else "artifact"]
            return any(r["url"] == artifact["requested_url"] == a.get("exact_url",r["url"])
                       and r["sha256"] == artifact["sha256"] and r["request_sha256"] == a["request_sha256"]
                       for r in p[method])
        return False


class Provider(getattr(authorization, "ReadFlowProvider", ReadAuthorizationProvider)):
    def __init__(self, path):
        self.path = Path(path)
        self.read_cancel_event = threading.Event()
        self.seq = 0
        self.lock = threading.Lock()
        self.failed = False

    def rpc(self, action, **args):
        with self.lock:
            require(not self.failed, "host channel closed")
            self.failed = True
            self.seq += 1
            end = time.monotonic()+3
            publish(self.path/"request.json", dict(seq=self.seq, until=end, method=action, args=args), end)
            reply = self.path/"response.json"
            while time.monotonic() < end:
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
