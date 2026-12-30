"""Explicit public projection and source-specific error evidence.

Only selected fields are returned. This module does not navigate, execute scripts,
solve challenges, or infer public classification from field spelling.
"""
import math
from .read_codec import _require as check
from .read_result import locate, scalar, one, _SOAP

XML_MEDIA={"application/xml","text/xml","application/soap+xml"}

def _path(path,caps):
    check(type(path) is list and len(path)<=caps["depth"] and all(
        type(k) is str or type(k) is int and k>=0 for k in path))

def _selector(value):
    import soupsieve
    check(type(value) is str and bool(value))
    try:
        soupsieve.compile(value)
    except (ValueError,soupsieve.SelectorSyntaxError):
        raise ValueError("invalid_selector") from None

def _closed(schema):
    # The explicit projection schema is also the public-data inventory:
    # nested objects cannot admit unclassified extra properties. No schema
    # composition or reference in this particular projection profile yet.
    check(type(schema) is dict and schema.get("type") in
          ("object","array","string","integer","number","boolean","null"))
    check(not schema.keys() & {"$ref","$defs","definitions","allOf","anyOf","oneOf","not","if","then","else",
          "patternProperties","unevaluatedProperties","dependentSchemas","$dynamicRef","$id","$anchor"})
    if schema["type"]=="object":
        check(schema.get("additionalProperties") is False and type(schema.get("properties")) is dict
              and set(schema.get("required",[]))==set(schema["properties"]))
        for sub in schema["properties"].values():
            _closed(sub)
    if schema["type"]=="array":
        check("items" in schema and "prefixItems" not in schema)
        _closed(schema["items"])

def _literal(value):
    return type(value) in (str,int,bool,type(None)) or type(value) is float and math.isfinite(value)

def _predicate(rule,caps):
    check(type(rule) is dict and set(rule)=={"path","equals"} and _literal(rule["equals"]))
    _path(rule["path"],caps)

def validate(profile,mime,caps):
    from .read_fields import validate_schema
    check(bool(caps) and profile.get("version")==2 and mime in ({"application/json","text/html"}|XML_MEDIA))
    check(set(profile)-{"cardinality"}=={"version","path","fields","empty","schema","extractors","public_evidence","error_policy"})
    if "cardinality" in profile:
        check(mime=="application/json" and profile["cardinality"]=="one")
    fields=profile["fields"]
    check(type(fields) is dict and bool(fields) and len(fields)<=caps["fields"]
          and all(type(k) is str and type(v) is str and bool(v) for k,v in fields.items())
          and len(set(fields.values()))==len(fields))
    check(type(profile["empty"]) is bool)
    schema=profile["schema"]
    _closed(schema)
    check(schema["type"]=="object" and set(fields.values())==set(schema["properties"]))
    validate_schema(schema,caps["depth"])
    evidence=profile["public_evidence"]
    check(type(evidence) is dict and set(evidence)==set(fields.values()) and
          all(type(v) is str and bool(v.strip()) for v in evidence.values()))
    ex=profile["extractors"]
    check(type(ex) is dict and set(ex)==set(fields))
    error=profile["error_policy"]
    if mime=="text/html":
        check(type(profile["path"]) is list and len(profile["path"])==2)
        for selector in profile["path"]:
            _selector(selector)
        for desc in ex.values():
            check(type(desc) is dict and set(desc)=={"selector","value"} and desc["value"] in ("text","href","title"))
            _selector(desc["selector"])
        check(type(error) is dict and set(error)=={"failures","notices"} and
              type(error["failures"]) is list and bool(error["failures"]) and type(error["notices"]) is list)
        for selector in error["failures"]:
            _selector(selector)
        for notice in error["notices"]:
            check(type(notice) is dict and set(notice)=={"selector","text"} and type(notice["text"]) is str)
            _selector(notice["selector"])
    else:
        _path(profile["path"],caps)
        for src, path in ex.items():
            if type(path) is dict:
                # Explicit one-level JSON array expansion, not a path expression.
                check(mime=="application/json" and set(path)=={"path","wildcard"} and path["wildcard"] is True)
                _path(path["path"],caps)
                check(path["path"].count("*")==1 and schema["properties"][fields[src]]["type"]=="array")
            else:
                _path(path,caps)
        check(type(error) is dict and set(error)=={"success","failures","data_paths"}
              and type(error["failures"]) is list and bool(error["failures"])
              and type(error["data_paths"]) is list)
        _predicate(error["success"],caps)
        for predicate in error["failures"]:
            _predicate(predicate,caps)
        paths=set()
        for declaration in error["data_paths"]:
            check(type(declaration) is dict and set(declaration)=={"path","schema","evidence"}
                  and type(declaration["evidence"]) is str and bool(declaration["evidence"].strip()))
            path=declaration["path"]
            _path(path,caps)
            check(bool(path) and tuple(path) not in paths)
            paths.add(tuple(path))
            _closed(declaration["schema"])
            validate_schema(declaration["schema"],caps["depth"])
        if mime in XML_MEDIA:
            check(len(profile["path"])>=2 and all(type(k) is str for k in profile["path"]))
            check(all(type(k) is str for p in ex.values() for k in p))

