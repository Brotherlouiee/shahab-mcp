"""One isolated candidate call per approval. The stable runner never imports this file."""
import argparse
import asyncio
from contextlib import asynccontextmanager, suppress
import importlib.metadata as md
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import zipfile

def _worker():
    import sys, socket, hashlib, json, logging
    logging.getLogger("httpx").setLevel(logging.WARNING)
    from pathlib import Path
    scripts, mailbox, profile, pins, mode, scenario = sys.argv[2:]
    if mode=="fixture":
        def offline(event,args):
            if (event=="socket.connect" and args[1][0] in ("127.0.0.1","::1")
                    and sys._getframe(1).f_code is socket._fallback_socketpair.__code__):
                return
            if event in ("socket.connect","socket.getaddrinfo","socket.sendto"):
                raise PermissionError("offline")
        sys.addaudithook(offline)
    for path,pin in json.loads(pins).items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=pin:
            raise ValueError("pin mismatch")
    sys.path.insert(0,scripts)
    from shahab_mcp_core.adapter import GenericBankAdapter
    from shahab_mcp_core.server import run_stdio
    from shahab_mcp_core.source import SourceClient
    from shahab_mcp_core.profile import load_profile, load_site_profile, LoadedSiteProfile
    from test_host_authority import Provider
    provider=Provider(mailbox)
    policy=json.loads((Path(profile).parent/"policy.json").read_bytes())
    loaded=(load_site_profile if policy.get("discovery_scope",{}).get("mode")=="reviewed_public_post" else load_profile)(profile)
    from shahab_mcp_core.models import response
    from shahab_mcp_core.source import SourceError
    from run_post_candidate import selection, full_record_limit, signing_binding, bind_signer
    rule=policy["reads"][0]
    if any("provider" in step for step in rule["steps"]):
        binding=signing_binding(Path(profile).parent,rule)
        if mode!="approved" or str(Path(profile).parent/"signing.json") not in json.loads(pins) or str(binding["key_file"]) not in json.loads(pins):
            raise ValueError("unapproved credential binding")
        bind_signer(provider,binding,rule)
    durable_path=Path(profile).parent/"durable.json"
    durable=json.loads(durable_path.read_bytes()) if str(durable_path) in json.loads(pins) else None
    expected=selection(rule, None if durable is None else durable["delivery_limit"])
    class Sample(GenericBankAdapter):
        def call(self,tool_name,arguments):
            if tool_name!=rule["operation"] or tool_name not in self.tool_names:
                return response("blocked")
            spec,=[x for x in self.tool_specs if x.name==tool_name]
            defaults={k:v for k,_,v,_ in spec.fields if v is not ...}
            actual=defaults|arguments
            # MCP SDK materializes defaults. Only an omitted/null delivery
            # count resolves to the already approved full record budget.
            # An explicitly different count/argument is still outside this
            # exact reviewed action; do not broaden that authority.
            if "limit" in expected and arguments.get("limit") is None:
                actual["limit"]=expected["limit"]
            if actual!=(defaults|expected):
                return response("blocked")
            try:
                return self._read_contract(tool_name,rule["filters"],limit=actual.get("limit",full_record_limit(rule)))
            except SourceError as exc:
                error={"code":exc.code,"message":"read rejected","diagnostic_json":json.dumps(getattr(exc,"diagnostic",{}))}
                if type(exc.status_code) is int:error["http_status"]=str(exc.status_code)
                return response("blocked",error=error)
    transport=None
    if mode=="fixture":
        import httpx
        sys.path.insert(0,str(Path(scripts).parent/"tests_candidate"))
        from r01_fixture import reply
        page=0
        def observe(req):
            nonlocal page
            if scenario=="owner-branches":
                from owner_branch_peer import respond
                return respond(req)
            if scenario.startswith("legacy-"):
                from legacy_peer import respond
                return respond(scenario[7:], req)
            if scenario:
                from unified_stdio import observe_case
                return observe_case(scenario,req)
            if req.url.path=="/search":
                page+=1
            return reply(req,page)
        transport=httpx.MockTransport(observe)
    elif mode!="approved":
        raise ValueError("mode")
    source=SourceClient(loaded,transport=transport)
    if isinstance(loaded, LoadedSiteProfile):
        from shahab_mcp_core.contracts import TOOLS
        tool_specs=tuple(spec for spec in TOOLS if spec.name==rule["operation"])
        adapter=Sample(loaded,client=source,tool_specs=tool_specs,authorization_provider=provider)
    else:
        adapter=Sample(loaded,client=source,authorization_provider=provider)
    if durable is not None:adapter.session_id=durable["binding"]["session"]
    run_stdio(loaded,adapter=adapter,authorization_provider=provider)


if __name__=="__main__" and sys.argv[1:2]==["--worker"]:
    _worker()
    raise SystemExit(0)


HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import post_candidate as candidate
import test_host_authority as host
from test_host_authority import require, digest
from shahab_mcp_core.profile import load_profile, load_site_profile
from shahab_mcp_core.read_codec import strict_loads

ROOT = HERE.parents[1]
KINDS = ("json", "form", "multipart", "xml")
# A Latin square varies the output independently of the input codec.
CASES = [(kind, fmt, ("multi","single","consecutive","form")[(i-j)%4])
         for i,kind in enumerate(KINDS) for j,fmt in enumerate(KINDS)]


