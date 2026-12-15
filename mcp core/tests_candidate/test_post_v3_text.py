"""R05, R06, R07 and R10. No candidate bytes used to derive expectations."""
import codecs
from decimal import Decimal
from encodings.aliases import aliases
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

import httpx
from lxml.etree import XMLSyntaxError

from shahab_mcp_core.read_payload import pack, unpack
from shahab_mcp_core.read_fields import charset
from test_payload import payload_plan
from test_read_flow import exercise, search, SourceError

VECTORS = json.loads((Path(__file__).parent/"reference/charsets.json").read_text(encoding="utf8"))


class TextTests(unittest.TestCase):
    def test_encodings(self):
        for name, vector in VECTORS.items():
            with self.subTest(name=name):
                opts = dict(charset=name)
                wire = bytes.fromhex(vector["hex"])
                self.assertEqual(pack("text", vector["text"], opts), wire)
                self.assertEqual(unpack("text", wire, opts), vector["text"])
        for alias in aliases:
            try:
                canonical = charset(alias)
            except (LookupError,ValueError):
                continue
            self.assertEqual(canonical, codecs.lookup(alias).name)
            self.assertIn(canonical, VECTORS)

    def test_bad_encoding(self):
        for enc, data in (("ascii","ff"),("utf-8","c080"),("utf-16-le","00d8"),
                          ("utf-32-be","00110000"),("shift_jis","82"),("euc_kr","af")):
            with self.subTest(enc=enc), self.assertRaises(UnicodeError):
                unpack("text", bytes.fromhex(data), dict(charset=enc))

    def test_xml(self):
        text = '<?xml version="1.0" encoding="UTF-16"?><r xmlns:j="urn:one">پ<j:x a="1"><![CDATA[<x>&]]></j:x>尾<j:x/>!</r>'
        for bom, enc in ((b"\xff\xfe","utf-16-le"),(b"\xfe\xff","utf-16-be")):
            wire = bom + text.encode(enc)
            with self.subTest(enc=enc):
                decoded = unpack("xml", wire, {})
                root = ET.fromstring(decoded)
                self.assertEqual(root.text, "پ")
                self.assertEqual([(n.tag,n.attrib,n.text,n.tail) for n in root],
                    [("{urn:one}x",{"a":"1"},"<x>&","尾"),("{urn:one}x",{},None,"!")])
                self.assertEqual(unpack("xml",wire,dict(canonical=True)),
                    '<r xmlns:j="urn:one">پ<j:x a="1">&lt;x&gt;&amp;</j:x>尾<j:x></j:x>!</r>')
        for bad in (b"<r><![CDATA[unfinished</r>",b"<r><j:x/></r>",b"<!DOCTYPE r><r/>",
                    b'<?xml version="1.0" encoding="UTF-16"?><r/>'):
            with self.subTest(raw=bad), self.assertRaises((ValueError,XMLSyntaxError)):
                unpack("xml",bad,{})

    def test_vendor(self):
        value = [{"key":"k","value":"آب=a"},{"key":"k","value":""},{"key":"path","value":"a\\b"}]
        raw = "k=آب=a\nk=\npath=a\\\\b\n".encode()
        opts = dict(escapes={"\\":"\\"})
        self.assertEqual(pack("key-value",value,opts),raw)
        self.assertEqual(unpack("key-value",raw,opts),value)
        for bad in (b"missing\n",b"k=bad\\q\n",b"k=unfinished\\",b"[s]\nk=v"):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                unpack("key-value",bad,opts)
        def change(p):
            d = dict(format="key-value",media="text/x-fixture",options=opts)
            r = payload_plan(p,"key-value",d["media"],value,opts,d)
            r["result"]["fields"] = {"key":"name","value":"text"}
        def respond(req):
            self.assertEqual(req.headers["Content-Type"], "text/x-fixture")
            self.assertEqual(req.content,raw)
            return httpx.Response(200,headers={"Content-Type":"text/x-fixture"},content=raw)
        with exercise(respond,change=change) as (app,h,sent):
            self.assertEqual(search(app).data["items"],[{"name":v["key"],"text":v["value"]} for v in value])

    def test_html_inert(self):
        def change(p):
            r = payload_plan(p,"json","application/json",{},decoder=dict(
                format="html", media="text/html", options={"selector":"article"}))
            r["result"]["fields"] = {"text":"text"}
        html = '<form><input></form><article>آب<script>throw 1</script><span> X</span></article>'
        for body, allowed in [(html,True),(html+'<input type="password">',False),
                              ('<div role="alert">failed</div>'+html,False)]:
            with self.subTest(body=body),exercise(lambda req:httpx.Response(200,
                    headers={"Content-Type":"text/html"},content=body.encode()),change=change) as (app,h,sent):
                if allowed:
                    self.assertEqual(search(app).data["items"],[{"text":"آب X"}])
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                self.assertEqual(len(sent),1)


class TypedJSON(unittest.TestCase):
    def test_exact(self):
        for wire, expected in [(b"true",True),(b"false",False),(b"null",None),(b"0",0),
                               (b'""',""),(b'{}',{}),(b"[]",[]),
                               (b"11111111111111111.11",Decimal("11111111111111111.11"))]:
            with self.subTest(wire=wire):
                value = unpack("json", wire, {"exact_decimal":True})
                self.assertIs(type(value),type(expected))
                self.assertEqual(value,expected)
                self.assertEqual(pack("json",value,{"exact_decimal":True}),wire)
        for wire in [b'{"a":0,"a":1}', b'{"obj":[{"a":1,"a":1}]}', b'NaN', b'Infinity', b'-Infinity']:
            with self.subTest(wire=wire), self.assertRaises(ValueError):
                unpack("json",wire,{"exact_decimal":True})

    def test_schema(self):
        schema = {"type":"object","required":["m","items"],"additionalProperties":False,
                  "properties":{"m":{"type":"object","additionalProperties":{"type":["null","integer"]}},
                                "items":{"type":"array","items":{"type":"array","items":{"enum":[False,2]}}}}}
        valid = {"m":{"a":None,"b":0},"items":[[False,2]]}
        for data in [valid,dict(valid,m={"x":False}),dict(valid,items=[[0,2]]),dict(valid,x=1),{"items":[]}]:
            def change(p):
                step = payload_plan(p,"json","application/json",data)["steps"][0]
                step["codec"]["document_schema"] = schema
            with self.subTest(data=data):
                if data is valid:
                    with exercise(lambda req:httpx.Response(200,json={"data":{"فهرست":[]}}),change=change) as (app,h,sent):
                        self.assertEqual(search(app).status,"not_found")
                        self.assertEqual(sent[0].content,b'{"m":{"a":null,"b":0},"items":[[false,2]]}')
                else:
                    with self.assertRaises(ValueError),exercise(lambda req:self.fail(),change=change):
                        self.fail()
