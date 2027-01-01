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
    OCRObservation, PublicDocumentOCRError, _file_sha, _remaining, _NUMERIC_TOKEN, _numeric_tokens, _percentage_tokens, numeric_notation_issues,
)

KETAB_SHA = "98208e30cc78d10baa4db833f6152904b70ff36d9690fb96dc310ae23e15d144"
DETECTOR_SHA = "a431985659dc921974177a95adcfbb90fd9e51989a5e04d70d0b75f597b6e61d"
PARISA_SHA = "a0d39efdbd6c845c46dec9974014eeaae78605ebe4de2435364e458437c0bee5"
RUNTIME_VERSIONS = {"onnxruntime": "1.32.0", "numpy": "2.6.0", "python-bidi": "0.7.0", "Pillow": "13.0.0", "protobuf": "7.37.0", "flatbuffers": "26.12.11", "packaging": "26.4"}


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

            def read_one(reader, alphabet, box, line_height, max_width, pad, image_override=None):
                _remaining(deadline)
                with (gray.crop(box) if image_override is None else image_override.copy()) as line:
                    w = min(max_width, max(8, round(line.width * line_height / line.height)))
                    image = 1 - np.asarray(line.resize((w, line_height), Image.Resampling.BILINEAR), np.float32) / 255
                tensor = np.zeros((1, 1, line_height, ((w + pad + 3) // 4) * 4), np.float32)
                tensor[0, 0, :, :w] = image
                logits, frames = run(reader, {reader.get_inputs()[0].name: tensor, "widths": np.array([w], np.int64)})
                visual = _ctc_visual(logits[0, :int(frames[0])].argmax(-1).tolist(), alphabet)
                return _logical_visual(visual, get_display)

            def reader_for(path):
                reader = session(path)
                alphabet = json.loads(reader.get_modelmeta().custom_metadata_map["alphabet"])
                return reader, alphabet

            def reading(reader, alphabet, line_height, max_width, pad, output_budget):
                result = []
                used = 0
                for box in boxes:
                    data = read_one(reader, alphabet, box, line_height, max_width, pad).encode("utf-8")
                    used += len(data) + (1 if result else 0)
                    if used > output_budget:
                        raise PublicDocumentOCRError("ocr_output_limit")
                    result.append(data)
                return result, b"\n".join(result)

            primary_reader, primary_alphabet = reader_for(self.model_path)
            primary_lines, primary = reading(primary_reader, primary_alphabet, 48, 1600, 16, max_output_bytes)
            review = None
            candidates = []
            weak_lines = []
            review_lines = []
            page_pixels = np.asarray(gray)
            page_bg = int(round(float(np.percentile(page_pixels, 90))))
            page_dark = int(round(float(np.percentile(page_pixels, 1))))
            page_contrast = max(0, page_bg - page_dark)
            if self.review_model_path is not None:
                remaining = max_output_bytes - len(primary)
                if remaining <= 0:
                    raise PublicDocumentOCRError("ocr_output_limit")
                review_reader, review_alphabet = reader_for(self.review_model_path)
                review_lines, review = reading(review_reader, review_alphabet, 64, 2400, 0, remaining)
                # Re-read only isolated compound numeric lines that disagree.
                # A slightly expanded crop can recover a clipped leading glyph.
                # Never replace either original observation, even if alternatives agree.
                for index, (first, second, box) in enumerate(zip(primary_lines, review_lines, boxes), start=1):
                    a, b = first.decode("utf-8"), second.decode("utf-8")
                    if not _numeric_review_needed(a, b):
                        continue
                    def record(pa, pb, method, expanded):
                        if pa == a and pb == b:
                            return
                        candidates.append({
                            "line_number": index, "original_box": list(box), "expanded_box": list(expanded),
                            "primary_candidate": pa, "review_candidate": pb, "method": method,
                            "status": "ocr_unverified",
                        })
                        payload_bytes = len(json.dumps(candidates, ensure_ascii=False, sort_keys=True,
                                                       separators=(",", ":"), allow_nan=False).encode("utf-8"))
                        if len(primary) + len(review) + payload_bytes > max_output_bytes:
                            raise PublicDocumentOCRError("ocr_output_limit")
                    if _compound_numeric_disagreement(a, b):
                        expanded = _expanded_numeric_box(box, boxes, width, height)
                        if expanded != box:
                            pa = read_one(primary_reader, primary_alphabet, expanded, 48, 1600, 16)
                            pb = read_one(review_reader, review_alphabet, expanded, 64, 2400, 0)
                            record(pa, pb, "expanded_crop", expanded)
                    # Printed form rules crossing hand-written serial numbers
                    # can merge adjacent digit strokes. Alternative interpolation
                    # only when a thin long dark horizontal rule is observed.
                    if _has_compound_numeric(a) or _has_compound_numeric(b):
                        with gray.crop(box) as original:
                            ruled = _without_thin_ruling(np.asarray(original))
                        if ruled is not None:
                            with Image.fromarray(ruled) as alternate:
                                pa = read_one(primary_reader, primary_alphabet, box, 48, 1600, 16, alternate)
                                pb = read_one(review_reader, review_alphabet, box, 64, 2400, 0, alternate)
                            record(pa, pb, "thin_ruling_review", box)
                    # A second, independently observed foreground contrast pass
                    # can recover a percent sign or repeated digit obscured by
                    # a light background. The original observation is immutable.
                    if page_contrast >= 64:
                        with gray.crop(box) as original:
                            foreground = _foreground_contrast_candidate(np.asarray(original), page_bg, page_contrast)
                        if foreground is not None:
                            with Image.fromarray(foreground) as alternate:
                                pa = read_one(primary_reader, primary_alphabet, box, 48, 1600, 16, alternate)
                                pb = read_one(review_reader, review_alphabet, box, 64, 2400, 0, alternate)
                            record(pa, pb, "foreground_contrast_review", box)
            # A pale watermark can be detected as a line and guessed as a
            # number. Record observable relative contrast of the exact crop,
            # never erase characters or label a region as definitively nontext.
            if page_contrast >= 64:
                for index, (first, box) in enumerate(zip(primary_lines, boxes), start=1):
                    second = review_lines[index-1] if review_lines else b""
                    if not (_numeric_tokens(first.decode("utf-8")) or _numeric_tokens(second.decode("utf-8"))):
                        continue
                    _remaining(deadline)
                    with gray.crop(box) as crop:
                        pixels = np.asarray(crop)
                        crop_dark = int(round(float(np.percentile(pixels, 1))))
                        sparse = _sparse_dark_foreground(pixels, page_bg, page_contrast)
                    crop_contrast = max(0, page_bg - crop_dark)
                    evidence = {"line_number": index, "box": list(box), "page_contrast": page_contrast,
                                "crop_contrast": crop_contrast}
                    if _weak_numeric_contrast(page_contrast, crop_contrast):
                        weak_lines.append({**evidence, "status": "suspected_low_contrast_numeric"})
                    elif sparse is not None:
                        weak_lines.append({**evidence, **sparse, "status": "suspected_sparse_dark_foreground_numeric"})
            extra_bytes = sum(len(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                             separators=(",", ":"), allow_nan=False).encode("utf-8"))
                              for value in (candidates, weak_lines) if value)
            if len(primary) + len(review or b"") + extra_bytes > max_output_bytes:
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
                              review, self.review_model_sha256, self.detector_sha256, tuple(candidates), tuple(weak_lines))



def _numeric_review_needed(primary, review):
    return (_numeric_tokens(primary) != _numeric_tokens(review) or
            _percentage_tokens(primary) != _percentage_tokens(review) or
            bool(numeric_notation_issues(primary) or numeric_notation_issues(review)))


def _ink_fractions(pixels, page_bg, page_contrast):
    import numpy as np
    if pixels.ndim != 2 or not pixels.size or page_contrast < 64:
        return None
    strong = pixels < page_bg - .65 * page_contrast
    pale = (pixels < page_bg - .05 * page_contrast) & ~strong
    return float(np.mean(strong)), float(np.mean(pale))


def _sparse_dark_foreground(pixels, page_bg, page_contrast):
    """Flag possible low-ink fragments without hiding even genuine small numbers."""
    fractions = _ink_fractions(pixels, page_bg, page_contrast)
    if fractions is None:
        return None
    strong, pale = fractions
    h, w = pixels.shape
    if strong <= .02 and pale >= .01 and w <= 2.5 * h:
        return {"dark_pixels_per_mille": round(strong * 1000), "pale_pixels_per_mille": round(pale * 1000)}
    return None


def _foreground_contrast_candidate(pixels, page_bg, page_contrast):
    """Alternative observation only; do not make a new raster identity or replace raw OCR."""
    import numpy as np
    fractions = _ink_fractions(pixels, page_bg, page_contrast)
    if fractions is None or fractions[0] <= .02 or fractions[1] < .01:
        return None
    cutoff = page_bg - .55 * page_contrast
    foreground = np.where(pixels < cutoff, pixels, 255).astype(np.uint8)
    if np.array_equal(foreground, pixels):
        return None
    return foreground

def _weak_numeric_contrast(page_contrast, crop_contrast):
    """Conservative relative warning on a dark-text page, never a text filter."""
    return page_contrast >= 64 and crop_contrast * 100 <= page_contrast * 35


def _logical_visual(visual, get_display):
    """Preserve the recognizer's left-to-right compound digit glyph order.

    Unicode bidi treats whitespace and punctuation as neutral; a date containing
    spaces around slashes otherwise reverses the numeric components in RTL text.
    Protect the actual observed sequence; do not normalize, infer or replace it.
    """
    rtl = sum(unicodedata.bidirectional(c) in ("R", "AL") for c in visual)
    latin = sum(c.isalpha() and unicodedata.bidirectional(c) == "L" for c in visual)
    guarded = _NUMERIC_TOKEN.sub(
        lambda m: "\u202a" + m.group() + "\u202c" if any(not c.isdecimal() for c in m.group()) else m.group(),
        visual.replace("\u200c", "\xa6"),
    )
    direction = "L" if latin > rtl or (rtl == 0 and any(c.isdecimal() for c in visual)) else "R"
    return get_display(guarded, base_dir=direction).replace("\xa6", "\u200c")


def _has_compound_numeric(value):
    return any(any(not c.isdecimal() and not c.isspace() for c in t) for t in _numeric_tokens(value))


def _without_thin_ruling(pixels):
    """Offer an alternate reading under a long, thin observed horizontal rule.

    Does not mutate source or original OCR. Interpolation can also affect glyph
    intersections, so alternate recognition is always explicitly uncertain.
    """
    import numpy as np
    if pixels.ndim != 2 or min(pixels.shape) < 8:
        return None
    h, w = pixels.shape
    dark, light = float(np.percentile(pixels, 1)), float(np.percentile(pixels, 90))
    if light - dark < 64:
        return None
    cutoff = (dark + light) / 2
    rows = np.where(np.mean(pixels < cutoff, axis=1) >= .5)[0]
    if not len(rows):
        return None
    result = pixels.copy()
    changed = False
    for band in np.split(rows, np.where(np.diff(rows) != 1)[0] + 1):
        first, end = int(band[0]), int(band[-1]) + 1
        if first < 1 or end >= h or end-first > max(2, round(h*.08)):
            continue
        result[first:end] = np.maximum(pixels[first-1], pixels[end])
        changed = True
    return result if changed else None


def _compound_numeric_disagreement(primary, review):
    # Exclude sentences and ordinary single-digit noise. Prefer alternative
    # candidates for a standalone date/identifier, not neighbouring columns.
    def standalone_compound(value):
        return (not any(c.isalpha() for c in value) and
                _has_compound_numeric(value))
    return (standalone_compound(primary) or standalone_compound(review)) and _numeric_tokens(primary) != _numeric_tokens(review)


def _expanded_numeric_box(box, boxes, width, height):
    x0, y0, x1, y1 = box
    h = y1 - y0
    mx, my = max(1, round(h * .15)), max(1, round(h * .06))
    left, top, right, bottom = max(0, x0-mx), max(0, y0-my), min(width, x1+mx), min(height, y1+my)
    # Do not let an expanded candidate consume any neighbouring detected line.
    for a, b, c, d in boxes:
        if (a, b, c, d) == box:
            continue
        if b < bottom and d > top:
            if c <= x0 < right:
                left = max(left, c)
            if a >= x1 > left:
                right = min(right, a)
        if a < right and c > left:
            if d <= y0 < bottom:
                top = max(top, d)
            if b >= y1 > top:
                bottom = min(bottom, b)
    return left, top, right, bottom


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