def verify(version, wheel, manifest, lock):
    import shahab_mcp_core as core
    require(sys.flags.isolated and not sys.flags.optimize and sys.prefix != sys.base_prefix
            and sys.version_info[:2] == (3,12) and not any(os.environ.get(k) for k in
                ("PYTHONPATH","PYTHONHOME","PYTHONSTARTUP","PYTHONINSPECT","LD_PRELOAD")))
    require(md.version("mcp") == "2.3.0" and md.version("setuptools") == "84.2.1")
    require(version == candidate.VERSION == md.version("shahab-mcp-core") == core.__version__)
    require((wheel,manifest,lock) == tuple(map(digest,(candidate.WHEEL,candidate.MANIFEST,candidate.LOCK))))
    require(strict_loads(candidate.MANIFEST.read_bytes()) == candidate.manifest())
    for line in candidate.LOCK.read_text().splitlines():
        if line and not line.startswith("#") and (";" not in line or sys.platform == "win32"):
            key, pin = line.split(";")[0].split("==")
            require(md.version(key) == pin)
    package = Path(core.__file__).resolve().parent
    require(package.is_relative_to(Path(sys.prefix).resolve()))
    with zipfile.ZipFile(candidate.WHEEL) as archive:
        require({f.relative_to(package.parent).as_posix():f.read_bytes() for f in package.rglob("*")
                 if f.is_file() and "__pycache__" not in f.parts} ==
                {n:archive.read(n) for n in archive.namelist() if n.startswith("shahab_mcp_core/") and not n.endswith("/")})


def approved(folder, pin, artifact):
    """The owner supplies the digest independently of the approved files."""
    path = folder/"approval.json"
    require(pin and digest(path)==pin)
    approval = strict_loads(path.read_bytes())
    policy = strict_loads((folder/"policy.json").read_bytes())
    expected=dict(status="APPROVED",purpose="candidate-public-read",artifact=artifact,
        authorization_ref=policy["approval_ref"],policy_sha256=digest(folder/"policy.json"),
        runner_sha256=digest(HERE))
    if (folder/"durable.json").is_file():expected["durable_sha256"]=digest(folder/"durable.json")
    if (folder/"signing.json").is_file():expected["signing_sha256"]=digest(folder/"signing.json")
    require(approval == expected)
    require(policy["approval_ref"].strip() and policy["approval_ref"] != "fixture-only")
    return policy


def full_record_limit(rule):
    """Use the existing authorized record budget, not an experiment-only limit."""
    from shahab_mcp_core.read_fields import limits
    return limits(rule)["records"]


def selection(rule, delivery_limit=None):
    from shahab_mcp_core.contracts import TOOLS
    from jsonschema import Draft202012Validator
    spec, = [spec for spec in TOOLS if spec.name==rule["operation"]]
    schema=spec.json_schema(read_contract=True)
    supplied={k:v for k,v in rule["filters"].items() if k in schema["properties"]}
    if "limit" in schema["properties"] and "limit" not in supplied:
        supplied["limit"]=full_record_limit(rule)
    if delivery_limit is not None:
        require("limit" in schema["properties"] and "limit" not in rule["filters"])
        supplied["limit"]=delivery_limit
    require(Draft202012Validator(schema).is_valid(supplied))
    require(supplied.get("page_token") is None)
    if "limit" in supplied:
        require(type(supplied["limit"]) is int and 1<=supplied["limit"]<=full_record_limit(rule))
    return supplied


DURABLE_COMPONENTS=("p16_durable_host.py","p16_checkpoint_store.py","requirements-p16-postgres-test.lock")


def durable_spec(folder, rule):
    """The trusted candidate owner chooses a delivery boundary, not a new resource policy."""
    config=strict_loads((folder/"durable.json").read_bytes())
    require(set(config)=={"binding","delivery_limit","dev_manifest","dev_manifest_sha256","mission","key_file","components"})
    require(config["components"]=={name:digest(HERE.parent/name) for name in DURABLE_COMPONENTS})
    manifest=Path(config["dev_manifest"]).resolve(strict=True)
    require(digest(manifest)==config["dev_manifest_sha256"])
    require((rule.get("paging") or {}).get("version")==2 and "resource_policy_v1" in rule)
    from p16_durable_host import ContinuationBinding
    binding=config["binding"]
    require(type(binding) is dict and not set(binding)-{"actor","continuation","session","previous_session","previous_run","rebuild_steps","delivered_through","recover_pending"})
    require(all(type(binding.get(k)) is str and binding[k] for k in ("actor","continuation","session")))
    if "rebuild_steps" in binding:
        require(type(binding["rebuild_steps"]) is list and all(type(x) is str for x in binding["rebuild_steps"]))
        binding=dict(binding,rebuild_steps=tuple(binding["rebuild_steps"]))
    ContinuationBinding(**binding)
    selection(rule,config["delivery_limit"])
    return config


