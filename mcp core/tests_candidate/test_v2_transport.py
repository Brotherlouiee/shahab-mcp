"""Loopback HTTP/1.1 oracle with stdlib TLS and chunk decoder."""
from contextlib import contextmanager
import http.server
from pathlib import Path
import ssl
import tempfile
import threading
import unittest
from test_wire import certificate, DATA, server
from test_read_flow import exercise, search, SourceError
from test_payload import payload_plan
from shahab_mcp_core import read_wire as w


@contextmanager
def local(observed):
    class Service(http.server.BaseHTTPRequestHandler):
        protocol_version="HTTP/1.1"
        def log_message(self,*args):
            pass
        def handle_expect_100(self):
            observed.append("continue")
            return super().handle_expect_100()
        def do_POST(self):
            from http.client import HTTPResponse
            # Reuse the standard chunk reader on a synthetic request body.
            reader=HTTPResponse(self.connection)
            reader.fp.close()
            reader.fp=self.rfile
            reader.chunk_left=None
            reader.chunked=True
            observed.append((self.headers,reader.read()))
            self.send_response(200)
            for name,value in (("Content-Type","application/json"),("Transfer-Encoding","chunked"),
                               ("Trailer","X-Cursor"),("Connection","close")):
                self.send_header(name,value)
            self.end_headers()
            self.wfile.write(b"%x\r\n"%len(DATA)+DATA+b"\r\n0\r\nX-Cursor: approved\r\n\r\n")
    with tempfile.TemporaryDirectory() as td:
        ca,key=certificate(Path(td))
        with http.server.HTTPServer(("127.0.0.1",0),Service) as srv:
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(ca,key)
            srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
            t=threading.Thread(target=srv.serve_forever,daemon=True)
            t.start()
            try:
                yield srv.server_port,ca
            finally:
                srv.shutdown()
                t.join()


def configure(p):
    r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
    step=r["steps"][0]
    step.update(wire={"version":"1.1","request":[],"response":[],"ratio":10,"raw_limit":4096,
                      "chunked":True,"continue":True,"trailer":"X-Cursor"},quality="0.9")
    step["headers"].update({"Accept-Language":"fa-IR, en;q=0.5","X-API-Version":"2"})
    return step


class Transport(unittest.TestCase):
    def test_wire(self):
        events=[]
        def respond(req):
            response=w.perform(req,"127.0.0.1",port,ca)
            self.assertEqual(response.headers["X-Cursor"],"approved")
            return response
        with local(events) as (port,ca),exercise(respond,change=configure) as (a,h,sent):
            self.assertEqual(search(a).status,"ok")
            self.assertEqual(h.used,len(DATA))
            self.assertEqual(events[0],"continue")
            headers,body=events[1]
            self.assertNotIn("Content-Length",headers)
            self.assertEqual(headers["Transfer-Encoding"],"chunked")
            self.assertEqual(headers["Accept"],"application/json;q=0.9")
            self.assertEqual(headers["Accept-Language"],"fa-IR, en;q=0.5")
            self.assertEqual(headers["X-API-Version"],"2")
            self.assertEqual(body,'{"q":"سلام"}'.encode())

    def test_contract(self):
        for bad in (lambda s:s.update(quality="0.000"),lambda s:s.update(quality="1.1"),
                    lambda s:s["wire"].update(version="2"),lambda s:s["wire"].update(trailer="Authorization"),
                    lambda s:s["headers"].update({"Accept-Language":"en;q=1.5"}),
                    lambda s:s["headers"].update({"X-API-Version":"a\r\nB: c"})):
            with self.assertRaises(ValueError),exercise(lambda req:self.fail(),change=lambda p:bad(configure(p))):
                self.fail()

    def test_untrusted_ca(self):
        events=[]
        with server("1.0",events) as (port,ca),exercise(
            lambda req:w.perform(req,"127.0.0.1",port,None),change=configure) as (a,h,sent):
            with self.assertRaises(SourceError):
                search(a)
            self.assertEqual(events,[])
            self.assertEqual((h.requests,h.reserved),(1,0))


class Status(unittest.TestCase):
    def test_preconditions(self):
        import httpx
        from hashlib import sha256
        from copy import deepcopy
        for code in (204,205,206,304):
            for bad in (False,True):
                def change(p):
                    r=payload_plan(p,"json","application/json",{})
                    first=deepcopy(r["steps"][0])
                    condition=dict(status=code)
                    if code==206:
                        condition.update(start=1,end=2,size=5,sha256=sha256(b"ab").hexdigest())
                    if code==304:
                        condition.update(etag='"v1"')
                    first.update(id="probe",method="GET",codec=None,mapping={},precondition=condition)
                    r["steps"].insert(0,first)
                def respond(req):
                    if req.method=="POST":
                        return httpx.Response(200,content=DATA,headers={"content-type":"application/json"})
                    if code==206:
                        self.assertEqual(req.headers["range"],"bytes=1-2")
                        return httpx.Response(code,headers={"content-type":"application/json","Content-Range":"bytes 1-2/5"},
                                              content=b"aa" if bad else b"ab")
                    if code==304:
                        self.assertEqual(req.headers["if-none-match"],'"v1"')
                        return httpx.Response(code,headers={"ETag":'"v2"' if bad else '"v1"'})
                    return httpx.Response(code,content=b"?" if bad else b"")
                with self.subTest(code=code,bad=bad),exercise(respond,change=change) as (a,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(a)
                    else:
                        result=search(a)
                        self.assertEqual(result.status,"ok")
                        self.assertEqual(result.sources[0]["status_code"],code)
                    self.assertEqual(h.requests,1 if bad else 2)
