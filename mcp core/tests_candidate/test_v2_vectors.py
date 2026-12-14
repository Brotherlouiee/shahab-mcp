"""Portable golden wire checks for the v2 continuation, no network."""
from hashlib import sha256
import unittest
import zlib

from shahab_mcp_core.read_payload import pack, unpack, mime, compact, records
from shahab_mcp_core.read_wire import decode, encode
from shahab_mcp_core.read_fields import validate_schema, Draft202012Validator


class Vectors(unittest.TestCase):
    def test_deflate(self):
        for kind,bits in (("deflate",15),("raw-deflate",-15)):
            raw=zlib.compress(b"public",wbits=bits)
            self.assertEqual(decode(raw,[kind],64,10),b"public")
            self.assertEqual(zlib.decompress(encode(b"public",[kind]),bits),b"public")
            with self.assertRaises((ValueError,zlib.error)):
                decode(raw,["deflate" if bits<0 else "raw-deflate"],64,10)

    def test_formats(self):
        for kind,doc,wire,bad in [
            ("csv",[["a,b",'x"y']],b'"a,b","x""y"\r\n',b'"unterminated'),
            ("tsv",[["a","b"]],b'a\tb\r\n',b'"unterminated'),
            ("ini",{"s":{"A":"b"}},b'[s]\nA = b\n\n',b'[s]\nA=b\nA=c'),
            ("toml",{"a":1},b'a = 1\n',b'a=1\na=2'),
            ("yaml",{"a":1},b'a: 1\n',b'a: 1\na: 2'),
            ("decimal","-100000000000000000.00001",b"-100000000000000000.00001",b"+01.0"),
            ("hex","A",b"41",b"4 1"),
            ("base64","A",b"QQ==",b"QR=="),
            ("base64url","A",b"QQ==",b"QR=="),
            ("ber","A",b"\x0c\x01A",b"\x0c\x02A"),
            ("der","A",b"\x0c\x01A",b"\x0c\x81\x01A"),
            ("json",[None,False,0,""],b'[null,false,0,""]',b'{"x":{"a":1,"a":2}}'),
        ]:
            with self.subTest(kind=kind):
                self.assertEqual(pack(kind,doc,{}),wire)
                self.assertEqual(unpack(kind,wire,{}),doc)
                with self.assertRaises(Exception):
                    unpack(kind,bad,{})
        for raw in (b'a: &v 1\nb: *v',b'!!python/name:os.system',b'['*49+b']'*49):
            with self.assertRaises(Exception):
                unpack("yaml",raw,{})

    def test_union(self):
        schema={"type":"object","additionalProperties":{"oneOf":[{"type":"null"},{"enum":["ok"]}]}}
        validate_schema(schema,12)
        validator=Draft202012Validator(schema)
        self.assertTrue(validator.is_valid({"a":None,"b":"ok"}))
        self.assertFalse(validator.is_valid({"a":False}))
        with self.assertRaises(ValueError):
            validate_schema({"$ref":"https://invalid.example.test"},12)

    def test_framing(self):
        for frame,wire in [("u16le",b"\x01\x00A"),("u32be",b"\0\0\0\x01A"),("lf",b"A\n")]:
            spec=dict(version=1,frame=frame,mime="application/vnd.example",payload="text")
            opts=dict(manifest=spec,sha256=sha256(compact(spec).encode()).hexdigest())
            self.assertEqual(pack("framed",["A"],opts),wire)
            self.assertEqual(unpack("framed",wire,opts),["A"])
            with self.assertRaises(ValueError):
                unpack("framed",wire[:-1],opts)
            with self.assertRaises(ValueError):
                unpack("framed",wire,opts|dict(sha256="0"*64))

    def test_pull(self):
        for kind,wire in (("ndjson",b'1\n'),("sse",b'data: 1\n\n'),("json-seq",b'\x1e1\n')):
            pulled=[]
            def source():
                for byte in wire*2:
                    pulled.append(byte)
                    yield bytes([byte])
            it=records(kind,source(),len(wire)*2)
            self.assertEqual(next(it),1)
            self.assertEqual(bytes(pulled),wire)
            it.close()
            self.assertEqual(bytes(pulled),wire)
            with self.assertRaises(ValueError):
                list(records(kind,[wire[:-1]],100))

    def test_media(self):
        for suffix,kind in (("json","json"),("xml","xml"),("cbor","cbor")):
            value="application/vnd.catalogue+"+suffix+"; version=2"
            self.assertEqual(mime(dict(format=kind,media=value,options={})),value)
        for value in ("text/plain; charset=utf-8x","text/plain; charset=utf-8; CHARSET=ascii","text/plain\r\nX: y"):
            with self.assertRaises((LookupError,ValueError)):
                mime(dict(format="text",media=value,options=dict(charset="utf-8")))
