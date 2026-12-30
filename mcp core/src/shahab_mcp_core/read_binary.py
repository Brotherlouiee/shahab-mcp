"""Small schema adapters for public records. Schemas never come from the response."""
from pathlib import Path
import re
import tempfile

from .read_codec import _require as check

FORMATS={"flatbuffers","capnp","thrift-binary","thrift-compact","thrift-json"}


def record(kind,opts,*,value=None,raw=None):
    if kind.startswith("thrift-") and "schema" in opts:
        from .read_thrift import message
        return message(kind, opts, value=value, raw=raw)
    if kind in ("flatbuffers","capnp") and "schema" in opts:
        from .read_binary_typed import convert
        return convert(kind,opts,value=value,raw=raw)
    names=opts["fields"]
    check(isinstance(names,list) and 1<=len(names)<=128 and len(set(names))==len(names)
          and all(re.fullmatch(r"[a-z][A-Za-z0-9]{0,62}",n) for n in names))
    if raw is None:
        check(isinstance(value,dict) and set(names)==value.keys()
              and all(type(v) is str for v in value.values()))
    else:
        check(len(raw)>2)
    if kind=="flatbuffers":
        import flatbuffers
        from flatbuffers.table import Table
        from flatbuffers import encode,packer
        if raw is None:
            builder=flatbuffers.Builder(0)
            offsets=[builder.CreateString(value[n]) for n in names]
            builder.StartObject(len(names))
            for i,offset in enumerate(offsets):
                builder.PrependUOffsetTRelativeSlot(i,offset,0)
            builder.Finish(builder.EndObject())
            from .read_resources import owned_bytes
            return owned_bytes(builder.Output())
        table=Table(raw,encode.Get(packer.uoffset,raw,0))
        result={}
        for i,k in enumerate(names):
            offset=table.Offset(4+2*i)
            check(offset and offset+table.Pos<len(raw))
            result[k]=table.String(offset+table.Pos).decode()
        return result
    if kind=="capnp":
        import capnp
        parser=capnp.SchemaParser()
        with tempfile.TemporaryDirectory() as td:
            schema=Path(td)/"record.capnp"
            schema.write_text("@0x9fe0c6a9ce4f9bd1; struct Row { "+
                " ".join(f"{n} @{i} :Text;" for i,n in enumerate(names))+" }",encoding="ascii")
            row=parser.load(str(schema)).Row
            if raw is None:
                return row.new_message(**value).to_bytes()
            with row.from_bytes(raw,traversal_limit_in_words=2**20,nesting_limit=16) as msg:
                return {k:getattr(msg,k) for k in names}
    from thriftpy2.thrift import TPayload,TType
    from thriftpy2.transport import TMemoryBuffer
    from thriftpy2.protocol import TBinaryProtocolFactory,TCompactProtocolFactory,TJSONProtocolFactory
    class Row(TPayload):
        thrift_spec={i+1:(TType.STRING,name,True) for i,name in enumerate(names)}
        default_spec=[(name,None) for name in names]
    buf=TMemoryBuffer(raw or b"")
    protocol={"thrift-binary":TBinaryProtocolFactory,"thrift-compact":TCompactProtocolFactory,
              "thrift-json":TJSONProtocolFactory}[kind]().get_protocol(buf)
    row=Row()
    if raw is None:
        for k in names:
            setattr(row,k,value[k])
        row.write(protocol)
        return buf.getvalue()
    row.read(protocol)
    result={k:getattr(row,k) for k in names}
    check(all(type(v) is str for v in result.values()))
    return result
