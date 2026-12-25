"""P17 v1.2 diagnostic regression of exact physical public field lines."""
import gzip, http.server, ssl, tempfile, threading, unittest, zlib
from pathlib import Path
from unittest.mock import patch
import httpx
from test_wire import certificate,wire,DATA
from test_payload import payload_plan
from test_read_flow import exercise,search,SourceError,host
from shahab_mcp_core import read_wire as w
from shahab_mcp_core.source import SourceClient

NAME="X-Public-Context"
LINES=["second", "first, literal", "second", ""]
def setup(p, *, curl=False):
    step=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})["steps"][0]
    step["public_headers"]={NAME:dict(type="repeat",url=step["url"]),"X-Combine":dict(type="list",url=step["url"])}
    step["headers"].update({NAME:LINES.copy(),"X-Combine":["one","two"],"Accept-Language":["en-x-"+str(i) for i in range(60)],"X-API-Version":"a"*513})
    if curl:step["wire"]=wire("1.0")

class Repeated(unittest.TestCase):
    def test_exact_httpx_headers(self):
        def respond(req):
            self.assertEqual(req.headers.get_list(NAME),LINES)
            self.assertEqual(req.headers.get_list("x-combine"),["one, two"])
            self.assertEqual(req.headers["x-api-version"],"a"*513)
            self.assertEqual(req.headers["accept-language"],", ".join("en-x-"+str(i) for i in range(60)))
            return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
        with exercise(respond,change=setup) as (app,h,sent):
            self.assertEqual(search(app).status,"ok")
            self.assertEqual(len(sent),1)
            self.assertEqual(h.reserved,0)

    def test_actual_curl_peer(self):
        with tempfile.TemporaryDirectory() as td:
            ca,key=certificate(Path(td));received=[]
            class Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self,*a):pass
                def do_POST(self):
                    received.append(self.headers.get_all(NAME))
                    self.rfile.read(int(self.headers["Content-Length"]))
                    raw=gzip.compress(zlib.compress(DATA))
                    self.send_response(200)
                    self.send_header("Content-Type","application/json")
                    self.send_header("Content-Encoding","deflate, gzip")
                    self.send_header("Content-Length",str(len(raw)))
                    self.end_headers();self.wfile.write(raw)
            peer=http.server.HTTPServer(("127.0.0.1",0),Handler)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(ca,key)
            peer.socket=ctx.wrap_socket(peer.socket,server_side=True)
            thread=threading.Thread(target=peer.serve_forever,daemon=True);thread.start()
            try:
                with exercise(lambda req:w.perform(req,"127.0.0.1",peer.server_port,ca),change=lambda p:setup(p,curl=True)) as (app,h,sent):
                    self.assertEqual(search(app).status,"ok")
                    self.assertEqual(received,[LINES]); self.assertEqual(h.reserved,0)
            finally:peer.shutdown();peer.server_close();thread.join()

    def test_after_grant_tampering(self):
        original=SourceClient._send_read
        for altered in (["first, literal","second","second",""],LINES[:-1],LINES+["new"],", ".join(LINES)):
            with self.subTest(altered=altered),exercise(lambda req:self.fail("unexpected dispatch"),change=setup) as (a,h,sent):
                def mutate(client,url,op,method,body,mime,accept,headers,*args,**kw):
                    return original(client,url,op,method,body,mime,accept,headers|{NAME:altered},*args,**kw)
                with patch.object(SourceClient,"_send_read",mutate),self.assertRaisesRegex(SourceError,"wire_mismatch"):
                    search(a)
                self.assertEqual(sent,[])

    def test_independent_host_rejects_flattened_or_reordered_commitment(self):
        from hashlib import sha256
        from shahab_mcp_core.authorization import wire_digest
        original=host.Provider.bind_step
        def mutate(provider,**args):
            def oracle(values):
                return sha256(b"\0shahab-field-lines-v1\0"+b"".join(sha256(line.encode()).digest() for line in values)).hexdigest()
            self.assertEqual(args["headers"][NAME],oracle(LINES))
            for fake in (sha256(", ".join(LINES).encode()).hexdigest(),oracle([LINES[1],LINES[0],*LINES[2:]])):
                headers=args["headers"]|{NAME:fake}
                scope=args["scope"]; method,url,accept=("POST","https://alpha.example.test/search","application/json")
                identity=wire_digest(method,url,args["mime"],accept,args["body_hash"],headers,scope)
                self.assertFalse(original(provider,**(args|dict(headers=headers,identity=identity))))
            return original(provider,**args)
        with exercise(lambda req:httpx.Response(200,headers={"content-type":"application/json"},content=DATA),change=setup) as (a,h,sent),patch.object(host.Provider,"bind_step",mutate):
            self.assertEqual(search(a).status,"ok")
            self.assertEqual(len(sent),1)

    def test_invalid_values_and_types(self):
        from shahab_mcp_core.read_plan import application_headers
        url="https://alpha.example.test/search"
        for name,value in (("Authorization",["a","b"]),("X-Public",["a\r\nHost:b"]),("X-Public",["a\0"]),("X-Public",[]),("X-Public","a"),("X-Public",[1])):
            with self.subTest(name=name,value=value),self.assertRaises(ValueError):
                application_headers(dict(url=url,headers={name:value},public_headers={name:dict(type="repeat",url=url)}))

if __name__=="__main__":unittest.main()
