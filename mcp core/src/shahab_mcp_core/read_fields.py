"""Approved v4 field expressions. No evaluation, filesystem or external schema retrieval."""
import codecs
import json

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
    policy=rule.get("resource_policy_v1")
    capacity=policy.get("r2_capacity",{}) if type(policy) is dict else {}
    dynamic_fields=capacity.get("fields",CAPACITY["fields"]) if type(capacity) is dict else CAPACITY["fields"]
    for name,value in caps.items():
        maximum=dynamic_fields if name=="fields" else CAPACITY[name]
        check(type(value) is int and 0 < value <= maximum)
    return caps


# Additional standard-library character encodings, selected by canonical
# identity rather than arbitrary transforms registered with codecs.lookup.
# Keep the historical families and exclude escape/binary/ROT13 transforms.
_TEXT_ENCODINGS = frozenset("""
    koi8-r koi8-u koi8-t cp437 cp720 cp737 cp775 cp850 cp852 cp855 cp856 cp857
    cp858 cp860 cp861 cp862 cp863 cp864 cp865 cp866 cp869 cp874 cp875
    cp932 cp949 cp950 cp1026 cp1125 cp1140 cp037 cp273 cp424 cp500
    mac-roman mac-arabic mac-croatian mac-cyrillic mac-farsi mac-greek
    mac-iceland mac-latin2 mac-romanian mac-turkish
    iso2022_jp iso2022_jp_1 iso2022_jp_2 iso2022_jp_2004 iso2022_jp_3
    iso2022_jp_ext iso2022_kr johab hz big5hkscs gb2312 ptcp154 tis-620
""".split())


def charset(name):
    check(type(name) is str and bool(name))
    try:
        codec = codecs.lookup(name)
    except LookupError:
        raise ValueError("invalid_read_charset") from None
    check(codec.name.startswith(("utf-", "iso8859-", "cp125", "shift_jis", "euc_"))
          or codec.name in ({"ascii", "gb18030", "big5", "gbk"} | _TEXT_ENCODINGS))
    return codec.name


def _pair_values(specs, values, budget=None):
    """Iterate without materializing expanded fields; join/trim stay lazy."""
    def charge(n):
        if budget is not None:
            budget.charge("fields", n)

    for spec in specs:
        if "field" in spec and spec["field"] not in values and spec.get("optional"):
            continue
        if "coordinates" in spec:
            prefix=spec["name"]+"." if spec["name"] else ""
            charge(2)
            for k,v in zip(("x","y"),spec["coordinates"]):
                yield prefix+k, lambda v=v: (str(v),)
            continue
        if "join" in spec:
            charge(1)
            def joined(spec=spec):
                for i,key in enumerate(spec["join"]):
                    if i:
                        yield spec["separator"]
                    val=values[key]
                    check(isinstance(val,str))
                    yield val
            yield spec["name"], joined
            continue
        val=spec["value"] if "value" in spec else values[spec["field"]]
        if "lookup" in spec:
            check(isinstance(val,str) and val in spec["lookup"])
            val=spec["lookup"][val]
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
                charge(1)
                def trimmed(val=val):
                    start,end=0,len(val)
                    while start<end and val[start].isspace():
                        start+=1
                    while end>start and val[end-1].isspace():
                        end-=1
                    for offset in range(start,end,256):
                        yield val[offset:min(offset+256,end)]
                yield spec["name"], trimmed
                continue
        items=val if isinstance(val,list) else (val,)
        charge(len(items))
        for item in items:
            check(type(item) in (str,int))
            yield spec["name"], lambda item=item: (str(item),)


def pairs(specs, values):
    return [(name,"".join(parts())) for name,parts in _pair_values(specs,values)]


_QUOTED=tuple(bytes((n,)) if n in b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-~"
              else ("%%%02X" % n).encode("ascii") for n in range(256))


def _quote_into(sink, parts, encoding):
    # urllib.quote_plus selects its space behavior from the original text,
    # not from incidental 0x20 bytes in a multibyte encoding.
    space=False
    length=0
    for part in parts():
        length+=len(part)
        if encoding=="utf-7":
            check(length<=sink.remaining)
        space=space or " " in part
    if not length:
        return  # quote_plus('') emits no BOM, even with UTF-16/32.
    from .read_resources import encoded_chunks
    for raw in encoded_chunks(parts(),encoding):
        for byte in raw:
            sink.extend(b"+" if space and byte==32 else _QUOTED[byte])


def ordered(codec, values, cap):
    from .read_resources import ResourceBudget, BoundedBytes
    budget=ResourceBudget({"fields":cap["fields"]})
    sink=BoundedBytes(cap["request"])
    encoding=charset(codec["charset"])
    first=True
    for name,parts in _pair_values(codec["pairs"],values,budget):
        if not first:
            sink.extend(b"&")
        first=False
        _quote_into(sink,lambda: (name,),encoding)
        sink.extend(b"=")
        _quote_into(sink,parts,encoding)
    return sink.finish()


