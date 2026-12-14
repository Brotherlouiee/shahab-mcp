"""Approved v4 field expressions. No evaluation, filesystem or external schema retrieval."""
import codecs
import json
from urllib.parse import urlencode

from jsonschema import Draft202012Validator

from .read_codec import _require as check

CAPACITY = dict(steps=256, cookies=256, bindings=4096, pages=2048, fields=8192,
                request=16_777_216, depth=48, records=100_000)
DEFAULT = dict(steps=12, cookies=12, bindings=32, pages=20, fields=128,
               request=65536, depth=12, records=1024)


def limits(rule):
    if "resources" not in rule:
        return DEFAULT
    caps = rule["resources"]
    check(isinstance(caps, dict) and caps.keys() == CAPACITY.keys())
    for name,value in caps.items():
        check(type(value) is int and 0 < value <= CAPACITY[name])
    return caps


def charset(name):
    codec = codecs.lookup(name)
    check(codec.name.startswith(("utf-", "iso8859-", "cp125", "shift_jis", "euc_"))
          or codec.name in ("ascii", "gb18030", "big5", "gbk"))
    return codec.name


def pairs(specs, values):
    out = []
    for spec in specs:
        if "field" in spec and spec["field"] not in values and spec.get("optional"):
            continue
        if "coordinates" in spec:
            prefix=spec["name"]+"." if spec["name"] else ""
            out.extend((prefix+k,str(v)) for k,v in zip(("x","y"),spec["coordinates"]))
            continue
        if "value" in spec:
            val = spec["value"]
        elif "join" in spec:
            val = spec["separator"].join(values[key] for key in spec["join"])
        else:
            val = values[spec["field"]]
        if "lookup" in spec:
            check(isinstance(val,str) and val in spec["lookup"])
            val = spec["lookup"][val]
        if "transform" in spec:
            transform=spec["transform"]
            if transform=="boolean":
                check(type(val) is bool)
                val="true" if val else "false"
            elif transform=="integer":
                check(type(val) is int)
                val=str(val)
            else:
                check(transform=="trim" and isinstance(val,str))
                val=val.strip()
        for item in val if isinstance(val,list) else [val]:
            check(type(item) in (str,int))
            out.append((spec["name"],str(item)))
    return out


def ordered(codec, values, cap):
    items = pairs(codec["pairs"], values)
    check(len(items) <= cap["fields"])
    return urlencode(items,encoding=charset(codec["charset"]),errors="strict").encode("ascii")


def validate_schema(schema, depth):
    def local(value, level):
        check(level <= depth)
        if isinstance(value,dict):
            check(not value.keys() & {"$ref","$dynamicRef","$recursiveRef","$id","$schema","pattern","patternProperties"})
            for item in value.values():
                local(item,level+1)
        elif isinstance(value,list):
            for item in value:
                local(item,level+1)
    local(schema,0)
    Draft202012Validator.check_schema(schema)


def validate_fields(codec, fields, cap):
    if codec["kind"]=="payload":
        from .read_payload import mime
        check(set(codec)-{"protocol","document_schema"}=={"kind","schema","format","media","options","template"})
        mime(codec)
        if "document_schema" in codec:
            check(codec["format"]=="json" and isinstance(codec["document_schema"],dict))
            validate_schema(codec["document_schema"],cap["depth"])
        return
    check(set(codec)=={"kind","schema","pairs","charset"})
    charset(codec["charset"])
    specs = codec["pairs"]
    check(type(specs) is list and 0 < len(specs) <= cap["fields"])
    used = set()
    for spec in specs:
        check(isinstance(spec["name"],str) and spec["name"].isprintable())
        if "coordinates" in spec:
            xy=spec["coordinates"]
            check(set(spec)=={"name","coordinates"} and isinstance(xy,list) and len(xy)==2
                  and all(type(n) is int and 0<=n<=2147483647 for n in xy))
            continue
        check(spec["name"])
        if "value" in spec:
            check(set(spec)=={"name","value"} and type(spec["value"]) in (str,int))
        elif "join" in spec:
            check(set(spec)=={"name","join","separator"} and isinstance(spec["separator"],str)
                  and type(spec["join"]) is list)
            used.update(spec["join"])
        else:
            check(spec.keys() <= {"name","field","lookup","optional","transform"}
                  and type(spec.get("optional",False)) is bool)
            if "lookup" in spec:
                check(isinstance(spec["lookup"],dict) and bool(spec["lookup"]))
            if "transform" in spec:
                check(spec["transform"] in ("trim","integer","boolean"))
            used.add(spec["field"])
    check(used == set(fields))


def encode(codec, values, cap):
    check(Draft202012Validator(codec["schema"]).is_valid(values))
    if codec["kind"]=="ordered":
        return ordered(codec,values,cap), "application/x-www-form-urlencoded", {}
    from .read_payload import pack, mime, template
    value=template(codec["template"],values)
    if "document_schema" in codec:
        check(Draft202012Validator(codec["document_schema"]).is_valid(value))
    if codec["format"]=="multipart" and any(part.get("media")=="application/http" for part in value):
        from .read_payload import http_batch
        http_batch(value,codec["options"]["targets"])
    if "protocol" in codec:
        from .read_protocol import validate_request
        validate_request(value,codec["protocol"])
    else:
        check(codec["format"] not in ("graphql","sql","sparql","sparql-form"))
    raw=pack(codec["format"],value,codec["options"])
    check(len(raw)<=cap["request"])
    return raw,mime(codec),{}
