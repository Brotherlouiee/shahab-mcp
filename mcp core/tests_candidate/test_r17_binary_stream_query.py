"""R17 checkpoint 08: developer probes; independent native wire constructors."""
import hashlib
import json
import unittest
from unittest.mock import patch
import httpx
from shahab_mcp_core.read_payload import pack,unpack,iter_json_parts
from shahab_mcp_core.read_protocol import query,validate_request
from shahab_mcp_core.read_thrift import validate
from shahab_mcp_core.read_fields import DEFAULT
from test_wire import exercise,search,SourceError,payload_plan

def rec(**fields):
    return dict(kind="record",fields=[dict(name=k,type=v) for k,v in fields.items()])
def vec(t): return dict(kind="vector",element=t)
def options(schema):
    return dict(schema=schema,sha256=hashlib.sha256(json.dumps(schema,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest(),
                items=100,depth=8,bytes=65536)

class Binary(unittest.TestCase):
    def test_typed_values_native_and_negative(self):
        schema=rec(name="text",rank="i32",active="bool",blob="data",nums=vec("i64"),
                   details=rec(code="u32",label="text"),entries=vec(rec(code="i32")))
        value=dict(name="سلام",rank=-3,active=True,blob="AP8=",nums=[-9,0,9],
                   details=dict(code=7,label="x"),entries=[dict(code=1),dict(code=2)])
        for kind in ("flatbuffers","capnp"):
            with self.subTest(kind=kind):
                opts=options(schema)
                raw=pack(kind,value,opts)
                self.assertEqual(unpack(kind,raw,opts),value)
                for bad in (dict(value,rank=True),dict(value,rank=2**31),dict(value,blob="!"),dict(value,entries=[],
                            details={"code":-1,"label":"x"})):
                    with self.assertRaises((ValueError,TypeError)):
                        pack(kind,bad,opts)
                for bad in (raw[:2],raw[:len(raw)//2]):
                    with self.assertRaises(Exception):
                        unpack(kind,bad,opts)
                with self.assertRaises(ValueError):
                    unpack(kind,raw,dict(opts,sha256="0"*64))
                with self.assertRaises(ValueError):
                    unpack(kind,raw,dict(opts,bytes=2))
    def test_flatbuffers_native_reference(self):
        import flatbuffers
        b=flatbuffers.Builder(64)
        name=b.CreateString("A")
        b.StartObject(3)
        b.PrependBoolSlot(2,True,False)
        b.PrependInt32Slot(1,7,0)
        b.PrependUOffsetTRelativeSlot(0,name,0)
        b.Finish(b.EndObject())
        opts=options(rec(name="text",count="i32",active="bool"))
        self.assertEqual(unpack("flatbuffers",bytes(b.Output()),opts),dict(name="A",count=7,active=True))
        raw=bytearray(b.Output())
        raw[:4]=b"\xff\xff\xff\xff"
        with self.assertRaises(ValueError): unpack("flatbuffers",bytes(raw),opts)
    def test_capnp_native_reference(self):
        import capnp,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"ref.capnp"
            p.write_text("@0xa9d0c6a9ce4f9bd1; struct Row { title @0 :Text; count @1 :Int32; active @2 :Bool; }",encoding="ascii")
            row=capnp.SchemaParser().load(str(p)).Row
            raw=row.new_message(title="A",count=7,active=True).to_bytes()
        self.assertEqual(unpack("capnp",raw,options(rec(name="text",count="i32",active="bool"))),
                         dict(name="A",count=7,active=True))

class ThriftContainers(unittest.TestCase):
    def fixture(self):
        field=lambda i,n,t:dict(id=i,name=n,type=t,required=True)
        key=dict(kind="struct",fields=[field(1,"id","i32")])
        body=dict(kind="struct",fields=[field(1,"mapping",dict(kind="map",key=key,value="string",representation="pairs")),
                                       field(2,"members",dict(kind="set",element=key))])
        schema=dict(method="lookup",args=body,result=body)
        opts=dict(schema=schema,sha256=hashlib.sha256(json.dumps(schema,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
                  sequence=3,unknown="reject",items=32)
        return opts,dict(mapping=[[dict(id=4),"A"],[dict(id=5),"B"]],members=[dict(id=9),dict(id=10)])
    def reference(self,kind,value):
        from thrift.protocol import TBinaryProtocol,TCompactProtocol
        from thrift.transport.TTransport import TMemoryBuffer
        from thrift.Thrift import TType,TMessageType
        buf=TMemoryBuffer()
        p={"binary":TBinaryProtocol.TBinaryProtocol,"compact":TCompactProtocol.TCompactProtocol}[kind](buf)
        def key(v):
            p.writeStructBegin("Key");p.writeFieldBegin("id",TType.I32,1);p.writeI32(v["id"])
            p.writeFieldEnd();p.writeFieldStop();p.writeStructEnd()
        p.writeMessageBegin("lookup",TMessageType.REPLY,3)
        p.writeStructBegin("Result")
        p.writeFieldBegin("mapping",TType.MAP,1);p.writeMapBegin(TType.STRUCT,TType.STRING,len(value["mapping"]))
        for k,v in value["mapping"]: key(k);p.writeString(v)
        p.writeMapEnd();p.writeFieldEnd()
        p.writeFieldBegin("members",TType.SET,2);p.writeSetBegin(TType.STRUCT,len(value["members"]))
        for k in value["members"]: key(k)
        p.writeSetEnd();p.writeFieldEnd();p.writeFieldStop();p.writeStructEnd();p.writeMessageEnd()
        return buf.getvalue()
    def test_native_complex_map_and_set(self):
        opts,value=self.fixture()
        validate(opts,DEFAULT)
        for proto in ("binary","compact"):
            kind="thrift-"+proto
            with self.subTest(kind=kind):
                self.assertEqual(unpack(kind,self.reference(proto,value),opts),value)
                wire=pack(kind,dict(method="lookup",args=value),opts)
                self.assertTrue(wire)
                for bad in (dict(value,mapping=[value["mapping"][0]]*2),
                            dict(value,members=[value["members"][0]]*2)):
                    with self.assertRaises(ValueError):
                        pack(kind,dict(method="lookup",args=bad),opts)
                    with self.assertRaises(ValueError):
                        unpack(kind,self.reference(proto,bad),opts)
    def test_scalar_map_pairs_json(self):
        opts,value=self.fixture()
        body=opts["schema"]["args"]
        body["fields"][0]["type"]["key"]="i32"
        body["fields"][1]["type"]["element"]="i32"
        opts["sha256"]=hashlib.sha256(json.dumps(opts["schema"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
        validate(opts,DEFAULT)
        wire=pack("thrift-json",dict(method="lookup",args=dict(mapping=[[1,"A"],[2,"B"]],members=[3,4])),opts)
        self.assertTrue(wire)

class Multipart(unittest.TestCase):
    opts=dict(boundary="X",incremental=True,stream_mode="json-parts-v2",part_bytes=128)
    first=b'--X\r\nContent-Type: application/json\r\n\r\n{"name":"first"}\r\n--X\r\n'
    last=b'Content-Type: application/json\r\n\r\n{"name":"second"}\r\n--X--\r\n'
    def test_deliver_before_next_chunk_and_eof(self):
        consumed=[]
        def chunks():
            consumed.append(1);yield self.first
            consumed.append(2);yield self.last
            consumed.append(3)
        records=iter_json_parts(chunks(),self.opts,2)
        self.assertEqual(next(records),{"name":"first"})
        self.assertEqual(consumed,[1])
        self.assertEqual(next(records),{"name":"second"})
        self.assertEqual(consumed,[1,2])
        with self.assertRaises(StopIteration):next(records)
        self.assertEqual(consumed,[1,2,3])
        self.assertEqual(list(iter_json_parts((bytes([x]) for x in self.first+self.last),self.opts,2)),
                         [{"name":"first"},{"name":"second"}])
    def test_fail_early_and_stop_consumer(self):
        consumed=[]
        def chunks():
            consumed.append(1);yield self.first.replace(b'{"name":"first"}',b'{"invalid"')
            consumed.append(2);yield self.last
        with self.assertRaises(ValueError):
            next(iter_json_parts(chunks(),self.opts,2))
        self.assertEqual(consumed,[1])
        for raw,maximum in ((self.first+self.last[:-7],2),(self.first+self.last,1),
                            (self.first+self.last.replace(b"application/json",b"text/html"),2)):
            with self.subTest(maximum=maximum),self.assertRaises(ValueError):
                list(iter_json_parts([raw],self.opts,maximum))
    def test_host_stream_incremental(self):
        raw=(b'--X\r\nContent-Type: application/json\r\n\r\n{"data":{"catalog":[{"name":"A"}]},"hasNext":true}\r\n'
             b'--X\r\nContent-Type: application/json\r\n\r\n{"incremental":[{"path":["catalog",1],"items":[{"name":"B"}]}],"hasNext":false}\r\n--X--\r\n')
        q="query Rows { catalog @stream { name } }"
        opts=dict(self.opts,incremental="path-v2",part_bytes=512)
        mime="multipart/mixed; boundary=X"
        def setup(p):
            rule=payload_plan(p,"json","application/json",dict(query=q),
                    decoder=dict(format="multipart",media=mime,options=opts))
            rule["steps"][0]["codec"]["protocol"]=dict(kind="graphql",name="Rows",document=q,max_items=1)
            rule["result"]["path"]=["catalog"]
        with exercise(lambda req:httpx.Response(200,headers={"Content-Type":mime},
                      stream=httpx.ByteStream(raw)),change=setup) as (app,host,sent):
            self.assertEqual(search(app).data["items"],[{"name":"A"},{"name":"B"}])
            self.assertEqual(len(sent),1)

    def test_native_http_transport_yields_before_eof_with_pull_backpressure(self):
        import http.server
        import socket
        import ssl
        import tempfile
        import threading
        from pathlib import Path
        from shahab_mcp_core import read_flow, read_payload
        from test_wire import certificate

        first = (b'--X\r\nContent-Type: application/json\r\n\r\n'
                 b'{"data":{"catalog":[{"name":"A"}]},"hasNext":true}\r\n--X\r\n')
        last = (b'Content-Type: application/json\r\n\r\n'
                b'{"incremental":[{"path":["catalog",1],"items":[{"name":"B"}]}],'
                b'"hasNext":false}\r\n--X--\r\n')
        first_parsed = threading.Event()
        sequence = []
        server_errors = []

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *args):
                pass
            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length", "0")))
                self.send_response(200)
                self.send_header("Content-Type", "multipart/mixed; boundary=X")
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                self.wfile.write(f"{len(first):X}\r\n".encode("ascii") + first + b"\r\n")
                self.wfile.flush()
                if not first_parsed.wait(3):
                    server_errors.append("consumer did not parse first part before next transport read")
                sequence.append("first-part-parsed")
                self.wfile.write(f"{len(last):X}\r\n".encode("ascii") + last + b"\r\n0\r\n\r\n")
                self.wfile.flush()
                sequence.append("terminal-chunk-sent")

        with tempfile.TemporaryDirectory() as td:
            ca, key = certificate(Path(td))
            listener = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            tls.load_cert_chain(ca, key)
            listener.socket = tls.wrap_socket(listener.socket, server_side=True)
            server_thread = threading.Thread(target=listener.serve_forever, daemon=True)
            server_thread.start()
            port = listener.server_address[1]
            class LoopbackTransport(httpx.BaseTransport):
                def __init__(self):
                    self.inner = httpx.HTTPTransport(verify=str(ca))
                def handle_request(self, request):
                    url = request.url.copy_with(port=port)
                    forwarded = httpx.Request(request.method, url, headers=request.headers,
                                               content=request.content)
                    return self.inner.handle_request(forwarded)
                def close(self):
                    self.inner.close()
            transport = LoopbackTransport()
            real_dispatch = read_flow.dispatch
            captured_streams = []
            parsed = []
            real_parts = read_payload.stream_parts

            def observe_dispatch(*args, **kwargs):
                output = kwargs.get("stream_output")
                if output is None:
                    raise AssertionError("production read plan did not provide its stream sink")
                captured_streams.append(output)
                return real_dispatch(*args, **kwargs)

            def observe_parts(chunks, opts, maximum):
                if opts.get("stream_mode") != "json-parts-v2":
                    return real_parts(chunks, opts, maximum)
                records = iter_json_parts(chunks, opts, maximum)
                first_record = next(records)
                parsed.append(first_record)
                first_parsed.set()
                return [first_record, *records]

            original_getaddrinfo = socket.getaddrinfo

            def resolve_local(host, requested_port, *args, **kwargs):
                if host == "alpha.example.test":
                    return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP,
                             "", ("127.0.0.1", requested_port))]
                return original_getaddrinfo(host, requested_port, *args, **kwargs)

            def setup(profile):
                query = "query Rows { catalog @stream { name } }"
                options = dict(self.opts, incremental="path-v2", part_bytes=512)
                rule = payload_plan(profile, "json", "application/json", dict(query=query),
                    decoder=dict(format="multipart", media="multipart/mixed; boundary=X", options=options))
                rule["steps"][0]["codec"]["protocol"] = dict(kind="graphql", name="Rows",
                    document=query, max_items=1)
                rule["result"]["path"] = ["catalog"]

            try:
                with patch("socket.getaddrinfo", side_effect=resolve_local), \
                     patch.object(read_flow, "dispatch", observe_dispatch), \
                     patch.object(read_payload, "stream_parts", observe_parts):
                    with exercise(lambda req: self.fail("mock transport unexpectedly used"),
                                  change=setup, transport=transport) as (app, host, sent):
                        result = search(app)
                self.assertEqual(result.status, "ok")
                self.assertEqual(result.data["items"], [{"name": "A"}, {"name": "B"}])
                self.assertEqual([row.get("data", {}).get("catalog") for row in parsed[:1]],
                                 [[{"name": "A"}]])
                self.assertEqual(len(captured_streams), 1)
                self.assertEqual(len(captured_streams[0]), 1)
                self.assertEqual(len(captured_streams[0][0]), 2)
                self.assertEqual(sequence, ["first-part-parsed", "terminal-chunk-sent"])
                self.assertEqual(server_errors, [])
            finally:
                listener.shutdown()
                listener.server_close()
                server_thread.join(3)

class Queries(unittest.TestCase):
    profile=dict(dialect="postgres",tables=["products","categories"],evidence="fixture read-only catalogue")
    def test_read_expressions_and_negative_effects(self):
        valid="SELECT p.name, COUNT(c.id) AS total FROM products p JOIN categories c ON p.id = c.id WHERE p.id > 1 GROUP BY p.name ORDER BY total"
        validate_request(valid,dict(kind="sql",document=valid,query_profile=self.profile))
        for bad in ("DELETE FROM products","SELECT * FROM private","SELECT pg_sleep(1) FROM products",
                    "SELECT * FROM products FOR UPDATE","SELECT * INTO backup FROM products",
                    "SELECT * FROM products; DELETE FROM products","SELECT * FROM read_csv('x')",
                    "WITH x AS (DELETE FROM products RETURNING *) SELECT * FROM x"):
            with self.subTest(bad=bad),self.assertRaises((ValueError,Exception)):
                query("sql",bad,self.profile)
    def test_sparql_read_forms_no_service_dataset_or_custom_function(self):
        profile=dict(evidence="fixture read-only dataset")
        for text in ("SELECT ?s WHERE { ?s ?p ?o FILTER(?o > 3) }","ASK { ?s ?p ?o }",
                     "CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }","DESCRIBE ?s WHERE { ?s ?p ?o }"):
            with self.subTest(text=text):query("sparql",text,profile)
        for text in ("SELECT * FROM <https://outside.invalid> WHERE {?s ?p ?o}",
                     "SELECT * WHERE { SERVICE <https://outside.invalid> {?s ?p ?o} }",
                     "SELECT (<urn:custom>(?s) AS ?x) WHERE {?s ?p ?o}"):
            with self.subTest(text=text),self.assertRaises(ValueError):query("sparql",text,profile)
