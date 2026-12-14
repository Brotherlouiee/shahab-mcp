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
    check(ID.fullmatch(key) and set(spec)=={"name","path","domain","origin","http_only"}
          and ID.fullmatch(spec["name"]) and spec["origin"] in origins
          and spec["domain"] in (None,spec["origin"]) and type(spec["http_only"]) is bool
          and re.fullmatch(r"/[a-zA-Z0-9_/.-]{0,255}",spec["path"]))
    check("resources" in rule or type(rule["cookies"][key]) is str)


def matches(spec,item):
    return (item.name==spec["name"] and item.path==spec["path"]
            and item.domain.lstrip(".")==spec["origin"]
            and item.domain_specified==(spec["domain"] is not None)
            and item.secure and not item.is_expired()
            and (not spec["http_only"] or item.has_nonstandard_attr("HttpOnly")))


def receive(rule,step,jar,headers):
    changed={}
    for raw in headers.get_list("set-cookie"):
        check(len(raw)<=4096)
        parsed=SimpleCookie(raw)
        check(len(parsed)==1)
        name,m=next(iter(parsed.items()))
        keys=[key for key in step["set"] if slot(rule,key)["name"]==name
              and slot(rule,key)["path"]==m["path"]]
        check(len(keys)==1 and keys[0] not in changed)
        key=keys[0]
        spec=slot(rule,key)
        check(m["secure"] and (m["domain"].lower().lstrip(".") or None)==spec["domain"]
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
        check(spec["origin"]==req.url.host)
        candidates=[c for c in jar.jar if matches(spec,c)]
        check(len(candidates)==1)
        cookie=candidates[0]
        pair=cookie.name+"="+cookie.value
        check(pair in sent)
        parts.append(pair)
        expires=min(expires,cookie.expires or expires)
    return "; ".join(parts),expires
