import base64
import hashlib
import unittest
from shahab_mcp_core.read_payload import pack,unpack,records,compact

ROW={"name":"تهران"}
AVRO={"type":"record","name":"Sample","fields":[{"name":"name","type":"string"}]}
FRAME={"version":1,"mime":"application/vnd.example","frame":"u32be","payload":"json"}


def vectors():
    from google.protobuf import descriptor_pb2 as pb
    files=pb.FileDescriptorSet()
    f=files.file.add(name="sample.proto",syntax="proto3")
    msg=f.message_type.add(name="Row")
    msg.field.add(name="name",number=1,type=9,label=1)
    raw=files.SerializeToString()
    yield "protobuf",ROW,dict(descriptor=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest(),message="Row")
    for kind in ("json","bson","cbor","msgpack","yaml","toml"):
        yield kind,ROW,{}
    for kind in ("arrow","ndjson","json-seq","sse","cbor-seq"):
        yield kind,[ROW,ROW],{}
    for kind in ("text","base64","hex","base64url","ber","der"):
        yield kind,"سلام🌐",{}
    for kind in ("csv","tsv"):
        yield kind,[["a,b","c"],["الف","ب"]],{}
    yield "ini",{"sample":ROW},{}
    yield "decimal","12345678901234567890.00001",{}
    yield "avro",ROW,{"schema":AVRO}
    yield "fixed",[[12,1]],{"struct":">IH"}
    yield "framed",[ROW,ROW],dict(manifest=FRAME,sha256=hashlib.sha256(compact(FRAME).encode()).hexdigest())


class PayloadTests(unittest.TestCase):
    def test_roundtrip(self):
        for kind,obj,opts in vectors():
            with self.subTest(kind=kind):
                wire=pack(kind,obj,opts)
                self.assertEqual(unpack(kind,wire,opts),obj)
                if kind in ("cbor","bson","msgpack","protobuf","avro","arrow","ber","der","fixed","framed"):
                    with self.assertRaises(Exception):
                        unpack(kind,wire[:2],opts)

    def test_vectors(self):
        self.assertEqual(pack("cbor",{"a":1},{}).hex(),"a1616101")
        self.assertEqual(pack("msgpack",{"a":1},{}).hex(),"81a16101")
        self.assertEqual(pack("der","A",{}).hex(),"0c0141")
        self.assertEqual(pack("fixed",[[258]],{"struct":">H"}),b"\x01\x02")
        for kind in ("ndjson","json-seq","sse"):
            raw=pack(kind,[ROW,ROW],{})
            self.assertEqual(list(records(kind,(bytes([b]) for b in raw),len(raw))),[ROW,ROW])
            for bad in (raw[:-1],raw+b"x"):
                with self.assertRaises(ValueError):
                    list(records(kind,[bad],len(raw)))


def payload_plan(p,kind,media,value,options=None,decoder=None):
    from r01_fixture import configure
    from shahab_mcp_core.read_fields import DEFAULT
    r=configure(p,"json","single")
    p["version"]=4
    r["resources"]=DEFAULT.copy()
    step=r["steps"][0]
    step["codec"]=dict(kind="payload",format=kind,media=media,template=value,options=options or {},
                       schema=step["codec"]["schema"])
    if decoder:
        step["accept"]=decoder["media"].split(";")[0]
        r["result"]=dict(path=[],fields={"name":"name"},empty=True,decoder=decoder)
    return r


class Integrated(unittest.TestCase):
    def test_binary(self):
        import httpx
        from test_read_flow import exercise,search,SourceError
        for kind in ("cbor","msgpack","framed"):
            opts=dict(manifest=FRAME,sha256=hashlib.sha256(compact(FRAME).encode()).hexdigest()) if kind=="framed" else {}
            media=FRAME["mime"] if opts else "application/"+kind
            def change(p):
                return payload_plan(p,kind,media,[{"name":{"$field":"q"}}],opts,
                                    dict(format=kind,media=media,options=opts))
            for bad in (False,True):
                def respond(req):
                    self.assertEqual(req.headers["content-type"],media)
                    self.assertEqual(unpack(kind,req.content,opts),[{"name":"سلام"}])
                    return httpx.Response(200,headers={"Content-Type":media},
                                          content=b"\x81" if bad else pack(kind,[ROW],opts))
                with exercise(respond,change=change) as (a,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(a)
                    else:
                        self.assertEqual(search(a).data["items"],[ROW])
                    self.assertEqual(len(sent),1)


class BinarySchemas(unittest.TestCase):
    def test_typed_records(self):
        from shahab_mcp_core.read_binary import FORMATS
        for kind in sorted(FORMATS):
            with self.subTest(kind=kind):
                opts={"fields":["name","code"]}
                obj=ROW|dict(code="01")
                wire=pack(kind,obj,opts)
                self.assertEqual(unpack(kind,wire,opts),obj)
                with self.assertRaises(ValueError):
                    pack(kind,ROW,opts)
                with self.assertRaises(ValueError):
                    unpack(kind,wire[:2],opts)
