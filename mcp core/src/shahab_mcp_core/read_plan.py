"""Policy v3. A finite list of public reads followed by a bounded final page step."""
from http.cookies import SimpleCookie
import re
from urllib.parse import parse_qs, urlsplit

import httpx

from .read_codec import _validate, _MISSING, _xml, encode_read
from . import read_fields
from .read_flow import MEDIA, ID, VALUE, check, endpoint
from .read_result import document, locate, one, project, scalar, validate_profile
from .source import SourceClient

TOKEN_HEADERS = {"X-CSRF-Token", "X-XSRF-Token", "X-Request-Token"}
SOURCES = {"pointer":{"pointer"}, "meta":{"name"}, "state":{"id","path"}, "attribute":{"id","name"},
           "plain_html": {"length"}, "html": {"form", "name", "attr"}, "header": {"name"}, "cookie": {"name"},
           "json": {"path"}, "xml": {"path"}, "text": set(), "link": {"id", "url"}}
TYPES = {"pointer":{"application/json"},"meta":{"text/html"},"state":{"text/html"},"attribute":{"text/html"},
         "plain_html": {"text/html"}, "link": {"text/html"}, "html": {"text/html"}, "json": {"application/json"}, "text": {"text/plain"},
         "xml": {"application/xml", "application/soap+xml", "text/xml"}}


def count(rule):
    return len(rule["steps"]) - 1 + rule["pages"]


def at(rule, index):
    check(0 <= index < count(rule))
    return rule["steps"][min(index, len(rule["steps"]) - 1)]


def validate_source(source, step):
    kind = source["kind"]
    check(set(source) == {"kind"} | SOURCES[kind] and step["accept"] in TYPES.get(kind, MEDIA))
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
        check(0 < len(source["form"]) <= 128 and 0 < len(source["name"]) <= 128
              and source["attr"] in ("value", "label", "data-code", "submit"))
    if kind == "header":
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
        check(re.fullmatch(r"[A-Za-z0-9_-]{12,70}", codec["boundary"]))
        return "multipart/form-data; boundary=" + codec["boundary"], {}
    if kind in ("xml", "soap11", "soap12"):
        return _xml(codec, [])[1:]
    return {"json": "application/json", "form": "application/x-www-form-urlencoded"}[kind], {}


def metadata(step):
    mime,extra=representation(step)
    codec=step["codec"] or {}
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