def durable_store(config):
    """Reuse the guarded P16 repository; never discover or fall back to another DB."""
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL
    from sqlalchemy.pool import NullPool
    from p16_checkpoint_store import CheckpointStore
    import re
    manifest=Path(config["dev_manifest"]).resolve(strict=True)
    require(digest(manifest)==config["dev_manifest_sha256"])
    dev=strict_loads(manifest.read_bytes())
    require(dev["kind"]=="SHAHAB_PHASE2_DEV_TEST_ONLY" and
            dev["marker"]=="SHAHAB-PHASE2-DEVELOPMENT-TEST-ONLY:"+dev["system_identifier"])
    mission=config["mission"]
    require(type(mission) is str and re.fullmatch(r"[a-z][a-z0-9_]{0,23}",mission))
    db="phase2_dev_"+mission
    private=Path(dev["mission_credentials"]).resolve(strict=True)
    password=(private/(db+".password")).resolve(strict=True)
    key=Path(config["key_file"]).resolve(strict=True)
    require(private.is_relative_to(manifest.parent) and password.is_relative_to(private)
            and key.is_relative_to(manifest.parent/"private"))
    for line in (HERE.parent/"requirements-p16-postgres-test.lock").read_text().splitlines():
        if line and not line.startswith("#"):
            name,version=line.split("==");require(md.version(name)==version)
    engine=create_engine(URL.create("postgresql+psycopg",username=db,password=password.read_text().strip(),
                         host="127.0.0.1",port=dev["port"],database=db),poolclass=NullPool,hide_parameters=True)
    store=CheckpointStore(engine,database=db,marker="SHAHAB-PHASE2-DEV-MISSION:"+mission,
        port=dev["port"],data_directory=Path(dev["data_directory"]).resolve(strict=True).as_posix(),encryption_key=key.read_bytes())
    store.migrate()
    return store


def legacy_lock(rule):
    from shahab_mcp_core.read_legacy import MEDIA
    if any((step.get("codec") or {}).get("format") in MEDIA for step in rule["steps"]):
        return HERE.parent/"requirements-post-legacy.lock"


def signing_binding(folder, rule):
    """Owner-pinned local credential binding, not a new authorization route."""
    import base64
    import hashlib
    import re
    steps=[step for step in rule["steps"] if "provider" in step]
    path=folder/"signing.json"
    if not steps:
        require(not path.exists(),"unused credential binding")
        return None
    require(path.is_file() and sys.platform=="win32","credential provider unavailable")
    cfg=strict_loads(path.read_bytes())
    if cfg.get("kind")=="windows-dpapi-hmac-sha256":
        from shahab_mcp_core.authorization import provider_headers
        require(set(cfg)=={"kind","key_file","key_sha256","keyid","steps","header_roles","canonicalization"})
        key=Path(cfg["key_file"])
        require(key.is_absolute() and key.resolve(strict=True)==key and digest(key)==cfg["key_sha256"])
        require(re.fullmatch(r"[a-f0-9]{64}",cfg["key_sha256"]) is not None)
        require(type(cfg["keyid"]) is str and cfg["keyid"] and cfg["keyid"].isascii() and cfg["keyid"].isprintable())
        require(cfg["steps"]==[{"id":step["id"],"method":step["method"],"url":step["url"],"spec":step["provider"]} for step in steps])
        roles=cfg["header_roles"]
        require(type(roles) is dict and set(roles)=={"key","timestamp","signature"}
                and all(type(value) is str for value in roles.values()) and len(set(roles.values()))==3)
        require(all(type(step["provider"]) is dict and step["provider"].get("kind")=="HMAC"
                    and set(provider_headers(step["provider"]))==set(roles.values()) for step in steps))
        validate_hmac_format(cfg["canonicalization"])
        cfg["key_file"]=key
        return cfg
    algorithms={"windows-dpapi-ed25519":("ed25519",{"crv":"Ed25519","kty":"OKP"},("x",)),
                "windows-dpapi-ecdsa-p256":("ecdsa-p256-sha256",{"crv":"P-256","kty":"EC"},("x","y"))}
    require(cfg.get("kind") in algorithms)
    algorithm,jwk,coordinates=algorithms[cfg["kind"]]
    require(set(cfg)=={"kind","key_file","key_sha256","keyid","steps"}|{"public_"+c for c in coordinates})
    key=Path(cfg["key_file"])
    require(key.is_absolute() and key.resolve(strict=True)==key and digest(key)==cfg["key_sha256"])
    require(cfg["steps"]==[{"id":step["id"],"method":step["method"],"url":step["url"],"spec":step["provider"]} for step in steps])
    require(all(type(step["provider"]) is dict and
                step["provider"].get("parameters",{}).get("alg")==json.dumps(algorithm) and
                step["provider"].get("parameters",{}).get("keyid")==json.dumps(cfg["keyid"])
                for step in steps),"signing identity mismatch")
    # The current provider uses this one existing OS-protected key only; no
    # credential values enter plan, policy, MCP arguments, IPC or audit.
    for coordinate in coordinates:
        value=cfg["public_"+coordinate]
        raw=base64.urlsafe_b64decode(value+"="*(-len(value)%4))
        require(len(raw)==32 and base64.urlsafe_b64encode(raw).decode().rstrip("=")==value)
        jwk[coordinate]=value
    thumb=hashlib.sha256(json.dumps(jwk,sort_keys=True,separators=(",",":")).encode()).digest()
    require(base64.urlsafe_b64encode(thumb).decode().rstrip("=")==cfg["keyid"])
    require(re.fullmatch(r"[a-f0-9]{64}",cfg["key_sha256"]) is not None)
    cfg["key_file"]=key
    return cfg


