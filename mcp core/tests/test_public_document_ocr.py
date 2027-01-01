from __future__ import annotations

import unittest
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from pypdf import PdfWriter

from shahab_mcp_core.public_document_ocr import (
    OCRLimits,
    OCRObservation,
    PublicDocumentOCRError,
    TesseractEngine,
    extract_public_pdf_ocr,
    configured_ocr,
    validate_ocr_policy,
    numeric_word_conflicts,
)


def _pdf(*, pages=2, width=120, height=72, encrypted=False):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width, height)
    if encrypted:
        writer.encrypt("test-only")
    stream = BytesIO()
    writer.write(stream)
    return stream.getvalue()


def _notation_budget(page):
    import json
    review = page["review_observation"]
    extra = {"primary_notation": page.get("numeric_notation_issues_unverified", []),
             "review_notation": review["numeric_notation_issues_unverified"],
             **{k: review[k] for k in ("percent_notation_agree", "primary_only_percent_tokens", "review_only_percent_tokens")}}
    return len(json.dumps(extra, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


class FixtureEngine:
    def __init__(self, outputs=("\u0645\u0627\u062f\u0647 \u06f5\u06f8 \n\u06f1\u06f4\u06f0\u06f4/\u06f8/\u06f1\u06f1\n".encode(),)):
        self.outputs = list(outputs)
        self.pngs = []
        self.budgets = []

    def recognize(self, png, *, timeout_seconds, max_output_bytes):
        self.pngs.append(png)
        self.budgets.append((timeout_seconds, max_output_bytes))
        return OCRObservation(self.outputs.pop(0), "fixture", "a" * 64, "b" * 64, "fas")


class PublicDocumentOCRTests(unittest.TestCase):
    def setUp(self):
        self.raw = _pdf()
        self.limits = OCRLimits(dpi=144, max_pages=2, max_source_bytes=20000, max_pixels_per_page=40000,
                                max_total_pixels=80000, max_output_bytes=4096, timeout_seconds=10)

    def extract(self, *, raw=None, engine=None, numbers=(1,), limits=None, expected_hash=None):
        raw = self.raw if raw is None else raw
        return extract_public_pdf_ocr(raw, expected_source_sha256=expected_hash or sha256(raw).hexdigest(),
                                      page_numbers=numbers, engine=engine or FixtureEngine(), limits=limits or self.limits)

    def test_verbatim_page_provenance_renderer_and_uncertainty(self):
        content = "\u0645\u0627\u062f\u0647 \u06f5\u06f8 \n\u06f1\u06f4\u06f0\u06f4/\u06f8/\u06f1\u06f1\n"
        engine = FixtureEngine((content.encode(), b"second page\n"))
        result = self.extract(engine=engine, numbers=[2, 1])
        self.assertEqual(result["source_sha256"], sha256(self.raw).hexdigest())
        self.assertEqual(result["pages_selected"], [2, 1])
        self.assertEqual(result["pages_total"], 2)
        self.assertEqual(result["status"], "ocr_unverified")
        self.assertFalse(result["legal_acceptance"])
        self.assertFalse(result["network_authority"])
        self.assertTrue(result["independent_adjudication_required"])
        page = result["pages"][0]
        self.assertEqual(page["text_verbatim"], content)
        self.assertEqual(page["text_sha256"], sha256(content.encode()).hexdigest())
        self.assertEqual(page["raster_sha256"], sha256(engine.pngs[0]).hexdigest())
        self.assertTrue(engine.pngs[0].startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual((page["width_pixels"], page["height_pixels"]), (240, 144))
        self.assertEqual([span["text"] for span in page["numeric_spans_unverified"]], ["\u06f5\u06f8", "\u06f1\u06f4\u06f0\u06f4/\u06f8/\u06f1\u06f1"])
        expected = sha256(f"shahab-ocr-page-v1\n{result['source_sha256']}\n2\n{page['raster_sha256']}".encode("ascii")).hexdigest()
        self.assertEqual(page["page_evidence_sha256"], expected)
        self.assertNotEqual(page["page_evidence_sha256"], result["pages"][1]["page_evidence_sha256"])
        self.assertEqual(result["engine"]["model_sha256"], "b" * 64)
        self.assertEqual(engine.budgets[1][1], self.limits.max_output_bytes - len(content.encode()))

    def test_numeric_redundancy_and_dual_model_disagreement_never_rewrite_text(self):
        # Real failure shape: words and adjacent printed digits disagree.
        primary = ("\u06cc\u06a9\u0635\u062f \u0648 \u0628\u06cc\u0633\u062a \u0648\n"
                   "\u0633\u0648\u0645 (\u06f1\u06f3\u06f3) 1302/3/30")
        review = primary.replace("1302/3/30", "1402/3/30")
        conflicts = numeric_word_conflicts(primary)
        self.assertEqual(conflicts[0]["words_candidate"], "123")
        self.assertEqual(conflicts[0]["observed_digits"], "\u06f1\u06f3\u06f3")
        self.assertEqual(numeric_word_conflicts(primary.replace("\u06f1\u06f3\u06f3", "\u06f1\u06f2\u06f3")), [])
        self.assertEqual(numeric_word_conflicts("material (123)"), [])
        self.assertEqual(numeric_word_conflicts("one (123)"), [])
        engine = FixtureEngine((primary.encode(),))
        original = engine.recognize

        def dual(png, **kwargs):
            return replace(original(png, **kwargs), review_text=review.encode(), review_model_sha256="c" * 64)

        engine.recognize = dual
        result = self.extract(engine=engine)
        page = result["pages"][0]
        self.assertEqual(page["text_verbatim"], primary)
        self.assertEqual(page["numeric_word_conflicts"], conflicts)
        self.assertEqual(page["review_observation"]["primary_only_tokens"], ["1302/3/30"])
        self.assertEqual(page["review_observation"]["review_only_tokens"], ["1402/3/30"])
        self.assertTrue(page["review_observation"]["agreement_is_not_verification"])
        self.assertEqual(page["review_observation"]["text_verbatim"], review)
        self.assertEqual(result["output_bytes"], len(primary.encode()) + len(review.encode()) + _notation_budget(page))
        self.assertFalse(result["legal_acceptance"])

    def test_dual_model_both_outputs_share_budget_and_identity(self):
        engine = FixtureEngine((b"primary", b"second"))
        original = engine.recognize
        count = 0

        def dual(png, **kwargs):
            nonlocal count
            count += 1
            return replace(original(png, **kwargs), review_text=b"review",
                           review_model_sha256=("c" if count == 1 else "d") * 64)

        engine.recognize = dual
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_identity_changed"):
            self.extract(engine=engine, numbers=[1, 2])
        other = FixtureEngine((b"primary",))
        first = other.recognize
        other.recognize = lambda png, **kwargs: replace(first(png, **kwargs), review_text=b"review",
                                                        review_model_sha256="c" * 64)
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_output_limit"):
            self.extract(engine=other, limits=replace(self.limits, max_output_bytes=10))

    def test_compound_numeric_order_and_spacing_does_not_hide_swaps(self):
        from shahab_mcp_core.public_document_ocr import _numeric_review
        a = "ماده (۱۲۳) تاریخ ۱۴۰۲ /۹/ ۱۱ شماره ۵۸–۱۱/۷۲۱۱۵"
        b = "ماده (۱۲۳) تاریخ ۱۴۰۲/۹/۱۱ شماره ۵۸–۱۱/۷۲۱۱۵"
        agreement = _numeric_review(a, b)
        self.assertEqual(agreement["primary_only_tokens"], [])
        self.assertTrue(agreement["ordered_tokens_agree"])
        swapped = _numeric_review("ماده ۲ و ماده ۳", "ماده ۳ و ماده ۲")
        self.assertEqual(swapped["primary_only_tokens"], [])
        self.assertFalse(swapped["ordered_tokens_agree"])
        self.assertEqual(swapped["first_ordered_mismatch"], {"token_index": 1, "primary": "2", "review": "3"})

    def test_candidate_crop_stays_in_page_and_does_not_extend_into_other_line(self):
        from shahab_mcp_core.onnx_document_ocr import _expanded_numeric_box, _compound_numeric_disagreement
        b = (20, 20, 100, 40)
        other = (101, 19, 130, 41)
        self.assertEqual(_expanded_numeric_box(b, [b, other], 150, 100), (17, 19, 101, 41))
        self.assertTrue(_compound_numeric_disagreement("۴۰۲ /۹/۰۱۱", "۴۴۰۲ /۹/۱۱"))
        self.assertFalse(_compound_numeric_disagreement("۸", "۳"))
        self.assertFalse(_compound_numeric_disagreement("۱۴۰۴/۸/ ۲۸", "۱۴۰۴/۸/۲۸"))

    def test_crop_candidates_are_unverified_and_share_output_budget(self):
        import json
        engine = FixtureEngine(("۴۰۲ /۹/۰۱۱".encode(),))
        original = engine.recognize
        alternate = {"line_number": 1, "original_box": [10, 10, 60, 30], "expanded_box": [7, 9, 63, 31],
                     "primary_candidate": "۱۴۰۲ /۹/۰۱۱", "review_candidate": "۱۴۰۲ /۹/۱۱", "method": "expanded_crop", "status": "ocr_unverified"}
        def dual(png, **kwargs):
            result = original(png, **kwargs)
            return replace(result, engine_name="ketab_onnx", review_text="۴۴۰۲ /۹/۱۱".encode(),
                           review_model_sha256="c"*64, numeric_crop_candidates=(alternate,))
        engine.recognize = dual
        result = self.extract(engine=engine)
        page = result["pages"][0]
        self.assertEqual(page["text_verbatim"], "۴۰۲ /۹/۰۱۱")
        self.assertEqual(page["numeric_crop_candidates_unverified"], [alternate])
        self.assertFalse(result["legal_acceptance"])
        size = len(json.dumps([alternate], ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())
        self.assertEqual(result["output_bytes"], len("۴۰۲ /۹/۰۱۱".encode()) + len("۴۴۰۲ /۹/۱۱".encode()) + size + _notation_budget(page))
        engine.outputs.append("۴۰۲ /۹/۰۱۱".encode())
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_output_limit"):
            self.extract(engine=engine, limits=replace(self.limits, max_output_bytes=size))
        engine.outputs.append("۴۰۲ /۹/۰۱۱".encode())
        alternate["expanded_box"] = [7, 9, 999, 31]
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_observation_invalid"):
            self.extract(engine=engine)

    def test_weak_contrast_numeric_never_deleted_or_adjudicated(self):
        from shahab_mcp_core.onnx_document_ocr import _weak_numeric_contrast
        self.assertTrue(_weak_numeric_contrast(250, 22))
        self.assertFalse(_weak_numeric_contrast(250, 200))
        self.assertFalse(_weak_numeric_contrast(20, 1))  # faint source: not enough contrast to infer a watermark
        content = "ماده ۲۱\n۵"
        engine = FixtureEngine((content.encode(),))
        original = engine.recognize
        evidence = {"line_number": 2, "box": [100, 50, 130, 70], "page_contrast": 250,
                    "crop_contrast": 22, "status": "suspected_low_contrast_numeric"}
        def recognize(png, **kwargs):
            return replace(original(png, **kwargs), engine_name="ketab_onnx", weak_contrast_numeric_lines=(evidence,))
        engine.recognize = recognize
        result = self.extract(engine=engine)
        page = result["pages"][0]
        self.assertEqual(page["text_verbatim"], content)
        self.assertEqual(page["weak_contrast_numeric_lines_unverified"], [evidence])
        self.assertNotIn("visual_support", page["numeric_spans_unverified"][0])
        self.assertEqual(page["numeric_spans_unverified"][1]["visual_support"], "suspected_low_contrast_review_required")
        self.assertFalse(result["legal_acceptance"])

    def test_ascii_thousands_groups_preserve_observed_amount_and_word_redundancy(self):
        from shahab_mcp_core.public_document_ocr import _numeric_tokens
        # Actual law page 36 failure shape: mixed ASCII comma and period.
        self.assertEqual(_numeric_tokens("۱,۰۰۰,۰۰۰"), ["1,000,000"])
        self.assertEqual(_numeric_tokens("۱, ۲"), ["1", "2"])
        self.assertEqual(numeric_word_conflicts("یک میلیون (۱,۰۰۰,۰۰۰) ریال"), [])
        warning = numeric_word_conflicts("یک میلیون (۱,۰۰۰.۰۰۰) ریال")[0]
        self.assertEqual(warning["reason"], "ambiguous_grouping_separators")
        self.assertEqual(warning["words_candidate"], "1000000")
        self.assertEqual(warning["observed_digits"], "۱,۰۰۰.۰۰۰")
        self.assertEqual(numeric_word_conflicts("یک میلیون (۱۰۰,۰۰۰) ریال")[0]["reason"],
                         "number_words_disagree_with_digits")

    def test_numeric_unit_and_mixed_glyph_diagnostics_preserve_raw(self):
        from shahab_mcp_core.public_document_ocr import numeric_notation_issues, _numeric_review
        observed = "هفتاد و هفتم (W۷) و یک درصد (۱) ۱۴۰۲۸/۱۷"
        review = "هفتاد و هفتم (۷۷) و یک درصد (۱٪) ۱۴۰۲/۸/۱۷"
        reasons = {x["reason"] for x in numeric_notation_issues(observed)}
        self.assertEqual(reasons, {"mixed_latin_persian_numeric_glyph", "parenthesized_percent_unit_not_observed",
                                  "compact_date_like_separator_missing"})
        self.assertEqual(numeric_word_conflicts(observed)[0]["words_candidate"], "77")
        self.assertEqual(numeric_word_conflicts(observed)[0]["observed_digits"], "W۷")
        self.assertEqual(numeric_notation_issues("یک درصد (۱٪) ۱۴۰۲/۸/۱۷"), [])
        self.assertFalse(_numeric_review("یک درصد (۱)", "یک درصد (۱٪)")["percent_notation_agree"])
        self.assertTrue(_numeric_review("(۳%)", "(۳٪)")["percent_notation_agree"])
        self.assertTrue(_numeric_review("(٪ ۰/۵)", "(۰/۵ %)" )["percent_notation_agree"])
        engine = FixtureEngine((observed.encode(),))
        original = engine.recognize
        def recognize(png, **kwargs):
            return replace(original(png, **kwargs), review_text=review.encode(), review_model_sha256="c" * 64)
        engine.recognize = recognize
        out = self.extract(engine=engine)
        page = out["pages"][0]
        self.assertEqual(page["text_verbatim"], observed)
        self.assertEqual(page["review_observation"]["text_verbatim"], review)
        self.assertIn("1", page["review_observation"]["review_only_percent_tokens"])
        self.assertFalse(out["legal_acceptance"])

    def test_sparse_dark_foreground_is_review_evidence_not_deletion(self):
        content = "ماده ۲۱\n۲۵"
        engine = FixtureEngine((content.encode(),))
        original = engine.recognize
        row = {"line_number": 2, "box": [100, 50, 130, 70], "page_contrast": 250,
               "crop_contrast": 215, "dark_pixels_per_mille": 2, "pale_pixels_per_mille": 150,
               "status": "suspected_sparse_dark_foreground_numeric"}
        def recognize(png, **kwargs):
            return replace(original(png, **kwargs), engine_name="ketab_onnx", weak_contrast_numeric_lines=(row,))
        engine.recognize = recognize
        page = self.extract(engine=engine)["pages"][0]
        self.assertEqual(page["text_verbatim"], content)
        self.assertEqual(page["numeric_spans_unverified"][1]["visual_support"],
                         "suspected_sparse_dark_foreground_review_required")
        self.assertEqual(page["weak_contrast_numeric_lines_unverified"], [row])

    def test_signed_alternate_model_and_dll_inventory_fail_closed(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            executable = root / "tesseract.exe"
            executable.write_bytes(b"fixture")
            (root / "fas.traineddata").write_bytes(b"primary")
            (root / "script").mkdir()
            model = root / "script" / "Arabic.traineddata"
            model.write_bytes(b"review")
            dll = root / "runtime.dll"
            dll.write_bytes(b"dll")
            digest = lambda path: sha256(path.read_bytes()).hexdigest()
            policy = {"engine": {"executable": str(executable), "executable_sha256": digest(executable),
                                 "tessdata_directory": str(root), "model_sha256": digest(root / "fas.traineddata"),
                                 "review_model_sha256": digest(model), "runtime_dll_sha256": {"runtime.dll": digest(dll)}},
                      "limits": dict(vars(self.limits))}
            engine, _ = configured_ocr(policy, timeout_ceiling=2)
            self.assertEqual(engine.review_model_sha256, digest(model))
            validated = validate_ocr_policy(policy)
            self.assertIsNot(validated["engine"]["runtime_dll_sha256"], policy["engine"]["runtime_dll_sha256"])
            dll.write_bytes(b"changed")
            with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_runtime_dependency_pin_mismatch"):
                configured_ocr(policy, timeout_ceiling=2)
            dll.write_bytes(b"dll")
            model.write_bytes(b"changed")
            with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_pin_mismatch"):
                configured_ocr(policy, timeout_ceiling=2)

    def test_wrong_source_and_resource_limits_fail_before_engine(self):
        engine = FixtureEngine()
        for code, kwargs in (
            ("ocr_source_pin_mismatch", {"expected_hash": "f" * 64}),
            ("ocr_source_bytes_limit", {"limits": replace(self.limits, max_source_bytes=1)}),
            ("ocr_page_pixel_limit", {"limits": replace(self.limits, max_pixels_per_page=100)}),
            ("ocr_page_selection_limit", {"numbers": [1, 2], "limits": replace(self.limits, max_pages=1)}),
            ("ocr_invalid_page_selection", {"numbers": [1, 1]}),
            ("ocr_invalid_page_selection", {"numbers": [True]}),
            ("ocr_invalid_page_selection", {"numbers": [3]}),
            ("ocr_invalid_limits", {"limits": replace(self.limits, timeout_seconds=float("inf"))}),
            ("ocr_encrypted_pdf_not_supported", {"raw": _pdf(encrypted=True)}),
        ):
            with self.subTest(code=code), self.assertRaisesRegex(PublicDocumentOCRError, code):
                self.extract(engine=engine, **kwargs)
        self.assertEqual(engine.pngs, [])

    def test_empty_or_oversized_broken_text_fails_typed_never_legal_pass(self):
        for data, code in ((b"  \n", "ocr_no_text"), (b"a" * 4097, "ocr_output_limit"), (b"\xff", "ocr_output_invalid_utf8")):
            with self.subTest(code=code), self.assertRaisesRegex(PublicDocumentOCRError, code):
                self.extract(engine=FixtureEngine((data,)))

    def test_blank_page_in_partial_text_remains_uncertain(self):
        result = self.extract(engine=FixtureEngine((b"first", b"")), numbers=[1, 2])
        self.assertEqual(result["pages"][1]["status"], "ocr_no_text")
        self.assertTrue(result["pages"][1]["independent_adjudication_required"])
        self.assertFalse(result["legal_acceptance"])

    def test_engine_unavailable_and_artifact_pin_mismatch(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            engine = TesseractEngine(directory / "missing", "a" * 64, directory, "b" * 64)
            with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_unavailable"):
                self.extract(engine=engine)
            executable = directory / "tesseract"
            executable.write_bytes(b"not a real engine")
            (directory / "fas.traineddata").write_bytes(b"synthetic model")
            wrong = TesseractEngine(executable, "a" * 64, directory, "b" * 64)
            with patch("shahab_mcp_core.public_document_ocr.subprocess.Popen") as process:
                with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_pin_mismatch"):
                    self.extract(engine=wrong)
                process.assert_not_called()

    def test_engine_identity_does_not_change_mid_document(self):
        engine = FixtureEngine((b"a", b"b"))
        original = engine.recognize

        def different(png, **kwargs):
            observation = original(png, **kwargs)
            if len(engine.pngs) == 2:
                return replace(observation, model_sha256="c" * 64)
            return observation

        engine.recognize = different
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_identity_changed"):
            self.extract(engine=engine, numbers=[1, 2])

    def test_policy_validation_is_syntax_only_and_rejects_untrusted_shape(self):
        policy = {"engine": {"executable": "/missing/tesseract", "executable_sha256": "a" * 64,
                             "tessdata_directory": "/missing/models", "model_sha256": "b" * 64},
                  "limits": dict(vars(self.limits))}
        with patch("shahab_mcp_core.public_document_ocr._file_sha", side_effect=AssertionError("no file read")):
            validated = validate_ocr_policy(policy)
        self.assertEqual(validated, policy)
        self.assertIsNot(validated["engine"], policy["engine"])
        for path in ("relative/tesseract", "C:tesseract", "\\\\server\\p", "/foo/*", "/foo/../bar", "/foo\nbar"):
            with self.subTest(path=path), self.assertRaisesRegex(PublicDocumentOCRError, "ocr_policy_invalid"):
                validate_ocr_policy({**policy, "engine": {**policy["engine"], "executable": path}})
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_policy_invalid"):
            validate_ocr_policy({**policy, "engine": {**policy["engine"], "args": ["--foo"]}})
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_policy_invalid"):
            validate_ocr_policy({**policy, "engine": {**policy["engine"], "model_sha256": "x" * 64}})
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_invalid_limits"):
            validate_ocr_policy({**policy, "limits": {**policy["limits"], "dpi": True}})
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_unavailable"):
            configured_ocr(policy, timeout_ceiling=2)

    def test_configured_policy_verifies_pins_and_caps_remaining_timeout(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            executable = directory / "fixture-engine"
            model = directory / "fas.traineddata"
            executable.write_bytes(b"engine fixture")
            model.write_bytes(b"model fixture")
            policy = {"engine": {"executable": str(executable), "executable_sha256": sha256(executable.read_bytes()).hexdigest(),
                                 "tessdata_directory": str(directory), "model_sha256": sha256(model.read_bytes()).hexdigest()},
                      "limits": dict(vars(self.limits))}
            engine, limits = configured_ocr(policy, timeout_ceiling=1.5)
            self.assertEqual(engine.executable, executable)
            self.assertGreater(limits.timeout_seconds, 0)
            self.assertLessEqual(limits.timeout_seconds, 1.5)
            self.assertEqual(limits.max_pages, self.limits.max_pages)
            model.write_bytes(b"changed fixture")
            with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_pin_mismatch"):
                configured_ocr(policy, timeout_ceiling=1.5)
    def test_total_pixel_and_output_budget_is_shared_between_pages(self):
        engine = FixtureEngine((b"a", b"b"))
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_page_pixel_limit"):
            self.extract(engine=engine, numbers=[1, 2], limits=replace(self.limits, max_total_pixels=40000))
        self.assertEqual(len(engine.pngs), 1)
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_output_limit"):
            self.extract(engine=FixtureEngine((b"abc", b"def")), numbers=[1, 2], limits=replace(self.limits, max_output_bytes=5))


if __name__ == "__main__":
    unittest.main()
