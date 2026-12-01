from __future__ import annotations

import json
from pathlib import Path
import unittest

from saman_mcp.service_catalog import parse_service_index_cards

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "evidence" / "raw"


def parse_captured(url: str) -> list[dict]:
    for metadata_path in RAW.glob("*.json"):
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("final_url") == url:
            body = metadata_path.with_suffix(".body").read_bytes()
            return parse_service_index_cards(
                body, source_url=url, observed_at=metadata["observed_at"])
    raise AssertionError(f"no captured source for {url}")


class ServiceCatalogParserTests(unittest.TestCase):
    def test_extracts_cards_from_distinct_official_service_families(self) -> None:
        expected = {
            "https://www.sb24.com/deposit": 4,
            "https://www.sb24.com/guarantee": 1,
            "https://www.sb24.com/saving": 3,
            "https://www.sb24.com/insurance": 2,
            "https://www.sb24.com/e-services": 5,
            "https://www.sb24.com/deposit/deposit-services": 2,
            "https://www.sb24.com/sme/loans/working-capital": 7,
            "https://www.sb24.com/top-clients/loans/personal-loans": 1,
        }
        for url, count in expected.items():
            with self.subTest(url=url):
                rows = parse_captured(url)
                self.assertEqual(len(rows), count)
                self.assertTrue(all(row["source_index_url"] == url for row in rows))
                self.assertTrue(all(len(row["source_sha256"]) == 64 for row in rows))
                self.assertTrue(all(row["title"] and row["completeness"] == "link_only" for row in rows))
                self.assertEqual(len({row["service_id"] for row in rows}), count)

    def test_loan_root_cross_link_is_not_misclassified_as_a_loan_product(self) -> None:
        rows = parse_captured("https://www.sb24.com/loans")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source_family_id"], "loans")
        self.assertEqual(rows[0]["family_id"], "guarantees")
        self.assertEqual(rows[0]["service_type"], "official_index")

    def test_page_detail_links_are_not_renamed_as_products(self) -> None:
        rows = parse_captured("https://www.sb24.com/deposit")
        self.assertEqual({row["service_type"] for row in rows}, {"official_index"})
        expected_families = {
            "/deposit/deposit-services": "deposit_services",
            "/deposit/short-term": "deposits",
            "/deposit/long-term": "deposits",
            "/deposit/free-interest": "deposits",
        }
        by_path = {row["source_url"].removeprefix("https://www.sb24.com"): row["family_id"] for row in rows}
        self.assertEqual(by_path, expected_families)

    def test_payment_cards_are_listed_without_fetching_unverified_destinations(self) -> None:
        rows = parse_captured("https://www.sb24.com/e-services/pay-service")
        cards = [row for row in rows if row["service_type"] == "official_service_card"]
        self.assertEqual({row["title"] for row in cards}, {"\u062f\u0631\u062e\u0648\u0627\u0633\u062a \u062f\u0633\u062a\u06af\u0627\u0647 \u06a9\u0627\u0631\u062a\u062e\u0648\u0627\u0646", "\u062f\u0631\u06af\u0627\u0647 \u0627\u06cc\u0646\u062a\u0631\u0646\u062a\u06cc"})
        self.assertTrue(all(row["source_url"] == "https://www.sb24.com/e-services/pay-service" for row in cards))
        self.assertTrue(all(row["destination_origin_verified"] is False for row in cards))
        self.assertTrue(all(row["published_outbound_url"].startswith("https://link.sb24.com/") for row in cards))

    def test_rejects_non_official_or_non_https_index_origin(self) -> None:
        with self.assertRaises(ValueError):
            parse_service_index_cards(b"<html></html>", source_url="http://www.sb24.com/deposit", observed_at="x")
        with self.assertRaises(ValueError):
            parse_service_index_cards(b"<html></html>", source_url="https://example.org/deposit", observed_at="x")


if __name__ == "__main__":
    unittest.main(verbosity=2)
