"""Policy v3. A finite list of public reads followed by a bounded final page step."""
from . import read_cookies, read_paging, read_destination
import re
from urllib.parse import parse_qs, urlsplit

import httpx

from .read_codec import _validate, _MISSING, _xml, encode_read
from . import read_fields
from .read_flow import MEDIA, ID, VALUE, check, endpoint, ControlFailure
from .read_result import document, locate, one, project, scalar, validate_profile
from .source import SourceClient

TOKEN_HEADERS = {"X-CSRF-Token", "X-XSRF-Token", "X-Request-Token"}
SOURCES = {"jsonpath":{"query"}, "page_info":{"path"}, "xpath":{"selector"},"css":{"selector","attr"},"decoded":{"path"},"pointer":{"pointer"}, "meta":{"name"}, "state":{"id","path"}, "attribute":{"id","name"},
           "plain_html": {"length"}, "html": {"form", "name", "attr"}, "header": {"name"}, "cookie": {"name"},
           "json": {"path"}, "xml": {"path"}, "text": set(), "link": {"id", "url"}}
TYPES = {"jsonpath":{"application/json"}, "page_info":{"application/json"}, "xpath":{"application/xml","text/xml","application/soap+xml"},"css":{"text/html"},"pointer":{"application/json"},"meta":{"text/html"},"state":{"text/html"},"attribute":{"text/html"},
         "plain_html": {"text/html"}, "link": {"text/html"}, "html": {"text/html"}, "json": {"application/json"}, "text": {"text/plain"},
         "xml": {"application/xml", "application/soap+xml", "text/xml"}}


def count(rule):
    return len(rule["steps"]) - 1 + rule["pages"]


def wire_url(value):
    """Canonicalize approved v4 URI references without decoding delimiters."""
    from urllib.parse import unquote
    check(isinstance(value, str) and value.isprintable() and "\\" not in value)
    value = value.partition("#")[0]
    parsed = urlsplit(value)
    check(value.startswith("https://") and parsed.hostname and parsed.username is None
          and "%" not in parsed.netloc and not re.search(r"%(?![a-fA-F0-9]{2})", value))
    for component in (parsed.path, parsed.query):
        check(not re.search(r"%(?:25)*(?:0[ad]|00|5c)", component, re.I))
    for segment in parsed.path.split("/"):
        decoded = unquote(segment)
        check(not any(piece in (".", "..") for piece in decoded.split("/")))
        check(not re.search(r"%(?:25)*(?:2e|2f)", decoded, re.I))
    try:
        return str(httpx.URL(value))
    except httpx.InvalidURL as exc:
        raise ValueError("invalid_read_flow") from exc


def at(rule, index, destination=None):
    check(0 <= index < count(rule))
    step=rule["steps"][min(index,len(rule["steps"])-1)]
    if read_destination.pending(rule,index):
        return dict(step,url=read_destination.resolve(rule,destination))
    if read_paging.get_page_enabled(rule) and index>=len(rule["steps"])-1:
        if destination is None:
            destination=read_paging.get_page_url(rule,rule["paging"]["start"]+index-len(rule["steps"])+1)
        return dict(step,url=read_paging.validate_get_destination(rule,destination))
    check(destination is None)
    if index>=len(rule["steps"]) and rule["paging"]["kind"]=="next_url":
        return dict(step,url=rule["paging"]["approved"][index-len(rule["steps"])+1])
    return dict(step, url=wire_url(step["url"])) if "resources" in rule else step


def validate_source(source, step):
    kind = source["kind"]
    extended_selector = source.get("version") == 2 and kind in ("css", "xpath", "header", "html", "plain_html")
    extra = ({"version", "namespaces"} if kind == "xpath" else
             {"version", "submitter"} if kind == "html" else {"version"}) if extended_selector else set()
    check(set(source) == {"kind"} | SOURCES[kind] | extra)
    if kind=="decoded":
        check("decode" in step)
    else:
        check(step["accept"] in TYPES.get(kind, MEDIA))
    if kind=="xpath":
        if extended_selector:
            _compiled_xpath(source)
        else:
            check(re.fullmatch(r"[.](?:/[a-zA-Z_][a-zA-Z0-9_.-]{0,63}){1,12}",source["selector"]))
    if kind=="css":
        if extended_selector:
            import soupsieve
            check(isinstance(source["selector"], str) and isinstance(source["attr"], str)
                  and re.fullmatch(r"""[^\x00-\x20\x7f"'<>/=]+""", source["attr"]))
            try:
                soupsieve.compile(source["selector"])
            except (ValueError, soupsieve.SelectorSyntaxError):
                raise ValueError("invalid_read_flow") from None
        else:
            check(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]{0,31}[.#][a-zA-Z_][a-zA-Z0-9_-]{0,63}",source["selector"])
                  and re.fullmatch(r"content|value|data-[a-zA-Z0-9_-]+",source["attr"]))
    if kind=="jsonpath":
        import jsonpath_rfc9535
        jsonpath_rfc9535.compile(source["query"])
    if kind=="pointer":
        from jsonpointer import JsonPointer
        check(len(JsonPointer(source["pointer"]).parts)<=48)
    if kind in ("state","attribute"):
        check(ID.fullmatch(source["id"]))
    if kind=="meta":
        check(ID.fullmatch(source["name"]))
    if kind=="attribute":
        check(re.fullmatch(r"data-[a-zA-Z0-9_-]+",source["name"]))
    if kind == "plain_html":
        check(type(source["length"]) is int and 0 < source["length"] <= 4096)
    if kind == "link":
        check(ID.fullmatch(source["id"]) and source["url"] == step["url"])
    if kind == "html":
        check(source["attr"] in ("value", "label", "data-code", "submit"))
        if extended_selector:
            check(all(isinstance(source[k], str) and source[k] and "\0" not in source[k]
                      for k in ("form", "name")))
            check(source["submitter"] is None or
                  isinstance(source["submitter"],str) and source["submitter"] and "\0" not in source["submitter"])
            check(source["attr"]!="submit" or source["submitter"] is not None)
        else:
            check(0 < len(source["form"]) <= 128 and 0 < len(source["name"]) <= 128)
    if kind == "header":
        if extended_selector:
            from .read_wire import trailer_fields
            check(isinstance(source["name"], str) and source["name"].lower() in
                  {name.lower() for name in trailer_fields(step.get("wire", {}))})
        else:
            check(source["name"] in TOKEN_HEADERS | {"X-Next-Page", "X-Cursor"})
    if kind == "cookie":
        check(source["name"] in step["set"])
    if "path" in source:
        path = source["path"]
        check(type(path) is list and len(path) <= 12 and all(
            isinstance(k, str) and 0 < len(k) <= 256 or type(k) is int and 0 <= k < 1024 for k in path))


def representation(step):
    codec = step["codec"]
    if codec is None:
        return None, {}
    kind = codec["kind"]
    if kind == "payload":
        from .read_payload import mime
        from .read_extensions import DOCUMENT_MEDIA
        check(codec["format"] not in DOCUMENT_MEDIA)
        return mime(codec), {}
    if kind == "ordered":
        return "application/x-www-form-urlencoded", {}
    keys = {"kind", "schema"}
    if kind == "multipart":
        keys.add("boundary")
    if kind in ("xml","soap11","soap12"):
        keys.update(("namespace","operation"))
        if kind != "xml":
            keys.add("action")
    check(set(codec) == keys)
    if kind == "multipart":
        from .read_payload import boundary_parameter
        return "multipart/form-data; boundary=" + boundary_parameter(codec["boundary"]), {}
    if kind in ("xml", "soap11", "soap12"):
        return _xml(codec, [])[1:]
    return {"json": "application/json", "form": "application/x-www-form-urlencoded"}[kind], {}


def metadata(step):
    mime,extra=representation(step)
    if "precondition" in step:
        spec=step["precondition"]
        if spec["status"]==304:
            extra["If-None-Match"]=spec["etag"]
        if spec["status"]==206:
            extra["Range"]=f'bytes={spec["start"]}-{spec["end"]}'
    codec=step["codec"] or {}
    if "connect_rpc" in step:
        spec=step["connect_rpc"]
        extra["Connect-Protocol-Version"]="1"
        if spec["mode"]=="stream":
            if codec["options"]["gzip"]:extra["Connect-Content-Encoding"]="gzip"
            if spec["response_gzip"]:extra["Connect-Accept-Encoding"]="gzip"
    if codec.get("format")=="grpc":
        check(step["wire"]["version"]=="2" and mime=="application/grpc")
        extra["TE"]="trailers"
        if codec["options"]["gzip"]:
            extra["grpc-encoding"]="gzip"
            extra["grpc-accept-encoding"]="gzip"
    if "wire" in step:
        from .read_wire import coding
        wire=step["wire"]
        extra["Accept-Encoding"]=coding(wire["response"])
        if wire["request"]:
            extra["Content-Encoding"]=coding(wire["request"])
    return mime,extra


_RESERVED = set("""
    host content-length transfer-encoding connection keep-alive upgrade trailer te
    authorization cookie set-cookie signature signature-input x-api-key api-key
    x-csrf-token x-xsrf-token x-request-token content-type content-encoding
    accept accept-encoding user-agent soapaction range if-none-match expect
    origin referer forwarded via x-http-method-override x-http-method x-method-override
    x-original-url x-rewrite-url x-real-ip date digest content-digest
""".split())


def public_schema(step):
    schema = step.get("public_headers", {})
    check(type(schema) is dict)
    result = {}
    for name, spec in schema.items():
        key = name.lower()
        check(re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name)
              and key not in _RESERVED and key not in result
              and not key.startswith(("proxy-", "sec-", "x-forwarded-", "grpc-", "connect-", "trailer-connect-"))
              and set(spec) == {"type", "url"} and spec["url"] == step["url"]
              and spec["type"] in ("string", "integer", "boolean", "list", "field-value", "repeat"))
        result[key] = (name, spec["type"])
    return result


def field_value(value):
    """ASCII HTTP field-value, with HTAB/SP only internally.

    HTTPX's string header transport is ASCII. The Host still binds the exact
    approved header name, bytes, endpoint and digest. No obs-fold or controls.
    """
    check(isinstance(value,str) and value==value.strip(" \t")
          and all(ch=="\t" or "\x20"<=ch<="\x7e" for ch in value))
    return value


def public_value(value, kind):
    if kind == "field-value":
        return field_value(value)
    if kind == "integer":
        check(type(value) is int)
        return str(value)
    if kind == "boolean":
        check(type(value) is bool)
        return "true" if value else "false"
    if kind == "list":
        check(type(value) is list and value)
        return ", ".join(public_value(item, "string") for item in value)
    if kind == "repeat":
        # The approved field definition, pinned to this URL, permits distinct
        # repeated lines. Unlike a combinable list, commas are not separators.
        check(type(value) is list and value)
        return tuple(field_value(item) for item in value)
    check(type(value) is str and value.isascii() and value.isprintable() and value == value.strip())
    return value


