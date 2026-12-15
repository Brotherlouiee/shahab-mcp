"""Closed v2 public-read codecs. Only the trusted host supplies the schema."""
import json
import math
import re
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

_MAX = 65536
_MISSING = object()
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9._-]{0,95}")
_URI = re.compile(r"(?:urn:|https?://)[A-Za-z0-9._:/#-]{1,256}")
_XI = "http://www.w3.org/2001/XInclude"
_SOAP = {"soap11": "http://schemas.xmlsoap.org/soap/envelope/",
         "soap12": "http://www.w3.org/2003/05/soap-envelope"}


def _require(condition):
    if not condition:
        raise ValueError("invalid_read_contract")


def _number(v):
    return type(v) is int and -(2**63) <= v < 2**63 or type(v) is float and math.isfinite(v)


def strict_loads(data: bytes, *, exact_decimal=False):
    """Parse UTF-8 only, without silently collapsing duplicates or non-finite numbers."""
    def unique(pairs):
        obj = dict(pairs)
        _require(len(obj) == len(pairs))
        return obj

    def finite(text):
        if exact_decimal:
            from decimal import Decimal
            number = Decimal(text)
            _require(number.is_finite())
            return number
        value = float(text)
        _require(math.isfinite(value))
        return value

    _require(type(data) is bytes and len(data) <= 20_000_000)
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                          parse_constant=finite, parse_float=finite)
    except (ValueError, RecursionError):
        pass
    raise ValueError("invalid_read_json")


class _Tree(ET.TreeBuilder):
    depth = count = 0

    def doctype(self, *args):
        raise ValueError("forbidden_doctype")

    def start(self, tag, attrs):
        self.depth += 1
        self.count += 1
        _require(self.depth <= 32 and self.count <= 20000 and not tag.startswith("{" + _XI + "}"))
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)


def safe_xml(data: bytes):
    _require(type(data) is bytes and len(data) <= 20_000_000)
    try:
        # The XML parser, not a forced UTF-8 conversion, interprets the BOM and
        # XML encoding declaration. The same DTD/XInclude/depth guards apply.
        return ET.fromstring(data, parser=ET.XMLParser(target=_Tree()))
    except (ET.ParseError, ValueError, LookupError):
        pass
    raise ValueError("invalid_read_xml")


def _validate(rule, value, kind, budget, depth=0):
    """Validate absent properties and empty arrays too, rejecting unknown keywords."""
    budget[0] -= 1
    _require(depth <= 12 and budget[0] >= 0 and type(rule) is dict)
    t = rule.get("type")
    present = value is not _MISSING
    if t == "object":
        _require((not depth or kind == "json") and rule.get("additionalProperties") is False
                 and rule.keys() <= {"type", "properties", "additionalProperties", "required"})
        props, required = rule.get("properties"), rule.get("required", [])
        _require(type(props) is dict and len(props) <= 128 and type(required) is list
                 and len(required) <= len(props) and all(type(k) is str for k in required)
                 and len(set(required)) == len(required) and set(required) <= props.keys())
        if present:
            _require(type(value) is dict and set(required) <= value.keys() <= props.keys())
        for key, sub in props.items():
            _require(type(key) is str and 0 < len(key) <= 128)
            if kind in ("form", "multipart"):
                _require(re.fullmatch(r"[a-zA-Z0-9_.\[\]-]+", key))
            elif kind != "json":
                _require(_NAME.fullmatch(key))
            _validate(sub, value.get(key, _MISSING) if present else _MISSING, kind, budget, depth+1)
        return
    if t == "array":
        _require((kind == "json" or depth == 1) and rule.keys() <= {"type", "items", "maxItems", "minItems"})
        lo, hi = rule.get("minItems", 0), rule.get("maxItems", 64)
        _require(type(lo) is type(hi) is int and 0 <= lo <= hi <= 128)
        if present:
            _require(type(value) is list and lo <= len(value) <= hi)
        for item in value if present and value else [_MISSING]:
            _validate(rule.get("items"), item, kind, budget, depth+1)
        return
    _require(t == "string" or kind == "json" and t in ("integer", "number", "boolean", "null"))
    allowed = {"type", "enum"}
    if t == "string":
        allowed.update(("minLength", "maxLength"))
        lo, hi = rule.get("minLength", 0), rule.get("maxLength", 4096)
        _require(type(lo) is type(hi) is int and 0 <= lo <= hi <= _MAX)
    if t in ("integer", "number"):
        allowed.update(("minimum", "maximum"))
        lo, hi = rule.get("minimum", -1.7976931348623157e308), rule.get("maximum", 1.7976931348623157e308)
        _require(_number(lo) and _number(hi) and lo <= hi)
    _require(rule.keys() <= allowed)
    options = rule.get("enum", [])
    _require(type(options) is list and len(options) <= 128 and ("enum" not in rule or options))
    for v in options + ([value] if present else []):
        if t == "string":
            _require(type(v) is str and lo <= len(v) <= hi)
            v.encode("utf-8")
        elif t == "boolean":
            _require(type(v) is bool)
        elif t == "null":
            _require(v is None)
        else:
            _require(_number(v) and (t == "number" or type(v) is int) and lo <= v <= hi)
    _require(not present or not options or value in options)


