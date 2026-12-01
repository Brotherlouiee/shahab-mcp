from __future__ import annotations

import json
from pathlib import Path
import unittest

from saman_mcp.service_parser import parse_product_html

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "evidence" / "raw"


def captured(url: str) -> dict:
    for metadata_path in RAW.glob("*.json"):
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("final_url") == url:
            body_path = metadata_path.with_suffix(".body")
            product = parse_product_html(body_path.read_bytes(), url=url,
                                         observed_at=metadata["observed_at"])[0]
            return product
    raise AssertionError(f"no captured official HTML for {url}")


class ProductFamilyTests(unittest.TestCase):
    def test_distinct_official_service_templates_preserve_identity_and_field_status(self) -> None:
        cases = [
            ("https://www.sb24.com/sme/loans/working-capital/equipment-loan", "تسهیلات تجهیزات", "financing_ratio"),
            ("https://www.sb24.com/loans/credit-loans/credit-card-university-members", "کارت اعتباری", "repayment_period"),
            ("https://www.sb24.com/sme/loans/working-capital/loan", "تسهیلات سرمایه گردش", "conditions"),
            ("https://www.sb24.com/sme/loans/working-capital/credit-line-loan", "خط اعتباری", "maximum_amount"),
            ("https://www.sb24.com/sme/loans/special-plans/hospital-loan", "وام بیمارستان", "conditions"),
        ]
        for url, title_fragment, verified_field in cases:
            with self.subTest(url=url):
                product = captured(url)
                self.assertIn(title_fragment, product["title"])
                self.assertEqual(product["source_url"], url)
                self.assertEqual(product["field_status"][verified_field], "verified")
                self.assertEqual(len(product["source_sha256"]), 64)
        equipment = captured(cases[0][0])
        self.assertEqual(equipment["financing_ratio"]["percentage"], 80)
        self.assertIsNone(equipment["maximum_amount"])
        self.assertEqual(equipment["field_evidence"]["conditions"]["source_url"], cases[0][0])
        self.assertEqual(equipment["field_evidence"]["conditions"]["source_sha256"], equipment["source_sha256"])
        self.assertEqual(len(equipment["field_evidence"]["documents"]["value"]), 3)
        line = captured(cases[3][0])
        self.assertEqual(line["maximum_amount"]["amount"], 50_000_000_000)
        self.assertEqual(line["maximum_amount"]["currency"], "IRR")
        self.assertEqual(line["financing_ratio"]["percentage"], 80)
        working_capital = captured(cases[2][0])
        self.assertIsNone(working_capital["rate"], "a reference to CBI rates is not a numeric loan rate")
        self.assertIn("بانک مرکزی", working_capital["rate_terms"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
