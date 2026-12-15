"""Public ticket fixture, no client SDK connection outside SourceClient."""
import base64
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from google.protobuf import descriptor_pb2
import pyarrow as pa
import pyarrow.flight as flight
from test_wire import certificate,w,exercise,search,SourceError
from test_payload import payload_plan,ROW


def settings(name):
    files=descriptor_pb2.FileDescriptorSet()
    spec=files.file.add(name="read.proto",syntax="proto3",package="arrow.flight.protocol")
    message=spec.message_type.add(name=name)
    for field,num in ([("ticket",1)] if name=="Ticket" else [("data_header",2),("app_metadata",3),("data_body",1000)]):
        message.field.add(name=field,number=num,type=12,label=1)
    raw=files.SerializeToString()
    return dict(message="protobuf",schema=dict(descriptor=base64.b64encode(raw).decode(),
        sha256=sha256(raw).hexdigest(),message="arrow.flight.protocol."+name),
        max_message=4096,max_messages=8,gzip=False)


def configure(p):
    r=payload_plan(p,"grpc","application/grpc",[dict(ticket="cHVibGlj")],settings("Ticket"),
                   dict(format="grpc",media="application/grpc",options=settings("FlightData")))
    step=r["steps"][0]
    step.update(url="https://alpha.example.test/arrow.flight.protocol.FlightService/DoGet",
                wire=dict(version="2",request=[],response=[],ratio=10,raw_limit=4096))
    step["codec"]["protocol"]=dict(kind="flight-get",ticket_sha256=sha256(b"public").hexdigest())
    return step


class Flight(unittest.TestCase):
    def test_reference(self):
        seen=[]
        class Reference(flight.FlightServerBase):
            def do_get(self,context,ticket):
                seen.append(ticket.ticket)
                return flight.RecordBatchStream(pa.Table.from_pylist([ROW,ROW]))
        with tempfile.TemporaryDirectory() as td:
            cert,key=certificate(Path(td))
            ref=Reference("grpc+tls://127.0.0.1:0",tls_certificates=[(cert.read_bytes(),key.read_bytes())])
            try:
                with exercise(lambda req:w.perform(req,"127.0.0.1",ref.port,cert),change=configure) as (a,h,sent):
                    self.assertEqual(search(a).data["items"],[ROW,ROW])
                    self.assertEqual((h.requests,seen),(1,[b"public"]))
            finally:
                ref.shutdown()
        for bad in ("path","ticket"):
            def invalid(p):
                step=configure(p)
                if bad=="path":
                    step["url"]=step["url"].replace("DoGet","DoPut")
                else:
                    step["codec"]["template"][0]["ticket"]="YQ=="
            with self.assertRaises(ValueError),exercise(lambda req:self.fail(),change=invalid):
                self.fail()