def _equal(left,right):
    return type(left) is type(right) and left==right

def _matches(doc,predicate):
    try:
        value=scalar(locate(doc,predicate["path"]))
    except ValueError as exc:
        # Missing negative predicate does not match; ambiguity is not absence.
        if str(exc)=="missing_read_path":
            return False
        raise
    return _equal(value,predicate["equals"])

def _xml_matches(doc,predicate):
    node=doc
    for key in predicate["path"]:
        matches=[child for child in node if child.tag==key]
        if not matches:
            return False
        node=one(matches)
    return _equal(scalar(node),predicate["equals"])

def _error_gate(doc,profile,mime):
    error=profile["error_policy"]
    if mime=="text/html":
        # A real credential or challenge input is not a benign notice.
        # No attempt to submit, dismiss or bypass it is permitted here.
        check(not doc.select_one('input[type="password" i], input[name*="captcha" i], input[id*="captcha" i], '
                                 'textarea[name*="captcha" i], iframe[src*="captcha" i], iframe[src*="challenge" i]'))
        check(not any(doc.select_one(s) for s in error["failures"]))
        approved=set()
        for notice in error["notices"]:
            for node in doc.select(notice["selector"]):
                if node.get_text(" ",strip=True)==notice["text"]:
                    approved.add(id(node))
        check(all(id(node) in approved for node in doc.find_all(attrs={"role":"alert"})))
        return
    matches=_xml_matches if mime in XML_MEDIA else _matches
    check(matches(doc,error["success"]) and not any(matches(doc,p) for p in error["failures"]))
    from .read_fields import schema_validator
    data_paths={tuple(p["path"]):schema_validator(p["schema"]) for p in error["data_paths"]}
    if mime=="application/json":
        if isinstance(doc,dict):
            check(doc.get("ok") is not False)
            for key in ("error","errors"):
                if key in doc:
                    check((key,) in data_paths and data_paths[(key,)].is_valid(doc[key]))
    else:
        # SOAP Fault is a protocol failure regardless of the supplied policy.
        stack=[(doc,())]
        while stack:
            node,path=stack.pop()
            check(node.tag not in {f"{{{ns}}}Fault" for ns in _SOAP})
            if node.tag.rsplit("}",1)[-1].lower() in ("fault","error","errors"):
                check(bool(path) and path in data_paths and data_paths[path].is_valid(scalar(node)))
            stack.extend((child,path+(child.tag,)) for child in node)

