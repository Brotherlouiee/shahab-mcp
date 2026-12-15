"""A01.6/A01.7. Loopback only. RFC 9110 CONNECT and RFC 1928 IPv4."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import http.client
from pathlib import Path
import select
import socket
import socketserver
import ssl
import tempfile
import threading
import unittest
from unittest.mock import patch

from test_read_flow import host
from test_v2_transport import configure
from test_wire import DATA, certificate, exercise, search, SourceError, w


@contextmanager
def listener(handler):
    unexpected = []

    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            self.request.settimeout(5)
            try:
                handler(self.request)
            except Exception as exc:
                unexpected.append(exc)

    with socketserver.TCPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, args=(.02,), daemon=True)
        thread.start()
        try:
            yield server.server_address
        finally:
            server.shutdown()
            thread.join(6)
            if thread.is_alive():
                raise AssertionError("local listener did not stop")
            if unexpected:
                raise unexpected[0]


class TunnelTests(unittest.TestCase):
    def test_forward(self):
        for protocol in ("http", "socks5"):
            for fault in ("none", "cut", "untrusted", "wrong-client", "absent"):
                with self.subTest(protocol=protocol, fault=fault):
                    self.check_route(protocol, fault)
        for fault in ("none", "wrong-client", "absent"):
            with self.subTest(protocol=None, fault=fault):
                self.check_route(None, fault)

    def check_route(self, protocol, fault):
        direct, tunnels, identities, payloads, providers, failures, accepted = ([] for _ in range(7))
        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            root = Path(directory)
            ca, key = certificate(root)
            (root / "other").mkdir()
            other, other_key = certificate(root / "other")
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(ca, key)
            ctx.load_verify_locations(cafile=ca)
            ctx.verify_mode = ssl.CERT_REQUIRED

            def peer(sock):
                accepted.append(True)
                try:
                    with ctx.wrap_socket(sock, server_side=True) as tls, tls.makefile("rb") as f:
                        identities.append(sha256(tls.getpeercert(binary_form=True)).digest())
                        line = f.readline()
                        if not line:
                            failures.append("EOF")
                            return
                        headers = http.client.parse_headers(f)
                        payloads.append((line, f.read(int(headers["Content-Length"]))))
                        tls.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                                    b"Connection: close\r\nContent-Length: " +
                                    str(len(DATA)).encode() + b"\r\n\r\n" + DATA)
                except (ssl.SSLError, ConnectionResetError, BrokenPipeError, ConnectionAbortedError) as error:
                    if fault not in ("wrong-client", "untrusted") or payloads:
                        raise
                    failures.append(type(error).__name__)

            origin = stack.enter_context(listener(peer))
            trap = stack.enter_context(listener(lambda sock: direct.append(True)))
            port = trap[1] if protocol else origin[1]
            expected = (f"CONNECT 127.0.0.1:{port} HTTP/1.1\r\n".encode() if protocol == "http"
                        else bytes.fromhex("050100017f000001") + port.to_bytes(2, "big"))

            def forward(client):
                with client.makefile("rb") as f:
                    if protocol == "http":
                        tunnels.append(f.readline(256))
                        http.client.parse_headers(f)
                        reply = b"HTTP/1.1 200 Connection established\r\n\r\n"
                    else:
                        intro = f.read(2)
                        if intro[:1] != b"\x05" or 0 not in f.read(intro[1]):
                            return
                        client.sendall(b"\x05\x00")
                        tunnels.append(f.read(10))
                        reply = bytes.fromhex("050000017f00000101bb")
                if tunnels != [expected]:
                    return
                client.sendall(reply)
                if fault == "cut":
                    return
                # Forward only to this fixture's TLS listener, never to a supplied address.
                with socket.create_connection(origin, timeout=5) as remote:
                    partners = {remote: client, client: remote}
                    while True:
                        ready = select.select(list(partners), [], [], 5)[0]
                        if not ready:
                            return
                        for source in ready:
                            try:
                                block = source.recv(16384)
                                if not block:
                                    return
                                partners[source].sendall(block)
                            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError) as error:
                                if isinstance(error, ConnectionAbortedError) and fault not in ("wrong-client", "untrusted"):
                                    raise
                                return

            proxy = stack.enter_context(listener(forward))
            def provider(self, *, host, reference):
                providers.append((host, reference))
                cert, private = (other, other_key) if fault == "wrong-client" else (ca, key)
                return dict(address=proxy[0], port=proxy[1], certificate=cert, private_key=private)

            def change(plan):
                configure(plan)["wire"] = dict(version="1.1", raw_limit=4096, ratio=10,
                    request=[], response=[], network=dict(reference="local", proxy=protocol, mtls=True))

            def deliver(req):
                return w.perform(req, "127.0.0.1", port, other if fault == "untrusted" else ca)

            with patch.object(host.Provider, "local_transport_settings",
                              None if fault == "absent" else provider, create=True), exercise(
                                  deliver, change=change) as (app, authority, sent):
                if fault == "none":
                    self.assertEqual(search(app).status, "ok")
                    self.assertEqual(authority.used, len(DATA))
                else:
                    with self.assertRaises(SourceError) as caught:
                        search(app)
                    if fault == "untrusted":
                        self.assertEqual(caught.exception.code, "tls_error")
                    if fault == "absent":
                        self.assertEqual(caught.exception.code, "transport_profile_unavailable")
                self.assertEqual(authority.reserved, 0)
            stack.close()
            self.assertEqual(providers, [] if fault == "absent" else [("alpha.example.test", "local")])
            self.assertEqual(direct, [])
            self.assertEqual(tunnels, [expected] if protocol and fault != "absent" else [])
            self.assertEqual(accepted, [] if fault in ("cut", "absent") else [True])
            if fault == "none":
                fingerprint = sha256(ssl.PEM_cert_to_DER_cert(ca.read_text())).digest()
                self.assertEqual(identities, [fingerprint])
                self.assertEqual(payloads, [(b"POST /search HTTP/1.1\r\n", '{"q":"سلام"}'.encode())])
            else:
                self.assertEqual(payloads, [])
                if fault in ("wrong-client", "untrusted"):
                    self.assertEqual(len(failures), 1)
            print("A01.6/7", protocol, fault, "tunnel", len(tunnels), "direct-bypass", len(direct),
                  "TLS", len(accepted), "peer-errors", failures, "payloads", len(payloads))
