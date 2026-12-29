"""Named cookie slots disambiguate equal names at approved origins/paths."""
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
import httpx
import re
from email.utils import parsedate_to_datetime
import time

from .read_flow import check,ID,VALUE,ControlFailure

# RFC 6265 §§4.1.1, 5.2, 5.1.4; names on the wire are not internal slot IDs.
# The historical policy is intentionally left unchanged. These grammars apply
# to explicit policy_v2 slots and never grant a new name/domain/path.
COOKIE_NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", re.ASCII)
_COOKIE_OCTETS = r"[\x21\x23-\x2b\x2d-\x3a\x3c-\x5b\x5d-\x7e]*"
COOKIE_VALUE = re.compile(r'(?:' + _COOKIE_OCTETS + r'|"' + _COOKIE_OCTETS + r'")', re.ASCII)
COOKIE_PATH = re.compile(r"/[\x20-\x3a\x3c-\x7e]*", re.ASCII)
_BOOLEAN_ATTRIBUTES = frozenset(("secure", "httponly", "partitioned"))
_VALUE_ATTRIBUTES = frozenset(("domain", "path", "max-age", "expires", "samesite"))
# http.cookiejar can assign legacy RFC 2965 meanings to these attributes.
# They are not benign RFC 6265 extensions in this transport implementation.
_LEGACY_TRANSPORT_ATTRIBUTES = frozenset(("version", "port", "discard", "comment", "commenturl"))


def _v2_parse(raw):
    """Parse only the Set-Cookie grammar needed for an independently scoped slot.

    Equal known attributes are idempotent; conflicting or malformed known
    attributes fail closed. Unknown extensions do not create cookie slots.
    The actual library jar must independently agree on wire value and scope.
    """
    check(all(c == "\t" or "\x20" <= c <= "\x7e" for c in raw))
    pair, *attrs = raw.split(";")
    name, equal, value = pair.strip(" \t").partition("=")
    check(equal and COOKIE_NAME.fullmatch(name) and COOKIE_VALUE.fullmatch(value))
    seen = {}
    m = {key: "" for key in _BOOLEAN_ATTRIBUTES | _VALUE_ATTRIBUTES}
    for attr in attrs:
        attr = attr.strip(" \t")
        if not attr:
            continue
        key, sep, val = attr.partition("=")
        key = key.strip(" \t").lower()
        val = val.strip(" \t")
        check(COOKIE_NAME.fullmatch(key) and key not in _LEGACY_TRANSPORT_ATTRIBUTES)
        if key in _BOOLEAN_ATTRIBUTES:
            check(not sep)
            canonical = True
        elif key in _VALUE_ATTRIBUTES:
            check(sep and val)
            # Do not silently normalize a change of path, expiry or value.
            canonical = val.lower() if key in ("domain", "samesite") else val
            if key == "path":
                check(COOKIE_PATH.fullmatch(val))
            if key == "domain":
                check(not val.startswith(".."))
        else:
            # Unknown extension attributes have no authority over slot scope,
            # lifetime or downstream dispatch. The raw header is not replayed.
            continue
        check(key not in seen or seen[key] == canonical)
        seen[key] = canonical
        m[key] = canonical
    return name, value, m, set(seen), bool(m["partitioned"])


def _legacy_parse(raw):
    # Preserve the historical strict parser, including duplicate rejection.
    value, *attrs = raw.split(";")
    flags = [field.strip().lower() for field in attrs]
    names = [field.partition("=")[0].strip() for field in flags if field]
    check(len(names) == len(set(names)))
    partitioned = "partitioned" in flags
    check("partitioned" not in names or partitioned)
    parsed = SimpleCookie(";".join([value]+[a for a in attrs if a.strip().lower()!="partitioned"]))
    check(len(parsed)==1)
    name, m = next(iter(parsed.items()))
    return name, m.value, m, set(names), partitioned




def slot(rule,key):
    spec=rule["cookies"][key]
    if isinstance(spec,str):
        return dict(name=key,path=spec,domain=None,origin=urlsplit(rule["steps"][0]["url"]).hostname,
                    http_only=False)
    return spec


def _discard_parent_domain(spec):
    """Recognize only a declared, discard-only immediate-parent cookie.

    No ancestor scope is granted for storage, binding or outbound replay.
    """
    policy = spec.get("policy_v2")
    origin = spec.get("origin")
    parent = origin.partition(".")[2] if isinstance(origin, str) else ""
    return (type(policy) is dict and policy.get("mode") == "ignore"
            and bool(parent) and "." in parent and spec.get("domain") == parent)


