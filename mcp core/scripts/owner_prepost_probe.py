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
        validate_plan(rule,{"www.tourismbank.ir"},1000000)
        if [s["method"] for s in rule["steps"]]!=["GET","GET","POST"]:
            raise ValueError("wrong method sequence")
        emit(stage=stage,status="PASS",strategy="selective",max_gets=2,post_dispatch=False)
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
