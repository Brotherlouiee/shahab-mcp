from __future__ import annotations

import hashlib
import unittest

from shahab_mcp_core.parsers import parse_html


class Task041LinkProvenanceTests(unittest.TestCase):
    def test_occurrences_keep_scope_context_and_explicit_exclusions(self):
        raw = b'''<!doctype html><html><body>
        <header><nav><ul><li><a href="/nav">Menu</a><ul><li><a href="/nested">Nested</a></li></ul></li></ul></nav></header>
        <main><h1>Digital services</h1>
          <ul><li>For account access: <a href="/same#first">Internet bank</a></li>
              <li>For card access: <a href="/same#second">Internet bank</a></li></ul>
          <table><tr><th>Channel</th><th>Use</th></tr><tr><td>Phone</td><td><a href="/same">Contact center</a></td></tr></table>
          <p class="remove-me"><a href="/removed">Removed link</a></p>
          <a href="#section">Same page</a><a href="">Empty href</a>
          <a href="https://user:secret@bank.example.test/private">Credential URL</a>
          <a href="javascript:alert(1)"></a>
        </main><footer><a href="/footer">Footer link</a></footer>
        </body></html>'''
        parsed = parse_html(raw, url="https://bank.example.test/", allowed_domains={"bank.example.test"},
                            max_text=45, content_root_selector="main", remove_selectors=(".remove-me",))
        rows = parsed["link_occurrences"]
        self.assertEqual(len(rows), 11)
        self.assertEqual(parsed["removal_report"]["link_occurrence_count"], 11)
        by_href = {}
        for row in rows:
            by_href.setdefault(row["href_raw"], []).append(row)
        self.assertEqual(len(by_href["/same#first"]), 1)
        first, second = by_href["/same#first"][0], by_href["/same#second"][0]
        self.assertEqual(first["url"], second["url"])
        self.assertTrue(first["fragment_removed"])
        self.assertIn("For account access", first["context"])
        self.assertIn("For card access", second["context"])
        self.assertNotEqual(first["occurrence_id"], second["occurrence_id"])
        self.assertEqual(first["context_type"], "li")
        self.assertEqual(first["scope"], "selected_root")
        self.assertEqual(by_href["/footer"][0]["scope"], "outside_selected_root")
        self.assertEqual(by_href["/removed"][0]["excluded_by_selector"], ".remove-me")
        self.assertIsNone(by_href["/removed"][0]["context"])
        self.assertEqual(by_href["/removed"][0]["context_missing_reason"], "no_local_nonlabel_context")
        self.assertEqual(by_href["#section"][0]["reason"], "fragment_only")
        self.assertEqual(by_href[""][0]["reason"], "empty_href")
        self.assertEqual(by_href["javascript:alert(1)"][0]["reason"], "unsupported_scheme")
        credential = next(row for row in rows if row["label_raw"] == "Credential URL")
        self.assertNotIn("secret", credential["href_raw"])
        self.assertEqual(credential["reason"], "credentials_in_url")
        self.assertEqual(parsed["removal_report"]["selectors"], [{"selector": ".remove-me", "matched_nodes": 1}])
        self.assertGreater(parsed["removal_report"]["truncated_text_characters"], 0)
        self.assertEqual({row["source_body_sha256"] for row in rows}, {hashlib.sha256(raw).hexdigest()})

    def test_unmatched_content_root_keeps_link_inventory_but_returns_no_page_text(self):
        raw = b'<html><body><main><a href="/visible">Visible</a></main></body></html>'
        parsed = parse_html(raw, url="https://bank.example.test/", allowed_domains={"bank.example.test"},
                            content_root_selector="#missing")
        self.assertEqual(parsed["text"], "")
        self.assertEqual(parsed["extraction_status"], "partial")
        self.assertEqual(parsed["extraction_warnings"], ["content_root_selector_not_matched"])
        self.assertEqual(len(parsed["link_occurrences"]), 1)
        self.assertEqual(parsed["link_occurrences"][0]["url"], "https://bank.example.test/visible")
        self.assertEqual(parsed["link_occurrences"][0]["scope"], "outside_selected_root")


if __name__ == "__main__":
    unittest.main(verbosity=2)
