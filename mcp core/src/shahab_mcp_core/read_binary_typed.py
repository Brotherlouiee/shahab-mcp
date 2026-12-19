"""Data-only binary schema profile; no source code or schema from a response."""
import base64
import hashlib
import json
import math
import struct
from .read_codec import _require as check
from .read_fields import CAPACITY

# FlatBuffers scalar layout and equivalent Cap'n Proto primitive.
_TYPES={"bool":("?", "Bool"),"i32":("i","Int32"),"u32":("I","UInt32"),
        "i64":("q","Int64"),"u64":("Q","UInt64"),"f64":("d","Float64")}
def validate(opts):
    check(set(opts)=={"schema","sha256","depth","items","bytes"})
    for key,cap in (("depth","depth"),("items","records"),("bytes","request")):
        check(type(opts[key]) is int and 0<opts[key]<=CAPACITY[cap])
    schema=opts["schema"]
    check(hashlib.sha256(json.dumps(schema,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()==opts["sha256"])
    remaining=opts["items"]
    def visit(desc,depth):
        nonlocal remaining
        remaining-=1
        check(depth<=opts["depth"] and remaining>=0)
        if isinstance(desc,str):
            check(desc in set(_TYPES)|{"text","data"})
        else:
            check(type(desc) is dict)
            if desc.get("kind")=="record":
                check(set(desc)=={"kind","fields"} and type(desc["fields"]) is list and bool(desc["fields"]))
                names=set()
                for f in desc["fields"]:
                    check(type(f) is dict and set(f)=={"name","type"} and type(f["name"]) is str
                          and bool(f["name"]) and f["name"] not in names)
                    names.add(f["name"])
                    visit(f["type"],depth+1)
            else:
                check(set(desc)=={"kind","element"} and desc["kind"]=="vector"
                      and (type(desc["element"]) is str or type(desc["element"]) is dict
                           and desc["element"].get("kind")=="record"))
                visit(desc["element"],depth+1)
    check(type(schema) is dict and schema.get("kind")=="record")
    visit(schema,0)

def scalar(desc,v,decode=False):
    if desc=="text":
        check(type(v) is str)
        return v
    if desc=="data":
        if decode: return base64.b64encode(bytes(v)).decode("ascii")
        check(type(v) is str)
        b=base64.b64decode(v,validate=True)
        check(base64.b64encode(b).decode("ascii")==v)
        return b
    if desc=="bool": check(type(v) is bool)
    elif desc=="f64": check(type(v) in (float,int) and math.isfinite(v))
    else: check(type(v) is int)
    try: struct.pack("<"+_TYPES[desc][0],v)
    except (struct.error,OverflowError): raise ValueError("invalid_binary_value") from None
    return v

def convert(kind,opts,*,value=None,raw=None):
    validate(opts)
    budget=[opts["items"],opts["bytes"]]
    def use(n=1,size=0):
        budget[0]-=n
        budget[1]-=size
        check(min(budget)>=0)
    def walk(desc,v,decode=False):
        use()
        if isinstance(desc,str):
            v=scalar(desc,v,decode)
            use(0,len(v.encode("utf-8")) if type(v) is str else len(v) if type(v) is bytes else 8)
            return v
        if desc["kind"]=="record":
            fields=desc["fields"]
            if decode:
                return {f["name"]:walk(f["type"],getattr(v,"f"+str(i)),True) for i,f in enumerate(fields)}
            check(type(v) is dict and set(v)=={f["name"] for f in fields})
            return {"f"+str(i):walk(f["type"],v[f["name"]]) for i,f in enumerate(fields)}
        check(len(v)<=budget[0])
        if not decode: check(type(v) is list)
        return [walk(desc["element"],x,decode) for x in v]
    if raw is not None: check(type(raw) is bytes and 0<len(raw)<=opts["bytes"])
    if kind=="capnp":
        import capnp
        import tempfile
        from pathlib import Path
        declarations=[]
        def typ(desc):
            if isinstance(desc,str):
                return {"text":"Text","data":"Data"}.get(desc) or _TYPES[desc][1]
            if desc["kind"]=="vector": return "List("+typ(desc["element"])+")"
            name="R"+str(len(declarations))
            index=len(declarations)
            declarations.append("")
            fields=[f"f{i} @{i} :{typ(f['type'])};" for i,f in enumerate(desc["fields"])]
            declarations[index]="struct "+name+" { "+" ".join(fields)+" }"
            return name
        root=typ(opts["schema"])
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"schema.capnp"
            path.write_text("@0x9fe0c6a9ce4f9bd1;\n"+"\n".join(declarations),encoding="ascii")
            row=getattr(capnp.SchemaParser().load(str(path)),root)
            if raw is None:
                result=row.new_message(**walk(opts["schema"],value)).to_bytes()
                check(len(result)<=opts["bytes"])
                return result
            with row.from_bytes(raw,traversal_limit_in_words=max(1,(opts["bytes"]+7)//8),
                                nesting_limit=opts["depth"]+2) as msg:
                return walk(opts["schema"],msg,True)
    check(kind=="flatbuffers")
    import flatbuffers
    from flatbuffers import number_types as nt
    flags={"bool":nt.BoolFlags,"i32":nt.Int32Flags,"u32":nt.Uint32Flags,
           "i64":nt.Int64Flags,"u64":nt.Uint64Flags,"f64":nt.Float64Flags}
    if raw is None:
        builder=flatbuffers.Builder(0)
        builder.ForceDefaults(True)
        def make(desc,v):
            use()
            if isinstance(desc,str):
                val=scalar(desc,v)
                use(0,len(val.encode("utf-8")) if type(val) is str else len(val) if type(val) is bytes else 8)
                if desc=="text": return builder.CreateString(val)
                if desc=="data": return builder.CreateByteVector(val)
                return val
            if desc["kind"]=="record":
                fields=desc["fields"]
                check(type(v) is dict and set(v)=={f["name"] for f in fields})
                vals=[make(f["type"],v[f["name"]]) for f in fields]
                builder.StartObject(len(fields))
                for i,(f,x) in enumerate(zip(fields,vals)):
                    t=f["type"]
                    if isinstance(t,str) and t in flags: builder.PrependSlot(flags[t],i,x,0)
                    else: builder.PrependUOffsetTRelativeSlot(i,x,0)
                return builder.EndObject()
            t=desc["element"]
            check(type(v) is list and len(v)<=budget[0])
            vals=[make(t,x) for x in v]
            primitive=isinstance(t,str) and t in flags
            width=flags[t].bytewidth if primitive else 4
            builder.StartVector(width,len(vals),width)
            for x in reversed(vals):
                if primitive: builder.Prepend(flags[t],x)
                else: builder.PrependUOffsetTRelative(x)
            return builder.EndVector()
        builder.Finish(make(opts["schema"],value))
        from .read_resources import owned_bytes
        result=owned_bytes(builder.Output())
        check(len(result)<=opts["bytes"])
        return result

    # Bounds are verified before every native-width read or slice, including
    # vtable offsets, lengths and indirect pointers. No unchecked Table access.
    def get(fmt,pos,end=None):
        n=struct.calcsize("<"+fmt)
        check(0<=pos<=len(raw)-n and (end is None or pos+n<=end))
        return struct.unpack_from("<"+fmt,raw,pos)[0]
    def ptr(pos,end=None):
        off=get("I",pos,end)
        check(off>=4 and pos+off<len(raw))
        return pos+off
    def parse(desc,pos,end=None,indirect=True):
        use()
        if isinstance(desc,str) and desc in flags:
            if desc=="bool": check(get("B",pos,end) in (0,1))
            v=get(_TYPES[desc][0],pos,end)
            use(0,flags[desc].bytewidth)
            return scalar(desc,v)
        pos=ptr(pos,end) if indirect else pos
        if isinstance(desc,str):
            length=get("I",pos)
            start=pos+4
            check(start+length<=len(raw))
            use(0,length)
            data=raw[start:start+length]
            if desc=="text":
                check(start+length<len(raw) and raw[start+length]==0)
                return data.decode("utf-8")
            return base64.b64encode(data).decode("ascii")
        if desc["kind"]=="record":
            vt=pos-get("i",pos)
            vlen=get("H",vt)
            olen=get("H",vt+2)
            check(vlen>=4 and vlen%2==0 and vt+vlen<=len(raw) and olen>=4 and pos+olen<=len(raw))
            out={}
            for i,f in enumerate(desc["fields"]):
                t=f["type"]
                off=get("H",vt+4+2*i,vt+vlen) if vt+6+2*i<=vt+vlen else 0
                if not off:
                    check(isinstance(t,str) and t in flags)
                    out[f["name"]]=False if t=="bool" else 0.0 if t=="f64" else 0
                else:
                    check(4<=off<olen)
                    out[f["name"]]=parse(t,pos+off,pos+olen)
            return out
        t=desc["element"]
        length=get("I",pos)
        width=flags[t].bytewidth if isinstance(t,str) and t in flags else 4
        start=pos+4
        check(length<=budget[0] and start+length*width<=len(raw))
        return [parse(t,start+i*width,start+(i+1)*width) for i in range(length)]
    return parse(opts["schema"],0)
