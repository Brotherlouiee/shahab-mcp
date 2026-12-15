import base64
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
import grpc

from shahab_mcp_core.read_payload import pack,unpack
from shahab_mcp_core.read_frames import PREFIX
from test_wire import certificate,w,exercise,search,SourceError
from test_payload import payload_plan,vectors,ROW


def settings():
    schema=next(vectors())[2]
    return dict(message="protobuf",schema=schema,max_message=1024,max_messages=4,gzip=False)


class Streaming(unittest.TestCase):
    def test_native(self):
        opts=settings()
        seen=[]
        def respond(rows,context):
            for row in rows:
                seen.append(unpack("protobuf",row,opts["schema"]))
                yield pack("protobuf",ROW,opts["schema"])
            if fail:
                context.abort(grpc.StatusCode.UNAVAILABLE,"synthetic")
        def change(p):
            r=payload_plan(p,"grpc","application/grpc",[{"name":{"$field":"q"}},ROW],opts,
                dict(format="grpc",media="application/grpc",options=opts))
            r["steps"][0].update(url="https://alpha.example.test/catalog.Lookup/List",
                wire=dict(version="2",request=[],response=[],ratio=10,raw_limit=4096))
        with tempfile.TemporaryDirectory() as td,ThreadPoolExecutor(2) as pool:
            ca,key=certificate(Path(td))
            srv=grpc.server(pool)
            srv.add_generic_rpc_handlers((grpc.method_handlers_generic_handler("catalog.Lookup",{
                "List":grpc.stream_stream_rpc_method_handler(respond)}),))
            creds=grpc.ssl_server_credentials([(key.read_bytes(),ca.read_bytes())])
            port=srv.add_secure_port("127.0.0.1:0",creds)
            srv.start()
            try:
                for fail in (False,True):
                    seen.clear()
                    with exercise(lambda req:w.perform(req,"127.0.0.1",port,ca),change=change) as (a,h,sent):
                        if fail:
                            with self.assertRaisesRegex(SourceError,"grpc_status_error"):
                                search(a)
                        else:
                            self.assertEqual(search(a).data["items"],[ROW,ROW])
                        self.assertEqual(seen,[{"name":"سلام"},ROW])
                        self.assertEqual((h.requests,h.reserved),(1,0))
            finally:
                srv.stop(0).wait()

    def test_web_connect(self):
        for kind in ("grpc-web","grpc-web-text","connect"):
            opts=settings()
            if kind=="connect":
                opts.update(message="json",schema={})
            req=pack(kind,[ROW],opts)
            with self.assertRaises(ValueError):
                unpack(kind,req,opts)
            raw=base64.b64decode(req) if kind=="grpc-web-text" else req
            for error in (False,True):
                if kind=="connect":
                    status=b'{"error":{"code":"unknown"}}' if error else b'{}'
                else:
                    status=b"grpc-status: 7\r\n" if error else b"grpc-status: 0\r\n"
                response=raw+PREFIX.pack(2 if kind=="connect" else 128,len(status))+status
                if kind=="grpc-web-text":
                    response=base64.b64encode(response)
                if error:
                    with self.assertRaises(ValueError):
                        unpack(kind,response,opts)
                else:
                    self.assertEqual(unpack(kind,response,opts),[ROW])
