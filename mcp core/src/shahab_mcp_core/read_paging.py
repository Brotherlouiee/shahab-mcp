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

def validate(paging,rule,result,step):
    check("resources" in rule and paging["version"]==2
          and step["codec"]["kind"]=="payload")
    kind=paging["kind"]
    check(kind in ("keyset","offset","page","cursor"))
    required={"version","kind","field","source","start","identity","duplicates"}
    if kind=="keyset":
        required|={"key","key_types","order"}
    if kind=="offset":
        required.add("stride")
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
    schema=step["codec"]["schema"]
    from .read_fields import schema_validator
    from .read_schema import active, guarded
    if active() and not guarded():
        return  # instance validation is repeated inside the admitted worker
    validator=schema_validator(schema).evolve(schema=schema["properties"][paging["field"]])
    if not validator.is_valid(paging["start"]) and not (kind=="cursor" and paging["start"] is None and paging["field"] not in schema.get("required",[])):
        if active():
            from .source import SourceError
            raise SourceError("schema_instance_invalid")
        check(False)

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

def marker(paging,value):
    return key_value(paging,value) if paging["kind"]=="keyset" else (type(value),value)
