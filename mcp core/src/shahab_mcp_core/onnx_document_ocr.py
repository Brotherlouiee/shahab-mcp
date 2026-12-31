"""Pinned, CPU-only Persian ONNX reader within the existing public OCR engine.
Local files and authorization are supplied by Host. No model download or network
access occurs during recognition. The native worker deadline remains mandatory.
"""
from __future__ import annotations

import json
import math
import time
import unicodedata
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from threading import Timer

from .public_document_ocr import (
    OCRObservation, PublicDocumentOCRError, _file_sha, _remaining,
)

KETAB_SHA = "98208e30cc78d10baa4db833f6152904b70ff36d9690fb96dc310ae23e15d144"
DETECTOR_SHA = "a431985659dc921974177a95adcfbb90fd9e51989a5e04d70d0b75f597b6e61d"
PARISA_SHA = "a0d39efdbd6c845c46dec9974014eeaae78605ebe4de2435364e458437c0bee5"
RUNTIME_VERSIONS = {"onnxruntime": "1.32.0", "numpy": "2.6.0", "python-bidi": "0.7.0", "Pillow": "13.0.0", "protobuf": "7.37.1", "flatbuffers": "26.12.11", "packaging": "26.4"}


@dataclass(frozen=True)
class PersianONNXEngine:
    model_path: Path
    model_sha256: str
    detector_path: Path
    detector_sha256: str
    review_model_path: Path | None = None
    review_model_sha256: str | None = None

    def _verified(self) -> None:
        try:
            files = [(self.model_path, self.model_sha256, KETAB_SHA),
                     (self.detector_path, self.detector_sha256, DETECTOR_SHA)]
            if (self.review_model_path is None) != (self.review_model_sha256 is None):
                raise PublicDocumentOCRError("ocr_engine_configuration_invalid")
            if self.review_model_path is not None:
                files.append((self.review_model_path, self.review_model_sha256, PARISA_SHA))
            for path, signed_digest, approved_digest in files:
                if signed_digest != approved_digest or not path.is_absolute():
                    raise PublicDocumentOCRError("ocr_engine_configuration_invalid")
                if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path:
                    raise PublicDocumentOCRError("ocr_engine_unavailable")
                if _file_sha(path) != approved_digest:
                    raise PublicDocumentOCRError("ocr_engine_pin_mismatch")
            for dependency, expected in RUNTIME_VERSIONS.items():
                if version(dependency) != expected:
                    raise PublicDocumentOCRError("ocr_runtime_dependency_pin_mismatch")
        except PublicDocumentOCRError:
            raise
        except (OSError, TypeError, RuntimeError, ImportError) as exc:
            raise PublicDocumentOCRError("ocr_engine_unavailable") from exc

    def recognize(self, png: bytes, *, timeout_seconds: float, max_output_bytes: int) -> OCRObservation:
        if (type(max_output_bytes) is not int or max_output_bytes <= 0
                or type(timeout_seconds) not in (int, float)
                or not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            raise PublicDocumentOCRError("ocr_invalid_limits")
        deadline = time.monotonic() + timeout_seconds
        self._verified()
        try:
            import numpy as np
            import onnxruntime as ort
            from PIL import Image
            from bidi.algorithm import get_display
        except ImportError as exc:
            raise PublicDocumentOCRError("ocr_engine_unavailable") from exc
        try:
            options = ort.SessionOptions()
            options.intra_op_num_threads = 4
            options.inter_op_num_threads = 1
            options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            def session(path):
                _remaining(deadline)
                result = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])
                _remaining(deadline)
                return result

            def run(model, args):
                remaining = _remaining(deadline)
                flags = ort.RunOptions()
                timer = Timer(remaining, lambda: setattr(flags, "terminate", True))
                timer.daemon = True
                timer.start()
                try:
                    return model.run(None, args, flags)
                except Exception:
                    _remaining(deadline)
                    raise
                finally:
                    timer.cancel()
                    timer.join()
                    _remaining(deadline)

            with Image.open(BytesIO(png)) as img:
                if img.format != "PNG":
                    raise PublicDocumentOCRError("ocr_engine_observation_invalid")
                gray = img.convert("L")
            width, height = gray.size
            # 1600 is the validated detector's input representation, not a source
            # page or request truncation. All detected components are inspected.
            scale = 1600 / max(width, height)
            dw = max(32, round(width * scale / 32) * 32)
            dh = max(32, round(height * scale / 32) * 32)
            detector = session(self.detector_path)
            pixels = np.asarray(gray.convert("RGB").resize((dw, dh), Image.Resampling.BILINEAR), np.float32) / 255
            pixels = (pixels - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
            probability = run(detector, {detector.get_inputs()[0].name: np.transpose(pixels, (2, 0, 1))[None]})[0].squeeze()
            boxes = _line_boxes(probability, width, height, deadline)

            def reading(path, line_height, max_width, pad, output_budget):
                reader = session(path)
                alphabet = json.loads(reader.get_modelmeta().custom_metadata_map["alphabet"])
                result = []
                used = 0
                for box in boxes:
                    _remaining(deadline)
                    line = gray.crop(box)
                    w = min(max_width, max(8, round(line.width * line_height / line.height)))
                    image = 1 - np.asarray(line.resize((w, line_height), Image.Resampling.BILINEAR), np.float32) / 255
                    tensor = np.zeros((1, 1, line_height, ((w + pad + 3) // 4) * 4), np.float32)
                    tensor[0, 0, :, :w] = image
                    logits, frames = run(reader, {reader.get_inputs()[0].name: tensor, "widths": np.array([w], np.int64)})
                    visual = _ctc_visual(logits[0, :int(frames[0])].argmax(-1).tolist(), alphabet)
                    rtl = sum(unicodedata.bidirectional(c) in ("R", "AL") for c in visual)
                    latin = sum(c.isalpha() and unicodedata.bidirectional(c) == "L" for c in visual)
                    # Visual -> logical ordering while preserving digit order,
                    # punctuation and half-spaces; never infer or replace digits.
                    logical = get_display(visual.replace("\u200c", "\xa6"),
                                          base_dir="L" if latin > rtl else "R").replace("\xa6", "\u200c")
                    data = logical.encode("utf-8")
                    used += len(data) + (1 if result else 0)
                    if used > output_budget:
                        raise PublicDocumentOCRError("ocr_output_limit")
                    result.append(data)
                return b"\n".join(result)

            primary = reading(self.model_path, 48, 1600, 16, max_output_bytes)
            review = None
            if self.review_model_path is not None:
                remaining = max_output_bytes - len(primary)
                if remaining <= 0:
                    raise PublicDocumentOCRError("ocr_output_limit")
                review = reading(self.review_model_path, 64, 2400, 0, remaining)
            if len(primary) + len(review or b"") > max_output_bytes:
                raise PublicDocumentOCRError("ocr_output_limit")
        except PublicDocumentOCRError:
            raise
        except Exception as exc:
            raise PublicDocumentOCRError("ocr_engine_failed") from exc
        finally:
            if "gray" in locals():
                gray.close()
        self._verified()
        _remaining(deadline)
        engine_identity = sha256(json.dumps({"runtime": RUNTIME_VERSIONS, "detector": self.detector_sha256,
                                            "implementation": _file_sha(Path(__file__).resolve())},
                                           sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()
        return OCRObservation(primary, "ketab_onnx", engine_identity, self.model_sha256, "fas",
                              review, self.review_model_sha256, self.detector_sha256)


def _ctc_visual(indices, alphabet):
    if not isinstance(alphabet, list) or any(type(c) is not str or len(c) != 1 for c in alphabet):
        raise PublicDocumentOCRError("ocr_engine_observation_invalid")
    if any(type(k) is not int or not 0 <= k <= len(alphabet) for k in indices):
        raise PublicDocumentOCRError("ocr_engine_observation_invalid")
    return "".join(alphabet[k - 1] for i, k in enumerate(indices)
                   if k and (not i or indices[i - 1] != k))


def _line_boxes(probability, width, height, deadline):
    import numpy as np
    if probability.ndim != 2 or not np.isfinite(probability).all():
        raise PublicDocumentOCRError("ocr_engine_observation_invalid")
    ph, pw = probability.shape
    mask = probability > .3
    seen = np.zeros(mask.shape, bool)
    boxes = []
    for yy, xx in zip(*np.where(mask)):
        if seen[yy, xx]:
            continue
        _remaining(deadline)
        stack = [(int(yy), int(xx))]
        seen[yy, xx] = True
        ys, xs = [], []
        while stack:
            if len(ys) % 1024 == 0:
                _remaining(deadline)
            y, x = stack.pop()
            ys.append(y)
            xs.append(x)
            for a, b in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= a < ph and 0 <= b < pw and mask[a, b] and not seen[a, b]:
                    seen[a, b] = True
                    stack.append((a, b))
        x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
        bw, bh = x1 - x0, y1 - y0
        if min(bw, bh) < 3 or np.mean(probability[ys, xs]) < .6:
            continue
        extra = 1.5 * bw * bh / (2 * (bw + bh))
        box = (max(0, math.floor((x0 - extra) * width / pw)),
               max(0, math.floor((y0 - extra) * height / ph)),
               min(width, math.ceil((x1 + extra) * width / pw)),
               min(height, math.ceil((y1 + extra) * height / ph)))
        if box[2] > box[0] and box[3] > box[1]:
            boxes.append(box)
    return sorted(boxes, key=lambda box: (box[1], -box[0]))
