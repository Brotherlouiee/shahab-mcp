"""AC11 bounded response extraction, using synthetic FetchResult bodies."""
import unittest
from hashlib import sha256

from shahab_mcp_core.source import FetchResult
from shahab_mcp_core.read_result import extract_result


def parse(mime, data, status=200):
    url = "https://fixture.example/search"
    result = FetchResult(url, url, status, mime, None, data, sha256(data).hexdigest(),
                         "2026-01-01T00:00:00Z", "live", len(data), 0, method="POST")
    return extract_result(result, ["fixture.example"])


class ReadResultTests(unittest.TestCase):
    def test_json(self):
        mime = "application/json"
        data = b'{"items":[{"name":"a","secret":"removed"}],"next":2}'
        self.assertEqual(parse(mime, data), ("ok", [{"name": "a"}], 2))
        self.assertEqual(parse(mime, b'{"items":[],"next":3}'), ("not_found", [], None))
        self.assertEqual(parse(mime, b'{"items":[{"secret":"removed"}]}'), ("partial", [], None))
        for bad in (b'{', b'{"items":1}', b'{"error":1,"items":[]}', b'{"items":[1]}',
                    b'{"items":[{"name":{"hidden":1}}]}', b'{"items":[{"id":2}],"next":true}'):
            self.assertEqual(parse(mime, bad), ("error", [], None))

    def test_table_and_form(self):
        table = b'<table><tr><th>Code</th></tr><tr><td>0012</td></tr></table>'
        for doc in (table, b'<html><body>' + table + b'</body></html>'):
            self.assertEqual(parse("text/html", doc), ("ok", [{"code": "0012"}], None))
        for doc in (b'<form><input type="hidden" name="token"></form>', table.replace(b'th>', b'td>')):
            self.assertEqual(parse("text/html", doc), ("partial", [], None))

    def test_xml_and_soap(self):
        result = b'<results><item><name>Alpha</name></item></results>'
        envelope = b'<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"><s:Body>%s</s:Body></s:Envelope>'
        for mime, data in (("application/xml", result), ("application/soap+xml", envelope % result)):
            self.assertEqual(parse(mime, data), ("ok", [{"name": "Alpha"}], None))
        self.assertEqual(parse("text/xml", b"<items/>"), ("not_found", [], None))
        for bad in (envelope % b'<s:Fault/>', b'<error/>', b'<items>', b'<!DOCTYPE a><items/>'):
            self.assertEqual(parse("text/xml", bad), ("error", [], None))

    def test_text_mime_and_http(self):
        self.assertEqual(parse("text/plain", b"sample"), ("ok", [{"text": "sample"}], None))
        self.assertEqual(parse("text/plain", b"sample", 500), ("error", [], None))
        self.assertEqual(parse("image/png", b'{"items":[]}'), ("error", [], None))
