"""Supplementary development probes, Linux libcbor 0.10, Python 3.12 installed candidate."""
from pathlib import Path
from decimal import Decimal
import ctypes as c
import hashlib
import json
import random
import sys
import unittest

from shahab_mcp_core.read_payload import pack, unpack, records
import cbor2
from thrift.protocol.TProtocol import TProtocolException
from thrift.transport.TTransport import TTransportException

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/"tests_candidate"))
import test_post_v3_legacy as legacy
import test_post_v3_thrift as thrift


class Error(c.Structure):
    _fields_ = [("position",c.c_size_t),("code",c.c_int)]


class LoadResult(c.Structure):
    _fields_ = [("error",Error),("read",c.c_size_t)]


def reference(raw):
    lib = c.CDLL("libcbor.so.0.10")
    lib.cbor_load.argtypes = [c.c_char_p,c.c_size_t,c.POINTER(LoadResult)]
    lib.cbor_load.restype = c.c_void_p
    lib.cbor_serialize.argtypes = [c.c_void_p,c.c_void_p,c.c_size_t]
    lib.cbor_serialize.restype = c.c_size_t
    lib.cbor_typeof.argtypes = [c.c_void_p]
    lib.cbor_decref.argtypes = [c.POINTER(c.c_void_p)]
    lib.cbor_decref.restype = None
    while raw:
        result = LoadResult()
        item = c.c_void_p(lib.cbor_load(raw,len(raw),c.byref(result)))
        if not item or result.error.code or not 0 < result.read <= len(raw):
            raise ValueError(result.error.code)
        try:
            buf = c.create_string_buffer(len(raw))
            size = lib.cbor_serialize(item,buf,len(buf))
            yield (lib.cbor_typeof(item),result.read,buf.raw[:size])
        finally:
            lib.cbor_decref(c.byref(item))
        raw = raw[result.read:]


class Probe(unittest.TestCase):
    def test_sequence(self):
        values = [1,"hi",[False,None],bytes.fromhex("00ff")]
        golden = bytes.fromhex("0162686982f4f64200ff")
        wire = pack("cbor-seq",values,{})
        self.assertEqual(wire,golden)
        parsed = list(reference(wire))
        self.assertEqual(parsed,[(0,1,b"\x01"),(3,3,b"bhi"),(4,3,b"\x82\xf4\xf6"),(2,3,b"B\x00\xff")])
        print("libcbor",wire.hex(),parsed)
        for end in range(len(golden)+1):
            count = sum(i<=end for i in (1,4,7,10))
            for parser, error in [(reference,ValueError),
                                  (lambda b:records("cbor-seq",[b],10),cbor2.CBORDecodeEOF)]:
                it = iter(parser(golden[:end]))
                got = [next(it) for _ in range(count)]
                self.assertEqual(got,(parsed if parser is reference else values)[:count])
                with self.assertRaises(StopIteration if end in (0,1,4,7,10) else error):
                    next(it)

    def test_canonical(self):
        cases = [(23,"17"),(24,"1818"),(255,"18ff"),(256,"190100"),(-25,"3818"),
                 (2**64-1,"1bffffffffffffffff"),(-2**64,"3bffffffffffffffff"),
                 ({"ab":None,"z":False},"a2617af4626162f6"),(b"a","4161"),("a","6161")]
        for value,hexadecimal in cases:
            with self.subTest(hex=hexadecimal):
                raw = bytes.fromhex(hexadecimal)
                wire = pack("cbor",value,{})
                self.assertEqual(wire,raw)
                self.assertEqual([b for _,_,b in reference(wire)],[raw])
                result = unpack("cbor",raw,{})
                self.assertIs(type(result),type(value))
                self.assertEqual(result,value)
        for bad in ("a2616101616102","81"*50+"01","5a00000010ff"):
            with self.assertRaises((cbor2.CBORDecodeError,ValueError)):
                unpack("cbor",bytes.fromhex(bad),{})

    def test_decimal(self):
        rng = random.Random(8259)
        for n in range(256):
            literal = f"{rng.randrange(-10**27,10**27)}.{rng.randrange(10**12):012}"
            wire = ('[null,false,0,{"v":'+literal+'}]').encode()
            value = unpack("json",wire,dict(exact_decimal=True))
            self.assertIsNone(value[0])
            self.assertIs(value[1],False)
            self.assertIs(type(value[2]),int)
            self.assertIs(type(value[3]["v"]),Decimal)
            self.assertEqual(value[3]["v"].as_tuple(),Decimal(literal).as_tuple())
            self.assertEqual(pack("json",value,dict(exact_decimal=True)),wire)
            with self.assertRaises(ValueError):
                unpack("json",wire[:-2]+b',"\\u0076":false}]',dict(exact_decimal=True))
        print("RFC8259 seed=8259 positive=256 escaped-duplicate=256")

    def test_prefixes(self):
        for kind in [*legacy.MEDIA,*thrift.PROTOCOLS]:
            typed = kind in thrift.PROTOCOLS
            data = (thrift.GOLD if typed else legacy.VECTORS)[kind+".reply"]
            opts = thrift.options() if typed else legacy.options(kind)
            codec = "thrift-"+kind if typed else kind
            print(codec,hashlib.sha256(data).hexdigest(),len(data),"proper prefixes")
            for i in range(len(data)):
                with self.subTest(kind=kind,end=i), self.assertRaises(
                        (ValueError,TProtocolException,TTransportException,EOFError)):
                    unpack(codec,data[:i],opts)


if __name__ == "__main__":
    unittest.main(verbosity=2)
