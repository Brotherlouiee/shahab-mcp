"""Loopback HTTP/1.1 oracle with stdlib TLS and chunk decoder."""
from contextlib import contextmanager
import http.server
from pathlib import Path
import ssl
import socket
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


@contextmanager
def local_peer(protocol,observed):
    """Fixed synthetic peer. No outbound socket or forwarding."""
    import socketserver
    with tempfile.TemporaryDirectory() as td:
        ca,key=certificate(Path(td))
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(ca,key)
        ctx.load_verify_locations(cafile=ca)
        ctx.verify_mode=ssl.CERT_REQUIRED
        class Peer(socketserver.BaseRequestHandler):
            def handle(self):
                sock=self.request
                sock.settimeout(4)
                with sock.makefile("rb",buffering=0) as f:
                    if protocol=="http":
                        observed.append(f.readline(256))
                        http.client.parse_headers(f)
                        sock.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
                    elif protocol=="socks5":
                        intro=f.read(2)
                        f.read(intro[1])
                        sock.sendall(b"\x05\x00")
                        observed.append(sock.recv(10,socket.MSG_WAITALL))
                        sock.sendall(b"\x05\x00\x00\x01\x7f\x00\x00\x01\x01\xbb")
                with ctx.wrap_socket(sock,server_side=True) as tls,tls.makefile("rb") as f:
                    observed.append(bool(tls.getpeercert()))
                    observed.append(f.readline(256))
                    headers=http.client.parse_headers(f)
                    observed.append(f.read(int(headers["Content-Length"])))
                    tls.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: "+
                                str(len(DATA)).encode()+b"\r\n\r\n"+DATA)
        with socketserver.TCPServer(("127.0.0.1",0),Peer) as srv:
            t=threading.Thread(target=srv.serve_forever,daemon=True)
            t.start()
            try:
                yield srv.server_address[1],ca,key
            finally:
                srv.shutdown()
                t.join()


class NetworkProfile(unittest.TestCase):
    def test_settings(self):
        import socket
        from unittest.mock import patch
        from test_read_flow import host
        for protocol in (None,"http","socks5"):
            observed=[]
            def change(p):
                step=configure(p)
                step["wire"]=dict(version="1.1",raw_limit=4096,ratio=10,request=[],response=[],
                                  network=dict(reference="local",proxy=protocol,mtls=True))
            with self.subTest(protocol=protocol),local_peer(protocol,observed) as (port,ca,key):
                def trusted(provider,*,host,reference):
                    self.assertEqual((host,reference),("alpha.example.test","local"))
                    return dict(address="127.0.0.1",port=port,certificate=ca,private_key=key)
                with exercise(lambda req:w.perform(req,"127.0.0.1",443 if protocol else port,ca),change=change) as (a,h,sent),patch.object(
                        host.Provider,"local_transport_settings",trusted,create=True):
                    self.assertEqual(search(a).status,"ok")
                    self.assertEqual(observed[-3:],[True,b"POST /search HTTP/1.1\r\n",'{"q":"سلام"}'.encode()])
                    if protocol=="http":
                        self.assertEqual(observed[0],b"CONNECT 127.0.0.1:443 HTTP/1.1\r\n")
                    if protocol=="socks5":
                        self.assertEqual(observed[0],bytes.fromhex("050100017f00000101bb"))
                    self.assertNotIn(str(key),h.audit.read_text())
                with exercise(lambda req:self.fail(),change=change) as (a,h,sent):
                    with self.assertRaises(SourceError):
                        search(a)
                    self.assertEqual(h.requests,0)


class ReadErrors(unittest.TestCase):
    def test_negotiation(self):
        import httpx
        def change(p):
            step=payload_plan(p,"json","application/json",{})["steps"][0]
            step["headers"].update({"accept-language":["fa","en;q=0.2"],"x-API-version":"2"})
            return step
        def answer(req):
            self.assertEqual(req.headers["Accept-Language"],"fa, en;q=0.2")
            self.assertEqual(req.headers["x-api-version"],"2")
            return httpx.Response(200,headers={"content-type":"application/json"},content=DATA)
        with exercise(answer,change=change) as (a,h,sent):
            self.assertEqual(search(a).status,"ok")
        for key,value in (("X-Api-Version","1"),("a\rb","bad"),("Cookie","secret"),("accept-language",["ok","en\n"])):
            with self.assertRaises(ValueError),exercise(answer,change=lambda p:change(p)["headers"].update({key:value})):
                self.fail()

    def test_errors(self):
        import httpx
        def change(p):
            payload_plan(p,"json","application/json",{})
        for code,cause in (("dns_error",socket.gaierror()),("tls_error",ssl.SSLError()),
                           ("protocol_error",httpx.RemoteProtocolError("sample")),("timeout",httpx.ReadTimeout("sample"))):
            def answer(req):
                if isinstance(cause,httpx.TransportError):
                    raise cause
                raise httpx.ConnectError("sample") from cause
            with exercise(answer,change=change) as (a,h,sent):
                with self.assertRaises(SourceError) as caught:
                    search(a)
                self.assertEqual(caught.exception.code,code)
                self.assertEqual((h.requests,h.reserved),(1,0))
        for status in (401,403,429,503):
            with exercise(lambda req:httpx.Response(status),change=change) as (a,h,sent):
                with self.assertRaises(SourceError) as caught:
                    search(a)
                self.assertEqual(caught.exception.status_code,status)
                self.assertEqual(len(sent),1)
