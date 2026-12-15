"""Portable golden wire checks for the v2 continuation, no network."""
from hashlib import sha256
import unittest
import zlib

from shahab_mcp_core.read_payload import pack, unpack, mime, compact, records
from shahab_mcp_core.read_wire import decode, encode
from shahab_mcp_core.read_fields import validate_schema, Draft202012Validator


class Vectors(unittest.TestCase):
    def test_deflate(self):
        for kind,bits in (("deflate",15),("raw-deflate",-15)):
            raw=zlib.compress(b"public",wbits=bits)
            self.assertEqual(decode(raw,[kind],64,10),b"public")
            self.assertEqual(zlib.decompress(encode(b"public",[kind]),bits),b"public")
            with self.assertRaises((ValueError,zlib.error)):
                decode(raw,["deflate" if bits<0 else "raw-deflate"],64,10)

    def test_formats(self):
        for kind,doc,wire,bad in [
            ("csv",[["a,b",'x"y']],b'"a,b","x""y"\r\n',b'"unterminated'),
            ("tsv",[["a","b"]],b'a\tb\r\n',b'"unterminated'),
            ("ini",{"s":{"A":"b"}},b'[s]\nA = b\n\n',b'[s]\nA=b\nA=c'),
            ("toml",{"a":1},b'a = 1\n',b'a=1\na=2'),
            ("yaml",{"a":1},b'a: 1\n',b'a: 1\na: 2'),
            ("decimal","-100000000000000000.00001",b"-100000000000000000.00001",b"+01.0"),
            ("hex","A",b"41",b"4 1"),
            ("base64","A",b"QQ==",b"QR=="),
            ("base64url","A",b"QQ==",b"QR=="),
            ("ber","A",b"\x0c\x01A",b"\x0c\x02A"),
            ("der","A",b"\x0c\x01A",b"\x0c\x81\x01A"),
            ("json",[None,False,0,""],b'[null,false,0,""]',b'{"x":{"a":1,"a":2}}'),
        ]:
            with self.subTest(kind=kind):
                self.assertEqual(pack(kind,doc,{}),wire)
                self.assertEqual(unpack(kind,wire,{}),doc)
                with self.assertRaises(Exception):
                    unpack(kind,bad,{})
        for raw in (b'a: &v 1\nb: *v',b'!!python/name:os.system',b'['*49+b']'*49):
            with self.assertRaises(Exception):
                unpack("yaml",raw,{})

    def test_union(self):
        schema={"type":"object","additionalProperties":{"oneOf":[{"type":"null"},{"enum":["ok"]}]}}
        validate_schema(schema,12)
        validator=Draft202012Validator(schema)
        self.assertTrue(validator.is_valid({"a":None,"b":"ok"}))
        self.assertFalse(validator.is_valid({"a":False}))
        with self.assertRaises(ValueError):
            validate_schema({"$ref":"https://invalid.example.test"},12)

    def test_framing(self):
        for frame,wire in [("u16le",b"\x01\x00A"),("u32be",b"\0\0\0\x01A"),("lf",b"A\n")]:
            spec=dict(version=1,frame=frame,mime="application/vnd.example",payload="text")
            opts=dict(manifest=spec,sha256=sha256(compact(spec).encode()).hexdigest())
            self.assertEqual(pack("framed",["A"],opts),wire)
            self.assertEqual(unpack("framed",wire,opts),["A"])
            with self.assertRaises(ValueError):
                unpack("framed",wire[:-1],opts)
            with self.assertRaises(ValueError):
                unpack("framed",wire,opts|dict(sha256="0"*64))

    def test_pull(self):
        for kind,wire in (("ndjson",b'1\n'),("sse",b'data: 1\n\n'),("json-seq",b'\x1e1\n')):
            pulled=[]
            def source():
                for byte in wire*2:
                    pulled.append(byte)
                    yield bytes([byte])
            it=records(kind,source(),len(wire)*2)
            self.assertEqual(next(it),1)
            self.assertEqual(bytes(pulled),wire)
            it.close()
            self.assertEqual(bytes(pulled),wire)
            with self.assertRaises(ValueError):
                list(records(kind,[wire[:-1]],100))

    def test_media(self):
        for suffix,kind in (("json","json"),("xml","xml"),("cbor","cbor")):
            value="application/vnd.catalogue+"+suffix+"; version=2"
            self.assertEqual(mime(dict(format=kind,media=value,options={})),value)
        for value in ("text/plain; charset=utf-8x","text/plain; charset=utf-8; CHARSET=ascii","text/plain\r\nX: y"):
            with self.assertRaises((LookupError,ValueError)):
                mime(dict(format="text",media=value,options=dict(charset="utf-8")))