def message_signature_headers(key, spec, method, url, raw_headers, body, expires):
    """Serialize components once for the supported OS-protected local keys.

    Unsupported forms fail closed; this does not restrict Core's signature
    contract or alternative trusted providers. All selected fields come from
    Core's actual request. No headers or request body are rewritten here.
    """
    import base64, re, secrets
    from urllib.parse import urlsplit
    from httpx import Headers
    from shahab_mcp_core.read_signing import _component, _STRING, _KEY, content_digest, validate_spec
    validate_spec(spec)
    hdr=Headers(raw_headers); parsed=urlsplit(url)
    require(hdr.get_list("content-digest")==[content_digest(body or b"",spec["digest_algorithms"])])
    values={"@method":method,"@target-uri":url,"@authority":parsed.netloc,"@scheme":parsed.scheme,
        "@path":parsed.path or "/","@query":"?"+parsed.query,"@request-target":(parsed.path or "/")+("?"+parsed.query if "?" in url else "")}
    lines=[]
    for component in spec["components"]:
        name,params,end=_component(component)
        require(end==len(component))
        if name.startswith("@"):
            require(not params and name in values); out=values[name]
        else:
            raw=hdr.get_list(name);require(bool(raw))
            value=", ".join(part.strip(" \t") for part in raw)
            if not params:out=value
            elif set(params)=={"key"}:
                # Structured string dictionary members, including quoted commas.
                match=re.compile(r"\s*("+_KEY+r")=("+_STRING+r")\s*(,|$)")
                pos=0; members={}
                while pos<len(value):
                    m=match.match(value,pos);require(m is not None and m.group(1) not in members)
                    members[m.group(1)]=m.group(2);pos=m.end()
                    if not m.group(3):break
                require(pos==len(value));out=members[json.loads(params["key"])]
            else:raise ValueError("local signer component unavailable")
        require(out.isascii() and all(32<=ord(c)<=126 for c in out));lines.append(component+": "+out)
    created=int(time.time()); require(created<expires)
    params=dict(spec.get("parameters",{}))
    require(not set(params)&{"created","expires","nonce"})
    values={"created":str(created),"expires":str(expires),**params,"nonce":json.dumps(secrets.token_urlsafe(16))}
    signature_params="("+" ".join(spec["components"])+")"+"".join(";"+k+"="+v for k,v in values.items())
    lines.append('"@signature-params": '+signature_params)
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    from cryptography.hazmat.primitives import hashes
    data="\n".join(lines).encode("ascii")
    if isinstance(key,Ed25519PrivateKey):
        require(params.get("alg",'"ed25519"')=='"ed25519"',"signing algorithm mismatch")
        raw_signature=key.sign(data)
    else:
        require(isinstance(key,ec.EllipticCurvePrivateKey) and isinstance(key.curve,ec.SECP256R1)
                and params.get("alg")=='"ecdsa-p256-sha256"',"signing algorithm mismatch")
        r,s=decode_dss_signature(key.sign(data,ec.ECDSA(hashes.SHA256())))
        raw_signature=r.to_bytes(32,"big")+s.to_bytes(32,"big")
    signature=base64.b64encode(raw_signature).decode("ascii")
    label=spec["label"]
    return {"Signature-Input":label+"="+signature_params,"Signature":label+"=:"+signature+":"}


def validate_hmac_format(config):
    """Owner-pinned common request-MAC components; no executable templates."""
    choices={"timestamp","method","authority","path","query","request-target","target-uri",
             "body-md5-hex-or-empty","body-sha256-hex","body-sha256-base64"}
    require(type(config) is dict and set(config)=={"components","separator","encoding","timestamp_unit"})
    selected=config["components"]
    require(type(selected) is list and all(type(field) is str and field in choices for field in selected)
            and len(set(selected))==len(selected) and {"timestamp","method"}<=set(selected)
            and bool({"path","request-target","target-uri"}&set(selected)))
    separator=config["separator"]
    require(type(separator) is str and separator.isascii() and all(ch=="\n" or 32<=ord(ch)<=126 for ch in separator))
    require(config["encoding"] in ("hex","base64") and config["timestamp_unit"] in ("seconds","milliseconds"))


def hmac_headers(key, binding, method, url, body, expires):
    """A trusted local MAC signer with explicitly bound, reusable wire format."""
    import base64, hashlib, hmac
    from urllib.parse import urlsplit
    config=binding["canonicalization"]; validate_hmac_format(config)
    require(type(key) is bytes and bool(key)); require(body is None or type(body) is bytes)
    current=time.time(); require(current<expires)
    timestamp=str(int(current*(1000 if config["timestamp_unit"]=="milliseconds" else 1)))
    parsed=urlsplit(url); data=body or b""; selected=config["components"]
    values={"timestamp":timestamp,"method":method,"authority":parsed.netloc,"path":parsed.path or "/",
            "query":"?"+parsed.query,"request-target":(parsed.path or "/")+("?"+parsed.query if "?" in url else ""),
            "target-uri":url,"body-md5-hex-or-empty":hashlib.md5(data,usedforsecurity=False).hexdigest() if data else "",
            "body-sha256-hex":hashlib.sha256(data).hexdigest(),"body-sha256-base64":base64.b64encode(hashlib.sha256(data).digest()).decode()}
    require(not data or any(name.startswith("body-") for name in selected),"uncovered body")
    message=config["separator"].join(values[name] for name in selected).encode("ascii")
    digest=hmac.new(key,message,hashlib.sha256).digest(); mac=digest.hex() if config["encoding"]=="hex" else base64.b64encode(digest).decode("ascii")
    roles=binding["header_roles"]
    return {roles["key"]:binding["keyid"],roles["timestamp"]:timestamp,roles["signature"]:mac}