def _xml(codec, pairs):
    kind, op, ns = codec["kind"], codec["operation"], codec["namespace"]
    _require(_NAME.fullmatch(op) and _URI.fullmatch(ns) and ns not in (_XI, *_SOAP.values()))
    headers = {}
    root = ET.Element(op, xmlns=ns)
    for name, value in pairs:
        ET.SubElement(root, name).text = value
    mime = "application/xml; charset=utf-8"
    if kind in _SOAP:
        action = codec["action"]
        _require(_URI.fullmatch(action))
        envelope = ET.Element("s:Envelope", {"xmlns:s": _SOAP[kind]})
        ET.SubElement(envelope, "s:Body").append(root)
        root = envelope
        if kind == "soap11":
            mime = "text/xml; charset=utf-8"
            headers["SOAPAction"] = f'"{action}"'
        else:
            mime = f'application/soap+xml; charset=utf-8; action="{action}"'
    body = ET.tostring(root, encoding="utf-8", xml_declaration=False)
    safe_xml(body)
    return body, mime, headers


def _encode(codec, values):
    _require(type(codec) is dict and type(values) is dict)
    kind = codec["kind"]
    keys = {"kind", "schema"}
    if kind == "multipart":
        keys.add("boundary")
    elif kind in ("xml", *_SOAP):
        keys.update(("operation", "namespace"))
        if kind in _SOAP:
            keys.add("action")
    else:
        _require(kind in ("json", "form"))
    _require(codec.keys() == keys and codec["schema"]["type"] == "object")
    _validate(codec["schema"], values, kind, [1024])
    if kind == "json":
        return json.dumps(values, ensure_ascii=False, sort_keys=True, allow_nan=False,
                          separators=(",", ":")).encode(), "application/json", {}
    pairs = [(k, v) for k in codec["schema"]["properties"] if k in values
             for v in (values[k] if type(values[k]) is list else [values[k]])]
    _require(0 < len(pairs) <= 128)
    if kind == "form":
        return urlencode(pairs).encode("ascii"), "application/x-www-form-urlencoded", {}
    if kind == "multipart":
        boundary = codec["boundary"]
        _require(re.fullmatch(r"[A-Za-z0-9_-]{12,70}", boundary))
        parts = []
        for name, value in pairs:
            _require(boundary not in value and boundary not in name
                     and not re.search(r"[\x00-\x1f\x7f/\\]", value)
                     and not re.match(r"(?i)(?:[a-z]:|file:|~)", value))
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n')
        body = ("".join(parts) + f"--{boundary}--\r\n").encode()
        return body, f"multipart/form-data; boundary={boundary}", {}
    return _xml(codec, pairs)


def encode_read(codec: dict, values: dict) -> tuple[bytes, str, dict]:
    """Encode validated semantic values once. Never open a file or parse raw request XML."""
    try:
        result = _encode(codec, values)
        _require(1 <= len(result[0]) <= _MAX)
        return result
    except (ValueError, KeyError, TypeError, RecursionError):
        pass
    raise ValueError("invalid_read_contract")
