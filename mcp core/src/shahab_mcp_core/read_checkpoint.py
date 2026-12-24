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


def make(*, bank_id, session_id, run, rule, page, seen_pages, rows, sources,
         parent, expires, committed_pages):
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
    return {"payload": payload, "digest": digest(payload)}


def restore(grant, *, bank_id, session_id, run, rule, now):
    """Validate the fresh Host grant before any request can be dispatched."""
    fields = {"explicit", "approved", "run", "previous_run", "checkpoint"}
    check(type(grant) is dict and set(grant) in (fields, fields | {"previous_session", "session"}))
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
    check(set(payload) == {"version", "context", "bank_id", "session_id", "run", "operation",
                           "contract", "rule_sha256", "page", "seen_pages", "rows", "sources",
                           "parent", "expires", "committed_pages"})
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
    check(re.fullmatch(r"[0-9a-f]{64}",payload["parent"]) is not None
          and type(rule.get("steps")) is list and len(rule["steps"])==1)
    check(payload["seen_pages"] and payload["page"]==payload["seen_pages"][-1])
    return payload
