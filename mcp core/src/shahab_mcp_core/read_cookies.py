"""Named cookie slots disambiguate equal names at approved origins/paths."""
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
import httpx
import re
from email.utils import parsedate_to_datetime
import time

from .read_flow import check,ID,VALUE,ControlFailure


def slot(rule,key):
    spec=rule["cookies"][key]
    if isinstance(spec,str):
        return dict(name=key,path=spec,domain=None,origin=urlsplit(rule["steps"][0]["url"]).hostname,
                    http_only=False)
    return spec


def validate(rule,key,origins):
    spec=slot(rule,key)
    check(ID.fullmatch(key) and set(spec)-{"partition","same_site","legacy_tls_session","policy_v2"}=={"name","path","domain","origin","http_only"}
          and ID.fullmatch(spec["name"]) and spec["origin"] in origins
          and spec["domain"] in (None,spec["origin"]) and type(spec["http_only"]) is bool
          and re.fullmatch(r"/[a-zA-Z0-9_/.-]{0,255}",spec["path"]))
    check("resources" in rule or type(rule["cookies"][key]) is str)
    top=urlsplit(rule["steps"][0]["url"]).hostname
    if "policy_v2" in spec:
        policy = spec["policy_v2"]
        check(type(policy) is dict and set(policy) == {"mode", "secure", "persistent"})
        check("legacy_tls_session" not in spec and policy["mode"] in ("required", "optional", "ignore"))
        check(type(policy["secure"]) is bool and type(policy["persistent"]) is bool)
        if not policy["secure"]:
            check("partition" not in spec and spec.get("same_site") != "None"
                  and not spec["name"].lower().startswith(("__host-", "__secure-", "__http-")))
        if spec["name"].lower().startswith("__host-"):
            check(spec["path"] == "/" and spec["domain"] is None)
        if spec["name"].lower().startswith(("__http-", "__host-http-")):
            check(spec["http_only"])
    if "legacy_tls_session" in spec:
        check(spec["legacy_tls_session"] is True and spec["domain"] is None
              and "partition" not in spec and spec.get("same_site") != "None"
              and not spec["name"].lower().startswith(("__host-", "__secure-", "__http-")))
    if "partition" in spec:
        check(spec["partition"]==top)
    if "same_site" in spec:
        check(spec["same_site"] in ("Strict","Lax","None"))
        check(spec["origin"]==top or spec["same_site"]=="None")
    if spec["name"].startswith("__Host-"):
        check(spec["path"]=="/" and spec["domain"] is None)


def mode(spec):
    return spec.get("policy_v2", {}).get("mode", "required")


def identity(spec, item):
    return (item.name == spec["name"] and item.path == spec["path"]
            and item.domain.lstrip(".") == spec["origin"]
            and item.domain_specified == (spec["domain"] is not None))


def matches(spec,item):
    if "policy_v2" in spec:
        policy = spec["policy_v2"]
        return (identity(spec, item) and mode(spec) != "ignore"
                and item.secure == policy["secure"]
                and (item.expires is not None) == policy["persistent"]
                and not item.is_expired())
    return (item.name==spec["name"] and item.path==spec["path"]
            and item.domain.lstrip(".")==spec["origin"]
            and item.domain_specified==(spec["domain"] is not None)
            and (item.secure or (spec.get("legacy_tls_session") and item.discard
                                 and item.expires is None and not item.domain_specified))
            and not item.is_expired()
            and (not spec["http_only"] or item.has_nonstandard_attr("HttpOnly")))


def receive(rule,step,jar,headers,detail=None):
    if detail is None:
        detail = {}
    detail.update(received=len(headers.get_list("set-cookie")), accepted=0, ignored=0, rejected=0)
    try:
        return classify(rule, step, jar, headers, detail)
    except Exception:
        # HTTPX has already extracted the response into this flow's private jar.
        detail["rejected"] = detail["received"] - detail["accepted"] - detail["ignored"]
        jar.clear()
        raise


