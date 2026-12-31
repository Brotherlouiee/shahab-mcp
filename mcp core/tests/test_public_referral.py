"""Offline public cross-origin referral tests; no HTTP or browser dispatch."""
import unittest

from shahab_mcp_core.public_referral import (
    derive_public_referrer, validate_public_referrer_pairs,
)


SOURCE = "https://public.example.org/news/15498"
TARGET = "https://media.example.org/docs/law.pdf"
DOMAINS = {"public.example.org", "media.example.org"}
PAIRS = [{"source_origin": "https://public.example.org", "target_origin": "https://media.example.org"}]
HEADER = "strict-origin-when-cross-origin"
LINK = f'<a href="{TARGET}">Public law PDF</a>'


class PublicReferrerTests(unittest.TestCase):
    def derive(self, html=LINK, *, source=SOURCE, target=TARGET, header=HEADER, pairs=PAIRS, domains=DOMAINS):
        return derive_public_referrer(html.encode(), source, target, header, pairs, domains)

    def test_exact_visible_public_link_origin_only(self):
        self.assertEqual(validate_public_referrer_pairs(PAIRS, DOMAINS), PAIRS)
        self.assertEqual(self.derive(), "https://public.example.org/")
        self.assertEqual(self.derive('<a href="//media.example.org/docs/law.pdf" target="_blank">PDF</a>'),
                         "https://public.example.org/")
        self.assertEqual(self.derive(f'<a href="{TARGET}"><img alt="PDF" src="/public-icon.png"></a>'),
                         "https://public.example.org/")
        self.assertEqual(self.derive(pairs=[]), None)

    def test_policy_must_be_explicit_and_no_meta_override(self):
        for header in (None, "", "no-referrer", "unsafe-url", "origin", "same-origin",
                       "strict-origin", "no-referrer, strict-origin-when-cross-origin",
                       "strict-origin-when-cross-origin, no-referrer"):
            with self.subTest(header=header):
                self.assertIsNone(self.derive(header=header))
        for meta in (
            '<meta name="referrer" content="no-referrer">',
            '<meta NAME="REFERRER" content="strict-origin-when-cross-origin">',
            '<meta http-equiv="Referrer-Policy" content="unsafe-url">',
            '<meta http-equiv="refresh" content="0;url=/other">',
            '<base href="https://other.example.org/">',
        ):
            self.assertIsNone(self.derive(meta + LINK))

    def test_link_referrer_override_and_ambiguous_occurrences(self):
        for attr in (
            'rel="noreferrer"', 'rel="noopener NoReFeRrEr"', 'referrerpolicy="no-referrer"',
            'referrerpolicy="strict-origin-when-cross-origin"', 'referrerpolicy=""',
            'onclick="return false"', 'ping="https://outside.example.org/"',
            'attributionsrc="https://outside.example.org/"',
        ):
            with self.subTest(attr=attr):
                altered = f'<a href="{TARGET}" {attr}>PDF</a>'
                self.assertIsNone(self.derive(altered))
                self.assertIsNone(self.derive(LINK + altered))
        self.assertEqual(self.derive(f'<a href="{TARGET}" rel="noopener">PDF</a>'),
                         "https://public.example.org/")

    def test_no_hidden_or_nonvisible_dom_evidence(self):
        for html in (
            f'<a href="{TARGET}" hidden>PDF</a>',
            f'<div hidden>{LINK}</div>',
            f'<div inert>{LINK}</div>',
            f'<div aria-hidden=" TRUE ">{LINK}</div>',
            f'<div style="display: none !important">{LINK}</div>',
            f'<div style="visibility:hidden">{LINK}</div>',
            f'<div style="opacity:0">{LINK}</div>',
            f'<div class="d-none">{LINK}</div>',
            f'<template>{LINK}</template>',
            f'<noscript>{LINK}</noscript>',
            f'<details>{LINK}</details>',
            f'<a href="{TARGET}"></a>',
            f'<a href="{TARGET}"><!--only a comment--></a>',
            f'<a href="{TARGET}"><span hidden>PDF</span></a>',
            f'<script>const url="{TARGET}";</script>',
            f'<div data-url="{TARGET}">PDF</div>',
            f'<link rel="prefetch" href="{TARGET}">',
            f'<div>{TARGET}</div>',
        ):
            with self.subTest(html=html):
                self.assertIsNone(self.derive(html))
        self.assertEqual(self.derive(f'<div hidden>{LINK}</div>' + LINK), "https://public.example.org/")

    def test_target_exact_and_no_tokenful_urls(self):
        for target in (
            TARGET + "?revision=1", TARGET + "?token=credential", TARGET + "#page=1",
            "https://media.example.org/docs/%6caw.pdf",
            "https://media.example.org/docs/../law.pdf",
            "https://media.example.org//docs/law.pdf",
            "https://media.example.org/session/file.pdf",
            "https://media.example.org/docs/token-file.pdf",
            "https://media.example.org:443/docs/law.pdf",
            "https://user:password@media.example.org/docs/law.pdf",
            "http://media.example.org/docs/law.pdf",
            "https://other.example.org/docs/law.pdf",
            "https://public.example.org/docs/law.pdf",
        ):
            with self.subTest(target=target):
                self.assertIsNone(self.derive(f'<a href="{target}">PDF</a>', target=target))
        self.assertIsNone(self.derive(target=TARGET + "x"))
        self.assertIsNone(self.derive('<a href="/docs/law.pdf">PDF</a>'))
        self.assertIsNone(self.derive(f'<a href="{TARGET}/../law.pdf">PDF</a>'))

    def test_source_canonical_and_exact_signed_direction(self):
        for source in (SOURCE + "?query=law", SOURCE + "?session=x", SOURCE + "#title",
                       "https://user@public.example.org/news/15498",
                       "https://other.example.org/news/15498",
                       "https://public.example.org/login", "https://public.example.org:443/news/15498",
                       "https://public.example.org/news/../15498"):
            with self.subTest(source=source):
                self.assertIsNone(self.derive(source=source))
        reversed_pairs = [{"source_origin": "https://media.example.org", "target_origin": "https://public.example.org"}]
        self.assertIsNone(self.derive(pairs=reversed_pairs))

    def test_signed_pair_validation_rejects_private_ambiguous_and_duplicate(self):
        bad_values = (
            "http://media.example.org", "https://media.example.org:443", "https://media.example.org/",
            "https://media.example.org/path", "https://media.example.org?query=1", "https://media.example.org#x",
            "https://user@media.example.org", "https://media.example.org.evil.org",
            "https://127.0.0.1", "https://10.0.0.1", "https://192.168.1.1",
            "https://127.1", "https://0x7f.0x0.0x0.0x1", "https://[::1]", "https://host.local",
            "https://public.example.org",
        )
        for value in bad_values:
            with self.subTest(value=value):
                pairs = [{"source_origin": "https://public.example.org", "target_origin": value}]
                # Also reject IP/private even if listed in signed official domains.
                domains = DOMAINS if value.endswith(".evil.org") else DOMAINS | {value.split("://", 1)[-1]}
                with self.assertRaises(ValueError):
                    validate_public_referrer_pairs(pairs, domains)
        for pairs in (None, {}, [PAIRS[0], PAIRS[0]], [{**PAIRS[0], "header": "arbitrary"}]):
            with self.assertRaises(ValueError):
                validate_public_referrer_pairs(pairs, DOMAINS)
        with self.assertRaises(ValueError):
            validate_public_referrer_pairs(PAIRS, {"public.example.org"})


if __name__ == "__main__":
    unittest.main()
