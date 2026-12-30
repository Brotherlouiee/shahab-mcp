"""Opt-in P16 candidate built on the existing concrete Host/Provider.

Caller (a trusted Host composition root, not the model/worker) must bind the
fresh actor, continuation and session. No product startup calls this class.
"""
from dataclasses import dataclass
import time

from p16_checkpoint_store import CheckpointDenied
from shahab_mcp_core.read_checkpoint import digest, restore, rebuild_plan, semantic_rule_digest, cumulative_ceilings
from test_host_authority import Host, expiry


@dataclass(frozen=True)
class ContinuationBinding:
    actor: str
    continuation: str
    session: str
    previous_session: str | None = None
    previous_run: str | None = None
    rebuild_steps: tuple[str, ...] = ()
    delivered_through: int | None = None
    recover_pending: bool = False

    def __post_init__(self):
        if not (self.actor and self.continuation and self.session):
            raise ValueError("missing trusted binding")
        if bool(self.previous_session) != bool(self.previous_run) or self.previous_session == self.session:
            raise ValueError("invalid fresh-session binding")
        if self.delivered_through is not None and (not self.previous_session or type(self.delivered_through) is not int or self.delivered_through<0):
            raise ValueError("invalid trusted delivery boundary")
        if type(self.recover_pending) is not bool or self.recover_pending and not self.previous_session:
            raise ValueError("invalid explicit pending recovery binding")


