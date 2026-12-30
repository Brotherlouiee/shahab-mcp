"""Data-only typed ASN.1 profile. Schemas are supplied by the approved plan."""
import base64
from .read_codec import _require as check
from .read_fields import CAPACITY

_PRIMITIVES={"integer","boolean","octets","bits","oid","utf8","null"}
_CONTAINERS={"sequence","set","sequence-of","set-of"}

def _spec(desc,depth,remaining):
    from pyasn1.type import char,univ,namedtype
    check(depth>=0 and type(desc) is dict and desc.get("type") in (_PRIMITIVES|_CONTAINERS))
    remaining[0]-=1
    check(remaining[0]>=0)
    kind=desc["type"]
    types={"integer":univ.Integer,"boolean":univ.Boolean,"octets":univ.OctetString,
           "bits":univ.BitString,"oid":univ.ObjectIdentifier,"utf8":char.UTF8String,"null":univ.Null}
    if kind in types:
        check(set(desc)=={"type"})
        return types[kind]()
    if kind in ("sequence","set"):
        check(set(desc)=={"type","fields"} and type(desc["fields"]) is list)
        seen=set()
        members=[]
        for field in desc["fields"]:
            check(type(field) is dict and set(field)=={"name","schema","optional"}
                  and type(field["name"]) is str and field["name"] and field["name"] not in seen
                  and type(field["optional"]) is bool)
            seen.add(field["name"])
            cls=namedtype.OptionalNamedType if field["optional"] else namedtype.NamedType
            members.append(cls(field["name"],_spec(field["schema"],depth-1,remaining)))
        cls=univ.Sequence if kind=="sequence" else univ.Set
        return cls(componentType=namedtype.NamedTypes(*members))
    check(set(desc)=={"type","element"})
    cls=univ.SequenceOf if kind=="sequence-of" else univ.SetOf
    return cls(componentType=_spec(desc["element"],depth-1,remaining))

def validate(kind,opts):
    from pyasn1.type import tag
    required={"schema","depth","items"}|({"tag"} if kind=="tlv" else set())
    check(set(opts)==required and type(opts["depth"]) is int and 0<=opts["depth"]<=CAPACITY["depth"]
          and type(opts["items"]) is int and 0<opts["items"]<=CAPACITY["records"])
    spec=_spec(opts["schema"],opts["depth"],[opts["items"]])
    if kind=="tlv":
        check(opts["schema"]["type"] in _PRIMITIVES and type(opts["tag"]) is int and opts["tag"]>=0)
        spec=spec.subtype(implicitTag=tag.Tag(tag.tagClassContext,tag.tagFormatSimple,opts["tag"]))
    return spec

def _visit(desc,spec,value,decode,depth,remaining):
    check(depth>=0)
    remaining[0]-=1
    check(remaining[0]>=0)
    kind=desc["type"]
    if kind in ("sequence","set"):
        fields=desc["fields"]
        if decode:
            out={}
            for f in fields:
                v=spec.getComponentByName(f["name"],instantiate=False)
                from pyasn1.type.base import noValue
                if v is noValue or not v.isValue:
                    check(f["optional"])
                else:
                    out[f["name"]]=_visit(f["schema"],v,None,True,depth-1,remaining)
            return out
        check(type(value) is dict and set(value)<={f["name"] for f in fields})
        for i,f in enumerate(fields):
            if f["name"] not in value:
                check(f["optional"])
                continue
            component=spec.componentType.getTypeByPosition(i).clone()
            spec.setComponentByPosition(i,_visit(f["schema"],component,value[f["name"]],False,depth-1,remaining))
        return spec
    if kind in ("sequence-of","set-of"):
        if decode:
            return [_visit(desc["element"],v,None,True,depth-1,remaining) for v in spec]
        check(type(value) is list and len(value)<=remaining[0])
        for v in value:
            spec.append(_visit(desc["element"],spec.componentType.clone(),v,False,depth-1,remaining))
        return spec
    if decode:
        if kind=="integer": return int(spec)
        if kind=="boolean": return bool(spec)
        if kind=="octets": return base64.b64encode(spec.asOctets()).decode("ascii")
        if kind=="bits": return spec.asBinary()
        if kind=="oid": return str(spec)
        if kind=="null": return None
        return str(spec)
    if kind=="integer": check(type(value) is int)
    elif kind=="boolean": check(type(value) is bool)
    elif kind=="null":
        check(value is None)
        value=""
    else:
        check(type(value) is str)
        if kind=="octets":
            raw=base64.b64decode(value,validate=True)
            check(base64.b64encode(raw).decode("ascii")==value)
            value=raw
        elif kind=="bits":
            check(all(ch in "01" for ch in value))
            value=tuple(map(int,value))
        elif kind=="oid":
            import re
            check(re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))+",value))
    return spec.clone(value)

def convert(kind,value,opts,decode=False):
    from pyasn1.codec.der import encoder,decoder
    from pyasn1.codec.ber import decoder as ber
    from pyasn1.error import PyAsn1Error
    try:
        spec=validate(kind,opts)
        if decode:
            obj,rest=(ber if kind=="ber" else decoder).decode(value,asn1Spec=spec)
            check(not rest)
            if kind!="ber":
                check(encoder.encode(obj)==value)
            return _visit(opts["schema"],obj,None,True,opts["depth"],[opts["items"]])
        return encoder.encode(_visit(opts["schema"],spec,value,False,opts["depth"],[opts["items"]]))
    except (PyAsn1Error,RecursionError,OverflowError,TypeError):
        raise ValueError("invalid_asn1") from None
