"""Independent backing-allocation and alias-lifetime assertions."""
import unittest
from shahab_mcp_core.read_resources import R2Budget,BoundedBytes

def budget(cap):
    return R2Budget(dict(codec_input_bytes_total=100,codec_output_bytes_total=100,
                         managed_live_bytes=cap))

class ManagedLifetime(unittest.TestCase):
    def test_growth_reserves_old_and_new_backing(self):
        for cap in (9,10,11):
            with self.subTest(cap=cap):
                b=budget(cap);token=b.activate()
                try:
                    sink=BoundedBytes(100);sink.extend(b"abc")
                    self.assertEqual((b.live,b.peak,sink.data.__alloc__()),(4,4,4))
                    if cap==9:
                        # Geometric 6-byte backing needs 7+4; exact 5-byte
                        # backing needs 6+4, still too large. No mutation.
                        with self.assertRaises(ValueError):sink.extend(b"de")
                        self.assertEqual((len(sink),b.live,b.peak),(3,4,4))
                        self.assertEqual(bytes(sink.data[:3]),b"abc")
                    else:
                        sink.extend(b"de")
                        capacity=6 if cap==10 else 7
                        self.assertEqual((len(sink),b.live,b.peak),(5,capacity,4+capacity))
                        self.assertEqual(bytes(sink.data[:5]),b"abcde")
                    sink.close();self.assertEqual(b.live,0)
                finally:b.close_managed();b.deactivate(token)

    def test_finish_reservation_and_alias_lifetime(self):
        for cap in (9,10,11):
            b=budget(cap);token=b.activate()
            try:
                sink=BoundedBytes(4);sink.extend(b"abcd")
                if cap==9:
                    with self.assertRaises(ValueError):sink.finish()
                    self.assertEqual(b.live,0)
                else:
                    value=sink.finish()
                    self.assertEqual(value,b"abcd")
                    self.assertEqual((b.live,b.peak),(5,10))
                    alias=memoryview(value);del value
                    b.collect_copies();self.assertEqual(b.live,5)
                    alias.release();del alias
                    b.collect_copies();self.assertEqual(b.live,0)
            finally:b.close_managed();b.deactivate(token)

    def test_copy_and_join_lifetime_and_context_isolation(self):
        a,b=budget(10),budget(10)
        token=a.activate()
        try:
            x=a.join_bytes([b"ab",b"cd"])
            self.assertEqual(x,b"abcd")
            self.assertEqual(a.live,5)
            second=b.activate()
            try:
                sink=BoundedBytes(4);sink.extend(b"xy");sink.close()
                self.assertEqual(b.live,0)
                self.assertEqual(a.live,5)
            finally:b.close_managed();b.deactivate(second)
            # Finish with an outstanding external owner must retain charge.
            a.close_managed();self.assertEqual(a.live,5)
            del x;a.collect_copies();self.assertEqual(a.live,0)
            self.assertFalse(a.managed_verified)
        finally:a.deactivate(token)


    def test_retired_backing_keeps_charge_until_external_view_released(self):
        b=budget(100);token=b.activate()
        try:
            sink=BoundedBytes(100);sink.extend(b"abc")
            alias=memoryview(sink.data)
            sink.extend(b"de")
            self.assertEqual(bytes(alias),b"abc")
            self.assertEqual(b.live,11)
            sink.close()
            self.assertEqual(b.live,4)
            alias.release();del alias
            b.collect_copies()
            self.assertEqual(b.live,0)
        finally:b.close_managed();b.deactivate(token)

    def test_native_returned_backing_deduplicates_but_remains_unverified(self):
        b=budget(10)
        value=bytes(bytearray(b"abcd"))
        self.assertIs(b.observe_returned(value,"fixture"),value)
        b.observe_returned(value,"fixture")
        self.assertEqual(b.live,5)
        self.assertFalse(b.managed_verified)
        self.assertIn("fixture returned allocation before Core ownership",b.unverified_paths)
        del value;b.collect_copies()
        self.assertEqual(b.live,0)


    def test_failed_finish_does_not_keep_internal_view_in_traceback(self):
        b=budget(9);token=b.activate()
        try:
            sink=BoundedBytes(4);sink.extend(b"abcd")
            try:
                sink.finish()
            except ValueError as exc:
                # The traceback remains alive here; only an actual external
                # alias may keep the underlying backing charged.
                self.assertIsNotNone(exc.__traceback__)
                self.assertEqual(b.live,0)
                self.assertEqual(b.copies,[])
            else:self.fail("insufficient managed capacity accepted")
        finally:b.close_managed();b.deactivate(token)


    def test_deadline_callback_cancelled_before_return_releases_response(self):
        import weakref
        from shahab_mcp_core.source import _close_at_deadline
        class Response:
            def close(self):raise AssertionError("normal completion must not expire")
        response=Response();ref=weakref.ref(response)
        with _close_at_deadline(response,10,join_on_exit=True) as expired:
            self.assertFalse(expired.is_set())
        del response
        self.assertIsNone(ref())

    def test_receipt_exposes_outstanding_backing_without_refunding(self):
        b=budget(10);token=b.activate()
        try:
            sink=BoundedBytes(4);sink.extend(b"abcd")
            value=sink.finish()
            b.close_managed()
            receipt=b.receipt("r","c")
            self.assertEqual(receipt["managed_open_backings"],[{"origin":"managed finish copy","bytes":5}])
            self.assertEqual(receipt["managed_live_bytes"],5)
            self.assertFalse(receipt["evidence_complete"])
            del value;b.collect_copies()
            self.assertEqual(b.receipt("r","c")["managed_open_backings"],[])
        finally:b.deactivate(token)


    def test_close_reclaims_unreachable_cycle_but_preserves_reachable_alias(self):
        import gc
        b=budget(100);token=b.activate()
        enabled=gc.isenabled();gc.disable()
        try:
            sink=BoundedBytes(8);sink.extend(b"abcd")
            value=sink.finish()
            cycle=[value];cycle.append(cycle)
            del value,cycle
            held=b.copy_bytes(memoryview(b"xyz"))
            self.assertEqual(b.live,9)
            b.close_managed()
            self.assertEqual(b.live,4)
            self.assertEqual(b.receipt("r","c")["managed_open_backings"],[
                {"origin":"managed finish copy","bytes":4}])
            del held;b.collect_copies()
            self.assertEqual(b.live,0)
        finally:
            if enabled:gc.enable()
            b.deactivate(token)

    def test_admitted_borrow_is_not_managed_copy_and_live_copy_blocks(self):
        # Logical ownership witness; real envelope checked in GatedR2.
        b=R2Budget(dict(codec_input_bytes_total=100,codec_output_bytes_total=100,
                        managed_live_bytes=5),admitted_envelope={"run":"r"})
        external=bytes(bytearray(b"outside-owner"))
        self.assertIs(b.observe_returned(external,"native peer"),external)
        self.assertEqual((b.live,b.peak),(0,0))
        direct=b.copy_bytes(memoryview(external)[:4])
        self.assertEqual(b.live,5)
        self.assertIs(b.observe_returned(direct,"native return alias"),direct)
        self.assertEqual(b.live,5)
        with self.assertRaises(ValueError):b.copy_bytes(memoryview(external)[:1])
        b.close_managed()
        self.assertFalse(b.receipt("r","c",outcome="ok")["managed_verified"])
        self.assertEqual(direct,b"outs")
        del direct;b.collect_copies()
        self.assertEqual(b.live,0)
        self.assertEqual(external,b"outside-owner")
        # A separate complete context may settle despite the live borrowed
        # backing in the external owner's scope.
        a=R2Budget(b.policy,admitted_envelope={"run":"r2"})
        a.observe_returned(external,"native peer")
        a.close_managed()
        self.assertTrue(a.receipt("r2","c",outcome="ok")["managed_verified"])

    def test_explicit_fallback_copy_pre_reservation(self):
        # Observable Core copies of third-party backing, distinct from
        # opaque native memory. This is a direct lifetime witness, not a
        # claim about native envelope admission or whole-format coverage.
        import hashlib,json,struct
        import flatbuffers
        from shahab_mcp_core.read_payload import pack_bounded
        from shahab_mcp_core.read_resources import owned_bytes
        row={"q":"سلام"}
        raw=row["q"].encode("utf-8")
        bson_ref=struct.pack("<i",13+len(raw))+b"\x02q\x00"+struct.pack("<i",1+len(raw))+raw+b"\x00\x00"
        schema={"kind":"record","fields":[{"name":"q","type":"text"}]}
        typed=dict(schema=schema,sha256=hashlib.sha256(json.dumps(schema,sort_keys=True,separators=(",",":")).encode()).hexdigest(),depth=3,items=4,bytes=128)
        def flat_ref(force):
            b=flatbuffers.Builder(0);b.ForceDefaults(force)
            offset=b.CreateString(row["q"]);b.StartObject(1)
            b.PrependUOffsetTRelativeSlot(0,offset,0);b.Finish(b.EndObject())
            return bytes(b.Output())
        for kind,opts,reference in (("bson",{},bson_ref),("flatbuffers",{"fields":["q"]},flat_ref(False)),("flatbuffers",typed,flat_ref(True))):
            n=len(reference)
            self.assertEqual(pack_bounded(kind,row,opts,n),reference)
            for cap in (n,n+1):
                with self.subTest(kind=kind,typed="schema" in opts,cap=cap):
                    b=R2Budget(dict(codec_input_bytes_total=100,codec_output_bytes_total=100,managed_live_bytes=cap),admitted_envelope={"fixture":True})
                    token=b.activate()
                    try:
                        if cap==n:
                            with self.assertRaises(ValueError):pack_bounded(kind,row,opts,n)
                            self.assertEqual((b.live,b.peak),(0,0))
                        else:
                            actual=pack_bounded(kind,row,opts,n)
                            self.assertEqual(actual,reference)
                            self.assertIs(owned_bytes(actual),actual)
                            self.assertEqual((b.live,b.peak),(n+1,n+1))
                            alias=memoryview(actual);del actual
                            b.collect_copies();self.assertEqual(b.live,n+1)
                            alias.release();del alias
                            b.collect_copies();self.assertEqual(b.live,0)
                    finally:b.close_managed();b.deactivate(token)

    def test_stream_sequence_direct_backing(self):
        from shahab_mcp_core.read_payload import _SequenceReader,records
        # 2-byte owned mutable backing (+terminator) and its explicit
        # immutable 2-byte finish copy coexist: exact managed peak 6.
        for kind in ("cbor-reader","json-seq"):
            for cap in (5,6):
                with self.subTest(kind=kind,cap=cap):
                    b=R2Budget(dict(codec_input_bytes_total=100,codec_output_bytes_total=100,managed_live_bytes=cap),admitted_envelope={"fixture":True})
                    token=b.activate()
                    try:
                        if kind=="cbor-reader":
                            operation=lambda:_SequenceReader([b"ab"],2).read(2)
                            expected=b"ab"
                        else:
                            operation=lambda:list(records("json-seq",[b"\x1e1\n"],3))
                            expected=[1]
                        if cap==5:
                            with self.assertRaises(ValueError):operation()
                            self.assertLessEqual(b.peak,5)
                        else:
                            result=operation()
                            self.assertEqual(result,expected)
                            self.assertEqual(b.peak,6)
                            if kind=="cbor-reader":self.assertEqual(b.live,3)
                            del result
                        b.collect_copies()
                        self.assertEqual(b.live,0)
                    finally:b.close_managed();b.deactivate(token)
        # Preserve the existing RS/pretty-printed/truncated contract; no new
        # parser rules or count limits. The legacy selector is unchanged.
        self.assertEqual(list(records("json-seq",[b"\x1e{\n",b'"q":1}\n\x1e',b"2\n"],32)),[{"q":1},2])
        with self.assertRaises(ValueError):list(records("json-seq",[b"\x1e1"],2))

    def test_line_and_incremental_multipart_buffers_are_managed(self):
        from shahab_mcp_core.read_payload import iter_json_parts,records
        b=R2Budget(dict(codec_input_bytes_total=10000,codec_output_bytes_total=10000,managed_live_bytes=10000),
                   admitted_envelope={"fixture":True})
        token=b.activate()
        try:
            self.assertEqual(list(records("ndjson",[b'{"v":1}\n'],32)),[{"v":1}])
            opts={"stream_mode":"json-parts-v2","incremental":True,"boundary":"x","part_bytes":128}
            body=b'--x\r\nContent-Type: application/json\r\n\r\n{"v":2}\r\n--x--\r\n'
            self.assertEqual(list(iter_json_parts([body],opts,4)),[{"v":2}])
            self.assertGreater(b.peak,0)
            b.collect_copies()
            self.assertEqual(b.live,0)
        finally:b.close_managed();b.deactivate(token)

    def test_amf_r2_join_copy_is_managed(self):
        from shahab_mcp_core.read_legacy import encode
        for kind,version in (("amf0",0),("amf3",3)):
            spec=dict(method="echo",parameters={"type":"array","items":{"type":"string"}},
                      depth=8,nodes=8,version=version)
            value={"method":"echo","params":["ab"]}
            expected=encode(kind,value,spec)
            n=len(expected)
            for cap in (n,n+1):
                with self.subTest(kind=kind,cap=cap):
                    b=R2Budget(dict(codec_input_bytes_total=100,codec_output_bytes_total=100,
                                    managed_live_bytes=cap),admitted_envelope={"fixture":True})
                    token=b.activate()
                    try:
                        if cap==n:
                            with self.assertRaises(ValueError):encode(kind,value,spec)
                            self.assertEqual((b.live,b.peak,b.copies),(0,0,[]))
                        else:
                            actual=encode(kind,value,spec)
                            self.assertEqual(actual,expected)
                            self.assertEqual((b.live,b.peak),(n+1,n+1))
                            self.assertEqual([x[2] for x in b.copies],["managed join copy"])
                            del actual;b.collect_copies()
                            self.assertEqual(b.live,0)
                            b.close_managed()
                            self.assertTrue(b.managed_verified)
                    finally:b.close_managed();b.deactivate(token)

    def test_http_batch_r2_embedded_body_is_managed(self):
        import hashlib
        from shahab_mcp_core.read_payload import http_batch
        body=b'{"q":1}'
        value=("POST /catalog HTTP/1.1\r\n"
               "Host: alpha.example.test\r\n"
               "Content-Type: application/json\r\n"
               "Content-Length: 7\r\n\r\n"+body.decode("ascii"))
        part=dict(format="text",media="application/http",headers={"Content-ID":"1"},value=value)
        target=dict(id="1",method="POST",host="alpha.example.test",target="/catalog",
                    headers=[["host","alpha.example.test"],["content-type","application/json"],
                             ["content-length","7"]],
                    body_sha256=hashlib.sha256(body).hexdigest(),
                    effect="public_read_only",evidence="bounded unit fixture")
        for cap in (15,16):
            with self.subTest(cap=cap):
                b=R2Budget(dict(codec_input_bytes_total=100,codec_output_bytes_total=100,
                                managed_live_bytes=cap),admitted_envelope={"fixture":True})
                token=b.activate()
                try:
                    if cap==15:
                        with self.assertRaises(ValueError):http_batch([part],[target],limit=len(body))
                        self.assertEqual((b.live,b.peak,b.copies),(0,8,[]))
                    else:
                        self.assertIsNone(http_batch([part],[target],limit=len(body)))
                        b.collect_copies()
                        self.assertEqual((b.live,b.peak),(0,16))
                        self.assertEqual(b.copies,[])
                        b.close_managed()
                        self.assertTrue(b.managed_verified)
                finally:b.close_managed();b.deactivate(token)
