"""Focused candidate tests against independent stdlib byte oracles."""
import gzip
import random
import unittest
import zlib
from urllib.parse import urlencode
from shahab_mcp_core import read_fields, read_wire
from shahab_mcp_core.read_resources import ResourceBudget, BoundedBytes


class ResourceCandidate(unittest.TestCase):
    def form(self, specs, values, encoding, fields, request):
        return read_fields.ordered({"pairs":specs,"charset":encoding},values,{"fields":fields,"request":request})

    def test_reference_charsets_and_exact_boundary(self):
        for encoding,value in [("utf-8","سلام x[]+"*100),("utf-16","سلام x"*100),("utf-32"," x "*100),
                               ("utf-7","日本語"*100),("iso2022_jp","日本語"*100),("hz","中文"*100),
                               ("iso2022_kr","한국"*100),("cp1256","سلام"*100),("ascii"," a+b []"*100),
                               ("utf-16","\u2020"*100),("utf-16",""),("utf-8","a\n\r")]:
            with self.subTest(encoding=encoding,value=value[:10]):
                specs=[{"name":"q","field":"v"},{"name":"e","value":""},{"name":"q","value":"1"},
                       {"name":"o","field":"absent","optional":True}]
                expected=urlencode([("q",value),("e",""),("q","1")],encoding=encoding).encode("ascii")
                self.assertEqual(self.form(specs,{"v":value},encoding,3,len(expected)),expected)
                with self.assertRaisesRegex(ValueError,"invalid_read_contract"):
                    self.form(specs,{"v":value},encoding,3,len(expected)-1)

    def test_large_field_expansion_stops_before_iteration(self):
        class Counted(list):
            seen=0
            def __iter__(self):
                for item in super().__iter__():
                    self.seen+=1
                    yield item
        values=Counted(["x"]*10000)
        with self.assertRaisesRegex(ValueError,"invalid_read_contract"):
            self.form([{"name":"q","field":"v"}],{"v":values},"utf-8",4,100)
        self.assertEqual(values.seen,0)
        self.assertEqual(self.form([{"name":"q","field":"v"}],{"v":["x"]*129},"utf-8",129,515),b"&".join([b"q=x"]*129))

    def test_joins_trim_coordinates_and_larger_body(self):
        specs=[{"name":"x","join":["a","b"],"separator":" "},{"name":"t","field":"c","transform":"trim"},
               {"name":"img","coordinates":[3,4]},{"name":"l","field":"d","lookup":{"a":"b"}},
               {"name":"bool","field":"f","transform":"boolean"},{"name":"n","field":"n","transform":"integer"}]
        values={"a":"日本語"*100,"b":"日本語"*100,"c":"  \t日本語  \n","d":"a","f":True,"n":123}
        expected_pairs=[("x",values["a"]+" "+values["b"]),("t","日本語"),("img.x","3"),("img.y","4"),("l","b"),("bool","true"),("n","123")]
        for enc in ["utf-8","utf-7","iso2022_jp"]:
            with self.subTest(enc=enc):
                expected=urlencode(expected_pairs,encoding=enc).encode("ascii")
                self.assertEqual(self.form(specs,values,enc,7,len(expected)),expected)
                self.assertEqual(read_fields.pairs(specs,values),expected_pairs)
        v="x"*65537
        self.assertEqual(len(self.form([{"name":"q","field":"v"}],{"v":v},"utf-8",1,65539)),65539)
        with self.assertRaises(ValueError):
            self.form([{"name":"q","field":"v"}],{"v":"سلام"*256},"utf-8",4,64)

    def test_precheck_and_cumulative_counters(self):
        b=ResourceBudget({"work":10});b.charge("work",6);b.charge("work",4)
        with self.assertRaises(ValueError): b.charge("work",1)
        self.assertEqual(b.used,{"work":10})
        sink=BoundedBytes(4);sink.extend(b"1234")
        with self.assertRaises(ValueError): sink.extend(b"5")
        self.assertEqual(sink.finish(),b"1234")

    def test_independent_zlib_vectors(self):
        rng=random.Random(7)
        for plain in [b"",b"x",b"a"*100000,rng.randbytes(65537),b"SHAHAB\x00\xff\n"*1000]:
            for code in ["gzip","deflate","raw-deflate"]:
                packed=gzip.compress(plain,mtime=0) if code=="gzip" else zlib.compress(plain,wbits=15 if code=="deflate" else -15)
                with self.subTest(code=code,n=len(plain)):
                    ratio=max(1,len(plain))
                    self.assertEqual(read_wire.decode(packed,[code],len(plain),ratio),plain)
                    if plain:
                        with self.assertRaises((ValueError,zlib.error)):
                            read_wire.decode(packed,[code],len(plain)-1,ratio)
                    for bad in [packed[:-1],packed+b"junk"]:
                        with self.assertRaises((ValueError,zlib.error)):
                            read_wire.decode(bad,[code],len(plain),ratio)

    def test_multimember_stack_and_shared_budget(self):
        plain=b"SHAHAB\x00\xff\n"*4000
        first=gzip.compress(plain[:18000],mtime=0)+gzip.compress(plain[18000:],mtime=0)
        packed=zlib.compress(first)
        expected_total=len(first)+len(plain)
        b=ResourceBudget({"decoded_stage_bytes":expected_total})
        self.assertEqual(read_wire.decode(packed,["gzip","deflate"],len(plain),len(plain),budget=b),plain)
        self.assertEqual(b.used["decoded_stage_bytes"],expected_total)
        self.assertEqual(b.used["decode_input_bytes"],len(packed)+len(first))
        smaller=ResourceBudget({"decoded_stage_bytes":expected_total-1})
        with self.assertRaises(ValueError):
            read_wire.decode(packed,["gzip","deflate"],len(plain),len(plain),budget=smaller)
        self.assertEqual(smaller.used["decoded_stage_bytes"],expected_total-1)
        self.assertEqual(smaller.used["decode_overflow_probe_bytes"],1)
        with self.assertRaises(ValueError):
            read_wire.decode(gzip.compress(b"a",mtime=0),["gzip"],100,100,budget=b)
        self.assertEqual(read_wire.decode(gzip.compress(b"",mtime=0)+gzip.compress(b"",mtime=0),["gzip"],0,1),b"")

    def test_brotli_reference(self):
        import brotli
        plain=b"SHAHAB\x00\xff\n"*4000
        packed=brotli.compress(plain)
        b=ResourceBudget({"decoded_stage_bytes":len(plain)})
        self.assertEqual(read_wire.decode(packed,["br"],len(plain),len(plain),budget=b),plain)
        self.assertEqual(b.used["decoded_stage_bytes"],len(plain))
        with self.assertRaises((ValueError,brotli.error)):
            read_wire.decode(packed,["br"],len(plain)-1,len(plain))

    def test_zstd_reference(self):
        import zstandard as zstd
        plain=b"SHAHAB\x00\xff\n"*4000
        for content_size in (True,False):
            packed=zstd.ZstdCompressor(write_content_size=content_size,write_checksum=True).compress(plain)
            with self.subTest(content_size=content_size):
                b=ResourceBudget({"decoded_stage_bytes":2*len(plain)})
                self.assertEqual(read_wire.decode(packed+packed,["zstd"],2*len(plain),len(plain),budget=b),plain+plain)
                self.assertEqual(b.used["decoded_stage_bytes"],2*len(plain))
                with self.assertRaises((ValueError,zstd.ZstdError)):
                    read_wire.decode(packed+packed,["zstd"],2*len(plain)-1,len(plain))
                for bad in (packed[:-1],packed+b"junk"):
                    with self.assertRaises((ValueError,zstd.ZstdError)):
                        read_wire.decode(bad,["zstd"],len(plain),len(plain))

    def test_checkpoint_interrupts_decoder(self):
        count=0
        def stop():
            nonlocal count
            count+=1
            if count==4: raise RuntimeError("cancelled")
        with self.assertRaisesRegex(RuntimeError,"cancelled"):
            read_wire.decode(gzip.compress(b"a"*1000000),["gzip"],1000000,1000000,checkpoint=stop)
        self.assertEqual(count,4)


if __name__=="__main__":
    unittest.main()
