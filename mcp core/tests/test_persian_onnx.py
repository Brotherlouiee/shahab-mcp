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
