"""Versioned paging policy. State is scoped to one authorized flow."""
from datetime import datetime
from decimal import Decimal
import re
from .read_codec import _require as check

def typed(value, kind):
    if kind=="integer":
        check(type(value) is int)
        return value
    if kind=="string":
        check(type(value) is str)
        return value
    check(kind=="timestamp" and type(value) is str)
    # RFC3339-style offset datetime, exact fractional order (no float or
    # truncation to microseconds). Leap seconds require a separate profile.
    match=re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d+))?(Z|[+-]\d\d:\d\d)",value,re.ASCII)
    check(match is not None)
    base,fraction,zone=match.groups()
    if zone!="Z":
        check(int(zone[1:3])<=23 and int(zone[4:6])<=59)
    stamp=datetime.fromisoformat(base+("+00:00" if zone=="Z" else zone))
    delta=stamp-datetime.fromisoformat("1970-01-01T00:00:00+00:00")
    # Tuple avoids Decimal context rounding even for a long fraction.
    return (delta.days*86400+delta.seconds,Decimal("0."+fraction) if fraction else Decimal(0))

def key_value(paging, value):
    kinds=paging["key_types"]
    values=value if type(paging["key"]) is list else [value]
    check(type(values) is list and len(values)==len(kinds))
    return tuple(typed(v,k) for v,k in zip(values,kinds))

def row_key(paging,row):
    keys=paging["key"]
    return [row[k] for k in keys] if type(keys) is list else row[keys]


def get_page_enabled(rule):
    """Opt-in versioned page-count contract on an actual final GET URL."""
    paging=rule.get("paging") or {}
    return (paging.get("version")==2 and paging.get("kind")=="page"
            and (paging.get("source") or {}).get("kind")=="page_count"
            and rule["steps"][-1]["method"]=="GET")


def _page_query(rule):
    from urllib.parse import urlsplit, parse_qsl
    step=rule["steps"][-1]
    paging=rule["paging"]; field=paging["field"]
    check(isinstance(field,str) and re.fullmatch(r"[A-Za-z0-9_.~-]+",field))
    url=step["url"]; parsed=urlsplit(url)
    check(not parsed.fragment and bool(parsed.query))
    raw=parsed.query.split("&")
    pairs=parse_qsl(parsed.query,keep_blank_values=True,strict_parsing=True,errors="strict")
    check(len(raw)==len(pairs))
    indexes=[i for i,(name,_) in enumerate(pairs) if name==field]
    check(len(indexes)==1)
    i=indexes[0]
    check(raw[i]==field+"="+str(paging["start"]))
    return url.split("?",1)[0],raw,pairs,i


def get_page_url(rule,page):
    """Only the pinned numerical page parameter varies; preserve all other bytes."""
    check(get_page_enabled(rule))
    start=rule["paging"]["start"]
    # pages is a per-generation cap; the existing Host owns the cumulative
    # request budget. A fresh approved continuation can extend the position.
    check(type(page) is int and start<=page)
    base,raw,_,i=_page_query(rule)
    raw[i]=rule["paging"]["field"]+"="+str(page)
    return base+"?"+"&".join(raw)


def validate_get_destination(rule,destination):
    from urllib.parse import urlsplit,parse_qsl
    check(type(destination) is str)
    field=rule["paging"]["field"]
    values=[v for k,v in parse_qsl(urlsplit(destination).query,keep_blank_values=True,strict_parsing=True,errors="strict") if k==field]
    check(len(values)==1 and re.fullmatch(r"[1-9][0-9]*",values[0],re.ASCII))
    check(destination==get_page_url(rule,int(values[0])))
    return destination


def _validate_get_page(rule,step,paging):
    check(get_page_enabled(rule) and step["codec"] is None
          and step["accept"]=="application/json"
          and not step.keys() & {"on_status","provider","precondition","apq_fallback"})
    source=paging["source"]
    check(set(source)=={"kind","current_path","total_path"})
    for key in ("current_path","total_path"):
        path=source[key]
        check(type(path) is list and bool(path) and len(path)<=12 and all(
            isinstance(k,str) and 0<len(k)<=256 or type(k) is int and 0<=k<1024 for k in path))
    check(source["current_path"]!=source["total_path"])
    _,_,pairs,_=_page_query(rule)
    mapping=step["mapping"]
    check(len(mapping)==len(set(mapping.values())) and paging["field"] not in mapping.values())
    for key,name in mapping.items():
        value=rule["filters"][key]
        check(type(value) in (str,int,bool))
        expected=str(value).lower() if type(value) is bool else str(value)
        check([v for k,v in pairs if k==name]==[expected])
    # URL is frozen by the Host rule, not assembled from untrusted response data.
    from .read_plan import wire_url
    check(wire_url(step["url"])==step["url"])


def page_count_next(source,doc,page,items):
    from .read_result import locate
    current=locate(doc,source["current_path"])
    total=locate(doc,source["total_path"])
    check(type(current) is int and type(total) is int and current==page and total>=0)
    if total==0:
        check(not items and page==1)
        return None
    check(current<=total)
    return current+1 if current<total else None