def ed25519_headers(key, spec, method, url, raw_headers, body, expires):
    # Preserve the existing caller contract while sharing serialization.
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    require(isinstance(key,Ed25519PrivateKey),"signing algorithm mismatch")
    return message_signature_headers(key,spec,method,url,raw_headers,body,expires)


def bind_signer(provider, binding, rule):
    import base64, win32crypt
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization
    require(digest(binding["key_file"])==binding["key_sha256"])
    raw=win32crypt.CryptUnprotectData(binding["key_file"].read_bytes(),None,None,None,0)[1]
    b64=lambda value:base64.urlsafe_b64encode(value).decode().rstrip("=")
    if binding["kind"]=="windows-dpapi-hmac-sha256":
        require(bool(raw)); private=raw
    elif binding["kind"]=="windows-dpapi-ed25519":
        private=Ed25519PrivateKey.from_private_bytes(raw)
        require(b64(private.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw))==binding["public_x"],"credential key mismatch")
    else:
        require(binding["kind"]=="windows-dpapi-ecdsa-p256")
        private=serialization.load_der_private_key(raw,password=None)
        require(isinstance(private,ec.EllipticCurvePrivateKey) and isinstance(private.curve,ec.SECP256R1),"credential algorithm mismatch")
        point=private.public_key().public_numbers()
        require(b64(point.x.to_bytes(32,"big"))==binding["public_x"] and b64(point.y.to_bytes(32,"big"))==binding["public_y"],"credential key mismatch")
    def inject(*,kind,session,run,method,url,body,mime,step_id,signature_spec,headers):
        expected_kind="HMAC" if binding["kind"]=="windows-dpapi-hmac-sha256" else "Message-Signature"
        require(kind==expected_kind and bool(session) and bool(run))
        require(dict(id=step_id,method=method,url=url,spec=signature_spec) in binding["steps"],"credential scope mismatch")
        # Never outlive the currently authorized rule or the Host deadline.
        expires=int(min(host.expiry(rule["expires"]), time.time()+rule["ttl"],time.time()+provider.deadline-time.monotonic()))
        if expected_kind=="HMAC":return hmac_headers(private,binding,method,url,body,expires)
        return message_signature_headers(private,signature_spec,method,url,headers,body,expires)
    provider.local_read_headers=inject


def inputs(folder, policy, wheel):
    plan_path, profile = folder/"plan.json", folder/"bank.json"
    plan = strict_loads(plan_path.read_bytes())
    loaded = (load_site_profile if policy.get("discovery_scope",{}).get("mode")=="reviewed_public_post" else load_profile)(profile)
    require(policy["version"] in (3,4) and policy["core_sha256"]==wheel and len(policy["reads"])==1
            and policy["bank_sha256"]==digest(HERE) and not loaded.profile.runtime.replay_directory)
    host.validate(policy,plan,loaded.profile,plan_path,profile)
    rule = policy["reads"][0]
    selection(rule)
    if policy["version"]==4:
        require(plan.get("optional_lock_sha256")==digest(HERE.parent/"requirements-post-optional-v2.lock"))
        for line in (HERE.parent/"requirements-post-optional-v2.lock").read_text().splitlines():
            key,version=line.split("==")
            require(md.version(key)==version)
        legacy = legacy_lock(rule)
        if legacy:
            require(plan.get("legacy_lock_sha256") == digest(legacy))
            for line in legacy.read_text().splitlines():
                key, version = line.split("==")
                require(md.version(key) == version)
        formats = HERE.parent/"requirements-post-formats.lock"
        require(digest(formats) == strict_loads(candidate.MANIFEST.read_bytes())["format_lock"]["sha256"])
        for line in formats.read_text().splitlines():
            key, version = line.split("==")
            require(md.version(key) == version)
        require(not plan.get("unresolved"))
        signing_binding(folder,rule)
        require(not any("network" in step.get("wire",{}) for step in rule["steps"]), "network profile unavailable")
        require(sum(step.get("wire",{}).get("raw_limit",0) for step in rule["steps"])*rule["pages"]
                <= policy["total_bytes"])
    require(plan.get("authorization_ref")==policy["approval_ref"] and plan["read_only_ref"]==rule["evidence"]
            and plan["read_only_ref"].strip() and plan["deadline_seconds"] >= policy["seconds"]
            and plan.get("budgets",{}).get("deadline_seconds",policy["seconds"]) >= policy["seconds"])
    return loaded, profile, rule




def mark_dispatch(folder, pin):
    """Create the one-use record atomically after all checks, before any dispatch."""
    with (folder/"dispatch.started").open("x", encoding="ascii") as marker:
        marker.write(pin)


