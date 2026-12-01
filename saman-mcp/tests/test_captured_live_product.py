from __future__ import annotations

import json
from pathlib import Path
import unittest

from saman_mcp.service_parser import parse_product_html

ROOT = Path(__file__).resolve().parents[1]


class CapturedLiveProductTests(unittest.TestCase):
    def test_equipment_loan_fields_match_captured_official_page(self) -> None:
        captures = []
        raw_dir = ROOT / "evidence/raw"
        for meta_path in raw_dir.glob("*.json"):
            metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            if metadata.get("final_url") == "https://www.sb24.com/sme/loans/working-capital/equipment-loan":
                captures.append((metadata.get("observed_at", ""), meta_path, metadata))
        self.assertTrue(captures, "a hash-verified official equipment-loan body is required")
        _observed, meta_path, metadata = max(captures, key=lambda item: item[0])
        source = {"sha256": metadata["sha256"]}
        raw_path = meta_path.with_suffix(".body")
        parsed = parse_product_html(raw_path.read_bytes(), url=metadata["final_url"],
                                    observed_at=metadata["observed_at"])[0]
        self.assertEqual(parsed["title"], "تسهیلات تجهیزات و ماشین آلات")
        self.assertEqual(len(parsed["conditions"]), 4)
        self.assertEqual(len(parsed["required_documents"]), 3)
        self.assertTrue(any("ماده 186" in item for item in parsed["required_documents"]))
        self.assertTrue(any("پیش فاکتور" in item for item in parsed["required_documents"]))
        self.assertIsNone(parsed["maximum_amount"], "a financing percentage is not a monetary cap")
        self.assertEqual(parsed["financing_ratio"]["percentage"], 80)
        self.assertIn("80 درصد", parsed["financing_ratio"]["display_text"])
        self.assertTrue(any("3 سال" in item for item in [parsed["repayment_period"]]))
        self.assertIsNone(parsed["rate"])
        self.assertEqual(parsed["source_sha256"], source["sha256"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

