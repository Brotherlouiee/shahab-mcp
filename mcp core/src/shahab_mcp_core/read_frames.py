"""Finite RPC envelopes over the host-controlled transport, never an SDK-created channel."""
import base64
from email.parser import BytesParser
import struct
from .read_codec import _require as check,strict_loads
from .read_wire import encode,decode

FRAMED={"grpc","grpc-web","grpc-web-text","connect"}
PREFIX=struct.Struct(">BI")


def validate(kind,opts):
    check(set(opts)=={"message","schema","max_messages","max_message","gzip"})
    check(type(opts["max_messages"]) is int and 1<=opts["max_messages"]<=4096
          and type(opts["max_message"]) is int and 1<=opts["max_message"]<=16_777_216
          and type(opts["gzip"]) is bool)
    check(opts["message"]=="protobuf" or kind=="connect" and opts["message"]=="json")


def frame(kind,values,opts):
    from .read_payload import pack
    validate(kind,opts)
    check(type(values) is list and 0<len(values)<=opts["max_messages"])
    parts=[]
    size=0
    for value in values:
        data=pack(opts["message"],value,opts["schema"])
        check(len(data)<=opts["max_message"])
        if opts["gzip"]:
            data=encode(data,["gzip"])
        size+=len(data)+5
        check(size<=16_777_216)
        parts.extend((PREFIX.pack(int(opts["gzip"]),len(data)),data))
    raw=b"".join(parts)
    return base64.b64encode(raw) if kind=="grpc-web-text" else raw


def unframe(kind,raw,opts):
    from .read_payload import unpack
    validate(kind,opts)
    if kind=="grpc-web-text":
        raw=base64.b64decode(raw,validate=True)
    offset=0
    rows=[]
    ended=False
    while offset<len(raw):
        check(not ended and offset+5<=len(raw))
        flag,length=PREFIX.unpack_from(raw,offset)
        offset+=5
        check(length<=opts["max_message"] and length<=len(raw)-offset)
        data=raw[offset:offset+length]
        offset+=length
        if flag==128 and kind in ("grpc-web","grpc-web-text"):
            headers=BytesParser().parsebytes(data)
            check(not headers.defects and headers.get_all("grpc-status")==["0"])
            ended=True
        elif flag in (2,3) and kind=="connect":
            if flag&1:
                check(opts["gzip"])
                data=decode(data,["gzip"],opts["max_message"],100)
            end=strict_loads(data)
            check(isinstance(end,dict) and set(end)<={"metadata","error"})
            if "error" in end:
                # Do not expose server-provided error messages or metadata.
                raise ValueError("connect_stream_error")
            metadata=end.get("metadata",{})
            check(type(metadata) is dict and all(type(k) is str and type(v) is list and
                  all(type(item) is str and "\r" not in item and "\n" not in item for item in v)
                  for k,v in metadata.items()))
            ended=True
        else:
            check(flag==0 or flag==1 and opts["gzip"])
            if flag:
                data=decode(data,["gzip"],opts["max_message"],100)
            check(len(rows)<opts["max_messages"])
            rows.append(unpack(opts["message"],data,opts["schema"]))
    check(ended or kind=="grpc")
    return rows
