"""Policy layer probes with real HTTPX extraction. No live transport."""
import json
from pathlib import Path
import secrets
import unittest
from unittest.mock import patch
import httpx
from shahab_mcp_core.read_cookies import validate, receive, outgoing

ORACLE = Path(__file__).resolve().parents[1]/"reports/POST-READ-UNIFIED/session-cookie-v3/oracle"
V = json.loads((ORACLE/"cookie_binding_vectors.json").read_bytes())
HOST = "branches.fixture.invalid"
BASE = "https://" + HOST
START = BASE + "/fa/page/100550.html"
T0 = 1893456000


def slot(name="sid", path="/", domain=None, secure=True, persistent=False,
         mode="required", http_only=True, **extra):
    return dict(name=name, path=path, origin=HOST, domain=domain, http_only=http_only,
                policy_v2=dict(secure=secure, persistent=persistent, mode=mode), **extra)


class Probe(unittest.TestCase):
    def setUp(self):
        self.offset = 0
        clock = patch("time.time", side_effect=lambda: T0 + self.offset)
        clock.start()
        self.addCleanup(clock.stop)
        self.value = secrets.token_hex(16)

    def start(self, slots, headers, url=START, *, private_values=None):
        self.jar = httpx.Cookies()
        self.rule = dict(resources={}, steps=[dict(url=url)], cookies=slots)
        for key in slots:
            validate(self.rule, key, {HOST})
        response = httpx.Response(200, request=httpx.Request("GET", url),
            headers=[("Set-Cookie", h.replace("<fresh>", self.value)) for h in headers])
        self.jar.extract_cookies(response)
        self.before = len(self.jar.jar)
        return receive(self.rule, dict(url=url, set=list(slots)), self.jar, response.headers,
                       secrets=private_values)

    def send(self, *keys, url=START):
        return outgoing(self.rule, dict(method="POST", url=url, send=list(keys)),
                        self.jar, T0+60)

    def exact(self, name="sid", url=START, deadline=T0+60):
        header, until = self.send(name, url=url)
        self.assertTrue(header == name+"="+self.value, "wrong cookie bytes")
        self.assertEqual(until, deadline)


class Policy(Probe):
    def test_A01(self):
        for v in V["A01"]:
            with self.subTest(id=v["id"]):
                self.offset = 0
                h = v["input"]["Set-Cookie"]
                domain = HOST if "Domain=" in h else None
                persistent = "persistent" in v["id"]
                self.start({"sid":slot(domain=domain, persistent=persistent)}, [h])
                item, = self.jar.jar
                self.assertEqual((item.secure,item.domain_specified,item.discard),
                                 (True, bool(domain), not persistent))
                self.offset = 1
                self.exact(deadline=T0+(40 if persistent else 60))

    def test_A02(self):
        for case,url,path in [("missing_path_page",START,"/fa/page"),("missing_path_root",BASE+"/start","/")]:
            with self.subTest(id=case):
                self.start({"sid":slot(path=path)}, ["sid=<fresh>; Secure; HttpOnly"],url)
                self.assertEqual([c.path for c in self.jar.jar],[path])
                self.exact(url=url)

    def test_A03(self):
        with self.subTest(id="case"):
            self.assertEqual(self.start({"noise":slot("noise", mode="ignore", http_only=False)},
                                        ["noise=<fresh>; Secure; Path=/"]), {})
            self.assertEqual((self.before,len(self.jar.jar)),(1,0))
            request = httpx.Request("GET", START)
            self.jar.set_cookie_header(request)
            self.assertNotIn("cookie",request.headers)

    def test_A05(self):
        with self.subTest(id="case"):
            self.start({"sid":slot(), "noise":slot("noise",mode="ignore",http_only=False)},
                       ["sid=<fresh>; Secure; Path=/; HttpOnly","noise=<fresh>; Secure; Path=/"])
            self.assertEqual(self.before,2)
            self.assertEqual([c.name for c in self.jar.jar],["sid"])
            self.exact()

    def test_G60_discard_parent_cookie_without_ancestral_authority(self):
        private_values = set()
        noise = slot("noise", domain="fixture.invalid", mode="ignore",
                     secure=False, http_only=False)
        changed = self.start({"sid":slot(), "noise":noise},
                             ["sid=<fresh>; Secure; Path=/; HttpOnly",
                              'noise="discard-value"; Domain=.fixture.invalid; Path=/'],
                             private_values=private_values)
        self.assertEqual(changed, {"sid":self.value})
        self.assertEqual(private_values, {'"discard-value"', 'discard-value'})
        self.assertEqual(self.before, 2)
        self.assertEqual([c.name for c in self.jar.jar], ["sid"])
        self.exact()
        for key, url in (("noise", START), ("sid", "https://fixture.invalid/"),
                         ("sid", "https://other.fixture.invalid/")):
            with self.subTest(key=key,url=url), self.assertRaises(ValueError):
                self.send(key, url=url)
        for domain, mode in (("fixture.invalid","required"),
                             ("fixture.invalid","optional"),
                             ("invalid","ignore"), ("other.invalid","ignore")):
            with self.subTest(domain=domain,mode=mode), self.assertRaises(ValueError):
                self.start({"noise":slot("noise",domain=domain,mode=mode,
                                         secure=False,http_only=False)}, [])
        with self.assertRaises(ValueError):
            self.start({"sid":slot()}, ["sid=<fresh>; Secure; Path=/; HttpOnly",
                                         "noise=discard-value; Domain=.fixture.invalid; Path=/"])

    def test_A11(self):
        with self.subTest(id="required_absent"), self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
            self.start({"sid":slot()},[])

    def test_A12(self):
        with self.subTest(id="optional_absent"):
            self.assertEqual(self.start({"sid":slot(mode="optional")},[]),{})
            self.assertEqual(self.send("sid"),("",T0+60))