def validate_plan(r, domains, limit):
    cap = read_fields.limits(r)
    check(set(r)-{"resources"} == set("operation contract effect evidence expires max_bytes max_request_bytes "
                        "filters steps pages paging cookies ttl result pairs".split()))
    check(ID.fullmatch(r["operation"]) and ID.fullmatch(r["contract"])
          and r["effect"] == "public_read_only" and r["evidence"].strip())
    for key, maximum in (("ttl", 300), ("max_bytes", min(20_000_000, limit)),
                         ("max_request_bytes", cap["request"]), ("pages", cap["pages"])):
        check(type(r[key]) is int and 1 <= r[key] <= maximum)
    steps, cookies = r["steps"], r["cookies"]
    check(type(cookies) is dict and type(r["pairs"]) is list)
    check(type(steps) is list and 1 <= len(steps) <= cap["steps"] and len(cookies) <= cap["cookies"]
          and count(r) * r["max_bytes"] <= 20_000_000)
    origin = endpoint(steps[0]["url"], domains)
    for name, path in cookies.items():
        check(ID.fullmatch(name) and re.fullmatch(r"/[a-zA-Z0-9_/.-]{0,255}", path))
    check(isinstance(r["filters"], dict) and len(r["filters"]) <= cap["fields"]
          and all(ID.fullmatch(k) for k in r["filters"]) and len(r["pairs"]) <= 32)
    for pair in r["pairs"]:
        check(set(pair) == {"parent", "child", "allowed"} and 0 < len(pair["allowed"]) <= 512
              and [r["filters"][pair["parent"]], r["filters"][pair["child"]]] in pair["allowed"])
    ids, available = {}, set()
    result = r["result"]
    decoder = result.get("decoder")
    if decoder:
        from .read_payload import media, mime
        check("resources" in r and set(decoder)=={"format","media","options"}
              and media(mime(decoder))==steps[-1]["accept"])
    for i, step in enumerate(steps):
        if "wire" in step:
            from .read_wire import validate
            check("resources" in r and step["method"]=="POST")
            validate(step["wire"])
        if "form_check" in step:
            check("resources" in r and step["form_check"]["from"] in ids
                  and steps[ids[step["form_check"]["from"]]]["accept"]=="text/html")
        check(set(step)-{"wire","form_check"} == set("id method url accept codec mapping headers bindings send set".split()))
        target = endpoint(step["url"], domains)
        check(ID.fullmatch(step["id"]) and step["id"] not in ids and target.netloc == origin.netloc
              and (step["accept"] in MEDIA or decoder and i==len(steps)-1) and str(httpx.URL(step["url"])) == step["url"])
        check(type(step["send"]) is list and type(step["set"]) is list
              and all(len(set(step[k])) == len(step[k]) for k in ("set","send")))
        check(set(step["send"]) <= available and set(step["set"]) <= cookies.keys())
        for name in set(step["send"] + step["set"]):
            path = cookies[name]
            check(target.path == path or target.path.startswith(path.rstrip("/") + "/"))
        check(type(step["bindings"]) is list and len(step["bindings"]) <= cap["bindings"])
        check(len({(b["to"], b["name"]) for b in step["bindings"]}) == len(step["bindings"]))
        for key, value in step["headers"].items():
            check(value.isascii() and value.isprintable() and (
                "resources" in r and key in ("Accept-Language","Accept-Charset","X-API-Version") and
                0 < len(value) <= 512 or
                key == "Origin" and value == "https://" + origin.netloc or
                key == "Referer" and endpoint(value, domains).netloc == origin.netloc or
                key == "X-Requested-With" and value == "XMLHttpRequest"))
        fields = list(step["mapping"].values())
        check(step["mapping"].keys() <= r["filters"].keys())
        for binding in step["bindings"]:
            if "class" in binding:
                check("resources" in r and binding["class"] in ("PUBLIC","SECRET","INTERNAL"))
                if binding["class"] == "PUBLIC":
                    check(binding["source"]["kind"] in ("json","html","xml") and binding["schema"].get("enum"))
            check(set(binding)-{"class"} == set("from source to name ttl schema optional".split())
                  and type(binding["ttl"]) is int and 1 <= binding["ttl"] <= 120
                  and type(binding["optional"]) is bool)
            check(binding["from"] in ids and binding["source"]["kind"] != "link")
            validate_source(binding["source"], steps[ids[binding["from"]]])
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
            check(step["mapping"].keys() == r["filters"].keys())
        if i == len(steps)-1 and r["paging"]:
            paging = r["paging"]
            check(set(paging) == {"kind", "field", "source"} and paging["kind"] in ("page", "offset", "cursor"))
            validate_source(paging["source"], step)
            fields.append(paging["field"])
        codec = step["codec"]
        if step["method"] == "GET":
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
                    check(read_fields.Draft202012Validator(spec).is_valid(r["filters"][key]))
                else:
                    _validate(spec, r["filters"][key], codec["kind"], [1024], 1)
                if key == "sort":
                    check("enum" in spec)
            metadata(step)
            if extended and not step["bindings"] and not (i==len(steps)-1 and r["paging"]):
                encoded = encode_step(r,step,{v:r["filters"][k] for k,v in step["mapping"].items()})
                check(len(encoded[0]) <= r["max_request_bytes"])
        ids[step["id"]] = i
        available.update(step["set"])
    check(steps[-1]["method"] == "POST")
    if not r["paging"]:
        check(r["paging"] is None and r["pages"] == 1)
    validate_profile({k:v for k,v in result.items() if k!="decoder"},
                     "application/json" if decoder else steps[-1]["accept"],r.get("resources"))


def controls(doc, source):
    form = one([f for f in doc.find_all("form") if source["form"] in (f.get("id"), f.get("name"))])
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


