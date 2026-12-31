"""Offline security/lineage checks; no network or browser action."""
from dataclasses import asdict
import hashlib
import json
import pickle
import unittest

from shahab_mcp_core.public_navigation import (
    PublicNavigationError,
    PublicNavigationRegistry,
    PublicNavigationRule,
    PublicNavigationScope,
)


class PublicNavigationTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.source = "https://portal.example.com/public/list"
        self.target = "https://portal.example.com/public/detail?code=123&session=Opaque-Aa%2B7&cs=opaque%3D"
        self.digest = hashlib.sha256(b"public visible source document").hexdigest()
        self.pin = "8.8.8.8"  # synthetic globally routable address; no I/O
        self.scope = self._scope()
        self.registry = PublicNavigationRegistry(self.scope, clock=lambda: self.now)

    def _scope(self, **kwargs):
        values = dict(authority_sha256="a" * 64, origin="https://portal.example.com",
                      rules=(PublicNavigationRule("/public/list"),
                             PublicNavigationRule("/public/detail", ("code", "session", "cs"))),
                      approved_at=990.0, expires_at=1010.0)
        values.update(kwargs)
        return PublicNavigationScope(**values)

    def _register(self, **kwargs):
        values = dict(context_id="public-browser-context", document_id="dom-document",
                      source_url=self.source, source_sha256=self.digest, observed_link_id="anchor-1",
                      href=self.target, visible=True, read_only=True, access_state="public",
                      pinned_public_ip=self.pin)
        values.update(kwargs)
        return self.registry.register_visible_link(**values)

    def _consume(self, handle, **kwargs):
        values = dict(handle_id=handle.handle_id, context_id="public-browser-context",
                      document_id="dom-document", source_url=self.source,
                      source_sha256=self.digest, access_state="public", pinned_public_ip=self.pin)
        values.update(kwargs)
        return self.registry.consume_for_navigation(**values)

    def test_exact_href_kept_only_inside_host_and_report_is_opaque(self):
        handle = self._register()
        visible = json.dumps(asdict(handle))
        for value in (self.target, "Opaque-Aa", "session=", "cs=", "public-browser-context"):
            self.assertNotIn(value, visible)
            self.assertNotIn(value, repr(handle))
            self.assertNotIn(value, repr(self.registry))
        self.assertEqual(handle.source_sha256, self.digest)
        self.assertFalse(handle.network_authority)
        self.assertEqual(len(handle.occurrence_sha256), 64)
        target = self._consume(handle)
        self.assertEqual(target.url, self.target)
        self.assertEqual(target.context_id, "public-browser-context")
        self.assertEqual(target.pinned_public_ip, self.pin)
        self.assertNotIn("Opaque", repr(target))
        with self.assertRaises(TypeError):
            pickle.dumps(target)
        with self.assertRaises(AttributeError):
            target._exact_url = "https://outside.com/"
        with self.assertRaises(TypeError):
            pickle.dumps(self.registry)

    def test_handle_single_use_and_same_observation_cannot_be_reissued(self):
        handle = self._register()
        self._consume(handle)
        with self.assertRaisesRegex(PublicNavigationError, "unknown_or_consumed"):
            self._consume(handle)
        with self.assertRaisesRegex(PublicNavigationError, "document_retired"):
            self._register()
        with self.assertRaisesRegex(PublicNavigationError, "document_retired"):
            self._register(observed_link_id="anchor-2")

    def test_only_one_pending_navigation_from_a_document_and_new_doc_can_register(self):
        first = self._register()
        other = self._register(observed_link_id="anchor-2",
                               href=self.target.replace("code=123", "code=456"))
        self._consume(first)
        with self.assertRaisesRegex(PublicNavigationError, "unknown_or_consumed"):
            self._consume(other)
        fresh = self._register(document_id="new-browser-document")
        self._consume(fresh, document_id="new-browser-document")
        with self.assertRaisesRegex(PublicNavigationError, "document_retired"):
            self._register(document_id="dom-document")

    def test_new_document_invalidates_outstanding_handles_and_rejects_stale_document(self):
        old = self._register()
        current = self._register(document_id="new-browser-document")
        with self.assertRaisesRegex(PublicNavigationError, "unknown_or_consumed"):
            self._consume(old)
        with self.assertRaisesRegex(PublicNavigationError, "document_retired"):
            self._register()
        self._consume(current, document_id="new-browser-document")

    def test_same_document_identity_cannot_change_witness(self):
        self._register()
        with self.assertRaisesRegex(PublicNavigationError, "observation_mismatch"):
            self._register(source_sha256="b" * 64, observed_link_id="anchor-2")

    def test_registered_anchor_cannot_be_rebound_to_different_target(self):
        self._register()
        with self.assertRaisesRegex(PublicNavigationError, "observation_replay"):
            self._register(href=self.target.replace("code=123", "code=456"))

    def test_another_context_cannot_register_or_consume_and_attempt_burns_handle(self):
        handle = self._register()
        with self.assertRaisesRegex(PublicNavigationError, "context_mismatch"):
            self._register(context_id="other")
        with self.assertRaisesRegex(PublicNavigationError, "context_mismatch"):
            self._consume(handle, context_id="other")
        with self.assertRaisesRegex(PublicNavigationError, "unknown_or_consumed"):
            self._consume(handle)

    def test_document_id_digest_and_url_bound(self):
        for field, value in (("document_id", "other-document"),
                             ("source_sha256", "b" * 64),
                             ("source_url", "https://portal.example.com/public/detail?code=2")):
            with self.subTest(field=field):
                self.registry = PublicNavigationRegistry(self.scope, clock=lambda: self.now)
                handle = self._register()
                with self.assertRaisesRegex(PublicNavigationError, "observation_mismatch"):
                    self._consume(handle, **{field: value})

    def test_same_handle_cannot_be_consumed_in_another_grant(self):
        handle = self._register()
        self.registry = PublicNavigationRegistry(self._scope(authority_sha256="b"*64),
                                                  clock=lambda: self.now)
        with self.assertRaisesRegex(PublicNavigationError, "unknown_or_consumed"):
            self._consume(handle)

    def test_hidden_interactive_or_unreviewed_link_denied(self):
        for changes in (dict(visible=False), dict(read_only=False),
                        dict(visible=1), dict(read_only="true"),
                        dict(link_kind="button"), dict(observed_link_id="")):
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(PublicNavigationError, "reviewed_visible_anchor"):
                    self._register(**changes)

    def test_protected_auth_challenge_and_unknown_access_states_denied(self):
        for state in ("unknown", "challenge", "captcha", "auth_required", "denied", ""):
            with self.subTest(state=state):
                with self.assertRaisesRegex(PublicNavigationError, "access_blocked"):
                    self._register(access_state=state)
        handle = self._register()
        with self.assertRaisesRegex(PublicNavigationError, "access_blocked"):
            self._consume(handle, access_state="challenge")
        with self.assertRaisesRegex(PublicNavigationError, "unknown_or_consumed"):
            self._consume(handle)

    def test_private_pin_rejected_at_both_boundaries(self):
        for pin in ("10.1.2.3", "127.0.0.1", "169.254.1.1", "::1", "fc00::1",
                    "100.64.2.3", "224.0.0.1", "::ffff:8.8.8.8", "fe80::1%local", "0.0.0.0"):
            with self.subTest(pin=pin):
                with self.assertRaisesRegex(PublicNavigationError, "destination_not_public"):
                    self._register(pinned_public_ip=pin)
        handle = self._register()
        with self.assertRaisesRegex(PublicNavigationError, "destination_not_public"):
            self._consume(handle, pinned_public_ip="10.0.0.1")

    def test_changed_public_pin_requires_new_observation(self):
        handle = self._register()
        with self.assertRaisesRegex(PublicNavigationError, "pin_changed"):
            self._consume(handle, pinned_public_ip="1.1.1.1")

    def test_noncanonical_nonpublic_or_unapproved_targets_not_modified(self):
        rejected = [
            "http://portal.example.com/public/detail?code=123",
            "https://www.portal.example.com/public/detail?code=123",
            "https://portal.example.com.evil.com/public/detail?code=123",
            "https://portal.example.com:443/public/detail?code=123",
            "https://portal.example.com@evil.com/public/detail?code=123",
            "https://portal.example.com/private/detail?code=123",
            "https://portal.example.com/public/detail/../detail?code=123",
            "https://portal.example.com/public//detail?code=123",
            "https://portal.example.com/public/%64etail?code=123",
            "https://portal.example.com/public/detail?code=123#anchor",
            "https://portal.example.com/public/detail?code=123%0d%0a",
            "https://portal.example.com/public/detail?code=%",
            "https://127.0.0.1/public/detail?code=123",
            "/public/detail?code=123",
            "https://portal.example.com/public/detail?code=123\\evil",
        ]
        for url in rejected:
            with self.subTest(url=url):
                with self.assertRaisesRegex(PublicNavigationError, "url_outside_scope"):
                    self._register(href=url)

    def test_query_keys_must_be_exact_and_unique(self):
        base = "https://portal.example.com/public/detail?"
        for query in ("code=x&token=bad", "code=1&code=2", "code", "code=1;action=write",
                      "code=x&session=s&session=t", "CODE=x", ""):
            with self.subTest(query=query):
                with self.assertRaisesRegex(PublicNavigationError, "query_outside_scope"):
                    self._register(href=base + query)

    def test_source_must_be_exact_and_reviewed(self):
        with self.assertRaisesRegex(PublicNavigationError, "url_outside_scope"):
            self._register(source_url="https://outside.com/public/list")
        with self.assertRaisesRegex(PublicNavigationError, "query_outside_scope"):
            self._register(source_url=self.source+"?unreviewed=x")
        with self.assertRaisesRegex(PublicNavigationError, "observation"):
            self._register(source_sha256="not-a-hash")
        with self.assertRaisesRegex(PublicNavigationError, "same_document"):
            self._register(href=self.source)

    def test_scope_invalid_urls_paths_lifetime_and_authority(self):
        for origin in ("https://127.0.0.1", "https://localhost", "https://foo.local",
                       "https://0x7f000001", "https://portal.example.com:443",
                       "https://user@portal.example.com", "http://portal.example.com"):
            with self.subTest(origin=origin):
                with self.assertRaises(PublicNavigationError):
                    self._scope(origin=origin)
        for path in ("/x/../y", "/%2f", "//x", "/x?y", "x"):
            with self.subTest(path=path), self.assertRaises(PublicNavigationError):
                PublicNavigationRule(path)
        for values in (dict(authority_sha256="bad"), dict(expires_at=float("inf")),
                       dict(expires_at=990), dict(rules=()),
                       dict(rules=(PublicNavigationRule("/x"), PublicNavigationRule("/x")))):
            with self.subTest(values=values), self.assertRaises(PublicNavigationError):
                self._scope(**values)

    def test_expiry_at_boundary_close_and_context_invalidated(self):
        handle = self._register()
        self.now = 1010
        with self.assertRaisesRegex(PublicNavigationError, "scope_inactive"):
            self._consume(handle)
        self.now = 1000
        with self.assertRaisesRegex(PublicNavigationError, "registry_closed"):
            self._register()
        self.registry = PublicNavigationRegistry(self.scope, clock=lambda: self.now)
        handle = self._register()
        self.registry.invalidate_context("public-browser-context")
        with self.assertRaisesRegex(PublicNavigationError, "registry_closed"):
            self._consume(handle)
        self.registry = PublicNavigationRegistry(self.scope, clock=lambda: self.now)
        self.registry.close()
        with self.assertRaisesRegex(PublicNavigationError, "registry_closed"):
            self._register()

    def test_future_scope_cannot_be_used(self):
        self.now = 989
        with self.assertRaisesRegex(PublicNavigationError, "scope_inactive"):
            self._register()

    def test_errors_never_echo_query_tokens(self):
        raw = self.target + "&unknown=PrivateSecret123"
        try:
            self._register(href=raw)
        except PublicNavigationError as exc:
            self.assertNotIn("PrivateSecret123", str(exc))
            self.assertNotIn("Opaque-Aa", repr(exc))
        else:
            self.fail("unreviewed query accepted")


if __name__ == "__main__":
    unittest.main()
