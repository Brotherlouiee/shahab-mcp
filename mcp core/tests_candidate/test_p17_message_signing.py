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


class StatelessSignedRead(unittest.TestCase):
    URL="https://alpha.example.test/search"
    COMPONENTS=['"@method"','"@target-uri"','"@authority"','"signature-agent";key="sig1"','"content-digest"']
    def rule(self,p,signed=False):
        rule=payload_plan(p,"json","application/json",{})
        rule.update(filters={},pairs=[])
        step=rule["steps"][0]
        step.update(method="GET",codec=None,mapping={},headers={})
        rule["result"]=dict(version=1,path=["record"],fields={"title":"title"},empty=False,cardinality="one",
            schema=dict(type="object",additionalProperties=False,properties={"title":{"type":"string"}},required=["title"]))
        if signed:
            step.update(headers={"Signature-Agent":'sig1="https://alpha.example.test/key.json"'},
                public_headers={"Signature-Agent":{"type":"string","url":self.URL}},
                provider=dict(kind="Message-Signature",label="sig1",digest_algorithms=["sha-256"],components=self.COMPONENTS,
                              parameters={"keyid":'"fixture"',"alg":'"ed25519"',"tag":'"web-bot-auth"'}))
        return rule

    def test_exact_terminal_get_singleton_and_host_settlement(self):
        def peer(req):
            self.assertEqual((req.method,str(req.url),req.content),("GET",self.URL,b""))
            return httpx.Response(200,json={"record":{"title":"A public object","excluded":"not selected"}})
        with exercise(peer,change=self.rule) as (app,h,sent):
            out=app._read_contract("branches",{})
            self.assertEqual((out.status,out.data["items"],len(sent)),("ok",[{"title":"A public object"}],1))
            self.assertEqual(h.reserved,0);self.assertFalse(h.flows)
            with self.assertRaises(SourceError):app._read_contract("branches",{"query":"wrong"})
            self.assertEqual(len(sent),1)

    def test_signed_get_existing_provider_boundary(self):
        import time
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from run_post_candidate import ed25519_headers
        key=Ed25519PrivateKey.generate(); chosen={}
        def setup(p):chosen.update(self.rule(p,signed=True)["steps"][0]["provider"])
        def inject(self,**scope):
            return ed25519_headers(key,scope["signature_spec"],scope["method"],scope["url"],scope["headers"],scope["body"],int(time.time())+30)
        def peer(req):
            self.assertEqual((req.method,str(req.url),req.content),("GET",self.URL,b""))
            digest="sha-256=:"+base64.b64encode(hashlib.sha256(b"").digest()).decode()+":"
            self.assertEqual(req.headers["content-digest"],digest)
            params=req.headers["signature-input"].split("=",1)[1]
            base='"@method": GET\n"@target-uri": '+self.URL+'\n"@authority": alpha.example.test\n"signature-agent";key="sig1": "https://alpha.example.test/key.json"\n"content-digest": '+digest+'\n"@signature-params": '+params
            key.public_key().verify(base64.b64decode(req.headers["signature"].split("=:",1)[1][:-1]),base.encode())
            return httpx.Response(200,json={"record":{"title":"Signed data"}})
        with exercise(peer,change=setup) as (app,h,sent):
            with patch.object(host.Provider,"local_read_headers",inject,create=True):
                out=app._read_contract("branches",{})
                self.assertEqual(out.data["items"],[{"title":"Signed data"}]);self.assertEqual(len(sent),1)
        with exercise(lambda req:self.fail("missing signer dispatched"),change=setup) as (app,h,sent):
            with self.assertRaises(SourceError):app._read_contract("branches",{})
            self.assertEqual(sent,[])

    def test_singleton_explicit_shape_and_v2_error_gate(self):
        from shahab_mcp_core.read_fields import DEFAULT
        from shahab_mcp_core.read_result import project,validate_profile
        from test_r17_projection import json_profile,json_data
        from copy import deepcopy
        p=json_profile(); d=json_data(); expected=project(d,p,"application/json",DEFAULT)
        single=deepcopy(d); single["items"]=single["items"][0]
        with self.assertRaises(ValueError):project(single,p,"application/json",DEFAULT)
        p["cardinality"]="one";validate_profile(p,"application/json",DEFAULT)
        self.assertEqual(project(single,p,"application/json",DEFAULT),expected)
        with self.assertRaises(ValueError):project(d,p,"application/json",DEFAULT)
        single["status"]="failed"
        with self.assertRaises(ValueError):project(single,p,"application/json",DEFAULT)

    def test_singleton_v1_legacy_array_unchanged(self):
        from shahab_mcp_core.read_fields import DEFAULT
        from shahab_mcp_core.read_result import project,validate_profile
        from test_read_flow import fixture
        with tempfile.TemporaryDirectory() as td:
            p,*_=fixture(Path(td)); spec=self.rule(p)["result"]
        data={"record":{"title":"one"}}
        validate_profile(spec,"application/json",DEFAULT)
        self.assertEqual(project(data,spec,"application/json",DEFAULT),("ok",[{"title":"one"}]))
        self.assertEqual(project({"record":[data["record"]]},spec,"application/json",DEFAULT),("error",[]))
        del spec["cardinality"]
        self.assertEqual(project(data,spec,"application/json",DEFAULT),("error",[]))
        self.assertEqual(project({"record":[data["record"]]},spec,"application/json",DEFAULT),("ok",[{"title":"one"}]))

    @unittest.skipUnless(__import__("sys").platform=="win32","Windows-bound independent credential")
    def test_local_binding_pins_exact_scope_and_public_key(self):
        import json,time,win32crypt
        from types import SimpleNamespace
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives import serialization
        from run_post_candidate import signing_binding,bind_signer
        from test_read_flow import fixture
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();p,*_=fixture(root);rule=self.rule(p,signed=True)
            key=Ed25519PrivateKey.generate();raw=key.private_bytes(serialization.Encoding.Raw,serialization.PrivateFormat.Raw,serialization.NoEncryption())
            x=base64.urlsafe_b64encode(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)).decode().rstrip("=")
            kid=base64.urlsafe_b64encode(hashlib.sha256(json.dumps({"crv":"Ed25519","kty":"OKP","x":x},sort_keys=True,separators=(",",":")).encode()).digest()).decode().rstrip("=")
            spec=rule["steps"][0]["provider"];spec["parameters"]["keyid"]=json.dumps(kid)
            name=root/"key.dpapi";name.write_bytes(win32crypt.CryptProtectData(raw,"test",None,None,None,0))
            step=rule["steps"][0];cfg=dict(kind="windows-dpapi-ed25519",key_file=str(name),key_sha256=hashlib.sha256(name.read_bytes()).hexdigest(),public_x=x,keyid=kid,steps=[dict(id=step["id"],method=step["method"],url=step["url"],spec=spec)])
            path=root/"signing.json";path.write_text(json.dumps(cfg))
            binding=signing_binding(root,rule); provider=SimpleNamespace(deadline=time.monotonic()+60);bind_signer(provider,binding,rule)
            request=dict(kind="Message-Signature",session="s",run="r",method="GET",url=self.URL,body=None,mime=None,step_id=step["id"],signature_spec=spec,headers=[(b"signature-agent",b'sig1="https://alpha.example.test/key.json"'),(b"content-digest",content_digest(b"",["sha-256"]).encode())])
            self.assertIn("Signature",provider.local_read_headers(**request))
            with self.assertRaises((ValueError,AssertionError)):provider.local_read_headers(**dict(request,url="https://other.example.test/search"))
            with self.assertRaises((ValueError,AssertionError)):provider.local_read_headers(**dict(request,method="POST"))
            bad=dict(cfg,key_sha256="0"*64);path.write_text(json.dumps(bad))
            with self.assertRaises((ValueError,AssertionError)):signing_binding(root,rule)

    def test_signed_get_wrong_scope_and_digest_fail_closed(self):
        from run_post_candidate import ed25519_headers
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        key=Ed25519PrivateKey.generate()
        chosen=dict(kind="Message-Signature",digest_algorithms=["sha-256"],label="sig1",components=self.COMPONENTS)
        headers=[(b"signature-agent",b'sig1="https://alpha.example.test/key.json"'),(b"content-digest",b"wrong")]
        with self.assertRaises(ValueError):ed25519_headers(key,chosen,"GET",self.URL,headers,b"",2000000000)
        # A non-terminal/cookie-bearing GET must not be accepted by the new terminal condition.
        from shahab_mcp_core.read_plan import validate_plan
        from test_read_flow import fixture
        with tempfile.TemporaryDirectory() as td:
            p,*_=fixture(Path(td));rule=self.rule(p);rule["steps"][0]["method"]="HEAD"
            with self.assertRaises(ValueError):validate_plan(rule,p["domains"],p["response_bytes"])


