"""P17 Arrow IPC: independent SDK vectors, file/stream and real TLS peer."""
import base64,hashlib,unittest
import pyarrow as pa
from shahab_mcp_core.read_payload import pack,pack_bounded,unpack
ROWS=[dict(id=1,category="alpha",value=1.5,flag=True),
      dict(id=2,category=None,value=None,flag=None),
      dict(id=3,category="beta",value=2.5,flag=False)]
SCHEMA=pa.schema([("id",pa.int64()),("category",pa.dictionary(pa.int8(),pa.string())),
                   ("value",pa.float64()),("flag",pa.bool_())])

def options(form, schema=SCHEMA):
    raw=schema.serialize().to_pybytes()
    return dict(ipc=form,schema=base64.b64encode(raw).decode(),schema_sha256=hashlib.sha256(raw).hexdigest(),batch_rows=2)

def independently_written(form):
    cols=[pa.array([1,2,3],type=pa.int64()),
          pa.DictionaryArray.from_arrays(pa.array([0,None,1],type=pa.int8()),pa.array(["alpha","beta"])),
          pa.array([1.5,None,2.5],type=pa.float64()),pa.array([True,None,False],type=pa.bool_())]
    batch=pa.RecordBatch.from_arrays(cols,schema=SCHEMA)
    sink=pa.BufferOutputStream()
    with (pa.ipc.new_file if form=="file" else pa.ipc.new_stream)(sink,SCHEMA) as writer:
        writer.write_batch(batch.slice(0,2));writer.write_batch(batch.slice(2))
    return sink.getvalue().to_pybytes()

def inspect_wire(form,raw):
    reader=(pa.ipc.open_file if form=="file" else pa.ipc.open_stream)(raw)
    assert reader.schema.equals(SCHEMA,check_metadata=True)
    batches=[reader.get_batch(i) for i in range(reader.num_record_batches)] if form=="file" else list(reader)
    assert len(batches)==2 and [b.num_rows for b in batches]==[2,1]
    assert pa.types.is_dictionary(batches[0].column(1).type)
    assert batches[0].column(1).is_null().to_pylist()==[False,True]
    assert pa.Table.from_batches(batches).to_pylist()==ROWS

