"""Owner-run diagnostic against the source tree only. Exactly two GETs max.
No POST dispatch, no historical wheel verification, no grant or acceptance claim.
"""
import argparse
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from uuid import uuid4
from urllib.parse import urlsplit, parse_qsl
from email.message import Message
from contextlib import closing
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"scripts")]

def emit(**data):
    print(json.dumps(data,ensure_ascii=True),flush=True)

def cookie_metadata(rule,step,headers,jar):
    """Only reviewed names and structural metadata; no header/secret values."""
    known_attributes={"secure","httponly","partitioned","domain","path","max-age","expires","samesite"}
    approved=rule["cookies"]
    host=urlsplit(step["url"]).hostname
    default_path=urlsplit(step["url"]).path.rpartition("/")[0] or "/"
    paths={"/","/fa","/fa/page","/fa/index.php",default_path}|{v["path"] for v in approved.values()}
    observed=[]
    for i,raw in enumerate(headers.get_list("set-cookie"),1):
        pair,*attrs=raw.split(";")
        name,eq,value=pair.strip(" \t").partition("=")
        keys=[k for k,v in approved.items() if v["name"]==name]
        entries={}
        unknown=0
        for attr in attrs:
            key,sep,val=attr.strip(" \t").partition("=")
            key=key.strip(" \t").lower()
            val=val.strip(" \t")
            if not key:
                continue
            if key not in known_attributes:
                unknown+=1
                continue
            entries.setdefault(key,[]).append((bool(sep),val.lower() if key in ("domain","samesite") else val))
        repeats={k:{"count":len(v),"identical":len(set(v))==1} for k,v in entries.items() if len(v)>1}
        path=entries.get("path",[(False,default_path)])[-1][1] or default_path
        domain=entries.get("domain",[(False,"")])[-1][1]
        same=entries.get("samesite",[(False,"")])[-1][1]
        observed.append(dict(index=i,known_slots=keys,allowed_at_step=[k for k in keys if k in step["set"]],
            valid_pair=bool(eq),value_length=len(value),attributes=sorted(entries),unknown_attribute_count=unknown,
            repeated_attributes=repeats,path=path if path in paths else "OTHER",explicit_path="path" in entries,
            domain="host_only" if "domain" not in entries else "same_host" if domain.lstrip(".")==host else "OTHER",
            same_site=same if same in ("","strict","lax","none") else "OTHER",
            jar=[dict(path=c.path if c.path in paths else "OTHER",
                      domain="host_only" if not c.domain_specified else "same_host" if c.domain.lstrip(".")==host else "OTHER",
                      secure=c.secure,persistent=c.expires is not None,expired=c.is_expired())
                 for c in jar.jar if c.name==name]))
    return observed