def application_headers(step):
    names=("Last-Event-ID","Origin","Referer","X-Requested-With","Accept-Language","Accept-Charset","X-API-Version")
    if (step.get("codec") or {}).get("protocol",{}).get("kind")=="odata-batch":
        names=(*names,"OData-Version")
    allowed={name.lower():name for name in names}
    schema = public_schema(step)
    check(not schema.keys() & allowed.keys())
    approved={}
    for raw,value in step["headers"].items():
        if raw.lower() in schema:
            name, kind = schema[raw.lower()]
            check(raw.isascii() and name not in approved)
            approved[name] = public_value(value, kind)
            continue
        name=allowed.get(raw.lower())
        check(name and raw.isascii() and name not in approved)
        if isinstance(value,list):
            check(name in ("Accept-Language","Accept-Charset") and len(value)>0
                  and all(isinstance(item,str) and item.strip() for item in value))
            value=", ".join(value)
        check(isinstance(value,str) and value==value.strip())
        approved[name]=value
    return approved


def validate_relationships(rule):
    """Bound trusted relationship tables by an explicit policy budget.

    Historical descriptors retain their original per-table limits. Modern
    tables can choose independent count/entry/serialized-byte budgets.
    This is policy metadata, not request payload or response capacity.
    """
    import json
    tables = rule["pairs"]
    budget = rule.get("relationship_budget")
    if budget is None:
        check(len(tables)<=32)
    else:
        check("resources" in rule and type(budget) is dict
              and set(budget)=={"rules","entries","bytes"}
              and all(type(n) is int and n>0 for n in budget.values())
              and len(tables)<=budget["rules"])
    entries = 0
    for pair in tables:
        check(type(pair) is dict and set(pair)=={"parent","child","allowed"}
              and type(pair["allowed"]) is list and bool(pair["allowed"]))
        if budget is None:
            check(len(pair["allowed"])<=512)
        else:
            entries += len(pair["allowed"])
            check(entries<=budget["entries"])
        check(pair["parent"] in rule["filters"] and pair["child"] in rule["filters"])
    if budget is not None:
        # Count the actual UTF-8 compact JSON representation without building
        # a second full policy string. No automatic expansion of owner budget.
        encoder=json.JSONEncoder(ensure_ascii=False,separators=(",",":"),allow_nan=False)
        used=0
        for chunk in encoder.iterencode(tables):
            used += len(chunk.encode("utf-8"))
            check(used<=budget["bytes"])
    for pair in tables:
        check([rule["filters"][pair["parent"]],rule["filters"][pair["child"]]] in pair["allowed"])


def internal_filter_fields(rule):
    """Explicit, pinned public-result equality filters, never wire parameters."""
    internal=rule.get("internal_filters",{})
    check(type(internal) is dict and internal.keys()<=rule["filters"].keys())
    if not internal:return internal
    from .read_fields import schema_validator
    from .read_projection import _literal
    result=rule["result"]
    check("resources" in rule and result.get("version") in (1,2) and "schema" in result)
    schema=result["schema"]
    check(schema.get("type")=="object" and schema.get("additionalProperties") is False)
    validator=schema_validator(schema)
    for name,field in internal.items():
        check(type(field) is str and field in result["fields"].values() and field in schema["properties"])
        value=rule["filters"][name]
        check(_literal(value) and validator.evolve(schema=schema["properties"][field]).is_valid(value))
    return internal


def select_internal_rows(rule,items):
    internal=rule.get("internal_filters",{})
    if not internal:return items
    # Compare typed scalar values only after the existing public projection
    # and schema validation. Raw page contents still drive cursor progression.
    return [row for row in items if all(
        type(row[field]) is type(rule["filters"][key]) and row[field]==rule["filters"][key]
        for key,field in internal.items())]


def document_get(rule):
    """Existing native document decoder, on an exact authorized terminal GET."""
    from .read_extensions import DOCUMENT_MEDIA
    decoder=rule.get("result",{}).get("decoder") or {}
    return (bool(rule.get("steps")) and rule["steps"][-1]["method"]=="GET"
            and decoder.get("format") in DOCUMENT_MEDIA)


def stateless_read_terminal(rule,step,index):
    """Only a final explicitly read-only step without cookie or continuation authority."""
    return (rule.get("effect")=="public_read_only" and index==len(rule["steps"])-1
            and step["method"] in ("GET","POST") and not rule["cookies"] and not rule["paging"]
            and not step["send"] and not step["set"]
            and "on_status" not in step and "precondition" not in step
            and "form_check" not in step)