def validate_schema(schema, depth):
    """Draft 2020-12 local, acyclic references; no dynamic retrieval.

    Reference targets must be actual schema locations. This is deliberately
    not yet full recursive/dynamic-reference or regex vocabulary support.
    Retain the approved structural depth budget for the expanded schema.
    """
    from . import read_schema
    if read_schema.active():
        return read_schema.validate_schema(schema, depth)
    import re
    from urllib.parse import unquote

    def structural_depth(value, level):
        check(level <= depth)
        if isinstance(value, dict):
            for item in value.values():
                structural_depth(item, level+1)
        elif isinstance(value, list):
            for item in value:
                structural_depth(item, level+1)

    structural_depth(schema, 0)
    nodes = {}
    edges = {}
    refs = {}
    anchors = {}
    maps = ("$defs", "definitions", "properties", "dependentSchemas")
    arrays = ("allOf", "anyOf", "oneOf", "prefixItems")
    singles = ("items", "contains", "not", "if", "then", "else", "additionalProperties",
               "propertyNames", "unevaluatedItems", "unevaluatedProperties", "contentSchema")

    def walk(value, path):
        check(type(value) in (dict, bool))
        nodes[path] = value
        edges[path] = []
        if type(value) is bool:
            return
        check(not value.keys() & {"$dynamicRef", "$recursiveRef", "$dynamicAnchor",
                                  "$recursiveAnchor", "$id", "pattern", "patternProperties"})
        if "$anchor" in value:
            anchor=value["$anchor"]
            check(isinstance(anchor,str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9._-]*",anchor)
                  and anchor not in anchors)
            anchors[anchor]=path
        if "$schema" in value:
            check(not path and value["$schema"] == "https://json-schema.org/draft/2020-12/schema")
        if "$ref" in value:
            ref = value["$ref"]
            check(isinstance(ref,str) and ref.startswith("#")
                  and not re.search(r"%(?![0-9a-fA-F]{2})",ref))
            decoded=unquote(ref[1:],errors="strict")
            if decoded and not decoded.startswith("/"):
                check(re.fullmatch(r"[A-Za-z_][A-Za-z0-9._-]*",decoded))
                refs[path]=decoded
            else:
                parts=decoded[1:].split("/") if decoded else []
                check(all(not re.search(r"~(?![01])",p) for p in parts))
                refs[path]=tuple(p.replace("~1","/").replace("~0","~") for p in parts)

        def child(value, suffix):
            target = path + suffix
            edges[path].append(target)
            walk(value, target)

        for key in maps:
            if key in value:
                check(type(value[key]) is dict)
                for name, subschema in value[key].items():
                    check(isinstance(name, str))
                    child(subschema, (key, name))
        for key in arrays:
            if key in value:
                check(type(value[key]) is list)
                for index, subschema in enumerate(value[key]):
                    child(subschema, (key, str(index)))
        for key in singles:
            if key in value:
                child(value[key], (key,))

    walk(schema, ())
    for path, target in refs.items():
        if isinstance(target,str):
            check(target in anchors)
            target=anchors[target]
        check(target in nodes)
        edges[path].append(target)
    active, heights = set(), {}

    def expanded_height(path):
        check(path not in active)
        if path in heights:
            return heights[path]
        active.add(path)
        # Bound recursion before visiting the next graph edge.
        check(len(active) <= depth+1)
        height = 1 + max((expanded_height(child) for child in edges[path]), default=0)
        check(height <= depth+1)
        active.remove(path)
        heights[path] = height
        return height

    expanded_height(())
    Draft202012Validator.check_schema(schema)


def schema_validator(schema):
    """Always use an offline registry; even a bad reference cannot fetch a URI."""
    from . import read_schema
    if read_schema.active():
        return read_schema.validator(schema, CAPACITY["depth"])
    from referencing import Registry
    validate_schema(schema, CAPACITY["depth"])
    return Draft202012Validator(schema, registry=Registry())


def require_schema_instance(validator, instance):
    if not validator.is_valid(instance):
        from .read_schema import active
        if active():
            from .source import SourceError
            raise SourceError("schema_instance_invalid")
        check(False)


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
    require_schema_instance(schema_validator(codec["schema"]), values)
    if codec["kind"]=="ordered":
        return ordered(codec,values,cap), "application/x-www-form-urlencoded", {}
    from .read_payload import pack_bounded, mime, template
    raw=None
    if codec["format"]=="json" and not codec["options"].get("exact_decimal"):
        from .read_resources import encoded_text,json_parts
        raw=encoded_text(json_parts(codec["template"],values),charset(codec["options"].get("charset","utf-8")),cap["request"])
        if "document_schema" not in codec and "protocol" not in codec:
            return raw,mime(codec),{}
    value=template(codec["template"],values)
    if "document_schema" in codec:
        require_schema_instance(schema_validator(codec["document_schema"]), value)
    if codec["format"]=="multipart" and any(part.get("media")=="application/http" for part in value):
        from .read_payload import http_batch
        http_batch(value,codec["options"]["targets"],cap["request"])
    if "protocol" in codec:
        from .read_protocol import validate_request
        validate_request(value,codec["protocol"])
    else:
        check(codec["format"] not in ("graphql","sql","sparql","sparql-form"))
    if raw is None:
        raw=pack_bounded(codec["format"],value,codec["options"],cap["request"])
    check(len(raw)<=cap["request"])
    return raw,mime(codec),{}
