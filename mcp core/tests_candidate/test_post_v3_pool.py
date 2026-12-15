"""A01.8/A04.1/A05.1. Independent TLS peers, chunk frames and cancellation."""
from contextlib import contextmanager
from copy import deepcopy
import gzip
import http.server
from pathlib import Path
import socket
import ssl
import tempfile
import threading
import time
import unittest

from test_wire import certificate, DATA, exercise, search, SourceError, w
from test_payload import payload_plan

ENCODED = gzip.compress(DATA,mtime=0)
FRAME = b"%x\r\n"%len(ENCODED) + ENCODED + b"\r\n0\r\n\r\n"


@contextmanager
def origin(fault=None):
    events, failures = [], []
    started, release, disconnected = threading.Event(), threading.Event(), threading.Event()
    class Service(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self,*args):
            pass
        def do_POST(self):
            events.append((self.client_address,self.headers.get("Host"),self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Transfer-Encoding","chunked")
            self.send_header("Content-Encoding","gzip")
            self.end_headers()
            if fault == "stall":
                started.set()
                self.connection.settimeout(5)
                try:
                    if self.connection.recv(1)==b"":
                        disconnected.set()
                except (ConnectionResetError,ssl.SSLEOFError):
                    disconnected.set()
                except socket.timeout:
                    failures.append("client did not close")
                self.close_connection=True
                return
            frame = FRAME
            if fault == "chunk":
                frame = b"zz\r\n"+frame
            if fault == "crc":
                frame = frame.replace(ENCODED,ENCODED[:-8]+bytes(8))
            self.wfile.write(frame)
    class Listener(http.server.ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            failures.append("unexpected peer error")
    with tempfile.TemporaryDirectory() as td, Listener(("127.0.0.1",0),Service) as server:
        ca,key=certificate(Path(td))
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(ca,key)
        server.socket=ctx.wrap_socket(server.socket,server_side=True)
        worker=threading.Thread(target=server.serve_forever,args=(.02,),daemon=True)
        worker.start()
        try:
            yield server.server_port,ca,events,started,disconnected
        finally:
            server.shutdown()
            worker.join()
            if failures:
                raise AssertionError(failures)


def configure(p, count=1, reuse=True):
    r = payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
    step = r["steps"][0]
    step["wire"]=dict(version="1.1",request=[],response=["gzip"],raw_limit=len(ENCODED),ratio=10)
    if reuse:
        step["wire"]["reuse"]=True
    r["steps"]=[dict(deepcopy(step),id="s"+str(i)) for i in range(count)]


class Pool(unittest.TestCase):
    def test_pool(self):
        for reuse in (True,False):
            with self.subTest(reuse=reuse), origin() as first, origin() as second:
                def send(req):
                    port,ca,*_ = first if len(sent)<3 else second
                    return w.perform(req,"127.0.0.1",port,ca)
                with exercise(send,change=lambda p:configure(p,3,reuse)) as (app,h,sent):
                    self.assertEqual(search(app).status,"ok")
                    self.assertEqual((h.requests,h.used,h.reserved),(3,len(DATA)*3,0))
                    self.assertEqual([req.extensions["encoded_count"] for req in sent],[len(ENCODED)]*3)
                self.assertEqual(len(first[2]),2)
                self.assertEqual(len(second[2]),1)
                self.assertEqual(first[2][0][0]==first[2][1][0],reuse)
                for peer in (first,second):
                    for address,host,body in peer[2]:
                        self.assertEqual(host,"alpha.example.test:"+str(peer[0]))
                        self.assertEqual(body,'{"q":"سلام"}'.encode())
                print("A01.8 reuse",reuse,"connections",len({e[0] for e in first[2]}),
                      "wire/encoded/decoded",len(FRAME),len(ENCODED),len(DATA))

    def test_malformed(self):
        for fault in ("chunk","crc"):
            with self.subTest(fault=fault), origin(fault) as peer, exercise(
                    lambda req:w.perform(req,"127.0.0.1",peer[0],peer[1]),change=configure) as (app,h,sent):
                with self.assertRaises(SourceError):
                    search(app)
                self.assertEqual((h.requests,h.reserved,len(peer[2])),(1,0,1))

    def test_idle_cancel(self):
        with origin("stall") as peer, exercise(
                lambda req:w.perform(req,"127.0.0.1",peer[0],peer[1]),change=configure) as (app,h,sent):
            timing = []
            def cancel():
                if peer[3].wait(3):
                    timing.append(time.monotonic())
                    app.client.budget_authority.read_cancel_event.set()
            worker=threading.Thread(target=cancel,daemon=True)
            worker.start()
            with self.assertRaisesRegex(SourceError,"cancelled"):
                search(app)
            worker.join()
            self.assertTrue(peer[4].wait(1))
            elapsed = time.monotonic()-timing[0]
            self.assertLess(elapsed,3)
            self.assertEqual((h.requests,h.reserved,len(peer[2])),(1,0,1))
            print("A01.8 client closed after cancel",elapsed)