def validate_plan(r, domains, limit):
    from .read_resources import validate_resource_policy
    resource_policy=validate_resource_policy(r)
    cap = read_fields.limits(r)
    check(set(r)-{"resources","origins","quota","relationship_budget","resource_policy_v1","internal_filters"} == set("operation contract effect evidence expires max_bytes max_request_bytes "
                        "filters steps pages paging cookies ttl result pairs".split()))
    check(ID.fullmatch(r["operation"]) and ID.fullmatch(r["contract"])
          and r["effect"] == "public_read_only" and r["evidence"].strip())
    check(type(r["ttl"]) is int and r["ttl"] > 0)
    for key, maximum in (("max_bytes", limit),
                         ("max_request_bytes", cap["request"]), ("pages", cap["pages"])):
        check(type(r[key]) is int and 1 <= r[key] <= maximum)
    if "quota" in r:
        quota=r["quota"]
        check("resources" in r and set(quota)=={"outbound","raw","streams"})
        for key,maximum in (("outbound",100_000_000),("raw",100_000_000),("streams",4096)):
            check(type(quota[key]) is int and 0<quota[key]<=maximum)
    steps, cookies = r["steps"], r["cookies"]
    check(type(cookies) is dict and type(r["pairs"]) is list)
    check(type(steps) is list and 1 <= len(steps) <= cap["steps"] and len(cookies) <= cap["cookies"])
    if "resources" in r:
        steps = [at(r, index) for index in range(len(steps))]
    origin = endpoint(steps[0]["url"], domains)
    origins={origin.hostname}
    if "origins" in r:
        check("resources" in r and type(r["origins"]) is list)
        origins=set(r["origins"])
        check(origins=={endpoint(s["url"],domains).hostname for s in steps})
    for name in cookies:
        read_cookies.validate(r,name,origins)
    check(isinstance(r["filters"], dict) and len(r["filters"]) <= cap["fields"]
          and all(ID.fullmatch(k) for k in r["filters"]))
    check("relationship_budget" not in r or r["relationship_budget"] is not None)
    validate_relationships(r)
    ids, available = {}, set()
    classifications={}
    result = r["result"]
    internal=internal_filter_fields(r)
    wire_filters=r["filters"].keys()-internal.keys()
    decoder = result.get("decoder")
    if document_get(r) and r["operation"]=="read_document":
        # The document ID is local selection identity, not an HTTP form field.
        # The concrete Host independently binds it to the exact approved URL.
        check(set(r["filters"])=={"document_id"} and isinstance(r["filters"]["document_id"],str)
              and re.fullmatch(r"[a-f0-9]{24}",r["filters"]["document_id"]))
        wire_filters=wire_filters-{"document_id"}
    if result.get("version")==2:
        # Explicit error evidence applies to original documents, not already
        # interpreted protocol envelopes or decoded application responses.
        check(not decoder and not (steps[-1]["codec"] or {}).get("protocol")
              and (not r["paging"] or r["paging"].get("version")==2))
    if decoder:
        from .read_payload import media, mime
        check("resources" in r and set(decoder)=={"format","media","options"}
              and media(mime(decoder))==steps[-1]["accept"])
        from .read_extensions import DOCUMENT_MEDIA
        if decoder["format"] in DOCUMENT_MEDIA:
            opts=decoder["options"]
            check(resource_policy is not None and result.get("version")==1
                  and "schema" in result and not r["paging"]
                  and (steps[-1]["method"]=="POST" or document_get(r))
                  and not (steps[-1]["codec"] or {}).get("protocol"))
            if document_get(r):
                check(steps[-1]["codec"] is None and not steps[-1]["mapping"]
                      and not any(b["to"] in ("body","query") for b in steps[-1]["bindings"]))
            # Consumer expansion/text bounds are independently pinned in the
            # approved decoder. They are not HTTP response-byte limits.
            # R2 admission governs actual native/parser allocation lifetime.
            if decoder["format"]=="xlsx":
                check(opts["max_rows"]*opts["max_columns"]<=cap["records"])
            elif decoder["format"]=="docx":
                check(opts["max_records"]<=cap["records"])
            elif decoder["format"] in ("zip","rar"):
                check(opts["max_records"]<=cap["records"] and opts["max_depth"]<=cap["depth"])
    for i, step in enumerate(steps):
        if "wire" in step:
            from .read_wire import validate
            check("resources" in r and step["method"]=="POST")
            validate(step["wire"],None if resource_policy is None else resource_policy.get("r2_capacity"))
        if "provider" in step:
            from .authorization import provider_headers
            provider_names=provider_headers(step["provider"])
            check("resources" in r and provider_names and "on_status" not in step)
            if isinstance(step["provider"],dict) and step["provider"].get("kind")=="HMAC":
                owned={name.lower() for name in provider_names}
                check(not owned & {name.lower() for name in step["headers"]}
                      and not owned & {binding["name"].lower() for binding in step["bindings"] if binding["to"]=="header"})
        if "form_check" in step:
            check("resources" in r and step["form_check"]["from"] in ids
                  and steps[ids[step["form_check"]["from"]]]["accept"]=="text/html")
        if "on_status" in step:
            check("resources" in r)
            validate_transition(steps,i)
        if "wsdl" in step:
            from .read_protocol import soap_contract
            check("resources" in r and step["method"]=="POST")
            soap_contract(step)
        if "precondition" in step:
            spec=step["precondition"]
            status=spec["status"]
            final_post = i==len(steps)-1 and step["method"]=="POST"
            check("resources" in r and (final_post or i<len(steps)-1 and step["method"] in ("GET","HEAD"))
                  and not step["set"] and not step["bindings"] and type(status) is int
                  and not step.keys() & {"decode","on_status","provider"})
            if status==304:
                check(not final_post and set(spec)-{"reuse"}=={"status","etag"} and re.fullmatch(r'"[a-zA-Z0-9._-]{1,128}"',spec["etag"]))
                if "reuse" in spec:
                    check(spec["reuse"] in ids and not step["send"])
                    prior = steps[ids[spec["reuse"]]]
                    check(prior["method"]=="GET" and not prior["send"] and not prior["set"]
                          and not prior["bindings"] and not prior.keys() & {"precondition","provider","decode","on_status"}
                          and all(prior.get(k)==step.get(k) for k in
                                  ("url","accept","quality","headers","public_headers","response_charset","accept_ranges")))
            elif status==206:
                check(step["method"] != "HEAD")
                check(set(spec)=={"status","start","end","size","sha256"}
                      and all(type(spec[k]) is int for k in ("start","end","size"))
                      and 0<=spec["start"]<=spec["end"]<spec["size"]<=2**63-1
                      and spec["end"]-spec["start"]<r["max_bytes"]
                      and re.fullmatch("[0-9a-f]{64}",spec["sha256"]))
            else:
                check(status in (204,205) and set(spec)=={"status"})
                if final_post:
                    check(result["empty"] is True and not r["paging"] and not decoder
                          and "protocol" not in step["codec"])
        if "apq_fallback" in step:
            check("resources" in r and i==len(steps)-2 and step["apq_fallback"] is True
                  and not r["paging"] and not decoder and step["accept"]=="application/json"
                  and not step["set"] and "provider" not in step and "on_status" not in step)
            dest=steps[i+1]
            codec=step["codec"]
            spec=codec["protocol"]
            template=codec["template"]
            check(step["method"]=="POST" and codec["format"]=="json" and spec["kind"]=="graphql"
                  and isinstance(template,dict) and "query" not in template and "extensions" in template)
            check(dest==dict({k:v for k,v in step.items() if k!="apq_fallback"},
                            id=dest["id"],codec=dict(codec,template=dict(template,query=spec["document"]))))
        if "decode" in step:
            from .read_payload import media, mime
            spec=step["decode"]
            check("resources" in r and i<len(steps)-1 and step["method"] in ("GET","POST")
                  and "on_status" not in step and set(spec)=={"format","media","options"}
                  and spec["format"] in ("cbor","msgpack","protobuf","multipart","bson","json")
                  and media(mime(spec))==step["accept"])
        if "response_charset" in step:
            check("resources" in r and step["method"] in ("GET","POST")
                  and step["accept"] in ("text/html","text/plain") and "decode" not in step
                  and not (i==len(steps)-1 and decoder))
            read_fields.charset(step["response_charset"])
        if "connect_rpc" in step:
            from .read_payload import media,mime
            spec=step["connect_rpc"]
            codec=step["codec"]
            check("resources" in r and step["method"]=="POST" and codec["kind"]=="payload")
            check(type(spec) is dict and spec.get("mode") in ("unary","stream"))
            response_decoder=decoder if i==len(steps)-1 else step.get("decode")
            if spec["mode"]=="unary":
                check(set(spec)=={"mode"} and codec["format"] in ("json","protobuf"))
                expected="application/json" if codec["format"]=="json" else "application/proto"
                check(media(mime(codec))==expected and step["accept"]==expected)
                check((codec["format"]=="json" and not response_decoder) or
                      (response_decoder and response_decoder["format"]==codec["format"]))
            else:
                check(set(spec)=={"mode","response_gzip"} and type(spec["response_gzip"]) is bool
                      and codec["format"]=="connect" and response_decoder and response_decoder["format"]=="connect")
                expected="application/connect+"+("json" if codec["options"]["message"]=="json" else "proto")
                check(media(mime(codec))==expected and step["accept"]==expected
                      and response_decoder["options"]["message"]==codec["options"]["message"]
                      and response_decoder["options"]["gzip"]==spec["response_gzip"])
        if "accept_ranges" in step:
            from .source import parse_accept
            check("resources" in r and "quality" not in step)
            major,minor=step["accept"].split("/")
            ranges=parse_accept(step["accept_ranges"])
            check(any(a in ("*",major) and b in ("*",minor) and q>0 for a,b,params,q in ranges))
        if "quality" in step:
            check("resources" in r and re.fullmatch(r"0[.]\d{1,3}|1(?:[.]0{1,3})?",step["quality"],re.ASCII)
                  and float(step["quality"])>0)
        check("public_headers" not in step or "resources" in r)
        check(set(step)-{"public_headers","wire","form_check","on_status","provider","decode","apq_fallback","quality","precondition","wsdl","response_charset","accept_ranges","connect_rpc"} == set("id method url accept codec mapping headers bindings send set".split()))
        target = endpoint(step["url"], domains)
        check(ID.fullmatch(step["id"]) and step["id"] not in ids and target.hostname in origins
              and (step["accept"] in MEDIA or "decode" in step or decoder and i==len(steps)-1) and str(httpx.URL(step["url"])) == step["url"])
        check(type(step["send"]) is list and type(step["set"]) is list
              and all(len(set(step[k])) == len(step[k]) for k in ("set","send")))
        check(set(step["send"]) <= available and set(step["set"]) <= cookies.keys())
        for name in set(step["send"] + step["set"]):
            slot=read_cookies.slot(r,name)
            check(slot["origin"]==target.hostname)
            path=slot["path"]
            check(target.path == path or target.path.startswith(path.rstrip("/") + "/"))
        check(type(step["bindings"]) is list and len(step["bindings"]) <= cap["bindings"])
        check(len({(b["to"], b["name"]) for b in step["bindings"]}) == len(step["bindings"]))
        for key, value in (application_headers(step) if "resources" in r else step["headers"]).items():
            if key in step.get("public_headers", {}):
                continue
            if key=="Last-Event-ID":
                check("resources" in r and i==len(steps)-1 and decoder and decoder["format"]=="sse"
                      and "resume_after" in decoder["options"])
                options=decoder["options"]
                if "sse_mode" in options:
                    check(bool(field_value(value)) and options["resume_after"]==value)
                else:
                    check(re.fullmatch(r"0|[1-9][0-9]{0,17}",value)
                          and type(options["resume_after"]) is int and options["resume_after"]==int(value))
                continue
            if key in ("Accept-Language","Accept-Charset"):
                for item in value.split(","):
                    check(re.fullmatch(r"(?:[a-zA-Z0-9_-]+|[*])(?:; *q=(?:0(?:[.]\d{1,3})?|1(?:[.]0{1,3})?))?",item.strip(),re.ASCII))
            check(value.isascii() and value.isprintable() and (
                "resources" in r and key in ("Accept-Language","Accept-Charset","X-API-Version") and
                bool(value) or
                key == "Origin" and value == "https://" + target.netloc or
                key == "Referer" and endpoint(value, domains).netloc == target.netloc or
                key == "X-Requested-With" and value == "XMLHttpRequest" or
                key == "OData-Version" and
                (step.get("codec") or {}).get("protocol",{}).get("kind")=="odata-batch" and
                value=="4.01"))
        fields = list(step["mapping"].values())
        check(step["mapping"].keys() <= wire_filters)
        for binding in step["bindings"]:
            if "class" in binding:
                check("resources" in r and binding["class"] in ("PUBLIC","SECRET","INTERNAL"))
                if binding["class"] == "PUBLIC":
                    check(binding["source"]["kind"] in ("json","html","xml") and binding["schema"].get("enum")
                          and binding["to"]!="header")
            check(set(binding)-{"class","header_format","lifetime"} == set("from source to name ttl schema optional".split())
                  and type(binding["ttl"]) is int and 1 <= binding["ttl"] <=
                  (r["ttl"] if binding.get("lifetime")=="flow" else 120)
                  and type(binding["optional"]) is bool)
            check("lifetime" not in binding or "resources" in r and binding["lifetime"]=="flow")
            check("header_format" not in binding or
                  "resources" in r and binding["to"]=="header" and binding["header_format"]=="field-value")
            check(binding["from"] in ids and binding["source"]["kind"] != "link")
            identity=(binding["from"],repr(sorted(binding["source"].items())))
            classification=binding.get("class","SECRET")
            check(classifications.setdefault(identity,classification)==classification)
            source_step=steps[ids[binding["from"]]]
            check(urlsplit(source_step["url"]).hostname==target.hostname or binding.get("class")=="PUBLIC")
            if "precondition" in source_step:
                check("reuse" in source_step["precondition"] and binding["source"]["kind"] in
                      ("json","pointer","jsonpath","xml","text"))
            validate_source(binding["source"], source_step)
            if binding["source"]["kind"]=="html" and binding["source"].get("version")==2:
                check("resources" in r)
                submitter = binding["source"]["submitter"]
                if submitter is not None:
                    check(step.get("form_check")==dict(form=binding["source"]["form"],
                          submitter=submitter, **{"from":binding["from"]}))
            if binding["source"]["kind"]=="plain_html" and binding["source"].get("version")==2:
                check("resources" in r and binding["schema"]["type"]=="string")
            _validate(binding["schema"], _MISSING, "json", [128])
            name = binding["name"]
            if binding["to"] == "body":
                fields.append(name)
            elif binding["to"] == "header":
                check(name in TOKEN_HEADERS and not binding["optional"])
            else:
                # A public, pre-approved exact query is the only allowed URL binding.
                check(binding["to"] == "query" and binding["source"]["kind"] in ("json", "html", "xml")
                      and not binding["optional"] and binding["schema"].get("enum") ==
                      [one(parse_qs(target.query, strict_parsing=True)[name])])
        if i == len(steps)-1:
            check(step["mapping"].keys() == wire_filters)
        if i == len(steps)-1 and r["paging"]:
            paging = r["paging"]
            if paging.get("version")==2:
                read_paging.validate(paging,r,result,step)
                if paging["source"]["kind"]=="page_info":
                    check(paging["kind"]=="cursor")
                if not read_paging.get_page_enabled(r):
                    validate_source(paging["source"],step)
                    fields.append(paging["field"])
            elif read_destination.enabled(r):
                read_destination.validate(r,step,domains)
                if paging["source"]!={"kind":"http_link"}:
                    validate_source(paging["source"],step)
            elif paging["kind"]=="next_url":
                check("resources" in r and set(paging)=={"kind","approved","source","key"}
                      and paging["key"] in result["fields"].values())
                urls=paging["approved"]
                check(type(urls) is list and len(set(urls))==len(urls)==r["pages"] and urls[0]==step["url"])
                for url in urls:
                    dest=endpoint(url,domains)
                    check((dest.netloc,dest.path)==(target.netloc,target.path))
                if paging["source"]!={"kind":"http_link"}:
                    validate_source(paging["source"],step)
                check(not any(b["to"]=="query" for b in step["bindings"]))
            else:
                if paging["kind"]=="keyset":
                    check("resources" in r and set(paging)=={"kind","field","key","source","start","order"}
                          and paging["key"] in result["fields"].values() and paging["order"] in ("asc","desc")
                          and type(paging["start"]) is int and 0<=paging["start"]<2**63)
                else:
                    check(set(paging) == {"kind", "field", "source"} and paging["kind"] in ("page", "offset", "cursor"))
                if paging["source"]["kind"]=="page_info":
                    check(paging["kind"]=="cursor" and "resources" in r
                          and step["codec"]["kind"]=="payload")
                validate_source(paging["source"], step)
                fields.append(paging["field"])
        codec = step["codec"]
        if step["method"] in ("HEAD","OPTIONS"):
            check("resources" in r and codec is None and not fields and not step["bindings"]
                  and not step["set"] and not step["send"])
        elif step["method"] == "GET":
            if i==len(steps)-1 and read_paging.get_page_enabled(r):
                check(codec is None and fields==list(step["mapping"].values())
                      and not any(b["to"] in ("query","body") for b in step["bindings"]))
            else:
                check(codec is None and not fields)
        else:
            check(step["method"] == "POST" and codec and len(set(fields)) == len(fields))
            schema = codec["schema"]
            check(schema["type"] == "object" and set(fields) == schema["properties"].keys())
            extended = codec["kind"] in ("ordered","payload")
            if extended:
                check("resources" in r and schema["additionalProperties"] is False)
                read_fields.validate_schema(schema,cap["depth"])
                read_fields.validate_fields(codec,fields,cap)
            else:
                _validate(schema, _MISSING, codec["kind"], [1024])
            for key, name in step["mapping"].items():
                spec = schema["properties"][name]
                if extended:
                    check(read_fields.schema_validator(schema).evolve(schema=spec).is_valid(r["filters"][key]))
                else:
                    _validate(spec, r["filters"][key], codec["kind"], [1024], 1)
                if key == "sort":
                    check("enum" in spec)
            if codec.get("format")=="multipart" and any(
                    isinstance(member,dict) for member in codec.get("options",{}).get("targets",[])):
                # Inner request host and canonical origin-form path must be
                # inside the same approved origin, not a tunnel to another host.
                check("resources" in r)
                for member in codec["options"]["targets"]:
                    check(type(member) is dict and member["host"]==target.netloc
                          and member["target"].startswith("/") and not member["target"].startswith("//"))
                    inner=endpoint("https://"+member["host"]+member["target"],domains)
                    check(inner.netloc==target.netloc)
            if decoder and "http_ids" in decoder["options"] and i==len(steps)-1:
                check(decoder["format"]==codec["format"]=="multipart"
                      and all(x["media"]=="application/http" for x in codec["template"])
                      and decoder["options"]["http_ids"]==[x["headers"]["Content-ID"] for x in codec["template"]])
            if codec.get("format","").startswith("thrift-") and "schema" in codec["options"]:
                from .read_thrift import validate as validate_thrift
                opts = codec["options"]
                validate_thrift(opts, cap)
                check(i==len(steps)-1 and codec["kind"]=="payload" and "protocol" not in codec
                      and codec["template"]["method"]==opts["schema"]["method"]
                      and decoder==dict(format=codec["format"],media=codec["media"],options=opts))
            from . import read_legacy
            if codec.get("format") in read_legacy.MEDIA:
                check(i == len(steps)-1 and codec["kind"] == "payload"
                      and "protocol" not in codec and decoder
                      and codec["template"]["method"] == codec["options"]["method"])
                read_legacy.validate(codec, decoder, cap)
            elif decoder and i == len(steps)-1:
                check(decoder["format"] not in read_legacy.MEDIA)
            if codec.get("format")=="framed":
                from .read_payload import manifest
                cfg=manifest(codec["options"])
                if cfg["version"]==2:
                    check(i==len(steps)-1 and decoder and decoder["format"]=="framed"
                          and decoder["options"]==codec["options"] and result["fields"]==cfg["projection"]
                          and cfg["transport"]==step.get("wire",{}).get("version","default"))
            if codec.get("protocol",{}).get("subscription") is True:
                check(codec["protocol"]["kind"]=="graphql" and i==len(steps)-1 and not r["paging"]
                      and decoder==dict(format="sse",media="text/event-stream",options={"subscription":True}))
            if codec.get("protocol",{}).get("kind")=="flight-get":
                check(i==len(steps)-1 and codec["format"]=="grpc" and decoder["format"]=="grpc"
                      and codec["options"]["message"]==decoder["options"]["message"]=="protobuf"
                      and step["accept"]=="application/grpc" and
                      urlsplit(step["url"]).path=="/arrow.flight.protocol.FlightService/DoGet")
            metadata(step)
            # R2 performs actual materialization inside the admitted context.
            # Do not repeat an expensive legacy-size encoding in unguarded
            # structural validation. The Host still verifies static bodies.
            if extended and "resource_policy_v1" not in r and not step["bindings"] and not (i==len(steps)-1 and r["paging"]):
                encoded = encode_step(r,step,{v:r["filters"][k] for k,v in step["mapping"].items()})
                check(len(encoded[0]) <= r["max_request_bytes"])
        ids[step["id"]] = i
        available.update(k for k in step["set"] if read_cookies.mode(read_cookies.slot(r,k)) != "ignore")
    check(steps[-1]["method"] == "POST" or read_paging.get_page_enabled(r) or document_get(r)
          or ("resources" in r and steps[-1]["method"]=="GET"
              and stateless_read_terminal(r,steps[-1],len(steps)-1)))
    if decoder and "resume_after" in decoder["options"]:
        check("Last-Event-ID" in application_headers(steps[-1]) and not r["paging"])
    if not r["paging"]:
        check(r["paging"] is None and r["pages"] == 1)
    validate_profile({k:v for k,v in result.items() if k!="decoder"},
                     "application/json" if decoder else steps[-1]["accept"],r.get("resources"))


