from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest

import httpx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mcp core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient
from task04_digital_systems.mcp_adapter import AuthorizedDiscoveryAdapter
from task04_digital_systems.pipeline import (
    BankSources, ExplicitAuthorization, RequestBudget, SourceCapture, discover, read_selected,
)
from task04_digital_systems.pilots import (
    load_saman_capture, load_tourism_capture, saman_sources, tourism_sources,
)


TOURISM_URL = "https://www.tourismbank.ir/"


def capture(bank: str, url: str, html: bytes, *, kind="fixture", freshness="fixture",
            final_url=None):
    return SourceCapture(bank, url, html, hashlib.sha256(html).hexdigest(),
                         "2026-12-07T08:00:00+00:00", 200, "text/html; charset=utf-8",
                         freshness, "verified", kind, final_url)


def authorization(url: str, *, url_budget=4, host_budget=8, mission_budget=12):
    return ExplicitAuthorization("tourism", url, "GET", url_budget, 4096,
                                 "2026-12-07T08:00:00+00:00", "fixture-owner-approval",
                                 host_budget, mission_budget)


def profile_config(root: Path, url: str, handler=None, *, replay_directory=None):
    from urllib.parse import urlsplit
    host = urlsplit(url).hostname
    profile_dir = root / "config"
    profile_dir.mkdir(parents=True, exist_ok=True)
    config = {
        "schema_version": 1, "bank_id": "tourism", "bank_name": "Tourism", "tool_prefix": "tb",
        "official_domains": [host], "base_url": f"https://{host}/",
        "source_routes": {"digital_systems": [url]}, "category_routes": {}, "selectors": {},
        "runtime": {"state_dir": "state", "evidence_dir": "evidence", "max_redirects": 0,
                    "cache_ttl_seconds": 0, "max_response_bytes": 100000,
                    "replay_directory": replay_directory},
    }
    path = profile_dir / "bank_profile.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    profile = load_profile(path)
    transport = httpx.MockTransport(handler) if handler is not None else None
    return profile, SourceClient(profile, transport=transport)


def observed(url: str, parent=TOURISM_URL):
    return {"url": url, "parent_source_url": parent, "parent_source_sha256": "a" * 64}