class P256LocalSigning(unittest.TestCase):
    def test_signed_nonempty_post_independent_verification(self):
        import time
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
        from cryptography.exceptions import InvalidSignature
        from run_post_candidate import message_signature_headers
        key=ec.generate_private_key(ec.SECP256R1())
        chosen=dict(kind="Message-Signature",label="sig1",digest_algorithms=["sha-256"],
            components=['"@method"','"@authority"','"@path"','"content-digest"','"content-type"'],
            parameters={"keyid":'"fixture"',"alg":'"ecdsa-p256-sha256"'})
        def setup(p):
            rule=payload_plan(p,"json","application/json",{"q":{"$field":"q"}})
            rule["steps"][0]["provider"]=chosen
        def inject(self,**scope):
            return message_signature_headers(key,scope["signature_spec"],scope["method"],scope["url"],scope["headers"],scope["body"],int(time.time())+30)
        def peer(req):
            self.assertEqual(req.method,"POST"); self.assertTrue(req.content and req.content!=b"{}")
            digest="sha-256=:"+base64.b64encode(hashlib.sha256(req.content).digest()).decode()+":"
            self.assertEqual(req.headers["content-digest"],digest)
            params=req.headers["signature-input"].split("=",1)[1]
            base=('"@method": POST\n"@authority": alpha.example.test\n"@path": /search\n"content-digest": '+digest+'\n"content-type": '+req.headers["content-type"]+'\n"@signature-params": '+params).encode("ascii")
            sig=base64.b64decode(req.headers["signature"].split("=:",1)[1][:-1]); self.assertEqual(len(sig),64)
            der=encode_dss_signature(int.from_bytes(sig[:32],"big"),int.from_bytes(sig[32:],"big")); key.public_key().verify(der,base,ec.ECDSA(hashes.SHA256()))
            with self.assertRaises(InvalidSignature):key.public_key().verify(der,base.replace(digest.encode(),b"tampered"),ec.ECDSA(hashes.SHA256()))
            return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
        with exercise(peer,change=setup) as (app,h,sent):
            with patch.object(host.Provider,"local_read_headers",inject,create=True):
                out=search(app); self.assertEqual(out.status,"ok")
            self.assertEqual(len(sent),1); self.assertEqual(h.reserved,0); self.assertFalse(h.flows)
        with self.assertRaises(ValueError):
            message_signature_headers(ec.generate_private_key(ec.SECP384R1()),chosen,"POST","https://alpha.example.test/search",[("content-type","application/json"),("content-digest",content_digest(b"{}",["sha-256"]))],b"{}",int(time.time())+30)

    @unittest.skipUnless(__import__("sys").platform=="win32","Windows-bound independent credential")
    def test_p256_binding_scope_key_and_algorithm(self):
        import json,time,win32crypt
        from types import SimpleNamespace
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from run_post_candidate import signing_binding,bind_signer
        key=ec.generate_private_key(ec.SECP256R1()); n=key.public_key().public_numbers()
        b64=lambda a:base64.urlsafe_b64encode(a).decode().rstrip("=")
        x,y=b64(n.x.to_bytes(32,"big")),b64(n.y.to_bytes(32,"big"))
        kid=b64(hashlib.sha256(json.dumps({"crv":"P-256","kty":"EC","x":x,"y":y},sort_keys=True,separators=(",",":")).encode()).digest())
        url="https://alpha.example.test/search"; body=b'{"q":"real-shaped input"}'
        chosen=dict(kind="Message-Signature",label="sig1",digest_algorithms=["sha-256"],components=['"@method"','"@authority"','"@path"','"content-digest"','"content-type"'],parameters={"keyid":json.dumps(kid),"alg":'"ecdsa-p256-sha256"'})
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve(); name=root/"key.dpapi"; raw=key.private_bytes(serialization.Encoding.DER,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()); name.write_bytes(win32crypt.CryptProtectData(raw,"test",None,None,None,0))
            step=dict(id="lookup",method="POST",url=url,provider=chosen); rule=dict(steps=[step],expires="2099-01-01T00:00:00+00:00",ttl=60)
            cfg=dict(kind="windows-dpapi-ecdsa-p256",key_file=str(name),key_sha256=hashlib.sha256(name.read_bytes()).hexdigest(),public_x=x,public_y=y,keyid=kid,steps=[dict(id="lookup",method="POST",url=url,spec=chosen)])
            path=root/"signing.json"; path.write_text(json.dumps(cfg)); binding=signing_binding(root,rule); provider=SimpleNamespace(deadline=time.monotonic()+60); bind_signer(provider,binding,rule)
            req=dict(kind="Message-Signature",session="s",run="r",method="POST",url=url,body=body,mime="application/json",step_id="lookup",signature_spec=chosen,headers=[("content-type","application/json"),("content-digest",content_digest(body,["sha-256"]))]); self.assertIn("Signature",provider.local_read_headers(**req))
            for change in (dict(method="GET"),dict(url="https://other.example.test/search"),dict(body=b"modified")):
                with self.assertRaises(ValueError):provider.local_read_headers(**dict(req,**change))
            path.write_text(json.dumps(dict(cfg,public_y="A"*43)))
            with self.assertRaises(ValueError):signing_binding(root,rule)
            path.write_text(json.dumps(cfg)); chosen["parameters"]["alg"]='"ed25519"'
            with self.assertRaises(ValueError):signing_binding(root,rule)