def _associated(tag, form):
    if tag.has_attr("form"):
        return bool(form.get("id")) and tag["form"] == form["id"]
    return tag.find_parent("form") is form


def _disabled(tag):
    return tag.has_attr("disabled") or any(
        not any(legend is parent for parent in tag.parents)
        for fs in tag.find_parents("fieldset", disabled=True)
        for legend in [fs.find("legend", recursive=False)])


def _static_controls(doc, source, form):
    """Extract observed static control values, not a simulated browser.

    The caller selects the exact submitter; verify_form separately authorizes
    its method/action/encoding. File/password controls and browser-calculated
    values without an observed value are not acquired.
    """
    values = []
    attr = source["attr"]
    submitter = source["submitter"]
    if submitter is not None:
        selected = one(doc.find_all(["input","button"], id=submitter))
        check(_associated(selected,form) and not _disabled(selected)
              and selected.get("type","submit" if selected.name=="button" else "text").lower()
                  in ("submit","image"))
    else:
        selected = None

    for tag in doc.find_all(["input","select","textarea","button"], attrs={"name":source["name"]}):
        if not _associated(tag,form) or _disabled(tag) or tag.find_parent("datalist") is not None:
            continue
        if tag.name == "select":
            choices = tag.find_all("option")
            selected_options = [o for o in choices if o.has_attr("selected")]
            if not tag.has_attr("multiple"):
                # The last explicitly selected option wins in a single select.
                selected_options = selected_options[-1:]
                try:
                    size = int(tag.get("size","1"))
                except ValueError:
                    size = 1
                if not selected_options and size <= 1:
                    selected_options = [o for o in choices if not o.has_attr("disabled")
                                        and not o.find_parent("optgroup",disabled=True)][:1]
            if attr=="submit":
                continue
            for option in selected_options:
                if option.has_attr("disabled") or option.find_parent("optgroup",disabled=True):
                    continue
                text = re.sub(r"[\t\n\f\r ]+", " ", option.get_text()).strip(" ")
                if attr=="data-code":
                    check(option.has_attr(attr))
                values.append(option.get("label",text) if attr=="label" else option.get(attr,text))
            continue
        if tag.name=="textarea":
            if attr=="submit":
                continue
            if attr=="data-code":
                check(tag.has_attr(attr))
                values.append(tag[attr])
            else:
                value=tag.get_text()
                # HTML tokenizer ignores the first LF directly after textarea.
                values.append(value[1:] if value.startswith("\n") else value)
            continue
        kind=tag.get("type","submit" if tag.name=="button" else "text").lower()
        if tag.name=="button":
            if kind not in ("submit","reset","button"):
                kind="submit"
        else:
            known={"hidden","text","search","tel","url","email","password","date","month",
                   "week","time","datetime-local","number","range","color","checkbox","radio",
                   "file","submit","image","reset","button"}
            if kind not in known:
                kind="text"
        if kind in ("button","reset","image"):
            # Image coordinates use the already approved coordinate mapping,
            # never an invented value here.
            continue
        if kind=="submit" and (tag is not selected or attr!="submit"):
            continue
        if kind!="submit" and attr=="submit":
            continue
        if kind in ("password","file"):
            raise ControlFailure("FIELD_INVALID")
        if kind in ("checkbox","radio") and not tag.has_attr("checked"):
            continue
        if attr=="data-code":
            check(tag.has_attr(attr))
            values.append(tag[attr])
        else:
            # Range and color have browser-computed defaults; do not guess.
            if kind in ("range","color") and not tag.has_attr("value"):
                raise ControlFailure("FIELD_MISSING")
            values.append(tag.get("value","on" if kind in ("checkbox","radio") else ""))
    return values


def controls(doc, source):
    forms = [f for f in doc.find_all("form") if source["form"] in (f.get("id"), f.get("name"))]
    if len(forms) != 1:
        raise ControlFailure("FORM_AMBIGUOUS" if forms else "FORM_NOT_FOUND")
    form = forms[0]
    if source.get("version")==2:
        return _static_controls(doc,source,form)
    values = []
    attr = source["attr"]
    for tag in doc.find_all(["input", "select", "textarea", "button"], attrs={"name": source["name"]}):
        if tag.has_attr("form"):
            if not form.get("id") or tag["form"] != form["id"]:
                continue
        elif tag.find_parent("form") is not form:
            continue
        if tag.has_attr("disabled") or any(
                not any(legend is parent for parent in tag.parents)
                for fs in tag.find_parents("fieldset", disabled=True)
                for legend in [fs.find("legend", recursive=False)]):
            continue
        kind = tag.get("type", "submit" if tag.name == "button" else "text").lower()
        check(kind in ("text", "hidden", "checkbox", "radio", "submit", "number", "search"))
        if (kind == "submit") != (attr == "submit"):
            continue
        if kind in ("checkbox", "radio") and not tag.has_attr("checked"):
            continue
        if tag.name == "select":
            choices = tag.find_all("option")
            selected = [o for o in choices if o.has_attr("selected")]
            if not tag.has_attr("multiple"):
                check(len(selected) <= 1)
                if not selected and tag.get("size", "1") == "1":
                    selected = [o for o in choices if not o.has_attr("disabled")
                                and not o.find_parent("optgroup", disabled=True)][:1]
            for option in selected:
                if option.has_attr("disabled") or option.find_parent("optgroup", disabled=True):
                    continue
                check(attr != "data-code" or option.has_attr(attr))
                text = option.get_text(strip=True)
                values.append(option.get("label", text) if attr == "label" else option.get(attr, text))
        elif attr == "data-code":
            check(tag.has_attr(attr))
            values.append(tag[attr])
        elif tag.name == "textarea":
            values.append(tag.get_text())
        else:
            values.append(tag.get("value", "on" if kind in ("checkbox", "radio") else ""))
    return values


