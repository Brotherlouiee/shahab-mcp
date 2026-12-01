from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
from io import BytesIO
import warnings
import unittest
from unittest.mock import patch
from xml.etree import ElementTree
from pypdf import PdfWriter
from saman_mcp import server
from saman_mcp.http import FetchResult

ROOT=Path(__file__).resolve().parents[1]
CIRCULAR_HASH="16e3d540d020841d20a1ab723c3bfcbbb9daf619eca4f7dc0f73705b41509ac6"
ANNUAL_HASH="295b892d8370fba9d5d6d73b8ebf5ffc40412a476283d7a1b38c276d448ecd2e"

class V4RssParserTests(unittest.TestCase):
    def test_rss_fields_empty_elements_and_missing_elements(self):
        xml=b"""<rss><channel><item><title>News</title><description>Summary</description><pubDate>Mon, 01 Jan 2026 00:00:00 GMT</pubDate><link>https://www.sb24.com/news/1</link></item><item><title>Empty</title><pubDate/><published>later</published><description/><summary>later summary</summary></item><item><title>Missing</title></item></channel></rss>"""
        with warnings.catch_warnings():
            warnings.simplefilter("error",DeprecationWarning)
            items=server._parse_feed_items(ElementTree.fromstring(xml),"https://www.sb24.com/feed",10)
        self.assertEqual(items[0]["title"],"News")
        self.assertEqual(items[0]["summary"],"Summary")
        self.assertEqual(items[0]["published_at"],"Mon, 01 Jan 2026 00:00:00 GMT")
        self.assertEqual(items[1]["summary"],"")
        self.assertIsNone(items[1]["published_at"])
        self.assertIsNone(items[2]["published_at"])
        self.assertEqual(items[2]["summary"],"")

    def test_atom_summary_updated_and_link(self):
        xml=b"""<feed xmlns='http://www.w3.org/2005/Atom'><entry><title>Atom</title><link href='https://www.sb24.com/news/atom'/><summary>Atom summary</summary><updated>2026-11-28T10:00:00Z</updated></entry></feed>"""
        with warnings.catch_warnings():
            warnings.simplefilter("error",DeprecationWarning)
            items=server._parse_feed_items(ElementTree.fromstring(xml),"https://www.sb24.com/feed",10)
        self.assertEqual(len(items),1)
        self.assertEqual(items[0]["summary"],"Atom summary")
        self.assertEqual(items[0]["published_at"],"2026-11-28T10:00:00Z")
        self.assertEqual(items[0]["source_url"],"https://www.sb24.com/news/atom")

    def test_hash_verified_official_feed_capture(self):
        capture=None
        for meta_path in (ROOT/"evidence"/"raw").glob("*.json"):
            metadata=json.loads(meta_path.read_text(encoding="utf-8"))
            if "/portal/rsspage/" in metadata.get("final_url",""):
                capture=(meta_path,metadata);break
        self.assertIsNotNone(capture,"official captured RSS source is required")
        meta_path,metadata=capture
        raw=meta_path.with_suffix(".body").read_bytes()
        digest=sha256(raw).hexdigest()
        self.assertEqual(digest,metadata["sha256"])
        self.assertEqual(meta_path.stem,digest)
        with warnings.catch_warnings():
            warnings.simplefilter("error",DeprecationWarning)
            items=server._parse_feed_items(ElementTree.fromstring(raw),metadata["final_url"],20)
        self.assertEqual(len(items),9)
        self.assertTrue(all(item["title"] and item["source_url"] for item in items))

class V4PdfQualityTests(unittest.TestCase):
    def _read_bytes(self,raw,document_id,title,max_chars=12000,page_range=None):
        url=f"https://www.sb24.com/test/{document_id}.pdf"
        result=FetchResult(url,url,200,"application/pdf",raw,sha256(raw).hexdigest(),"2026-11-28T13:00:00+00:00","offline",len(raw),0.0)
        old_docs=server.DOCUMENTS
        server.DOCUMENTS={document_id:{"document_id":document_id,"title":title,"download_url":url,"file_format":"application/pdf"}}
        try:
            with patch.object(server,"fetch",return_value=result):
                return server.sb_read_document(document_id,page_range=page_range,max_chars=max_chars)
        finally: server.DOCUMENTS=old_docs

    def _read_capture(self,body_hash,document_id,title,max_chars=12000,page_range=None):
        raw=(ROOT/"evidence"/"raw"/f"{body_hash}.body").read_bytes()
        return self._read_bytes(raw,document_id,title,max_chars,page_range)

    def test_readable_official_pdf_reports_quality_and_raw_hash(self):
        result=self._read_capture(CIRCULAR_HASH,"circular","Circular")
        self.assertEqual(result.status,"ok")
        self.assertEqual(result.data["extraction_quality"],"native_text_extracted")
        self.assertEqual(result.data["page_count"],4)
        self.assertGreater(result.data["total_extracted_characters"],0)
        self.assertEqual(result.data["returned_characters"],len(result.data["content"]))
        self.assertEqual(result.sources[0]["sha256"],CIRCULAR_HASH)
        self.assertFalse(result.data["ocr_available"])

    def test_historical_annual_pdf_text_is_measured_in_current_runtime(self):
        result=self._read_capture(ANNUAL_HASH,"annual","Annual",max_chars=80)
        self.assertEqual(result.status,"ok")
        self.assertEqual(result.data["extraction_quality"],"native_text_extracted")
        self.assertFalse(result.data["ocr_recommended"])
        self.assertTrue(result.data["truncated"])
        self.assertLessEqual(result.data["returned_characters"],80)
        self.assertEqual(result.data["page_count"],115)
        self.assertGreater(result.data["total_extracted_characters"],2300)
        self.assertEqual(result.sources[0]["sha256"],ANNUAL_HASH)

    def test_synthetic_blank_pdf_is_partial_and_recommends_ocr(self):
        writer=PdfWriter();writer.add_blank_page(width=300,height=400);stream=BytesIO();writer.write(stream)
        raw=stream.getvalue()
        result=self._read_bytes(raw,"blank","Blank")
        self.assertEqual(result.status,"partial")
        self.assertEqual(result.data["extraction_quality"],"no_text")
        self.assertTrue(result.data["ocr_recommended"])
        self.assertFalse(result.data["ocr_available"])
        self.assertEqual(result.sources[0]["sha256"],sha256(raw).hexdigest())

    def test_out_of_bounds_page_range_is_rejected(self):
        result=self._read_capture(CIRCULAR_HASH,"circular-range","Circular",page_range="99")
        self.assertEqual(result.status,"error")
        self.assertEqual(result.error["code"],"page_range_out_of_bounds")

if __name__=="__main__":unittest.main(verbosity=2)