class HmacHeaderBinding(unittest.TestCase):
    URL="https://alpha.example.test/search"
    NAMES=["X-Client-Id","X-Client-Time","X-Client-Mac"]
    def rule(self,p):
        rule=StatelessSignedRead().rule(p); rule["steps"][0]["provider"]={"kind":"HMAC","headers":self.NAMES.copy()}; return rule

    def binding(self):
        return {"keyid":"owner-fixture-id","header_roles":dict(zip(("key","timestamp","signature"),self.NAMES)),
                "canonicalization":{"components":["timestamp","method","path","body-md5-hex-or-empty"],"separator":"\n","encoding":"hex","timestamp_unit":"seconds"}}

    def test_generic_hmac_real_wire_fields_and_host_settlement(self):
        import time
        from run_post_candidate import hmac_headers
        key=b"fixture-only-secret"; binding=self.binding(); captured=[]
        def inject(self,**scope):
            assert scope["kind"]=="HMAC" and scope["body"] is None
            return hmac_headers(key,binding,scope["method"],scope["url"],scope["body"],int(time.time())+30)
        def peer(req):
            self.assertEqual((req.method,str(req.url),req.content),("GET",self.URL,b""))
            ts=req.headers[self.NAMES[1]]; expected=hmac.new(key,(ts+"\nGET\n/search\n").encode("ascii"),hashlib.sha256).hexdigest()
            self.assertEqual(req.headers[self.NAMES[2]],expected); self.assertEqual(req.headers[self.NAMES[0]],"owner-fixture-id")
            captured.extend([req.headers[name] for name in self.NAMES]); return httpx.Response(200,json={"record":{"title":"Actual-shaped response"}})
        with exercise(peer,change=self.rule) as (app,h,sent):
            with patch.object(host.Provider,"local_read_headers",inject,create=True):
                out=app._read_contract("branches",{})
                self.assertEqual(out.status,"ok");self.assertEqual(out.data["items"],[{"title":"Actual-shaped response"}])
            self.assertEqual(len(sent),1);self.assertEqual(h.reserved,0);self.assertFalse(h.flows)
            # A public Unix timestamp may legitimately equal the Host event time.
            for value in (captured[0],captured[2]):self.assertNotIn(value,h.audit.read_text()+str(out))
            for name in self.NAMES:self.assertNotIn(name,h.audit.read_text()+str(out))
        def wrong(self,**scope):return {"X-Client-Id":"owner-fixture-id","X-Client-Time":"1","Unexpected":"bad"}
        with exercise(lambda req:self.fail("unapproved header dispatched"),change=self.rule) as (app,h,sent):
            with patch.object(host.Provider,"local_read_headers",wrong,create=True),self.assertRaises(SourceError):app._read_contract("branches",{})
            self.assertEqual(sent,[])

    def test_hmac_fields_collision_and_reserved_controls_rejected(self):
        from shahab_mcp_core.authorization import provider_headers
        from shahab_mcp_core.read_plan import validate_plan
        from test_read_flow import fixture
        self.assertEqual(provider_headers("HMAC"),("Authorization",))
        for names in (["Host"],["Cookie"],["Content-Length"],["X-Forwarded-Host"],["Signature","signature"],["bad name"],[]):
            with self.subTest(names=names),self.assertRaises(ValueError):provider_headers({"kind":"HMAC","headers":names})
        with tempfile.TemporaryDirectory() as td:
            p,*_=fixture(Path(td)); rule=self.rule(p); step=rule["steps"][0]
            step["headers"]={"X-Client-Id":"collision"};step["public_headers"]={"X-Client-Id":{"type":"string","url":self.URL}}
            with self.assertRaises(ValueError):validate_plan(rule,p["domains"],p["response_bytes"])

    @unittest.skipUnless(__import__("sys").platform=="win32","Windows-bound independent credential")
    def test_hmac_dpapi_scope_and_pinned_format(self):
        import json,time,win32crypt
        from types import SimpleNamespace
        from run_post_candidate import signing_binding,bind_signer,hmac_headers
        from test_read_flow import fixture
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve(); p,*_=fixture(root); rule=self.rule(p); step=rule["steps"][0]; key=b"independent-fixture-key"; file=root/"key.dpapi"; file.write_bytes(win32crypt.CryptProtectData(key,"test",None,None,None,0)); cfg=self.binding(); cfg.update(kind="windows-dpapi-hmac-sha256",key_file=str(file),key_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),steps=[dict(id=step["id"],method="GET",url=self.URL,spec=step["provider"])])
            path=root/"signing.json";path.write_text(json.dumps(cfg)); bound=signing_binding(root,rule); provider=SimpleNamespace(deadline=time.monotonic()+60);bind_signer(provider,bound,rule)
            req=dict(kind="HMAC",session="s",run="r",method="GET",url=self.URL,body=None,mime=None,step_id=step["id"],signature_spec=step["provider"],headers=[])
            self.assertEqual(set(provider.local_read_headers(**req)),set(self.NAMES))
            for changed in (dict(method="POST"),dict(url="https://other.example.test/search"),dict(kind="Message-Signature")):
                with self.assertRaises(ValueError):provider.local_read_headers(**dict(req,**changed))
            bad=dict(cfg,key_sha256="0"*64);path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):signing_binding(root,rule)
            bad=dict(cfg,canonicalization=dict(cfg["canonicalization"],components=["timestamp","method","path"]));path.write_text(json.dumps(bad)); bound=signing_binding(root,rule)
            with self.assertRaises(ValueError):hmac_headers(key,bound,"POST",self.URL,b"body",time.time()+30)


if __name__=="__main__":unittest.main()