from contextlib import contextmanager


@contextmanager
def local_peer(Peer):
    import datetime
    import http.server
    import ssl
    import tempfile
    import threading
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key = rsa.generate_private_key(public_exponent=65537,key_size=2048)
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,HOST)])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=1))
            .not_valid_after(now+datetime.timedelta(hours=1)).add_extension(
                x509.SubjectAlternativeName([x509.DNSName(HOST)]),critical=False).sign(key,hashes.SHA256()))
    with tempfile.TemporaryDirectory() as td, http.server.HTTPServer(("127.0.0.1",0),Peer) as server:
        ca = Path(td)/"ca.pem"
        private = Path(td)/"key.pem"
        ca.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        private.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(ca,private)
        server.socket = ctx.wrap_socket(server.socket,server_side=True)
        worker = threading.Thread(target=server.serve_forever,args=(.02,),daemon=True)
        worker.start()
        try:
            yield server, ca, now
        finally:
            server.shutdown()
            worker.join()


class FourCookiePeer(unittest.TestCase):
    def exercise(self, profile):
        import datetime
        import http.server
        import socket
        import ssl
        import tempfile
        import threading
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        fixture = json.loads((ORACLE/"fixture.json").read_bytes())
        expected = json.loads((ORACLE/(profile+"-trace.json")).read_bytes())["requests"]
        policy = fixture["profiles"][profile]
        headers = []
        values = {}
        for i, raw in enumerate(fixture["cookie_headers"], 1):
            value = secrets.token_hex(18)
            values[raw.split("=")[0]] = value
            headers.append(raw.replace(f"<S{i}>",value))
        slots = {}
        for name, data in fixture["cookie_slots"].items():
            options = dict(data)
            options["domain"] = None if options.pop("host_only") else HOST
            slots[name] = slot(name, mode="ignore" if name in policy["ignore"] else "required", **options)
        rule = dict(resources={}, steps=[dict(url=START)], cookies=slots)
        for key in slots:
            validate(rule, key, {HOST})
        events = []

        class Peer(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                observed = self.headers.get_all("Cookie", [])
                lines = [p for line in observed for p in line.split("; ")]
                events.append((self.command,self.path,sorted(lines),len(observed)))
                self.send_response(200)
                if len(events) == 1:
                    for raw in headers:
                        self.send_header("Set-Cookie",raw)
                self.end_headers()

            do_POST = do_GET

        with local_peer(Peer) as (server, ca, now):
            resolve = socket.getaddrinfo

            def local(host,port,*args,**kwargs):
                self.assertEqual((host,port),(HOST,443))
                return resolve("127.0.0.1",server.server_port,*args,**kwargs)

            with patch("socket.getaddrinfo",local), httpx.Client(
                    verify=ssl.create_default_context(cafile=str(ca)),trust_env=False) as client:
                response = client.get(START)
                self.assertEqual(len(client.cookies.jar),4)
                changed = receive(rule,dict(url=START,set=list(slots)),client.cookies,response.headers)
                self.assertEqual(sorted(changed), sorted(policy["accept"]))
                self.assertEqual(sorted(c.name for c in client.cookies.jar), sorted(policy["accept"]))
                for method,path in (("GET",fixture["nonce_path"]),("POST",fixture["form_path"])):
                    keys = [k for k in slots if k in changed and path.startswith(slots[k]["path"])]
                    step = dict(url=BASE+path,method=method,send=keys)
                    header,_ = outgoing(rule,step,client.cookies,now.timestamp()+60)
                    client.send(httpx.Request(method,BASE+path,headers={"Cookie":header}))
        self.assertEqual(len(events),3)
        for event, target in zip(events,expected,strict=True):
            self.assertEqual(event[:2],(target["method"],target["path"]))
            wanted = sorted(k+"="+values[k] for k in target["cookie_names"])
            self.assertEqual(event[3],int(bool(wanted)))
            self.assertTrue(event[2] == wanted,"wire cookie mismatch")

    def test_A06(self):
        with self.subTest(id="four_received_two_accepted"):
            self.exercise("I01")

    def test_A13(self):
        with self.subTest(id="four_received_four_accepted"):
            self.exercise("I02")
