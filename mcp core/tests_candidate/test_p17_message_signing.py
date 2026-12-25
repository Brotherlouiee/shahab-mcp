"""Controlled RFC 9421/9530 contract and destination verification (not live acceptance)."""
import base64,gzip,hashlib,hmac,http.server,ssl,tempfile,threading,unittest,zlib
from pathlib import Path
from unittest.mock import patch
import httpx
from test_wire import certificate,wire,DATA
from test_payload import payload_plan
from test_read_flow import exercise,search,SourceError,host
from shahab_mcp_core import read_wire as w
from shahab_mcp_core.read_signing import content_digest,validate_fields,validate_spec

COMPONENTS=['"@method"','"@target-uri"','"content-type"','"content-encoding"','"x-p17-signed"','"content-digest";sf']
ALGORITHMS=["sha-256","sha-512"]
def spec():
    return dict(kind="Message-Signature",digest_algorithms=ALGORITHMS,label="request-signature",components=COMPONENTS)

def independent_digest(body):
    return "sha-256=:"+base64.b64encode(hashlib.sha256(body).digest()).decode()+":, sha-512=:"+base64.b64encode(hashlib.sha512(body).digest()).decode()+":"

def signature_base(method,url,headers,params,repeat=False):
    if repeat:
        values=(headers.get_list("x-p17-signed") if hasattr(headers,"get_list")
                else headers.get_all("x-p17-signed"))
        # Independent RFC 9421 2.1.3 oracle: preserve each field line,
        # including a comma-containing value, a duplicate, and an empty value.
        selected='"x-p17-signed";bs: '+", ".join(":"+base64.b64encode(v.encode("ascii")).decode()+":" for v in values)
    else:selected='"x-p17-signed": '+headers["x-p17-signed"]
    return ('"@method": '+method+'\n"@target-uri": '+url+
            '\n"content-type": '+headers["content-type"]+
            '\n"content-encoding": '+headers["content-encoding"]+
            '\n'+selected+
            '\n"content-digest";sf: '+headers["content-digest"]+
            '\n"@signature-params": '+params).encode("ascii")