class ArrowIPC(unittest.TestCase):
    def test_explicit_schema_file_stream_and_sdk_oracle(self):
        for form in ("file","stream"):
            with self.subTest(form=form):
                opts=options(form)
                raw=pack("arrow",ROWS,opts)
                inspect_wire(form,raw)
                self.assertEqual(unpack("arrow",independently_written(form),opts),ROWS)
                self.assertEqual(pack_bounded("arrow",ROWS,opts,len(raw)),raw)
                with self.assertRaises(Exception):pack_bounded("arrow",ROWS,opts,len(raw)-1)
    def test_corruption_schema_and_field_mismatch(self):
        for form in ("file","stream"):
            opts=options(form);raw=independently_written(form)
            for bad in (raw[:len(raw)//2],b"bad"):
                with self.subTest(form=form,bad=len(bad)),self.assertRaises(Exception):unpack("arrow",bad,opts)
            with self.assertRaises(Exception):unpack("arrow",raw,dict(opts,schema_sha256="0"*64))
            with self.assertRaises(Exception):unpack("arrow",raw,options(form,pa.schema([("id",pa.int64())])))
            with self.assertRaises(Exception):pack("arrow",[dict(ROWS[0],unexpected="discarded?")],opts)
    def test_explicit_arrow_octet_stream_mime_requires_schema_and_variant(self):
        from shahab_mcp_core.read_payload import mime
        for form in ("file","stream"):
            opts=options(form)
            self.assertEqual(mime(dict(format="arrow",media="application/octet-stream",options=opts)),
                             "application/octet-stream")
            self.assertEqual(mime(dict(format="arrow",media="application/vnd.apache.arrow."+form,options=opts)),
                             "application/vnd.apache.arrow."+form)
            for invalid in (dict(ipc=form),dict(opts,ipc="invalid"),dict(opts,schema_sha256="0"*64)):
                with self.assertRaises((ValueError,TypeError)):
                    mime(dict(format="arrow",media="application/octet-stream",options=invalid))
            no_variant={k:v for k,v in opts.items() if k!="ipc"}
            with self.assertRaises((ValueError,TypeError)):
                mime(dict(format="arrow",media="application/octet-stream",options=no_variant))
            other="stream" if form=="file" else "file"
            with self.assertRaises((ValueError,TypeError)):
                mime(dict(format="arrow",media="application/vnd.apache.arrow."+other,options=opts))
            with self.assertRaises((ValueError,TypeError)):
                mime(dict(format="arrow",media="image/png",options=opts))
            self.assertEqual(unpack("arrow",independently_written(form),opts),ROWS)
            with self.assertRaises(Exception):
                unpack("arrow",b"not an Arrow payload",opts)

    def test_actual_tls_file_response_and_projection(self):
        import gzip,zlib,http.server,ssl,tempfile,threading
        from pathlib import Path
        from test_wire import certificate,wire
        from test_payload import payload_plan
        from test_read_flow import exercise,search,SourceError
        from shahab_mcp_core import read_wire as w
        for broken,media in ((False,"application/vnd.apache.arrow.file"),(True,"application/vnd.apache.arrow.file"),
                             (False,"application/octet-stream"),(True,"application/octet-stream")):
            with self.subTest(broken=broken,media=media),tempfile.TemporaryDirectory() as td:
                ca,key=certificate(Path(td))
                raw=independently_written("file")
                if broken:raw=raw[:len(raw)//2]
                seen=[]
                class Handler(http.server.BaseHTTPRequestHandler):
                    def log_message(self,*a):pass
                    def do_POST(self):
                        seen.append(gzip.decompress(self.rfile.read(int(self.headers["Content-Length"]))))
                        out=gzip.compress(zlib.compress(raw))
                        self.send_response(200)
                        self.send_header("Content-Type",media)
                        self.send_header("Content-Encoding","deflate, gzip")
                        self.send_header("Content-Length",str(len(out)))
                        self.end_headers();self.wfile.write(out)
                server=http.server.HTTPServer(("127.0.0.1",0),Handler)
                context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(ca,key)
                server.socket=context.wrap_socket(server.socket,server_side=True)
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                def setup(p):
                    rule=payload_plan(p,"json","application/json",{"q":{"$field":"q"}},
                        decoder=dict(format="arrow",media=media,options=options("file")))
                    props={"id":{"type":"integer"},"category":{"type":["string","null"]},
                           "value":{"type":["number","null"]},"flag":{"type":["boolean","null"]}}
                    rule["result"].update(version=1,fields={k:k for k in props},
                         schema=dict(type="object",properties=props,required=list(props),additionalProperties=False))
                    rule["steps"][0]["wire"]=wire("1.0")
                try:
                    with exercise(lambda req:w.perform(req,"127.0.0.1",server.server_port,ca),change=setup) as (app,host,sent):
                        if broken:
                            with self.assertRaises(SourceError):search(app)
                        else:
                            out=search(app)
                            self.assertEqual(out.status,"ok")
                            self.assertEqual(out.data["items"],ROWS)
                        self.assertEqual(len(seen),1)
                        self.assertEqual(host.reserved,0)
                finally:server.shutdown();server.server_close();thread.join()

    def test_actual_tls_file_peer_and_host(self):
        from test_wire import server,wire,DATA
        from shahab_mcp_core import read_wire as w
        from test_payload import payload_plan
        from test_read_flow import exercise,search
        received=[]
        def setup(policy):
            rule=payload_plan(policy,"arrow","application/vnd.apache.arrow.file",ROWS,options("file"))
            rule["steps"][0]["wire"]=wire("1.0")
        def oracle(raw):
            inspect_wire("file",raw)
            return DATA
        with server("1.0",received,oracle) as (port,ca),exercise(
            lambda req:w.perform(req,"127.0.0.1",port,ca),change=setup) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"ok")
            self.assertEqual(len(received),1)
            self.assertEqual(host.requests,1)
            self.assertEqual(host.reserved,0)

if __name__=="__main__":unittest.main()
