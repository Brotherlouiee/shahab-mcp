"""P17 actual TLS Connect unary/server-stream cases with literal peer framing."""
import gzip,http.server,json,ssl,struct,tempfile,threading,unittest
from pathlib import Path
from test_wire import certificate,w,DATA
from test_payload import payload_plan,vectors
from test_read_flow import exercise,search,SourceError
ROW={"name":"A"}
SCHEMA=next(vectors())[2]
def env(flag,data):return struct.pack(">BI",flag,len(data))+data

class ConnectRPC(unittest.TestCase):
    def actual(self,mode,message,error=False):
        with tempfile.TemporaryDirectory() as td:
            cert,key=certificate(Path(td));received=[]
            media=("application/connect+" if mode=="stream" else "application/") + ("json" if message=="json" else "proto")
            bare=b'{"name":"A"}' if message=="json" else b"\x0a\x01A"
            class Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self,*a):pass
                def do_POST(self):
                    raw=self.rfile.read(int(self.headers["Content-Length"]))
                    received.append((self.headers.get("Connect-Protocol-Version"),self.headers.get("Content-Type"),
                        self.headers.get("Connect-Content-Encoding"),self.headers.get("Connect-Accept-Encoding"),raw))
                    if mode=="unary":
                        if error:
                            status=400;out=b'{"code":"invalid_argument","message":"fixture"}'
                            contenttype="application/json"
                        else:
                            status=200;out=DATA if message=="json" else b"\x0a\x03\x0a\x01A"
                            contenttype=media
                    else:
                        status=200;contenttype=media
                        end=b'{"error":{"code":"unavailable"}}' if error else b'{"metadata":{"x-test":["ok"]}}'
                        out=env(1,gzip.compress(bare))+env(1,gzip.compress(bare))+env(3,gzip.compress(end))
                    self.send_response(status);self.send_header("Content-Type",contenttype)
                    if mode=="stream":self.send_header("Connect-Content-Encoding","gzip")
                    self.send_header("Content-Length",str(len(out)));self.end_headers();self.wfile.write(out)
            peer=http.server.HTTPServer(("127.0.0.1",0),Handler)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key)
            peer.socket=ctx.wrap_socket(peer.socket,server_side=True)
            th=threading.Thread(target=peer.serve_forever,daemon=True);th.start()
            def setup(p):
                if mode=="stream":
                    opts=dict(message="json" if message=="json" else "protobuf",schema={} if message=="json" else SCHEMA,max_message=1024,max_messages=4,gzip=True)
                    rule=payload_plan(p,"connect",media,[ROW],opts,dict(format="connect",media=media,options=opts))
                    rule["steps"][0]["connect_rpc"]=dict(mode="stream",response_gzip=True)
                elif message=="json":
                    rule=payload_plan(p,"json",media,ROW)
                    rule["steps"][0]["connect_rpc"]=dict(mode="unary")
                else:
                    # Independent response envelope contains repeated Row at field 1.
                    import base64,hashlib
                    from google.protobuf import descriptor_pb2 as pb
                    ds=pb.FileDescriptorSet.FromString(base64.b64decode(SCHEMA["descriptor"]))
                    f=ds.file[0];m=f.message_type.add(name="Envelope")
                    field=m.field.add(name="items",number=1,label=pb.FieldDescriptorProto.LABEL_REPEATED,type=pb.FieldDescriptorProto.TYPE_MESSAGE,type_name=".p.Row")
                    # test_payload.vectors has no package; use the declared full name.
                    field.type_name=("."+f.package+"." if f.package else ".")+f.message_type[0].name
                    schema_raw=ds.SerializeToString()
                    response_opts=dict(descriptor=base64.b64encode(schema_raw).decode(),sha256=hashlib.sha256(schema_raw).hexdigest(),message=(f.package+"." if f.package else "")+"Envelope")
                    rule=payload_plan(p,"protobuf",media,ROW,SCHEMA,dict(format="protobuf",media=media,options=response_opts))
                    rule["result"]["path"]=["items"]
                    rule["steps"][0]["connect_rpc"]=dict(mode="unary")
                rule["steps"][0].update(url="https://alpha.example.test/catalog.Lookup/Read",wire=dict(version="1.0",request=[],response=[],ratio=10,raw_limit=4096))
            try:
                with exercise(lambda req:w.perform(req,"127.0.0.1",peer.server_port,cert),change=setup) as (app,host,sent):
                    if error:
                        with self.assertRaises(SourceError):search(app)
                    else:
                        out=search(app);self.assertEqual(out.status,"ok")
                        if mode=="stream":self.assertEqual(out.data["items"],[ROW,ROW])
                        if mode=="unary" and message=="protobuf":self.assertEqual(out.data["items"],[ROW])
                    self.assertEqual(len(received),1)
                    version,ct,encoding,accept,raw=received[0]
                    self.assertEqual((version,ct),("1",media))
                    if mode=="stream":
                        self.assertEqual((encoding,accept),("gzip","gzip"))
                        flag,size=struct.unpack(">BI",raw[:5]);self.assertEqual((flag,size),(1,len(raw)-5))
                        self.assertEqual(gzip.decompress(raw[5:]),bare)
                    else:
                        self.assertEqual((encoding,accept),(None,None));self.assertEqual(raw,bare)
                    self.assertEqual(host.reserved,0)
            finally:peer.shutdown();peer.server_close();th.join()
    def test_normal_http_connect_metadata(self):
        # Controlled standard HTTP path, without an explicit wire profile.
        # The existing TLS peer cases separately verify literal wire framing.
        import base64,hashlib,httpx
        from google.protobuf import descriptor_pb2 as pb
        ds=pb.FileDescriptorSet.FromString(base64.b64decode(SCHEMA["descriptor"]))
        f=ds.file[0];m=f.message_type.add(name="Envelope")
        field=m.field.add(name="items",number=1,label=pb.FieldDescriptorProto.LABEL_REPEATED,
                          type=pb.FieldDescriptorProto.TYPE_MESSAGE,
                          type_name=("."+f.package+"." if f.package else ".")+f.message_type[0].name)
        schema_raw=ds.SerializeToString()
        response_opts=dict(descriptor=base64.b64encode(schema_raw).decode(),
                           sha256=hashlib.sha256(schema_raw).hexdigest(),
                           message=(f.package+"." if f.package else "")+"Envelope")
        for mode in ("unary","stream"):
            for message in ("json","protobuf"):
                with self.subTest(mode=mode,message=message):
                    media=("application/connect+" if mode=="stream" else "application/")+("json" if message=="json" else "proto")
                    bare=b'{"name":"A"}' if message=="json" else b"\x0a\x01A"
                    def setup(p):
                        if mode=="stream":
                            opts=dict(message="json" if message=="json" else "protobuf",
                                      schema={} if message=="json" else SCHEMA,max_message=1024,max_messages=4,gzip=True)
                            r=payload_plan(p,"connect",media,[ROW],opts,dict(format="connect",media=media,options=opts))
                            r["steps"][0]["connect_rpc"]=dict(mode="stream",response_gzip=True)
                        elif message=="json":
                            r=payload_plan(p,"json",media,ROW)
                            r["steps"][0]["connect_rpc"]=dict(mode="unary")
                        else:
                            r=payload_plan(p,"protobuf",media,ROW,SCHEMA,dict(format="protobuf",media=media,options=response_opts))
                            r["result"]["path"]=["items"]
                            r["steps"][0]["connect_rpc"]=dict(mode="unary")
                        r["steps"][0]["url"]="https://alpha.example.test/catalog.Lookup/Read"
                        self.assertNotIn("wire",r["steps"][0])
                    def respond(req):
                        self.assertEqual(req.headers["Connect-Protocol-Version"],"1")
                        self.assertEqual(req.headers["Content-Type"],media)
                        if mode=="stream":
                            self.assertEqual(req.headers["Connect-Content-Encoding"],"gzip")
                            self.assertEqual(req.headers["Connect-Accept-Encoding"],"gzip")
                            flag,size=struct.unpack(">BI",req.content[:5])
                            self.assertEqual((flag,size),(1,len(req.content)-5))
                            self.assertEqual(gzip.decompress(req.content[5:]),bare)
                            end=b'{"metadata":{"x-test":["ok"]}}'
                            data=env(1,gzip.compress(bare))+env(1,gzip.compress(bare))+env(3,gzip.compress(end))
                            return httpx.Response(200,headers={"Content-Type":media,"Connect-Content-Encoding":"gzip"},content=data)
                        self.assertNotIn("Connect-Content-Encoding",req.headers)
                        self.assertEqual(req.content,bare)
                        return httpx.Response(200,headers={"Content-Type":media},
                                              content=DATA if message=="json" else b"\x0a\x03\x0a\x01A")
                    with exercise(respond,change=setup) as (app,host,sent):
                        result=search(app)
                        self.assertEqual(result.status,"ok")
                        self.assertEqual(len(sent),1)
                        self.assertEqual(host.requests,1)
                        self.assertEqual(host.reserved,0)
                        if mode=="stream":self.assertEqual(result.data["items"],[ROW,ROW])
                        if mode=="unary" and message=="protobuf":self.assertEqual(result.data["items"],[ROW])
    def test_unary_json_and_protobuf(self):
        for message in ("json","protobuf"):
            with self.subTest(message=message):self.actual("unary",message)
    def test_stream_json_and_protobuf(self):
        for message in ("json","protobuf"):
            with self.subTest(message=message):self.actual("stream",message)
    def test_error_unary_and_end_stream(self):
        for mode in ("unary","stream"):
            with self.subTest(mode=mode):self.actual(mode,"json",True)

if __name__=="__main__":unittest.main()
