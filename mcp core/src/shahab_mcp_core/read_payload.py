"""Contract-selected representation codecs. Optional dependencies load only on use."""
import base64
import configparser
import csv
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
import hashlib
import io
import json
import re
import struct
import tomllib

from .read_codec import _require as check, strict_loads, safe_xml
from . import read_extensions
from .read_fields import charset
from .read_frames import FRAMED,frame,unframe
from . import read_binary, read_legacy

TOKEN = r"[A-Za-z0-9!#$&^_.+-]+"
TEXT = {"sparql-form","text","html","xhtml","graphql","sql","sparql"}
FORMATS = read_binary.FORMATS | set(read_legacy.MEDIA) | FRAMED | TEXT | set(read_extensions.DOCUMENT_MEDIA) | set("rdf empty absent opaque bytes key-value json decimal json-seq ndjson sse csv tsv toml ini yaml "
                     "xml multipart cbor cbor-seq msgpack bson protobuf der ber tlv avro arrow fixed "
                     "framed base16 base32 base64 base64url hex".split())


_BASE_ENCODINGS = {"base16", "base32", "base64", "base64url", "hex"}


def _base_options(kind, opts):
    binary=opts.get("binary",False)
    padding=opts.get("padding","required")
    check(type(binary) is bool and padding in ("required","omit"))
    return binary,padding


def _base_wire(kind,data,padding):
    encoded={"base16":base64.b16encode,"base32":base64.b32encode,
             "base64":base64.b64encode,"base64url":base64.urlsafe_b64encode,
             "hex":lambda b:b.hex().encode()}[kind](data)
    return encoded.rstrip(b"=") if padding=="omit" else encoded


