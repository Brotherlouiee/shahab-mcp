"""RFC 9530 digests and RFC 9421 trusted-provider boundary."""
import base64
import hashlib
import re
from datetime import datetime, timezone

_DIGESTS={"sha-256":"sha256","sha-512":"sha512"}
_KEY=r"[a-z*][a-z0-9_.*-]*"
_STRING=r'"(?:[\x20-\x21\x23-\x5b\x5d-\x7e]|\\["\\])*"'
_BYTES=r":[A-Za-z0-9+/]*={0,2}:"
_TOKEN=r"[A-Za-z*][A-Za-z0-9!#$%&'*+.^_\x60|~:/-]*"
_BARE=re.compile(rf"(?:{_STRING}|{_BYTES}|\?[01]|-?[0-9]+(?:\.[0-9]+)?|{_TOKEN})")
_K=re.compile(_KEY)
_DERIVED={"@method","@target-uri","@authority","@scheme","@request-target","@path","@query","@query-param"}


def _require(ok):
    if not ok:raise ValueError("invalid_message_signature")


def _bytes(value):
    try:raw=base64.b64decode(value[1:-1],validate=True)
    except ValueError:raise ValueError("invalid_message_signature") from None
    _require(bool(raw) and ":"+base64.b64encode(raw).decode()+":"==value)
    return raw


def _params(text,pos):
    values={}
    while text[pos:pos+1]==";":
        key=_K.match(text,pos+1)
        _require(key is not None and key.group() not in values)
        pos=key.end();raw="?1"
        if text[pos:pos+1]=="=":
            val=_BARE.match(text,pos+1)
            _require(val is not None)
            raw=val.group();pos=val.end()
            if raw.startswith(":"):_bytes(raw)
            elif re.fullmatch(r"-?\d+(?:\.\d+)?",raw):
                whole,_,decimal=raw.lstrip("-").partition(".")
                _require(len(whole)<=(12 if decimal else 15) and len(decimal)<=3)
        values[key.group()]=raw
    return values,pos


def _component(text,pos=0):
    match=re.compile(_STRING).match(text,pos)
    _require(match is not None)
    name=match.group()[1:-1]
    _require(name in _DERIVED or re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9a-z-]+",name))
    params,end=_params(text,match.end())
    if name.startswith("@"):
        if name=="@query-param":_require(set(params)=={"name"} and params["name"].startswith('"'))
        else:_require(not params)
    else:
        _require(set(params)<={"sf","key","bs"} and
                 all(params[k]=="?1" for k in ("sf","bs") if k in params) and
                 ("key" not in params or params["key"].startswith('"')) and
                 not ("bs" in params and {"sf","key"} & params.keys()))
    return name,params,end


def validate_spec(spec):
    _require(type(spec) is dict and set(spec) in (
        {"kind","digest_algorithms","label","components"},
        {"kind","digest_algorithms","label","components","parameters"}))
    _require(spec["kind"]=="Message-Signature" and type(spec["label"]) is str and re.fullmatch(_KEY,spec["label"]))
    algorithms=spec["digest_algorithms"]
    _require(type(algorithms) is list and bool(algorithms) and all(type(a) is str and a in _DIGESTS for a in algorithms)
             and len(set(algorithms))==len(algorithms))
    components=spec["components"]
    _require(type(components) is list and bool(components) and all(type(c) is str for c in components)
             and len(set(components))==len(components))
    parsed=[_component(c) for c in components]
    _require(all(end==len(c) for c,(_,_,end) in zip(components,parsed)))
    # RFC 9421 whole-field coverage (including sf/bs) or explicitly
    # selected dictionary members covering every declared digest algorithm.
    covered={params["key"][1:-1] for name,params,_ in parsed
             if name=="content-digest" and "key" in params}
    _require(any(name=="content-digest" and "key" not in params for name,params,_ in parsed)
             or set(algorithms)<=covered)
    names={name for name,_,_ in parsed}
    _require("@method" in names and ("@target-uri" in names or
             "@authority" in names and bool({"@request-target","@path"} & names)))
    parameters=spec.get("parameters",{})
    _require(type(parameters) is dict and all(type(k) is str and re.fullmatch(_KEY,k) and type(v) is str
             and _BARE.fullmatch(v) for k,v in parameters.items()))
    return spec


