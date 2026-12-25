"""Host-owned, explicitly authorized continuation for versioned paging.

Checkpoint material is exchanged only over the trusted ReadFlowProvider seam;
it is never a client token or part of the public MCP contract.
"""
from hashlib import sha256
import json
import re

from .read_codec import _require as check


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return sha256(canonical(value).encode("utf-8")).hexdigest()


def semantic_rule_digest(rule):
    """The authorized rule's operation semantics, excluding only fresh expiry.

    Existing cumulative quota ceilings and R2 codec ceilings are also separated
    from semantics; the durable Host independently enforces monotone reductions.
    All other rule fields, limits, filters, state and steps remain exact.
    """
    identity={k:v for k,v in rule.items() if k!="expires"}
    # Only existing cumulative ceilings may decrease under a newly admitted
    # Host policy. All step/memory/shape/identity constraints remain exact.
    if "quota" in identity:identity["quota"]={k:"ceiling" for k in identity["quota"]}
    if "resource_policy_v1" in identity:
        identity["resource_policy_v1"]={k:v for k,v in identity["resource_policy_v1"].items()
                                      if k not in ("codec_input_bytes_total","codec_output_bytes_total")}
    return digest(identity)


def cumulative_ceilings(rule):
    value={}
    if "quota" in rule:value.update({"wire_"+k:v for k,v in rule["quota"].items()})
    if "resource_policy_v1" in rule:
        value.update({k:rule["resource_policy_v1"][k] for k in ("codec_input_bytes_total","codec_output_bytes_total")})
    return value


def context(*, bank_id, session_id, rule, rule_sha256=None):
    return digest({
        "bank_id": bank_id,
        "session_id": session_id,
        "operation": rule["operation"],
        "contract": rule["contract"],
        "filters": rule["filters"],
        "rule": digest(rule) if rule_sha256 is None else rule_sha256,
    })


def rebuild_plan(rule, approved):
    """Explicit Host-approved reconstruction of exact read-only prerequisites.

    This is an internal grant, never a public tool argument. Only proven shapes
    replace the historical single-step resume guard. Dynamic destinations,
    status transitions and sensitive opaque paging require their own evidence.
    """
    check(type(approved) is list and type(rule.get("steps")) is list
          and len(rule["steps"]) > 1 and approved == [s["id"] for s in rule["steps"][:-1]])
    check(rule.get("effect") == "public_read_only" and all(
        s["method"] in ("GET", "HEAD", "OPTIONS") and "on_status" not in s
        and "apq_fallback" not in s and "precondition" not in s
        for s in rule["steps"][:-1]))
    # A fresh secret may only be reacquired for an independently meaningful
    # position. Do not assume portability of an opaque cookie-bound cursor.
    sensitive = any(s.get("send") or s.get("set") or s.get("provider") or any(
        b.get("class", "SECRET") != "PUBLIC" for b in s.get("bindings", ())) for s in rule["steps"])
    if sensitive:
        check(rule["paging"]["kind"] in ("page", "offset", "keyset"))
    return approved


def public_state_commitment(rule, stored):
    # Only explicitly PUBLIC captured values enter this commitment. Never
    # retain or hash the value of a cookie, token or non-public binding.
    manifest = []
    for step in rule["steps"]:
        for binding in step.get("bindings", ()):
            if binding.get("class") != "PUBLIC":
                continue
            key = (step["id"], binding["to"], binding["name"])
            manifest.append([list(key), key in stored, stored[key][0] if key in stored else None])
    return digest(manifest)


def make(*, bank_id, session_id, run, rule, page, seen_pages, rows, sources,
         parent, expires, committed_pages, rebuild=None, delivery=None):
    check(rule.get("paging") and rule["paging"].get("version") == 2)
    check(type(committed_pages) is int and committed_pages >= 0)
    if committed_pages==0:
        check(delivery is not None and not rows and not sources and parent is None and rebuild is None
              and page==rule["paging"]["start"] and seen_pages==[page] and delivery.get("terminal") is False)
    payload = {
        "version": 1,
        "context": context(bank_id=bank_id, session_id=session_id, rule=rule),
        "bank_id": bank_id,
        "session_id": session_id,
        "run": run,
        "operation": rule["operation"],
        "contract": rule["contract"],
        "rule_sha256": digest(rule),
        "semantic_rule_sha256": semantic_rule_digest(rule),
        "cumulative_ceilings_v1": cumulative_ceilings(rule),
        "page": page,
        "seen_pages": list(seen_pages),
        "rows": rows,
        "sources": sources,
        "parent": parent,
        "expires": expires,
        "committed_pages": committed_pages,
    }
    if delivery is not None:
        check_delivery(delivery, rows)
        payload["delivery_v1"] = delivery
    from .read_paging import validate_get_checkpoint
    validate_get_checkpoint(rule,payload)
    if rebuild is not None:
        check(set(rebuild) == {"steps", "public_state_sha256"})
        rebuild_plan(rule, rebuild["steps"])
        payload["rebuild_v1"] = rebuild
    return {"payload": payload, "digest": digest(payload)}


