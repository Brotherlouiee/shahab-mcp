"""R17 checkpoint 07 developer evidence. Fixed independent wire vectors."""
import base64
import hashlib
import unittest
import httpx
from shahab_mcp_core.read_payload import pack,unpack,mime,boundary_parameter
from shahab_mcp_core.read_fields import charset
from test_wire import exercise,search,SourceError,payload_plan
from test_payload import vectors

class ProtobufDomain(unittest.TestCase):
    def options(self):
        return next(opts for kind,obj,opts in vectors() if kind=="protobuf")
    def test_explicit_unknown_policy(self):
        opts=self.options()
        # Row.name field 1, plus unknown varint field 2 and length-delimited field 3.
        raw=bytes.fromhex("0a014110071a027879")
        self.assertEqual(unpack("protobuf",raw,dict(opts,unknown="skip")),{"name":"A"})
        for policy in ("reject","preserve","invalid"):
            with self.subTest(policy=policy),self.assertRaises(ValueError):
                unpack("protobuf",raw,dict(opts,unknown=policy))
        with self.assertRaises(ValueError):
            unpack("protobuf",raw,opts)
        with self.assertRaises(Exception):
            unpack("protobuf",raw[:-1],dict(opts,unknown="skip"))
    def test_host_exact_protobuf_request(self):
        opts=dict(self.options(),unknown="skip")
        # Exercise the actual request path with exact wire bytes.
        def request_setup(p):
            rule=payload_plan(p,"protobuf","application/x-protobuf",{"name":"A"},opts)
        def respond(req):
            self.assertEqual(req.content,bytes.fromhex("0a0141"))
            return httpx.Response(200,json={"data":{"فهرست":[{"کد":"A"}]}})
        with exercise(respond,change=request_setup) as (app,host,sent):
            search(app)
            self.assertEqual(len(sent),1)
            self.assertEqual(host.reserved,0)

class MimeDomain(unittest.TestCase):
    def test_boundary_grammar_and_literal_body(self):
        for boundary in ("x","a:b?","a b","a'b","x"*70):
            with self.subTest(boundary=boundary):
                opts=dict(boundary=boundary,boundary_mode="rfc2046")
                media="multipart/mixed; boundary="+boundary_parameter(boundary)
                self.assertEqual(mime(dict(format="multipart",media=media,options=opts)),media)
                content="literal "+boundary+" is ordinary data"
                parts=[dict(format="text",media="text/plain",value=content)]
                raw=pack("multipart",parts,opts)
                self.assertTrue(raw.startswith(b"--"+boundary.encode()+b"\r\n"))
                self.assertEqual(unpack("multipart",raw,opts),[dict(media="text/plain",id=None,
                    sha256=hashlib.sha256(content.encode()).hexdigest())])
    def test_invalid_boundary_collision_and_legacy(self):
        for boundary in ("","x"*71,"a ","x;z","x\r\nz","☃"):
            with self.subTest(boundary=boundary),self.assertRaises(ValueError):
                boundary_parameter(boundary)
        opts=dict(boundary="x",boundary_mode="rfc2046")
        for value in ("--x","a\n--x","a\r--x","a\r\n--x--"):
            with self.subTest(value=value),self.assertRaises(ValueError):
                pack("multipart",[dict(format="text",media="text/plain",value=value)],opts)
        with self.assertRaises(ValueError):
            pack("multipart",[dict(format="text",media="text/plain",value="inside BoundaryValue")],
                 dict(boundary="BoundaryValue"))
        with self.assertRaises(ValueError):
            mime(dict(format="multipart",media="multipart/mixed; boundary=x; boundary=y",options=opts))
    def test_form_data_quoted_boundary_exact(self):
        from shahab_mcp_core.read_payload import form_parts
        opts=dict(boundary="a:b",boundary_mode="rfc2046",form_data=True)
        raw=form_parts([dict(name="a:b",format="text",media="text/plain",value="contains a:b")],opts)
        self.assertIn(b'--a:b\r\n',raw)
        self.assertIn(b'contains a:b\r\n--a:b--',raw)
        self.assertEqual(mime(dict(format="multipart",media='multipart/form-data; boundary="a:b"',options=opts)),
                         'multipart/form-data; boundary="a:b"')