class DurableHost(Host):
    """Real Host authority path plus persistent, separate continuation lease.

    The normal Host remains responsible for authorization, dispatch budget,
    response settlement and resource gates. The inherited memory map is only a
    transient protocol view; every durable progress write is committed first.
    """
    def __init__(self, *args, checkpoint_store, binding: ContinuationBinding, **kwargs):
        super().__init__(*args, **kwargs)
        if not isinstance(binding, ContinuationBinding):
            raise ValueError("trusted binding required")
        self.checkpoint_store, self.binding = checkpoint_store, binding
        self._leases = {}
        self._prior = {}
        self._keys = {}
        self._native_prior = {}
        self._deferred_consumption = {}

    def _matched_rule(self, a):
        if a.get("session_id") != self.binding.session or a.get("bank_id") != self.p["bank_id"]:
            return None
        rows = [r for r in self.p["reads"] if r["contract"] == a.get("contract")
                and r["operation"] == a.get("operation") and r["filters"] == a.get("filters")
                and expiry(r["expires"]) > time.time() and r["contract"] not in self.spent]
        if len(rows) != 1:
            return None
        return rows[0]

    def _key(self, a, rule):
        return digest(dict(actor=self.binding.actor, continuation=self.binding.continuation,
                           bank=a["bank_id"], operation=a["operation"], contract=a["contract"],
                           filters=a["filters"], rule=semantic_rule_digest(rule)))

    @staticmethod
    def _memory_key(a):
        # Base Host uses sorted ASCII JSON for this private legacy map.
        import hashlib, json
        return (a["bank_id"], a["session_id"], a["operation"], a["contract"], hashlib.sha256(
            json.dumps(a["filters"], sort_keys=True, separators=(",", ":")).encode()).hexdigest())

    def _release(self, owner):
        lease = self._leases.pop(owner, None)
        if lease is not None:
            lease.close()
        self._prior.pop(owner, None)
        self._native_prior.pop(owner,None)
        self._deferred_consumption.pop(owner,None)
        key = self._keys.pop(owner, None)
        if key is not None:
            self.read_checkpoints.pop(key, None)
            self.resume_intents.discard(key)

    def serve(self, path, owner):
        try:
            super().serve(path, owner)
        finally:
            with self.lock:
                self._release(owner)

    def _flow(self, owner, method, a):
        if method == "open_flow":
            if owner in self._leases or self.remaining() <= 0 or self.stopped.is_set():
                return False
            rule = self._matched_rule(a)
            if rule is None:
                return False
            key = self._memory_key(a)
            try:
                approved_rebuild = list(self.binding.rebuild_steps)
                if approved_rebuild:
                    rebuild_plan(rule,approved_rebuild)
                lease = self.checkpoint_store.acquire(self._key(a, rule))
                self._leases[owner] = lease
                self._keys[owner] = key
                pending_allowed=(self.binding.recover_pending and rule.get("effect")=="public_read_only"
                    and bool(rule.get("evidence")) and (rule.get("paging") or {}).get("version")==2
                    and "resource_policy_v1" not in rule
                    and (len(rule["steps"])==1 or bool(approved_rebuild)))
                record = lease.read_record(allow_pending=pending_allowed)
                bound_resume = self.binding.previous_session is not None
                if (record is not None) != bound_resume:
                    raise CheckpointDenied("fresh_resume_required")
                # Persist the existing Host wire quota as well as dispatch/decoded
                # counters. A new technical generation is not a new budget.
                quota=rule.get("quota",dict(outbound=100_000_000,raw=100_000_000,streams=4096))
                prior = dict(requests=0, bytes=0, request_limit=self.p["requests"], byte_limit=self.p["total_bytes"],
                             outbound=0, raw=0, streams=0, **{k+"_limit":quota[k] for k in ("outbound","raw","streams")})
                resource_policy=rule.get("resource_policy_v1") if (rule.get("paging") or {}).get("version")==2 else None
                if resource_policy is not None:
                    from shahab_mcp_core.read_resources import resource_policy_digest
                    spec=resource_policy["runtime_memory"]
                    native=dict(policy_sha256=resource_policy_digest(resource_policy),backend=spec["backend"],codec_input=0,codec_output=0,
                        codec_input_limit=resource_policy["codec_input_bytes_total"],codec_output_limit=resource_policy["codec_output_bytes_total"],
                        managed_peak=0,managed_limit=resource_policy["managed_live_bytes"],native_peak=0,
                        native_limit=spec.get("job_commit_bytes",spec.get("memory_max_bytes")),generations=0,complete=True)
                    if record is not None:
                        saved_native=record.get("native_accounting")
                        if not isinstance(saved_native,dict) or not saved_native.get("complete") or any(saved_native[k]!=native[k] for k in ("backend","managed_limit","native_limit")):
                            raise CheckpointDenied("native_accounting_unresolved")
                        if any(not saved_native[k]<=native[k+"_limit"]<=saved_native[k+"_limit"] for k in ("codec_input","codec_output")):
                            raise CheckpointDenied("native_budget_changed")
                        native=dict(saved_native,policy_sha256=native["policy_sha256"],codec_input_limit=native["codec_input_limit"],codec_output_limit=native["codec_output_limit"])
                    self._native_prior[owner]=native
                if record is not None:
                    envelope=record["envelope"]
                    if record["pending"]:
                        if not pending_allowed:raise CheckpointDenied("pending_recovery_denied")
                        saved=record["pending_accounting"]["charges"]
                        self.log("p16_pending_recovery",kind=record["pending_accounting"]["kind"],
                                 requests=saved["requests"],bytes=saved["bytes"],raw=saved["raw"])
                    else:saved=record["accounting"]
                    if type(saved) is not dict or set(saved)!=set(prior) or any(type(v) is not int or v<0 for v in saved.values()):
                        raise CheckpointDenied("accounting_missing")
                    prior=saved
                    if any(not prior[k]<=quota[k]<=prior[k+"_limit"] for k in ("outbound","raw","streams")):
                        raise CheckpointDenied("wire_budget_changed")
                    grant = dict(explicit=True, approved=True, run=self.p["run_id"],
                        previous_run=self.binding.previous_run, previous_session=self.binding.previous_session,
                        session=self.binding.session, checkpoint=envelope)
                    if approved_rebuild:
                        grant["rebuild_steps"] = approved_rebuild
                    if self.binding.delivered_through is not None:
                        grant["delivered_through"] = self.binding.delivered_through
                    payload=restore(grant, bank_id=a["bank_id"], session_id=a["session_id"], run=self.p["run_id"],
                            rule=rule, now=time.time())
                    delivery=payload.get("delivery_v1",{})
                    acknowledged=grant.get("delivered_through",len(payload["rows"]))
                    # Reject a wholly exhausted network continuation before
                    # rebinding its generation, so a denied attempt cannot
                    # supersede another independently valid fresh admission.
                    if (not delivery.get("terminal") and acknowledged==len(payload["rows"])
                            and prior["requests"]>=min(prior["request_limit"],self.p["requests"])):
                        raise CheckpointDenied("request_budget_exhausted")
                    self.read_checkpoints[key] = envelope
                    self.resume_intents.add(key)
                self._prior[owner] = prior
                result = super()._flow(owner, method, a)
                if not result:
                    self._release(owner)
                    return False
                result["read_delivery_v1"] = True
                if owner in self._native_prior:
                    native=self._native_prior[owner]
                    result["read_resource_carry_v1"]={k:native[k] for k in ("policy_sha256","codec_input","codec_output")}
                if bound_resume:
                    if self.binding.delivered_through is not None:
                        result["read_resume_v1"]["delivered_through"] = self.binding.delivered_through
                    result["read_resume_v1"].update(previous_session=self.binding.previous_session,
                                                    session=self.binding.session)
                    if approved_rebuild:
                        result["read_resume_v1"]["rebuild_steps"] = approved_rebuild
                if approved_rebuild:
                    result["read_rebuild_v1"] = approved_rebuild
                return result
            except (CheckpointDenied, ValueError, KeyError, TypeError):
                self._release(owner)
                return False
        if method == "read_checkpoint":
            lease = self._leases.get(owner)
            if lease is None or self.remaining() <= 0 or self.stopped.is_set():
                return False
            state = self.flows.get(owner)
            envelope = a.get("checkpoint")
            if (not state or self.active or self.reserved or
                (envelope is not None and envelope.get("payload", {}).get("parent") != state.get("parent"))):
                return False
            if envelope is None:
                current=self.read_checkpoints.get(self._keys.get(owner),{}).get("payload",{})
                delivery=current.get("delivery_v1",{})
                # A terminal checkpoint is not a delivered result. Consume only
                # after the trusted fresh binding independently acknowledges all rows.
                if (delivery.get("terminal") is not True or self.binding.delivered_through is None
                        or self.binding.delivered_through!=len(current.get("rows",[]))):return False
                if owner in self._native_prior:
                    # No data or codec work remains. Keep the terminal record
                    # until the existing native gate/reconciler verifies the
                    # actual zero-dispatch close receipt; only then consume.
                    if self.requests or state.get("resource_dispatches") or a["consumed_digest"]!=self.read_checkpoints[self._keys[owner]]["digest"]:return False
                    if a.get("session_id")!=self.binding.session or a.get("run")!=self.p["run_id"] or a.get("contract")!=state["rule"]["contract"] or set(a)!={"session_id","run","contract","consumed_digest","checkpoint"}:return False
                    state["p16_verified_local_delivery"]=True
                    self._deferred_consumption[owner]=a["consumed_digest"]
                    return True
            if envelope is not None:
                payload=envelope.get("payload", {})
                if (payload.get("semantic_rule_sha256") != semantic_rule_digest(state["rule"])
                        or payload.get("cumulative_ceilings_v1") != cumulative_ceilings(state["rule"])):
                    return False
                from shahab_mcp_core.read_checkpoint import check_delivery
                try:
                    check_delivery(payload.get("delivery_v1"),payload["rows"])
                    if payload["delivery_v1"]["acknowledged"] != (self.binding.delivered_through or 0):return False
                except (ValueError,TypeError,KeyError):return False
                if owner in self._native_prior and not self.requests and self.binding.previous_session:
                    last=self.read_checkpoints.get(self._keys.get(owner),{}).get("payload",{})
                    d=payload["delivery_v1"]
                    if last.get("rows")==payload["rows"] and last.get("parent")==payload["parent"] and d["offered"]>d["acknowledged"]:
                        state["p16_verified_local_delivery"]=True
                rebuild = envelope.get("payload", {}).get("rebuild_v1")
                if self.binding.rebuild_steps:
                    if payload.get("committed_pages")==0:
                        if rebuild is not None:return False
                    elif not isinstance(rebuild,dict) or rebuild.get("steps") != list(self.binding.rebuild_steps):
                        return False
                elif rebuild is not None:
                    return False
            # Reuse the complete existing IPC/context/provenance checks first.
            if not super()._flow(owner, method, a):
                return False
            accounting=self._accounting(owner,state)
            try:
                native=self._native_prior.get(owner)
                lease.commit(a["consumed_digest"], envelope, accounting=accounting,
                             native_accounting=None if native is None else dict(native,complete=False))
            except CheckpointDenied:
                self.failure = self.failure or "checkpoint_commit_denied"
                self.stopped.set()
                return False
            return True
        if method == "reserve":
            lease = self._leases.get(owner)
            prior = self._prior.get(owner)
            if lease is None or prior is None:
                return False
            limit = a.get("max_response_bytes")
            if (type(limit) is not int or limit <= 0
                    or prior["requests"] + self.requests >= min(prior["request_limit"],self.p["requests"])
                    or prior["bytes"] + self.used + self.reserved + limit > min(prior["byte_limit"],self.p["total_bytes"])):
                return False
            state=self.flows.get(owner)
            if self.p["version"]==4:
                if not state or state["phase"]!="held":return False
                from shahab_mcp_core.read_plan import at,count
                rule=state["rule"]
                if state["index"]>=count(rule):return False
                step=at(rule,state["index"],state.get("resolved_destination"))
                quota=rule.get("quota",dict(outbound=100_000_000,raw=100_000_000,streams=4096))
                charge=dict(outbound=state["size"],raw=step.get("wire",{}).get("raw_limit",rule["max_bytes"]),streams=1)
                if any(prior[k]+state[k]+charge[k]>min(prior[k+"_limit"],quota[k]) for k in charge):return False
        result = super()._flow(owner, method, a)
        if method == "close_flow" and result:
            native=self._native_prior.get(owner)
            if native is not None:
                # The inherited Host already reconciled stage/dispatch counts
                # and the actual native controller accepted this exact receipt.
                receipt=a.get("resource_receipt_v1",{})
                evidence=self.resource_runtime.last_flow_evidence
                peak=evidence.get("historical_peak_bytes",evidence.get("peak_bytes"))
                current=self.read_checkpoints.get(self._keys.get(owner))
                try:
                    if current is None:raise CheckpointDenied("native_checkpoint_missing")
                    totals=dict(native,codec_input=native["codec_input"]+receipt["codec_input_bytes_total"],
                                codec_output=native["codec_output"]+receipt["codec_output_bytes_total"],
                                managed_peak=max(native["managed_peak"],receipt["managed_peak_bytes"]),
                                native_peak=max(native["native_peak"],peak) if native["native_peak"] is not None and peak is not None else None,
                                generations=native["generations"]+1,complete=True)
                    if owner in self._deferred_consumption:
                        if receipt["codec_input_bytes_total"] or receipt["codec_output_bytes_total"] or self.requests:raise CheckpointDenied("native_local_ack_not_empty")
                        self._leases[owner].commit(self._deferred_consumption[owner],None)
                    else:self._leases[owner].settle_native(current["digest"],totals)
                    self.log("p16_native_cumulative_settled",generations=totals["generations"],codec_input=totals["codec_input"],codec_output=totals["codec_output"],managed_peak=totals["managed_peak"],native_peak=totals["native_peak"])
                except (CheckpointDenied,KeyError,TypeError,ValueError):
                    self.failure=self.failure or "native_checkpoint_settlement_denied";self.stopped.set();return False
            self._release(owner)
        return result

    def _accounting(self,owner,state,*,reserved=False):
        prior=self._prior[owner]
        accounting=dict(requests=prior["requests"]+self.requests,bytes=prior["bytes"]+self.used+(self.reserved if reserved else 0),
                        request_limit=min(prior["request_limit"],self.p["requests"]),byte_limit=min(prior["byte_limit"],self.p["total_bytes"]))
        quota=state["rule"].get("quota",dict(outbound=100_000_000,raw=100_000_000,streams=4096))
        for k in ("outbound","raw","streams"):
            accounting[k]=prior[k]+state[k]+(state["raw_limit"] if reserved and k=="raw" and self.p["version"]==4 else 0)
            accounting[k+"_limit"]=min(prior[k+"_limit"],quota[k])
        return accounting

    def _handle(self, owner, method, a, *, catalog_context=None, selected_context=None):
        # Match the inherited Host contract after R2/R3 integration; the
        # existing versioned authority validator still owns scope decisions.
        result = super()._handle(owner, method, a, catalog_context=catalog_context,
                                 selected_context=selected_context)
        if method in ("reserve","settle") and result:
            # Persist an uncertainty ceiling before publishing a reservation.
            # After independently validated settlement, refine to observed cost
            # without clearing the fence; only an atomic page commit clears it.
            key=self._keys.get(owner);current=self.read_checkpoints.get(key)
            if current is not None:
                try:
                    state=self.flows[owner]
                    self._leases[owner].fence_dispatch(current["digest"],accounting=self._accounting(owner,state,reserved=method=="reserve"),settled=method=="settle")
                except CheckpointDenied:
                    self.failure=self.failure or "checkpoint_fence_denied"
                    self.stopped.set()
                    return False
        return result
