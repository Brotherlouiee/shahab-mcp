"""Offline fake-provider tests only: no network/browser, no live acceptance."""
from dataclasses import asdict, replace
import hashlib
import json
import unittest

from shahab_mcp_core.public_navigation import PublicNavigationRule, PublicNavigationScope
from shahab_mcp_core.public_navigation_adapter import (
    BrowserDocumentSnapshot, BrowserLinkObservation, BrowserNavigationHop,
    BrowserNavigationReceipt, OrdinaryBrowserProviderError, PublicNavigationAdapter,
)

HOST = "https://public.example.com"
SOURCE = HOST + "/list"
TARGET = HOST + "/detail?code=1364527&session=Session-Secret-Ab%2B&cs=Opaque-checksum"
REDIRECT = HOST + "/detail-final?session=Second-Ephemeral"
CONTEXT = "anonymous-browser"
DOC = "observed-document-1"
PIN = "8.8.8.8"
DIGEST = hashlib.sha256(b"source public document").hexdigest()
FINAL_DIGEST = hashlib.sha256(b"final public document").hexdigest()


def link(**changes):
    base = BrowserLinkObservation(
        context_id=CONTEXT, document_id=DOC, source_url=SOURCE, source_sha256=DIGEST,
        occurrence_id="visible-anchor", href=TARGET, label="Public ruling",
        pinned_public_ip=PIN, visible=True, read_only=True, access_state="public",
        ordinary_anonymous=True)
    return replace(base, **changes)


def snapshot(**changes):
    base = BrowserDocumentSnapshot(CONTEXT, DOC, SOURCE, DIGEST, PIN, "public",
                                   True, "Review a public ruling.", (link(),))
    return replace(base, **changes)


class FixtureProvider:
    """Pure synthetic fixture, not a provider or browser implementation."""
    def __init__(self):
        self.snapshot = snapshot()
        self.current_link = self.snapshot.links[0]
        self.observe_count = self.revalidate_count = self.click_count = self.verify_count = 0
        self.verify_ok = True
        self.mode = "normal"

    def observe_public_document(self, context_id):
        self.observe_count += 1
        return self.snapshot

    def revalidate_visible_link(self, **kwargs):
        self.revalidate_count += 1
        assert kwargs == dict(context_id=CONTEXT, document_id=DOC, source_sha256=DIGEST,
                              occurrence_id="visible-anchor")
        return self.current_link

    def click_exact_visible_link(self, auth):
        self.click_count += 1
        assert auth.context_id == CONTEXT and auth.occurrence_id == "visible-anchor"
        assert auth.exact_href == TARGET and auth.pinned_public_ip == PIN
        if self.mode == "network_fail":
            raise OSError("private details MUST NOT be exposed")
        if self.mode != "no_admission":
            fresh_link = (replace(self.current_link, document_id="changed-after-revalidation")
                          if self.mode == "changed_during_click" else self.current_link)
            auth.authorize_initial(url=TARGET, pinned_public_ip=PIN, observation=fresh_link)
        hops = (BrowserNavigationHop(TARGET, PIN, 200, True),)
        final_url = TARGET
        if self.mode in ("redirect", "redirect_leak", "cross_host", "private_redirect", "unadmitted_redirect"):
            to = "https://outside.com/final" if self.mode == "cross_host" else REDIRECT
            pin = "10.0.0.1" if self.mode == "private_redirect" else PIN
            if self.mode != "unadmitted_redirect":
                auth.authorize_redirect(from_url=TARGET, to_url=to, status=302, pinned_public_ip=pin)
            hops = (BrowserNavigationHop(TARGET, PIN, 302, True),
                    BrowserNavigationHop(to, pin, 200, True))
            final_url = to
        if self.mode == "swallowed_scope_denial":
            try:
                auth.authorize_redirect(from_url=TARGET, to_url="https://outside.com/final",
                                        status=302, pinned_public_ip=PIN)
            except OrdinaryBrowserProviderError:
                pass
        final = BrowserDocumentSnapshot(CONTEXT, "new-browser-document", final_url, FINAL_DIGEST,
                                        PIN, "public", True, "Article 58 was amended.", ())
        if self.mode == "challenge":
            final = replace(final, access_state="challenge")
        if self.mode == "redirect_leak":
            final = replace(final, public_text="Public text Session-Secret-Ab+ Opaque-checksum")
        if self.mode == "stale_document":
            final = replace(final, document_id=DOC)
        if self.mode == "wrong_final_hash":
            final = replace(final, source_sha256="b"*64)
        if self.mode == "fake_tls":
            hops = (BrowserNavigationHop(TARGET, PIN, 200, False),)
        if self.mode == "fake_status":
            hops = (BrowserNavigationHop(TARGET, PIN, 403, True),)
        if self.mode == "fake_pin":
            hops = (BrowserNavigationHop(TARGET, "1.1.1.1", 200, True),)
        receipt = BrowserNavigationReceipt(
            nonce=auth.nonce, provider_receipt_id="fixture-receipt",
            context_id=CONTEXT, source_document_id=DOC, source_sha256=DIGEST,
            occurrence_id="visible-anchor", hops=hops,
            final_document_sha256=FINAL_DIGEST, final_document=final)
        if self.mode == "fake_nonce":
            receipt = replace(receipt, nonce="forged-nonce")
        if self.mode == "fake_context":
            receipt = replace(receipt, context_id="different-context")
        if self.mode == "fake_occurrence":
            receipt = replace(receipt, occurrence_id="different-anchor")
        self.snapshot = final
        return receipt

    def verify_navigation_receipt(self, receipt, authorization):
        self.verify_count += 1
        return self.verify_ok


class PublicNavigationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.
        self.scope = PublicNavigationScope(
            authority_sha256="a"*64, origin=HOST,
            rules=(PublicNavigationRule("/list"),
                   PublicNavigationRule("/detail", ("code", "session", "cs")),
                   PublicNavigationRule("/detail-final", ("session",))),
            approved_at=990., expires_at=1010.)
        self.provider = FixtureProvider()
        self.adapter = self._adapter()

    def _adapter(self):
        return PublicNavigationAdapter(self.scope, CONTEXT, self.provider, clock=lambda: self.now)

    def _handle(self):
        result = self.adapter.list_public_links()
        self.assertEqual(result.status, "ok")
        self.assertEqual(len(result.links), 1)
        self.assertFalse(result.live_acceptance)
        return result.links[0].handle.handle_id

    def _no_secret(self, result):
        view = json.dumps(asdict(result))
        for value in (TARGET, CONTEXT, DOC, "Session-Secret", "Opaque-checksum",
                      "Second-Ephemeral", "session=", "fixture-receipt",
                      "visible-anchor", "private details"):
            self.assertNotIn(value, view)
        self.assertFalse(result.network_authority)
        self.assertFalse(result.live_acceptance)

    def test_unavailable_provider_is_typed_and_never_live(self):
        adapter = PublicNavigationAdapter(self.scope, CONTEXT, None, clock=lambda: self.now)
        self.assertFalse(adapter.available)
        result = adapter.list_public_links()
        self.assertEqual(result.code, "ordinary_browser_provider_unavailable")
        self.assertFalse(result.provider_available)
        self.assertFalse(result.navigation_attempted)
        self._no_secret(result)

    def test_exact_initial_click_valid_receipt_and_single_use_handle(self):
        handle = self._handle()
        result = self.adapter.follow_public_link(handle)
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.public_text, "Article 58 was amended.")
        self.assertTrue(result.browser_receipt_verified)
        self.assertTrue(result.navigation_attempted)
        self.assertEqual(result.source_sha256, FINAL_DIGEST)
        self._no_secret(result)
        duplicate = self.adapter.follow_public_link(handle)
        self.assertEqual(duplicate.code, "public_navigation_handle_unknown_or_consumed")
        self.assertEqual(self.provider.click_count, 1)
        self.assertEqual(self.provider.verify_count, 1)

    def test_repeat_list_reobserves_same_document_without_minting_or_clicking(self):
        self.assertEqual(self._handle(), self._handle())
        self.assertEqual(self.provider.observe_count, 2)
        self.assertEqual(self.provider.click_count, 0)

    def test_document_changed_relist_fail_closed(self):
        self._handle()
        self.provider.snapshot = replace(self.provider.snapshot, source_sha256="b"*64)
        result = self.adapter.list_public_links()
        self.assertEqual(result.code, "ordinary_browser_observation_changed")
        self.assertFalse(self.adapter.available)
        self.assertEqual(self.provider.click_count, 0)

    def test_changed_dom_occurrence_href_hash_pin_or_label_never_dispatch(self):
        for changes in (dict(href=TARGET+"&extra=x"), dict(document_id="new"),
                        dict(source_sha256="b"*64), dict(occurrence_id="other"),
                        dict(visible=False), dict(visible=1), dict(read_only=1), dict(pinned_public_ip="1.1.1.1"),
                        dict(label="changed")):
            with self.subTest(changes=changes):
                self.provider = FixtureProvider()
                self.adapter = self._adapter()
                handle = self._handle()
                self.provider.current_link = replace(self.provider.current_link, **changes)
                result = self.adapter.follow_public_link(handle)
                self.assertEqual(result.code, "ordinary_browser_observation_changed")
                self.assertFalse(result.navigation_attempted)
                self.assertEqual(self.provider.click_count, 0)
                self.assertFalse(self.adapter.available)

    def test_challenge_protected_unknown_or_nonanonymous_never_clicked(self):
        for changes in (dict(access_state="challenge"), dict(access_state="captcha"),
                        dict(access_state="denied"), dict(access_state="unknown"),
                        dict(ordinary_anonymous=False)):
            with self.subTest(changes=changes):
                self.provider = FixtureProvider()
                self.adapter = self._adapter()
                handle = self._handle()
                self.provider.current_link = replace(self.provider.current_link, **changes)
                result = self.adapter.follow_public_link(handle)
                self.assertEqual(result.code, "ordinary_browser_access_blocked")
                self.assertEqual(self.provider.click_count, 0)
                self.assertFalse(self.adapter.available)

    def test_initial_nonpublic_snapshot_denied_before_handles(self):
        self.provider.snapshot = replace(self.provider.snapshot, access_state="challenge")
        result = self.adapter.list_public_links()
        self.assertEqual(result.code, "ordinary_browser_access_blocked")
        self.assertEqual(result.links, ())
        self.assertFalse(result.navigation_attempted)

    def test_cross_host_private_hidden_write_anchors_not_exported(self):
        self.provider.snapshot = snapshot(links=(
            link(occurrence_id="cross", href="https://outside.com/list"),
            link(occurrence_id="hidden", visible=False),
            link(occurrence_id="nonpublic", pinned_public_ip="10.0.0.1"),
            link(occurrence_id="write", read_only=False), link(occurrence_id="good")))
        result = self.adapter.list_public_links()
        self.assertEqual(len(result.links), 1)
        self._no_secret(result)

    def test_only_exact_public_handle_is_accepted_not_url(self):
        self._handle()
        result = self.adapter.follow_public_link(TARGET)
        self.assertEqual(result.code, "public_navigation_handle_unknown_or_consumed")
        self.assertEqual(self.provider.click_count, 0)
        self._no_secret(result)

    def test_same_origin_preapproved_redirect_admitted_before_request(self):
        handle = self._handle()
        self.provider.mode = "redirect"
        result = self.adapter.follow_public_link(handle)
        self.assertEqual(result.status, "ok")
        self.assertTrue(result.browser_receipt_verified)
        self._no_secret(result)

    def test_changed_visible_observation_during_provider_click_must_be_denied(self):
        handle = self._handle()
        self.provider.mode = "changed_during_click"
        result = self.adapter.follow_public_link(handle)
        self.assertEqual(result.code, "ordinary_browser_scope_denied")
        self.assertFalse(result.browser_receipt_verified)
        self.assertFalse(self.adapter.available)

    def test_intermediate_query_values_also_redacted_in_final_document(self):
        handle = self._handle()
        self.provider.mode = "redirect_leak"
        result = self.adapter.follow_public_link(handle)
        self.assertEqual(result.status, "partial")
        self.assertTrue(result.browser_receipt_verified)
        self.assertTrue(result.text_redacted)
        self._no_secret(result)

    def test_cross_host_private_and_swallowed_denial_fail_closed(self):
        for mode in ("cross_host", "private_redirect", "swallowed_scope_denial"):
            with self.subTest(mode=mode):
                self.provider = FixtureProvider()
                self.adapter = self._adapter()
                handle = self._handle()
                self.provider.mode = mode
                result = self.adapter.follow_public_link(handle)
                self.assertIn(result.code, ("ordinary_browser_scope_denied", "ordinary_browser_receipt_invalid"))
                self.assertFalse(result.browser_receipt_verified)
                self.assertFalse(self.adapter.available)
                self.assertEqual(result.links, ())
                self._no_secret(result)

    def test_fake_receipt_no_admission_wrong_nonce_context_hash_hop_and_status(self):
        for mode in ("no_admission", "unadmitted_redirect", "fake_nonce", "fake_context",
                     "fake_occurrence", "stale_document", "wrong_final_hash", "fake_tls",
                     "fake_pin", "fake_status"):
            with self.subTest(mode=mode):
                self.provider = FixtureProvider()
                self.adapter = self._adapter()
                handle = self._handle()
                self.provider.mode = mode
                result = self.adapter.follow_public_link(handle)
                self.assertEqual(result.code, "ordinary_browser_receipt_invalid")
                self.assertFalse(result.browser_receipt_verified)
                self.assertFalse(self.adapter.available)
                self.assertEqual(result.public_text, "")
                self._no_secret(result)

    def test_provider_independent_receipt_verification_required(self):
        handle = self._handle()
        self.provider.verify_ok = False
        result = self.adapter.follow_public_link(handle)
        self.assertEqual(result.code, "ordinary_browser_receipt_invalid")
        self.assertEqual(self.provider.verify_count, 1)
        self.assertEqual(result.public_text, "")
        self.assertFalse(self.adapter.available)

    def test_challenge_after_navigation_is_not_a_success(self):
        handle = self._handle()
        self.provider.mode = "challenge"
        result = self.adapter.follow_public_link(handle)
        self.assertEqual(result.code, "ordinary_browser_access_blocked")
        self.assertFalse(result.browser_receipt_verified)
        self.assertTrue(result.navigation_attempted)
        self.assertFalse(self.adapter.available)

    def test_ambiguous_network_failure_burns_all_handles_and_never_replays(self):
        handle = self._handle()
        self.provider.mode = "network_fail"
        failed = self.adapter.follow_public_link(handle)
        self.assertEqual(failed.code, "ordinary_browser_network_failure")
        self.assertTrue(failed.navigation_attempted)
        self.assertFalse(self.adapter.available)
        self._no_secret(failed)
        again = self.adapter.follow_public_link(handle)
        self.assertEqual(again.code, "ordinary_browser_scope_denied")
        self.assertEqual(self.provider.click_count, 1)

    def test_legal_text_projection_redacts_session_checksum_urls_and_header_values(self):
        self.provider.snapshot = snapshot(
            public_text=("Public law text. " + TARGET + " Session-Secret-Ab+ "
                         "Opaque-checksum Cookie: secret-cookie\nFurther public text."),
            links=(link(label="Public link Session-Secret-Ab+ Opaque-checksum"),))
        result = self.adapter.list_public_links()
        self.assertEqual(result.status, "partial")
        self.assertTrue(result.text_redacted)
        self.assertIn("Public law text.", result.public_text)
        self.assertNotIn("secret-cookie", json.dumps(asdict(result)))
        self._no_secret(result)

    def test_two_handles_old_document_sibling_invalid_after_first_navigation(self):
        self.provider.snapshot = snapshot(links=(
            link(), link(occurrence_id="sibling", href=TARGET.replace("1364527", "1364528")),))
        listed = self.adapter.list_public_links()
        self.assertEqual(len(listed.links), 2)
        result = self.adapter.follow_public_link(listed.links[0].handle.handle_id)
        self.assertTrue(result.browser_receipt_verified)
        stale = self.adapter.follow_public_link(listed.links[1].handle.handle_id)
        self.assertEqual(stale.code, "public_navigation_handle_unknown_or_consumed")
        self.assertEqual(self.provider.click_count, 1)

    def test_scope_expiration_pre_dispatch_rejects(self):
        handle = self._handle()
        self.now = 1010.
        result = self.adapter.follow_public_link(handle)
        self.assertEqual(result.code, "ordinary_browser_scope_denied")
        self.assertEqual(self.provider.click_count, 0)
        self.assertFalse(result.navigation_attempted)


if __name__ == "__main__":
    unittest.main()
