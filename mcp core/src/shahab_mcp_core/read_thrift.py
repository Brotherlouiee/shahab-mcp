"""Data-only Apache Thrift binding for an approved field description. No IDL execution."""
from hashlib import sha256
import base64
import json
import math

from .read_codec import _require as check

_SCALARS = {"bool":"Bool", "byte":"Byte", "i16":"I16", "i32":"I32", "i64":"I64",
            "string":"String", "binary":"Binary", "double":"Double"}


def _kind(desc):
    return desc if isinstance(desc,str) else desc["kind"]


def _type(desc):
    from thrift.Thrift import TType
    kind = _kind(desc)
    check(kind in _SCALARS or kind in ("struct","list","set","map"))
    return getattr(TType, "STRING" if kind=="binary" else kind.upper())


def validate(opts, limits):
    import re
    check(set(opts) == {"schema","sha256","sequence","unknown","items"})
    check(opts["unknown"] in ("skip","reject") and type(opts["sequence"]) is int
          and -(2**31) <= opts["sequence"] < 2**31)
    check(type(opts["items"]) is int and 0 < opts["items"] <= limits["records"])
    schema = opts["schema"]
    canonical = json.dumps(schema, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode()
    check(sha256(canonical).hexdigest() == opts["sha256"])
    check(set(schema) == {"method","args","result"} and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.:]*",schema["method"]))

    def inspect(desc, depth):
        check(depth <= limits["depth"])
        kind = _kind(desc)
        if kind in _SCALARS:
            check(isinstance(desc,str))
        elif kind == "struct":
            fields = desc["fields"]
            check(set(desc) == {"kind","fields"} and type(fields) is list)
            check(len(fields) == len({f["id"] for f in fields}) == len({f["name"] for f in fields}))
            for field in fields:
                check(set(field) == {"id","name","type","required"} and type(field["id"]) is int
                      and -32768 <= field["id"] <= 32767 and type(field["required"]) is bool
                      and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", field["name"]))
                inspect(field["type"], depth+1)
        elif kind == "map":
            check(set(desc) in ({"kind","key","value"},{"kind","key","value","representation"}))
            if desc.get("representation")=="pairs":
                inspect(desc["key"],depth+1)
            else:
                check("representation" not in desc and isinstance(desc["key"],str) and desc["key"] in _SCALARS)
            inspect(desc["value"], depth+1)
        else:
            check(kind in ("set","list") and set(desc)=={"kind","element"})
            inspect(desc["element"], depth+1)
    for role in ("args","result"):
        check(_kind(schema[role])=="struct")
        inspect(schema[role], 0)


def _scalar(kind, value):
    if kind == "binary":
        check(type(value) is str)
        return base64.b64decode(value,validate=True)
    if kind == "string":
        check(type(value) is str)
    elif kind == "double":
        check(type(value) is float and math.isfinite(value))
    elif kind == "bool":
        check(type(value) is bool)
    else:
        bound = 1 << ({"byte":8,"i16":16,"i32":32,"i64":64}[kind]-1)
        check(type(value) is int and -bound <= value < bound)
    return value


def _identity(desc,value):
    """Typed structural equality, including unordered map/set keys."""
    kind=_kind(desc)
    if kind in _SCALARS:
        return (kind,_scalar(kind,value))
    if kind=="struct":
        check(type(value) is dict and value.keys()<={f["name"] for f in desc["fields"]})
        return (kind,tuple((f["id"],_identity(f["type"],value[f["name"]]))
                 for f in desc["fields"] if f["name"] in value))
    if kind=="map":
        pairs=_map_pairs(desc,value)
        keys=[_identity(desc["key"],k) for k,v in pairs]
        check(len(keys)==len(set(keys)))
        return (kind,frozenset((k,_identity(desc["value"],v)) for k,(_,v) in zip(keys,pairs)))
    check(kind in ("set","list") and type(value) is list)
    items=tuple(_identity(desc["element"],v) for v in value)
    if kind=="set":
        check(len(items)==len(set(items)))
        return (kind,frozenset(items))
    return (kind,items)


def _map_pairs(desc,value):
    if desc.get("representation")=="pairs":
        check(type(value) is list and all(type(pair) is list and len(pair)==2 for pair in value))
        return value
    check(type(value) is dict)
    return list(value.items())


def _write(p, desc, value, limit):
    kind = _kind(desc)
    if kind in _SCALARS:
        getattr(p,"write"+_SCALARS[kind])(_scalar(kind,value))
    elif kind=="struct":
        check(type(value) is dict and value.keys() <= {f["name"] for f in desc["fields"]})
        p.writeStructBegin("")
        for field in desc["fields"]:
            name = field["name"]
            if name not in value:
                check(not field["required"])
                continue
            p.writeFieldBegin(name, _type(field["type"]), field["id"])
            _write(p, field["type"], value[name], limit)
            p.writeFieldEnd()
        p.writeFieldStop()
        p.writeStructEnd()
    elif kind=="map":
        pairs=_map_pairs(desc,value)
        check(len(pairs)<=limit)
        keys=[_identity(desc["key"],k) for k,v in pairs]
        check(len(set(keys))==len(keys))
        p.writeMapBegin(_type(desc["key"]), _type(desc["value"]), len(pairs))
        for k,v in pairs:
            _write(p,desc["key"],k,limit)
            _write(p,desc["value"],v,limit)
        p.writeMapEnd()
    else:
        check(type(value) is list and len(value)<=limit)
        if kind=="set":
            check(len({_identity(desc["element"],v) for v in value}) == len(value))
        getattr(p,"write"+kind.title()+"Begin")(_type(desc["element"]),len(value))
        for entry in value:
            _write(p,desc["element"],entry,limit)
        getattr(p,"write"+kind.title()+"End")()


def _read(p, desc, opts):
    from thrift.Thrift import TType
    kind = _kind(desc)
    if kind in _SCALARS:
        value = getattr(p,"read"+_SCALARS[kind])()
        if kind=="binary":
            return base64.b64encode(value).decode("ascii")
        return _scalar(kind,value)
    if kind=="struct":
        fields = {f["id"]:f for f in desc["fields"]}
        seen, result = set(), {}
        p.readStructBegin()
        while True:
            _, typ, fid = p.readFieldBegin()
            if typ == TType.STOP:
                break
            check(fid not in seen)
            seen.add(fid)
            if fid not in fields:
                check(opts["unknown"]=="skip")
                p.skip(typ)
            else:
                field = fields[fid]
                check(typ == _type(field["type"]))
                result[field["name"]] = _read(p,field["type"],opts)
            p.readFieldEnd()
        p.readStructEnd()
        check(all(not f["required"] or f["id"] in seen for f in fields.values()))
        return result
    if kind=="map":
        kt,vt,n = p.readMapBegin()
        check(0<=n<=opts["items"] and (not n or (kt,vt)==(_type(desc["key"]),_type(desc["value"]))))
        pairs=[]
        seen=set()
        for _ in range(n):
            key=_read(p,desc["key"],opts)
            marker=_identity(desc["key"],key)
            check(marker not in seen)
            seen.add(marker)
            pairs.append([key,_read(p,desc["value"],opts)])
        p.readMapEnd()
        return pairs if desc.get("representation")=="pairs" else dict(pairs)
    typ,n = getattr(p,"read"+kind.title()+"Begin")()
    check(typ==_type(desc["element"]) and 0<=n<=opts["items"])
    values = [_read(p,desc["element"],opts) for _ in range(n)]
    getattr(p,"read"+kind.title()+"End")()
    if kind=="set":
        check(len({_identity(desc["element"],v) for v in values}) == n)
    return values


def message(kind, opts, *, value=None, raw=None):
    from thrift.protocol import TBinaryProtocol, TCompactProtocol, TJSONProtocol
    from thrift.transport.TTransport import TMemoryBuffer
    from thrift.Thrift import TMessageType
    from .source import SourceError

    schema = opts["schema"]
    if kind == "thrift-json" and raw is not None:
        # TJSONProtocol can call ord(b"") on EOF inside a string. Check the
        # complete UTF-8 JSON frame before decoding typed Thrift fields.
        from .read_codec import strict_loads
        check(isinstance(strict_loads(raw), list))
    stream = TMemoryBuffer(raw)
    settings = {"string_length_limit":len(raw)} if raw is not None else {}
    if kind != "thrift-json":
        settings["container_length_limit"] = opts["items"]
    factory = {"thrift-binary":TBinaryProtocol.TBinaryProtocol,
               "thrift-compact":TCompactProtocol.TCompactProtocol,
               "thrift-json":TJSONProtocol.TJSONProtocol}[kind]
    p = factory(stream, **settings)
    if raw is None:
        check(set(value)=={"method","args"} and value["method"]==schema["method"])
        p.writeMessageBegin(value["method"],TMessageType.CALL,opts["sequence"])
        _write(p,schema["args"],value["args"],opts["items"])
        p.writeMessageEnd()
        return stream.getvalue()
    method, typ, seq = p.readMessageBegin()
    check(method==schema["method"] and seq==opts["sequence"])
    if typ==TMessageType.EXCEPTION:
        raise SourceError("rpc_fault")
    check(typ==TMessageType.REPLY)
    result = _read(p,schema["result"],opts)
    p.readMessageEnd()
    check(not stream.read(1))
    return result
