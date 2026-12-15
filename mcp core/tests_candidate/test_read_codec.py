"""AC02–05. Exact bytes at the interface between host grants and transport."""
import unittest
from urllib.parse import parse_qsl

from shahab_mcp_core.read_codec import encode_read, safe_xml, strict_loads


def contract(kind, **fields):
    result = {"kind": kind, "schema": {"type": "object", "additionalProperties": False,
                                       "properties": fields, "required": list(fields)}}
    if kind == "multipart":
        result["boundary"] = "ReadBoundary_012"
    if kind in ("xml", "soap11", "soap12"):
        result.update(namespace="urn:test", operation="Search")
        if kind != "xml":
            result["action"] = "urn:test:Search"
    return result


STRING = {"type": "string"}
REPEAT = {"type": "array", "items": STRING, "minItems": 1, "maxItems": 2}


class ReadCodecTests(unittest.TestCase):
    def test_json_nested(self):
        obj = contract("json", code={"type": "integer", "minimum": 1},
                       n={"type": "number"}, active={"type": "boolean"}, v={"type": "null"})
        spec = contract("json", rows={"type": "array", "items": obj["schema"]})
        row = dict(code=12, n=0.25, active=True, v=None)
        wire = b'{"rows":[{"active":true,"code":12,"n":0.25,"v":null}]}'
        self.assertEqual(encode_read(spec, {"rows": [row]}), (wire, "application/json", {}))
        self.assertEqual(strict_loads(wire), {"rows": [row]})
        for patch in (dict(code=True), dict(code=-1), dict(extra=2), dict(n=float("inf")),
                      dict(n=float("nan")), dict(v="null"), dict(active=1)):
            with self.assertRaises(ValueError):
                encode_read(spec, {"rows": [row | patch]})
        for data in (b'{"q":{"a":1,"a":2}}', b'NaN', b'Infinity', b'1e9999', b'"\xff"'):
            with self.assertRaises(ValueError):
                strict_loads(data)

    def test_closed_schema_and_bounds(self):
        schema = contract("json", q=STRING)["schema"]
        for bad in (dict(additionalProperties=True), dict(extra=True), dict(required=["unknown"]),
                    dict(properties={"q": STRING, "absent": {"type": "invalid"}})):
            with self.assertRaises(ValueError):
                encode_read({"kind": "json", "schema": schema | bad}, {"q": ""})
        for kind in ("json", "multipart", "form", "xml", "soap11", "soap12"):
            spec = contract(kind, q=STRING | {"maxLength": 65536})
            for values in ({"q": "x"*65536}, {"q": "a", "z": 1}, {}, {"q": b"file"}):
                with self.assertRaises(ValueError):
                    encode_read(spec, values)
            with self.assertRaises(ValueError):
                encode_read(spec | {"headers": {}}, {"q": "a"})
        nested = STRING
        for _ in range(14):
            nested = {"type": "array", "items": nested}
        with self.assertRaises(ValueError):
            encode_read(contract("json", q=nested), {"q": []})

    def test_form_wire(self):
        spec = contract("form", **{"q[]": REPEAT, "code": STRING, "empty": STRING, "absent": STRING})
        spec["schema"]["required"].remove("absent")
        values = {"code": "0012", "empty": "", "q[]": ["آ +%&=", "%20"]}
        wire = b"q%5B%5D=%D8%A2+%2B%25%26%3D&q%5B%5D=%2520&code=0012&empty="
        self.assertEqual(encode_read(spec, values), (wire, "application/x-www-form-urlencoded", {}))
        self.assertEqual(parse_qsl(wire.decode(), keep_blank_values=True),
                         [("q[]", "آ +%&="), ("q[]", "%20"), ("code", "0012"), ("empty", "")])
        for bad in (["x"]*3, [], "x", [1]):
            with self.assertRaises(ValueError):
                encode_read(spec, values | {"q[]": bad})

    def test_multipart_wire(self):
        spec = contract("multipart", q=REPEAT)
        prefix = '--ReadBoundary_012\r\nContent-Disposition: form-data; name="q"\r\n\r\n'
        wire = (prefix + "شهر\r\n" + prefix + "0012\r\n--ReadBoundary_012--\r\n").encode()
        self.assertEqual(encode_read(spec, {"q": ["شهر", "0012"]}),
                         (wire, "multipart/form-data; boundary=ReadBoundary_012", {}))
        for bad in ("ReadBoundary_012", "x\r\nHeader: y", "/tmp/file", "../file", r"C:\file", {"filename": "x"}):
            with self.assertRaises(ValueError):
                encode_read(spec, {"q": [bad]})
        with self.assertRaises(ValueError):
            encode_read(spec | {"boundary": "ReadBoundary_012\r"}, {"q": ["x"]})
        key = 'q"; filename="file'
        with self.assertRaises(ValueError):
            encode_read(contract("multipart", **{key: STRING}), {key: "x"})

    def test_xml_wire_and_soap(self):
        inner = '<Search xmlns="urn:test"><q>&lt;آ&amp;&gt;</q><q>2</q></Search>'
        for kind, ns, mime, headers in (
            ("xml", "", "application/xml; charset=utf-8", {}),
            ("soap11", "http://schemas.xmlsoap.org/soap/envelope/", "text/xml; charset=utf-8",
             {"SOAPAction": '"urn:test:Search"'}),
            ("soap12", "http://www.w3.org/2003/05/soap-envelope",
             'application/soap+xml; charset=utf-8; action="urn:test:Search"', {}),
        ):
            spec = contract(kind, q=REPEAT)
            values = {"q": ["<آ&>", "2"]}
            wire = f'<s:Envelope xmlns:s="{ns}"><s:Body>{inner}</s:Body></s:Envelope>' if ns else inner
            self.assertEqual(encode_read(spec, values), (wire.encode(), mime, headers))
            self.assertEqual(safe_xml(wire.encode()).find(".//{urn:test}q").text, "<آ&>")
            for bad in (dict(operation="a:b"), dict(namespace="http://www.w3.org/2001/XInclude"),
                        dict(action="urn:bad\r\n"), dict(operation="Search><Extra")):
                with self.assertRaises(ValueError):
                    encode_read(spec | bad, values)
            with self.assertRaises(ValueError):
                encode_read(spec, b"<raw/>")

    def test_xml_rejections(self):
        for bad in (b'<!DOCTYPE a><a/>',
                    b'<!DOCTYPE a [<!ENTITY x SYSTEM "file:///unread">]><a>&x;</a>',
                    b'<include xmlns="http://www.w3.org/2001/XInclude"/>',
                    b'<a>'*33 + b'</a>'*33, b'<a>\0</a>', b'<a>'):
            with self.assertRaises(ValueError):
                safe_xml(bad)