def classify(rule, step, jar, headers, detail):
    changed={}
    for raw in headers.get_list("set-cookie"):
        check(len(raw)<=4096)
        # SimpleCookie in 3.12 does not recognize the flag. Only the exact bare
        # attribute is removed for parsing. The HTTPX jar remains per-flow.
        value,*attrs=raw.split(";")
        flags=[field.strip().lower() for field in attrs]
        names=[field.partition("=")[0].strip() for field in flags if field]
        check(len(names)==len(set(names)))
        partitioned="partitioned" in flags
        check("partitioned" not in names or partitioned)
        parsed=SimpleCookie(";".join([value]+[a for a in attrs if a.strip().lower()!="partitioned"]))
        check(len(parsed)==1)
        name,m=next(iter(parsed.items()))
        # RFC 6265 5.1.4 uses the request path, excluding the query.
        path=m["path"] or (urlsplit(step["url"]).path.rpartition("/")[0] or "/")
        keys=[key for key in step["set"] if slot(rule,key)["name"]==name
              and slot(rule,key)["path"]==path
              and slot(rule,key)["domain"] == (m["domain"].lower().lstrip(".") or None)]
        if not keys:
            named = [slot(rule,k) for k in step["set"] if slot(rule,k)["name"]==name]
            if not named:
                raise ControlFailure("COOKIE_UNEXPECTED")
            if not any(spec["path"] == path for spec in named):
                raise ControlFailure("COOKIE_PATH_MISMATCH")
            raise ControlFailure("COOKIE_DOMAIN_MISMATCH")
        check(len(keys)==1 and keys[0] not in changed)
        key=keys[0]
        spec=slot(rule,key)
        check(partitioned==("partition" in spec))
        if "same_site" in spec:
            check(m["samesite"].lower()==spec["same_site"].lower())
        if m["samesite"]:
            check(m["samesite"].lower() in ("lax","strict","none"))
            check(m["samesite"].lower()=="none" or spec["origin"]==urlsplit(rule["steps"][0]["url"]).hostname)
        if "policy_v2" in spec:
            policy = spec["policy_v2"]
            target = urlsplit(step["url"])
            check(target.scheme == "https" and target.hostname == spec["origin"])
            check(not m["domain"].startswith("..") and ("domain" not in names or m["domain"]))
            check(all(flag in ("secure", "httponly", "partitioned") or
                      flag.partition("=")[0] not in ("secure", "httponly", "partitioned")
                      for flag in flags))
            if (bool(m["secure"]) != policy["secure"] or bool(m["httponly"]) != spec["http_only"]
                    or m["samesite"].lower() != spec.get("same_site", "").lower()):
                raise ControlFailure("COOKIE_SECURITY_ATTRIBUTE_MISMATCH",key)
            if name.lower().startswith("__host-"):
                check(m["path"] == "/")
            items = [c for c in jar.jar if identity(spec, c)]
            deleted = False
            if "max-age" in names:
                check(re.fullmatch(r"-?[0-9]+", m["max-age"]))
                deleted = int(m["max-age"]) <= 0
            elif "expires" in names:
                expiry = parsedate_to_datetime(m["expires"])
                check(expiry.tzinfo is not None)
                deleted = expiry.timestamp() <= time.time()
            if deleted:
                check(not items)
                changed[key] = None
                detail["ignored"] += 1
                continue
            check(bool({"max-age", "expires"}.intersection(names)) == policy["persistent"])
            check(len(items) == 1 and items[0].value == m.value and VALUE.fullmatch(m.value))
            if mode(spec) == "ignore":
                item = items[0]
                jar.jar.clear(item.domain, item.path, item.name)
                changed[key] = None
                detail["ignored"] += 1
                continue
        elif not m["secure"]:
            target = urlsplit(step["url"])
            check(spec.get("legacy_tls_session") and target.scheme == "https"
                  and target.hostname == spec["origin"] and not partitioned
                  and not {"domain", "max-age", "expires"}.intersection(names)
                  and m["samesite"].lower() != "none")
        check((m["domain"].lower().lstrip(".") or None)==spec["domain"]
              and (not spec["http_only"] or m["httponly"]))
        if m["max-age"]=="0" and "resources" in rule:
            check(not any(matches(spec,c) for c in jar.jar))
            changed[key]=None
        else:
            check(VALUE.fullmatch(m.value) and any(matches(spec,c) and c.value==m.value for c in jar.jar))
            changed[key]=m.value
            detail["accepted"] += 1
    for key in step["set"]:
        if key not in changed and mode(slot(rule,key)) == "required":
            raise ControlFailure("COOKIE_REQUIRED_MISSING",key)
    for item in jar.jar:
        check(any(matches(slot(rule,k),item) for k in rule["cookies"]))
    return {k:v for k,v in changed.items() if v is not None}


def outgoing(rule,step,jar,expires):
    req=httpx.Request(step["method"],step["url"])
    expired = {key for key in step["send"] if any(
        identity(slot(rule,key),item) and item.is_expired() for item in jar.jar)}
    jar.set_cookie_header(req)
    sent=req.headers.get("cookie","").split("; ")
    parts=[]
    for key in step["send"]:
        spec=slot(rule,key)
        check(req.url.scheme == "https" and spec["origin"]==req.url.host)
        candidates=[c for c in jar.jar if matches(spec,c)]
        if not candidates and mode(spec) == "optional":
            continue
        if not candidates:
            raise ControlFailure("COOKIE_EXPIRED" if key in expired else "COOKIE_REQUIRED_MISSING",key)
        check(len(candidates)==1)
        cookie=candidates[0]
        # A different slot can contribute identical bytes to the jar header.
        path=req.url.raw_path.partition(b"?")[0].decode("ascii")
        scope=cookie.path
        check(path==scope or path.startswith(scope if scope.endswith("/") else scope+"/"))
        pair=cookie.name+"="+cookie.value
        check(pair in sent)
        parts.append(pair)
        expires=min(expires,cookie.expires or expires)
    return "; ".join(parts),expires