class OwnerReadFailure(Exception):
    PUBLIC_CODES = frozenset({"tls_error","timeout","invalid_read_flow","invalid_read_response",
        "network_error","network_unavailable","transport_error","protocol_error",
        "response_too_large","read_denied","invalid_projection","invalid_content_type",
        "http_error","invalid_response","invalid_read_result","access_denied",
        "unsupported_charset","unsupported_content_encoding","unsupported_content_type",
        "empty_response","read_wire_mismatch","deadline_exceeded","redirect_unauthorized",
        "unexpected_http_status","blocked","request_budget_authority_error","dns_error",
        "protocol_version_mismatch","resource_runtime_unverified","connect_stream_error",
        "rar_decoder_unavailable","rar_decode_failed"})

    def __init__(self, requests, code, diagnostic=None, http_status=None):
        self.diagnostic = diagnostic
        self.requests = requests
        self.http_status = int(http_status) if isinstance(http_status,str) and http_status.isdecimal() and len(http_status)==3 else None
        self.code = code if code in self.PUBLIC_CODES else "read_rejected"
        super().__init__(self.code)

    def public_diagnostic(self):
        # The worker may provide additional diagnostic detail. Only known
        # classifications are returned; no raw exception or arbitrary value.
        from shahab_mcp_core.source import TRANSPORT_ERROR_KINDS
        data=self.diagnostic if type(self.diagnostic) is dict else {}
        out={}
        primary=data.get("primary_error_code")
        kind=data.get("transport_kind")
        if type(primary) is str and primary in self.PUBLIC_CODES:
            out["primary_error_code"]=primary
        if type(kind) is str and kind in TRANSPORT_ERROR_KINDS:
            out["transport_kind"]=kind
        if data.get("flow_close_denied") is True:
            out["flow_close_denied"]=True
        return out


def owner_result(result, evidence):
    require(result["status"] in ("ok","not_found","partial"))
    require(type(result["data"]["items"]) is list and
            len(result["data"]["items"]) == evidence["records"])
    require(len(result["sources"]) == len(evidence["receipts"]) == evidence["requests"] > 0)
    evidence.update(items=result["data"]["items"], sources=result["sources"],
                    freshness=result["freshness"], technical=result["status"],
                    warnings=result.get("warnings", []), complete=result["status"]!="partial")
    return evidence


@asynccontextmanager
async def guarded_stdio(params, runtime, channel, close_host):
    """SDK typed stdio transport for the existing gate-owned native process.

    The native controller already owns the worker and independent verifier.
    Starting the worker in a second SDK Job creates incompatible Job nesting
    on Windows. The SDK Client still handles JSON-RPC, protocol negotiation,
    tools and session lifecycle; only pipe ownership is bound to the existing
    resource gate instead of the SDK's subprocess launcher.
    """
    import anyio
    import mcp_types
    import subprocess
    from anyio.streams.text import TextReceiveStream
    from mcp.client.stdio import get_default_environment, PROCESS_TERMINATION_TIMEOUT
    from mcp.shared.message import SessionMessage

    from resource_runtime import native_python_launch
    options=dict(creationflags=subprocess.CREATE_NO_WINDOW)
    command,env,identity=native_python_launch(params.command,params.args,
                                             get_default_environment() | (params.env or {}))
    if identity is not None:runtime.prepare_owned_launch(channel,identity)
    # No extra Job or process group authority: the existing gate is the only
    # path to product imports. Anyio owns pipes; Host.close owns native cleanup.
    process=None
    incoming,read_stream=anyio.create_memory_object_stream(0)
    write_stream,outgoing=anyio.create_memory_object_stream(0)
    writer_done=anyio.Event()
    pipe_errors=(anyio.EndOfStream,anyio.BrokenResourceError,anyio.ClosedResourceError,OSError)

    async def stdout_reader():
        buffer="";discard=False
        try:
            async with incoming:
                async for chunk in TextReceiveStream(process.stdout,encoding=params.encoding,
                                                       errors=params.encoding_error_handler):
                    if discard:continue # drain until EOF during shutdown
                    lines=(buffer+chunk).split("\n");buffer=lines.pop()
                    for line in lines:
                        try:message=SessionMessage(mcp_types.jsonrpc_message_adapter.validate_json(line,by_name=False))
                        except ValueError as exc:message=exc
                        try:await incoming.send(message)
                        except (anyio.ClosedResourceError,anyio.BrokenResourceError):
                            discard=True;buffer="";break
        except pipe_errors:pass

    async def stdin_writer():
        try:
            async with outgoing:
                async for message in outgoing:
                    wire=message.message.model_dump_json(by_alias=True,exclude_unset=True)+"\n"
                    await process.stdin.send(wire.encode(params.encoding))
        except pipe_errors:
            await incoming.aclose()
        finally:writer_done.set()

    async def close_pipe(stream):
        with suppress(*pipe_errors):await stream.aclose()

    async def shutdown():
        read_stream.close();write_stream.close()
        # Reuse the SDK's existing shutdown grace, bounded further by the
        # already approved runtime deadline. Never extend the read authority.
        with anyio.move_on_after(min(PROCESS_TERMINATION_TIMEOUT,max(0,runtime.deadline-time.monotonic()))):
            await writer_done.wait()
            await close_pipe(process.stdin)
            while process.returncode is None:await anyio.sleep(.01)
        await close_pipe(process.stdin)
        try:
            # Closes private gate(s) even if startup was refused, terminates
            # the native envelope, and records the existing accounting result.
            await anyio.to_thread.run_sync(close_host)
        finally:
            await close_pipe(process.stdout)
            with anyio.fail_after(PROCESS_TERMINATION_TIMEOUT):
                await process.wait()
                await process.aclose()
        proof=runtime.final_evidence
        require(process.returncode is not None and proof is not None and
                proof.get("active_processes",len(proof.get("members",[])))==0,
                "native stdio cleanup not verified")

    async with anyio.create_task_group() as tasks:
        try:
            with anyio.CancelScope(shield=True):
                process=await anyio.open_process(command,cwd=params.cwd,env=env,stderr=sys.stderr,**options)
                if identity is not None:runtime.record_owned_launch(channel,process.pid)
            tasks.start_soon(stdout_reader);tasks.start_soon(stdin_writer)
            yield read_stream,write_stream
        finally:
            with anyio.CancelScope(shield=True):
                try:
                    if process is not None:await shutdown()
                finally:tasks.cancel_scope.cancel()

