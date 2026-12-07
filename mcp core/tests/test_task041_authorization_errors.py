from __future__ import annotations

import hashlib
import json
import socket
import ssl
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.authorization import ReadAuthorization, ReadAuthorizationProvider
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.registry import PublicRegistry
from shahab_mcp_core.source import SourceClient, SourceError
from tests.test_independent_transport_observer import IndependentTransportObserver


class VariantProvider(ReadAuthorizationProvider):
    def __init__(self, variant):
        self.variant = variant
        self.calls = 0

    def authorize_read(self, *, bank_id, session_id, operation, exact_url, reference):
        self.calls += 1
        now = datetime.now(timezone.utc)
        values = {"bank_id": bank_id, "session_id": session_id, "operation": operation,
                  "exact_url": exact_url, "method": "GET", "authorization_ref": "test-ref",
                  "expires_at_utc": (now + timedelta(minutes=5)).isoformat(), "max_bytes": 1000000}
        if self.variant == "wrong_bank": values["bank_id"] = "other-bank"
        elif self.variant == "wrong_session": values["session_id"] = "other-session"
        elif self.variant == "wrong_operation": values["operation"] = "other-operation"
        elif self.variant == "wrong_url": values["exact_url"] += "?mutated=1"
        elif self.variant == "post": values["method"] = "POST"
        elif self.variant == "expired": values["expires_at_utc"] = (now - timedelta(seconds=1)).isoformat()
        elif self.variant == "invalid_limit": values["max_bytes"] = 0
        elif self.variant == "empty_reference": values["authorization_ref"] = " "
        return ReadAuthorization(**values)

    def reserve_dispatch(self, **kwargs):
        return {"reserved": True}

    def record_response_bytes(self, reservation, count):
        return reservation.get("reserved") is True

    def settle_dispatch(self, reservation, *, response_bytes, outcome):
        return None

    def authorize_replay(self, *, bank_id, session_id, operation, method, request_sha256, artifact):
        return bank_id == "tourism_0_2_8" and operation == "read_source" and method == "GET" and len(request_sha256) == 64


class Task041AuthorizationAndErrorsTests(unittest.TestCase):
    def test_bad_reference_grants_are_blocked_before_transport(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); replay = root / "replay"; replay.mkdir()
            seed_url = "https://www.tourismbank.ir/"
            target_url = "https://www.tourismbank.ir/fa/weblink/42898-همراه-بانک.html"
            seed_body = (Path(__file__).parent / "fixtures/task041/real/tourism/seed.body").read_bytes()
            target_body = b"<main>unreachable</main>"
            for name, url, body in (("seed", seed_url, seed_body), ("target", target_url, target_body)):
                digest = hashlib.sha256(body).hexdigest()
                (replay / f"{name}.body").write_bytes(body)
                (replay / f"{name}.json").write_text(json.dumps({
                    "requested_url": url, "url": url, "status_code": 200,
                    "content_type": "text/html", "response_bytes": len(body),
                    "sha256": digest, "observed_at": "2026-12-07T10:15:00+00:00",
                }), encoding="utf-8")
            profile_path = root / "config" / "bank_profile.json"; profile_path.parent.mkdir()
            profile_path.write_text(json.dumps({
                "schema_version": 1, "bank_id": "tourism_0_2_8", "bank_name": "Tourism",
                "tool_prefix": "tb", "official_domains": ["www.tourismbank.ir"],
                "base_url": "https://www.tourismbank.ir/",
                "source_routes": {"digital_systems": [seed_url]}, "category_routes": {}, "selectors": {},
                "runtime": {"state_dir": "state", "evidence_dir": "evidence", "replay_directory": "replay"},
            }), encoding="utf-8")
            loaded = load_profile(profile_path)
            observer = IndependentTransportObserver(lambda request: httpx.Response(500, content=b"unexpected network"))
            for variant in ("wrong_bank", "wrong_session", "wrong_operation", "wrong_url", "post",
                            "expired", "invalid_limit", "empty_reference"):
                provider = VariantProvider(variant)
                client = SourceClient(loaded, transport=observer)
                adapter = GenericBankAdapter(loaded, client=client, registry=PublicRegistry(loaded),
                                             authorization_provider=provider)
                discovery = adapter.call("digital_systems", {})
                row = next(item for item in discovery.data["external_references"] if item.get("url") == target_url)
                result = adapter.call("read_page", {"reference_id": row["reference_id"]})
                self.assertEqual(result.status, "blocked", variant)
                self.assertFalse(result.data)
                self.assertEqual(provider.calls, 1, variant)
                self.assertEqual(observer.events, [], variant)
                client.close()
            # A caller-supplied or cross-session reference is rejected before the trusted host is consulted.
            provider = VariantProvider("valid")
            client = SourceClient(loaded, transport=observer)
            adapter = GenericBankAdapter(loaded, client=client, registry=PublicRegistry(loaded),
                                         authorization_provider=provider)
            forged = adapter.call("read_page", {"reference_id": "forged-reference"})
            self.assertEqual(forged.status, "blocked")
            self.assertEqual(provider.calls, 0)
            client.close()

    def test_network_causes_and_http_status_remain_distinct(self):
        cases = [
            ("dns_error", lambda request: _raise_connect(request, socket.gaierror("resolver failed"))),
            ("tls_error", lambda request: _raise_connect(request, ssl.SSLError("certificate handshake failed"))),
            ("network_unavailable", lambda request: _raise_connect(request, OSError("connection reset"))),
            ("timeout", lambda request: (_ for _ in ()).throw(httpx.ReadTimeout("slow", request=request))),
            ("http_error", lambda request: httpx.Response(404, headers={"content-type": "text/plain"}, content=b"missing")),
        ]
        for expected, responder in cases:
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as td:
                observer = IndependentTransportObserver(responder)
                profile_path = Path(td) / "config" / "bank_profile.json"; profile_path.parent.mkdir()
                profile_path.write_text(json.dumps({
                    "schema_version": 1, "bank_id": "error_fixture", "bank_name": "Error Fixture",
                    "tool_prefix": "err", "official_domains": ["bank.example.test"],
                    "base_url": "https://bank.example.test/", "source_routes": {}, "category_routes": {},
                    "selectors": {}, "runtime": {"state_dir": "state", "evidence_dir": "evidence"},
                }), encoding="utf-8")
                client = SourceClient(load_profile(profile_path), transport=observer)
                with self.assertRaises(SourceError) as caught:
                    client.fetch("https://bank.example.test/item", accept="text/plain")
                self.assertEqual(caught.exception.code, expected)
                if expected == "http_error": self.assertEqual(caught.exception.status_code, 404)
                self.assertEqual(len(observer.events), 1)
                client.close()


def _raise_connect(request, cause):
    try:
        raise httpx.ConnectError("connection failed", request=request) from cause
    except httpx.ConnectError:
        raise


if __name__ == "__main__":
    unittest.main(verbosity=2)
