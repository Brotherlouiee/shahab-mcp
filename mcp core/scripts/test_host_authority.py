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
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from shahab_mcp_core import authorization
from shahab_mcp_core.authorization import ReadAuthorization, ReadAuthorizationProvider
from shahab_mcp_core.source import SourceClient

SELECTED = "read_selected_destination"
SEED = "read_source"
VERSION = 1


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
        require(set(r) == {"operation","method","url","parent","parent_sha256","ref","expires","max_bytes"})
        require(r["operation"] == SEED and r["method"] == "GET" and r["ref"].strip())
        url(r["url"])
        require(r["url"] not in seeds and r["url"] not in targets and r["parent"] in p["seeds"])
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
        self.log("closed", failure=self.failure, unsettled=len(self.active))

    def serve(self, path, owner):
        seq = 0
        try:
            while not self.stopped.wait(.003):
                require(self.remaining() > 0, "deadline")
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
            self.failure = type(e).__name__
            self.ipc_state = (seq, e.__traceback__.tb_lineno, getattr(e, "winerror", None),
                              round(self.remaining(), 3))
            self.stopped.set()
            self.log("ipc_error_or_expiry", reason=self.failure)

    def catalog_allowed(self, url, limit, timeout):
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
                    self.flows[owner] = dict(rule=r, index=0, parent=None, phase="ready",
                                             until=min(expiry(r["expires"]), time.time()+r.get("ttl", 300)), times={},outbound=0,raw=0,streams=0)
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
            if v2 or not (op == SEED and verb == "GET" and size == 0 and (url in p["seeds"] or self.catalog_allowed(url, limit, timeout))):
                expected = self.pending.pop(owner, None)
                if not expected or expected[:4] != (op,url,verb,size) or limit > expected[4]:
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
            self.reserved += limit
            self.active[token] = dict(owner=owner, index=self.requests, left=limit, limit=limit)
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