class MessageSigning(unittest.TestCase):
    def test_digest_independent_vector(self):
        raw=b"\x00\xff\x80\n"
        self.assertEqual(content_digest(raw,ALGORITHMS),independent_digest(raw))
        self.assertNotEqual(content_digest(raw+b"x",ALGORITHMS),independent_digest(raw))
        # RFC 9421 published example with sha-512 content digest.
        self.assertEqual(content_digest(b'{"hello": "world"}',["sha-512"]),
            "sha-512=:WZDPaVn/7XgHaAy8pmojAkGWoRx2UFChF41A2svX+TaPm+AbwAgBWnrIiYllu7BNNyealdVLvRwEmTHWXvJwew==:")

    def test_fields_reject_tamper_missing_expiry(self):
        raw=b"body"
        params="("+" ".join(COMPONENTS)+');created=10;expires=20;alg="ed25519"'
        headers=httpx.Headers({"Content-Digest":independent_digest(raw),"Signature-Input":"request-signature="+params,
            "Signature":"request-signature=:YWJj:","content-type":"application/json","content-encoding":"gzip","x-p17-signed":"value"})
        validate_fields(spec(),headers,raw,now=15)
        for key,val,body,n in [
            ("Content-Digest",independent_digest(raw+b"x"),raw,15),
            ("Signature-Input","request-signature="+params.replace(' "content-digest";sf',''),raw,15),
            ("Signature-Input","request-signature="+params+';created=12',raw,15),
            ("Signature","other=:YWJj:",raw,15),
            ("Signature","request-signature=:!: ",raw,15),
            ("x-p17-signed",None,raw,15),
            ("x-p17-signed","value",raw+b"\x00",15),
            ("x-p17-signed","value",raw,20),
        ]:
            with self.subTest(key=key):
                altered=httpx.Headers(headers)
                if val is None:del altered[key]
                else:altered[key]=val
                with self.assertRaises(ValueError):validate_fields(spec(),altered,body,now=n)

    def test_rfc_request_target_and_digest_component_forms(self):
        raw=b"body"
        for target,components in [
            ("https://alpha.example.test/path?q=1",['"@method"','"@authority"','"@scheme"','"@request-target"','"content-digest";bs']),
            ("https://alpha.example.test/path?q=1",['"@method"','"@authority"','"@path"','"@query"','"content-digest";key="sha-256"','"content-digest";key="sha-512"']),
            ("https://alpha.example.test/path",['"@method"','"@authority"','"@path"','"content-digest"']),
        ]:
            with self.subTest(target=target,components=components):
                chosen=dict(spec(),components=components)
                headers=httpx.Headers({"Content-Digest":independent_digest(raw),
                    "Signature-Input":"request-signature=("+" ".join(components)+")",
                    "Signature":"request-signature=:YWJj:"})
                validate_fields(chosen,headers,raw,url=target)
        for target in ("https://alpha.example.test/path?q=1","https://alpha.example.test/path?"):
            with self.assertRaises(ValueError):validate_fields(chosen,headers,raw,url=target)

    def test_trusted_legacy_header_value_not_artificially_capped(self):
        # Diagnostic exercise uses the pre-existing controlled Host and
        # transport; no real token/credential acquired or used.
        fixture="Bearer "+"x"*8192
        def setup(p):
            rule=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
            rule["steps"][0]["provider"]="Bearer"
        def inject(self,**scope):return {"Authorization":fixture}
        def answer(req):
            self.assertEqual(req.headers["Authorization"],fixture)
            return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
        with exercise(answer,change=setup) as (app,h,sent):
            with patch.object(host.Provider,"local_read_headers",inject,create=True):
                out=search(app);self.assertEqual(out.status,"ok")
            self.assertEqual(len(sent),1)
            self.assertNotIn(fixture,str(out)+h.audit.read_text())
        def invalid(self,**scope):return {"Authorization":fixture+"\r\nX-Bad: x"}
        with exercise(lambda req:self.fail("control chars dispatched"),change=setup) as (app,h,sent):
            with patch.object(host.Provider,"local_read_headers",invalid,create=True),self.assertRaises(SourceError):
                search(app)
            self.assertEqual(sent,[])

    def test_repeated_header_commitment(self):
        from shahab_mcp_core.read_signing import header_commitment
        first=httpx.Headers([("Content-Type","application/json"),("content-encoding","gzip"),("content-digest","digest"),("x-p17-signed","first"),("x-p17-signed","second")])
        second=httpx.Headers([("Content-Type","application/json"),("content-encoding","gzip"),("content-digest","digest"),("x-p17-signed","second"),("x-p17-signed","first")])
        combined=httpx.Headers([("Content-Type","application/json"),("content-encoding","gzip"),("content-digest","digest"),("x-p17-signed","first, second")])
        self.assertNotEqual(header_commitment(spec(),first),header_commitment(spec(),second))
        self.assertNotEqual(header_commitment(spec(),first),header_commitment(spec(),combined))

    def test_live_wire_controlled_peer(self):
        for alg in ("hmac-sha256","ed25519"):
            with self.subTest(alg=alg):
                self.actual(alg)

    def test_signed_repeat_physical_lines(self):
        self.actual("hmac-sha256",repeat=True)

    def actual(self,alg,repeat=False):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.exceptions import InvalidSignature
        private=Ed25519PrivateKey.generate()
        key=b"independent-fixture-key"
        def sign(data):
            return private.sign(data) if alg=="ed25519" else hmac.new(key,data,hashlib.sha256).digest()
        def verify(sig,data):
            if alg=="ed25519":
                try:private.public_key().verify(sig,data);return True
                except InvalidSignature:return False
            return hmac.compare_digest(sig,sign(data))
        with tempfile.TemporaryDirectory() as td:
            cert,pk=certificate(Path(td));seen=[];sensitive=[]
            chosen=spec()
            lines=["second","first, literal","second",""]
            if repeat:chosen["components"]=[c+';bs' if c=='"x-p17-signed"' else c for c in COMPONENTS]
            params="("+" ".join(chosen["components"])+');keyid="fixture";alg="'+alg+'"'
            class Peer(http.server.BaseHTTPRequestHandler):
                def log_message(self,*a):pass
                def do_POST(self):
                    body=self.rfile.read(int(self.headers["Content-Length"]))
                    valid=self.headers["Host"]=="alpha.example.test:"+str(self.server.server_port) and self.path=="/search"
                    valid=valid and self.headers["Content-Digest"]==independent_digest(body)
                    if repeat:valid=valid and self.headers.get_all("x-p17-signed")==lines
                    encoded=self.headers["Signature"].split("=:",1)[1][:-1]
                    valid=valid and self.headers["Signature-Input"]=="request-signature="+params and verify(
                        base64.b64decode(encoded),signature_base(self.command,"https://alpha.example.test"+self.path,self.headers,params,repeat))
                    seen.append(valid)
                    if not valid:self.send_error(401);return
                    out=gzip.compress(zlib.compress(DATA))
                    self.send_response(200);self.send_header("Content-Type","application/json")
                    self.send_header("Content-Encoding","deflate, gzip");self.send_header("Content-Length",str(len(out)))
                    self.end_headers();self.wfile.write(out)
            peer=http.server.HTTPServer(("127.0.0.1",0),Peer);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(cert,pk);peer.socket=ctx.wrap_socket(peer.socket,server_side=True)
            th=threading.Thread(target=peer.serve_forever,daemon=True);th.start()
            def setup(p):
                rule=payload_plan(p,"json","application/json",{"q":{"$field":"q"}});step=rule["steps"][0]
                step["provider"]=chosen;step["wire"]=wire("1.0")
                step["headers"]["X-P17-Signed"]=lines.copy() if repeat else "pinned"
                step["public_headers"]={"X-P17-Signed":{"type":"repeat" if repeat else "string","url":step["url"]}}
            def inject(self,**scope):
                headers=httpx.Headers(scope["headers"])
                assert headers["Content-Digest"]==independent_digest(scope["body"])
                assert headers["Content-Encoding"]=="gzip"
                assert scope["signature_spec"]==chosen
                if repeat:assert headers.get_list("X-P17-Signed")==lines
                result={"Signature-Input":"request-signature="+params,"Signature":"request-signature=:"+base64.b64encode(
                    sign(signature_base(scope["method"],scope["url"],headers,params,repeat))).decode()+":"}
                sensitive.extend(result.values());return result
            try:
                with exercise(lambda req:w.perform(req,"127.0.0.1",peer.server_port,cert),change=setup) as (app,h,sent):
                    with patch.object(host.Provider,"local_read_headers",inject,create=True):
                        out=search(app);self.assertEqual(out.status,"ok");self.assertEqual(seen,[True])
                        for value in sensitive:self.assertNotIn(value,str(out)+h.audit.read_text())
                    self.assertEqual(h.reserved,0)
                with exercise(lambda req:self.fail("missing signer dispatched"),change=setup) as (app,h,sent):
                    with self.assertRaises(SourceError):search(app)
                    self.assertEqual(sent,[])
                def bad(self,**scope):
                    result=inject(self,**scope);result["Signature-Input"]=result["Signature-Input"].replace(' "content-digest";sf','');return result
                with exercise(lambda req:self.fail("uncovered digest dispatched"),change=setup) as (app,h,sent):
                    with patch.object(host.Provider,"local_read_headers",bad,create=True),self.assertRaises(SourceError):search(app)
                    self.assertEqual(sent,[])
            finally:peer.shutdown();peer.server_close();th.join()


if __name__=="__main__":unittest.main()
