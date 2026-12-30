"""Developer evidence for opt-in R17 public URL paging, no external traffic."""
import hashlib
import http.server
import json
from pathlib import Path
import socket
import ssl
import tempfile
import threading
import unittest
from unittest.mock import patch
import httpx
from shahab_mcp_core.read_destination import resolve
from shahab_mcp_core.read_flow import dispatch, scope_for, wire_digest, step_spec
from test_wire import exercise,search,SourceError,payload_plan,certificate

ROOT="https://alpha.example.test/search"
FIRST=ROOT+"?page=0&sort=asc"
SECOND=ROOT+"?page=37&sort=asc"
THIRD=ROOT+"?page=82&sort=asc"

def config(p):
    rule=payload_plan(p,"json","application/json",{})
    rule["steps"][0]["url"]=FIRST
    rule["pages"]=3
    rule["paging"]=dict(kind="next_url",key="code",source=dict(kind="json",path=["next"]),
        dynamic=dict(version=1,provenance="trusted-worker",query_bytes=48,
            evidence="fixture public numeric pagination and fixed sort",
            fields={"page":dict(kind="integer",required=True,minimum=0,maximum=100),
                    "sort":dict(kind="enum",required=True,values=["asc"])}))
    rule["result"]=dict(path=["items"],fields={"id":"code"},empty=True)
    return rule

def data(n,next_value):
    return dict(items=[dict(id=str(n))],next=next_value)

