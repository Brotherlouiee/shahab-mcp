"""Named cookie slots disambiguate equal names at approved origins/paths."""
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
import httpx

from .read_flow import check,ID,VALUE


def slot(rule,key):
    spec=rule["cookies"][key]
    if isinstance(spec,str):
        return dict(name=key,path=spec,domain=None,origin=urlsplit(rule["steps"][0]["url"]).hostname,
                    http_only=False)
    return spec


def validate(rule,key,origins):
    import re
    spec=slot(rule,key)
    check(ID.fullmatch(key) and set(spec)-{"partition","same_site","legacy_tls_session"}=={"name","path","domain","origin","http_only"}
          and ID.fullmatch(spec["name"]) and spec["origin"] in origins
          and spec["domain"] in (None,spec["origin"]) and type(spec["http_only"]) is bool
          and re.fullmatch(r"/[a-zA-Z0-9_/.-]{0,255}",spec["path"]))
    check("resources" in rule or type(rule["cookies"][key]) is str)
    top=urlsplit(rule["steps"][0]["url"]).hostname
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


def matches(spec,item):
    return (item.name==spec["name"] and item.path==spec["path"]
            and item.domain.lstrip(".")==spec["origin"]
            and item.domain_specified==(spec["domain"] is not None)
            and (item.secure or (spec.get("legacy_tls_session") and item.discard
                                 and item.expires is None and not item.domain_specified))
            and not item.is_expired()
            and (not spec["http_only"] or item.has_nonstandard_attr("HttpOnly")))


def receive(rule,step,jar,headers):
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
              and slot(rule,key)["path"]==path]
        check(len(keys)==1 and keys[0] not in changed)
        key=keys[0]
        spec=slot(rule,key)
        check(partitioned==("partition" in spec))
        if "same_site" in spec:
            check(m["samesite"].lower()==spec["same_site"].lower())
        if m["samesite"]:
            check(m["samesite"].lower() in ("lax","strict","none"))
            check(m["samesite"].lower()=="none" or spec["origin"]==urlsplit(rule["steps"][0]["url"]).hostname)
        if not m["secure"]:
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
    check(changed.keys()==set(step["set"]))
    for item in jar.jar:
        check(any(matches(slot(rule,k),item) for k in rule["cookies"]))
    return {k:v for k,v in changed.items() if v is not None}


def outgoing(rule,step,jar,expires):
    req=httpx.Request(step["method"],step["url"])
    jar.set_cookie_header(req)
    sent=req.headers.get("cookie","").split("; ")
    parts=[]
    for key in step["send"]:
        spec=slot(rule,key)
        check(req.url.scheme == "https" and spec["origin"]==req.url.host)
        candidates=[c for c in jar.jar if matches(spec,c)]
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