class EvidencePipelineTests(unittest.TestCase):
    def test_saman_shared_parser_runs_on_all_six_hash_verified_raw_captures(self):
        config = saman_sources()
        raw = ROOT / "saman-mcp" / "evidence" / "raw"
        results = [discover(config, load_saman_capture(raw, url)) for url in config.selected_source_urls]
        self.assertEqual(len(results), 6)
        self.assertTrue(all(result["sources"][0]["freshness"] == "offline" for result in results))
        self.assertTrue(all(result["coverage"]["destination_fetches"] == 0 for result in results))
        self.assertTrue(all("text" in result["data"]["content"] for result in results))

    def test_tourism_real_manifest_profile_and_raw_body_are_validated_and_parsed(self):
        config = tourism_sources()
        page = load_tourism_capture()
        result = discover(config, page)
        self.assertEqual(config.bank_id, "tourism")
        self.assertEqual(config.selected_source_urls, (TOURISM_URL,))
        self.assertEqual(page.capture_kind, "owner_historical_raw_capture")
        self.assertEqual(page.freshness, "offline")
        self.assertGreater(len(result["data"]["content"]["text"]), 0)
        self.assertEqual(result["sources"][0]["sha256"], "f254ded711189792ee415edaa47c02c942883cf6a3592854006b96491e4921bd")

    def test_wheel_acceptance_profile_is_not_used_as_tourism_source_identity(self):
        wrong = ROOT / "mcp core" / "acceptance" / "profiles" / "tourism-0.2.8.json"
        with self.assertRaises((ValueError, TypeError)):
            tourism_sources(wrong)

    def test_discovery_keeps_all_duplicate_occurrences_and_parent_evidence(self):
        url = "https://www.tourismbank.ir/digital"
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,))
        html = ('<main><p>خدمات بانکی</p><a href="/mobile">همراه بانک</a>'
                '<a href="/mobile">همراه بانک</a></main>').encode()
        result = discover(config, capture("tourism", url, html))
        self.assertEqual(result["coverage"]["link_occurrences"], 2)
        ref = result["data"]["references"][0]
        self.assertEqual(ref["url"], "https://www.tourismbank.ir/mobile")
        self.assertEqual(len(ref["evidence"]), 2)
        self.assertEqual(ref["evidence"][0]["parent_source_sha256"], hashlib.sha256(html).hexdigest())
        self.assertEqual(ref["reference_status"], "candidate")
        self.assertEqual(ref["identity_status"], "unverified")

    def test_external_reference_and_context_are_retained_without_fetch(self):
        url = "https://www.tourismbank.ir/"
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,))
        result = discover(config, capture("tourism", url,
                         '<main><a href="https://unapproved.example/mobile">همراه بانک</a></main>'.encode('utf-8')))
        ref = result["data"]["references"][0]
        self.assertEqual(ref["url"], "https://unapproved.example/mobile")
        self.assertEqual(ref["labels"], ["همراه بانک"])
        self.assertEqual(ref["domain_status"], "external_or_unapproved_host")
        self.assertEqual(ref["authorization_status"], "not_authorized")
        self.assertEqual(ref["not_fetched_reason"], "discovery_never_fetches_destinations")
        self.assertFalse(ref["destination_fetched"])

    def test_http_link_on_official_host_is_not_treated_as_approved_destination(self):
        url = "https://www.tourismbank.ir/"
        result = discover(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,)),
                          capture("tourism", url, '<main><a href="http://www.tourismbank.ir/mobile">mobile</a></main>'.encode('utf-8')))
        self.assertEqual(result["data"]["references"][0]["domain_status"], "official_host_non_https")

    def test_unrelated_http_200_does_not_verify_identity_capability_or_operation(self):
        url = "https://www.tourismbank.ir/digital"
        result = discover(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,)),
                          capture("tourism", url, b"<main><h1>Unrelated information</h1></main>"))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["sources"][0]["status_code"], 200)
        self.assertEqual(result["data"]["references"], [])

    def test_ambiguous_official_reference_stays_observed_without_claiming_service(self):
        url = "https://www.tourismbank.ir/"
        result = discover(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,)),
                          capture("tourism", url,
                                  '<main><a href="/item">اینجا را ببینید</a></main>'.encode('utf-8')))
        reference = result["data"]["references"][0]
        self.assertEqual(reference["reference_status"], "reference_observed")
        self.assertEqual(reference["identity_status"], "unverified")
        self.assertEqual(reference["capability_status"], "unresolved")

    def test_hash_bank_and_seed_scope_fail_closed(self):
        url = "https://www.tourismbank.ir/digital"
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}), (url,))
        good = capture("tourism", url, b"<main>text</main>")
        bad_hash = SourceCapture(**{**good.__dict__, "sha256": "0" * 64})
        with self.assertRaisesRegex(ValueError, "source_hash_mismatch"):
            discover(config, bad_hash)
        with self.assertRaisesRegex(ValueError, "bank_evidence_scope_mismatch"):
            discover(config, SourceCapture(**{**good.__dict__, "bank_id": "saman"}))
        unselected = capture("tourism", "https://www.tourismbank.ir/other", b"<main/> ")
        with self.assertRaisesRegex(ValueError, "source_not_selected"):
            discover(config, unselected)

    def test_authorized_observed_destination_outside_seed_is_read_once_with_same_parser(self):
        seed = "https://www.tourismbank.ir/"
        destination = "https://www.tourismbank.ir/mobile"
        config = BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,))
        calls = []
        def handler(request):
            calls.append(request)
            return httpx.Response(200, headers={"content-type": "text/html"},
                                  content=b"<main><h1>Mobile page</h1><p>content</p></main>")
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, handler)
            result = read_selected(config, destination, authorization(destination), client,
                                   observed_reference=observed(destination), budget=RequestBudget())
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["sources"][0]["source_role"], "explicitly_selected_destination")
            self.assertEqual(result["coverage"]["destination_fetches"], 1)
            self.assertEqual(result["coverage"]["request_accounting"]["reserved_http_requests"], 2)
            self.assertIsNone(result["coverage"]["request_accounting"]["actual_http_requests"])
            self.assertEqual([r.method for r in calls], ["GET"])
            self.assertIn("Mobile page", result["data"]["content"]["headings"])
            client.close()

    def test_unobserved_or_unauthorized_destination_has_zero_transport_io(self):
        seed = "https://www.tourismbank.ir/"
        destination = "https://www.tourismbank.ir/mobile"
        calls = []
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, lambda req: calls.append(req))
            missing = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                    destination, authorization(destination), client,
                                    observed_reference=None, budget=RequestBudget())
            denied = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                   destination, authorization("https://www.tourismbank.ir/other"), client,
                                   observed_reference=observed(destination), budget=RequestBudget())
            self.assertEqual(missing["error"]["code"], "destination_not_previously_observed")
            self.assertEqual(denied["error"]["code"], "exact_url_not_authorized")
            self.assertEqual(calls, [])
            client.close()

    def test_destination_outside_official_host_blocks_before_io(self):
        seed = "https://www.tourismbank.ir/"
        destination = "https://other.example/mobile"
        calls = []
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, lambda req: calls.append(req))
            result = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                   destination, authorization(destination), client,
                                   observed_reference=observed(destination), budget=RequestBudget())
            self.assertEqual(result["error"]["code"], "destination_outside_official_domains")
            self.assertEqual(calls, [])
            client.close()

    def test_cumulative_url_budget_exhaustion_stops_before_second_io(self):
        seed = "https://www.tourismbank.ir/"
        destination = "https://www.tourismbank.ir/mobile"
        calls = []
        def handler(request):
            calls.append(request)
            return httpx.Response(200, headers={"content-type": "text/html"}, content=b"<main/> ")
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, handler)
            budget = RequestBudget(); auth = authorization(destination, url_budget=2, host_budget=2, mission_budget=2)
            first = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                  destination, auth, client, observed_reference=observed(destination), budget=budget)
            second = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                   destination, auth, client, observed_reference=observed(destination), budget=budget)
            self.assertEqual(first["status"], "ok")
            self.assertEqual(second["error"]["code"], "request_budget_exhausted")
            self.assertEqual(len(calls), 1)
            self.assertEqual(second["data"]["request_accounting"]["reserved_http_requests"], 0)
            client.close()

    def test_atomic_concurrent_reservations_cannot_exceed_budget(self):
        url = "https://www.tourismbank.ir/mobile"; auth = authorization(url, url_budget=2, host_budget=2, mission_budget=2)
        budget = RequestBudget(); budget.configure(auth)
        def reserve(_):
            try: return budget.reserve(url, 2)
            except ValueError: return 0
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(reserve, range(16)))
        self.assertEqual(sum(value == 2 for value in outcomes), 1)
        self.assertEqual(budget.snapshot(url)["mission_reserved"], 2)

    def test_retry_reservation_covers_both_core_attempts_and_reports_mock_count_separately(self):
        seed = "https://www.tourismbank.ir/"; destination = "https://www.tourismbank.ir/mobile"
        calls = []
        def handler(request):
            calls.append(request)
            return (httpx.Response(503) if len(calls) == 1 else
                    httpx.Response(200, headers={"content-type": "text/html"}, content=b"<main>ok</main>"))
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, handler)
            result = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                   destination, authorization(destination), client,
                                   observed_reference=observed(destination), budget=RequestBudget())
            self.assertEqual(result["status"], "ok")
            self.assertEqual([r.method for r in calls], ["GET", "GET"])
            self.assertEqual(result["coverage"]["request_accounting"]["reserved_http_requests"], 2)
            client.close()

    def test_network_timeout_http_and_redirect_errors_remain_distinct(self):
        seed = "https://www.tourismbank.ir/"; destination = "https://www.tourismbank.ir/mobile"
        cases = [
            (lambda req: (_ for _ in ()).throw(httpx.ConnectError("fixture")), "network_unavailable", "error"),
            (lambda req: (_ for _ in ()).throw(httpx.ReadTimeout("fixture")), "timeout", "error"),
            (lambda req: httpx.Response(403), "http_error", "error"),
            (lambda req: httpx.Response(302, headers={"location": "/other"}), "redirect_limit", "blocked"),
        ]
        for handler, code, status in cases:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as td:
                _, client = profile_config(Path(td), seed, handler)
                result = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                       destination, authorization(destination), client,
                                       observed_reference=observed(destination), budget=RequestBudget())
                self.assertEqual(result["status"], status)
                self.assertEqual(result["error"]["code"], code)
                if code == "http_error": self.assertEqual(result["error"]["http_status"], "403")
                client.close()

    def test_redirect_target_is_never_requested_when_exact_hop_authorization_is_unavailable(self):
        seed = "https://www.tourismbank.ir/"; destination = "https://www.tourismbank.ir/mobile"
        calls = []
        def handler(request):
            calls.append(str(request.url))
            return httpx.Response(302, headers={"location": "/redirect-target"})
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, handler)
            result = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                   destination, authorization(destination), client,
                                   observed_reference=observed(destination), budget=RequestBudget())
            self.assertEqual(result["error"]["code"], "redirect_limit")
            self.assertEqual(calls, [destination])
            client.close()

    def test_response_byte_limit_is_a_distinct_source_client_error(self):
        seed = "https://www.tourismbank.ir/"; destination = "https://www.tourismbank.ir/mobile"
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, lambda req: httpx.Response(
                200, headers={"content-type": "text/html"}, content=b"x" * 5000))
            auth = ExplicitAuthorization("tourism", destination, "GET", 4, 1024,
                                         "2026-12-07T08:00:00+00:00", "fixture-owner-approval", 8, 12)
            result = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                   destination, auth, client, observed_reference=observed(destination),
                                   budget=RequestBudget())
            self.assertEqual(result["error"]["code"], "response_too_large")
            self.assertEqual(result["status"], "blocked")
            client.close()

    def test_source_error_failure_preserves_cumulative_reservation(self):
        seed = "https://www.tourismbank.ir/"; destination = "https://www.tourismbank.ir/mobile"
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, lambda req: httpx.Response(200,
                                     headers={"content-type": "text/plain"}, content=b"not html"))
            result = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                   destination, authorization(destination), client,
                                   observed_reference=observed(destination), budget=RequestBudget())
            self.assertEqual(result["error"]["code"], "unsupported_content_type")
            self.assertEqual(result["data"]["request_accounting"]["reserved_http_requests"], 2)
            client.close()

    def test_replay_is_offline_and_has_zero_network_reservation(self):
        seed = "https://www.tourismbank.ir/"; destination = "https://www.tourismbank.ir/mobile"
        body = b"<main><h1>Captured page</h1></main>"; digest = hashlib.sha256(body).hexdigest()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); replay = root / "replay"; replay.mkdir()
            (replay / "mobile.body").write_bytes(body)
            (replay / "mobile.json").write_text(json.dumps({
                "requested_url": destination, "url": destination, "status_code": 200,
                "content_type": "text/html", "response_bytes": len(body), "sha256": digest,
                "observed_at": "2026-11-29T19:16:22.487047+00:00",
            }), encoding="utf-8")
            _, client = profile_config(root, seed, replay_directory="replay")
            result = read_selected(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                   destination, authorization(destination), client,
                                   observed_reference=observed(destination), budget=RequestBudget())
            self.assertEqual(result["freshness"], "offline")
            self.assertEqual(result["coverage"]["request_accounting"]["actual_http_requests"], 0)
            self.assertEqual(result["coverage"]["request_accounting"]["reserved_http_requests"], 0)
            client.close()

    def test_two_step_adapter_transfers_provenance_authorization_and_request_accounting(self):
        seed = "https://www.tourismbank.ir/"; destination = "https://www.tourismbank.ir/mobile"
        bodies = {seed: '<main><a href="/mobile">همراه بانک</a></main>'.encode('utf-8'),
                  destination: b"<main><h1>Mobile</h1></main>"}
        def write_replay(replay, url, body):
            digest = hashlib.sha256(body).hexdigest(); name = hashlib.sha256(url.encode()).hexdigest()
            (replay / f"{name}.body").write_bytes(body)
            (replay / f"{name}.json").write_text(json.dumps({
                "requested_url": url, "url": url, "status_code": 200, "content_type": "text/html",
                "response_bytes": len(body), "sha256": digest, "observed_at": "2026-11-29T19:16:22.487047+00:00",
            }), encoding="utf-8")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); replay = root / "replay"; replay.mkdir()
            write_replay(replay, seed, bodies[seed]); write_replay(replay, destination, bodies[destination])
            profile, client = profile_config(root, seed, replay_directory="replay")
            approvals = {seed: authorization(seed), destination: authorization(destination)}
            adapter = AuthorizedDiscoveryAdapter(BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                                                 client, approvals)
            first = adapter.call("digital_systems_discover", {"source_url": seed})
            self.assertEqual(first.status, "ok")
            self.assertIn("authorization", first.data)
            link = first.data["references"][0]
            self.assertEqual(link["authorization_status"], "authorized_exact_url")
            self.assertIn(link["url"], adapter.observed_references)
            second = adapter.call("digital_systems_read_selected", {"destination_url": destination})
            self.assertEqual(second.status, "ok")
            self.assertEqual(second.data["authorization"]["exact_url"], destination)
            self.assertEqual(second.coverage["destination_parent_evidence"]["url"], seed)
            self.assertEqual(second.coverage["request_accounting"]["actual_http_requests"], 0)
            self.assertIn("Mobile", second.data["content"]["headings"])
            client.close()

    def test_adapter_preserves_exact_authorization_on_http_failure(self):
        seed = "https://www.tourismbank.ir/"; requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(403)
        with tempfile.TemporaryDirectory() as td:
            _, client = profile_config(Path(td), seed, handler)
            adapter = AuthorizedDiscoveryAdapter(
                BankSources("tourism", frozenset({"www.tourismbank.ir"}), (seed,)),
                client, {seed: authorization(seed)},
            )
            result = adapter.call("digital_systems_discover", {"source_url": seed})
            self.assertEqual(result.status, "error")
            self.assertEqual(result.error["code"], "http_error")
            self.assertEqual(result.error["http_status"], "403")
            self.assertEqual(result.data["authorization"]["exact_url"], seed)
            self.assertEqual(len(requests), 1)
            client.close()


if __name__ == "__main__":
    unittest.main()