class Attachments(unittest.TestCase):
    def test_wire(self):
        import httpx
        from test_payload import payload_plan
        from test_read_flow import exercise, search, SourceError
        from shahab_mcp_core.read_fields import encode, DEFAULT
        for kind,body,media in (("absent",b"",None),("empty",b"","application/octet-stream"),
                                ("bytes",b"\x00\xff","application/octet-stream")):
            value="AP8=" if kind=="bytes" else None
            self.assertEqual(encode(dict(schema={},kind="payload",format=kind,template=value,
                                         options={},media=media),{},DEFAULT),(body,media,{}))
        for media in ("application/pdf","application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                      "image/png","application/octet-stream","application/vnd.example.public"):
            data=b"\x00\xffbinary fixture\r\n"
            pin=sha256(data).hexdigest()
            def configure(p):
                decoder=dict(format="opaque",media=media,options=dict(disposition="attachment",sha256=pin))
                rule=payload_plan(p,"json","application/vnd.example+json",{"q":{"$field":"q"}},decoder=decoder)
                rule["steps"][0]["codec"]["document_schema"]=dict(type="object",required=["q"],
                    additionalProperties=False,properties=dict(q=dict(type="string",minLength=1)))
                props={k:dict(type="integer" if k=="size" else "string") for k in ("media","size","sha256","disposition")}
                rule["result"].update(version=1,fields={k:k for k in props},
                    schema=dict(type="object",properties=props,required=list(props),additionalProperties=False))
            for variant in ("ok","tampered","mime","inline"):
                def respond(req):
                    self.assertEqual(req.headers["content-type"],"application/vnd.example+json")
                    self.assertEqual(req.content,'{"q":"سلام"}'.encode())
                    return httpx.Response(200,headers={"Content-Type":"text/plain" if variant=="mime" else media,
                        "Content-Disposition":"inline" if variant=="inline" else 'attachment; filename="untrusted.bin"'},
                        content=data[:-1] if variant=="tampered" else data)
                with self.subTest(media=media,variant=variant),exercise(respond,change=configure) as (a,h,sent):
                    if variant=="ok":
                        result=search(a)
                        self.assertEqual(result.data["items"],[dict(size=len(data),sha256=pin,media=media,disposition="attachment")])
                        self.assertNotIn("untrusted.bin",str(result))
                    else:
                        with self.assertRaises(SourceError):
                            search(a)
                    self.assertEqual(len(sent),1)
                    self.assertEqual(h.used,len(data)-(variant=="tampered"))

    def test_denied_template(self):
        from test_payload import payload_plan
        from test_read_flow import exercise
        def configure(p):
            rule=payload_plan(p,"json","application/json",{"unapproved":True})
            rule["steps"][0]["codec"]["document_schema"]=dict(type="object",additionalProperties=False)
        with self.assertRaises(ValueError),exercise(lambda req:self.fail("unexpected send"),change=configure):
            self.fail("invalid template accepted")


class Related(unittest.TestCase):
    def test_graph(self):
        opts=dict(boundary="RelatedBoundary")
        root=('<e:Envelope xmlns:e="http://schemas.xmlsoap.org/soap/envelope/" '
              'xmlns:x="http://www.w3.org/2004/08/xop/include">'
              '<e:Body><x:Include href="cid:record"/></e:Body></e:Envelope>')
        parts=[dict(format="xml",value=root,media="application/xop+xml",headers={"Content-ID":"<root>"}),
               dict(format="bytes",value="AP8B",media="application/octet-stream",headers={"Content-ID":"<record>"})]
        wire=pack("multipart",parts,opts)
        self.assertEqual(unpack("multipart",wire,opts)[1]["sha256"],sha256(b"\0\xff\1").hexdigest())
        for wrong in (b"cid:wrong",b"https://example.invalid",b"cid:root"):
            with self.assertRaises(ValueError):
                unpack("multipart",wire.replace(b"cid:record",wrong),opts)
        with self.assertRaises(ValueError):
            pack("multipart",parts*2,opts)
        with self.assertRaises(ValueError):
            unpack("multipart",wire.replace(b"<record>",b"<root>"),opts)

    def test_nested(self):
        opts=dict(boundary="OuterBoundary")
        inner=dict(boundary="InnerBoundary")
        nested=[dict(media="text/plain",format="text",value="one"),
                dict(media="text/html",format="html",value="<b>one</b>")]
        wire=pack("multipart",[dict(media="multipart/alternative; boundary=InnerBoundary",
                          format="multipart",options=inner,value=nested)],opts)
        self.assertEqual([x["media"] for x in unpack("multipart",wire,opts)],["text/plain","text/html"])
        with self.assertRaises(ValueError):
            unpack("multipart",wire[:-22],opts)


class Encoding(unittest.TestCase):
    def test_meta(self):
        for kind in ("html","xhtml"):
            value='<meta charset="windows-1256"><p>آب</p>'
            self.assertEqual(unpack(kind,value.encode("cp1256"),{}),value)
            self.assertEqual(unpack(kind,value.encode("utf-16"),{}),value)
            self.assertEqual(unpack(kind,value.encode(),dict(charset="utf-8")),value)
        with self.assertRaises((ValueError,LookupError)):
            unpack("html",b'<meta charset="base64_codec">',{})

    def test_login(self):
        import httpx
        from test_payload import payload_plan
        from test_read_flow import exercise, search, SourceError
        for kind,mime in (("html","text/html"),("xhtml","application/xhtml+xml")):
            def change(p):
                r=payload_plan(p,kind,mime,"<p>آب</p>",decoder=dict(format=kind,media=mime,options={}))
                r["result"]["fields"]={"text":"text"}
            for bad in (False,True):
                def respond(req):
                    self.assertEqual(req.content,"<p>آب</p>".encode())
                    return httpx.Response(200,headers={"content-type":mime},
                        content=b'<form><input type="password"></form>' if bad else req.content)
                with exercise(respond,change=change) as (a,h,sent):
                    if bad:
                        with self.assertRaises(SourceError):
                            search(a)
                    else:
                        self.assertEqual(search(a).data["items"],[dict(text="<p>آب</p>")])

    def test_url(self):
        from shahab_mcp_core.read_flow import endpoint
        from shahab_mcp_core.source import SourceClient
        url=SourceClient.canonical_url("https://مثال.example.test/آب/a%2Fb?x=1&x=2")
        host="xn--mgbh0fb.example.test"
        self.assertEqual(endpoint(url,[host]).hostname,host)
        self.assertTrue(url.endswith("/%D8%A2%D8%A8/a%2Fb?x=1&x=2"))
        for tail in ("#a","%0a","%","%XZ","\\x","\r"):
            with self.assertRaises(ValueError):
                endpoint(url+tail,[host])


class Extension(unittest.TestCase):
    def test_tlv(self):
        for tag,typ,value,wire in [(3,"integer",128,b"\x83\x02\x00\x80"),(7,"utf8","A",b"\x87\x01A")]:
            opts=dict(tag=tag,type=typ)
            self.assertEqual(pack("tlv",value,opts),wire)
            self.assertEqual(unpack("tlv",wire,opts),value)
            for bad in (wire+b"!",wire[:-1],b"\x82"+wire[1:]):
                with self.assertRaises(Exception):
                    unpack("tlv",bad,opts)

    def test_extension(self):
        import httpx
        from test_payload import payload_plan
        from test_read_flow import exercise, search, SourceError
        def schema(key,value):
            return dict(type="object",properties={key:dict(const=value)},required=[key],additionalProperties=False)
        media="application/vnd.synthetic.catalogue"
        cfg=dict(version=2,frame="u16le",mime=media,payload="json",transport="default",max_frames=1,
                 request=schema("read","catalog"),response=schema("public_label","ok"),projection={"public_label":"name"})
        opts=dict(manifest=cfg,sha256=sha256(compact(cfg).encode()).hexdigest())
        def change(p):
            r=payload_plan(p,"framed",media,[dict(read="catalog")],opts,dict(format="framed",media=media,options=opts))
            r["result"]["fields"]=cfg["projection"]
            return r
        for bad in (False,True):
            def answer(req):
                self.assertEqual(req.content,b'\x12\x00{"read":"catalog"}')
                data=b'{"public_label":"no"}' if bad else b'{"public_label":"ok"}'
                return httpx.Response(200,headers={"content-type":media},content=len(data).to_bytes(2,"little")+data)
            with exercise(answer,change=change) as (a,h,sent):
                if bad:
                    with self.assertRaises(SourceError):
                        search(a)
                else:
                    self.assertEqual(search(a).data["items"],[dict(name="ok")])
        for bad in ("write","pin","projection"):
            def invalid(p):
                r=change(p)
                codec=r["steps"][0]["codec"]
                if bad=="write":
                    codec["template"]=[dict(read="write")]
                elif bad=="pin":
                    codec["options"]=dict(opts,sha256="0"*64)
                else:
                    r["result"]["fields"]={"other":"name"}
            with self.assertRaises(ValueError),exercise(answer,change=invalid):
                self.fail()
