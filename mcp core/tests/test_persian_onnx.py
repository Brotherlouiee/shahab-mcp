from __future__ import annotations
import os
import re
import tempfile
import time
import unittest
import unicodedata
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from shahab_mcp_core.public_document_ocr import OCRLimits, PublicDocumentOCRError, configured_ocr, validate_ocr_policy, extract_public_pdf_ocr
from shahab_mcp_core.onnx_document_ocr import KETAB_SHA, DETECTOR_SHA, PARISA_SHA, PersianONNXEngine, _ctc_visual

def policy(root):
    return {"engine": {"kind": "ketab_onnx", "model_path": str(root / "ketab-v10.onnx"),
                       "model_sha256": KETAB_SHA,
                       "detector_path": str(root / "pp-ocrv5-mobile-det.onnx"),
                       "detector_sha256": DETECTOR_SHA,
                       "review_model_path": str(root / "parisa-fa-0.2.onnx"),
                       "review_model_sha256": PARISA_SHA},
            "limits": dict(vars(OCRLimits(400, 1, 1000000, 20000000, 20000000, 10000, 60)))}

def numeric(text):
    normalized = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)
    return re.findall(r"[0-9]+(?:/[0-9]+)*", normalized)

class PersianONNXPolicyTests(unittest.TestCase):
    def test_strict_signed_policy_and_no_access_on_bad_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            valid = policy(base)
            self.assertEqual(validate_ocr_policy(valid), valid)
            for key, value in (("model_sha256", "f" * 64), ("detector_sha256", "f" * 64),
                               ("model_path", "../unknown"), ("review_model_sha256", "f" * 64),
                               ("extra", "untrusted")):
                invalid = policy(base)
                invalid["engine"][key] = value
                with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_policy_invalid"):
                    validate_ocr_policy(invalid)
            with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_unavailable"):
                configured_ocr(valid, timeout_ceiling=10)
            for name in ("ketab-v10.onnx", "pp-ocrv5-mobile-det.onnx", "parisa-fa-0.2.onnx"):
                (base / name).write_bytes(b"wrong")
            with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_pin_mismatch"):
                configured_ocr(valid, timeout_ceiling=10)

    def test_ctc_keeps_repeated_digits_separated_by_blank(self):
        self.assertEqual(_ctc_visual([1, 1, 0, 1, 2, 2], ["\u06f1", "\u06f2"]), "\u06f1\u06f1\u06f2")
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_engine_observation_invalid"):
            _ctc_visual([7], ["1"])

