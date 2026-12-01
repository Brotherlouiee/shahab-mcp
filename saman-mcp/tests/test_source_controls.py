from __future__ import annotations

import unittest

from saman_mcp.http import SourceError, validate_url
from saman_mcp.service_parser import parse_product_html
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


class SourceControlTests(unittest.TestCase):
    def test_reject_non_https_foreign_host_credentials_and_fragment(self) -> None:
        for url in (
            "http://www.sb24.com/", "https://example.com/", "https://user@www.sb24.com/",
            "https://www.sb24.com/#x", "https://www.sb24.com:444/",
        ):
            with self.subTest(url=url), self.assertRaises(SourceError):
                validate_url(url)

    def test_p05_source_is_parseable_and_evidence_is_present(self) -> None:
        html = ROOT / "src/saman_mcp/data/saman-equipment.html"
        metadata = json.loads(html.with_suffix(".json").read_text(encoding="utf-8"))
        result = parse_product_html(html.read_bytes(), url=metadata["url"], observed_at=metadata["time"])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "تسهیلات تجهیزات و ماشین آلات")
        self.assertTrue(result[0]["conditions"])
        self.assertTrue(result[0]["required_documents"])
        self.assertEqual(result[0]["field_status"]["rate"], "not_observed")

    def test_parser_fails_closed_on_missing_product_contract(self) -> None:
        with self.assertRaisesRegex(ValueError, "product_section_changed"):
            parse_product_html(b"<html><body>ordinary page</body></html>",
                               url="https://www.sb24.com/x", observed_at="2026-11-28T00:00:00Z")


if __name__ == "__main__":
    unittest.main(verbosity=2)