def content_digest(body,algorithms):
    """Hash actual HTTP content, including content coding, before transmission."""
    _require(type(body) is bytes)
    return ", ".join(f"{n}=:{base64.b64encode(hashlib.new(_DIGESTS[n],body).digest()).decode('ascii')}:"
                     for n in algorithms)


def _dictionary(text,inner):
    values={};pos=0
    while True:
        key=_K.match(text,pos)
        _require(key is not None and key.group() not in values)
        pos=key.end()
        _require(text[pos:pos+1]=="=");pos+=1
        if inner:
            _require(text[pos:pos+1]=="(");pos+=1;components=[]
            while text[pos:pos+1]!=")":
                start=pos;_,_,pos=_component(text,pos);components.append(text[start:pos])
                if text[pos:pos+1]!=")":_require(text[pos:pos+1]==" ");pos+=1
            pos+=1
            params,pos=_params(text,pos)
            _require(len(set(components))==len(components))
            values[key.group()]=components,params
        else:
            value=re.compile(_BYTES).match(text,pos)
            _require(value is not None)
            values[key.group()]=_bytes(value.group());pos=value.end()
        if pos==len(text):return values
        _require(text[pos:pos+1]==",");pos+=1
        while text[pos:pos+1]==" ":pos+=1


def validate_fields(spec,headers,body,*,url=None,now=None):
    """Core validates selection/framing; cryptography stays with trusted signer/peer."""
    validate_spec(spec)
    # The existing Host authorizes only an exact HTTPS URL. Accept RFC
    # decompositions where they commit all variable URI components; a
    # query-bearing URI also requires @query or full @request-target.
    names={_component(c)[0] for c in spec["components"]}
    if "@target-uri" not in names:
        from urllib.parse import urlsplit
        _require(url is not None and urlsplit(str(url)).scheme=="https")
        _require("@request-target" in names or "@path" in names and
                 ("?" not in str(url) or "@query" in names))
    def single(name):
        values=headers.get_list(name)
        _require(len(values)==1 and values[0].isascii() and values[0].isprintable())
        return values[0]
    _require(single("Content-Digest")==content_digest(body,spec["digest_algorithms"]))
    signatures=_dictionary(single("Signature"),False)
    inputs=_dictionary(single("Signature-Input"),True)
    _require(signatures.keys()==inputs.keys() and spec["label"] in inputs)
    components,params=inputs[spec["label"]]
    _require(components==spec["components"] and all(params.get(k)==v for k,v in spec.get("parameters",{}).items()))
    for component in components:
        name,_,_=_component(component)
        if not name.startswith("@"):_require(bool(headers.get_list(name)))
    now=datetime.now(timezone.utc).timestamp() if now is None else now
    times={}
    for key in ("created","expires"):
        if key in params:
            _require(re.fullmatch(r"-?\d+",params[key]) is not None);times[key]=int(params[key])
    _require("created" not in times or times["created"]<=now)
    _require("expires" not in times or now<times["expires"])
    _require(not times.keys()>={"created","expires"} or times["created"]<=times["expires"])


def header_commitment(spec,headers):
    """Ephemeral commitment to exact selected raw field lines, never an audit value."""
    digest=hashlib.sha256()
    for component in spec["components"]:
        name,_,_=_component(component)
        if name.startswith("@"):continue
        raw_name=name.encode("ascii")
        values=[value for key,value in headers.raw if key.lower()==raw_name]
        _require(bool(values))
        # Length framing keeps repeated physical lines distinct; RFC 9421
        # component serialization remains the trusted provider's job.
        for value in (component.encode("ascii"),str(len(values)).encode("ascii"),*values):
            digest.update(len(value).to_bytes(8,"big"));digest.update(value)
    return digest.hexdigest()