def apply_observed_nonce_slots(rule):
    """Diagnostic-only exact scope observed in live run 9c1a004.

    Recognize the two response cookies without making either required or
    expanding the outbound cookie list. Keep the original /fa/page slot.
    """
    from copy import deepcopy
    from shahab_mcp_core.read_flow import check
    initial,nonce,post=rule["steps"]
    original=rule["cookies"]["www_tourismbank_ir_analytic_key"]
    edge=rule["cookies"]["TO01fe85e3"]
    check(initial["id"]=="initial" and nonce["id"]=="nonce" and post["id"]=="lookup"
          and urlsplit(nonce["url"]).hostname=="www.tourismbank.ir"
          and urlsplit(nonce["url"]).path=="/fa/index.php"
          and original["path"]=="/fa/page" and original["domain"] is None
          and original["policy_v2"]["secure"] is True and original["http_only"] is True
          and original["same_site"]=="Strict" and not original["policy_v2"]["persistent"]
          and edge["path"]=="/" and edge["policy_v2"]["mode"]=="ignore"
          and not nonce["set"])
    alias="analytics_nonce_fa"
    check(alias not in rule["cookies"])
    slot=deepcopy(original)
    slot["path"]="/fa"
    slot["policy_v2"]["mode"]="ignore"
    rule["cookies"][alias]=slot
    nonce["set"]=[alias,"TO01fe85e3"]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--har",type=Path,required=True)
    args=parser.parse_args()
    stage="source_identity"
    attempts=0
    detail={}
    try:
        import httpx
        import shahab_mcp_core.read_cookies as cookies
        from shahab_mcp_core.read_plan import at,request_parts,capture,validate_plan
        from shahab_mcp_core.read_result import document
        from shahab_mcp_core.read_flow import ControlFailure
        from shahab_mcp_core.read_fields import charset
        from shahab_mcp_core.source import _PublicHTTPSHTTPTransport, _close_at_deadline
        import owner_branches as owner
        if not Path(cookies.__file__).resolve().is_relative_to((ROOT/"src").resolve()):
            raise ValueError("wrong source")
        emit(stage=stage,status="PASS",module=str(Path(cookies.__file__).resolve()),mode="source_only")
        stage="local_har"
        target,labels=owner.capture(args.har)
        docs=owner.build(target,target,labels,str(int(time.time()*1000)),"owner-local-public-read-probe",uuid4().hex)
        owner.configure_session(docs,"selective")
        rule=docs[2]["reads"][0]
        stage="plan"
        apply_observed_nonce_slots(rule)
        validate_plan(rule,{"www.tourismbank.ir"},1000000)
        if [s["method"] for s in rule["steps"]]!=["GET","GET","POST"]:
            raise ValueError("wrong method sequence")
        emit(stage=stage,status="PASS",strategy="selective",nonce_policy="observed_exact_scopes_ignore",max_gets=2,post_dispatch=False)
        stored,secrets={},set()
        expires=min(time.time()+60,time.time()+rule["ttl"])
        with httpx.Client(verify=True,follow_redirects=False,trust_env=False,
                          transport=_PublicHTTPSHTTPTransport(),
                          timeout=httpx.Timeout(10,connect=10),
                          headers={"User-Agent":"Shahab-MCP-Core/0.2.0 (public-read-only)"}) as client:
            try:
                for index in (0,1):
                    step=at(rule,index)
                    stage=step["id"]+"_prepare"
                    body,mime,extra,until=request_parts(rule,step,stored,None,expires,client.cookies)
                    if step["method"]!="GET" or urlsplit(step["url"]).hostname!="www.tourismbank.ir" or body is not None or time.time()>=until:
                        raise ValueError("GET guard")
                    fields={"Accept":step["accept"],"Accept-Encoding":"identity",**extra}
                    req=client.build_request("GET",step["url"],headers=fields,
                                             timeout=httpx.Timeout(min(10,max(0.1,until-time.time()))))
                    if "Cookie" not in fields:
                        req.headers.pop("Cookie",None)
                    if str(req.url)!=step["url"] or req.content or any(req.headers.get(k)!=v for k,v in fields.items()):
                        raise ValueError("wire mismatch")
                    stage=step["id"]+"_http"
                    attempts+=1
                    detail={}
                    with closing(client.send(req,stream=True,follow_redirects=False)) as res, _close_at_deadline(res,max(0,until-time.time())) as deadline_expired:
                        detail={"http_status":res.status_code}
                        if res.status_code!=200 or res.headers.get("content-encoding","identity").lower()!="identity":
                            raise ValueError("HTTP status or encoding")
                        if len(res.headers.get_list("content-type"))!=1:
                            raise ValueError("content type")
                        msg=Message()
                        msg["Content-Type"]=res.headers["content-type"]
                        if msg.get_content_type()!=step["accept"]:
                            raise ValueError("content type")
                        declared=[v for k,v in msg.get_params() if k=="charset"]
                        if len(declared)>1 or declared and charset(declared[0])!="utf-8":
                            raise ValueError("charset")
                        payload=bytearray()
                        for chunk in res.iter_bytes():
                            if deadline_expired.is_set() or time.time()>=until or len(payload)+len(chunk)>rule["max_bytes"]:
                                raise ValueError("budget")
                            payload.extend(chunk)
                        if deadline_expired.is_set() or time.time()>=until:
                            raise ValueError("deadline")
                        headers=res.headers
                    emit(stage=stage,status="PASS",http_status=200,response_bytes=len(payload))
                    stage=step["id"]+"_cookie"
                    detail={}
                    emit(stage=step["id"]+"_cookie_metadata",allowed_slots=step["set"],cookies=cookie_metadata(rule,step,headers,client.cookies))
                    changed=cookies.receive(rule,step,client.cookies,headers,detail)
                    secrets.update(v for v in changed.values() if v)
                    emit(stage=stage,status="PASS",**detail)
                    stage=step["id"]+"_binding"
                    detail={}
                    doc=document(SimpleNamespace(content_type=step["accept"],body=bytes(payload)))
                    capture(rule,step,doc,headers,changed,stored,secrets,time.time())
                    emit(stage=stage,status="PASS",bindings_ready=len(stored))
                stage="post_prepare_only"
                post=at(rule,2)
                body,mime,extra,until=request_parts(rule,post,stored,None,expires,client.cookies)
                if post["method"]!="POST" or time.time()>=until or not isinstance(body,bytes):
                    raise ValueError("POST preparation")
                pairs=parse_qsl(body.decode("ascii"),keep_blank_values=True,strict_parsing=True)
                if [k for k,v in pairs]!=[p["name"] for p in post["codec"]["pairs"]]:
                    raise ValueError("ordered form mismatch")
                emit(stage=stage,status="PASS",form_pairs=len(pairs),body_bytes=len(body),
                     cookie_header_present=bool(extra.get("Cookie")),get_attempts=attempts,post_sent=0)
                emit(status="READY_BEFORE_POST",get_attempts=attempts,post_sent=0)
            finally:
                client.cookies.clear()
    except Exception as exc:
        # Never output exception messages, headers, body, raw token or cookie.
        out={"status":"BLOCKED","stage":stage,"error_type":type(exc).__name__,"get_attempts":attempts,"post_sent":0,**detail}
        out["frames"]=[{"file":Path(f.filename).name,"line":f.lineno,"function":f.name}
                       for f in traceback.extract_tb(exc.__traceback__)[-8:]]
        control=getattr(exc,"control",None)
        if isinstance(control,str) and control.isascii() and control.replace("_","").isalnum():
            out["control"]=control
        emit(**out)
        return 2
    return 0

if __name__=="__main__":
    sys.exit(main())