def check_delivery(delivery, rows):
    """Record the possible delivery boundary, not a claim of delivery."""
    check(type(delivery) is dict and set(delivery) == {"acknowledged", "offered", "terminal"}
          and type(delivery["acknowledged"]) is int and type(delivery["offered"]) is int
          and 0 <= delivery["acknowledged"] <= delivery["offered"] <= len(rows)
          and type(delivery["terminal"]) is bool)


def restore(grant, *, bank_id, session_id, run, rule, now):
    """Validate the fresh Host grant before any request can be dispatched."""
    fields = {"explicit", "approved", "run", "previous_run", "checkpoint"}
    check(type(grant) is dict)
    grant_fields=set(grant)
    extras=grant_fields-fields
    check(fields <= grant_fields and (not extras or
          {"previous_session", "session"} <= extras <= {"previous_session", "session", "rebuild_steps", "delivered_through"}))
    previous_session = grant.get("previous_session", session_id)
    if "previous_session" in grant:
        # Only the trusted Host may supply this internal, freshly admitted
        # session link. Public MCP inputs cannot supply a resume grant.
        check(grant["session"] == session_id and isinstance(previous_session, str)
              and bool(previous_session) and previous_session != session_id)
    check(grant["explicit"] is True and grant["approved"] is True and grant["run"] == run)
    envelope = grant["checkpoint"]
    check(type(envelope) is dict and set(envelope) == {"payload", "digest"})
    payload = envelope["payload"]
    check(type(payload) is dict and envelope["digest"] == digest(payload))
    payload_fields = {"version", "context", "bank_id", "session_id", "run", "operation",
                      "contract", "rule_sha256", "page", "seen_pages", "rows", "sources",
                      "parent", "expires", "committed_pages"}
    # Legacy envelopes keep exact rule identity. The optional semantic field
    # belongs to the Host-owned payload, not the public resume arguments.
    check(payload_fields <= set(payload) <= payload_fields | {"rebuild_v1", "semantic_rule_sha256", "delivery_v1", "cumulative_ceilings_v1"})
    check(payload["version"] == 1 and payload["run"] == grant["previous_run"]
          and payload["run"] != run)
    check(payload["bank_id"] == bank_id and payload["session_id"] == previous_session)
    check(payload["operation"] == rule["operation"] and payload["contract"] == rule["contract"])
    previous_sha = payload["rule_sha256"]
    check(isinstance(previous_sha, str) and re.fullmatch(r"[0-9a-f]{64}", previous_sha))
    if "semantic_rule_sha256" in payload:
        check(payload["semantic_rule_sha256"] == semantic_rule_digest(rule))
        if "cumulative_ceilings_v1" in payload:
            saved=payload["cumulative_ceilings_v1"];fresh=cumulative_ceilings(rule)
            check(type(saved) is dict and set(saved)==set(fresh) and all(type(saved[k]) is int and 0<=fresh[k]<=saved[k] for k in fresh))
        else:
            # Older experimental envelopes lack proof for ceiling changes.
            check(previous_sha==digest(rule))
        # Only a newly admitted distinct session can use a changed expiry.
        check(previous_sha == digest(rule) or "previous_session" in grant)
    else:
        check(previous_sha == digest(rule))
    check(payload["context"] == context(bank_id=bank_id, session_id=previous_session,
                                        rule=rule, rule_sha256=previous_sha))
    check(type(payload["expires"]) in (int, float) and now < payload["expires"])
    check(type(payload["seen_pages"]) is list
          and type(payload["rows"]) is list and type(payload["sources"]) is list
          and type(payload["committed_pages"]) is int and payload["committed_pages"] >= 0)
    initial=payload["committed_pages"]==0
    check(type(rule.get("steps")) is list)
    if initial:
        check("delivery_v1" in payload and not payload["rows"] and not payload["sources"] and payload["parent"] is None
              and payload["page"]==rule["paging"]["start"] and payload["seen_pages"]==[payload["page"]]
              and "rebuild_v1" not in payload and payload["delivery_v1"].get("terminal") is False)
        if len(rule["steps"]) != 1:rebuild_plan(rule,grant.get("rebuild_steps"))
    elif len(rule["steps"]) != 1:
        rebuilt = payload.get("rebuild_v1")
        check(type(rebuilt) is dict and set(rebuilt) == {"steps", "public_state_sha256"}
              and rebuilt["steps"] == rebuild_plan(rule, grant.get("rebuild_steps"))
              and isinstance(rebuilt["public_state_sha256"], str)
              and re.fullmatch(r"[0-9a-f]{64}", rebuilt["public_state_sha256"]) is not None)
    else:
        check("rebuild_v1" not in payload and "rebuild_steps" not in grant)
    if not initial:check(isinstance(payload["parent"],str) and re.fullmatch(r"[0-9a-f]{64}",payload["parent"]))
    check(payload["seen_pages"] and payload["page"]==payload["seen_pages"][-1])
    from .read_paging import validate_get_checkpoint
    validate_get_checkpoint(rule,payload)
    if "delivery_v1" in payload:
        delivery=payload["delivery_v1"]
        check_delivery(delivery,payload["rows"])
        count=grant.get("delivered_through")
        # The trusted fresh Host must know what the consumer actually observed.
        # Ambiguous delivery must not be interpreted as acknowledged progress.
        check(type(count) is int and delivery["acknowledged"] <= count <= delivery["offered"])
    else:
        check("delivered_through" not in grant)
    return payload
