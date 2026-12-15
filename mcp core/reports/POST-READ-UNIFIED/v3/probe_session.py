"""R18. Exercise the installed wheel through the Host and a synthetic TLS listener."""
import http.server
import httpx
from pathlib import Path
import ssl
import sys
import tempfile
import threading
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"tests_candidate"))
from test_composition import case
from test_wire import DATA, certificate, exercise, search, SourceError, w


class Sessions(unittest.TestCase):
    def test_tls(self):
        with tempfile.TemporaryDirectory() as tmp:
            ca,key=certificate(Path(tmp))
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(ca,key)
            for secure in (False,True):
                for approved in (False,True):
                    for path in ("", "; Path=/public", "; Path=/elsewhere"):
                        with self.subTest(secure=secure,approved=approved,path=path):
                            self.exchange(ctx,ca,secure,approved,path)

    def exchange(self,ctx,ca,secure,approved,path):
        events=[]
        class Peer(http.server.BaseHTTPRequestHandler):
            protocol_version="HTTP/1.1"
            def log_message(self,*args):
                pass
            def do_GET(self):
                self.reply(b"<form></form>","text/html")
            def do_POST(self):
                self.reply(DATA,"application/json")
            def reply(self,raw,mime):
                events.append([self.requestline,self.headers.get_all("Cookie"),
                               self.rfile.read(int(self.headers.get("Content-Length","0"))),
                               self.connection.version()])
                self.send_response(200)
                if self.command=="GET":
                    self.send_header("Set-Cookie","sid=session; HttpOnly"+path+("; Secure" if secure else ""))
                    self.send_header("Set-Cookie","zone=local; Path=/; Secure")
                self.send_header("Content-Type",mime)
                self.send_header("Content-Length",str(len(raw)))
                self.send_header("Connection","close")
                self.end_headers()
                self.wfile.write(raw)

        def configure(p):
            rule=case(p,("json",{},{}),"json","session")
            sid=dict(name="sid",origin="alpha.example.test",path="/public",domain=None,http_only=True)
            if approved:
                sid["legacy_tls_session"]=True
            rule["cookies"]["sid"]=sid
            for step,part in zip(rule["steps"],("form","lookup"),strict=True):
                step["url"]="https://alpha.example.test/public/"+part
                if step["method"]=="POST":
                    step["wire"]=dict(version="1.1",request=[],response=[],raw_limit=4096,ratio=10)

        allowed=(secure or approved) and path!="; Path=/elsewhere"
        with http.server.HTTPServer(("127.0.0.1",0),Peer) as server:
            server.socket=ctx.wrap_socket(server.socket,server_side=True)
            worker=threading.Thread(target=server.serve_forever,args=(.02,),daemon=True)
            worker.start()
            try:
                def deliver(req):
                    if req.method=="POST":
                        return w.perform(req,"127.0.0.1",server.server_port,ca)
                    # GET uses HTTPX. Connect only to the synthetic peer and
                    # verify the original approved hostname against its CA.
                    with httpx.Client(verify=ssl.create_default_context(cafile=ca),trust_env=False) as client:
                        return client.get(req.url.copy_with(host="127.0.0.1",port=server.server_port),
                                          headers=req.headers,extensions={"sni_hostname":req.url.host})
                with exercise(deliver, change=configure) as (app,h,sent):
                    if allowed:
                        self.assertEqual(search(app).status,"ok")
                    else:
                        with self.assertRaises(SourceError):
                            search(app)
                    self.assertEqual(h.reserved,0)
                    self.assertEqual(h.requests,1+int(allowed))
            finally:
                server.shutdown()
                worker.join()
        print(secure,approved,repr(path),events)
        expected=[["GET /public/form HTTP/1.1",None,b""]]
        if allowed:
            expected.append(["POST /public/lookup HTTP/1.1",["sid=session; zone=local"],b"{}"])
        self.assertEqual([event[:3] for event in events],expected)
        for event in events:
            self.assertIn(event[3],["TLSv1.2","TLSv1.3"])


if __name__=="__main__":
    unittest.main(verbosity=2)
