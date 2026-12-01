"""Graph extraction regression tests against a hash-verified official homepage capture."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
import unittest

from saman_mcp.server import BeautifulSoup, _extract_links, _extract_menu_categories

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "evidence" / "raw"


def homepage_capture() -> tuple[Path, dict]:
    for metadata in RAW.glob("*.json"):
        payload = json.loads(metadata.read_text(encoding="utf-8"))
        if payload.get("requested_url", "").rstrip("/") == "https://www.sb24.com":
            return metadata.with_suffix(".body"), payload
    raise AssertionError("official homepage capture not found")


class SiteGraphCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.body_path, cls.metadata = homepage_capture()
        body = cls.body_path.read_bytes()
        import hashlib
        cls.assert_hash = hashlib.sha256(body).hexdigest()
        if cls.assert_hash != cls.metadata["sha256"]:
            raise AssertionError("captured homepage body hash mismatch")
        cls.soup = BeautifulSoup(body, "html.parser")
        cls.links = _extract_links(cls.soup, "https://www.sb24.com/")
        cls.categories = _extract_menu_categories(cls.soup, "https://www.sb24.com/")

    def test_captured_body_hash_matches_metadata(self) -> None:
        self.assertEqual(self.assert_hash, self.metadata["sha256"])

    def test_multilevel_deposit_edges_are_preserved(self) -> None:
        by_url = {row["url"]: row for row in self.links}
        short = "https://www.sb24.com/deposit/short-term"
        investment = "https://www.sb24.com/deposit/short-term/investment-account"
        self.assertEqual(by_url[short]["parent_url"], "https://www.sb24.com/deposit")
        self.assertEqual(by_url[investment]["parent_url"], short)

    def test_url_less_official_menu_category_is_retained(self) -> None:
        self.assertTrue(any(row["title"] == "تسهیلات اعتباری" and row["url"] is None
                            and row["access_status"] == "menu_only" for row in self.categories))

    def test_self_parent_edges_are_removed(self) -> None:
        self.assertFalse([row for row in self.links if row.get("parent_url") == row["url"]])

    def test_distinct_observed_parent_edges_are_not_collapsed(self) -> None:
        parents: dict[str, set[tuple[str | None, str | None]]] = defaultdict(set)
        for row in self.links:
            parents[row["url"]].add((row.get("parent_url"), row.get("parent_category_id")))
        self.assertGreaterEqual(len(parents["https://www.sb24.com/mobillet"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
from unittest.mock import patch
from saman_mcp import server


class PersistedGraphToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.saved = {name: dict(getattr(server, name)) for name in
                      ("PAGES", "MENU_CATEGORIES", "EXTERNAL_REFERENCES", "SERVICE_ROUTES")}
        for name in self.saved:
            getattr(server, name).clear()
        home_id = server._id(server.HOME)
        loan_id = server._id(server.LOANS)
        deposit_url = "https://www.sb24.com/deposit"
        leaf_url = "https://www.sb24.com/deposit/short-term"
        deposit_id = server._id(deposit_url)
        leaf_id = server._id(leaf_url)
        common = {"content_type": "text/html", "access_status": "linked_not_fetched",
                  "observed_at": "2026-11-28T00:00:00Z", "source_sha256": "a" * 64,
                  "discovery_source_sha256": "a" * 64, "discovery_observed_at": "2026-11-28T00:00:00Z",
                  "discovered_from_url": server.HOME}
        server.PAGES.update({
            home_id: {**common, "node_id": home_id, "page_id": home_id, "url": server.HOME,
                      "title": "Saman Bank", "node_type": "page", "category_id": "site",
                      "category_ids": ["site"], "parent_ids": []},
            loan_id: {**common, "node_id": loan_id, "page_id": loan_id, "url": server.LOANS,
                      "title": "Loans", "node_type": "category", "category_id": "services",
                      "category_ids": ["services"], "parent_ids": [home_id]},
            deposit_id: {**common, "node_id": deposit_id, "page_id": deposit_id, "url": deposit_url,
                         "title": "Deposits", "node_type": "category", "category_id": home_id,
                         "category_ids": [home_id], "parent_ids": [home_id]},
            leaf_id: {**common, "node_id": leaf_id, "page_id": leaf_id, "url": leaf_url,
                      "title": "Short Term Deposit", "node_type": "page", "category_id": deposit_id,
                      "category_ids": [deposit_id], "parent_ids": [deposit_id]},
        })
        server.MENU_CATEGORIES["virtual-1"] = {"node_id": "virtual-1", "category_id": "virtual-1",
            "title": "Menu only", "node_type": "category", "parent_ids": [loan_id],
            "category_ids": [loan_id], "source_url": server.HOME, "source_sha256": "a" * 64,
            "observed_at": "2026-11-28T00:00:00Z"}
        server.SERVICE_ROUTES["service-1"] = {"url": server.LOANS, "title": "Loans"}
        self.deposit_id = deposit_id
        self.leaf_id = leaf_id

    def tearDown(self) -> None:
        for name, saved in self.saved.items():
            target = getattr(server, name)
            target.clear()
            target.update(saved)

    def test_cached_map_queries_do_not_discover_home_or_loan_index(self) -> None:
        with patch.object(server, "_ensure_home_index", side_effect=AssertionError("unexpected homepage fetch")), \
             patch.object(server, "_live_service_index", side_effect=AssertionError("unexpected loan-index fetch")):
            categories = server.sb_categories()
            pages = server.sb_list_pages(self.deposit_id, include_descendants=True)
            search = server.sb_search("short term")
        self.assertEqual(categories.status, "ok")
        self.assertEqual(pages.status, "ok")
        self.assertIn(self.leaf_id, {x["page_id"] for x in pages.data["pages"]})
        self.assertEqual(search.status, "ok")

    def test_unverified_profile_seeds_do_not_suppress_cold_discovery(self) -> None:
        server.PAGES = server._seed_pages()
        server.MENU_CATEGORIES = {}
        server.EXTERNAL_REFERENCES = {}
        for invoke in (server.sb_categories, lambda: server.sb_list_pages("services"),
                       lambda: server.sb_search("تسهیلات")):
            with patch.object(server, "_ensure_home_index", return_value=(None, [])) as discover:
                invoke()
                self.assertTrue(discover.called)
                server.PAGES = server._seed_pages()
                server.MENU_CATEGORIES = {}
                server.EXTERNAL_REFERENCES = {}
    def test_sitemap_returns_explicit_non_self_edges_without_loan_discovery(self) -> None:
        with patch.object(server, "_ensure_home_index", return_value=(None, [])), \
             patch.object(server, "_live_service_index", side_effect=AssertionError("unexpected loan-index fetch")):
            result = server.sb_sitemap(limit=250)
        edges = result.data["edges"]
        self.assertTrue(any(x["from_node_id"] == self.deposit_id and x["to_node_id"] == self.leaf_id
                            for x in edges))
        self.assertFalse(any(x["from_node_id"] == x["to_node_id"] for x in edges))
        self.assertTrue(result.coverage["complete_graph_for_returned_nodes"])
