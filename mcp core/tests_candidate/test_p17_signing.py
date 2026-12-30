"""P17 trusted signer witness; fixture-only synthetic key and real TLS peer."""
import base64,gzip,hashlib,hmac,http.server,ssl,tempfile,threading,unittest,zlib
from pathlib import Path
from unittest.mock import patch
from test_wire import certificate,wire,DATA
from test_payload import payload_plan
from test_read_flow import exercise,search,SourceError,host
from shahab_mcp_core import read_wire as w

FIXTURE_KEY=b"p17-independent-noncredential-hmac-fixture"

def mac(data):return hmac.new(FIXTURE_KEY,data,hashlib.sha256).digest()

class Signing(unittest.TestCase):
    def actual(self,kind,wrong=False):
        with tempfile.TemporaryDirectory() as td:
            cert,key=certificate(Path(td));seen=[];signatures=[]
            class Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self,*a):pass
                def do_POST(self):
                    body=self.rfile.read(int(self.headers["Content-Length"]))
                    # Existing TLS fixture rewrites only the port when it
                    # routes the approved HTTPS origin to the local peer.
                    # Independently reject any other host/path before undoing
                    # that exact test-only transport mapping.
                    assert self.headers["Host"]=="alpha.example.test:"+str(self.server.server_port)
                    assert self.path=="/search"
                    url="https://alpha.example.test"+self.path
                    mime=self.headers["Content-Type"]
                    if kind=="HMAC":
                        canonical=(self.command+"\n"+url+"\n"+mime+"\n"+
                                   self.headers["X-P17-Signed"]+"\n"+hashlib.sha256(body).hexdigest()).encode("ascii")
                        valid=hmac.compare_digest(self.headers.get("Authorization",""),"HMAC "+mac(canonical).hex())
                    else:
                        params='("@method" "@target-uri" "content-type");keyid="p17-fixture";alg="hmac-sha256"'
                        canonical=('"@method": '+self.command+'\n"@target-uri": '+url+
                                   '\n"content-type": '+mime+'\n"@signature-params": '+params).encode("ascii")
                        valid=(self.headers.get("Signature-Input")=="sig1="+params and hmac.compare_digest(
                            self.headers.get("Signature",""),"sig1=:"+base64.b64encode(mac(canonical)).decode()+":"))
                    seen.append(valid)
                    if not valid:
                        self.send_error(401);return
                    out=gzip.compress(zlib.compress(DATA))
                    self.send_response(200);self.send_header("Content-Type","application/json")
                    self.send_header("Content-Encoding","deflate, gzip");self.send_header("Content-Length",str(len(out)))
                    self.end_headers();self.wfile.write(out)
            peer=http.server.HTTPServer(("127.0.0.1",0),Handler)
            context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(cert,key)
            peer.socket=context.wrap_socket(peer.socket,server_side=True)
            th=threading.Thread(target=peer.serve_forever,daemon=True);th.start()
            def setup(p):
                rule=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
                step=rule["steps"][0];step["provider"]=kind;step["wire"]=wire("1.0")
                step["headers"]["X-P17-Signed"]="pinned"
                step["public_headers"]={"X-P17-Signed":{"type":"string","url":step["url"]}}
            def inject(self,**scope):
                if kind=="HMAC":
                    digest=hashlib.sha256(scope["body"]+(b"x" if wrong else b"")).hexdigest()
                    signed="\n".join((scope["method"],scope["url"],scope["mime"],"pinned",digest))
                    result={"Authorization":"HMAC "+mac(signed.encode("ascii")).hex()}
                else:
                    params='("@method" "@target-uri" "content-type");keyid="p17-fixture";alg="hmac-sha256"'
                    signed='"@method": '+scope["method"]+'\n"@target-uri": '+scope["url"]+'\n"content-type": '+scope["mime"]+'\n"@signature-params": '+params
                    result={"Signature-Input":"sig1="+params,"Signature":"sig1=:"+base64.b64encode(mac(signed.encode("ascii"))).decode()+":"}
                signatures.extend(result.values());return result
            try:
                with exercise(lambda req:w.perform(req,"127.0.0.1",peer.server_port,cert),change=setup) as (app,h,sent):
                    with patch.object(host.Provider,"local_read_headers",inject,create=True):
                        if wrong:
                            with self.assertRaises(SourceError):search(app)
                        else:
                            out=search(app);self.assertEqual(out.status,"ok")
                            for signature in signatures:self.assertNotIn(signature,str(out)+h.audit.read_text())
                    self.assertEqual(seen,[not wrong]);self.assertEqual(h.reserved,0)
                with exercise(lambda req:self.fail("no signer must not dispatch"),change=setup) as (app,h,sent):
                    with self.assertRaises(SourceError):search(app)
                    self.assertEqual(sent,[])
            finally:peer.shutdown();peer.server_close();th.join()
    def test_hmac_exact_method_url_mime_header_and_body(self):self.actual("HMAC")
    def test_invalid_body_commitment_rejected_by_peer(self):self.actual("HMAC",True)
    def test_rfc9421_header_components_existing_provider(self):self.actual("Message-Signature")

if __name__=="__main__":unittest.main()
