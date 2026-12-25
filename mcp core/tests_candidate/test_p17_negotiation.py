"""P17 RFC 9110 Accept ranges: independent TLS peer and q=0 rejection."""
import gzip,http.server,ssl,tempfile,threading,unittest,zlib
from pathlib import Path
import httpx
from test_wire import certificate,wire,DATA
from test_payload import payload_plan
from test_read_flow import exercise,search,fixture,SourceError
from shahab_mcp_core import read_wire as w
from shahab_mcp_core.source import SourceClient
ACCEPT="application/json; charset=utf-8;q=0.9, application/vnd.p17+json;q=0.4, text/*;q=0.1, */*;q=0"

class Negotiation(unittest.TestCase):
    def test_media_precedence_vendor_and_quoted_parameters(self):
        from shahab_mcp_core.source import accepts_media
        cases=[
            ("text/*;q=0.3, text/plain;q=0, */*;q=1","text/plain",False),
            ("text/*;q=0.3, text/plain;q=0, */*;q=1","text/html",True),
            ("application/vnd.demo+json; profile=\"a,b\";q=0.7, */*;q=0",
             "application/vnd.demo+json; profile=\"a,b\"",True),
            ("application/vnd.demo+json; profile=\"a,b\";q=0.7, */*;q=0",
             "application/json; profile=\"a,b\"",False),
            ("application/json;charset=utf-8;q=0, application/json;q=1",
             "application/json;charset=UTF-8",False),
            ("application/json;q=1.1","application/json",False),
            ("application/json;q=0.5;q=1","application/json",False),
        ]
        for accept,actual,expected in cases:
            with self.subTest(accept=accept,actual=actual):
                self.assertEqual(accepts_media(accept,actual),expected)

    def test_generic_fetch_q_zero_specificity(self):
        with tempfile.TemporaryDirectory() as td:
            _,_,loaded,*_=fixture(Path(td))
            client=SourceClient(loaded,transport=httpx.MockTransport(lambda req:httpx.Response(
                200,headers={"Content-Type":"application/json; charset=utf-8"},json={"x":1})))
            with self.assertRaises(SourceError):
                client.fetch("https://alpha.example.test/form",accept="application/json;q=0, */*;q=1")
    def test_quality_and_parameters_tls(self):
        for media,positive in (("application/json; charset=UTF-8",True),("application/json; charset=iso-8859-1",False),("text/plain",False)):
            with self.subTest(media=media),tempfile.TemporaryDirectory() as td:
                ca,key=certificate(Path(td));received=[]
                class Handler(http.server.BaseHTTPRequestHandler):
                    def log_message(self,*a):pass
                    def do_POST(self):
                        received.append((self.headers.get("Accept"),self.headers.get("Accept-Language"),
                                         self.headers.get("Accept-Charset")))
                        self.rfile.read(int(self.headers["Content-Length"]))
                        body=gzip.compress(zlib.compress(DATA))
                        self.send_response(200);self.send_header("Content-Type",media)
                        self.send_header("Content-Encoding","deflate, gzip");self.send_header("Content-Length",str(len(body)))
                        self.end_headers();self.wfile.write(body)
                peer=http.server.HTTPServer(("127.0.0.1",0),Handler)
                context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(ca,key)
                peer.socket=context.wrap_socket(peer.socket,server_side=True)
                thread=threading.Thread(target=peer.serve_forever,daemon=True);thread.start()
                def setup(p):
                    rule=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
                    step=rule["steps"][0];step["accept_ranges"]=ACCEPT;step["wire"]=wire("1.0")
                    step["headers"].update({"Accept-Language":["fa;q=0.9","en;q=0.2"],"Accept-Charset":["utf-8","iso-8859-1;q=0"]})
                try:
                    with exercise(lambda req:w.perform(req,"127.0.0.1",peer.server_port,ca),change=setup) as (app,host,sent):
                        if positive:self.assertEqual(search(app).status,"ok")
                        else:
                            with self.assertRaises(SourceError):search(app)
                        self.assertEqual(received,[(ACCEPT,"fa;q=0.9, en;q=0.2","utf-8, iso-8859-1;q=0")])
                        self.assertEqual(host.reserved,0)
                finally:peer.shutdown();peer.server_close();thread.join()

if __name__=="__main__":unittest.main()
