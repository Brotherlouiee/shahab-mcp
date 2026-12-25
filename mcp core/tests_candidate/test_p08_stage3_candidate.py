"""Independent codec/reference checks for P08 stage3 candidate."""
import base64
import hashlib
import random
import unittest
from urllib.parse import urlencode
from shahab_mcp_core import read_fields, read_payload
from shahab_mcp_core.read_resources import encoded_text


class CodecBoundaries(unittest.TestCase):
    def compare(self,kind,value,opts,expected):
        self.assertEqual(read_payload.pack_bounded(kind,value,opts,len(expected)),expected)
        if expected:
            with self.assertRaises(ValueError):
                read_payload.pack_bounded(kind,value,opts,len(expected)-1)

    def test_utf7_stream_against_python(self):
        rng=random.Random(20261217)
        cases=["", "日本語+😀-a! ", "\\~\ud800\n", "日本語"*1024, "".join(map(chr,range(128)))]
        cases += [''.join(chr(rng.choice([rng.randrange(128),rng.randrange(0x110000)])) for _ in range(rng.randrange(30))) for _ in range(1000)]
        for value in cases:
            expected=value.encode("utf-7")
            self.assertEqual(encoded_text(iter(value),"utf-7",len(expected)),expected)
            if expected:
                with self.assertRaises(ValueError): encoded_text(iter(value),"utf-7",len(expected)-1)
            wire=urlencode([("q",value)],encoding="utf-7").encode("ascii")
            self.assertEqual(read_fields.ordered({"pairs":[{"name":"q","value":value}],"charset":"utf-7"},{},{"fields":1,"request":len(wire)}),wire)

    def test_msgpack_independent(self):
        import msgpack
        for value in [None,True,-1,2**63,1.25,msgpack.ExtType(1,b"abc"),{"q":"سلام"*3000,"items":[1,False,b"\x00\xff",{"x":1}]},["x"*n for n in (0,31,32,255,256,65535,65536)],{b"a":bytes(1000)},[b"x"*n for n in (0,255,256,65535,65536)]]:
            self.compare("msgpack",value,{},msgpack.packb(value,use_bin_type=True))
        class Counted(list):
            seen=0
            def __iter__(self):
                for item in super().__iter__():
                    self.seen+=1
                    yield item
        value=Counted(["large"]*10000)
        with self.assertRaises(ValueError): read_payload.pack_bounded("msgpack",value,{},10)
        self.assertLess(value.seen,3)

    def test_protobuf_exact_reference(self):
        from google.protobuf import descriptor_pb2 as pb
        files=pb.FileDescriptorSet(); f=files.file.add(name="sample.proto",syntax="proto3")
        msg=f.message_type.add(name="Row");msg.field.add(name="name",number=1,label=1,type=9)
        descriptor=files.SerializeToString();opts=dict(descriptor=base64.b64encode(descriptor).decode(),sha256=hashlib.sha256(descriptor).hexdigest(),message="Row")
        self.compare("protobuf",{"name":"abc"},opts,b"\x0a\x03abc")
        self.compare("protobuf",{},opts,b"")

    def test_framed_literal(self):
        for mode,wire in [("lf",b"a\nb\n"),("u16le",b"\x01\x00a\x01\x00b"),("u32be",b"\x00\x00\x00\x01a\x00\x00\x00\x01b")]:
            manifest=dict(version=1,frame=mode,mime="application/vnd.example",payload="text")
            opts=dict(manifest=manifest,sha256=hashlib.sha256(read_payload.compact(manifest).encode()).hexdigest())
            self.compare("framed",["a","b"],opts,wire)

    def test_avro_literal(self):
        schema={"type":"record","name":"R","fields":[{"name":"s","type":"string"}]}
        self.compare("avro",{"s":"abc"},{"schema":schema},b"\x06abc")

    def test_cbor_canonical_literal(self):
        self.compare("cbor",{"b":1,"a":2},{},bytes.fromhex("a2616102616201"))
        self.compare("cbor-seq",[1,2,"abc"],{},bytes.fromhex("010263616263"))


class OutboundCompression(unittest.TestCase):
    def test_exact_wire_and_limit(self):
        import gzip,zlib,brotli
        from shahab_mcp_core import read_wire
        rng=random.Random(20261217)
        for n in (0,1,31,16384,65537,262144):
            for raw in (rng.randbytes(n),b"x"*n):
                for code,expected in [("gzip",gzip.compress(raw,mtime=0)),("deflate",zlib.compress(raw)),("raw-deflate",zlib.compress(raw,wbits=-15)),("br",brotli.compress(raw))]:
                    with self.subTest(n=n,code=code):
                        self.assertEqual(read_wire.encode(raw,[code],limit=len(expected)),expected)
                        with self.assertRaises(ValueError): read_wire.encode(raw,[code],limit=len(expected)-1)
        # Final wire-size policy does not add an unapproved intermediate cap.
        raw=b"a"*100000
        first=gzip.compress(raw,mtime=0)
        expected=zlib.compress(first)
        self.assertLess(len(expected),len(first))
        self.assertEqual(read_wire.encode(raw,["gzip","deflate"],limit=len(expected)),expected)

    def test_cancel_during_outbound_compression(self):
        from shahab_mcp_core import read_wire
        calls=[]
        def checkpoint():
            calls.append(1)
            if len(calls)==3: raise RuntimeError("cancelled")
        with self.assertRaisesRegex(RuntimeError,"cancelled"):
            read_wire.encode(b"a"*65536,["gzip"],limit=65536,checkpoint=checkpoint)
