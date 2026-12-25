"""Opt-in public dynamic query destination policy.

The Host validates the frozen policy independently of the worker's decision.
Parent commitment binds a trusted worker observation, NOT independent proof
of the selected value's presence in the response.
"""
import re
from urllib.parse import urlsplit, parse_qsl, urlencode
from .read_codec import _require as check

def enabled(rule):
    paging=rule.get("paging")
    return bool(paging and paging.get("kind")=="next_url" and "dynamic" in paging)

def pending(rule,index):
    return enabled(rule) and index>=len(rule["steps"])

def validate(rule,step,domains):
    from .read_flow import endpoint
    p=rule["paging"]
    spec=p["dynamic"]
    check("resources" in rule and set(p)=={"kind","dynamic","source","key"}
          and p["key"] in rule["result"]["fields"].values())
    check(type(spec) is dict and set(spec)=={"version","provenance","query_bytes","fields","evidence"}
          and type(spec["version"]) is int and spec["version"]==1
          and spec["provenance"]=="trusted-worker"
          and type(spec["query_bytes"]) is int and 0<spec["query_bytes"]<=rule["max_request_bytes"]
          and type(spec["evidence"]) is str and bool(spec["evidence"].strip()))
    # Initial opt-in profile: same POST, same body contract and endpoint.
    # No redirect, provider-signed dynamic URL, or query-bound headers.
    check(step["method"]=="POST" and not any(b["to"]=="query" for b in step["bindings"])
          and not step.keys() & {"on_status","provider","public_headers","precondition","apq_fallback"})
    fields=spec["fields"]
    check(type(fields) is dict and bool(fields))
    for name,field in fields.items():
        check(type(name) is str and re.fullmatch(r"[A-Za-z0-9_.~-]+",name)
              and type(field) is dict and type(field.get("required")) is bool)
        kind=field.get("kind")
        if kind=="integer":
            check(set(field)=={"kind","required","minimum","maximum"}
                  and type(field["minimum"]) is int and type(field["maximum"]) is int
                  and field["minimum"]<=field["maximum"])
        elif kind=="enum":
            check(set(field)=={"kind","required","values"}
                  and type(field["values"]) is list and bool(field["values"])
                  and all(type(v) is str and all(ch.isprintable() for ch in v) and "%" not in v
                          and "\\" not in v for v in field["values"])
                  and len(set(field["values"]))==len(field["values"]))
        else:
            # Opaque values use the existing aggregate query_bytes bound and
            # still pass canonical URL validation plus Host authorization.
            check(kind=="opaque" and set(field)=={"kind","required"})
    endpoint(step["url"],domains)
    check(resolve(rule,step["url"])==step["url"])

def resolve(rule,candidate):
    """Only exact origin/path and canonical public form-query encoding.

    This deliberately supports finite enums and bounded integers, not free
    opaque cursor strings (which could carry credentials).
    """
    base=rule["steps"][-1]["url"]
    spec=rule["paging"]["dynamic"]
    check(type(candidate) is str and candidate.isascii() and candidate.isprintable()
          and "#" not in candidate and "\\" not in candidate
          and len(candidate)<=len(base.split("?",1)[0])+1+spec["query_bytes"])
    root=base.split("?",1)[0]
    if candidate.startswith("?"):
        candidate=root+candidate
    elif candidate.startswith("/") and not candidate.startswith("//"):
        b=urlsplit(base)
        candidate=b.scheme+"://"+b.netloc+candidate
    target=urlsplit(candidate)
    original=urlsplit(base)
    check((target.scheme,target.netloc,target.path)==(original.scheme,original.netloc,original.path)
          and candidate.startswith(root+"?") and len(target.query.encode("ascii"))<=spec["query_bytes"]
          and not re.search(r"%(?![0-9A-Fa-f]{2})",target.query))
    pairs=parse_qsl(target.query,keep_blank_values=True,strict_parsing=True,errors="strict")
    check(bool(pairs) and urlencode(pairs)==target.query)
    seen=set()
    for name,value in pairs:
        field=spec["fields"].get(name)
        check(field is not None and name not in seen)
        seen.add(name)
        if field["kind"]=="integer":
            check(re.fullmatch(r"0|-?[1-9][0-9]*",value,re.ASCII))
            check(field["minimum"]<=int(value)<=field["maximum"])
        elif field["kind"]=="enum":
            check(value in field["values"])
        else:
            check(field["kind"]=="opaque" and all(ch.isprintable() for ch in value)
                  and "\\" not in value)
    check(all(not field["required"] or name in seen for name,field in spec["fields"].items()))
    # Prevent encoded path normalization or URL-library rewriting.
    from .read_plan import wire_url
    check(wire_url(candidate)==candidate)
    return candidate
