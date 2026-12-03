"""Offline guard tests for the explicit live runner; no network calls."""
import ast
import unittest
from pathlib import Path
from live_all_tools import first_id, quality_record

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "tests" / "live_all_tools.py"

class LiveRunnerSafetyTests(unittest.TestCase):
    def test_runner_requires_explicit_opt_in_before_client_creation(self):
        source = RUNNER.read_text(encoding="utf-8")
        tree = ast.parse(source)
        text = ast.unparse(tree)
        guard = text.index("TOURISM_LIVE_TEST_ACK")
        client = text.index("StdioServerParameters(")
        self.assertLess(guard, client)

    def test_runner_has_no_expired_deadline_or_seeded_placeholder_ids(self):
        source = RUNNER.read_text(encoding="utf-8")
        self.assertNotIn("2026-12-03T10:52:30", source)
        self.assertNotIn("'unresolved'", source)
        self.assertNotIn('"unresolved"', source)

    def test_same_run_ids_and_source_quality_are_evaluated(self):
        self.assertEqual(first_id([{}, {"service_id": "observed-123"}], "service_id"), "observed-123")
        self.assertIsNone(first_id([{"service_id": ""}], "service_id"))
        good=quality_record({"status":"ok","freshness":"live","data":{"items":[{"title":"مورد"}]},"sources":[{"url":"https://bank.example.test/x","sha256":"a"*64}]})
        self.assertTrue(good["sources_have_url_and_sha256"])
        self.assertEqual(good["freshness"],"live")
        self.assertTrue(good["human_semantic_review_required"])
        limited=quality_record({"status":"not_supported","sources":[]})
        self.assertEqual(limited["status"],"not_supported")
        self.assertFalse(limited["sources_have_url_and_sha256"])

    def test_runner_uses_only_fixed_tool_names_no_recursive_link_walk(self):
        source = RUNNER.read_text(encoding="utf-8")
        self.assertIn("TOOLS=", source)
        self.assertNotIn("POST", source.upper())
        self.assertNotIn("crawl", source.lower())

if __name__ == "__main__":
    unittest.main()
