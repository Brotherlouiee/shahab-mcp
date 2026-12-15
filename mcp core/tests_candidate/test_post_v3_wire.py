"""A05.1 and A05.5. RFC 1952 section 2.2, RFC 9110 sections 5.6.1 and 8.4."""
import gzip
import unittest
import zlib

import httpx

from shahab_mcp_core.read_wire import decode
from test_wire import DATA, SourceError, exercise, payload_plan, search


def members(*parts):
    return b"".join(gzip.compress(part, mtime=0) for part in parts)


class MemberTests(unittest.TestCase):
    def test_exact_limit(self):
        packed = members(b"", DATA[:12], DATA[12:], b"")
        self.assertEqual(decode(packed, ["gzip"], len(DATA), 100), DATA)
        with self.assertRaises(ValueError):
            decode(packed, ["gzip"], len(DATA)-1, 100)

    def test_cumulative_ratio(self):
        packed = members(b"a"*80, b"b"*80)
        self.assertLess(80, len(packed)*2)
        self.assertLess(len(packed)*2, 160)
        with self.assertRaises(ValueError):
            decode(packed, ["gzip"], 4096, 2)

    def test_invalid_suffix(self):
        valid = members(DATA)
        for suffix in (b"junk", valid[:-1], valid[:-8] + bytes(8)):
            with self.subTest(suffix=suffix.hex()), self.assertRaises((ValueError, zlib.error)):
                decode(valid+suffix, ["gzip"], 4096, 100)

    def test_host_stack(self):
        def configure(plan):
            step = payload_plan(plan, "json", "application/json", {})["steps"][0]
            step["wire"] = dict(version="1.1", request=[], response=["deflate","gzip"],
                                raw_limit=4096, ratio=100)

        compressed = zlib.compress(DATA)
        packed = members(compressed[:3], compressed[3:])
        for encoding, body, valid in (
            ("deflate, gzip", packed, True),
            ("Deflate,\tGZIP", packed, True),
            ("gzip, deflate", packed, False),
            ("deflate, gzip", packed[:-1], False),
        ):
            def respond(req):
                return httpx.Response(200, headers={"Content-Type":"application/json",
                                                     "Content-Encoding":encoding},
                                      stream=httpx.ByteStream(body))
            with self.subTest(encoding=encoding, valid=valid), exercise(
                    respond, change=configure) as (app, host, sent):
                if valid:
                    self.assertEqual(search(app).status, "ok")
                    self.assertEqual(host.used, len(DATA))
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                self.assertEqual(host.reserved, 0)
                self.assertEqual(len(sent), 1)
