from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import httpx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mcp core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient
from task04_digital_systems.pipeline import (
    BankSources, EvidenceError, ExplicitAuthorization, SourceCapture, discover, read_selected,
)
from task04_digital_systems.pilots import load_saman_capture, saman_sources, tourism_sources


def capture(bank: str, url: str, html: bytes, *, kind="fixture", freshness="fixture"):
    return SourceCapture(bank, url, html, hashlib.sha256(html).hexdigest(),
                         "2026-12-07T08:00:00+00:00", 200, "text/html; charset=utf-8",
                         freshness, "verified", kind)


def make_client(root: Path, url: str, handler):
    from urllib.parse import urlsplit
    host = urlsplit(url).hostname
    cfg = {
        "schema_version": 1, "bank_id": "tourism", "bank_name": "Tourism", "tool_prefix": "tb",
        "official_domains": [host], "base_url": f"https://{host}/",
        "source_routes": {"digital_systems": [url]}, "category_routes": {}, "selectors": {},
        "runtime": {"state_dir": "state", "evidence_dir": "evidence", "max_redirects": 0,
                    "cache_ttl_seconds": 0, "max_response_bytes": 100000},
    }
    path = root / "config" / "bank_profile.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg), encoding="utf-8")
    profile = load_profile(path)
    return SourceClient(profile, transport=httpx.MockTransport(handler))


class EvidencePipelineTests(unittest.TestCase):
    def test_saman_runs_shared_parser_on_six_hash_verified_historical_bodies(self):
        config = saman_sources()
        raw = ROOT / "saman-mcp" / "evidence" / "raw"
        results = [discover(config, load_saman_capture(raw, url)) for url in config.selected_source_urls]
        self.assertEqual(len(results), 6)
        self.assertTrue(all(result["sources"][0]["freshness"] == "offline" for result in results))
        self.assertTrue(all(result["coverage"]["destination_fetches"] == 0 for result in results))
        self.assertTrue(all(all(not ref["destination_fetched"] for ref in r["data"]["references"])
                            for r in results))

    def test_tourism_profile_uses_same_pipeline_but_fixture_is_not_bank_coverage(self):
        config = tourism_sources(ROOT / "mcp core" / "acceptance" / "profiles" / "tourism-0.2.8.json")
        url = config.selected_source_urls[0]
        page = capture("tourism", url,
                       '<main><h1>راهنمای بانکداری دیجیتال</h1><p>خدمات بانکی</p>'
                       '<a href="/fa/mobile">همراه بانک</a></main>'.encode(),
                       freshness="fixture")
        result = discover(config, page)
        self.assertEqual(result["sources"][0]["capture_kind"], "fixture")
        self.assertEqual(result["freshness"], "fixture")
        self.assertFalse(result["data"]["references"][0]["destination_fetched"])

    def test_duplicate_urls_retain_every_occurrence_and_parent_evidence(self):
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}),
                             ("https://www.tourismbank.ir/digital",))
        html = ('<main><p>خدمات بانکی</p><a href="/mobile">همراه بانک</a>'
                '<a href="/mobile">همراه بانک</a></main>').encode()
        result = discover(config, capture("tourism", config.selected_source_urls[0], html))
        self.assertEqual(result["coverage"]["link_occurrences"], 2)
        self.assertEqual(result["coverage"]["unique_references"], 1)
        ref = result["data"]["references"][0]
        self.assertEqual(len(ref["evidence"]), 2)
        self.assertEqual(ref["reference_status"], "candidate")
        self.assertEqual(ref["identity_status"], "unverified")

    def test_200_unrelated_page_never_verifies_identity_or_capability(self):
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}),
                             ("https://www.tourismbank.ir/digital",))
        result = discover(config, capture("tourism", config.selected_source_urls[0],
                                          b"<main><h1>Unrelated information</h1></main>"))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["sources"][0]["status_code"], 200)
        self.assertEqual(result["data"]["references"], [])

    def test_wrong_hash_and_cross_bank_evidence_are_rejected(self):
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}),
                             ("https://www.tourismbank.ir/digital",))
        good = capture("tourism", config.selected_source_urls[0], b"<main>text</main>")
        with self.assertRaisesRegex(EvidenceError, "source_hash_mismatch"):
            discover(config, SourceCapture(**{**good.__dict__, "sha256": "0" * 64}))
        with self.assertRaisesRegex(EvidenceError, "bank_evidence_scope_mismatch"):
            discover(config, SourceCapture(**{**good.__dict__, "bank_id": "saman"}))

    def test_discovery_cannot_expand_to_an_unselected_source(self):
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}),
                             ("https://www.tourismbank.ir/digital",))
        page = capture("tourism", "https://www.tourismbank.ir/other", b"<main>text</main>")
        with self.assertRaisesRegex(EvidenceError, "source_not_selected"):
            discover(config, page)

    def test_missing_or_mismatched_authorization_blocks_before_transport(self):
        url = "https://www.tourismbank.ir/digital"
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,))
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(200, headers={"content-type": "text/html"}, content=b"<main/> ")
        with tempfile.TemporaryDirectory() as directory:
            client = make_client(Path(directory), url, handler)
            auth = ExplicitAuthorization("tourism", "https://www.tourismbank.ir/other", "GET", 2, 4096,
                                         "2026-12-07T08:00:00+00:00", "approval-1")
            result = read_selected(config, url, auth, client)
            self.assertEqual(result["warnings"], ["exact_url_not_authorized"])
            self.assertEqual(requests, [])
            client.close()

    def test_get_only_bounded_selected_read_and_redirect_rejection(self):
        url = "https://www.tourismbank.ir/digital"
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,))
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(302, headers={"location": "/destination"})
        auth = ExplicitAuthorization("tourism", url, "GET", 2, 4096,
                                     "2026-12-07T08:00:00+00:00", "approved-exact-url")
        with tempfile.TemporaryDirectory() as directory:
            client = make_client(Path(directory), url, handler)
            result = read_selected(config, url, auth, client)
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["warnings"], ["redirect_limit"])
            self.assertEqual(len(requests), 1)
            self.assertEqual(requests[0].method, "GET")
            client.close()

    def test_non_get_and_insufficient_retry_budget_are_blocked(self):
        url = "https://www.tourismbank.ir/digital"
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,))
        with tempfile.TemporaryDirectory() as directory:
            client = make_client(Path(directory), url, lambda request: httpx.Response(200,
                                headers={"content-type": "text/html"}, content=b"<main/>"))
            for method, budget, expected in (("POST", 2, "method_not_permitted"),
                                              ("GET", 1, "budget_below_core_retry_bound")):
                auth = ExplicitAuthorization("tourism", url, method, budget, 4096,
                                             "2026-12-07T08:00:00+00:00", "approval")
                result = read_selected(config, url, auth, client)
                self.assertEqual(result["warnings"], [expected])
            client.close()


if __name__ == "__main__":
    unittest.main()
