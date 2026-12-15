"""R01/R02/R18. Exercise full policy validation and peer bytes independently."""
import http.server
from pathlib import Path
import ssl
import tempfile
import threading
import unittest
from unittest.mock import patch

import httpx

from test_composition import case
from test_payload import payload_plan
from test_wire import DATA, certificate, exercise, search, SourceError, w
from shahab_mcp_core.read_flow import step_spec
from shahab_mcp_core.source import SourceClient

BASE = "https://alpha.example.test"
TARGET = "/a%2Fb?q=a%26b&x=1&x=&q=2"
URL = BASE + TARGET + "#local"


def policy(p):
    step = payload_plan(p, "json", "application/json", {"q":{"$field":"q"}})["steps"][0]
    step.update(url=URL, wire=dict(version="1.1", request=[], response=[], ratio=10, raw_limit=4096))
    step["headers"].update({"x-approved-region":"IR", "X-Order":0, "Public-Flags":["A","B"],
                            "Accept-Language":"fa;q=1,en;q=0.5", "Accept-Charset":"utf-8"})
    step["public_headers"] = {
        "X-Approved-Region":dict(type="string", url=BASE+TARGET),
        "X-Order":dict(type="integer", url=BASE+TARGET),
        "Public-Flags":dict(type="list", url=BASE+TARGET)}
    return step