def _base_input(value,binary,enc,maximum=None):
    if not binary:
        from .read_resources import encoded_text
        return value.encode(enc) if maximum is None else encoded_text((value,),enc,maximum)
    # Match the existing JSON binary-value convention; never decode an
    # unbounded input just to discover that the approved byte budget is exceeded.
    check(type(value) is str and value.isascii())
    if maximum is not None:
        check(len(value)<=4*((maximum+2)//3))
    data=base64.b64decode(value,validate=True)
    check((maximum is None or len(data)<=maximum) and base64.b64encode(data).decode("ascii")==value)
    return data


def _base_encode(kind,value,opts,limit=None):
    binary,padding=_base_options(kind,opts)
    enc=charset(opts.get("charset","utf-8"))
    maximum=None
    if limit is not None:
        if kind in ("base16","hex"):
            maximum=limit//2
        elif kind=="base32":
            maximum=(limit//8)*5 if padding=="required" else limit*5//8
        else:
            maximum=(limit//4)*3 if padding=="required" else limit*3//4
    data=_base_input(value,binary,enc,maximum)
    result=_base_wire(kind,data,padding)
    check(limit is None or len(result)<=limit)
    return result


def _base_decode(kind,raw,opts):
    binary,padding=_base_options(kind,opts)
    padded=raw
    if padding=="omit" and kind not in ("base16","hex"):
        check(b"=" not in raw)
        width=8 if kind=="base32" else 4
        padded=raw+b"="*((-len(raw))%width)
    if kind=="base16":
        data=base64.b16decode(padded)
    elif kind=="hex":
        data=bytes.fromhex(raw.decode("ascii"))
    elif kind=="base32":
        data=base64.b32decode(padded)
    else:
        data=base64.b64decode(padded,altchars=b"-_" if kind=="base64url" else None,validate=True)
    # Reject alternate alphabets, non-zero pad bits, extra padding and
    # noncanonical spellings. Legacy lowercase hex remains unchanged.
    check(_base_wire(kind,data,padding)==raw)
    if binary:return base64.b64encode(data).decode("ascii")
    enc=charset(opts.get("charset","utf-8"))
    decoded=data.decode(enc)
    check(decoded.encode(enc)==data)
    return decoded


def _arrow_contract(opts):
    """Use only the existing Arrow IPC SDK and a pinned, data-only schema."""
    import pyarrow as pa
    form=opts.get("ipc","stream")
    batch_rows=opts.get("batch_rows")
    check(form in ("stream","file") and (batch_rows is None or type(batch_rows) is int and batch_rows>0))
    check(("schema" in opts)==("schema_sha256" in opts))
    if "schema" not in opts:
        check(form=="stream")
        return form,None,batch_rows
    raw=base64.b64decode(opts["schema"],validate=True)
    check(base64.b64encode(raw).decode("ascii")==opts["schema"] and
          hashlib.sha256(raw).hexdigest()==opts["schema_sha256"])
    with pa.BufferReader(raw) as source:
        schema=pa.ipc.read_schema(source)
        check(source.tell()==len(raw))
    def fields(items):
        check(len({f.name for f in items})==len(items))
        for field in items:
            dtype=field.type
            # No executable extension is introduced by an IPC schema.
            check(not isinstance(dtype,pa.ExtensionType))
            if pa.types.is_struct(dtype):
                fields(list(dtype))
    fields(list(schema))
    return form,schema,batch_rows


def _arrow_write(value,opts,limit=None):
    import pyarrow as pa
    form,schema,batch_rows=_arrow_contract(opts)
    if schema is not None:
        check(type(value) is list and all(type(row) is dict and row.keys()==set(schema.names) for row in value))
    table=pa.Table.from_pylist(value,schema=schema)
    table.validate(full=True)
    if schema is not None:
        check(all(field.nullable or column.null_count==0 for field,column in zip(schema,table.columns)))
    writer_factory=pa.ipc.new_file if form=="file" else pa.ipc.new_stream
    if limit is None:
        sink=pa.BufferOutputStream()
        with writer_factory(sink,table.schema) as writer:
            writer.write_table(table,max_chunksize=batch_rows)
        return sink.getvalue().to_pybytes()
    # Existing managed sink enforces the authorized wire/representation
    # budget as each native IPC chunk is written, not after buffering output.
    from .read_resources import BoundedBytes
    sink=BoundedBytes(limit)
    class Sink(io.RawIOBase):
        def writable(self):return True
        def tell(self):return len(sink)
        def write(self,chunk):return sink.write(chunk)
    try:
        with pa.PythonFile(Sink(),mode="w") as output:
            with writer_factory(output,table.schema) as writer:
                writer.write_table(table,max_chunksize=batch_rows)
        return sink.finish()
    finally:sink.close()


def _arrow_read(raw,opts):
    import pyarrow as pa
    form,schema,_=_arrow_contract(opts)
    with pa.BufferReader(raw) as source:
        reader=(pa.ipc.open_file if form=="file" else pa.ipc.open_stream)(source)
        if schema is not None:check(reader.schema.equals(schema,check_metadata=True))
        table=reader.read_all()
        if schema is not None:
            table.validate(full=True)
            check(all(field.nullable or column.null_count==0 for field,column in zip(schema,table.columns)))
            if form=="stream":check(source.tell()==len(raw))
        return table.to_pylist()


def mime_boundary(value):
    """RFC 2046 bchars, including quoted punctuation and interior spaces."""
    check(type(value) is str and re.fullmatch(r"[0-9A-Za-z'()+_,./:=? -]{0,69}[0-9A-Za-z'()+_,./:=?-]",value))
    return value


def boundary_parameter(boundary):
    boundary=mime_boundary(boundary)
    # Quoting is required if the MIME token grammar is not satisfied.
    return boundary if re.fullmatch(TOKEN,boundary) else '"'+boundary+'"'


def no_boundary_collision(payload,boundary):
    # A boundary is a delimiter at the beginning of a MIME line, not an
    # arbitrary occurrence in content. Reject the entire delimiter prefix
    # at line start, including ambiguous suffixes.
    marker=b"--"+mime_boundary(boundary).encode("ascii")
    check(not payload.startswith(marker) and b"\n"+marker not in payload and b"\r"+marker not in payload)


def boundary_collision_policy(payload,opts):
    check(opts.get("boundary_mode","legacy") in ("legacy","rfc2046"))
    if opts.get("boundary_mode")=="rfc2046":
        no_boundary_collision(payload,opts["boundary"])
    else:
        check(opts["boundary"].encode() not in payload)


def media(value):
    check(type(value) is str and re.fullmatch(TOKEN+"/"+TOKEN+
          r"(?:; *"+TOKEN+r"=(?:"+TOKEN+r'|"[0-9A-Za-z\x27:/._+(),=? -]+"))*',value))
    parts=value.split(";")
    names=[item.partition("=")[0].strip().lower() for item in parts[1:]]
    check(len(names)==len(set(names)))
    return parts[0].lower()


def template(node, fields):
    if isinstance(node,dict):
        if node.keys()=={"$field"}:
            return fields[node["$field"]]
        return {k:template(v,fields) for k,v in node.items()}
    if isinstance(node,list):
        return [template(v,fields) for v in node]
    return node


def compact(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def manifest(options):
    cfg = options["manifest"]
    check(hashlib.sha256(compact(cfg).encode()).hexdigest()==options["sha256"]
          and type(cfg["version"]) is int and cfg["version"] in (1,2)
          and cfg["frame"] in ("u32be","u16le","lf") and cfg["payload"] in ("json","text"))
    media(cfg["mime"])
    fields={"version","mime","frame","payload"}
    if cfg["version"]==2:
        from .read_fields import validate_schema
        fields.update(("request","response","transport","projection","max_frames"))
        check(cfg["transport"] in ("default","1.1","2","3") and cfg["payload"]=="json"
              and type(cfg["max_frames"]) is int and 0<cfg["max_frames"]<=4096)
        for key in ("request","response"):
            check(cfg[key]["type"]=="object" and cfg[key]["additionalProperties"] is False)
            validate_schema(cfg[key],12)
        check(isinstance(cfg["projection"],dict) and set(cfg["projection"])<=set(cfg["response"]["properties"]))
    check(set(cfg)==fields)
    return cfg


def frame_rows(cfg,rows,direction):
    if cfg["version"]==2:
        from .read_fields import schema_validator
        check(type(rows) is list and 0<len(rows)<=cfg["max_frames"])
        validator=schema_validator(cfg[direction])
        check(all(validator.is_valid(row) for row in rows))
    return rows


def tlv(value,opts,decode=False):
    """Pinned context-specific primitive TLV, via pyasn1 DER."""
    from pyasn1.codec.der import decoder,encoder
    from pyasn1.type import char,univ,tag
    check(set(opts)=={"tag","type"} and type(opts["tag"]) is int and 0<=opts["tag"]<=65535)
    typ={"integer":univ.Integer,"utf8":char.UTF8String}[opts["type"]]
    spec=typ().subtype(implicitTag=tag.Tag(tag.tagClassContext,tag.tagFormatSimple,opts["tag"]))
    if decode:
        obj,rest=decoder.decode(value,asn1Spec=spec)
        check(not rest and encoder.encode(obj)==value)
        value=int(obj) if typ is univ.Integer else str(obj)
    check(type(value) is str if typ is char.UTF8String else type(value) is int and -(2**63)<=value<2**63)
    return value if decode else encoder.encode(spec.clone(value))


def mime(spec):
    kind=spec["format"]
    check(kind in FORMATS)
    value=spec["media"]
    opts=spec["options"]
    if kind=="absent":
        check(value is None)
        return None
    typ=media(value)
    handler=None
    if "extension_manifest" in opts or "extension_id" in opts or "media_type" in opts:
        check(opts.get("media_type")==typ)
        handler=read_extensions.resolve(opts.get("extension_manifest"), opts.get("extension_id"), typ)
        check(handler.format_name==kind)
    if kind in read_extensions.DOCUMENT_MEDIA:
        read_extensions.validate_document_options(kind,opts)
        check(value in read_extensions.document_media_types(kind))
        check(handler is not None and handler.capabilities==frozenset({"decode"}))
    if kind in _BASE_ENCODINGS:
        _base_options(kind,opts)
    if kind=="arrow" and ("ipc" in opts or "schema" in opts or "schema_sha256" in opts or "batch_rows" in opts):
        form,schema,_=_arrow_contract(opts)
        # Some actual Arrow exporters advertise generic binary MIME. Admit
        # only an explicitly selected IPC variant and authenticated schema;
        # the strict decoder must still verify the complete IPC and schema.
        check(typ=="application/vnd.apache.arrow."+form or
              (typ=="application/octet-stream" and "ipc" in opts and schema is not None))
    if kind=="sse":
        sse_options(opts)
    if kind in ("der","ber","tlv") and "schema" in opts:
        from .read_asn1 import validate
        validate(kind,opts)
    if kind in ("bytes","opaque"):
        allowed={"sha256","disposition"}
        if "extension_manifest" in opts:
            allowed.update({"extension_manifest","extension_id","media_type"})
        check(set(opts)<=allowed)
        if "sha256" in opts:
            check(re.fullmatch("[a-f0-9]{64}",opts["sha256"]))
        if "disposition" in opts:
            check(opts["disposition"] in ("attachment","inline"))
    if kind=="framed":
        check(value==manifest(opts)["mime"])
    if kind=="multipart":
        boundary=opts["boundary"]
        if "stream_mode" in opts:
            check(opts["stream_mode"]=="json-parts-v2" and opts.get("incremental")
                  and not ("http_ids" in opts or "part_id" in opts or opts.get("form_data"))
                  and type(opts.get("part_bytes")) is int and 0<opts["part_bytes"]<=20_000_000)
        check(opts.get("boundary_mode","legacy") in ("legacy","rfc2046"))
        check((typ=="multipart/form-data")==bool(opts.get("form_data")))
        from email.message import Message
        mime_boundary(boundary)
        declared=Message()
        declared["Content-Type"]=value
        check(typ.startswith("multipart/") and
              declared.get_params()==[(typ,""),("boundary",boundary)])
    if "charset" in opts:
        charset(opts["charset"])
        from email.message import Message
        declared=Message()
        declared["Content-Type"]=value
        check(charset(declared.get_param("charset",""))==charset(opts["charset"]))
    return value


def fixed_format(options):
    fmt=options["struct"]
    check(re.fullmatch(r"[<>!](?:[bBhHiIlLqQfd]|[1-9][0-9]{0,3}s){1,64}",fmt))
    return struct.Struct(fmt)


def protobuf(opts):
    from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
    check(opts.get("unknown","reject") in ("reject","skip"))
    raw=base64.b64decode(opts["descriptor"],validate=True)
    check(hashlib.sha256(raw).hexdigest()==opts["sha256"])
    pool=descriptor_pool.DescriptorPool()
    # Resolve imports strictly within the approved FileDescriptorSet, even
    # when valid descriptors are not serialized in dependency order.
    from graphlib import TopologicalSorter
    files={}
    for f in descriptor_pb2.FileDescriptorSet.FromString(raw).file:
        check(bool(f.name))
        if f.name in files:
            check(files[f.name]==f)
        else:
            files[f.name]=f
    sorter=TopologicalSorter()
    for name,f in files.items():
        check(set(f.dependency)<=files.keys())
        sorter.add(name,*f.dependency)
    for name in sorter.static_order():
        pool.Add(files[name])
    return message_factory.GetMessageClass(pool.FindMessageTypeByName(opts["message"]))


def xml(raw,opts, *, as_text=False):
    from lxml import etree as et
    parser=et.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,recover=False)
    root=et.fromstring(raw,parser)
    check(not root.getroottree().docinfo.doctype and not any(
        el.tag in ("{http://www.w3.org/2001/XInclude}include","{http://www.w3.org/2001/XInclude}fallback")
        for el in root.iter()))
    if "xsd" in opts:
        schema=et.fromstring(opts["xsd"].encode(),parser)
        check(not schema.getroottree().docinfo.doctype and not any(
            el.get("schemaLocation") is not None or el.tag.rsplit("}",1)[-1] in ("include","import","redefine","override")
            for el in schema.iter() if isinstance(el.tag,str)))
        check(et.XMLSchema(schema).validate(root))
    if opts.get("canonical"):
        data = et.tostring(root, method="c14n")
        return data.decode("utf-8") if as_text else data
    if as_text:
        declared = root.getroottree().docinfo.encoding
        return text_value("text", raw, {"charset":opts.get("charset", declared)})
    return raw


def multipart(value,opts,limit=None):
    items=[]
    root=EmailMessage(policy=policy.SMTP)
    root.set_type("multipart/mixed")
    root.set_boundary(mime_boundary(opts["boundary"]))
    if limit is not None:
        from .read_resources import BoundedBytes
        sink=BoundedBytes(limit)
        marker=b"--"+opts["boundary"].encode("ascii")
    for spec in value:
        part=EmailMessage(policy=policy.SMTP)
        media(spec["media"])
        part["Content-Type"]=spec["media"]
        for key,val in spec.get("headers",{}).items():
            check(key.lower() in ("content-id","content-language","content-location") and val.isprintable())
            part[key]=val
        if "disposition" in spec:
            check(spec["disposition"] in ("form-data","attachment","inline"))
            args={k:spec[k] for k in ("name","filename") if k in spec}
            check(all(v.isprintable() for v in args.values()))
            part.add_header("Content-Disposition",spec["disposition"],**args)
        if limit is None:
            payload=pack(spec["format"],spec["value"],spec.get("options",{}))
        else:
            sink.extend(marker+b"\r\n")
            payload=pack_bounded(spec["format"],spec["value"],spec.get("options",{}),sink.remaining)
        boundary_collision_policy(payload,opts)
        if spec["format"] in ("bytes","opaque"):
            from email.encoders import encode_base64
            if limit is not None:
                check(4*((len(payload)+2)//3)<=sink.remaining)
            part.set_payload(payload)
            encode_base64(part)
        else:
            part.set_payload(payload)
        items.append((part.get_content_type(),part.get("Content-ID"),payload))
        if limit is None:
            root.attach(part)
        else:
            from email.generator import BytesGenerator
            BytesGenerator(sink, mangle_from_=False, policy=policy.SMTP).flatten(part)
            sink.extend(b"\r\n")
    verify_xop(items)
    if limit is not None:
        # An empty MIME message has special legacy email-generator framing.
        if not items:
            raw=root.as_bytes().split(b"\r\n\r\n",1)[1]
            sink.extend(raw)
        else:
            sink.extend(marker+b"--\r\n")
        return sink.finish()
    return root.as_bytes().split(b"\r\n\r\n",1)[1]


def decimal_text(text):
    check(isinstance(text,str) and len(text)<=4096 and
          re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:[.][0-9]+)?(?:[eE][+-]?[0-9]+)?",text))
    from decimal import Decimal
    number=Decimal(text)
    check(number.is_finite())
    return number


def _pairs_text(value, opts, *, encode):
    """Explicit line dialect with an approved one-character escape table."""
    escapes = opts["escapes"]
    check(type(escapes) is dict and escapes.get("\\") == "\\"
          and all(type(k) is str and len(k) == 1 and k not in "\r\n"
                  and type(v) is str and len(v) == 1 for k,v in escapes.items())
          and len(set(escapes.values())) == len(escapes))
    if encode:
        reverse = {v:k for k,v in escapes.items()}
        check(type(value) is list)
        result = []
        for row in value:
            check(set(row) == {"key","value"} and isinstance(row["value"], str))
            key = row["key"]
            check(isinstance(key, str) and key and not set(key).intersection("=\r\n\\"))
            text = "".join("\\"+reverse[c] if c in reverse else c for c in row["value"])
            check("\n" not in text and "\r" not in text)
            result.append(key+"="+text+"\n")
        return "".join(result)
    lines = value.split("\n")
    if not lines[-1]:
        lines.pop()
    rows = []
    for line in lines:
        key, sep, text = line.removesuffix("\r").partition("=")
        check(key and sep and "\\" not in key and "\r" not in line.removesuffix("\r"))
        chars = iter(text)
        decoded = []
        for ch in chars:
            if ch == "\\":
                code = next(chars, None)
                check(code in escapes)
                ch = escapes[code]
            decoded.append(ch)
        rows.append({"key":key, "value":"".join(decoded)})
    return rows


def _bounded_msgpack(value,limit):
    """Use native scalar/header encoding but avoid constructing full maps,
    arrays, string or binary payload buffers. Preserve packb default wire format.
    """
    import msgpack
    from .read_resources import BoundedBytes
    sink=BoundedBytes(limit)
    packer=msgpack.Packer(use_bin_type=True)
    active=set()

    def string_header(n):
        if n<32:
            return bytes((0xa0+n,))
        if n<=255:
            return struct.pack(">BB",0xd9,n)
        if n<=65535:
            return struct.pack(">BH",0xda,n)
        return struct.pack(">BI",0xdb,n)

    def binary_header(n):
        if n<=255:
            return struct.pack(">BB",0xc4,n)
        if n<=65535:
            return struct.pack(">BH",0xc5,n)
        return struct.pack(">BI",0xc6,n)

    def visit(node):
        if isinstance(node,str):
            # Byte length is exact, not estimated by the number of characters.
            n=0
            for i in range(0,len(node),256):
                n+=len(node[i:i+256].encode("utf-8"))
                check(n<=sink.remaining)
            header=string_header(n)
            check(len(header)+n<=sink.remaining)
            sink.extend(header)
            for i in range(0,len(node),256):
                sink.extend(node[i:i+256].encode("utf-8"))
        elif isinstance(node,(bytes,bytearray)):
            header=binary_header(len(node))
            check(len(header)+len(node)<=sink.remaining)
            sink.extend(header)
            sink.extend(node)
        elif isinstance(node,msgpack.ExtType):
            # ExtType is a namedtuple, but native MessagePack encodes it as an extension.
            sink.extend(packer.pack(node))
        elif isinstance(node,(list,tuple,dict)):
            marker=id(node)
            check(marker not in active)
            active.add(marker)
            try:
                mapping=isinstance(node,dict)
                sink.extend(packer.pack_map_header(len(node)) if mapping else packer.pack_array_header(len(node)))
                for item in node.items() if mapping else node:
                    if mapping:
                        visit(item[0]);visit(item[1])
                    else:
                        visit(item)
            finally:
                active.remove(marker)
        else:
            sink.extend(packer.pack(node))
    visit(value)
    return sink.finish()


def pack_bounded(kind,value,opts,limit):
    """Apply the existing request bound during supported encoding paths.

    Native codecs without a bounded writer keep their previous semantics and
    post-encoding check; they are not represented as allocation-safe.
    """
    from .read_resources import BoundedBytes, encoded_text, json_parts, encoded_chunks
    check(type(limit) is int and limit>=0)
    if kind in read_legacy.MEDIA or kind in read_binary.FORMATS:
        raw=pack(kind,value,opts)
        check(len(raw)<=limit)
        return raw
    enc=charset(opts.get("charset","utf-8"))
    if kind=="json" and not opts.get("exact_decimal"):
        return encoded_text(json_parts(value),enc,limit)
    if kind in TEXT and kind!="sparql-form":
        return encoded_text((value,),enc,limit)
    if kind=="xml" and not opts.get("canonical"):
        return xml(encoded_text((value,),enc,limit),opts)
    if kind=="rdf":
        raw=encoded_text((value,),"utf-8",limit)
        rdf(raw,opts)
        return raw
    if kind=="sparql-form":
        from .read_fields import ordered
        return ordered({"pairs":[{"name":"query","value":value}],"charset":"utf-8"},{},{"fields":1,"request":limit})
    if kind in ("bytes","opaque") and isinstance(value,(str,bytes,bytearray)):
        n=len(value)
        pad="=" if isinstance(value,str) else 61
        while n and value[n-1]==pad:
            n-=1
        check(n*6//8<=limit)
    if kind in _BASE_ENCODINGS:
        return _base_encode(kind,value,opts,limit)
    if kind in ("ndjson","json-seq","sse"):
        prefix={"ndjson":"","json-seq":"\x1e","sse":"data: "}[kind]
        def parts():
            for row in value:
                yield prefix
                yield from json_parts(row)
                yield "\n\n" if kind=="sse" else "\n"
        return encoded_text(parts(),"utf-8",limit)
    if kind=="fixed":
        fmt=fixed_format(opts)
        if isinstance(value,(list,tuple)):
            check(len(value)*fmt.size<=limit)
        sink=BoundedBytes(limit)
        for row in value:
            check(fmt.size<=sink.remaining)
            sink.extend(fmt.pack(*row))
        return sink.finish()
    if kind=="framed":
        cfg=manifest(opts)
        sink=BoundedBytes(limit)
        for row in frame_rows(cfg,value,"request"):
            prefix_size={"lf":1,"u32be":4,"u16le":2}[cfg["frame"]]
            check(prefix_size<=sink.remaining)
            raw=pack_bounded(cfg["payload"],row,{},sink.remaining-prefix_size)
            if cfg["frame"]=="lf":
                check(b"\n" not in raw)
                sink.extend(raw)
                sink.extend(b"\n")
            else:
                sink.extend(struct.pack(">I" if cfg["frame"]=="u32be" else "<H",len(raw)))
                sink.extend(raw)
        return sink.finish()
    if kind=="msgpack":
        return _bounded_msgpack(value,limit)
    if kind=="protobuf":
        from google.protobuf.json_format import ParseDict
        msg=ParseDict(value,protobuf(opts)())
        # ByteSize is an exact native wire-length preflight; the native message
        # object itself is not accounted as process memory by this check.
        check(msg.ByteSize()<=limit)
        return msg.SerializeToString(deterministic=True)
    if kind=="avro":
        import fastavro
        sink=BoundedBytes(limit)
        fastavro.schemaless_writer(sink,opts["schema"],value,strict=True)
        return sink.finish()
    if kind in ("cbor","cbor-seq"):
        import cbor2
        check(kind!="cbor-seq" or isinstance(value,list))
        sink=BoundedBytes(limit)
        encoder=cbor2.CBOREncoder(sink,canonical=True)
        for row in value if kind=="cbor-seq" else (value,):
            encoder.encode(row)
        return sink.finish()
    if kind=="multipart":
        return form_parts(value,opts,limit) if opts.get("form_data") else multipart(value,opts,limit)
    if kind=="arrow":
        return _arrow_write(value,opts,limit)
    raw=pack(kind,value,opts)
    check(len(raw)<=limit)
    return raw


def pack(kind,value,opts):
    extended=read_extensions.dispatch("encode",kind,value,opts)
    if read_extensions.is_selected(extended):
        return extended
    if kind in read_legacy.MEDIA:
        return read_legacy.encode(kind, value, opts)
    if kind in read_binary.FORMATS:
        return read_binary.record(kind,opts,value=value)
    enc=charset(opts.get("charset","utf-8"))
    if kind in FRAMED:
        return frame(kind,value,opts)
    if kind in ("empty","absent"):
        check(value is None)
        return b""
    if kind in ("bytes","opaque"):
        return base64.b64decode(value,validate=True)
    if kind=="sparql-form":
        from urllib.parse import urlencode
        return urlencode({"query":value}).encode("ascii")
    if kind in TEXT:
        return value.encode(enc)
    if kind=="key-value":
        return _pairs_text(value, opts, encode=True).encode(enc)
    if kind=="json":
        if opts.get("exact_decimal"):
            import simplejson
            from decimal import Decimal
            def finite(node):
                if isinstance(node, Decimal):
                    check(node.is_finite())
                if isinstance(node, (list,tuple,dict)):
                    for child in node.values() if isinstance(node,dict) else node:
                        finite(child)
            finite(value)
            return simplejson.dumps(value, use_decimal=True, ensure_ascii=False,
                                    allow_nan=False, separators=(",",":")).encode(enc)
        return compact(value).encode(enc)
    if kind=="decimal":
        import simplejson
        return simplejson.dumps(decimal_text(value),use_decimal=True,allow_nan=False).encode()
    if kind=="xml":
        return xml(value.encode(enc),opts)
    if kind=="multipart":
        if opts.get("form_data"):
            return form_parts(value,opts)
        return multipart(value,opts)
    if kind=="rdf":
        raw=value.encode("utf8")
        rdf(raw,opts)
        return raw
    if kind in ("csv","tsv","ini"):
        out=io.StringIO(newline="")
        if kind=="ini":
            config=configparser.ConfigParser(interpolation=None)
            config.optionxform=str
            config.read_dict(value)
            config.write(out)
        else:
            csv.writer(out,delimiter=opts.get("delimiter","," if kind=="csv" else "\t")).writerows(value)
        return out.getvalue().encode(enc)
    if kind=="toml":
        import tomli_w
        return tomli_w.dumps(value).encode()
    if kind=="yaml":
        import yaml
        return yaml.safe_dump(value,allow_unicode=True).encode(enc)
    if kind in ("ndjson","json-seq","sse"):
        prefix={"ndjson":"","json-seq":"\x1e","sse":"data: "}[kind]
        return "".join(prefix+compact(x)+("\n\n" if kind=="sse" else "\n") for x in value).encode()
    if kind=="framed":
        cfg=manifest(opts)
        parts=[]
        for row in frame_rows(cfg,value,"request"):
            raw=pack(cfg["payload"],row,{})
            if cfg["frame"]=="lf":
                check(b"\n" not in raw)
                parts.append(raw+b"\n")
            else:
                parts.append(struct.pack(">I" if cfg["frame"]=="u32be" else "<H",len(raw))+raw)
        return b"".join(parts)
    if kind=="fixed":
        fmt=fixed_format(opts)
        return b"".join(fmt.pack(*v) for v in value)
    if kind in _BASE_ENCODINGS:
        return _base_encode(kind,value,opts)
    if kind in ("cbor","cbor-seq"):
        import cbor2
        check(kind != "cbor-seq" or isinstance(value, list))
        return b"".join(cbor2.dumps(x,canonical=True) for x in (value if kind=="cbor-seq" else [value]))
    if kind=="msgpack":
        import msgpack
        return msgpack.packb(value,use_bin_type=True)
    if kind=="bson":
        from bson import BSON
        from .read_resources import owned_bytes
        return owned_bytes(BSON.encode(value))
    if kind=="protobuf":
        from google.protobuf.json_format import ParseDict
        return ParseDict(value,protobuf(opts)()).SerializeToString(deterministic=True)
    if kind in ("der","ber","tlv") and "schema" in opts:
        from .read_asn1 import convert
        return convert(kind,value,opts)
    if kind=="tlv":
        return tlv(value,opts)
    if kind in ("der","ber"):
        from pyasn1.codec.der.encoder import encode
        from pyasn1.type.char import UTF8String
        return encode(UTF8String(value))
    if kind=="avro":
        import fastavro
        buf=io.BytesIO()
        fastavro.schemaless_writer(buf,opts["schema"],value,strict=True)
        return buf.getvalue()
    if kind=="arrow":
        return _arrow_write(value,opts)
    raise ValueError("unapproved_payload")


def unpack(kind,raw,opts,protocol=None):
    extended=read_extensions.dispatch("decode",kind,raw,opts)
    if read_extensions.is_selected(extended):
        return extended
    if kind in read_extensions.DOCUMENT_MEDIA:
        raise ValueError("unapproved_document_consumer")
    if kind in read_legacy.MEDIA:
        return read_legacy.decode(kind, raw, opts)
    if kind in read_binary.FORMATS:
        return read_binary.record(kind,opts,raw=raw)
    enc=charset(opts.get("charset","utf-8"))
    if kind in FRAMED:
        return unframe(kind,raw,opts)
    if kind in ("empty","absent"):
        check(not raw)
        return None
    if kind in ("opaque","bytes"):
        return dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    if kind=="sparql-form":
        from urllib.parse import parse_qsl
        [(key,value)]=parse_qsl(raw.decode("ascii"),strict_parsing=True,errors="strict")
        check(key=="query")
        return value
    if kind in TEXT:
        return text_value(kind,raw,opts)
    if kind=="key-value":
        return _pairs_text(raw.decode(enc), opts, encode=False)
    if kind=="json":
        return strict_loads(raw.decode(enc).encode(), exact_decimal=opts.get("exact_decimal", False))
    if kind=="decimal":
        return str(decimal_text(raw.decode("ascii")))
    if kind=="rdf":
        return rdf(raw,opts)
    if kind=="xml":
        return xml(raw, opts, as_text=True)
    if kind=="multipart":
        boundary=opts["boundary"]
        mime_boundary(boundary)
        return stream_parts([raw],opts,4096,protocol=protocol)
    if kind in ("csv","tsv","ini"):
        buf=io.StringIO(raw.decode(enc),newline="")
        if kind=="ini":
            config=configparser.ConfigParser(interpolation=None)
            config.optionxform=str
            config.read_file(buf)
            return {k:dict(config[k]) for k in config.sections()}
        return list(csv.reader(buf,strict=True,delimiter=opts.get("delimiter","," if kind=="csv" else "\t")))
    if kind=="toml":
        return tomllib.loads(raw.decode())
    if kind=="yaml":
        import yaml
        class UniqueLoader(yaml.SafeLoader):
            def construct_mapping(self,node,deep=False):
                result=super().construct_mapping(node,deep)
                check(len(result)==len(node.value))
                return result
        text=raw.decode(enc)
        depth=0
        for event in yaml.parse(text,Loader=UniqueLoader):
            check(not isinstance(event,yaml.events.AliasEvent))
            depth+=int(isinstance(event,yaml.events.CollectionStartEvent))-int(isinstance(event,yaml.events.CollectionEndEvent))
            check(depth<=48)
        return yaml.load(text,Loader=UniqueLoader)
    if kind in ("ndjson","json-seq","sse"):
        return list(records(kind,[raw],len(raw),opts.get("subscription",False),
                            opts.get("resume_after"),opts.get("sse_mode")))
    if kind=="framed":
        cfg=manifest(opts)
        if cfg["frame"]=="lf":
            check(raw.endswith(b"\n"))
            return frame_rows(cfg,[unpack(cfg["payload"],v,{}) for v in raw[:-1].split(b"\n")],"response")
        fmt=struct.Struct(">I" if cfg["frame"]=="u32be" else "<H")
        data=io.BytesIO(raw)
        out=[]
        while data.tell()<len(raw):
            size,=fmt.unpack(data.read(fmt.size))
            check(0<size<=len(raw)-data.tell())
            out.append(unpack(cfg["payload"],data.read(size),{}))
            check(len(out)<=cfg.get("max_frames",65536))
        return frame_rows(cfg,out,"response")
    if kind=="fixed":
        return list(map(list,fixed_format(opts).iter_unpack(raw)))
    if kind in _BASE_ENCODINGS:
        return _base_decode(kind,raw,opts)
    if kind in ("cbor","cbor-seq"):
        import cbor2
        data=io.BytesIO(raw)
        decoder=cbor2.CBORDecoder(data,allow_duplicate_keys=False,max_depth=48)
        out=[]
        while data.tell()<len(raw):
            out.append(decoder.decode())
        check(len(out)==1 or kind=="cbor-seq")
        return out if kind=="cbor-seq" else out[0]
    if kind=="msgpack":
        import msgpack
        return msgpack.unpackb(raw,raw=False)
    if kind=="bson":
        from bson import BSON
        check(len(raw)>=5 and int.from_bytes(raw[:4],"little")==len(raw))
        return BSON(raw).decode()
    if kind=="protobuf":
        from google.protobuf.json_format import MessageToDict
        msg=protobuf(opts).FromString(raw)
        size=msg.ByteSize()
        msg.DiscardUnknownFields()
        check((opts.get("unknown","reject")=="skip" or size==msg.ByteSize()) and msg.IsInitialized())
        return MessageToDict(msg,preserving_proto_field_name=True)
    if kind in ("der","ber","tlv") and "schema" in opts:
        from .read_asn1 import convert
        return convert(kind,raw,opts,True)
    if kind=="tlv":
        return tlv(raw,opts,True)
    if kind in ("der","ber"):
        from pyasn1.codec.der.decoder import decode as der
        from pyasn1.codec.ber.decoder import decode as ber
        from pyasn1.type.char import UTF8String
        value,rest=(der if kind=="der" else ber)(raw,asn1Spec=UTF8String())
        check(not rest)
        if kind=="der":
            check(pack(kind,str(value),opts)==raw)
        return str(value)
    if kind=="avro":
        import fastavro
        buf=io.BytesIO(raw)
        obj=fastavro.schemaless_reader(buf,opts["schema"])
        check(not buf.read())
        return obj
    if kind=="arrow":
        return _arrow_read(raw,opts)
    raise ValueError("unapproved_payload")


class _SequenceReader:
    """Non-seekable CBOR reader. Distinguish EOF between items from truncation."""
    def __init__(self, chunks, limit):
        self.chunks = iter(chunks)
        self.remaining = limit
        self.pending = memoryview(b"")

    def readable(self):
        return True

    def seekable(self):
        return False

    def available(self):
        while not self.pending:
            chunk = next(self.chunks, None)
            if chunk is None:
                return False
            self.remaining -= len(chunk)
            check(self.remaining >= 0)
            self.pending = memoryview(chunk)
        return True

    def read(self, size):
        from .read_resources import BoundedBytes
        check(size >= 0)
        result = BoundedBytes(size)
        try:
            while len(result) < size and self.available():
                n = min(size - len(result), len(self.pending))
                result.extend(self.pending[:n])
                self.pending = self.pending[n:]
            return result.finish()
        finally:result.close()


def _json_sequence(chunks, limit):
    """RFC 7464 RS framing, with the existing strict LF completion policy.

    LF inside pretty-printed JSON is not a record boundary. The next RS
    delimits the previous record; the final record is checked at EOF.
    Consecutive RS bytes do not create an empty JSON value. An invalid or
    incomplete record fails rather than silently skipping it.
    """
    from .read_resources import BoundedBytes
    buf=BoundedBytes(limit)
    started=False
    total=0
    try:
        for chunk in chunks:
            total+=len(chunk)
            check(total<=limit)
            offset=0
            # Search the borrowed input in-place. Do not materialize split
            # byte strings outside the managed backing ledger.
            with memoryview(chunk) as view:
                while True:
                    end=chunk.find(b"\x1e",offset)
                    stop=len(chunk) if end<0 else end
                    if stop>offset:
                        check(started)
                        buf.extend(view[offset:stop])
                    if end<0:break
                    if started and len(buf):
                        check(buf.data[len(buf)-1]==10)
                        yield strict_loads(buf.finish())
                        buf=BoundedBytes(limit)
                    started=True
                    offset=end+1
        if started:
            check(len(buf) and buf.data[len(buf)-1]==10)
            yield strict_loads(buf.finish())
    finally:buf.close()



def sse_options(opts):
    """Explicit event-data and opaque cursor policy. Legacy numeric resume stays intact."""
    if "sse_mode" not in opts:
        return
    check(set(opts)<={"sse_mode","resume_after","subscription"}
          and opts["sse_mode"] in ("text","json")
          and type(opts.get("subscription",False)) is bool
          and (not opts.get("subscription") or opts["sse_mode"]=="json"))
    if "resume_after" in opts:
        # The current ASCII header transport carries an exact, pinned cursor.
        from .read_plan import field_value
        check(isinstance(opts["resume_after"],str) and bool(field_value(opts["resume_after"])))


def _sse_lines(chunks,limit):
    """Strict UTF-8 SSE, CR/LF/CRLF across arbitrary transport chunks."""
    import codecs
    decoder=codecs.getincrementaldecoder("utf-8-sig")(errors="strict")
    chars=[]
    after_cr=False
    total=0
    for chunk in chunks:
        total+=len(chunk)
        check(total<=limit)
        for ch in decoder.decode(chunk):
            if after_cr:
                after_cr=False
                if ch=="\n":
                    continue
            if ch in "\r\n":
                after_cr=ch=="\r"
                line="".join(chars)
                chars.clear()
                yield line
            else:
                chars.append(ch)
    check(not decoder.decode(b"",final=True) and not chars)


def _sse_records(chunks,limit,mode,subscription,resume_after):
    """SSE framing is independent of the approved data representation.

    Without resume, IDs follow standard last-event-ID/reset semantics and are
    not exposed as public data. A resume profile explicitly requires a fresh
    ID per emitted record for bounded replay detection; opaque IDs have no
    ordering assumption and are never automatically sent to a new endpoint.
    """
    sse_options(dict(sse_mode=mode,subscription=subscription,
                     **({"resume_after":resume_after} if resume_after is not None else {})))
    data=[]
    event_type=""
    cursor=None
    explicit=False
    seen={resume_after} if resume_after is not None else set()
    ended=False
    pending=False
    for line in _sse_lines(chunks,limit):
        if line.startswith(":"):
            continue
        if not line:
            if ended:
                continue
            if subscription and event_type=="complete":
                check(data in ([],[""],["{}"]))
                ended=True
            elif data:
                if resume_after is not None:
                    check(explicit and cursor and cursor not in seen)
                    seen.add(cursor)
                check(not subscription or event_type=="next")
                value="\n".join(data)
                yield {"data":value} if mode=="text" else strict_loads(value.encode("utf-8"))
            data.clear()
            event_type=""
            explicit=False
            pending=False
            continue
        check(not ended)
        field,_,value=line.partition(":")
        value=value.removeprefix(" ")
        if field=="data":
            data.append(value)
            pending=True
        elif field=="event":
            event_type=value
            pending=True
        elif field=="id" and "\0" not in value:
            cursor=value
            explicit=True
        # retry and unknown fields have no authorization over network timing.
    check(not pending and (not subscription or ended))


def records(kind,chunks,limit,subscription=False,resume_after=None,sse_mode=None):
    """Bounded pull parser. A final unterminated record is not a successful EOF."""
    if kind=="sse" and sse_mode is not None:
        yield from _sse_records(chunks,limit,sse_mode,subscription,resume_after)
        return
    if kind == "json-seq":
        yield from _json_sequence(chunks, limit)
        return
    if kind == "cbor-seq":
        import cbor2
        reader = _SequenceReader(chunks, limit)
        decoder = cbor2.CBORDecoder(reader, allow_duplicate_keys=False, max_depth=48)
        while reader.available():
            yield decoder.decode()
        return
    from .read_resources import BoundedBytes, joined_bytes
    buf=BoundedBytes(limit)
    event=[]
    event_type=None
    next_id=None
    ended=False
    total=0
    for chunk in chunks:
        total+=len(chunk)
        check(total<=limit)
        buf.extend(chunk)
        start=0
        while (end:=buf.find(b"\n",start))!=-1:
            line=buf.copy(start,end-1) if end>start and buf.data[end-1]==13 else buf.copy(start,end)
            start=end+1
            if kind=="sse":
                check(not ended)
                if resume_after is not None and line.startswith(b"id:"):
                    value=line[3:].strip()
                    check(next_id is None and re.fullmatch(rb"0|[1-9][0-9]{0,17}",value)
                          and int(value)>resume_after)
                    next_id=int(value)
                elif subscription and line.startswith(b"event:"):
                    check(event_type is None)
                    event_type=line[6:].strip()
                    check(event_type in (b"next",b"complete"))
                elif subscription and not line and event_type==b"complete":
                    check(event in ([],[b"{}"],[b""]))
                    event.clear()
                    event_type=None
                    ended=True
                elif line.startswith(b"data:"):
                    event.append(line[5:].removeprefix(b" "))
                elif not line and event:
                    if resume_after is not None:
                        check(next_id is not None)
                        resume_after,next_id=next_id,None
                    check(not subscription or event_type==b"next")
                    event_type=None
                    yield strict_loads(joined_bytes(event))
                    event.clear()
                else:
                    check(not line or line.startswith((b":",b"id:",b"retry:",b"event:")))
                continue
            yield strict_loads(line)
        buf.discard_prefix(start)
    check(not buf and not event and next_id is None and (not subscription or ended))
    buf.close()


def rdf(raw,opts):
    """Parse only local syntax. Remote JSON-LD contexts, XML entities and imports are forbidden."""
    from rdflib import Graph
    fmt=opts["syntax"]
    check(fmt in ("turtle","nt","json-ld","xml"))
    if fmt=="xml":
        safe_xml(raw)
    if fmt=="json-ld":
        def restrict(value):
            if type(value) is dict:
                check(not set(value) & {"@context","@import"})
                for child in value.values():
                    restrict(child)
            elif type(value) is list:
                for child in value:
                    restrict(child)
        restrict(strict_loads(raw))
    graph=Graph()
    graph.parse(data=raw,format=fmt,publicID="urn:offline:")
    return [dict(subject=str(s),predicate=str(p),object=str(o)) for s,p,o in sorted(graph)]


def form_parts(value,opts,limit=None):
    from httpx._multipart import MultipartStream
    fields=[]
    payload_bytes=0
    for part in value:
        check(part.keys() <= {"name","media","format","value","filename","options","headers"})
        name=part["name"]
        filename=part.get("filename")
        check(name.isprintable() and (not filename or filename.isprintable() and not re.search(r"[/\\:]",filename)))
        media(part["media"])
        payload=(pack(part["format"],part["value"],part.get("options",{})) if limit is None else
                 pack_bounded(part["format"],part["value"],part.get("options",{}),limit-payload_bytes))
        payload_bytes+=len(payload)
        headers=part.get("headers",{})
        check(all(k.lower() in ("content-id","content-language") and v.isprintable() for k,v in headers.items()))
        boundary_collision_policy(payload,opts)
        if opts.get("boundary_mode")!="rfc2046":
            check(opts["boundary"] not in name and opts["boundary"] not in (filename or ""))
        fields.append((name,(filename,payload,part["media"],headers)))
    stream=MultipartStream(data={},files=fields,boundary=opts["boundary"].encode())
    if limit is None:
        return b"".join(stream)
    from .read_resources import BoundedBytes
    size=stream.get_content_length()
    check(size is not None and size<=limit)
    sink=BoundedBytes(limit)
    for chunk in stream:
        sink.extend(chunk)
    return sink.finish()


def http_batch(parts,targets,limit=None):
    """Validate embedded HTTP/1 requests before MIME construction.

    The legacy GET-only profile remains intact. A new exact member profile
    pins each Content-ID, method, endpoint, ordered headers and body hash.
    POST is allowed only with explicit public_read_only evidence; no method,
    target, header or payload is inferred from the caller.
    """
    import h11
    from .read_resources import BoundedBytes
    if limit is None:limit=sum(len(part["value"]) for part in parts)
    check(type(limit) is int and limit>=0)
    ids=set()
    exact=bool(targets) and all(type(target) is dict for target in targets)
    by_id={}
    if exact:
        for target in targets:
            check(set(target)=={"id","method","host","target","headers","body_sha256","effect","evidence"}
                  and isinstance(target["id"],str) and bool(target["id"]) and target["id"] not in by_id
                  and target["method"] in ("GET","POST") and target["effect"]=="public_read_only"
                  and isinstance(target["evidence"],str) and bool(target["evidence"].strip())
                  and isinstance(target["host"],str) and isinstance(target["target"],str)
                  and isinstance(target["body_sha256"],str) and re.fullmatch(r"[a-f0-9]{64}",target["body_sha256"])
                  and type(target["headers"]) is list)
            by_id[target["id"]]=target
    else:
        check(type(targets) is list and all(type(t) is list and len(t)==2 for t in targets))
    for part in parts:
        check(part["format"]=="text" and part["media"]=="application/http")
        key=part["headers"]["Content-ID"]
        check(key and key not in ids)
        ids.add(key)
        parser=h11.Connection(h11.SERVER)
        parser.receive_data(part["value"].encode("ascii"))
        event=parser.next_event()
        check(isinstance(event,h11.Request))
        headers=list(event.headers)
        if not exact:
            check(event.method==b"GET" and [dict(headers)[b"host"].decode(),event.target.decode()] in targets
                  and set(dict(headers))=={b"host"} and isinstance(parser.next_event(),h11.EndOfMessage)
                  and not parser.trailing_data[0])
            continue
        spec=by_id.get(key)
        check(spec is not None and event.http_version==b"1.1" and event.method.decode()==spec["method"]
              and event.target.decode()==spec["target"])
        observed=[[name.decode("ascii"),value.decode("ascii")] for name,value in headers]
        check(observed==spec["headers"] and [v for k,v in observed if k=="host"]==[spec["host"]])
        # Do not let an inner message alter authority or framing, or introduce
        # credentials. Content-Length is validated by h11 and the actual body.
        allowed={"host","content-length","content-type","accept","accept-language"}
        check(all(k in allowed for k,v in observed)
              and len({k for k,v in observed})==len(observed))
        body=BoundedBytes(limit)
        while True:
            item=parser.next_event()
            if isinstance(item,h11.Data):
                body.extend(item.data)
            else:
                check(isinstance(item,h11.EndOfMessage) and not item.headers)
                break
        body=body.finish()
        check(not parser.trailing_data[0] and hashlib.sha256(body).hexdigest()==spec["body_sha256"])
        if spec["method"]=="GET":
            check(not body)
        else:
            check("content-type" in dict(observed) and "content-length" in dict(observed)
                  and int(dict(observed)["content-length"])==len(body))
    if exact:
        check(ids==by_id.keys())


def attachment(summary,headers,decoder):
    """Expose approved metadata only. Never open, persist or follow the supplied filename."""
    from email.parser import Parser
    opts=decoder["options"]
    if "sha256" in opts:
        check(summary["sha256"]==opts["sha256"])
    values=headers.get_list("content-disposition")
    check(len(values)<=1)
    disposition=None
    if values:
        check(values[0].isprintable())
        message=Parser(policy=policy.strict).parsestr("Content-Disposition: "+values[0]+"\n\n")
        disposition=message.get_content_disposition()
        check(not message["Content-Disposition"].defects and disposition in ("attachment","inline"))
    if "disposition" in opts:
        check(disposition==opts["disposition"])
    return dict(summary,media=media(decoder["media"]),disposition=disposition)


def verify_xop(parts):
    """Validate the CID graph only. No CID lookup outside this MIME envelope."""
    roots=[payload for typ,_,payload in parts if typ=="application/xop+xml"]
    if not roots:
        return
    check(len(roots)==1)
    ids=set()
    for typ,identifier,_ in parts:
        check(isinstance(identifier,str) and re.fullmatch(r"<[a-zA-Z0-9._@+-]{1,160}>",identifier)
              and identifier not in ids)
        ids.add(identifier)
    root=safe_xml(roots[0])
    env=root.tag.removesuffix("Envelope")
    check(env in ("{http://schemas.xmlsoap.org/soap/envelope/}","{http://www.w3.org/2003/05/soap-envelope}")
          and root.tag==env+"Envelope" and len(root.findall(env+"Body"))==1
          and root.find(".//"+env+"Fault") is None)
    used=set()
    for item in root.iter("{http://www.w3.org/2004/08/xop/include}Include"):
        href=item.get("href","")
        check(href.startswith("cid:") and not len(item))
        used.add("<"+href[4:]+">")
    check(used and used=={key for typ,key,_ in parts if typ!="application/xop+xml"})


def iter_json_parts(chunks,opts,maximum):
    """Flat JSON MIME profile: validate each part before requesting more bytes.

    Input is the existing Host-accounted, deadline/cancellation-aware iterator.
    Yield only a complete part separated by a valid CRLF delimiter; completion
    of the envelope still requires a terminal boundary and end of transport.
    No public partial success is committed if a later part is malformed.
    """
    check(opts.get("stream_mode")=="json-parts-v2" and opts.get("incremental")
          and not ("http_ids" in opts or "part_id" in opts))
    marker=b"--"+mime_boundary(opts["boundary"]).encode("ascii")
    limit=opts["part_bytes"]
    check(type(limit) is int and limit>0 and type(maximum) is int and maximum>0)
    from .read_resources import BoundedBytes
    buffer=BoundedBytes(maximum*(limit+len(marker)+4)+len(marker)+4)
    part=BoundedBytes(limit)
    started=False
    ended=False
    count=0
    def line_action(line):
        nonlocal started,ended,count,part
        trim=len(line)
        while trim and line[trim-1] in (32,9):trim-=1
        is_marker=trim==len(marker) and memoryview(line)[:trim]==marker
        is_closing=trim==len(marker)+2 and memoryview(line)[:trim]==marker+b"--"
        if is_marker or is_closing:
            check(not ended)
            closing=is_closing
            if not started:
                check(not closing and not part)
                started=True
                return None
            check(len(part)>=2 and part.data[len(part)-2]==13 and part.data[len(part)-1]==10
                  and count<maximum)
            raw=part.copy(0,len(part)-2)
            message=BytesParser(policy=policy.strict).parsebytes(raw)
            check(not message.defects and not message.is_multipart()
                  and len(message.get_all("Content-Type",[]))==1
                  and message.get_content_type()=="application/json"
                  and len(message.get_all("Content-ID",[]))<=1
                  and len(message.get_all("Content-Transfer-Encoding",[]))<=1
                  and message.get("Content-Transfer-Encoding","7bit").lower() in ("7bit","8bit","binary","base64","quoted-printable"))
            value=strict_loads(message.get_payload(decode=True))
            check(not message.defects)
            part.close()
            part=BoundedBytes(limit)
            count+=1
            ended=closing
            return [value]
        check(not (len(line)>=len(marker) and memoryview(line)[:len(marker)]==marker))
        if started and not ended:
            check(len(part)+len(line)+2<=limit)
            part.extend(line)
            part.extend(b"\r\n")
        else:
            # This profile has no non-empty preamble or epilogue.
            check(not line)
        return None
    for chunk in chunks:
        buffer.extend(chunk)
        consumed=0
        while True:
            end=buffer.find(b"\r\n",consumed)
            if end<0: break
            line=buffer.copy(consumed,end)
            consumed=end+2
            result=line_action(line)
            if result is not None: yield result[0]
        if consumed:
            buffer.discard_prefix(consumed)
        check(len(buffer)<=max(limit,len(marker)+4))
    if buffer:
        # A terminal delimiter without the optional final CRLF is legal.
        end=len(buffer)
        while end and buffer.data[end-1] in (32,9):end-=1
        result=line_action(buffer.copy(0,end))
        if result is not None: yield result[0]
    check(ended and count>0)
    buffer.close();part.close()


def stream_parts(chunks,opts,maximum,on_part=None,protocol=None):
    if opts.get("stream_mode")=="json-parts-v2":
        parts=[]
        for item in iter_json_parts(chunks,opts,maximum):
            if on_part is not None:on_part(item)
            parts.append(item)
        return parts
    check("stream_mode" not in opts)
    from email.feedparser import BytesFeedParser
    boundary=opts["boundary"]
    check(opts.get("boundary_mode","legacy") in ("legacy","rfc2046"))
    mime_boundary(boundary)
    parser=BytesFeedParser(policy=policy.strict)
    parser.feed(b"Content-Type: multipart/mixed; boundary="+boundary_parameter(boundary).encode()+b"\r\n\r\n")
    for chunk in chunks:
        parser.feed(chunk)
    msg=parser.close()
    check(msg.is_multipart() and not msg.defects)
    leaves=[p for p in msg.walk() if not p.is_multipart()]
    check(0<len(leaves)<=min(maximum,4096) and all(not p.defects and len(p.get_all("Content-Type",[]))<=1
          and len(p.get_all("Content-ID",[]))<=1 for p in leaves))
    verify_xop([(p.get_content_type(),p.get("Content-ID"),p.get_payload(decode=True)) for p in leaves])
    if protocol is not None and protocol.get("kind")=="odata-batch":
        # Preserve the embedded HTTP response bytes for the OData validator,
        # which correlates Content-ID and interprets each member status.
        check(all(p.get_content_type()=="application/http" and
                  len(p.get_all("Content-ID",[]))==1 and p.get_payload(decode=True) is not None
                  for p in leaves))
        return [dict(media="application/http",format="text",
                     headers={"Content-ID":str(p["Content-ID"])},
                     value=p.get_payload(decode=True).decode("utf-8","strict"))
                for p in leaves]
    if "http_ids" in opts:
        return http_results(leaves,opts["http_ids"])
    if opts.get("incremental"):
        check(all(p.get_content_type()=="application/json" for p in leaves))
        return [strict_loads(p.get_payload(decode=True)) for p in leaves]
    if "part_id" in opts:
        parts=[p for p in msg.walk() if not p.is_multipart() and p.get("Content-ID")==opts["part_id"]]
        check(len(parts)==1 and len(parts[0].get_all("Content-ID"))==1
              and parts[0].get_content_type()=="application/json")
        return strict_loads(parts[0].get_payload(decode=True))
    return [dict(media=p.get_content_type(),id=p.get("Content-ID"),
                 sha256=hashlib.sha256(p.get_payload(decode=True)).hexdigest())
            for p in msg.walk() if not p.is_multipart()]


def text_value(kind,raw,opts):
    """Use a Unicode BOM before declared transport encoding and static HTML metadata."""
    import codecs
    from bs4.dammit import EncodingDetector
    for prefix,name in ((codecs.BOM_UTF32_LE,"utf-32"),(codecs.BOM_UTF32_BE,"utf-32"),
                        (codecs.BOM_UTF8,"utf-8-sig"),(codecs.BOM_UTF16_LE,"utf-16"),
                        (codecs.BOM_UTF16_BE,"utf-16")):
        if raw.startswith(prefix):
            return raw.decode(name)
    name=opts.get("charset")
    if not name and kind in ("html","xhtml"):
        name=EncodingDetector.find_declared_encoding(raw[:1024],is_html=True)
    return raw.decode(charset(name or "utf-8"))


def http_results(parts,expected):
    """Parse each bounded embedded response using h11. No inner request is dispatched."""
    import h11
    check(isinstance(expected,list) and 0<len(expected)==len(parts)==len(set(expected)))
    results={}
    for part in parts:
        key=part.get("Content-ID")
        check(part.get_content_type()=="application/http" and key in expected and key not in results)
        conn=h11.Connection(h11.CLIENT)
        conn.send(h11.Request(method=b"GET",target=b"/",headers=[("Host","fixture.invalid")]))
        conn.send(h11.EndOfMessage())
        conn.receive_data(part.get_payload(decode=True))
        conn.receive_data(b"")
        event=conn.next_event()
        check(isinstance(event,h11.Response))
        check([v for k,v in event.headers if k==b"content-type"]==[b"application/json"])
        body=bytearray()
        while True:
            chunk=conn.next_event()
            if isinstance(chunk,h11.EndOfMessage):
                break
            check(isinstance(chunk,h11.Data))
            body.extend(chunk.data)
        check(not conn.trailing_data[0])
        value=strict_loads(bytes(body))
        check(event.status_code==200 and type(value) is dict and "error" not in value)
        results[key]=value
    return [results[key] for key in expected]