class CharsetDomain(unittest.TestCase):
    def test_literal_standard_text_vectors(self):
        for name,raw,text in (("cp866",bytes.fromhex("8fe0a8a2a5e2"),"Привет"),
                              ("cp437",b"caf\x82","café"),("koi8-r",b"\xf0\xd2\xc9\xd7\xc5\xd4","Привет"),
                              ("iso2022_jp",b"\x1b$B$\"\x1b(B","あ")):
            with self.subTest(name=name):
                self.assertEqual(pack("text",text,dict(charset=name)),raw)
                self.assertEqual(unpack("text",raw,dict(charset=name)),text)
        for name in ("rot13","base64_codec","hex_codec","unicode_escape","nonexistent"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                charset(name)
    def test_strict_invalid_sequence(self):
        with self.assertRaises(UnicodeError):
            unpack("text",b"\x1b$B$",dict(charset="iso2022_jp"))

class ASN1Domain(unittest.TestCase):
    def profile(self,kind):
        return dict(schema={"type":kind},depth=8,items=32)
    def test_primitive_golden_vectors(self):
        for kind,obj,hexwire in (("boolean",True,"0101ff"),("integer",258,"02020102"),
                ("octets","AP8=","040200ff"),("bits","101","030205a0"),("oid","1.2.3","06022a03"),
                ("utf8","A","0c0141"),("null",None,"0500")):
            with self.subTest(kind=kind):
                opts=self.profile(kind)
                raw=bytes.fromhex(hexwire)
                self.assertEqual(pack("der",obj,opts),raw)
                self.assertEqual(unpack("der",raw,opts),obj)
                with self.assertRaises(ValueError):
                    unpack("der",raw+b"\0",opts)
    def test_structured_sequence_and_optional(self):
        fields=[dict(name=n,schema=dict(type=t),optional=False) for n,t in
                (("flag","boolean"),("num","integer"),("data","octets"),("mask","bits"),
                 ("oid","oid"),("text","utf8"),("nothing","null"))]
        fields.append(dict(name="extra",schema={"type":"octets"},optional=True))
        opts=dict(schema=dict(type="sequence",fields=fields),depth=8,items=32)
        value=dict(flag=True,num=258,data="AP8=",mask="101",oid="1.2.3",text="A",nothing=None)
        raw=bytes.fromhex("30180101ff02020102040200ff030205a006022a030c01410500")
        self.assertEqual(pack("der",value,opts),raw)
        self.assertEqual(unpack("der",raw,opts),value)
        with self.assertRaises(ValueError):
            pack("der",dict(value,num=True),opts)
        with self.assertRaises(ValueError):
            unpack("der",raw,dict(opts,items=2))
    def test_set_sequence_of_ber_and_tlv(self):
        opts=dict(schema=dict(type="sequence-of",element={"type":"integer"}),depth=4,items=4)
        raw=bytes.fromhex("3006020101020102")
        self.assertEqual(pack("der",[1,2],opts),raw)
        self.assertEqual(unpack("der",raw,opts),[1,2])
        self.assertEqual(unpack("ber",bytes.fromhex("30800201010201020000"),opts),[1,2])
        with self.assertRaises(ValueError):
            unpack("der",bytes.fromhex("30800201010201020000"),opts)
        opts=dict(schema=dict(type="set",fields=[dict(name="flag",schema={"type":"boolean"},optional=False),
                    dict(name="n",schema={"type":"integer"},optional=False)]),depth=4,items=4)
        raw=bytes.fromhex("31060101ff020101")
        self.assertEqual(pack("der",{"flag":True,"n":1},opts),raw)
        self.assertEqual(unpack("der",raw,opts),{"flag":True,"n":1})
        opts=dict(self.profile("boolean"),tag=5)
        self.assertEqual(pack("tlv",True,opts),bytes.fromhex("8501ff"))
        self.assertTrue(unpack("tlv",bytes.fromhex("8501ff"),opts))
        with self.assertRaises(ValueError):
            unpack("tlv",bytes.fromhex("8601ff"),opts)


    def test_host_typed_asn1_response(self):
        opts=dict(schema=dict(type="sequence-of",element=dict(type="sequence",fields=[
            dict(name="name",schema={"type":"utf8"},optional=False),
            dict(name="code",schema={"type":"integer"},optional=False)])),depth=8,items=32)
        decoder=dict(format="der",media="application/asn1",options=opts)
        raw=bytes.fromhex("300830060c0141020101")
        def setup(p):
            payload_plan(p,"json","application/json",{},decoder=decoder)
        with exercise(lambda req:httpx.Response(200,headers={"Content-Type":"application/asn1"},content=raw),
                      change=setup) as (app,host,sent):
            self.assertEqual(search(app).data["items"],[{"name":"A"}])
            self.assertEqual(len(sent),1)


class ProtobufResponse(unittest.TestCase):
    def test_actual_decoder_policy_and_nested_unknown_field(self):
        from google.protobuf import descriptor_pb2 as pb
        files=pb.FileDescriptorSet()
        f=files.file.add(name="envelope.proto",syntax="proto3")
        row=f.message_type.add(name="Row")
        row.field.add(name="name",number=1,type=9,label=1)
        env=f.message_type.add(name="Envelope")
        env.field.add(name="items",number=1,type=11,type_name=".Row",label=3)
        descriptor=files.SerializeToString()
        opts=dict(descriptor=base64.b64encode(descriptor).decode(),sha256=hashlib.sha256(descriptor).hexdigest(),
                  message="Envelope")
        # Envelope.items contains a Row with one known string and unknown
        # varint field. The envelope also contains a separate unknown field.
        raw=bytes.fromhex("0a050a014110071009")
        for policy in ("reject","skip"):
            def setup(p):
                decoder=dict(format="protobuf",media="application/x-protobuf",options=dict(opts,unknown=policy))
                rule=payload_plan(p,"json","application/json",{},decoder=decoder)
                rule["result"]["path"]=["items"]
            with self.subTest(policy=policy),exercise(lambda req:httpx.Response(200,
                    headers={"Content-Type":"application/x-protobuf"},content=raw),change=setup) as (app,host,sent):
                if policy=="skip":
                    self.assertEqual(search(app).data["items"],[{"name":"A"}])
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                self.assertEqual(len(sent),1)
                self.assertEqual(host.reserved,0)
