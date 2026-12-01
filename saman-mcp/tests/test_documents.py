from __future__ import annotations

from hashlib import sha256
from io import BytesIO
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
from openpyxl import Workbook

from saman_mcp import server
from saman_mcp.http import FetchResult


class DocumentDiscoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.old_documents = server.DOCUMENTS
        self.old_pages = server.PAGES
        self.old_routes = server.SERVICE_ROUTES
        server.DOCUMENTS = {}
        server.PAGES = {}
        server.SERVICE_ROUTES = {}

    def tearDown(self) -> None:
        server.DOCUMENTS = self.old_documents
        server.PAGES = self.old_pages
        server.SERVICE_ROUTES = self.old_routes

    def test_recognizes_official_query_string_pdf_and_unknown_showfile_id(self) -> None:
        base = "https://www.sb24.com/about/annual-reports"
        html = (b'<html><body><a href="../File/ShowFile.aspx?ID=\n\t'
                b'public-report-id">Annual report</a>'
                b'<a href="/portal/file/?436799/final_edition-000125.pdf">Circular PDF</a>'
                b'<a href="https://unlisted.example/private.pdf">External</a></body></html>')
        links = server._extract_links(BeautifulSoup(html, "html.parser"), base)
        documents = [row for row in links if row["node_type"] == "document"]
        self.assertEqual(len(documents), 2)
        showfile = next(row for row in documents if "ShowFile.aspx" in row["url"])
        pdf = next(row for row in documents if row["title"] == "Circular PDF")
        self.assertEqual(showfile["url"], "https://www.sb24.com/File/ShowFile.aspx?ID=public-report-id")
        self.assertEqual(showfile["content_type"], "application/octet-stream")
        self.assertEqual(pdf["content_type"], "application/pdf")
        self.assertFalse(any("unlisted.example" in row["url"] for row in links))

    def test_file_type_checks_query_filename_and_requires_showfile_id(self) -> None:
        self.assertEqual(server._file_type("https://www.sb24.com/portal/file/?1/report.pdf"), "application/pdf")
        self.assertEqual(server._file_type("https://www.sb24.com/File/ShowFile.aspx?ID=abc"), "application/octet-stream")
        self.assertEqual(server._file_type("https://www.sb24.com/File/ShowFile.aspx"), "text/html")
        self.assertEqual(server._file_type("https://www.sb24.com/news?file=report.pdf"), "text/html")

    def test_service_scan_registers_attachment_and_xlsx_reader_parses_it(self) -> None:
        page_url = "https://www.sb24.com/sme/loans/public-test"
        file_url = "https://www.sb24.com/files/public-terms.xlsx"
        service_id = sha256(("saman\\0" + page_url).encode()).hexdigest()[:24]
        html = (f'<html><head><title>خدمت عمومی</title></head><body><main>'
                f'<a href="{file_url}">شرایط خدمت</a></main></body></html>').encode()
        source = FetchResult(page_url, page_url, 200, "text/html", html,
                             sha256(html).hexdigest(), "2026-11-28T00:00:00+00:00",
                             "live", len(html), 1.0)
        server.SERVICE_ROUTES[service_id] = {"url": page_url, "title": "خدمت عمومی"}
        book = Workbook()
        sheet = book.active
        sheet.title = "شرایط"
        sheet.append(["عنوان", "مقدار"])
        sheet.append(["سقف", 0])
        sheet.append(["یادداشت", None])
        buf = BytesIO(); book.save(buf); book.close()
        xlsx = buf.getvalue()
        file_result = FetchResult(file_url, file_url, 200,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", xlsx,
            sha256(xlsx).hexdigest(), "2026-11-28T00:00:01+00:00", "live", len(xlsx), 1.0)
        with patch.object(server, "_offline_mode", return_value=True), \
             patch.object(server, "_fetch_html", return_value=(source, BeautifulSoup(html, "html.parser"))), \
             patch.object(server, "_persist_registry"):
            listed = server.sb_documents(service_id=service_id)
        self.assertEqual(listed.status, "ok")
        self.assertEqual(len(listed.data["documents"]), 1)
        doc = listed.data["documents"][0]
        self.assertEqual(doc["related_service_id"], service_id)
        self.assertEqual(doc["related_page_id"], server._id(page_url))
        self.assertEqual(doc["category_id"], "services")
        with patch.object(server, "fetch", return_value=file_result):
            read = server.sb_read_document(doc["document_id"])
        self.assertEqual(read.status, "ok")
        self.assertEqual(read.data["sheet_names"], ["شرایط"])
        self.assertEqual(read.data["tables"][0]["rows"], [["عنوان", "مقدار"], ["سقف", "0"], ["یادداشت", None]])
        self.assertEqual(read.sources[0]["sha256"], file_result.sha256)


if __name__ == "__main__":
    unittest.main(verbosity=2)
