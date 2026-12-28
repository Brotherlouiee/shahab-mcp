"""Offline replay of two public-content extraction failures from PR24-B."""
import json
from pathlib import Path
import tempfile
import unittest

import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.parsers import parse_contact_channels, parse_document


class PublicContentRegressionTests(unittest.TestCase):
    def exercise(self, route, html, action):
        with tempfile.TemporaryDirectory() as td:
            base = "https://sample.example.org"
            seed = base + "/index"
            csv = base + "/portal/file/?103/data.csv"
            seen = []
            def fixture(req):
                url = str(req.url)
                self.assertEqual(req.method, "GET")
                self.assertIn(url, (seed, csv))
                seen.append(url)
                if url == seed:
                    return httpx.Response(200, content=html.encode("utf-8"),
                        headers={"content-type":"text/html; charset=utf-8"})
                return httpx.Response(200, content=b"label,value\none,1\n",
                    headers={"content-type":"text/csv"})
            path = Path(td)/"bank.json"
            path.write_text(json.dumps(dict(bank_id="sample", bank_name="Sample",
                tool_prefix="sample", official_domains=["sample.example.org"],
                base_url=base+"/", source_routes={route:[seed]},
                category_routes={route:[seed]},
                runtime=dict(cache_ttl_seconds=0,max_redirects=0))), encoding="utf-8")
            profile = load_profile(path)
            client = SourceClient(profile, transport=httpx.MockTransport(fixture))
            try:
                adapter=GenericBankAdapter(profile, client=client)
                action(adapter, base, seed, csv, seen)
            finally:
                client.close()

    def test_query_filename_candidates(self):
        html = """<html><head><title>Documents</title></head><body>
          <a href="/portal/file/?101/notice.pdf">First</a>
          <a href="/portal/file/?102/notice%20two.PDF">Second</a>
          <a href="/portal/file/?103/data.csv">Data</a>
          <a href="/native.pdf">Ordinary file</a>
          <a href="/redirect/?next=not-a-file.pdf">Redirect</a>
          <a href="/portal/file/?103/data.csv&amp;other=1">Extra query</a>
          <a href="/portal/file/?104/program.exe">Unknown executable</a>
          <a href="https://external.example.org/portal/file/?105/notice.pdf">External</a>
          </body></html>"""
        def action(adapter, base, seed, csv, seen):
            result=adapter.call("documents",{})
            self.assertEqual(result.status,"ok",result)
            rows=result.data["items"]
            expected={base+"/portal/file/?101/notice.pdf": "pdf",
                      base+"/portal/file/?102/notice%20two.PDF": "pdf",
                      csv:"csv",base+"/native.pdf":"pdf"}
            self.assertEqual({r["url"]:r["claimed_document_type"] for r in rows},
                             expected,"bare query filename candidates must be discovered")
            self.assertEqual(len({r["document_id"] for r in rows}),len(expected))
            self.assertEqual(seen,[seed],"discovery must not fetch document destinations")
            self.assertTrue(all(r["verification_status"]=="unverified_candidate"
                                and r["source_url"]==seed
                                and len(r["source_sha256"])==64 for r in rows))
            selected=next(r for r in rows if r["url"]==csv)
            read=adapter.call("read_document",{"document_id":selected["document_id"]})
            self.assertEqual(read.status,"ok",read)
            self.assertEqual(read.data["document_type"],"csv")
            self.assertEqual(read.data["rows"],[["label","value"],["one","1"]])
            self.assertEqual(read.data["document_id"],selected["document_id"])
            self.assertEqual(seen,[seed,csv],"only selected observed document may be requested")
        self.exercise("documents",html,action)

    def test_labeled_short_contact(self):
        html="""<html><body><main>اطلاعات عمومی</main><footer>
        مرکز نمونه ارتباط ۰۲۱-۶۴۲۲ ثبت پیشنهاد
        شماره پرونده 021-1234
        <script>مرکز نمونه ارتباط 021-5555</script>
        </footer></body></html>"""
        def action(adapter,base,seed,csv,seen):
            result=adapter.call("contact",{})
            self.assertEqual(result.status,"ok","explicitly labeled short contact must be discovered")
            rows=result.data["items"]
            short=[r for r in rows if r["value"]=="021-6422"]
            self.assertEqual(len(short),1)
            self.assertEqual(short[0]["channel_type"],"phone")
            self.assertEqual(short[0]["label"],"مرکز نمونه ارتباط")
            self.assertEqual(short[0]["source_url"],seed)
            self.assertEqual(len(short[0]["source_sha256"]),64)
            self.assertEqual(seen,[seed])
            self.assertFalse(any(r["value"] in ("021-1234","021-5555") for r in rows))
        self.exercise("contact",html,action)

    def test_negative_short_contact_labels(self):
        html="""<html><body>
          شماره پرونده 021-1234؛ شماره تلفن 021-7777؛
          مرکز نمونه ارتباط 021-8888-1234؛
          <a href="tel:02112345678">Telephone</a>
        </body></html>"""
        rows=parse_contact_channels(html.encode("utf-8"))
        self.assertIn("02112345678",{r["value"] for r in rows})
        self.assertFalse(any(r["value"] in ("021-1234","021-7777","021-8888") for r in rows))

    def test_file_type_mismatch_is_rejected(self):
        from shahab_mcp_core.parsers import document_url_claim
        self.assertEqual(document_url_claim("https://sample.example.org/portal/file/?101/test.pdf"),"pdf")
        self.assertEqual(document_url_claim("https://sample.example.org/files/test.pdf?x=1"),"pdf")
        self.assertIsNone(document_url_claim("https://sample.example.org/portal/file/?next=file.pdf"))
        self.assertIsNone(document_url_claim("https://sample.example.org/portal/file/?101/file.pdf&x=1"))
        with self.assertRaisesRegex(ValueError,"document_type_mismatch"):
            parse_document(b"<html>not a PDF</html>",
                url="https://sample.example.org/portal/file/?101/test.pdf",content_type="application/pdf")
        with self.assertRaisesRegex(ValueError,"document_claim_mismatch"):
            parse_document(b"data",url="https://sample.example.org/portal/file/?101/test.pdf",
                           content_type="text/plain",claimed_type="txt")


if __name__=="__main__":
    unittest.main()
