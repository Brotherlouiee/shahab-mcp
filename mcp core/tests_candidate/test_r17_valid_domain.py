"""R17 implementation probes, NOT independent acceptance or an owner kit.

No real bank traffic. Expected wire values are fixed by the test inputs and
RFC 6265 §§4.1.1, 5.2, 5.1.4; a real TLS peer checks the emitted request.
"""
import http.server
from pathlib import Path
import socket
import ssl
import sys
import time
import unittest
from unittest.mock import patch

import httpx
from test_session_cookie_policy import Probe, slot, HOST, BASE, START, local_peer
from shahab_mcp_core.read_cookies import validate, receive, outgoing
from shahab_mcp_core.read_codec import safe_xml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import owner_branches


class CookieDomain(Probe):
    def test_equal_known_attributes(self):
        for suffix, extras in (
                ("; HttpOnly", {}),
                ("; Path=/; path=/", {}),
                ("; SameSite=Strict; samesite=strict", {"same_site": "Strict"}),
                ("; Priority=High; FutureExtension=ignored; FutureFlag", {})):
            with self.subTest(suffix=suffix):
                changed = self.start({"internal": slot("sid", **extras)},
                                     ["sid=<fresh>; Path=/; Secure; HttpOnly" + suffix])
                self.assertEqual(changed, {"internal": self.value})
                jar_items = [c for c in self.jar.jar if c.name == "sid"]
                self.assertEqual(len(jar_items), 1)
                self.assertTrue(jar_items[0].secure)
                self.assertTrue(jar_items[0].has_nonstandard_attr("HttpOnly"))
                self.assertEqual(self.send("internal")[0], "sid=" + self.value)

    def test_wire_grammar_and_empty_not_deletion(self):
        for name, value in (("app.sid", ""), ("api%scope!", "A:%!#$&'()*+<=>?@[]^_"),
                            ("session", '"quoted:value"'), ("path", "value"),
                            ("n" * 100, "v" * 700)):
            with self.subTest(name=name):
                self.assertEqual(self.start({"internal": slot(name)},
                    [name + "=" + value + "; Path=/; Secure; HttpOnly"]),
                    {"internal": value})
                self.assertEqual(self.send("internal")[0], name + "=" + value)

        suffix = "; Path=/; Secure; HttpOnly"
        limit_value = "sid=" + "v" * (4096 - len("sid=") - len(suffix)) + suffix
        self.assertEqual(len(limit_value.encode("ascii")), 4096)
        self.assertEqual(self.start({"internal": slot("sid")}, [limit_value]),
                         {"internal": "v" * (4096 - len("sid=") - len(suffix))})
        self.assertEqual(self.send("internal")[0],
                         "sid=" + "v" * (4096 - len("sid=") - len(suffix)))
        with self.assertRaises(ValueError):
            self.start({"internal": slot("sid")}, [limit_value + "x"])
        self.assertEqual(len(self.jar.jar), 0)

    def test_scope_and_path_not_artificial_whitelist(self):
        for path in ("/a%20b", "/a~b:@", "/" + "a" * 300):
            with self.subTest(path=path):
                url = BASE + path + "/start"
                self.start({"internal": slot("sid", path=path)},
                           ["sid=<fresh>; Path=" + path + "; Secure; HttpOnly"], url)
                self.assertEqual(self.send("internal", url=url)[0], "sid=" + self.value)
                with self.assertRaises(ValueError):
                    self.send("internal", url=BASE + path + "x/start")
                with self.assertRaises(ValueError):
                    self.send("internal", url=url.replace("https:", "http:"))

    def test_conflicts_and_malformed_are_denied(self):
        for suffix in ("; Path=/different", "; Secure=1", "; HttpOnly=0",
                       "; Domain=other.invalid", "; SameSite=Lax; SameSite=Strict",
                       "; Max-Age=40; Max-Age=50", "; Version=1", "; Port=443",
                       "; Path=/; Path", "; Partitioned=false"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                self.start({"internal": slot("sid")},
                    ["sid=<fresh>; Path=/; Secure; HttpOnly" + suffix])
            self.assertEqual(len(self.jar.jar), 0)

    def test_unknown_cookie_and_repeated_header_not_new_authority(self):
        original = "sid=<fresh>; Path=/; Secure; HttpOnly"
        for extra in ("other=<fresh>; Path=/; Secure; HttpOnly", original):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.start({"internal": slot("sid")}, [original, extra])
            self.assertEqual(len(self.jar.jar), 0)

    def test_legacy_policy_not_relaxed(self):
        historic = slot("sid")
        del historic["policy_v2"]
        with self.assertRaises(ValueError):
            self.start({"sid": historic},
                       ["sid=<fresh>; Path=/; Secure; HttpOnly; HttpOnly"])


class WirePeer(unittest.TestCase):
    def test_real_tls_peer_exact_wire(self):
        # Independent local HTTPS server; the values and expected trace are
        # explicitly specified here, not computed from DUT output.
        slots = {"root": slot("root.sid"), "scoped": slot("scope%key", path="/fa/page"),
                 "drop": slot("noise", mode="ignore", secure=False)}
        rule = dict(resources={}, steps=[dict(url=START)], cookies=slots)
        for key in slots:
            validate(rule,key,{HOST})
        expected = [("GET", "/fa/page/100550.html", []),
                    ("GET", "/fa/index.php", ["root.sid="]),
                    ("POST", "/fa/page/100550.html", ['root.sid=; scope%key="a:b%!"'])]
        events = []

        class Peer(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                events.append((self.command,self.path,self.headers.get_all("Cookie",[])))
                self.send_response(200)
                if len(events) == 1:
                    self.send_header("Set-Cookie", "root.sid=; Path=/; Secure; HttpOnly; HttpOnly")
                    self.send_header("Set-Cookie", 'scope%key="a:b%!"; Secure; HttpOnly; secure; Priority=High')
                    self.send_header("Set-Cookie", "noise=ignored; Path=/; HttpOnly")
                self.end_headers()

            do_POST = do_GET

        with local_peer(Peer) as (server, ca, now):
            resolve = socket.getaddrinfo
            def local(host,port,*args,**kwargs):
                self.assertEqual((host,port),(HOST,443))
                return resolve("127.0.0.1",server.server_port,*args,**kwargs)
            with patch("socket.getaddrinfo",local), httpx.Client(
                    verify=ssl.create_default_context(cafile=str(ca)), trust_env=False) as client:
                r = client.get(START)
                detail = {}
                changed = receive(rule,dict(url=START,set=list(slots)),client.cookies,r.headers,detail)
                self.assertEqual(changed, {"root":"","scoped":'"a:b%!"'})
                self.assertEqual(detail,dict(received=3,accepted=2,ignored=1,rejected=0))
                self.assertEqual({c.name for c in client.cookies.jar},{"root.sid","scope%key"})
                for method,url,keys in (("GET",BASE+"/fa/index.php",["root"]),
                                        ("POST",START,["root","scoped"])):
                    header,_ = outgoing(rule,dict(method=method,url=url,send=keys),
                                        client.cookies,time.time()+60)
                    client.send(httpx.Request(method,url,headers={"Cookie":header}))
        self.assertEqual(events,expected)


class XmlDomain(unittest.TestCase):
    def test_declared_encoding_and_bom(self):
        for enc, declaration in (("utf-8","UTF-8"),("utf-16","UTF-16"),
                                 ("iso-8859-1","ISO-8859-1")):
            with self.subTest(encoding=enc):
                raw = ('<?xml version="1.0" encoding="' + declaration +
                       '"?><root>café</root>').encode(enc)
                self.assertEqual(safe_xml(raw).text,"café")

    def test_dtd_and_xinclude_still_denied_in_multiple_encodings(self):
        for enc in ("utf-8","utf-16"):
            for body in ('<!DOCTYPE root [<!ENTITY x "x">]><root>&x;</root>',
                         '<root xmlns:xi="http://www.w3.org/2001/XInclude"><xi:include href="file:///not-allowed"/></root>'):
                with self.subTest(encoding=enc,body=body), self.assertRaisesRegex(ValueError,"invalid_read_xml"):
                    safe_xml(body.encode(enc))
        for raw in (b"<root>\0</root>",b"<root>\xff</root>"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                safe_xml(raw)


class HarPresence(unittest.TestCase):
    def test_present_empty_is_not_absent(self):
        self.assertEqual(owner_branches.har_pairs({"text":"x=","params":[{"name":"x","value":""}]}),
                         [("x","")])
        with self.assertRaisesRegex(ValueError,"^HAR_INCOMPLETE$"):
            owner_branches.har_pairs({"params":[{"name":"x"}]})
        for text, expected in (("x=", [("x","")]), ("x=observed", [("x","observed")])):
            with self.subTest(text=text):
                self.assertEqual(owner_branches.har_pairs({"text":text,"params":[{"name":"x"}]}),expected)
        with self.assertRaisesRegex(ValueError,"^HAR_CONFLICT$"):
            owner_branches.har_pairs({"text":"x=observed&y=actual",
                                      "params":[{"name":"x"},{"name":"y","value":"different"}]})
        self.assertEqual(owner_branches.har_pairs({"text":"x=observed&y=%2B",
                         "params":[{"name":"x"},{"name":"y","value":"%2B"}]}),
                         [("x","observed"),("y","+")])

    def test_malformed_raw_never_echoes_value(self):
        for raw in ("missing-equals-secret-marker", "x=%ZZ", "x=%FF"):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError,"^HAR_ENCODING$"):
                owner_branches.har_pairs({"text":raw})


class SelectorDomain(unittest.TestCase):
    def html(self, raw):
        from types import SimpleNamespace
        from shahab_mcp_core.read_result import document
        return document(SimpleNamespace(content_type="text/html", body=raw))

    def test_css_real_selectors_multiple_values_and_raw_attribute(self):
        from shahab_mcp_core.read_plan import validate_source, extract, capture
        doc = self.html(b'<main class="panel"><div><input data-code="a" class="one  two">'
                        b'<input data-code="b" class="one"></div></main>')
        source = dict(kind="css", version=2, selector="main.panel div > input[data-code]", attr="data-code")
        step = dict(id="source", accept="text/html", bindings=[])
        validate_source(source,step)
        self.assertEqual(extract(source,doc,httpx.Headers(),{}),["a","b"])
        self.assertEqual(extract(dict(source,selector="input[data-code=a]",attr="class"),doc,httpx.Headers(),{}),
                         ["one  two"])
        dest = dict(id="dest", bindings=[dict(source=source, **{"from":"source"}, to="body",
                    name="codes", ttl=30, optional=False, schema=dict(type="array",items=dict(type="string"),
                    minItems=2,maxItems=2))])
        stored, secrets = {}, set()
        capture(dict(steps=[step,dest]),step,doc,httpx.Headers(),{},stored,secrets,100)
        self.assertEqual(stored[("dest","body","codes")],(["a","b"],130))
        dest["bindings"][0]["schema"] = dict(type="string")
        with self.assertRaises(ValueError) as ctx:
            capture(dict(steps=[step,dest]),step,doc,httpx.Headers(),{},{},set(),100)
        self.assertEqual(getattr(ctx.exception,"control",None),"FIELD_AMBIGUOUS")

    def test_namespace_aware_xpath_text_attribute_and_cardinality(self):
        from shahab_mcp_core.read_plan import validate_source, extract
        doc = safe_xml(b'<r xmlns:a="urn:a" xmlns:b="urn:b"><a:item id="first">x</a:item>'
                       b'<b:item id="second">y</b:item></r>')
        source = dict(kind="xpath",version=2,namespaces={"a":"urn:a","b":"urn:b"},
                      selector="//a:item/@id | //b:item/@id")
        validate_source(source,dict(accept="application/xml"))
        self.assertEqual(extract(source,doc,httpx.Headers(),{}),["first","second"])
        self.assertEqual(extract(dict(source,selector="//b:item/text()"),doc,httpx.Headers(),{}),["y"])
        for selector in ("//unknown:item", 'document("file:///never-read")'):
            with self.subTest(selector=selector), self.assertRaises(ValueError):
                extract(dict(source,selector=selector),doc,httpx.Headers(),{})

    def test_invalid_selector_and_missing_attribute_not_silent(self):
        from shahab_mcp_core.read_plan import validate_source, extract
        source = dict(kind="css",version=2,selector="div[",attr="value")
        with self.assertRaises(ValueError):
            validate_source(source,dict(accept="text/html"))
        doc = self.html(b"<input id='v'>")
        source["selector"] = "input#v"
        with self.assertRaises(ValueError) as ctx:
            extract(source,doc,httpx.Headers(),{})
        self.assertEqual(getattr(ctx.exception,"control",None),"FIELD_MISSING")
        # Previous profile schema is still the previous schema.
        with self.assertRaises(ValueError):
            validate_source(dict(kind="css",selector="div *",attr="value"),dict(accept="text/html"))


class JsonSequenceDomain(unittest.TestCase):
    def test_multiline_utf8_and_typed_scalar_records(self):
        from shahab_mcp_core.read_payload import records
        raw = ('\x1e{\n  "name": "تهران",\n  "values": [\n1,2\n]\n}\n'
               '\x1e42\n\x1etrue\n\x1enull\n').encode("utf-8")
        result = list(records("json-seq",(bytes([b]) for b in raw),len(raw)))
        self.assertEqual(result,[{"name":"تهران","values":[1,2]},42,True,None])
        self.assertEqual([type(v) for v in result],[dict,int,bool,type(None)])

    def test_boundaries_budget_and_partial_invalid_record(self):
        from shahab_mcp_core.read_payload import records
        first = b'\x1e{\n"x":1\n}\n'
        broken = b'\x1e{"x":\n'
        used = []
        def chunks():
            used.append(1)
            yield first
            used.append(2)
            yield broken
            used.append(3)
        seq = records("json-seq",chunks(),len(first)+len(broken))
        self.assertEqual(next(seq),{"x":1})
        self.assertEqual(used,[1,2])
        with self.assertRaises(ValueError):
            next(seq)
        for raw, limit in ((b'{}\n',100),(b'\x1e42',100),(first,len(first)-1),
                           (b'\x1e42\njunk\n',100)):
            with self.subTest(raw=raw,limit=limit),self.assertRaises(ValueError):
                list(records("json-seq",[raw],limit))