def project(doc,profile,mime,caps):
    from .read_fields import schema_validator
    _error_gate(doc,profile,mime)
    if mime=="application/json":
        rows=locate(doc,profile["path"])
        if profile.get("cardinality")=="one":
            check(type(rows) is dict)
            rows=[rows]
        check(type(rows) is list)
    elif mime=="text/html":
        container=one(doc.select(profile["path"][0]))
        rows=container.select(profile["path"][1])
    else:
        path=profile["path"]
        check(doc.tag==path[0])
        container=locate(doc,path[1:-1])
        check(all(child.tag==path[-1] for child in container))
        rows=list(container)
    check(len(rows)<=caps["records"])
    if not rows:
        return ("not_found" if profile["empty"] else "partial"),[]
    validator=schema_validator(profile["schema"])
    mapped=[]
    expanded=0
    for row in rows:
        values={}
        for src,dest in profile["fields"].items():
            selector=profile["extractors"][src]
            if mime=="text/html":
                tag=one(row.select(selector["selector"]))
                # Do not include hidden script/style/template content in public text.
                check(tag.name not in ("script","style","template") and not tag.select_one("script,style,template"))
                if selector["value"]=="text":
                    value=tag.get_text(" ",strip=True)
                elif selector["value"]=="title":
                    value=tag.get("title")
                    check(type(value) is str)
                else:
                    # Public link data only; never authorize or fetch its destination.
                    from urllib.parse import urlsplit,parse_qsl
                    from .parsers import safe_link
                    check(tag.name=="a" and type(tag.get("href")) is str and type(doc._read_origin) is str)
                    value=safe_link(doc._read_origin,tag["href"],{urlsplit(doc._read_origin).hostname})
                    check(value is not None)
                    # The existing public-source secret names cannot be projected in a URL.
                    check(not any(k.casefold() in {"password","token","authorization","cookie","secret","access_token","refresh_token"}
                                  for k,v in parse_qsl(urlsplit(value).query,keep_blank_values=True)))
            elif type(selector) is dict:
                path=selector["path"];index=path.index("*")
                values_at_path=locate(row,path[:index]);check(type(values_at_path) is list)
                expanded+=len(values_at_path);check(expanded<=caps["records"])
                value=[locate(item,path[index+1:]) for item in values_at_path]
            else:
                value=locate(row,selector)
                if mime in XML_MEDIA:
                    value=scalar(value)
            values[dest]=value
        check(validator.is_valid(values))
        mapped.append(values)
    return "ok",mapped

def check_no_secrets(value,secrets):
    """Scan keys and leaves recursively, plus serialized structured output.

    A field name alone is not a classification oracle. Existing observed
    session/binding secrets must never escape in nested values or keys either.
    """
    import json
    stack=[value]
    while stack:
        item=stack.pop()
        if isinstance(item,dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item,list):
            stack.extend(item)
        else:
            check(_literal(item))
            text=str(item)
            check(not any(v==text or len(v)>=4 and v in text for v in secrets))
            if type(item) is str and item.startswith("https://"):
                # URL representation is not a new secret classification boundary.
                from urllib.parse import unquote,unquote_plus,urlsplit
                parsed=urlsplit(item)
                for decoded in (unquote(item),unquote_plus(parsed.query)):
                    check(not any(v==decoded or len(v)>=4 and v in decoded for v in secrets))
    text=json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    check(not any(len(v)>=4 and v in text for v in secrets))


def verify_public_html_projection(doc, profile, caps, status, rows, source_sha256, secrets, *, budget=None):
    """Independently parse the same HTML bytes before cleanup; export only an attestation.

    The reviewed CSS selectors and schema are intentionally shared, while the
    parser engine is independent (lxml's HTML parser versus html.parser).
    """
    import hashlib
    import json
    from bs4 import BeautifulSoup

    # Both parser lifetimes remain subject to the existing native worker
    # envelope. No extra response/network budget is granted.
    if budget is not None and budget.checkpoint is not None:
        budget.checkpoint()
    alternate = BeautifulSoup(doc._read_exact, "lxml")
    alternate._read_origin = doc._read_origin
    try:
        independent_status, independent_rows = project(alternate, profile, "text/html", caps)
        check_no_secrets(independent_rows, secrets)
        check_no_secrets(rows, secrets)
        # HTML parser engines may normalize CR/LF and indentation differently.
        # Compare exactly the non-whitespace content of each reviewed field.
        def semantic(records):
            return [{k: " ".join(v.split()) if isinstance(v,str) else v for k,v in row.items()}
                    for row in records]
        check(independent_status == status and semantic(independent_rows) == semantic(rows))
        canonical = json.dumps(semantic(independent_rows), ensure_ascii=False, sort_keys=True,
                               separators=(",", ":"), allow_nan=False).encode("utf-8")
        return {"source_sha256": source_sha256, "parser": "lxml_html",
                "rows": len(independent_rows), "fields": sum(len(r) for r in independent_rows),
                "projection_sha256": hashlib.sha256(canonical).hexdigest(),
                "normalization": "whitespace_only",
                "independent_parse_matches": True}
    finally:
        alternate.decompose()
        if budget is not None and budget.checkpoint is not None:
            budget.checkpoint()
