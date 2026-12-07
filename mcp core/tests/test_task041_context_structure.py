from __future__ import annotations

import unittest
from hashlib import sha256

from shahab_mcp_core.parsers import parse_html


class Task041StructuralContextTests(unittest.TestCase):
    def test_nav_and_section_context_are_dom_local_and_provenanced(self):
        body = b'''<html><body><header><nav aria-label="Online services"><ul>
        <li><a href="/personal">Personal access</a></li><li><a href="/business">Business access</a></li>
        </ul></nav></header><main><section><h2>Digital banking</h2>
        <div><a href="/mobile">Mobile app</a></div></section><section><h2>News</h2>
        <div><a href="/press">Press release</a></div></section></main></body></html>'''
        parsed = parse_html(body, url="https://bank.example.test/", allowed_domains={"bank.example.test"})
        rows = {row["href_raw"]: row for row in parsed["link_occurrences"]}
        nav = rows["/personal"]
        self.assertIn("Online services", nav["context"])
        self.assertIn("Business access", nav["context"])
        self.assertIn("semantic_scope_label", nav["context_type"])
        self.assertIn("sibling_link_group", nav["context_type"])
        self.assertEqual(nav["source_body_sha256"], sha256(body).hexdigest())
        mobile = rows["/mobile"]
        self.assertIn("Digital banking", mobile["context"])
        self.assertNotIn("News", mobile["context"])
        self.assertIsNotNone(mobile["context_location"])

    def test_nested_navigation_uses_parent_list_label_not_page_text(self):
        body = b'''<html><body><nav><ul><li><a href="/menu">Menu</a><ul>
        <li><a href="/nested">Nested destination</a></li></ul></li></ul></nav>
        <main><p>UNRELATED PAGE TEXT</p></main></body></html>'''
        parsed = parse_html(body, url="https://bank.example.test/", allowed_domains={"bank.example.test"})
        row = next(row for row in parsed["link_occurrences"] if row["href_raw"] == "/nested")
        self.assertIn("Menu", row["context"])
        self.assertNotIn("UNRELATED PAGE TEXT", row["context"])
        self.assertEqual(row["context_missing_reason"], None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