def validate_get_checkpoint(rule,payload):
    """A continuation position cannot skip or replay a committed GET page."""
    if not get_page_enabled(rule):
        return
    start=rule["paging"]["start"]
    n=payload["committed_pages"]
    terminal=(payload.get("delivery_v1") or {}).get("terminal") is True
    check(type(n) is int and n>=0 and (not terminal or n>0))
    expected=start+n-int(terminal)
    seen=payload["seen_pages"]
    check(type(payload["page"]) is int and payload["page"]==expected
          and type(seen) is list and len(seen)==expected-start+1
          and all(type(value) is int and value==start+i for i,value in enumerate(seen)))


def validate(paging,rule,result,step):
    get_query=get_page_enabled(rule)
    check("resources" in rule and paging["version"]==2
          and (get_query or (step.get("codec") or {}).get("kind")=="payload"))
    kind=paging["kind"]
    check(kind in ("keyset","offset","page","cursor"))
    required={"version","kind","field","source","start","identity","duplicates"}
    if kind=="keyset":
        required|={"key","key_types","order"}
    if kind=="offset":
        required.add("stride")
    # Some real cursor APIs return a fresh token even on their terminal empty
    # page. Only an explicit, reviewed source contract may interpret it as
    # terminal; legacy cursor and offset semantics remain unchanged.
    if "terminal" in paging:
        terminal=paging["terminal"]
        check(kind=="cursor" and type(terminal) is dict
              and set(terminal)=={"kind","total_path"}
              and terminal["kind"]=="empty_result_total"
              and paging["source"]["kind"]=="json"
              and step["accept"]=="application/json"
              and result["empty"] is True and result.get("cardinality")!="one"
              and paging["duplicates"]=="reject" and not rule.get("internal_filters"))
        from .read_plan import validate_source
        validate_source({"kind":"json","path":terminal["total_path"]},step)
        required.add("terminal")
    check(set(paging)==required)
    fields=set(result["fields"].values())
    identity=paging["identity"]
    check(type(identity) is list and bool(identity) and all(type(k) is str for k in identity)
          and len(set(identity))==len(identity) and set(identity)<=fields
          and paging["duplicates"] in ("reject","identical","first","last"))
    if kind=="keyset":
        keys=paging["key"] if type(paging["key"]) is list else [paging["key"]]
        check(bool(keys) and all(type(k) is str for k in keys) and len(set(keys))==len(keys)
              and set(keys)<=fields and type(paging["key_types"]) is list
              and len(paging["key_types"])==len(keys)
              and all(t in ("integer","string","timestamp") for t in paging["key_types"])
              and paging["order"] in ("asc","desc"))
        key_value(paging,paging["start"])
    elif kind in ("page","offset"):
        check(type(paging["start"]) is int and paging["start"]>=(1 if kind=="page" else 0))
        if kind=="offset":
            check(type(paging["stride"]) is int and paging["stride"]>0)
    else:
        check(paging["start"] is None or type(paging["start"]) is str and bool(paging["start"]))
    if get_query:
        _validate_get_page(rule,step,paging)
        return
    schema=step["codec"]["schema"]
    from .read_fields import schema_validator
    check(schema_validator(schema).evolve(schema=schema["properties"][paging["field"]]).is_valid(paging["start"])
          or kind=="cursor" and paging["start"] is None and paging["field"] not in schema.get("required",[]))

def identity_key(paging,row):
    values=[row[k] for k in paging["identity"]]
    check(all(type(v) in (str,int,bool,type(None)) for v in values))
    return tuple((type(v),v) for v in values)

def merge(paging,rows,known,items):
    """Stable identity order with explicit duplicate/conflict semantics."""
    for row in items:
        key=identity_key(paging,row)
        if key not in known:
            known[key]=len(rows)
            rows.append(row)
            continue
        mode=paging["duplicates"]
        check(mode!="reject")
        if mode=="identical":
            # Python equality conflates bool/int, so preserve typed equality.
            before=rows[known[key]]
            check(before.keys()==row.keys() and all(type(before[k]) is type(v) and before[k]==v for k,v in row.items()))
        elif mode=="last":
            rows[known[key]]=row

def continuation(paging,page,items,value):
    """Check progression before any subsequent dispatch."""
    kind=paging["kind"]
    if kind=="keyset":
        prior=key_value(paging,page)
        for row in items:
            current=key_value(paging,row_key(paging,row))
            check(current>prior if paging["order"]=="asc" else current<prior)
            prior=current
        if value is not None:
            check(bool(items) and key_value(paging,value)==prior)
    elif value is not None and kind in ("offset","page"):
        check(type(value) is int and value==page+(paging["stride"] if kind=="offset" else 1))
    elif value is not None:
        check(type(value) is str and bool(value))
    return value

def cursor_terminal(paging,doc,items,rows,next_value):
    """Honor only the reviewed terminal rule; never follow an empty-page token.

    The declared total is the source's record count, not a local cap. Verify
    completeness against the accumulated unique projection, including any
    restored checkpoint. A missing, invalid or contradictory total fails closed.
    """
    terminal=paging.get("terminal")
    if terminal is None:
        return next_value
    from .read_result import locate
    total=locate(doc,terminal["total_path"])
    count=len(rows)+len(items)
    check(type(total) is int and total>=0 and count<=total)
    if not items or next_value is None:
        check(count==total)
        return None
    return next_value

def marker(paging,value):
    return key_value(paging,value) if paging["kind"]=="keyset" else (type(value),value)