class Policy(unittest.TestCase):
    def test_peer(self):
        observed = []
        class Peer(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def do_POST(self):
                observed.append((self.raw_requestline, self.headers,
                                 self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(DATA)))
                self.end_headers()
                self.wfile.write(DATA)
            def log_message(self, *args):
                pass

        with tempfile.TemporaryDirectory() as root, http.server.HTTPServer(("127.0.0.1",0), Peer) as peer:
            ca, key = certificate(Path(root))
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(ca, key)
            peer.socket = context.wrap_socket(peer.socket, server_side=True)
            thread = threading.Thread(target=peer.serve_forever, args=(.02,), daemon=True)
            thread.start()
            try:
                with exercise(lambda req:w.perform(req,"127.0.0.1",peer.server_port,ca),
                              change=policy) as (app, authority, sent):
                    self.assertEqual(search(app).status, "ok")
                    self.assertEqual(str(sent[0].url), BASE+TARGET)
                    self.assertEqual(authority.requests, 1)
            finally:
                peer.shutdown()
                thread.join()
        [(line, headers, body)] = observed
        self.assertEqual(line, b"POST /a%2Fb?q=a%26b&x=1&x=&q=2 HTTP/1.1\r\n")
        self.assertEqual(body, '{"q":"سلام"}'.encode())
        for k,v in {"Origin":BASE, "Referer":BASE+"/form", "X-Requested-With":"XMLHttpRequest",
                    "X-Approved-Region":"IR", "X-Order":"0", "Public-Flags":"A, B",
                    "Accept-Language":"fa;q=1,en;q=0.5", "Accept-Charset":"utf-8"}.items():
            self.assertEqual(headers.get_all(k), [v])
        print("R01/R02 peer", line, headers.items(), body.hex())

    def test_denied(self):
        for name in ("Host", "Content-Length", "Transfer-Encoding", "Connection", "TE", "Trailer",
                     "Cookie", "Proxy-Authorization", "Authorization", "X-Api-Key", "X-CSRF-Token",
                     "X-HTTP-Method-Override", "Origin", "Forbidden space", "X-Bad\n"):
            def change(p):
                step = policy(p)
                step["public_headers"][name] = dict(type="string",url=BASE+TARGET)
                step["headers"][name] = "bad"
            with self.subTest(name=name), self.assertRaises(ValueError), exercise(
                    lambda req:self.fail(),change=change):
                self.fail()
        for mutate in (
                lambda s:s["headers"].update({"X-Order":True}),
                lambda s:s["headers"].update({"Unknown":"value"}),
                lambda s:s["headers"].update({"X-Approved-Region":"second"}),
                lambda s:s["headers"].update({"x-approved-region":"IR\r\nX:other"}),
                lambda s:s["public_headers"]["X-Order"].update(url=BASE+"/elsewhere")):
            with self.assertRaises(ValueError), exercise(lambda req:self.fail(),change=lambda p:mutate(policy(p))):
                self.fail()

    def test_host_tamper(self):
        original = SourceClient._send_read
        def alter(client,url,operation,method,body,mime,accept,headers,*args,**kw):
            headers["X-Approved-Region"] = "other"
            return original(client,url,operation,method,body,mime,accept,headers,*args,**kw)
        with patch.object(SourceClient,"_send_read",alter), exercise(
                lambda req:self.fail(),change=policy) as (app,authority,sent):
            with self.assertRaises(SourceError):
                search(app)
            self.assertEqual((sent,authority.requests),([],0))

    def test_unicode(self):
        for method in ("GET","POST"):
            step = dict(method=method, url="https://bücher.example/ب x%2Fy?q=é#local",accept="text/plain")
            rule = dict(steps=[step],pages=1,resources={})
            self.assertEqual(step_spec(rule,0)[1], "https://xn--bcher-kva.example/%D8%A8%20x%2Fy?q=%C3%A9")

    def test_unsafe_target(self):
        for url in (BASE+"/%xx",BASE+"/a/../search",BASE+"/%2e%2E/search",
                    BASE+"/%0D",BASE+"/%250a",BASE+"@other.invalid/search","http://alpha.example.test/"):
            def change(p):
                payload_plan(p,"json","application/json",{})["steps"][0]["url"] = url
            with self.subTest(url=url), self.assertRaises(ValueError), exercise(lambda req:self.fail(), change=change):
                self.fail()

    def test_legacy(self):
        for mode in ("approved","secure","default","domain","persistent","wrong-path","none","partition"):
            def change(p):
                rule = case(p, ("json",{},{}), "json", "session")
                if mode != "default":
                    rule["cookies"]["sid"] = dict(name="sid", origin="alpha.example.test",
                        path="/", domain=None, http_only=True, legacy_tls_session=True)

            def respond(req):
                if req.method == "GET":
                    suffix = {"domain":"; Domain=alpha.example.test", "persistent":"; Max-Age=600",
                              "secure":"; Secure", "none":"; SameSite=None", "partition":"; Partitioned"}.get(mode,"")
                    path = "/other" if mode=="wrong-path" else "/"
                    return httpx.Response(200,headers=[("Content-Type","text/html"),
                        ("Set-Cookie","sid=sample; HttpOnly; Path="+path+suffix),
                        ("Set-Cookie","zone=local; Secure; Path=/")],content=b"<form></form>")
                self.assertEqual(req.headers["Cookie"], "sid=sample; zone=local")
                return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)

            with self.subTest(mode=mode), exercise(respond,change=change) as (app,authority,sent):
                if mode in ("approved","secure"):
                    self.assertEqual(search(app).status, "ok")
                    self.assertEqual(len(sent),2)
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                    self.assertEqual(len(sent),1)
                self.assertEqual(authority.reserved,0)

    def test_cookie_downgrade(self):
        from shahab_mcp_core.read_cookies import outgoing, receive, validate
        for secure in (True,False):
            with self.subTest(secure=secure):
                rule = dict(resources={},steps=[dict(url=BASE+"/public/start")],
                            cookies=dict(sid=dict(name="sid",path="/public",domain=None,
                                origin="alpha.example.test",http_only=True,legacy_tls_session=True)))
                validate(rule, "sid", {"alpha.example.test"})
                jar = httpx.Cookies()
                headers = httpx.Headers({"Set-Cookie":"sid=local; Path=/public; HttpOnly"+
                                         ("; Secure" if secure else "")})
                req = httpx.Request("GET",BASE+"/public/start")
                jar.extract_cookies(httpx.Response(200,headers=headers,request=req))
                receive(rule,dict(url=str(req.url),set=["sid"]),jar,headers)
                step = dict(url=BASE+"/public/read",method="POST",send=["sid"])
                self.assertEqual(outgoing(rule,step,jar,100)[0],"sid=local")
                for target in ("http://alpha.example.test/public/read",BASE+"/publicity",
                               "https://beta.example.test/public/read"):
                    with self.assertRaises(ValueError):
                        outgoing(rule,dict(step,url=target),jar,100)
                with self.assertRaises(ValueError):
                    outgoing(rule,step,httpx.Cookies(),100)