async def run(folder, work, policy, artifact, *, live=False, ready=False, approval_pin=None, scenario="", expected_rows=None):
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters
    loaded, profile, rule = inputs(folder,policy,artifact["wheel"])
    durable=durable_spec(folder,rule) if (folder/"durable.json").is_file() else None
    require(durable is None or live)
    args = selection(rule,None if durable is None else durable["delivery_limit"])
    pins = {f:digest(f) for f in (profile,folder/"policy.json",folder/"plan.json",HERE,
        Path(host.__file__),candidate.WHEEL,candidate.LOCK,candidate.MANIFEST)}
    if policy["version"]==4:
        lock=HERE.parent/"requirements-post-optional-v2.lock"
        pins[lock]=digest(lock)
        formats = HERE.parent/"requirements-post-formats.lock"
        pins[formats] = digest(formats)
        legacy = legacy_lock(rule)
        if legacy:
            pins[legacy] = digest(legacy)
    require(strict_loads((folder/"policy.json").read_bytes()) == policy
            and pins[profile] == policy["profile_sha256"] and pins[folder/"plan.json"] == policy["plan_sha256"]
            and pins[HERE] == policy["bank_sha256"] and pins[Path(host.__file__)] == policy["launcher_sha256"])
    binding=signing_binding(folder,rule) if policy["version"]==4 else None
    if binding is not None:
        pins[folder/"signing.json"]=digest(folder/"signing.json")
        pins[binding["key_file"]]=binding["key_sha256"]
    if durable is not None:
        pins[folder/"durable.json"]=digest(folder/"durable.json")
        require(strict_loads((folder/"durable.json").read_bytes())==durable)
        for name in DURABLE_COMPONENTS:pins[HERE.parent/name]=digest(HERE.parent/name)
        pins[Path(durable["dev_manifest"]).resolve(strict=True)]=durable["dev_manifest_sha256"]
    if live:
        pins[folder/"approval.json"] = digest(folder/"approval.json")
        require(pins[folder/"approval.json"]==approval_pin and approved(folder,approval_pin,artifact)==policy)
        if durable is not None:
            require(strict_loads((folder/"approval.json").read_bytes())["durable_sha256"]==pins[folder/"durable.json"])
        if binding is not None:
            require(strict_loads((folder/"approval.json").read_bytes())["signing_sha256"]==pins[folder/"signing.json"])
        require(rule["evidence"]!="synthetic-search-reviewed" and
                all(not d.endswith(".test") for d in policy["domains"]))
        require(not (folder/"dispatch.started").exists() and not (folder/"audit.jsonl").exists() and not scenario)
        if ready:
            return dict(status="READY_FOR_APPROVED_LIVE")
        # A reviewed plan cannot be silently retried by restarting this launcher.
        mark_dispatch(folder, pins[folder/"approval.json"])
    # The approved private bundle is already a one-use run. Preserve its real
    # audit even when the temporary worker directory is removed after failure.
    audit = (folder if live else work)/"audit.jsonl"
    audit.touch(mode=0o600,exist_ok=False)
    # Reuse the same native P08 controller and the Host's startup challenge
    # used in run_20q_acceptance; the rule, not this runner, supplies the limits.
    from resource_runtime import RuntimeController
    deadline=time.monotonic()+min(policy["seconds"],host.expiry(policy["expires"])-time.time())
    if "resource_policy_v1" in rule:
        for name in ("resource_runtime.py","resource_gate.py","resource_verify.py","resource_reconcile.py"):
            script=HERE.parent/name
            pins[script]=digest(script)
    runtime=RuntimeController.from_rules(policy,sys.executable,deadline,
        cgroup_parent=os.environ.get("SHAHAB_R2_CGROUP_ROOT"))
    try:
        if durable is None:
            h=host.Host(policy,audit,deadline-time.monotonic(),loaded=loaded,resource_runtime=runtime)
        else:
            from p16_durable_host import DurableHost,ContinuationBinding
            binding=dict(durable["binding"])
            if "rebuild_steps" in binding:binding["rebuild_steps"]=tuple(binding["rebuild_steps"])
            h=DurableHost(policy,audit,deadline-time.monotonic(),loaded=loaded,resource_runtime=runtime,
                          checkpoint_store=durable_store(durable),binding=ContinuationBinding(**binding))
    except BaseException:
        if runtime is not None:runtime.close()
        raise
    h.pins=pins
    failure=None
    host_closed=False
    def close_host():
        nonlocal host_closed
        if not host_closed:
            host_closed=True
            h.close()
    try:
        channel=h.channel()
        worker_args=[str(HERE),"--worker",str(HERE.parent),str(channel),str(profile),
                     json.dumps({str(k):v for k,v in pins.items()}),"approved" if live else "fixture",scenario]
        if runtime is not None:
            worker_args=[str(HERE.parent/"resource_gate.py"),str(channel),*worker_args]
        params=StdioServerParameters(command=sys.executable,cwd=str(work),args=["-I","-B",*worker_args])
        transport=(guarded_stdio(params,runtime,channel,close_host)
                   if runtime is not None and sys.platform=="win32" else params)
        async with asyncio.timeout(max(0,deadline-time.monotonic())), Client(transport,read_timeout_seconds=policy["seconds"]) as client:
            require(len((await client.list_tools()).tools)==15)
            result = (await client.call_tool(loaded.profile.tool_prefix+"_"+rule["operation"],args)).structured_content
            if live and result["status"] not in ("ok","not_found","partial"):
                error = result.get("error") or {}
                failure=OwnerReadFailure(h.requests,error.get("code"),json.loads(error.get("diagnostic_json","{}")),error.get("http_status"))
            else:
                require(result["status"] in ("ok","not_found") or live and result["status"]=="partial")
    finally:
        close_host()
    if failure is not None:raise failure
    require(not h.failure and not h.active and not h.flows and h.reserved==0)
    if durable is None:require(h.requests==len(result["sources"])>0)
    else:require(h.requests<=len(result["sources"]))
    rows = result["data"]["items"]
    if not live:
        from r01_fixture import SECRETS
        count = rule["pages"] if expected_rows is None else expected_rows
        require(result["status"]=="ok" and len(rows)==count and h.requests==len(rule["steps"])+rule["pages"]-1)
        for secret in (*SECRETS,"cursor_nonce"):
            require(secret not in json.dumps(result) and not any(
                secret.encode() in p.read_bytes() for p in work.rglob("*") if p.is_file()))
    receipts = [json.loads(line) for line in audit.read_text().splitlines()]
    pairs = [[r["request_sha256"],r["sha256"]] for r in receipts if r.get("redacted")]
    require(len(pairs)==h.requests)
    evidence=dict(status="PENDING_OWNER_REVIEW" if live else "PREFLIGHT_PASS",requests=h.requests,
                  decoded_bytes=h.used,records=len(rows),policy=pins[folder/"policy.json"],receipts=pairs)
    if live:
        evidence["audit_sha256"]=digest(audit)
    if durable is not None:
        # Prior source provenance is carried by the verified persistent checkpoint.
        # Only current generation receipts may count as current network reads.
        current=result["sources"][-h.requests:] if h.requests else []
        require([[row["request_sha256"],row["sha256"]] for row in current]==pairs)
        require(any(row.get("event")=="p16_native_cumulative_settled" for row in receipts)
                and any(row.get("event")=="resource_receipt_reconciliation" and row.get("consistent") is True for row in receipts))
        evidence.update(items=rows,sources=result["sources"],current_sources=current,
            freshness=result["freshness"] if h.requests else "local_checkpoint",technical=result["status"],
            warnings=result.get("warnings",[]),complete=result["status"]!="partial",
            run=policy["run_id"],session=durable["binding"]["session"])
        return evidence
    if live or scenario=="owner-branches":
        return owner_result(result, evidence)
    return evidence


