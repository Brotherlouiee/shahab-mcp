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


def context(*, bank_id, session_id, rule):
    return digest({
        "bank_id": bank_id,
        "session_id": session_id,
        "operation": rule["operation"],
        "contract": rule["contract"],
        "filters": rule["filters"],
        "rule": digest(rule),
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
         parent, expires, committed_pages, rebuild=None):
    check(rule.get("paging") and rule["paging"].get("version") == 2)
    check(type(committed_pages) is int and committed_pages > 0)
    payload = {
        "version": 1,
        "context": context(bank_id=bank_id, session_id=session_id, rule=rule),
        "bank_id": bank_id,
        "session_id": session_id,
        "run": run,
        "operation": rule["operation"],
        "contract": rule["contract"],
        "rule_sha256": digest(rule),
        "page": page,
        "seen_pages": list(seen_pages),
        "rows": rows,
        "sources": sources,
        "parent": parent,
        "expires": expires,
        "committed_pages": committed_pages,
    }
    if rebuild is not None:
        check(set(rebuild) == {"steps", "public_state_sha256"})
        rebuild_plan(rule, rebuild["steps"])
        payload["rebuild_v1"] = rebuild
    return {"payload": payload, "digest": digest(payload)}


def restore(grant, *, bank_id, session_id, run, rule, now):
    """Validate the fresh Host grant before any request can be dispatched."""
    fields = {"explicit", "approved", "run", "previous_run", "checkpoint"}
    check(type(grant) is dict and set(grant) in (fields, fields | {"previous_session", "session"},
          fields | {"previous_session", "session", "rebuild_steps"}))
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
    check(set(payload) in (payload_fields, payload_fields | {"rebuild_v1"}))
    check(payload["version"] == 1 and payload["run"] == grant["previous_run"]
          and payload["run"] != run)
    check(payload["bank_id"] == bank_id and payload["session_id"] == previous_session)
    check(payload["operation"] == rule["operation"] and payload["contract"] == rule["contract"])
    check(payload["rule_sha256"] == digest(rule)
          and payload["context"] == context(bank_id=bank_id, session_id=previous_session, rule=rule))
    check(type(payload["expires"]) in (int, float) and now < payload["expires"])
    check(type(payload["seen_pages"]) is list
          and type(payload["rows"]) is list and type(payload["sources"]) is list
          and type(payload["committed_pages"]) is int and payload["committed_pages"] > 0)
    check(re.fullmatch(r"[0-9a-f]{64}",payload["parent"]) is not None and type(rule.get("steps")) is list)
    if len(rule["steps"]) != 1:
        rebuilt = payload.get("rebuild_v1")
        check(type(rebuilt) is dict and set(rebuilt) == {"steps", "public_state_sha256"}
              and rebuilt["steps"] == rebuild_plan(rule, grant.get("rebuild_steps"))
              and isinstance(rebuilt["public_state_sha256"], str)
              and re.fullmatch(r"[0-9a-f]{64}", rebuilt["public_state_sha256"]) is not None)
    else:
        check("rebuild_v1" not in payload and "rebuild_steps" not in grant)
    check(payload["seen_pages"] and payload["page"]==payload["seen_pages"][-1])
    return payload