def _compiled_xpath(source):
    """Pinned XPath 1.0, with namespace context but no custom extensions.

    The parsed document has already passed the inert XML parser. XPath itself
    cannot fetch external documents; EXSLT regex extensions are disabled.
    """
    from lxml import etree
    check(isinstance(source["selector"], str) and isinstance(source["namespaces"], dict)
          and all(isinstance(k, str) and k and isinstance(v, str) and v
                  for k,v in source["namespaces"].items()))
    try:
        return etree.XPath(source["selector"], namespaces=source["namespaces"],
                           smart_strings=False, regexp=False, extensions={})
    except (etree.XPathError, ValueError, TypeError):
        raise ValueError("invalid_read_flow") from None


def extract(source, doc, headers, changed):
    kind = source["kind"]
    if kind=="xpath":
        if source.get("version") == 2:
            from lxml import etree
            from xml.etree import ElementTree
            # Reuse the already validated inert tree; no parse of a new source,
            # no external resolver and no DTD expansion.
            if not isinstance(doc, etree._Element):
                doc = etree.fromstring(ElementTree.tostring(doc, encoding="utf-8"),
                    parser=etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
            try:
                result = _compiled_xpath(source)(doc)
            except etree.XPathError:
                raise ValueError("invalid_read_flow") from None
            return [scalar(node) for node in result] if isinstance(result, list) else [result]
        return [scalar(one(doc.findall(source["selector"])))]
    if kind=="css":
        if source.get("version") == 2:
            # BeautifulSoup normally tokenizes attributes such as class and rel.
            # When the exact parsed HTML is available, retain the attribute's
            # original string rather than guessing it from the token list.
            from bs4 import BeautifulSoup
            if isinstance(getattr(doc, "_read_exact", None), str):
                doc = BeautifulSoup(doc._read_exact, "html.parser", multi_valued_attributes=None)
            values = []
            for node in doc.select(source["selector"]):
                value = node.get(source["attr"].lower())
                if value is None:
                    raise ControlFailure("FIELD_MISSING")
                check(isinstance(value, str))
                values.append(value)
            return values
        return [one(doc.select(source["selector"]))[source["attr"]]]
    if kind=="decoded":
        return [locate(doc,source["path"])]
    if kind=="jsonpath":
        import jsonpath_rfc9535
        return [node.value for node in jsonpath_rfc9535.find(source["query"],doc)]
    if kind=="pointer":
        from jsonpointer import resolve_pointer
        return [resolve_pointer(doc,source["pointer"])]
    if kind=="state":
        from .read_codec import strict_loads
        tag=one(doc.find_all("script",id=source["id"],type="application/json"))
        check(not tag.has_attr("src"))
        return [locate(strict_loads(tag.get_text().encode()),source["path"])]
    if kind=="attribute":
        return [one(doc.find_all(id=source["id"]))[source["name"]]]
    if kind=="meta":
        return [one(doc.find_all("meta",attrs={"name":source["name"]}))["content"]]
    if kind == "plain_html":
        value = doc._read_exact
        if len(value) != source["length"]:
            raise ControlFailure("TOKEN_LENGTH")
        if source.get("version")==2:
            # Exact observed text and approved schema determine the body
            # value; header wire syntax is checked separately.
            return [value]
        if not re.fullmatch(r"[a-zA-Z0-9._~+/=-]+",value):
            raise ControlFailure("TOKEN_FORMAT")
        return [value]
    if kind == "link":
        links = doc.find_all("a", id=source["id"])
        if not links:
            return []
        link = one(links)
        check(link.get("href") == source["url"] and link.has_attr("data-next"))
        return [link["data-next"]]
    if kind == "html":
        return controls(doc, source)
    if kind == "cookie":
        return [changed[source["name"]]]
    if kind == "header":
        return headers.get_list(source["name"])
    if kind == "text":
        return [doc]
    path = source["path"]
    if kind == "json" and path and isinstance(parent := locate(doc, path[:-1]), dict) and path[-1] not in parent:
        return []
    return [scalar(locate(doc, path))]


def representation_bytes(rule, step, fields, request_limit=None, stage_budget=None):
    if step["codec"]["kind"] in ("ordered","payload"):
        cap=read_fields.limits(rule)
        if "wsdl" not in step:
            representation_limit=(stage_budget.policy["step_limits"][step["id"]]["representation_bytes"]
                                  if stage_budget is not None else rule["max_request_bytes"])
            cap={**cap,"request":min(cap["request"],representation_limit)}
            if "wire" not in step:
                cap={**cap,"request":min(cap["request"],rule["max_request_bytes"])}
                if request_limit is not None:cap={**cap,"request":min(cap["request"],request_limit)}
        return read_fields.encode(step["codec"], fields, cap)
    return encode_read(step["codec"], fields)


def encode_step(rule,step,fields,request_limit=None,stage_budget=None):
    if stage_budget is not None and stage_budget.checkpoint:stage_budget.checkpoint()
    body,mime,extra=representation_bytes(rule,step,fields,request_limit,stage_budget)
    codec=step["codec"] or {}
    if "protocol" in codec:
        from .read_payload import unpack
        from .read_protocol import validate_request
        request=unpack(codec["format"],body,codec["options"],protocol=codec["protocol"])
        validate_request(request,codec["protocol"])
        if codec["protocol"].get("kind")=="odata-batch":
            check(codec["protocol"].get("version")=="4.01"
                  and step["headers"].get("OData-Version")=="4.01"
                  and (codec["format"]=="json" and mime=="application/json"
                       or codec["format"]=="multipart" and mime.startswith("multipart/mixed")))
    if "wsdl" in step:
        from .read_protocol import address_soap
        body=address_soap(body,step)
    if stage_budget is not None:
        policy=stage_budget.policy["step_limits"][step["id"]]
        check(len(body)<=policy["representation_bytes"])
        stage_budget.observe_returned(body,"request representation")
        if stage_budget.checkpoint:stage_budget.checkpoint()
    if "precondition" in step or "connect_rpc" in step:
        # Protocol metadata is required even on the ordinary HTTP transport.
        # The Host computes these same fields independently.
        extra.update(metadata(step)[1])
    if "wire" in step:
        from .read_wire import encode
        if stage_budget is None:check(len(body)<=rule["max_request_bytes"])
        final_limit=rule["max_request_bytes"]
        if request_limit is not None:
            final_limit=min(final_limit,request_limit)
        body=encode(body,step["wire"]["request"],limit=final_limit,
                    checkpoint=stage_budget.checkpoint if stage_budget is not None else None,
                    stage_limits=policy["encode_intermediate_bytes"] if stage_budget is not None else None,
                    stage_budget=stage_budget)
        mime,extra=metadata(step)
    return body,mime,extra


def request_parts(rule, step, stored, page, expires, jar, request_limit=None, stage_budget=None):
    fields = {v: rule["filters"][k] for k, v in step["mapping"].items()}
    extra = application_headers(step) if "resources" in rule else step["headers"].copy()
    for b in step["bindings"]:
        key = (step["id"], b["to"], b["name"])
        if b["optional"] and key not in stored:
            continue
        value, until = stored[key]
        expires = min(expires, until)
        if b["to"] == "body":
            fields[b["name"]] = value
        elif b["to"] == "header":
            if b.get("header_format")=="field-value":
                check(bool(field_value(value)))
            else:
                check(isinstance(value, str) and VALUE.fullmatch(value))
            extra[b["name"]] = value
    if step["send"]:
        cookie,expires=read_cookies.outgoing(rule,step,jar,expires)
        if cookie:
            extra["Cookie"]=cookie
    if step["method"] in ("GET","HEAD","OPTIONS"):
        return None, None, extra | metadata(step)[1], expires
    if (rule["paging"] and rule["paging"].get("version")==2
            and step["id"]==rule["steps"][-1]["id"]):
        paging=rule["paging"]
        if page is not None or paging["field"] in step["codec"]["schema"].get("required",[]):
            fields[paging["field"]]=page
        elif paging["kind"]=="cursor":
            # The existing contract permits a missing initial cursor when its
            # field is optional. Remove only the direct JSON template member
            # that binds that cursor; do not emit a guessed null value.
            template=step["codec"].get("template")
            check(type(template) is dict)
            omitted=[name for name,value in template.items()
                     if isinstance(value,dict) and value=={"$field":paging["field"]}]
            check(len(omitted)==1)
            step=dict(step)
            step["codec"]=dict(step["codec"],template={k:v for k,v in template.items() if k!=omitted[0]})
    elif (rule["paging"] and rule["paging"]["source"]["kind"]=="page_info"
            and step["id"]==rule["steps"][-1]["id"]):
        fields[rule["paging"]["field"]] = page
    elif page is not None and rule["paging"]["kind"]!="next_url":
        key = rule["paging"]["field"]
        spec = step["codec"]["schema"]["properties"][key]
        fields[key] = page if spec["type"] == "integer" else str(page)
    body, mime, headers = encode_step(rule, step, fields, request_limit, stage_budget)
    check(len(body) <= rule["max_request_bytes"])
    if request_limit is not None:
        check(len(body)<=request_limit)
    return body, mime, extra | headers, expires


def capture(rule, step, doc, headers, changed, stored, secrets, now):
    for dest in rule["steps"]:
        if dest.get("form_check",{}).get("from")==step["id"]:
            verify_form(doc,step["url"],dest,dest["form_check"])
        for b in dest["bindings"]:
            if b["from"] != step["id"]:
                continue
            try:
                values = extract(b["source"], doc, headers, changed)
            except ControlFailure as exc:
                raise ControlFailure(exc.control,b["name"]) from None
            if not values and b["optional"]:
                continue
            schema = b["schema"]
            if schema["type"] != "array" and len(values) != 1:
                raise ControlFailure("FIELD_AMBIGUOUS" if values else "FIELD_MISSING", b["name"])
            multivalue = (b["source"]["kind"] in ("html","header","jsonpath") or
                          b["source"]["kind"] in ("css","xpath") and b["source"].get("version") == 2)
            value = values if schema["type"] == "array" and multivalue else one(values)
            _validate(schema, value, "json", [128])
            if b["to"] != "query" and b.get("class") != "PUBLIC":
                for v in value if isinstance(value, list) else [value]:
                    check(isinstance(v, (str, int, float, bool)))
                    if v != "":
                        secrets.add(str(v))
            stored[dest["id"], b["to"], b["name"]] = value, now + b["ttl"]


def next_links(lines):
    """RFC 8288 link-values. Keep quoted separators and URI commas intact."""
    from email.message import Message
    links = []
    for line in lines:
        start = 0
        inside = quote = escape = False
        for i, ch in enumerate(line + ","):
            if escape:
                escape = False
            elif quote:
                if ch == "\\":
                    escape = True
                elif ch == '"':
                    quote = False
            elif inside:
                check(ch != "<")
                inside = ch != ">"
            elif ch == '"':
                quote = True
            elif ch == "<":
                inside = True
            elif ch == ",":
                part = line[start:i].strip()
                start = i+1
                target, end, params = part.partition(">")
                check(end and target.startswith("<") and len(target)>1 and
                      (not params.strip() or params.lstrip().startswith(";")))
                message = Message()
                message["Content-Type"] = "text/plain" + params
                pairs = message.get_params()[1:]
                rel = [v for k,v in pairs if k=="rel"]
                check(len(rel)<=1)
                if rel and "next" in rel[0].lower().split():
                    check(not any(k=="anchor" for k,v in pairs))
                    links.append(target[1:])
        check(not (inside or quote or escape))
    return links


def run_plan(client, session, run, rule, expires, limit, detail, incremental_consumer=None,
             resume_checkpoint=None, rebuild_steps=None, delivery_mode=False):
    from .read_flow import dispatch
    from .models import response
    from . import read_checkpoint

    check(type(limit) is int and 0 < limit <= read_fields.limits(rule)["records"])
    def now():
        return client._clock().timestamp()

    expires = min(expires, now() + rule["ttl"])
    stored, secrets, seen = {}, set(), set()
    reusable = {}
    requested = {s["precondition"]["reuse"] for s in rule["steps"]
                 if "reuse" in s.get("precondition",{})}
    rows, sources = [], []
    public_projection_witnesses = []
    paging = rule["paging"]
    modern_paging = bool(paging and paging.get("version")==2)
    delivery_mode = delivery_mode and modern_paging
    known={} if modern_paging else set()
    page = {"offset": 0, "page": 1, "cursor": None, "next_url":None,"keyset":paging.get("start")}[paging["kind"]] if paging else None
    seen_pages=[]
    if modern_paging:
        page=paging["start"]
        if page is not None:
            seen.add(read_paging.marker(paging,page))
            seen_pages.append(page)
            if paging["kind"]=="cursor":
                secrets.add(page)
    if read_destination.enabled(rule):
        seen.add(read_destination.resolve(rule,rule["steps"][-1]["url"]))
    parent = None
    committed_pages=0
    prior_run=None
    already_committed=0
    prior_committed_count=0
    resume_parent=None
    rebuild = None
    expected_public = None
    terminal = False
    delivered_prefix = []
    committed_snapshot = []
    if rebuild_steps is not None:
        read_checkpoint.rebuild_plan(rule,rebuild_steps)
    active_checkpoint_digest=(resume_checkpoint["checkpoint"]["digest"]
                              if resume_checkpoint is not None else None)
    if resume_checkpoint is not None:
        payload=read_checkpoint.restore(resume_checkpoint,bank_id=client.profile.profile.bank_id,
                                        session_id=session,run=run,rule=rule,now=now())
        check(modern_paging and payload["seen_pages"] and payload["page"]==payload["seen_pages"][-1]
              and (payload["parent"] is not None or delivery_mode and payload["committed_pages"]==0))
        expires=min(expires,payload["expires"])
        if payload.get("rebuild_v1") is not None:
            check(rebuild_steps == payload["rebuild_v1"]["steps"])
            expected_public=payload["rebuild_v1"]["public_state_sha256"]
        page=payload["page"]
        seen_pages=payload["seen_pages"]
        seen={read_paging.marker(paging,value) for value in seen_pages}
        rows=payload["rows"]
        sources=payload["sources"]
        parent=payload["parent"]
        resume_parent=payload["parent"]
        committed_pages=payload["committed_pages"]
        prior_committed_count=len(rows)
        already_committed=(resume_checkpoint["delivered_through"] if "delivery_v1" in payload else len(rows))
        if delivery_mode:
            check("delivery_v1" in payload)
            terminal=payload["delivery_v1"]["terminal"]
            rebuild=payload.get("rebuild_v1")
            delivered_prefix=[row.copy() for row in rows[:already_committed]]
            committed_snapshot=[row.copy() for row in rows]
        prior_run=payload["run"]
        for index,row in enumerate(rows):
            identity=read_paging.identity_key(paging,row)
            check(identity not in known)
            known[identity]=index
        if paging["kind"]=="cursor":
            # A resumed generation must also protect all previously observed
            # cursor positions, not just its current position.
            secrets.update(value for value in seen_pages if value is not None)
    def verify_rows():
        if rule["result"].get("version")==2:
            from .read_projection import check_no_secrets
            check_no_secrets(rows,secrets)
        else:
            for row in rows:
                for value in row.values():
                    check(not any(v == str(value) or (len(v) >= 4 and v in str(value)) for v in secrets))

    def persist(position, positions, pages, *, finished=False):
        nonlocal active_checkpoint_digest, committed_snapshot
        verify_rows()
        check(rows[:already_committed]==delivered_prefix)
        checkpoint=read_checkpoint.make(bank_id=client.profile.profile.bank_id,session_id=session,run=run,rule=rule,
            page=position,seen_pages=positions,rows=rows,sources=sources,parent=parent,expires=expires,
            committed_pages=pages,rebuild=rebuild,delivery=dict(acknowledged=already_committed,
                offered=min(len(rows),already_committed+limit),terminal=finished))
        if not client.budget_authority.commit_read_checkpoint(session_id=session,run=run,contract=rule["contract"],
                consumed_digest=active_checkpoint_digest,checkpoint=checkpoint):
            raise SourceError("checkpoint_commit_denied")
        active_checkpoint_digest=checkpoint["digest"]
        committed_snapshot=[row.copy() for row in rows]

    jar = client._http().cookies
    status = "partial"
    buffered = delivery_mode and resume_checkpoint is not None and (terminal or len(rows)-already_committed>=limit)
    if buffered:
        if terminal and already_committed==len(rows):
            if not client.budget_authority.commit_read_checkpoint(session_id=session,run=run,contract=rule["contract"],
                    consumed_digest=active_checkpoint_digest,checkpoint=None):raise SourceError("checkpoint_commit_denied")
            status="ok"
        else:
            persist(page,seen_pages,committed_pages,finished=terminal)
            status="ok" if terminal and len(rows)-already_committed<=limit else "partial"
    if delivery_mode and not buffered:
        # Bind the current generation and acknowledgement durably even before
        # its first dispatch; a subsequent reservation must fence that record.
        persist(page,seen_pages or [page],committed_pages)
    for i in range(0 if buffered else count(rule)):
        if rebuild_steps is not None and i==len(rule["steps"])-1:
            commitment=read_checkpoint.public_state_commitment(rule,stored)
            check(expected_public is None or expected_public==commitment)
            rebuild=dict(steps=rebuild_steps,public_state_sha256=commitment)
        destination=page if read_destination.pending(rule,i) else None
        if read_paging.get_page_enabled(rule) and i>=len(rule["steps"])-1:
            destination=read_paging.get_page_url(rule,page)
        step = at(rule, i, destination)
        detail.update(component="binding", step=step["id"], http_status=None, response_type=None,
                      response_bytes=None, received=0, accepted=0, ignored=0, rejected=0)
        for binding in step["bindings"]:
            key = (step["id"],binding["to"],binding["name"])
            if key in stored and now() >= stored[key][1]:
                raise ControlFailure("BINDING_EXPIRED",binding["name"])
        detail["component"] = "cookie" if step["send"] else "request"
        position=page if i>=len(rule["steps"])-1 else None
        run_budget=getattr(client,"_read_run_budget",None)
        request_limit=None
        if run_budget is not None:
            raw_limit=step.get("wire",{}).get("raw_limit",rule["max_bytes"])
            if (run_budget.remaining("streams",1)<1 or
                    run_budget.remaining("raw",raw_limit)<raw_limit):
                raise SourceError("request_budget_exhausted")
            request_limit=run_budget.remaining("outbound",rule["max_request_bytes"])
        stage_budget=getattr(client,"_read_r2_budget",None)
        if stage_budget is not None:stage_budget.begin_step(i,step["id"])
        parts = request_parts(rule, step, stored, position, expires, jar, request_limit, stage_budget)
        check(now() < parts[-1])
        signature_commitment=None
        if "provider" in step:
            from .authorization import provider_headers
            body,mime,extra,until=parts
            kind=step["provider"]
            inject=getattr(client.budget_authority,"local_read_headers",None)
            check(callable(inject))
            scope=dict(session=session,run=run,method=step["method"],url=step["url"],
                       body=body,mime=mime,step_id=step["id"])
            if isinstance(kind,dict) and kind.get("kind")=="Message-Signature":
                from .read_signing import content_digest, validate_fields, header_commitment
                digest=content_digest(body or b"",kind["digest_algorithms"])
                accept=step.get("accept_ranges",step["accept"]+(";q="+step["quality"] if "quality" in step else ""))
                signed_extra=extra|{"Content-Digest":digest}
                request=client._read_request(step["method"],step["url"],body,mime,accept,signed_extra)
                signature_commitment=header_commitment(kind,request.headers)
                # Raw ordered fields preserve repeated-header semantics. The
                # trusted provider canonicalizes selected RFC components.
                supplied=inject(kind=kind["kind"],**scope,signature_spec=kind,
                                headers=tuple(request.headers.raw))
                check(type(supplied) is dict and set(supplied)=={"Signature-Input","Signature"})
                supplied=dict(supplied,**{"Content-Digest":digest})
                for key,value in supplied.items():request.headers[key]=value
                validate_fields(kind,request.headers,request.content,url=request.url,now=now())
            elif isinstance(kind,dict) and kind.get("kind")=="HMAC":
                owned={name.lower() for name in provider_headers(kind)}
                check(not owned & {name.lower() for name in extra})
                accept=step.get("accept_ranges",step["accept"]+(";q="+step["quality"] if "quality" in step else ""))
                request=client._read_request(step["method"],step["url"],body,mime,accept,extra)
                check(not owned & {name.lower() for name in request.headers.keys()})
                supplied=inject(kind="HMAC",**scope,signature_spec=kind,headers=tuple(request.headers.raw))
            else:
                supplied=inject(kind=kind,**scope)
            check(type(supplied) is dict and set(supplied)==set(provider_headers(kind)))
            for key,value in supplied.items():
                check(type(value) is str and value.isascii() and value.isprintable() and bool(value))
                if key=="Authorization" and isinstance(kind,str):
                    check(value.startswith(kind+" "))
                secrets.add(value)
                secrets.add(value.split(" ")[-1])
            parts=body,mime,extra|supplied,until
        streamed=[]
        protocol=(step["codec"] or {}).get("protocol")
        response_decoder=rule["result"].get("decoder") if i>=len(rule["steps"])-1 else None
        validator=None
        if (incremental_consumer is not None and response_decoder and response_decoder["format"]=="multipart"
                and response_decoder["options"].get("incremental")=="path-v2"
                and response_decoder["options"].get("stream_mode")=="json-parts-v2"):
            from .read_protocol import IncrementalGraphQLConsumer
            validator=IncrementalGraphQLConsumer(incremental_consumer)
        detail.update(component="transport", attempts=i+1)
        result, headers = dispatch(client, session, run, rule, i, parent, *parts,stream_output=streamed,
                                   destination=destination,stream_consumer=validator.feed if validator else None,
                                   signature_commitment=signature_commitment)
        if "accept_ranges" in step and result.body:
            # A negotiated alternative is not authority for an unapproved
            # decoder: the selected response still has to match this step's type.
            check(result.content_type==step["accept"])
        if validator is not None:
            validator.finish()
        detail.update(component="cookie", http_status=result.status_code, response_bytes=len(result.body),
                      response_type=result.content_type if result.content_type in MEDIA else None)
        check(now() < parts[-1])
        parent = result.sha256
        ref=result.source_ref()
        if read_destination.enabled(rule):
            # Keep the query out of public evidence, even when classified public.
            for k in ("url","requested_url"):
                ref[k]=ref[k].split("?",1)[0]
            ref["destination_commitment"]=__import__("hashlib").sha256(step["url"].encode()).hexdigest()
        if "resources" in rule and any(
                b["from"]==step["id"] and b.get("class")!="PUBLIC"
                for dest in rule["steps"] for b in dest["bindings"]):
            ref["digest_mode"]="ephemeral_salted_commitment"
        sources.append(ref)
        if stateless_read_terminal(rule,step,i):
            # The response is the last operation; incidental Set-Cookie lines
            # confer no authority. HTTPX has no automatic redirects here.
            changed = read_cookies.discard_terminal(jar,headers,detail,secrets)
        else:
            changed = read_cookies.receive(rule, step, jar, headers, detail, secrets=secrets)
        detail["component"] = "binding"
        if "on_status" in step:
            follow(step,at(rule,i+1),headers,expires-now())
            continue
        partial_range = False
        if "precondition" in step:
            spec=step["precondition"]
            if spec["status"]==304:
                check(one(headers.get_list("ETag"))==spec["etag"])
                if "reuse" in spec:
                    tag, prior_doc = reusable[spec["reuse"]]
                    check(tag == spec["etag"] and not headers.get_list("vary")
                          and "no-store" not in headers.get("cache-control","").lower())
                    capture(rule, step, prior_doc, headers, changed, stored, secrets, now())
                continue
            elif spec["status"]==206:
                check(one(headers.get_list("Content-Range"))==
                      f'bytes {spec["start"]}-{spec["end"]}/{spec["size"]}')
                check(len(result.body)==spec["end"]-spec["start"]+1 and result.sha256==spec["sha256"])
                if step["method"]!="POST":
                    continue
                partial_range = True
            elif step["method"]=="POST":
                status = "not_found"
                break
            else:
                continue
        if step["method"] in ("HEAD","OPTIONS"):
            continue
        # An empty cookie value is a valid wire value, not secret material.
        # It must not cause unrelated empty public fields to be rejected.
        secrets.update(v for v in changed.values() if v)
        secrets.update(v[1:-1] for v in changed.values()
                       if len(v) > 2 and v.startswith('"') and v.endswith('"'))
        decoder = rule["result"].get("decoder") if i>=len(rule["steps"])-1 else step.get("decode")
        protocol = (step["codec"] or {}).get("protocol")
        if decoder:
            from .read_payload import unpack
            if decoder["format"]=="multipart":
                from email.message import Message
                message=Message()
                message["Content-Type"]=headers["content-type"]
                check([v for k,v in message.get_params() if k=="boundary"]==[decoder["options"]["boundary"]])
            decoder_options=decoder["options"]
            if step.get("connect_rpc",{}).get("mode")=="stream":
                encodings=headers.get_list("connect-content-encoding")
                check(len(encodings)<=1)
                encoding=encodings[0] if encodings else "identity"
                check(encoding=="identity" or encoding=="gzip" and step["connect_rpc"]["response_gzip"])
                decoder_options=dict(decoder_options,gzip=encoding=="gzip")
            try:
                doc = streamed[0] if streamed else unpack(decoder["format"],result.body,decoder_options)
            except ValueError as exc:
                if step.get("connect_rpc",{}).get("mode")=="stream" and str(exc)=="connect_stream_error":
                    raise SourceError("connect_stream_error") from None
                raise
            if decoder["format"].startswith("thrift-") and "schema" in decoder["options"]:
                check(set(doc)=={"success"})
                doc = doc["success"] if isinstance(doc["success"], list) else [doc["success"]]
            if decoder["format"] in ("html","xhtml"):
                from bs4 import BeautifulSoup
                if decoder["format"] == "xhtml":
                    from .read_payload import xml
                    xml(result.body, {})
                dom=BeautifulSoup(doc,"html.parser")
                check(not dom.select_one('input[type="password" i],[role="alert"],[id*="captcha" i]'))
                if "selector" in decoder["options"]:
                    for inert in dom.select("script,style,template"):
                        inert.decompose()
                    entries = dom.select(decoder["options"]["selector"])
                    check(entries)
                    doc = [{"text":entry.get_text()} for entry in entries]
            if decoder["format"] in ("hex","base16","base32","base64","base64url") and decoder["options"].get("binary"):
                # The public JSON representation is base64. Check the original
                # decoded octets before projection/checkpoint, so an observed
                # secret cannot evade the existing literal-secret control merely
                # by crossing this representation boundary.
                import base64
                decoded=base64.b64decode(doc,validate=True)
                for secret in secrets:
                    marker=secret.encode("utf-8")
                    check(not (marker==decoded or len(secret)>=4 and marker in decoded))
            if not protocol and isinstance(doc,str) and decoder["format"] in ("text","html","xhtml","decimal","hex","base16","base32","base64","base64url","tlv"):
                doc=[{"text":doc}]
            if decoder["format"] in ("bytes","opaque"):
                from .read_payload import attachment
                doc=[attachment(doc,headers,decoder)]
        elif (protocol and protocol["kind"]=="rpc2" and result.status_code in (204,205)
              and result.body==b""):
            check(i==len(rule["steps"])-1 and not paging and not decoder
                  and rule["result"].get("empty") is True)
            doc = []
        elif protocol and protocol["kind"] in ("rpc1","graphql") and result.content_type=="application/json":
            from .read_codec import strict_loads
            doc = strict_loads(result.body)
        else:
            doc = document(result,rule["result"] if i>=len(rule["steps"])-1 else None)
        if step.get("apq_fallback") and isinstance(doc,dict) and set(doc)=={"errors"}:
            error=one(doc["errors"])
            check(isinstance(error.get("message"),str) and
                  error["extensions"]["code"]=="PERSISTED_QUERY_NOT_FOUND")
            continue
        partial = False
        if protocol:
            from .read_payload import unpack
            from .read_protocol import reply
            request_body = parts[0]
            if "wire" in step:
                from .read_wire import decode
                request_body=decode(request_body,step["wire"]["request"],rule["max_request_bytes"],step["wire"]["ratio"])
            request = unpack(step["codec"]["format"],request_body,step["codec"]["options"],protocol=protocol)
            if protocol["kind"]=="rpc2" and protocol.get("notification_only") is True:
                requests = request if isinstance(request,list) else [request]
                if requests and all(isinstance(item,dict) and "id" not in item for item in requests):
                    check(result.status_code in (204,205) and result.body==b"")
            if protocol["kind"]=="sparql" and result.content_type in (
                    "application/sparql-results+xml","application/sparql-results+json"):
                from .read_protocol import sparql_rows
                doc=sparql_rows(result.body,result.content_type,request)
            elif protocol["kind"]=="sparql" and decoder and decoder["format"]=="rdf":
                from rdflib.plugins.sparql.parser import parseQuery
                check(parseQuery(request)[1].name in ("ConstructQuery","DescribeQuery"))
            elif protocol["kind"]=="flight-get":
                from .read_protocol import flight_rows
                doc=flight_rows(doc,rule["resources"]["records"])
            else:
                if protocol["kind"]=="graphql" and decoder:
                    if decoder["options"].get("incremental"):
                        from .read_protocol import incremental_graphql
                        doc=incremental_graphql(doc,decoder["options"]["incremental"])
                    if protocol.get("subscription") is True:
                        check(doc and isinstance(request,dict))
                        request=[request]*len(doc)
                if (protocol["kind"] == "graphql" and rows and paging and
                        isinstance(doc,dict) and doc.get("data") is None and doc.get("errors")):
                    from .read_protocol import graphql_errors
                    graphql_errors(doc["errors"])
                    status = "partial"
                    break
                doc,partial = reply(protocol["kind"],doc,request,protocol)
        if step["id"] in requested:
            check(not headers.get_list("vary") and "no-store" not in headers.get("cache-control","").lower())
            reusable[step["id"]] = one(headers.get_list("ETag")), doc
        if i < len(rule["steps"]) - 1 and not step.get("apq_fallback"):
            check(not partial)
            capture(rule, step, doc, headers, changed, stored, secrets, now())
            continue
        detail["component"] = "projection"
        try:
            status, items = project(doc, rule["result"], "application/json" if decoder else step["accept"],rule.get("resources"))
        except ValueError as exc:
            raise ControlFailure({"duplicate_record":"RESULT_DUPLICATE",
                                  "ambiguous_read_path":"RESULT_SELECTOR"}.get(str(exc),"RESULT_SCHEMA")) from None
        # A reviewed transient HTML POST settles immediately. Reparse the
        # exact in-memory reply with the already pinned alternative HTML parser
        # before cleanup; persist only public projection counts/digests, never
        # the source DOM, tokens, cookies, or hidden input values.
        from .profile import LoadedSiteProfile
        if (isinstance(client.profile, LoadedSiteProfile) and not paging
                and step["method"] == "POST" and step["accept"] == "text/html"
                and not decoder and rule["result"].get("version") == 2
                and status in ("ok", "not_found")):
            from .read_projection import verify_public_html_projection
            public_projection_witnesses.append(verify_public_html_projection(
                doc, rule["result"], rule.get("resources"), status, items,
                result.sha256, secrets, budget=getattr(client, "_read_r2_budget", None)))
        if status == "error" and any("policy_v2" in spec for spec in rule["cookies"].values()):
            raise ControlFailure("RESULT_SCHEMA")
        if status not in ("ok", "not_found"):
            break
        selected_items=select_internal_rows(rule,items)
        if rule.get("internal_filters") and not selected_items:
            status="not_found"
        if partial or partial_range:
            if modern_paging:
                read_paging.merge(paging,rows,known,selected_items)
            else:
                rows.extend(selected_items)
            status = "partial"
            break
        next_value = None
        if paging:
            source = paging["source"]
            if source["kind"]=="http_link":
                values = next_links(headers.get_list("link"))
            elif source["kind"]=="page_count":
                values=[read_paging.page_count_next(source,doc,page,items)]
            elif source["kind"]=="page_info":
                info = locate(doc, source["path"])
                if (not isinstance(info,dict) or type(info.get("hasNextPage")) is not bool
                        or "endCursor" not in info or
                        (info["hasNextPage"] and (not isinstance(info["endCursor"],str)
                                                 or not info["endCursor"].isprintable()
                                                 or not info["endCursor"]))):
                    status = "partial"
                    break
                values = [info["endCursor"] if info["hasNextPage"] else None]
            else:
                values = extract(source, doc, headers, changed)
            if values:
                next_value = one(values)
            elif (paging["kind"]!="next_url" and source["kind"] not in ("header", "html", "link")
                  and not (modern_paging and paging.get("terminal") and not items)):
                status = "partial"
                break
            if next_value == "":
                next_value = None
            if next_value is not None and paging["kind"] == "cursor":
                check(type(next_value) is str and (modern_paging or source["kind"]=="page_info" or VALUE.fullmatch(next_value)))
                secrets.add(next_value)
        if modern_paging:
            next_value=read_paging.cursor_terminal(paging,doc,items,rows,next_value)
            next_value=read_paging.continuation(paging,page,items,next_value)
            read_paging.merge(paging,rows,known,selected_items)
            if delivery_mode:
                if next_value is None:
                    persist(page,seen_pages or [page],committed_pages+1,finished=True)
                    status="partial" if len(rows)-already_committed>limit else ("ok" if rows else status)
                    break
                marker=read_paging.marker(paging,next_value)
                status="partial"
                if marker in seen:break
                persist(next_value,[*seen_pages,next_value],committed_pages+1)
                if len(rows)-already_committed>=limit:break
                seen_pages.append(next_value);seen.add(marker);page=next_value;committed_pages+=1
                continue
            if next_value is None:
                status="ok" if rows else status
                if active_checkpoint_digest is not None:
                    if not client.budget_authority.commit_read_checkpoint(
                        session_id=session,run=run,contract=rule["contract"],
                        consumed_digest=active_checkpoint_digest,checkpoint=None):
                        raise SourceError("checkpoint_commit_denied")
                break
            marker=read_paging.marker(paging,next_value)
            status="partial"
            if marker in seen:
                break
            if len(rows)>=limit:
                break
            if (getattr(client.budget_authority,"durable_read_checkpoint_v1",False) is True
                    and callable(getattr(client.budget_authority,"commit_read_checkpoint",None))):
                checkpoint=read_checkpoint.make(
                    bank_id=client.profile.profile.bank_id,session_id=session,run=run,rule=rule,
                    page=next_value,seen_pages=[*seen_pages,next_value],rows=rows,sources=sources,
                    parent=parent,expires=expires,committed_pages=committed_pages+1,rebuild=rebuild)
                if not client.budget_authority.commit_read_checkpoint(
                        session_id=session,run=run,contract=rule["contract"],
                        consumed_digest=active_checkpoint_digest,checkpoint=checkpoint):
                    raise SourceError("checkpoint_commit_denied")
                active_checkpoint_digest=checkpoint["digest"]
            seen_pages.append(next_value)
            seen.add(marker)
            page=next_value
            committed_pages+=1
            continue
        if paging and paging["kind"]=="keyset":
            previous=page
            for item in items:
                value=item[paging["key"]]
                if isinstance(value,str):
                    check(re.fullmatch(r"0|[1-9][0-9]{0,18}",value))
                    value=int(value)
                check(type(value) is int and 0<=value<2**63)
                check(value>previous if paging["order"]=="asc" else value<previous)
                previous=value
            if next_value is not None:
                check(items and type(next_value) is int and next_value==previous)
        fresh=[]
        if paging:
            for item in selected_items:
                key=item[paging["key"]] if paging["kind"]=="next_url" else tuple(sorted(item.items()))
                if key not in known:
                    known.add(key)
                    fresh.append(item)
        if paging and rows and selected_items and not fresh:
            status = "partial"
            break
        rows.extend(fresh if paging else selected_items)
        if len(rows) > limit or len(rows) == limit and next_value is not None:
            status = "partial"
            break
        if next_value is None:
            if rows and status == "not_found":
                status = "ok"
            break
        if paging["kind"]=="next_url":
            from urllib.parse import urljoin
            if i+1==count(rule):
                status="partial"
                break
            if read_destination.enabled(rule):
                next_value=read_destination.resolve(rule,next_value)
                from urllib.parse import parse_qsl
                opaque_names={name for name,field in rule["paging"]["dynamic"]["fields"].items()
                              if field["kind"]=="opaque"}
                for name,value in parse_qsl(urlsplit(next_value).query,keep_blank_values=True):
                    # A Host-approved opaque cursor is expected to appear in the
                    # destination query. Continue checking parameter names and
                    # all non-cursor values for accidental secret disclosure.
                    parts=(name,) if name in opaque_names else (name,value)
                    check(not any(secret and (secret==part or len(secret)>=4 and secret in part)
                                  for secret in secrets for part in parts))
            else:
                check(isinstance(next_value,str) and "#" not in next_value and
                      SourceClient.canonical_url(urljoin(step["url"],next_value))==at(rule,i+1)["url"])
        elif paging["kind"] not in ("cursor","keyset"):
            if isinstance(next_value, str) and re.fullmatch("[0-9]{1,15}", next_value):
                next_value = int(next_value)
            check(type(next_value) is int and next_value == page + (1 if paging["kind"] == "page" else len(items)))
        status = "partial"
        if next_value in seen or (not items and paging["kind"]=="offset"):
            break
        seen.add(next_value)
        page = next_value
    check(now() < expires)
    if delivery_mode:
        # Never offer an uncommitted page's rows on an interrupted path.
        rows=committed_snapshot
    verify_rows()
    warnings=["incomplete_read"] if status=="partial" else []
    if resume_checkpoint is not None and resume_parent is not None:
        for source in sources:
            source.pop("continuation_v1",None)
        if sources:
            sources[-1]["continuation_v1"]={"previous_run":prior_run,
                                             "committed_records":prior_committed_count,
                                             "continued_after_parent_sha256":resume_parent}
    output_rows=rows[already_committed:] if resume_checkpoint is not None else rows
    coverage = {"public_projection_witnesses": public_projection_witnesses} if public_projection_witnesses else None
    return response(status, {"items": output_rows[:limit]}, sources=sources, freshness="live",warnings=warnings,coverage=coverage)


def verify_form(doc,origin,destination,spec):
    """Check selected submitter overrides against the already approved step."""
    from urllib.parse import urljoin
    check(set(spec)=={"form","submitter","from"})
    form=one([f for f in doc.find_all("form") if spec["form"] in (f.get("id"),f.get("name"))])
    submit=one(doc.find_all(["input","button"],id=spec["submitter"]))
    check((submit.get("form")==form.get("id") if submit.has_attr("form") else
           submit.find_parent("form") is form) and not submit.has_attr("disabled")
          and not _disabled(submit)
          and submit.get("type","submit" if submit.name=="button" else "text").lower() in ("submit","image"))
    base=doc.find("base",href=True)
    root=urljoin(origin,base["href"]) if base else origin
    action=submit.get("formaction",form.get("action"))
    target=urljoin(root,action) if action else origin
    method=submit.get("formmethod",form.get("method","get")).upper()
    encoding=submit.get("formenctype",form.get("enctype","application/x-www-form-urlencoded")).lower()
    check(SourceClient.canonical_url(target)==destination["url"] and method==destination["method"])
    if method=="POST":
        check(encoding==metadata(destination)[0].split(";")[0])
        if submit.get("type","").lower()=="image":
            coord=one([spec for spec in destination["codec"]["pairs"] if "coordinates" in spec])
            check(coord["name"]==submit.get("name",""))


def validate_transition(steps,index):
    """The next grant is always for an independently declared step."""
    check(index+1<len(steps))
    step,dest=steps[index:index+2]
    transition=step["on_status"]
    code=transition["code"]
    check(not step["set"] and step["method"] in ("GET","POST") and type(code) is int)
    if code in (429,503):
        check(set(transition)=={"code","repeat_safe","max_wait"} and transition["repeat_safe"] is True
              and type(transition["max_wait"]) is int and 0<transition["max_wait"]<=60)
        check(step["url"]==dest["url"] and step["method"]==dest["method"])
    else:
        check(set(transition)=={"code"} and code in (301,302,303,307,308))
        method="GET" if code in (301,302,303) else step["method"]
        check(dest["method"]==method)
        if urlsplit(step["url"]).hostname!=urlsplit(dest["url"]).hostname:
            check(method=="GET" and not dest["send"] and not dest["bindings"] and not dest["headers"])
    if code in (307,308,429,503):
        for key in ("codec","mapping","bindings","send","headers","wire","quality","wsdl"):
            check(step.get(key)==dest.get(key))


def follow(step,dest,headers,remaining):
    from urllib.parse import urljoin
    transition=step["on_status"]
    if transition["code"] not in (429,503):
        target=urljoin(step["url"],one(headers.get_list("location")))
        check("#" not in target and SourceClient.canonical_url(target)==dest["url"])
        return
    from email.utils import parsedate_to_datetime
    import random
    import time
    values=headers.get_list("retry-after")
    delay=0.1
    if values:
        value=one(values)
        delay=float(value) if re.fullmatch(r"[0-9]+",value) else max(0,parsedate_to_datetime(value).timestamp()-time.time())
    delay+=random.uniform(.01,.08)
    check(delay<=transition["max_wait"] and delay<remaining)
    time.sleep(delay)
