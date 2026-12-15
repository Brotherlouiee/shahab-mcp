"""B07.1/R08, RFC 8742 section 2. Literals come from the approved design."""
import unittest

import cbor2
import httpx

from shahab_mcp_core.read_payload import pack, records, unpack
from test_payload import payload_plan
from test_read_flow import exercise, search, SourceError

VECTOR = bytes.fromhex("01 62 68 69 82 f4 f6 42 00 ff")
TYPED = [1, "hi", [False, None], b"\0\xff"]
ROW = bytes.fromhex("a1 64 6e616d65 61 41")
MEDIA = "application/cbor-seq"


class SequenceTests(unittest.TestCase):
    def assert_items(self, items):
        self.assertEqual(items, TYPED)
        self.assertIs(type(items[0]), int)
        self.assertIs(items[2][0], False)
        self.assertIs(items[2][1], None)
        self.assertIs(type(items[3]), bytes)

    def test_golden(self):
        self.assertEqual(pack("cbor-seq", TYPED, {}), VECTOR)
        self.assert_items(unpack("cbor-seq", VECTOR, {}))
        self.assertEqual(pack("cbor-seq", [], {}), b"")
        self.assertEqual(unpack("cbor-seq", b"", {}), [])
        with self.assertRaises(ValueError):
            unpack("cbor", b"", {})
        with self.assertRaises(ValueError):
            pack("cbor-seq", "hi", {})

    def test_split_and_budget(self):
        for i in range(len(VECTOR)+1):
            with self.subTest(offset=i):
                self.assert_items(list(records("cbor-seq", [VECTOR[:i], VECTOR[i:]], len(VECTOR))))
        with self.assertRaises(ValueError):
            list(records("cbor-seq", [VECTOR], len(VECTOR)-1))

    def test_incomplete_fourth(self):
        it = records("cbor-seq", (bytes([b]) for b in VECTOR[:-1]), len(VECTOR))
        self.assertEqual([next(it) for _ in range(3)], TYPED[:3])
        with self.assertRaises(cbor2.CBORDecodeEOF):
            next(it)
        with self.assertRaises(cbor2.CBORDecodeError):
            list(records("cbor-seq", [bytes.fromhex("a201010102")], 5))

    def test_backpressure(self):
        pulls = []
        def stream():
            for b in VECTOR:
                pulls.append(b)
                yield bytes([b])
        it = records("cbor-seq", stream(), len(VECTOR))
        self.assertEqual(next(it), 1)
        self.assertEqual(pulls, [1])
        it.close()
        self.assertEqual(pulls, [1])

    def test_host(self):
        for mode in ("empty", "two", "short", "cancel", "overflow"):
            observed = []
            class Stream(httpx.SyncByteStream):
                def __iter__(self):
                    if mode == "empty":
                        return
                    yield ROW
                    if mode == "cancel":
                        app.client.budget_authority.read_cancel_event.set()
                    yield ROW[:-1] if mode == "short" else ROW
                def close(self):
                    observed.append("closed")

            def change(p):
                rule = payload_plan(p, "cbor-seq", MEDIA, [], decoder=dict(
                    format="cbor-seq", media=MEDIA, options={}))
                rule["resources"]["records"] = 1 if mode == "overflow" else 2

            def respond(req):
                self.assertEqual((req.headers["Content-Type"], req.content), (MEDIA, b""))
                return httpx.Response(200, headers={"Content-Type":MEDIA}, stream=Stream())

            with self.subTest(mode=mode), exercise(respond, change=change) as (app, authority, sent):
                if mode in ("short", "cancel", "overflow"):
                    with self.assertRaises(SourceError) as caught:
                        search(app)
                    if mode != "short":
                        self.assertEqual(caught.exception.code, "cancelled" if mode == "cancel" else "record_limit")
                else:
                    items = [] if mode == "empty" else [{"name":"A"}]*2
                    self.assertEqual(search(app).data["items"], items)
                    self.assertEqual(authority.used, len(items)*len(ROW))
                self.assertEqual(observed, ["closed"])
                self.assertEqual(len(sent), 1)
                self.assertEqual(authority.reserved, 0)
