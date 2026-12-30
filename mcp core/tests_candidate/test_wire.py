import asyncio
from contextlib import contextmanager
import datetime as dt
import http.server
from pathlib import Path
import socket
import ssl
import tempfile
import threading
import unittest

from shahab_mcp_core import read_wire as w
from test_payload import payload_plan
from test_read_flow import exercise,search,SourceError

DATA='{"data":{"فهرست":[{"کد":"01"}]}}'.encode()


def certificate(root):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    name=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,"alpha.example.test")])
    now=dt.datetime.now(dt.timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now-dt.timedelta(minutes=1))
        .not_valid_after(now+dt.timedelta(days=1)).add_extension(x509.SubjectAlternativeName(
            [x509.DNSName("alpha.example.test")]),critical=False).sign(key,hashes.SHA256()))
    ca=root/"test.pem"
    ca.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    private=root/"key.pem"
    private.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption()))
    return ca,private


@contextmanager
def server(version,received,oracle=None):
    from hypercorn.config import Config
    from hypercorn.asyncio import serve
    from hypercorn.asyncio.run import worker_serve
    from hypercorn.utils import wrap_app
    with tempfile.TemporaryDirectory() as td:
        ca,key=certificate(Path(td))
        def payload(v,body):
            received.append((v,w.decode(body,["gzip"],4096,100)))
            return w.encode(oracle(received[-1][1]) if oracle else DATA,["deflate","gzip"])
        if version=="1.0":
            class Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self,*a):
                    pass
                def do_POST(self):
                    data=payload(self.request_version.split("/")[-1],self.rfile.read(int(self.headers["Content-Length"])))
                    self.send_response(200)
                    self.send_header("Content-Type","application/json")
                    self.send_header("Content-Encoding","deflate, gzip")
                    self.send_header("Content-Length",str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
            srv=http.server.HTTPServer(("127.0.0.1",0),Handler)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(ca,key)
            srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
            t=threading.Thread(target=srv.serve_forever,daemon=True)
            t.start()
            try:
                yield srv.server_port,ca
            finally:
                srv.shutdown()
                srv.server_close()
                t.join()
            return
        stop=threading.Event()
        ready=threading.Event()
        async def shutdown():
            while not stop.is_set():
                await asyncio.sleep(.01)
        async def app(scope,receive,send):
            if scope["type"]=="lifespan":
                await receive()
                await send({"type":"lifespan.startup.complete"})
                await receive()
                await send({"type":"lifespan.shutdown.complete"})
                return
            body=bytearray()
            while True:
                event=await receive()
                body.extend(event["body"])
                if not event.get("more_body"):
                    break
            data=payload(scope["http_version"],bytes(body))
            await send(dict(type="http.response.start",status=200,headers=[
                (b"content-type",b"application/json"),(b"content-encoding",b"deflate, gzip")]))
            await send(dict(type="http.response.body",body=data))
        cfg=Config()
        cfg.certfile=str(ca)
        cfg.keyfile=str(key)
        cfg.bind=["127.0.0.1:0"]
        cfg.quic_bind=["127.0.0.1:0"] if version=="3" else []
        cfg.errorlog=None
        socks=cfg.create_sockets()
        port=(socks.quic_sockets if version=="3" else socks.secure_sockets)[0].getsockname()[1]
        async def run():
            async def signal():
                await asyncio.sleep(.15)
                ready.set()
            task=asyncio.create_task(signal())
            await worker_serve(wrap_app(app,cfg.wsgi_max_body_size,"asgi"),cfg,sockets=socks,shutdown_trigger=shutdown)
            await task
        t=threading.Thread(target=asyncio.run,args=(run(),),daemon=True)
        t.start()
        try:
            if not ready.wait(4):
                raise RuntimeError("local server failed")
            yield port,ca
        finally:
            stop.set()
            t.join(5)


def wire(version):
    return dict(version=version,request=["gzip"],response=["deflate","gzip"],raw_limit=4096,ratio=100)


class WireTests(unittest.TestCase):
    def test_compression(self):
        for code in sorted(w.CODES):
            with self.subTest(code=code):
                raw=w.encode(DATA,[code])
                self.assertEqual(w.decode(raw,[code],4096,100),DATA)
                with self.assertRaises(Exception):
                    w.decode(raw[:-2],[code],4096,100)
                with self.assertRaises(Exception):
                    w.decode(w.encode(b"x"*10000,[code]),[code],10000,2)

    def test_loopback(self):
        for version in ("1.0","1.1","2","3"):
            received=[]
            def configure(p):
                r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
                r["steps"][0]["wire"]=wire(version)
            with self.subTest(version=version),server(version,received) as (port,ca),exercise(
                    lambda req:w.perform(req,"127.0.0.1",port,ca),change=configure) as (a,h,sent):
                result=search(a)
                self.assertEqual(result.status,"ok")
                self.assertEqual(received,[(version,'{"q":"سلام"}'.encode())])
                self.assertEqual(h.used,len(DATA))

    def test_version_denial(self):
        def configure(p):
            r=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
            r["steps"][0]["wire"]=wire("2")
        received=[]
        with server("1.0",received) as (port,ca),exercise(
                lambda req:w.perform(req,"127.0.0.1",port,ca),change=configure) as (a,h,sent):
            with self.assertRaises(SourceError):
                search(a)
            self.assertFalse(received)
            self.assertEqual(h.reserved,0)

    def test_private_before_connect(self):
        from unittest.mock import patch
        with patch("socket.getaddrinfo",return_value=[(0,0,0,"",("127.0.0.1",443))]),self.assertRaises(SourceError):
            w.resolve("alpha.example.test")

    def test_mixed_dns_wire_uses_only_public_pinned_literal(self):
        from unittest.mock import patch
        import httpx
        req = httpx.Request("GET", "https://alpha.example.test/public")
        answers = [(2,1,6,"",("10.1.2.3",443)),
                   (2,1,6,"",("93.184.216.34",443)),
                   (2,1,6,"",("192.168.1.2",443))]
        with patch("socket.getaddrinfo",return_value=answers) as dns, \
             patch.object(w,"perform") as perform:
            w.send(req)
        dns.assert_called_once_with("alpha.example.test",443,type=socket.SOCK_STREAM)
        perform.assert_called_once_with(req,"93.184.216.34",443,None)

    def test_wire_all_nonpublic_has_no_dispatch(self):
        from unittest.mock import patch
        import httpx
        req = httpx.Request("GET", "https://alpha.example.test/public")
        with patch("socket.getaddrinfo",return_value=[(2,1,6,"",("10.1.2.3",443))]), \
             patch.object(w,"perform") as perform:
            with self.assertRaises(SourceError) as raised:
                w.send(req)
            self.assertEqual(raised.exception.code,"blocked_destination")
            perform.assert_not_called()

    def test_wire_peer_must_match_pinned_literal(self):
        w._verify_direct_peer("93.184.216.34", b"93.184.216.34")
        w._verify_direct_peer("2606:4700:4700::1111",b"2606:4700:4700:0:0:0:0:1111")
        for peer in (b"10.1.2.3", b"1.1.1.1", b"", b"not-an-ip", b"\xff"):
            with self.subTest(peer=peer), self.assertRaises(SourceError) as raised:
                w._verify_direct_peer("93.184.216.34",peer)
            self.assertEqual(raised.exception.code,"blocked_destination")