class DynamicDestination(unittest.TestCase):
    def test_exact_three_requests_real_tls_peer(self):
        events=[]
        parent_oracle=[]
        class Peer(http.server.BaseHTTPRequestHandler):
            def log_message(self,*a): pass
            def do_POST(self):
                events.append((self.path,self.rfile.read(int(self.headers["Content-Length"]))))
                n=len(events)
                next_value=["?page=37&sort=asc","/search?page=82&sort=asc",None][n-1]
                raw=json.dumps(data(n,next_value),separators=(",",":")).encode()
                # Independent oracle retains the exact parent bytes and the
                # literal expected child URL; it never calls product resolve().
                expected_child={1:SECOND,2:THIRD,3:None}[n]
                parent_oracle.append(dict(raw=raw,extracted=json.loads(raw)["next"],expected_child=expected_child))
                self.send_response(200)
                self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
        with tempfile.TemporaryDirectory() as td, http.server.HTTPServer(("127.0.0.1",0),Peer) as server:
            ca,key=certificate(Path(td))
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(ca,key)
            server.socket=ctx.wrap_socket(server.socket,server_side=True)
            t=threading.Thread(target=server.serve_forever,args=(.01,),daemon=True)
            t.start()
            native=socket.getaddrinfo
            def local(host,port,*a,**kw):
                self.assertEqual((host,port),("alpha.example.test",443))
                return native("127.0.0.1",server.server_port,*a,**kw)
            try:
                with patch("socket.getaddrinfo",local),httpx.Client(
                        verify=ssl.create_default_context(cafile=str(ca)),trust_env=False) as peer:
                    def respond(req):
                        return peer.request(req.method,str(req.url),content=req.content,headers=req.headers)
                    with exercise(respond,change=config) as (app,host,sent):
                        result=search(app)
                        self.assertEqual(result.status,"ok")
                        self.assertEqual(result.data["items"],[{"code":str(n)} for n in (1,2,3)])
                        self.assertEqual([str(r.url) for r in sent],[FIRST,SECOND,THIRD])
                        self.assertEqual([r["url"] for r in result.sources],[ROOT]*3)
                        log=[json.loads(line) for line in host.audit.read_text().splitlines()]
                        self.assertEqual([r["request_sha256"] for r in result.sources],
                            [r["request_sha256"] for r in log if r["event"]=="redacted_response"])
                        self.assertEqual([r["destination"] for r in log if r["event"]=="reserved"],
                            [hashlib.sha256(u.encode()).hexdigest() for u in (FIRST,SECOND,THIRD)])
                        self.assertNotIn("page=37",str(result)+host.audit.read_text())
                        self.assertEqual(host.reserved,0)
            finally:
                server.shutdown()
                t.join()
        self.assertEqual(events,[("/search?page="+str(n)+"&sort=asc",b"{}") for n in (0,37,82)])
        self.assertEqual([(x["extracted"],x["expected_child"]) for x in parent_oracle],
                         [("?page=37&sort=asc",SECOND),("/search?page=82&sort=asc",THIRD),(None,None)])
        self.assertEqual([x["raw"] for x in parent_oracle],
                         [json.dumps(data(1,"?page=37&sort=asc"),separators=(",",":")).encode(),
                          json.dumps(data(2,"/search?page=82&sort=asc"),separators=(",",":")).encode(),
                          json.dumps(data(3,None),separators=(",",":")).encode()])

    def test_invalid_destinations_never_dispatch(self):
        for bad in ("https://outside.invalid/search?page=37&sort=asc",
                    "https://alpha.example.test:444/search?page=37&sort=asc",
                    "http://alpha.example.test/search?page=37&sort=asc",
                    "//alpha.example.test/search?page=37&sort=asc",
                    "https://user@alpha.example.test/search?page=37&sort=asc",
                    "/else?page=37&sort=asc","/a/../search?page=37&sort=asc",
                    "/%73earch?page=37&sort=asc","?page=37&sort=asc#x",
                    "?page=37&page=38&sort=asc","?page=37&sort=desc",
                    "?page=37","?page=37&sort=asc&other=x","?page=101&sort=asc",
                    "?page=037&sort=asc","?page=%33%37&sort=asc","?page=%ZZ&sort=asc",
                    "?page=37%26sort%3Dasc","?page=37&sort=asc%2500"):
            with self.subTest(bad=bad),exercise(lambda r:httpx.Response(200,json=data(1,bad)),
                                              change=config) as (app,host,sent):
                with self.assertRaises(SourceError):
                    search(app)
                self.assertEqual(len(sent),1)
                self.assertEqual(host.reserved,0)

    def test_initial_and_later_cycle_terminate(self):
        for next_value,expected in ((FIRST,1),(SECOND,2)):
            def respond(req):
                return httpx.Response(200,json=data(len(sent),next_value))
            with self.subTest(next_value=next_value),exercise(respond,change=config) as (app,host,sent):
                self.assertEqual(search(app).status,"partial")
                self.assertEqual(len(sent),expected)

    def test_query_budget_and_provenance(self):
        p={"reads":[]}
        # Use actual approved fixture, not a handcrafted substitute.
        with exercise(lambda r:httpx.Response(200,json=data(1,None)),change=config) as (app,host,sent):
            rule=host.p["reads"][0]
            from copy import deepcopy
            r=deepcopy(rule)
            r["paging"]["dynamic"]["query_bytes"]=len("page=37&sort=asc")
            self.assertEqual(resolve(r,SECOND),SECOND)
            r["paging"]["dynamic"]["query_bytes"]-=1
            with self.assertRaises(ValueError): resolve(r,SECOND)
        def independent(p):
            config(p)["paging"]["dynamic"]["provenance"]="independent"
        with self.assertRaises(ValueError),exercise(lambda r:self.fail("unexpected dispatch"),change=independent):
            self.fail("unexpected authorization")

    def test_opaque_cursor_is_canonical_and_host_authorized(self):
        cursor="abc+/="
        def change(p):
            rule=config(p)
            rule["paging"]["dynamic"]["fields"]["cursor"]={"kind":"opaque","required":False}
        from urllib.parse import quote_plus
        outputs=[data(1,"?page=37&sort=asc&cursor="+quote_plus(cursor,safe="~")),data(2,None)]
        with exercise(lambda r:httpx.Response(200,json=outputs[len(sent)-1]),change=change) as (app,host,sent):
            result=search(app)
            from urllib.parse import quote_plus
            expected=ROOT+"?page=37&sort=asc&cursor="+quote_plus(cursor,safe="~")
            self.assertEqual(result.status,"ok")
            self.assertEqual([str(r.url) for r in sent],[FIRST,expected])
            self.assertEqual(host.reserved,0)

    def test_opaque_cursor_uses_existing_query_byte_boundary(self):
        def change(p):
            rule=config(p)
            rule["paging"]["dynamic"]["fields"]["cursor"]={"kind":"opaque","required":False}
        from urllib.parse import quote_plus

        # Existing query_bytes=48: base query (16) + cursor key (8) + value (24).
        cursor="x"*24
        next_value="?page=37&sort=asc&cursor="+quote_plus(cursor,safe="~")
        with exercise(lambda r:httpx.Response(200,json=data(1,next_value) if len(sent)==1 else data(2,None)),
                      change=change) as (app,host,sent):
            result=search(app)
            self.assertEqual(result.status,"ok")
            self.assertEqual([str(r.url) for r in sent],[FIRST,ROOT+next_value])
            self.assertEqual(host.reserved,0)

        # One byte over the same approved query_bytes budget must not dispatch.
        too_long="?page=37&sort=asc&cursor="+quote_plus("x"*25,safe="~")
        with exercise(lambda r:httpx.Response(200,json=data(1,too_long)),change=change) as (app,host,sent):
            with self.assertRaises(SourceError):
                search(app)
            self.assertEqual(len(sent),1)
            self.assertEqual(host.reserved,0)

    def test_host_denies_forged_scope_body_or_reserve(self):
        for bad in ("origin","parent","version","body","reserve","missing","session","run","index"):
            observed=[]
            def forged(client,session,run,rule,index,parent,body,mime,extra,expires,**kw):
                if index==0:
                    return dispatch(client,session,run,rule,index,parent,body,mime,extra,expires,**kw)
                url=kw["destination"]
                method,_,accept=step_spec(rule,index,url)
                scope=scope_for("alpha",session,run,rule,index,parent,url)
                body_hash=hashlib.sha256(body).hexdigest()
                protected={k:hashlib.sha256(v.encode()).hexdigest() for k,v in extra.items()}
                if bad=="origin":
                    url="https://outside.invalid/search?page=37&sort=asc"
                    scope[11]["destination_v1"]=url
                elif bad=="parent":
                    scope[6]="0"*64
                elif bad=="version":
                    scope[11]["destination_v2"]=scope[11].pop("destination_v1")
                elif bad=="body":
                    body_hash=hashlib.sha256(b"xx").hexdigest()
                elif bad=="missing":
                    scope[11].pop("destination_v1")
                elif bad=="session":
                    scope[1]="different-session"
                elif bad=="run":
                    scope[2]="different-run"
                elif bad=="index":
                    scope[5]=0
                identity=wire_digest(method,url,mime,accept,body_hash,protected,scope)
                grant=client.budget_authority.bind_step(scope=scope,body_hash=body_hash,
                           size=len(body),mime=mime,headers=protected,identity=identity)
                observed.append(bool(grant))
                if bad=="reserve" and grant:
                    observed.append(bool(client.budget_authority.reserve_dispatch(bank_id="alpha",
                        operation=rule["operation"],exact_url=THIRD,method=method,request_bytes=len(body),
                        max_response_bytes=rule["max_bytes"],deadline_seconds=1,grant=grant,identity=identity)))
                raise SourceError("blocked")
            with self.subTest(bad=bad),patch("shahab_mcp_core.read_flow.dispatch",side_effect=forged),exercise(
                    lambda r:httpx.Response(200,json=data(1,SECOND)),change=config) as (app,host,sent):
                with self.assertRaises(SourceError):search(app)
                # Assert outside the worker exception boundary: a swallowed assertion is not evidence.
                self.assertEqual(observed,[True,False] if bad=="reserve" else [False])
                self.assertEqual(len(sent),1)
                self.assertEqual(host.reserved,0)
