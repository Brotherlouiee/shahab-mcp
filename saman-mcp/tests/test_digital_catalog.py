"""Offline digital-system identity and platform evidence tests."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import unittest
from saman_mcp.digital_catalog import parse_digital_systems

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "evidence" / "raw"


def captures():
    wanted = {"https://www.sb24.com/mobillet", "https://www.sb24.com/e-services"}
    pages = {}
    for meta_path in RAW.glob("*.json"):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        url = meta.get("requested_url", "").rstrip("/")
        if url not in wanted:
            continue
        if url in pages and meta.get("observed_at", "") <= pages[url]["observed_at"]:
            continue
        body = meta_path.with_suffix(".body").read_bytes()
        assert hashlib.sha256(body).hexdigest() == meta["sha256"]
        pages[url] = {"source_url": meta.get("final_url", url), "body": body,
                      "sha256": meta["sha256"], "observed_at": meta.get("observed_at", "")}
    if set(pages) != wanted:
        raise AssertionError(f"missing official public captures: {wanted-set(pages)}")
    return list(pages.values())


class DigitalCatalogTests(unittest.TestCase):
    def setUp(self):
        self.result = parse_digital_systems(captures())
        self.by_key = {row["system_id"]: row for row in self.result["systems"]}

    def test_duplicate_netbank_routes_form_one_identity_and_versions(self):
        key = hashlib.sha256(b"saman-digital:netbank").hexdigest()[:20]
        row = self.by_key[key]
        self.assertEqual(row["entity_kind"], "independent_system")
        self.assertEqual(row["platforms"], ["web"])
        self.assertGreaterEqual(len(row["entrypoints"]), 2)
        old_versions = [v for v in row["versions"] if "webbankold" in v["url"]]
        self.assertEqual(len(old_versions), 1)
        self.assertGreaterEqual(len(old_versions[0]["evidence"]), 1)
        self.assertTrue(any("/webbank/" in url for x in row["entrypoints"]
                            for url in x.get("observed_urls", [])))
        self.assertEqual(len({x["url"] for x in row["entrypoints"]}),len(row["entrypoints"]))
        self.assertTrue(all(x["destination_fetched"] is False for x in row["entrypoints"]))
        self.assertTrue(all(x["evidence"] for x in row["entrypoints"]))

    def test_mobillet_android_ios_publication_pwa_and_store_unknowns(self):
        key = hashlib.sha256(b"saman-digital:mobillet").hexdigest()[:20]
        row = self.by_key[key]
        self.assertIn("android", row["platforms"])
        self.assertTrue(any(d["platform"] == "android" and d["availability"] == "published_by_official_page" for d in row["platform_details"]))
        self.assertTrue(row["official_store_urls"])
        self.assertIn("ios", row["platforms"])
        self.assertTrue(any(d["platform"] == "ios" and d["availability"] == "published_by_official_page" for d in row["platform_details"]))
        self.assertTrue(any(d["platform"] == "pwa" and d["availability"] == "unverified" and d["destination_fetched"] is False for d in row["platform_details"]))
        self.assertTrue(all(d["platform"] == "unknown" for d in row["platform_details"] if d["distribution_channel"] in {"sibche.com", "sibapp.com", "sibirani.com"}))

    def test_capabilities_and_linked_destinations_are_not_independent_systems(self):
        kinds = {row["entity_kind"] for row in self.result["systems"]}
        self.assertIn("capability_entrypoint", kinds)
        self.assertIn("linked_entrypoint", kinds)
        self.assertGreater(self.result["coverage"]["unverified_platform_claims"], 0)
        self.assertFalse(self.result["coverage"]["complete_digital_system_inventory"])
        references = self.result["external_references"]
        self.assertTrue(references)
        self.assertLess(len(references), 25)  # trailing-slash URL variants share an identity
        self.assertTrue(all(row["destination_fetched"] is False for row in references))
        kinds = {row["reference_type"] for row in references}
        self.assertIn("external_social_channel", kinds)
        self.assertIn("external_investment_or_market_reference", kinds)
        self.assertIn("bank_domain_entrypoint_unverified", kinds)
        self.assertTrue(all(row["ownership_status"] == "not_verified" for row in references))
        self.assertEqual(self.result["coverage"]["unclassified_external_routes"],
                         len(self.result["unclassified_routes"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
