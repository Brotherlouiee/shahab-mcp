"""Optional, data-only RPC bindings. No network or service dispatch in codecs."""
from io import BytesIO
import math
import re
from struct import pack, unpack, error as StructError
from xml.etree import ElementTree as ET

from .read_codec import _require as check, safe_xml

MEDIA = {"amf0":"application/x-amf", "amf3":"application/x-amf",
         "hessian1":"application/x-hessian", "burlap":"text/xml"}


def validate(codec, decoder, limits):
    from .read_fields import validate_schema
    kind = codec["format"]
    spec = codec["options"]
    check(set(spec) == {"method", "parameters", "result", "depth", "nodes", "version"})
    check(codec["media"] == MEDIA[kind] and decoder == dict(format=kind, media=MEDIA[kind], options=spec))
    check(type(spec["version"]) is int and spec["version"] == {"amf0":0,"amf3":3,
          "burlap":1, "hessian1":1}[kind])
    check(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", spec["method"]))
    check(type(spec["depth"]) is int and 0 < spec["depth"] <= limits["depth"])
    check(type(spec["nodes"]) is int and 0 < spec["nodes"] <= limits["records"])
    for key in ("parameters", "result"):
        validate_schema(spec[key], limits["depth"])


def _tree(value, spec):
    # Charge references each time they occur. Never expand cyclic objects.
    left = spec["nodes"]
    active = set()
    def visit(item, level):
        nonlocal left
        left -= 1
        check(left >= 0 and level <= spec["depth"])
        if type(item) in (str, int, bool, type(None)):
            return item
        if type(item) is float:
            check(math.isfinite(item))
            return item
        check(id(item) not in active)
        active.add(id(item))
        if isinstance(item, dict):
            check(all(type(k) is str for k in item))
            result = {k:visit(v, level+1) for k,v in item.items()}
        else:
            check(type(item) in (list,tuple))
            result = [visit(v, level+1) for v in item]
        active.remove(id(item))
        return result
    return visit(value, 0)


def encode(kind, value, spec):
    from .read_fields import schema_validator, require_schema_instance
    check(set(value) == {"method","params"} and value["method"] == spec["method"])
    args = _tree(value["params"], spec)
    check(type(args) is list)
    require_schema_instance(schema_validator(spec["parameters"]), args)
    method = spec["method"]
    if kind == "burlap":
        root = ET.Element("burlap:call")
        ET.SubElement(root, "method").text = method
        for arg in args:
            tag = {str:"string", int:"int", bool:"boolean", float:"double", type(None):"null"}[type(arg)]
            if tag == "int":
                check(-(2**31) <= arg < 2**31)
            ET.SubElement(root, tag).text = (None if arg is None else
                str(int(arg)) if type(arg) is bool else str(arg))
        raw = ET.tostring(root, encoding="utf-8", short_empty_elements=False)
        _burlap_xml(raw)
        return raw
    if kind == "hessian1":
        from pyhessian.encoder import encode_object
        from pyhessian.protocol import Call
        return encode_object(Call(method, args))
    from pyamf import amf0, amf3
    encoder = (amf3 if kind == "amf3" else amf0).Encoder()
    encoder.writeElement(args)
    name = method.encode()
    # BlazeDS 4.8 uses the unknown-content-length sentinel 1.
    from .read_resources import joined_bytes
    return joined_bytes((pack(">HHHH", spec["version"], 0, 1, len(name)), name,
                         b"\x00\x02/1\x00\x00\x00\x01", (b"\x11" if kind=="amf3" else b""),
                         encoder.stream.getvalue()))


def decode(kind, raw, spec):
    from .read_fields import schema_validator, require_schema_instance
    if kind == "burlap":
        value = _burlap(raw, spec)
    elif kind == "hessian1":
        value = _hessian(raw, spec)
    else:
        from pyamf import BaseError
        try:
            value = _amf(raw, spec)
        except (BaseError, OSError, StructError, IndexError) as exc:
            raise ValueError("invalid_amf") from exc
    result = _tree(value, spec)
    require_schema_instance(schema_validator(spec["result"]), result)
    return result


def _burlap_xml(raw):
    # Caucho emits the literal prefix without an xmlns declaration.
    # Bind it locally without rewriting the message or loading a DTD.
    root = safe_xml(b'<frame xmlns:burlap="urn:caucho:burlap">' + raw + b'</frame>')
    check(len(root) == 1 and not root.text and not root[0].tail)
    for node in root.iter():
        check(not node.attrib and not (node.tail or "").strip())
        if len(node):
            check(not (node.text or "").strip())
    return root[0]


def _burlap(raw, spec):
    reply = _burlap_xml(raw)
    check(reply.tag == "{urn:caucho:burlap}reply" and len(reply) == 1)
    refs = []
    def read(node, depth):
        check(depth <= spec["depth"])
        tag, text = node.tag, node.text or ""
        if tag in ("list", "map"):
            check(len(refs) < spec["nodes"])
            index = len(refs)
            refs.append(None)
            children = list(node)
            if children and children[0].tag == "type":
                declared = children.pop(0)
                check(not len(declared) and declared.text in
                      (None, "[object", "java.util.LinkedHashMap", "java.util.HashMap"))
            if tag == "list":
                if children and children[0].tag == "length":
                    size = children.pop(0)
                    check(not len(size) and int(size.text) in (-1, len(children)))
                result = [read(child, depth+1) for child in children]
            else:
                result = {}
                check(len(children) % 2 == 0)
                for key, val in zip(children[::2], children[1::2]):
                    k = read(key, depth+1)
                    check(type(k) is str and k not in result)
                    result[k] = read(val, depth+1)
            refs[index] = result
            return result
        check(not len(node))
        if tag == "ref":
            check(re.fullmatch("[0-9]+", text) and int(text) < len(refs))
            ref = refs[int(text)]
            check(ref is not None)
            return ref
        if tag == "null":
            check(not text)
            return None
        if tag == "boolean":
            check(text in ("0","1"))
            return text == "1"
        if tag in ("int", "long"):
            bits = 31 if tag == "int" else 63
            check(re.fullmatch("-?[0-9]+", text) and -(2**bits) <= int(text) < 2**bits)
            return int(text)
        if tag == "double":
            return float(text)
        check(tag == "string")
        return text
    if reply[0].tag == "fault":
        from .source import SourceError
        raise SourceError("rpc_fault")
    return read(reply[0], 0)


def _hessian(raw, spec):
    from pyhessian.parser import ParserV1
    from .source import SourceError
    stream = BytesIO(raw)

    class DataOnly(ParserV1):
        depth = 0
        nodes = 0

        def _read(self, n):
            data = stream.read(n)
            check(n >= 0 and len(data) == n)
            return data

        def _read_object(self, code=None):
            self.depth += 1
            self.nodes += 1
            check(self.depth <= spec["depth"]+1 and self.nodes <= spec["nodes"])
            marker = code or self._read(1)
            check(marker in b"NTFILDsSRVM")
            try:
                return super()._read_object(marker)
            finally:
                self.depth -= 1

        def _read_map(self):
            # ParserV1 normally constructs a Python class for a typed map.
            # Keep the type as an allowlisted wire annotation only.
            marker = self._read(1)
            if marker == b"t":
                name = self._read(unpack(">H", self._read(2))[0])
                check(name in (b"", b"java.util.LinkedHashMap", b"java.util.HashMap"))
                marker = self._read(1)
            result = {}
            self._refs.append(result)
            while marker != b"z":
                key, val = self._read_keyval(marker)
                check(type(key) is str and key not in result)
                result[key] = val
                marker = self._read(1)
            return result

        def _read_list(self, code=None):
            marker = code or self._read(1)
            if marker == b"t":
                check(self._read(unpack(">H", self._read(2))[0]) in (b"", b"[object"))
                marker = self._read(1)
            if marker != b"l":
                return super()._read_list(marker)
            size = unpack(">i", self._read(4))[0]
            result = super()._read_list(self._read(1))
            check(size in (-1, len(result)))
            return result

    reader = DataOnly(None)
    check(reader._read(3) == b"r\x01\x00")
    marker = reader._read(1)
    if marker == b"f":
        reader._read_fault()
        check(stream.read() == b"z")
        raise SourceError("rpc_fault")
    result = reader._read_object(marker)
    check(stream.read() == b"z")
    return result


def _amf(raw, spec):
    from pyamf import amf0, amf3
    from .source import SourceError

    class DataOnly:
        depth = 0
        nodes = 0

        def readElement(self):
            self.depth += 1
            self.nodes += 1
            check(self.depth <= spec["depth"]+1 and self.nodes <= spec["nodes"])
            try:
                return super().readElement()
            finally:
                self.depth -= 1

        def getTypeFunc(self, data):
            check(len(data) == 1 and data[0] in self.markers)
            return super().getTypeFunc(data)

    class AMF0(DataOnly, amf0.Decoder):
        markers = {0,1,2,3,5,7,10,12}

        def readBoolean(self):
            value = self.stream.read_uchar()
            check(value in (0,1))
            return bool(value)

        def readObjectAttributes(self, obj):
            fields = {}
            while True:
                key = self.readString()
                if not key and self.stream.peek() == b"\x09":
                    self.stream.read(1)
                    return fields
                check(key not in fields)
                fields[key] = self.readElement()

    class AMF3(DataOnly, amf3.Decoder):
        markers = {1,2,3,4,5,6,9,10}

        def _getClassDefinition(self, ref):
            # Reject externalizable, proxy and named aliases before SDK lookup.
            if ref & 1:
                check(not (ref & 2) and self.stream.peek() == b"\x01"
                      and (ref >> 3) <= spec["nodes"])
            definition = super()._getClassDefinition(ref)
            names = definition.static_properties
            check(len(set(names)) == len(names))
            return definition

    stream = BytesIO(raw)
    version, headers, bodies = unpack(">HHH", stream.read(6))
    check((version, headers, bodies) == (spec["version"], 0, 1))
    def uri():
        n, = unpack(">H", stream.read(2))
        return stream.read(n).decode("utf-8")
    target, response = uri(), uri()
    check(target in ("/1/onResult", "/1/onStatus") and response == "null")
    length, = unpack(">i", stream.read(4))
    body = stream.read()
    check(length in (-1, 1, len(body)))
    if version == 3:
        check(body.startswith(b"\x11"))
        body = body[1:]
        decoder = AMF3(body, strict=True, use_proxies=False)
    else:
        decoder = AMF0(body, strict=True)
    value = decoder.readElement()
    check(decoder.stream.tell() == len(body))
    if target == "/1/onStatus":
        raise SourceError("rpc_fault")
    return value