@unittest.skipUnless(os.environ.get("SHAHAB_OCR_MODEL_DIR"), "real pinned models not provisioned")
class RealPersianONNXTests(unittest.TestCase):
    def test_visual_numeric_group_preserves_observed_glyphs_and_order(self):
        from bidi.algorithm import get_display
        from shahab_mcp_core.onnx_document_ocr import _logical_visual
        # Observed real OCR line fragments, not inferred dates.
        self.assertEqual(_logical_visual("۱۴۰۴/۸/ ۲۸", get_display), "۱۴۰۴/۸/ ۲۸")
        s = "بوصم ۱۳۸۶ /۱۱/۸ خیرات"
        self.assertIn("۱۳۸۶ /۱۱/۸", _logical_visual(s, get_display))
        self.assertIn("۵۸–۱۱/۷۲۱۱۵", _logical_visual("خروم ۵۸–۱۱/۷۲۱۱۵ هرامش", get_display))
        self.assertIn("۴۰۲ /۹/۰۱۱", _logical_visual("۴۰۲ /۹/۰۱۱", get_display))  # never invent the missing digit

    def test_thin_ruling_alternative_is_bounded_and_nonmutating(self):
        import numpy as np
        from shahab_mcp_core.onnx_document_ocr import _without_thin_ruling
        image = np.full((100, 150), 255, dtype=np.uint8)
        image[20:80, 20:25] = 0  # glyph stem
        image[48:51, :] = 0  # thin form ruling
        original = image.copy()
        alternate = _without_thin_ruling(image)
        self.assertIsNotNone(alternate)
        self.assertTrue(np.array_equal(image, original))
        self.assertEqual(int(alternate[49, 100]), 255)
        self.assertEqual(int(alternate[49, 22]), 0)
        thick = image.copy()
        thick[40:60,:] = 0
        self.assertIsNone(_without_thin_ruling(thick))

    def test_ascii_amount_visual_order_in_real_ocr_dependency_environment(self):
        from bidi.algorithm import get_display
        from shahab_mcp_core.onnx_document_ocr import _logical_visual
        self.assertIn("۱,۰۰۰.۰۰۰", _logical_visual("لایر )۱,۰۰۰.۰۰۰( نویلیم کی غلبم ات", get_display))

    def test_foreground_alternate_preserves_raw_and_sparse_warning(self):
        import numpy as np
        from shahab_mcp_core.onnx_document_ocr import (
            _foreground_contrast_candidate, _sparse_dark_foreground, _numeric_review_needed,
        )
        # Pale background with an incidental small dark edge is a warning,
        # not a deletion. True dark glyph strokes survive the alternate.
        pale = np.full((100, 100), 255, dtype=np.uint8)
        pale[10:80, 10:60] = 220
        pale[0, 0] = 0
        self.assertIsNotNone(_sparse_dark_foreground(pale, 255, 255))
        self.assertIsNone(_foreground_contrast_candidate(pale, 255, 255))
        dark = pale.copy()
        dark[20:70, 20:30] = 0
        original = dark.copy()
        alternate = _foreground_contrast_candidate(dark, 255, 255)
        self.assertIsNotNone(alternate)
        self.assertTrue(np.array_equal(dark, original))
        self.assertEqual(int(alternate[12, 12]), 255)
        self.assertEqual(int(alternate[40, 25]), 0)
        self.assertIsNone(_sparse_dark_foreground(dark, 255, 255))
        self.assertTrue(_numeric_review_needed("یک درصد (۱)", "یک درصد (۱٪)"))
        self.assertTrue(_numeric_review_needed("هفتاد و هفتم (W۷)", "هفتاد و هفتم (۷۷)"))
        self.assertFalse(_numeric_review_needed("سه درصد (۳%)", "سه درصد (۳٪)"))

    def test_real_cpu_models_exact_digits_in_synthetic_document(self):
        from PIL import Image
        root = Path(os.environ["SHAHAB_OCR_MODEL_DIR"]).resolve()
        engine, limits = configured_ocr(policy(root), timeout_ceiling=60)
        image_path = Path(__file__).resolve().parent / "fixtures" / "persian-numeric-ocr.png"
        data = image_path.read_bytes()
        result = engine.recognize(data, timeout_seconds=60, max_output_bytes=10000)
        self.assertEqual(numeric(result.text.decode("utf-8")), ["123", "1402/3/30", "5622500"])
        self.assertEqual(numeric(result.review_text.decode("utf-8")), ["123", "1402/3/30", "5622500"])
        self.assertEqual(result.detector_sha256, DETECTOR_SHA)
        stream = BytesIO()
        with Image.open(image_path) as synthetic:
            synthetic.convert("RGB").save(stream, format="PDF", resolution=400)
        raw = stream.getvalue()
        doc = extract_public_pdf_ocr(raw, expected_source_sha256=sha256(raw).hexdigest(),
                                     page_numbers=[1], engine=engine, limits=limits)
        self.assertFalse(doc["legal_acceptance"])
        self.assertTrue(doc["independent_adjudication_required"])
        self.assertEqual(doc["engine"]["detector_sha256"], DETECTOR_SHA)
        self.assertEqual(numeric(doc["pages"][0]["text_verbatim"]), ["123", "1402/3/30", "5622500"])
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_output_limit"):
            engine.recognize(data, timeout_seconds=60, max_output_bytes=1)
        with self.assertRaisesRegex(PublicDocumentOCRError, "ocr_timeout"):
            engine.recognize(data, timeout_seconds=0.000001, max_output_bytes=10000)

if __name__ == "__main__":
    unittest.main()
