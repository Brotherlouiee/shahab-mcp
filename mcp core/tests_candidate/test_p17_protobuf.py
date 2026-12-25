"""P17 Protobuf independent SDK oracle, ordered/unordered descriptors and wire."""
import base64,hashlib,unittest
from google.protobuf import descriptor_pb2 as pb,descriptor_pool,message_factory
FD=pb.FieldDescriptorProto
def field(msg,name,n,typ,*,label=FD.LABEL_OPTIONAL,typename=None,oneof=None,packed=False):
    f=msg.field.add(name=name,number=n,type=typ,label=label)
    if typename:f.type_name=typename
    if oneof is not None:f.oneof_index=oneof
    if packed:f.options.packed=True
    return f

def descriptors():
    dep=pb.FileDescriptorProto(name="p17/common.proto",package="p17",syntax="proto3")
    nested=dep.message_type.add(name="Nested");field(nested,"note",1,FD.TYPE_STRING)
    main=pb.FileDescriptorProto(name="p17/row.proto",package="p17",syntax="proto3",dependency=[dep.name])
    enum=main.enum_type.add(name="Color");enum.value.add(name="UNKNOWN",number=0);enum.value.add(name="BLUE",number=1)
    row=main.message_type.add(name="Row")
    entry=row.nested_type.add(name="LabelsEntry");entry.options.map_entry=True
    field(entry,"key",1,FD.TYPE_STRING);field(entry,"value",2,FD.TYPE_INT32)
    row.oneof_decl.add(name="choice")
    field(row,"values",1,FD.TYPE_SINT32,label=FD.LABEL_REPEATED,packed=True)
    field(row,"labels",2,FD.TYPE_MESSAGE,label=FD.LABEL_REPEATED,typename=".p17.Row.LabelsEntry")
    field(row,"text",3,FD.TYPE_STRING,oneof=0);field(row,"raw",4,FD.TYPE_BYTES,oneof=0)
    field(row,"color",5,FD.TYPE_ENUM,typename=".p17.Color");field(row,"nested",6,FD.TYPE_MESSAGE,typename=".p17.Nested")
    field(row,"payload",7,FD.TYPE_BYTES);field(row,"wide",8,FD.TYPE_INT64);field(row,"score",9,FD.TYPE_DOUBLE)
    field(row,"tags",10,FD.TYPE_STRING,label=FD.LABEL_REPEATED)
    return dep,main

def spec(files,message="p17.Row"):
    raw=pb.FileDescriptorSet(file=files).SerializeToString()
    return dict(descriptor=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest(),message=message)

def independent():
    dep,main=descriptors();pool=descriptor_pool.DescriptorPool();pool.Add(dep);pool.Add(main)
    cls=message_factory.GetMessageClass(pool.FindMessageTypeByName("p17.Row"))
    msg=cls();msg.values.extend([-1,0,9]);msg.labels["z"]=7;msg.labels["a"]=2;msg.raw=b"\x00\xff\x80";msg.color=1;msg.nested.note="nested";msg.payload=b"\x00\xff";msg.wide=9007199254740993;msg.score=1.5;msg.tags.extend(["a","b"])
    assert msg.WhichOneof("choice")=="raw"
    expected=dict(values=[-1,0,9],labels={"z":7,"a":2},raw="AP+A",color="BLUE",nested={"note":"nested"},
                  payload="AP8=",wide="9007199254740993",score=1.5,tags=["a","b"])
    return cls,msg.SerializeToString(deterministic=True),expected

class ProtobufApproval(unittest.TestCase):
    def test_complex_vector_ordered_and_unordered_descriptors(self):
        from shahab_mcp_core.read_payload import pack,pack_bounded,unpack
        dep,main=descriptors();cls,raw,expected=independent()
        for files in ([dep,main],[main,dep]):
            with self.subTest(order=[f.name for f in files]):
                opts=spec(files)
                self.assertEqual(pack("protobuf",expected,opts),raw)
                self.assertEqual(pack_bounded("protobuf",expected,opts,len(raw)),raw)
                self.assertEqual(unpack("protobuf",raw,opts),expected)
                with self.assertRaises(Exception):pack_bounded("protobuf",expected,opts,len(raw)-1)
                with self.assertRaises(Exception):unpack("protobuf",raw+b"\xa0\x06\x01",opts)
                self.assertEqual(unpack("protobuf",raw+b"\xa0\x06\x01",dict(opts,unknown="skip")),expected)
                with self.assertRaises(Exception):unpack("protobuf",raw[:-1],opts)
    def test_required_proto2_and_missing_or_duplicate_descriptor(self):
        from shahab_mcp_core.read_payload import pack,unpack
        dep,main=descriptors()
        # Existing behavior permits an identical repeated file; reject only
        # conflicting definitions and missing dependencies.
        conflict=pb.FileDescriptorProto();conflict.CopyFrom(dep)
        conflict.message_type[0].field[0].number=2
        _,raw,expected=independent()
        self.assertEqual(pack("protobuf",expected,spec([dep,dep,main])),raw)
        for files in ([main],[dep,conflict,main]):
            with self.subTest(files=[f.name for f in files]),self.assertRaises(Exception):pack("protobuf",{},spec(files))
        f=pb.FileDescriptorProto(name="required.proto",package="p",syntax="proto2")
        m=f.message_type.add(name="Required");field(m,"value",1,FD.TYPE_STRING,label=FD.LABEL_REQUIRED)
        opts=spec([f],"p.Required")
        self.assertEqual(pack("protobuf",{"value":"x"},opts),b"\x0a\x01x")
        self.assertEqual(unpack("protobuf",b"\x0a\x01x",opts),{"value":"x"})
        with self.assertRaises(Exception):pack("protobuf",{},opts)
        with self.assertRaises(Exception):unpack("protobuf",b"",opts)
    def test_actual_wire_complex_message_and_host(self):
        from test_wire import server,wire,DATA
        from shahab_mcp_core import read_wire as w
        from test_payload import payload_plan
        from test_read_flow import exercise,search
        dep,main=descriptors();cls,raw,expected=independent();received=[]
        def setup(p):
            rule=payload_plan(p,"protobuf","application/x-protobuf",expected,spec([main,dep]))
            rule["steps"][0]["wire"]=wire("1.0")
        def oracle(body):
            assert body==raw
            assert cls.FromString(body).WhichOneof("choice")=="raw"
            return DATA
        with server("1.0",received,oracle) as (port,ca),exercise(
            lambda req:w.perform(req,"127.0.0.1",port,ca),change=setup) as (app,host,sent):
            self.assertEqual(search(app).status,"ok")
            self.assertEqual(len(received),1);self.assertEqual(host.reserved,0)

if __name__=="__main__":unittest.main()
