"""Controlled regression: a configured news-title selector is authoritative."""
import unittest
from types import SimpleNamespace
from shahab_mcp_core.parsers import parse_public_news

class NewsSelectorTests(unittest.TestCase):
    def parse(self,html,selectors):
        p=SimpleNamespace(selectors=selectors,official_domains=["bank.example.test"])
        return parse_public_news(html.encode(),url="https://bank.example.test/",profile=p,
            source_sha256="a"*64,observed_at="2026-12-26T20:00:00+00:00")
    def test_explicit_selector_never_falls_back_to_unrelated_card(self):
        html=('<div class="card"><h4><a href="/news/1">Official news</a></h4>'
              '<time datetime="2026-12-20">20 Dec 2026</time></div>'
              '<div class="card"><h4><a href="/weblink/1">Internet bank</a></h4></div>')
        r=self.parse(html,{"news_item":".card","news_title":"h4 a[href*=\'/news/\']"})
        self.assertEqual([x["title"] for x in r],["Official news"])
        self.assertTrue(r[0]["date_verified"])
    def test_unmatched_configured_selector_returns_no_news(self):
        html='<article><h4><a href="/weblink/1">Internet bank</a></h4></article>'
        self.assertEqual(self.parse(html,{"news_title":"h4 a[href*=\'/news/\']"}),[])
    def test_unconfigured_title_selector_preserves_generic_article_support(self):
        html='<article><h2><a href="/article/1">Official news</a></h2></article>'
        self.assertEqual([x["title"] for x in self.parse(html,{})],["Official news"])

if __name__=="__main__":
    unittest.main()
