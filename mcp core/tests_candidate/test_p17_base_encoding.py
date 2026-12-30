"""P17 RFC 4648: published literal vectors and actual TLS wire/Host witness."""
import unittest
from shahab_mcp_core.read_payload import pack, unpack, pack_bounded

class BaseEncoding(unittest.TestCase):
    def test_rfc4648_vectors_and_legacy(self):
        for kind, gold in (("base16",b"666F6F626172"),("base32",b"MZXW6YTBOI======"),
                           ("base64",b"Zm9vYmFy"),("base64url",b"Zm9vYmFy"),("hex",b"666f6f626172")):
            with self.subTest(kind=kind):
                self.assertEqual(pack(kind,"foobar",{}),gold)
                self.assertEqual(unpack(kind,gold,{}),"foobar")
                self.assertEqual(pack_bounded(kind,"foobar",{},len(gold)),gold)
                with self.assertRaises(Exception):pack_bounded(kind,"foobar",{},len(gold)-1)
    def test_binary_and_explicit_padding(self):
        # Independent literal 00 FF 80 0A; JSON binary representation is canonical Base64.
        for kind, padded, unpadded in (("base16",b"00FF800A",b"00FF800A"),
              ("base32",b"AD7YACQ=",b"AD7YACQ"),("base64",b"AP+ACg==",b"AP+ACg"),
              ("base64url",b"AP-ACg==",b"AP-ACg")):
            for padding,gold in (("required",padded),("omit",unpadded)):
                with self.subTest(kind=kind,padding=padding):
                    opts={"binary":True,"padding":padding}
                    self.assertEqual(pack(kind,"AP+ACg==",opts),gold)
                    self.assertEqual(pack_bounded(kind,"AP+ACg==",opts,len(gold)),gold)
                    self.assertEqual(unpack(kind,gold,opts),"AP+ACg==")
                    with self.assertRaises(Exception):pack_bounded(kind,"AP+ACg==",opts,len(gold)-1)
                    with self.assertRaises(Exception):unpack(kind,gold+b"!",opts)
                    with self.assertRaises(Exception):pack(kind,"AP+ACg",opts)
    def test_noncanonical_rejected(self):
        for kind,raw,opts in (("base32",b"MZ======",{}),("base32",b"MY",{}),
              ("base32",b"MY======",{"padding":"omit"}),("base64",b"Zh==",{}),
              ("base64url",b"AP+ACg==",{"binary":True}),
              ("base16",b"0G",{}),("base64",b"Zg== ",{})):
            with self.subTest(kind=kind,raw=raw),self.assertRaises(Exception):
                unpack(kind,raw,opts)
    def test_binary_decoder_does_not_expose_observed_secret(self):
        import base64,httpx
        from r01_fixture import configure
        from shahab_mcp_core.read_fields import DEFAULT
        from test_read_flow import exercise,search,SourceError
        secret="test-observed-secret"
        def setup(p):
            rule=configure(p,"json","consecutive")
            p["version"]=4
            rule["resources"]=DEFAULT.copy()
            rule["steps"][-1]["accept"]="text/plain"
            rule["result"]=dict(path=[],fields={"text":"value"},empty=True,
                                decoder=dict(format="base32",media="text/plain",options={"binary":True}))
        def respond(req):
            if req.url.path=="/prepare":return httpx.Response(200,json={"key":secret})
            return httpx.Response(200,headers={"Content-Type":"text/plain"},
                                  content=base64.b32encode(secret.encode()))
        with exercise(respond,change=setup) as (app,host,sent):
            with self.assertRaises(SourceError):search(app)
            self.assertEqual(len(sent),2)
            self.assertEqual(host.reserved,0)

    def test_actual_tls_peer_host_and_exact_bytes(self):
        from test_wire import server,wire
        from shahab_mcp_core import read_wire as w
        from test_payload import payload_plan
        from test_read_flow import exercise,search
        received=[]
        def setup(policy):
            rule=payload_plan(policy,"base32","text/plain","AP+ACg==",{"binary":True,"padding":"omit"})
            rule["steps"][0]["wire"]=wire("1.0")
        with server("1.0",received) as (port,ca),exercise(
            lambda req:w.perform(req,"127.0.0.1",port,ca),change=setup) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"ok")
            self.assertEqual(received,[("1.0",b"AD7YACQ")])
            self.assertEqual(host.requests,1)
            self.assertEqual(host.reserved,0)

if __name__=="__main__":unittest.main()