def extract(source, doc, headers, changed):
    kind = source["kind"]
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
        check(len(value)==source["length"] and re.fullmatch(r"[a-zA-Z0-9._~+/=-]+",value))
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


def receive_cookies(rule, step, jar, headers):
    changed = {}
    for raw in headers.get_list("set-cookie"):
        check(len(raw) <= 4096)
        parsed = SimpleCookie(raw)
        name = one(list(parsed))
        m = parsed[name]
        check(name in step["set"] and name not in changed and not m["domain"] and m["secure"]
              and m["path"] == rule["cookies"][name] and VALUE.fullmatch(m.value))
        changed[name] = m.value
    check(changed.keys() == set(step["set"]))
    for cookie in jar.jar:
        check(cookie.name in rule["cookies"] and cookie.path == rule["cookies"][cookie.name]
              and not cookie.domain_specified and cookie.secure and not cookie.is_expired())
    for name, value in changed.items():
        check(jar.get(name) == value)
    return changed


def representation_bytes(rule, step, fields):
    if step["codec"]["kind"] in ("ordered","payload"):
        return read_fields.encode(step["codec"], fields, read_fields.limits(rule))
    return encode_read(step["codec"], fields)


def encode_step(rule,step,fields):
    body,mime,extra=representation_bytes(rule,step,fields)
    if "wire" in step:
        from .read_wire import encode
        check(len(body)<=rule["max_request_bytes"])
        body=encode(body,step["wire"]["request"])
        mime,extra=metadata(step)
    return body,mime,extra


def request_parts(rule, step, stored, page, expires, jar):
    fields = {v: rule["filters"][k] for k, v in step["mapping"].items()}
    extra = step["headers"].copy()
    for b in step["bindings"]:
        key = (step["id"], b["to"], b["name"])
        if b["optional"] and key not in stored:
            continue
        value, until = stored[key]
        expires = min(expires, until)
        if b["to"] == "body":
            fields[b["name"]] = value
        elif b["to"] == "header":
            check(isinstance(value, str) and VALUE.fullmatch(value))
            extra[b["name"]] = value
    if step["send"]:
        req = httpx.Request(step["method"], step["url"])
        jar.set_cookie_header(req)
        selected = SimpleCookie(req.headers.get("cookie", ""))
        parts = []
        for name in step["send"]:
            cookie = one([c for c in jar.jar if c.name == name])
            check(not cookie.is_expired() and selected[name].value == cookie.value)
            expires = min(expires, cookie.expires or expires)
            parts.append(name + "=" + cookie.value)
        extra["Cookie"] = "; ".join(parts)
    if step["method"] == "GET":
        return None, None, extra, expires
    if page is not None:
        key = rule["paging"]["field"]
        spec = step["codec"]["schema"]["properties"][key]
        fields[key] = page if spec["type"] == "integer" else str(page)
    body, mime, headers = encode_step(rule, step, fields)
    check(len(body) <= rule["max_request_bytes"])
    return body, mime, extra | headers, expires


def capture(rule, step, doc, headers, changed, stored, secrets, now):
    for dest in rule["steps"]:
        if dest.get("form_check",{}).get("from")==step["id"]:
            verify_form(doc,step["url"],dest,dest["form_check"])
        for b in dest["bindings"]:
            if b["from"] != step["id"]:
                continue
            values = extract(b["source"], doc, headers, changed)
            if not values and b["optional"]:
                continue
            schema = b["schema"]
            value = values if schema["type"] == "array" and b["source"]["kind"] == "html" else one(values)
            _validate(schema, value, "json", [128])
            if b["to"] != "query" and b.get("class") != "PUBLIC":
                for v in value if isinstance(value, list) else [value]:
                    check(isinstance(v, (str, int, float, bool)))
                    if v != "":
                        secrets.add(str(v))
            stored[dest["id"], b["to"], b["name"]] = value, now + b["ttl"]