async def preflight(artifact):
    sys.path.insert(0,str(ROOT/"tests_candidate"))
    from test_read_flow import fixture, write
    from r01_fixture import configure
    evidence = []
    for kind,fmt,mode in CASES:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p,plan,_,path,_ = fixture(root,kind,core=artifact["wheel"])
            rule = configure(p,kind,mode,fmt)
            plan["bank_sha256"] = p["bank_sha256"] = digest(HERE)
            plan.update(authorization_ref=p["approval_ref"],read_only_ref=rule["evidence"])
            p["plan_sha256"] = digest(write(path,plan))
            write(root/"policy.json",p)
            row = await run(root,root,p,artifact)
            evidence.append(dict(codec=kind,response=rule["steps"][-1]["accept"],mode=mode,**row))
    return dict(status="PREFLIGHT_PASS",matrix=evidence)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=("preflight","ready","live"))
    for name in ("version","wheel","manifest","lock"):
        parser.add_argument("--"+name,required=True)
    parser.add_argument("--bundle",type=Path)
    parser.add_argument("--approval-sha256")
    ns = parser.parse_args()
    artifact = {k:getattr(ns,k) for k in ("version","wheel","manifest","lock")}
    verify(**artifact)
    if ns.mode=="preflight":
        require(not ns.bundle and not ns.approval_sha256)
        result = asyncio.run(preflight(artifact))
    else:
        folder = ns.bundle.resolve(strict=True)
        policy = approved(folder,ns.approval_sha256,artifact)
        with tempfile.TemporaryDirectory() as work:
            result = asyncio.run(run(folder,Path(work),policy,artifact,live=True,ready=ns.mode=="ready",approval_pin=ns.approval_sha256))
    print(json.dumps(dict(artifact=artifact,**result)))


if __name__=="__main__":
    try:
        main()
    except OwnerReadFailure as exc:
        # Fixed classifications only; full audit stays in the private bundle.
        print(json.dumps(dict(status="BLOCKED",reason=exc.code,http_status=exc.http_status,
                              requests=exc.requests,diagnostic=exc.public_diagnostic())))
        sys.exit(1)
    except Exception:
        print('{"status":"BLOCKED"}')
        sys.exit(1)