def validate(rule,key,origins):
    spec=slot(rule,key)
    check(ID.fullmatch(key) and set(spec)-{"partition","same_site","legacy_tls_session","policy_v2"}=={"name","path","domain","origin","http_only"}
          and spec["origin"] in origins
          and (spec["domain"] in (None,spec["origin"]) or _discard_parent_domain(spec))
          and type(spec["http_only"]) is bool)
    if "policy_v2" in spec:
        check(isinstance(spec["name"], str) and COOKIE_NAME.fullmatch(spec["name"])
              and isinstance(spec["path"], str) and COOKIE_PATH.fullmatch(spec["path"]))
    else:
        check(ID.fullmatch(spec["name"]) and re.fullmatch(r"/[a-zA-Z0-9_/.-]{0,255}",spec["path"]))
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
            and item.domain.lstrip(".") == (spec["domain"] if _discard_parent_domain(spec) else spec["origin"])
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


def discard_terminal(jar,headers,detail,secrets):
    """Discard response-only cookies; guard their values against output disclosure.

    This is not a cookie slot, authorization or state transition. The caller
    proves a stateless terminal explicitly read-only step before invoking it. Physical
    repetition is harmless because no value is accepted or replayed.
    """
    values=headers.get_list("set-cookie")
    try:
        for raw in values:
            _,sep,value=raw.partition(";")[0].partition("=")
            if sep and value.strip():
                value=value.strip()
                secrets.add(value)
                if len(value)>2 and value.startswith('"') and value.endswith('"'):
                    secrets.add(value[1:-1])
        for item in jar.jar:
            if item.value:secrets.add(item.value)
    finally:
        jar.clear()
    detail.update(received=len(values),accepted=0,ignored=len(values),rejected=0)
    return {}


def receive(rule,step,jar,headers,detail=None,*,secrets=None):
    if detail is None:
        detail = {}
    detail.update(received=len(headers.get_list("set-cookie")), accepted=0, ignored=0, rejected=0)
    try:
        return classify(rule, step, jar, headers, detail, secrets=secrets)
    except Exception:
        # HTTPX has already extracted the response into this flow's private jar.
        detail["rejected"] = detail["received"] - detail["accepted"] - detail["ignored"]
        jar.clear()
        raise


def classify(rule, step, jar, headers, detail, *, secrets=None):
    changed={}
    for raw in headers.get_list("set-cookie"):
        check(len(raw)<=4096)
        wire_name = raw.split(";", 1)[0].strip(" \t").partition("=")[0]
        modern = any(slot(rule, k)["name"] == wire_name and "policy_v2" in slot(rule, k)
                     for k in step["set"])
        name, cookie_value, m, names, partitioned = (_v2_parse(raw) if modern else _legacy_parse(raw))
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
        if modern and "policy_v2" not in spec:
            # A modern slot at another path must not broaden a historical slot.
            legacy_name, legacy_value, legacy_m, legacy_names, legacy_partitioned = _legacy_parse(raw)
            check(legacy_name == name and legacy_value == cookie_value and
                  (legacy_m["path"] or (urlsplit(step["url"]).path.rpartition("/")[0] or "/")) == path and
                  (legacy_m["domain"].lower().lstrip(".") or None) == spec["domain"])
            cookie_value, m, names, partitioned = legacy_value, legacy_m, legacy_names, legacy_partitioned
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
            if (bool(m["secure"]) != policy["secure"] or bool(m["httponly"]) != spec["http_only"]
                    or m["samesite"].lower() != spec.get("same_site", "").lower()):
                raise ControlFailure("COOKIE_SECURITY_ATTRIBUTE_MISMATCH",key)
            if name.lower().startswith("__host-"):
                check(m["path"] == "/")
            items = [c for c in jar.jar if identity(spec, c)]
            if mode(spec) == "ignore" and secrets is not None and cookie_value:
                secrets.add(cookie_value)
                if len(cookie_value) > 2 and cookie_value.startswith('"') and cookie_value.endswith('"'):
                    secrets.add(cookie_value[1:-1])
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
            check(len(items) == 1 and items[0].value == cookie_value
                  and COOKIE_VALUE.fullmatch(cookie_value)
                  and items[0].secure == policy["secure"]
                  and (items[0].expires is not None) == policy["persistent"]
                  and items[0].version == 0 and not items[0].port_specified)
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
            validator = COOKIE_VALUE if "policy_v2" in spec else VALUE
            check(validator.fullmatch(cookie_value) and any(matches(spec,c) and c.value==cookie_value for c in jar.jar))
            changed[key]=cookie_value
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
        check(req.url.scheme == "https" and spec["origin"]==req.url.host and mode(spec) != "ignore")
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