def run_plan(client, session, run, rule, expires, limit):
    from .read_flow import dispatch
    from .models import response

    check(type(limit) is int and limit > 0)
    limit = min(limit, read_fields.limits(rule)["records"])
    def now():
        return client._clock().timestamp()

    expires = min(expires, now() + rule["ttl"])
    stored, secrets, seen = {}, set(), set()
    rows, sources = [], []
    known=set()
    paging = rule["paging"]
    page = {"offset": 0, "page": 1, "cursor": None}[paging["kind"]] if paging else None
    parent = None
    jar = client._http().cookies
    status = "partial"
    for i in range(count(rule)):
        step = at(rule, i)
        parts = request_parts(rule, step, stored, page, expires, jar)
        check(now() < parts[-1])
        result, headers = dispatch(client, session, run, rule, i, parent, *parts)
        check(now() < parts[-1])
        parent = result.sha256
        sources.append(result.source_ref())
        changed = receive_cookies(rule, step, jar, headers)
        secrets.update(changed.values())
        decoder = rule["result"].get("decoder") if i>=len(rule["steps"])-1 else None
        protocol = (step["codec"] or {}).get("protocol")
        if decoder:
            from .read_payload import unpack
            doc = unpack(decoder["format"],result.body,decoder["options"])
        elif protocol and protocol["kind"] in ("rpc1","graphql") and result.content_type=="application/json":
            from .read_codec import strict_loads
            doc = strict_loads(result.body)
        else:
            doc = document(result)
        partial = False
        if protocol:
            from .read_payload import unpack
            from .read_protocol import reply
            request_body = parts[0]
            if "wire" in step:
                from .read_wire import decode
                request_body=decode(request_body,step["wire"]["request"],rule["max_request_bytes"],step["wire"]["ratio"])
            request = unpack(step["codec"]["format"],request_body,step["codec"]["options"])
            doc,partial = reply(protocol["kind"],doc,request)
        if i < len(rule["steps"]) - 1:
            check(not partial)
            capture(rule, step, doc, headers, changed, stored, secrets, now())
            continue
        status, items = project(doc, rule["result"], "application/json" if decoder else step["accept"],rule.get("resources"))
        if status not in ("ok", "not_found"):
            break
        if partial:
            rows.extend(items)
            status = "partial"
            break
        next_value = None
        if paging:
            source = paging["source"]
            values = extract(source, doc, headers, changed)
            if values:
                next_value = one(values)
            elif source["kind"] not in ("header", "html", "link"):
                status = "partial"
                break
            if next_value == "":
                next_value = None
            if next_value is not None and paging["kind"] == "cursor":
                check(type(next_value) is str and VALUE.fullmatch(next_value))
                secrets.add(next_value)
        fresh=[]
        for item in items:
            key=tuple(sorted(item.items()))
            if key not in known:
                known.add(key)
                fresh.append(item)
        if rows and not fresh:
            status = "partial"
            break
        rows.extend(fresh if paging else items)
        if len(rows) > limit or len(rows) == limit and next_value is not None:
            status = "partial"
            break
        if next_value is None:
            break
        if paging["kind"] != "cursor":
            if isinstance(next_value, str) and re.fullmatch("[0-9]{1,15}", next_value):
                next_value = int(next_value)
            check(type(next_value) is int and next_value == page + (1 if paging["kind"] == "page" else len(items)))
        status = "partial"
        if not items or next_value in seen:
            break
        seen.add(next_value)
        page = next_value
    check(now() < expires)
    for row in rows:
        for value in row.values():
            check(not any(v == str(value) or (len(v) >= 4 and v in str(value)) for v in secrets))
    warnings=["incomplete_read"] if status=="partial" else []
    return response(status, {"items": rows[:limit]}, sources=sources, freshness="live",warnings=warnings)


def verify_form(doc,origin,destination,spec):
    """Check selected submitter overrides against the already approved step."""
    from urllib.parse import urljoin
    check(set(spec)=={"form","submitter","from"})
    form=one([f for f in doc.find_all("form") if spec["form"] in (f.get("id"),f.get("name"))])
    submit=one(doc.find_all(["input","button"],id=spec["submitter"]))
    check((submit.get("form")==form.get("id") if submit.has_attr("form") else
           submit.find_parent("form") is form) and not submit.has_attr("disabled")
          and not submit.find_parent("fieldset",disabled=True)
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
