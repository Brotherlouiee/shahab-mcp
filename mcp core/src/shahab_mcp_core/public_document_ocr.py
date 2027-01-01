"""Optional, local OCR for exact public PDF bytes. Never adjudicates legal text.

The Host, not an agent, supplies the engine, artifact pins and explicit limits.
No network access is performed here. The Host must enforce the public-read
scope, run this in its existing isolated worker, and account its deadline and
native resource usage. PDFium rasterization is synchronous: elapsed time is
checked before/after it, not a substitute for the Host's worker deadline.
"""
from __future__ import annotations

import math
import json
import os
import re
import subprocess
import tempfile
import time
import unicodedata
from collections import Counter
from bisect import bisect_right
from contextlib import closing
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath, PureWindowsPath
from threading import Thread
from typing import Protocol, Sequence


class PublicDocumentOCRError(ValueError):
    """Stable diagnostic, without process command, local paths or stderr."""

    def __init__(self, code: str, page_number: int | None = None):
        super().__init__(code)
        self.code = code
        self.page_number = page_number


@dataclass(frozen=True)
class OCRLimits:
    dpi: int
    max_pages: int
    max_source_bytes: int
    max_pixels_per_page: int
    max_total_pixels: int
    max_output_bytes: int
    timeout_seconds: float

    def validate(self) -> None:
        if any(type(value) is not int or value <= 0 for value in (
            self.dpi, self.max_pages, self.max_source_bytes, self.max_pixels_per_page,
            self.max_total_pixels, self.max_output_bytes,
        )) or type(self.timeout_seconds) not in (int, float) or not math.isfinite(self.timeout_seconds) or self.timeout_seconds <= 0:
            raise PublicDocumentOCRError("ocr_invalid_limits")


@dataclass(frozen=True)
class OCRObservation:
    text: bytes
    engine_name: str
    engine_sha256: str
    model_sha256: str
    language: str
    review_text: bytes | None = None
    review_model_sha256: str | None = None
    detector_sha256: str | None = None
    numeric_crop_candidates: tuple[dict, ...] = ()
    weak_contrast_numeric_lines: tuple[dict, ...] = ()


class OCREngine(Protocol):
    """A host-owned, local engine; tool arguments must never construct one."""

    def recognize(self, png: bytes, *, timeout_seconds: float, max_output_bytes: int) -> OCRObservation: ...


def _digest(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _file_sha(path: Path) -> str:
    with path.open("rb") as stream:
        digest = sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        return digest.hexdigest()


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise PublicDocumentOCRError("ocr_timeout")
    return remaining


@dataclass(frozen=True)
class TesseractEngine:
    """Explicitly pinned local Tesseract, fixed Persian model, fixed command.

    Paths and optional library_directory are trusted Host configuration only.
    The executable and traineddata bytes are independently verified before and
    after execution. Host is responsible for trusted, read-only runtime libs.
    Missing native engine is an explicit failure (no network/install fallback).
    """

    executable: Path
    executable_sha256: str
    tessdata_directory: Path
    model_sha256: str
    library_directory: Path | None = None
    review_model_sha256: str | None = None
    runtime_dll_sha256: dict[str, str] | None = None

    def _verified(self) -> tuple[Path, Path]:
        try:
            executable = Path(self.executable)
            directory = Path(self.tessdata_directory)
            if not executable.is_absolute() or not directory.is_absolute():
                raise PublicDocumentOCRError("ocr_engine_configuration_invalid")
            executable = executable.resolve(strict=True)
            directory = directory.resolve(strict=True)
            model = directory / "fas.traineddata"
            if model.is_symlink() or not model.is_file() or not executable.is_file():
                raise PublicDocumentOCRError("ocr_engine_unavailable")
            if not _digest(self.executable_sha256) or not _digest(self.model_sha256):
                raise PublicDocumentOCRError("ocr_engine_configuration_invalid")
            if _file_sha(executable) != self.executable_sha256 or _file_sha(model) != self.model_sha256:
                raise PublicDocumentOCRError("ocr_engine_pin_mismatch")
            if self.review_model_sha256 is not None:
                review = directory / "script" / "Arabic.traineddata"
                if (review.parent.is_symlink() or review.is_symlink() or not review.is_file()
                        or not _digest(self.review_model_sha256)
                        or _file_sha(review) != self.review_model_sha256):
                    raise PublicDocumentOCRError("ocr_engine_pin_mismatch")
            if self.runtime_dll_sha256 is not None:
                actual = {entry.name.lower(): entry for entry in executable.parent.iterdir()
                          if entry.suffix.lower() == ".dll"}
                if set(actual) != set(self.runtime_dll_sha256) or any(
                    entry.is_symlink() or not entry.is_file() or _file_sha(entry) != self.runtime_dll_sha256[name]
                    for name, entry in actual.items()
                ):
                    raise PublicDocumentOCRError("ocr_runtime_dependency_pin_mismatch")
            return executable, directory
        except (OSError, TypeError, RuntimeError) as exc:
            raise PublicDocumentOCRError("ocr_engine_unavailable") from exc

    def _recognize_pass(self, png: bytes, *, timeout_seconds: float, max_output_bytes: int,
                        language: str, psm: str) -> bytes:
        if type(max_output_bytes) is not int or max_output_bytes <= 0 or type(timeout_seconds) not in (int, float) or not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise PublicDocumentOCRError("ocr_invalid_limits")
        deadline = time.monotonic() + timeout_seconds
        executable, directory = self._verified()
        # No ambient proxy, shell, preload, credential or TESSDATA variables.
        env = {"LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "OMP_THREAD_LIMIT": "1"}
        if os.name == "nt" and os.environ.get("SystemRoot"):
            env["SystemRoot"] = os.environ["SystemRoot"]
        if self.library_directory is not None:
            try:
                library = Path(self.library_directory)
                if os.name != "posix" or not library.is_absolute() or not library.resolve(strict=True).is_dir():
                    raise PublicDocumentOCRError("ocr_engine_configuration_invalid")
                env["LD_LIBRARY_PATH"] = str(library.resolve(strict=True))
            except (OSError, TypeError, RuntimeError) as exc:
                raise PublicDocumentOCRError("ocr_engine_configuration_invalid") from exc
        _remaining(deadline)
        try:
            with tempfile.TemporaryDirectory(prefix="shahab-ocr-") as workspace, tempfile.TemporaryFile() as raster:
                raster.write(png)
                raster.seek(0)
                # A file-backed input avoids pipe deadlock. Retained output is
                # bounded to the authorized limit + one byte, even on failure.
                command = [str(executable), "stdin", "stdout", "--tessdata-dir", str(directory), "-l", language, "--oem", "1", "--psm", psm]
                with subprocess.Popen(command, stdin=raster, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                      shell=False, cwd=workspace, env=env) as process:
                    result: list[bytes] = []
                    failed: list[bool] = []

                    def read() -> None:
                        try:
                            assert process.stdout is not None
                            result.append(process.stdout.read(max_output_bytes + 1))
                        except (OSError, ValueError):
                            failed.append(True)

                    reader = Thread(target=read, daemon=True)
                    reader.start()
                    try:
                        reader.join(_remaining(deadline))
                        if reader.is_alive():
                            raise PublicDocumentOCRError("ocr_timeout")
                        if failed or not result:
                            raise PublicDocumentOCRError("ocr_engine_failed")
                        if len(result[0]) > max_output_bytes:
                            raise PublicDocumentOCRError("ocr_output_limit")
                        if process.wait(timeout=_remaining(deadline)) != 0:
                            raise PublicDocumentOCRError("ocr_engine_failed")
                    except subprocess.TimeoutExpired as exc:
                        raise PublicDocumentOCRError("ocr_timeout") from exc
                    finally:
                        if process.poll() is None:
                            process.kill()
                            process.wait()
                        reader.join()
                self._verified()
                _remaining(deadline)
                return result[0]
        except OSError as exc:
            raise PublicDocumentOCRError("ocr_engine_unavailable") from exc


    def recognize(self, png: bytes, *, timeout_seconds: float, max_output_bytes: int) -> OCRObservation:
        if (type(max_output_bytes) is not int or max_output_bytes <= 0
                or type(timeout_seconds) not in (int, float)
                or not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            raise PublicDocumentOCRError("ocr_invalid_limits")
        deadline = time.monotonic() + timeout_seconds
        primary = self._recognize_pass(png, timeout_seconds=_remaining(deadline),
                                       max_output_bytes=max_output_bytes, language="fas", psm="3")
        review_text = None
        if self.review_model_sha256 is not None:
            remaining_bytes = max_output_bytes - len(primary)
            if remaining_bytes <= 0:
                raise PublicDocumentOCRError("ocr_output_limit")
            # A second independently trained script model has different errors;
            # agreement is still not proof and its raw output never replaces the primary.
            review_text = self._recognize_pass(png, timeout_seconds=_remaining(deadline),
                                              max_output_bytes=remaining_bytes,
                                              language="script/Arabic", psm="6")
        return OCRObservation(primary, "tesseract", self.executable_sha256, self.model_sha256,
                              "fas", review_text, self.review_model_sha256)


def _policy_absolute_path(value: object) -> bool:
    """Syntax-only validation of local absolute paths; no filesystem IO."""
    if not isinstance(value, str) or not value or value != value.strip() or any(ord(ch) < 32 for ch in value):
        return False
    if any(ch in value for ch in "*?[]<>|\"\x7f") or value.startswith(("//", "\\\\")):
        return False
    # Accept platform-neutral signed data, but reject drive-relative, network,
    # traversal and shell-expansion syntax. Actual local checks occur at run time.
    windows = PureWindowsPath(value)
    if windows.is_absolute() and re.fullmatch(r"[A-Za-z]:", windows.drive):
        return ".." not in windows.parts and ":" not in value[2:]
    posix = PurePosixPath(value)
    return posix.is_absolute() and ".." not in posix.parts and "\\" not in value


def validate_ocr_policy(policy: dict) -> dict:
    """Validate private, signed Host-only OCR configuration without reading files.

    No agent-supplied executable, argument, path, environment or fallback is
    accepted. Return a detached canonical-shape copy for authorization binding.
    """
    if type(policy) is not dict or set(policy) != {"engine", "limits"}:
        raise PublicDocumentOCRError("ocr_policy_invalid")
    engine, limits = policy["engine"], policy["limits"]
    if type(engine) is dict and engine.get("kind") == "ketab_onnx":
        from .onnx_document_ocr import KETAB_SHA, DETECTOR_SHA, PARISA_SHA
        required = {"kind", "model_path", "model_sha256", "detector_path", "detector_sha256"}
        review = {"review_model_path", "review_model_sha256"}
        if (set(engine) not in (required, required | review)
                or not all(_policy_absolute_path(engine[key]) for key in ("model_path", "detector_path"))
                or engine["model_sha256"] != KETAB_SHA or engine["detector_sha256"] != DETECTOR_SHA
                or (review.issubset(engine) and
                    (not _policy_absolute_path(engine["review_model_path"]) or engine["review_model_sha256"] != PARISA_SHA))):
            raise PublicDocumentOCRError("ocr_policy_invalid")
        if type(limits) is not dict or set(limits) != set(OCRLimits.__dataclass_fields__):
            raise PublicDocumentOCRError("ocr_policy_invalid")
        OCRLimits(**limits).validate()
        return {"engine": dict(engine), "limits": dict(limits)}
    required_engine = {"executable", "executable_sha256", "tessdata_directory", "model_sha256"}
    if type(engine) is not dict or not required_engine.issubset(engine) or set(engine) - (required_engine | {"library_directory", "review_model_sha256", "runtime_dll_sha256"}):
        raise PublicDocumentOCRError("ocr_policy_invalid")
    if any(not _policy_absolute_path(engine[key]) for key in ("executable", "tessdata_directory")) or (
        "library_directory" in engine and not _policy_absolute_path(engine["library_directory"])
    ) or any(not _digest(engine[key]) for key in ("executable_sha256", "model_sha256")):
        raise PublicDocumentOCRError("ocr_policy_invalid")
    if "review_model_sha256" in engine and not _digest(engine["review_model_sha256"]):
        raise PublicDocumentOCRError("ocr_policy_invalid")
    if "runtime_dll_sha256" in engine:
        dlls = engine["runtime_dll_sha256"]
        if (type(dlls) is not dict or not dlls or any(
                not isinstance(name, str) or re.fullmatch(r"[a-z0-9_.-]+\.dll", name) is None
                or not _digest(digest) for name, digest in dlls.items())):
            raise PublicDocumentOCRError("ocr_policy_invalid")
    if type(limits) is not dict or set(limits) != set(OCRLimits.__dataclass_fields__):
        raise PublicDocumentOCRError("ocr_policy_invalid")
    OCRLimits(**limits).validate()
    detached = dict(engine)
    if "runtime_dll_sha256" in detached:
        detached["runtime_dll_sha256"] = dict(detached["runtime_dll_sha256"])
    return {"engine": detached, "limits": dict(limits)}


def configured_ocr(policy: dict, *, timeout_ceiling: float) -> tuple[OCREngine, OCRLimits]:
    """Bind a verified local engine to the remaining authorization deadline."""
    started = time.monotonic()
    config = validate_ocr_policy(policy)
    if type(timeout_ceiling) not in (int, float) or not math.isfinite(timeout_ceiling) or timeout_ceiling <= 0:
        raise PublicDocumentOCRError("ocr_invalid_limits")
    limits = OCRLimits(**config["limits"])
    deadline = started + min(limits.timeout_seconds, timeout_ceiling)
    args = config["engine"]
    if args.get("kind") == "ketab_onnx":
        from .onnx_document_ocr import PersianONNXEngine
        engine = PersianONNXEngine(
            model_path=Path(args["model_path"]), model_sha256=args["model_sha256"],
            detector_path=Path(args["detector_path"]), detector_sha256=args["detector_sha256"],
            review_model_path=Path(args["review_model_path"]) if "review_model_path" in args else None,
            review_model_sha256=args.get("review_model_sha256"),
        )
        engine._verified()
        return engine, replace(limits, timeout_seconds=_remaining(deadline))
    engine = TesseractEngine(executable=Path(args["executable"]), executable_sha256=args["executable_sha256"],
                            tessdata_directory=Path(args["tessdata_directory"]), model_sha256=args["model_sha256"],
                            library_directory=Path(args["library_directory"]) if "library_directory" in args else None,
                            review_model_sha256=args.get("review_model_sha256"),
                            runtime_dll_sha256=args.get("runtime_dll_sha256"))
    # Validation can be performed on a different publishing platform; if a
    # runtime does not provide the configured native executable fail explicitly.
    if not engine.executable.is_absolute() or not engine.tessdata_directory.is_absolute():
        raise PublicDocumentOCRError("ocr_engine_unavailable")
    engine._verified()
    return engine, replace(limits, timeout_seconds=_remaining(deadline))


# A conservative Arabic/Persian digit normalizer, not a numeric correction.
_NUMERIC_SEPARATOR = r"[./\-‐‑‒–—٫٬،:]"
# ASCII comma binds only an observed three-digit thousands group. A comma
# separating independent numbers (e.g. 1, 2) is not part of a numeric token.
_NUMERIC_TOKEN = re.compile(r"\d+(?:(?:[ \t]*" + _NUMERIC_SEPARATOR + r"[ \t]*\d+)|(?:,(?=\d{3}(?!\d))\d{3}))*")
_WORD_VALUES: dict[str, int] = {}
for _value, _forms in (
    (0, "صفر"), (1, "یک اول یکم"), (2, "دو دوم"), (3, "سه سوم"), (4, "چهار چهارم"),
    (5, "پنج پنجم"), (6, "شش ششم"), (7, "هفت هفتم"), (8, "هشت هشتم"), (9, "نه نهم"),
    (10, "ده دهم"), (11, "یازده یازدهم"), (12, "دوازده دوازدهم"),
    (13, "سیزده سیزدهم"), (14, "چهارده چهاردهم"), (15, "پانزده پانزدهم"),
    (16, "شانزده شانزدهم"), (17, "هفده هفدهم"), (18, "هجده هجدهم"),
    (19, "نوزده نوزدهم"), (20, "بیست بیستم"), (30, "سی سیم سی‌ام"),
    (40, "چهل چهلم"), (50, "پنجاه پنجاهم"), (60, "شصت شصتم"), (70, "هفتاد هفتادم"),
    (80, "هشتاد هشتادم"), (90, "نود نودم"), (100, "صد صدم یکصد یکصدم"),
    (200, "دویست دویستم"), (300, "سیصد سیصدم"), (400, "چهارصد چهارصدم"),
    (500, "پانصد پانصدم"), (600, "ششصد ششصدم"), (700, "هفتصد هفتصدم"),
    (800, "هشتصد هشتصدم"), (900, "نهصد نهصدم"),
):
    for _word in _forms.split():
        _WORD_VALUES[_word] = _value
_WORD = "(?:" + "|".join(map(re.escape, sorted(_WORD_VALUES, key=len, reverse=True))) + ")"
_WRITTEN_DIGITS = re.compile(r"(?<![\w])(?P<words>" + _WORD + r"(?:[\s\u200c]+و[\s\u200c]+" + _WORD +
                             r"){0,2})[\s\u200c]*\((?P<digits>[\dA-Za-z]{1,6})\)")
_SCALE_VALUES = {"هزار": 1000, "میلیون": 1000000, "میلیارد": 1000000000}
_WRITTEN_SCALED = re.compile(
    r"(?<![\w])(?P<words>(?P<coefficient>" + _WORD + r")[\s\u200c]+(?P<scale>هزار|میلیون|میلیارد))"
    r"[\s\u200c]*\((?P<digits>\d{1,12}|\d{1,3}(?:[ \t]*[,٬،.][ \t]*\d{3}){1,4})\)"
)



def _normalize_digits(text: str) -> str:
    return "".join(str(unicodedata.decimal(char)) if char.isdecimal() else char for char in text)


def _numeric_tokens(text: str) -> list[str]:
    """Comparison only: preserve explicit separators and order, ignore adjacent horizontal spaces."""
    return [re.sub(r"[ \t]+", "", _normalize_digits(m.group())) for m in _NUMERIC_TOKEN.finditer(text)]



# Preserve numeric units separately from digit tokens. ASCII and Persian percent
# glyphs express the same observed unit, but omission is not numeric agreement.
def _percentage_tokens(text: str) -> list[str]:
    found = []
    for match in _NUMERIC_TOKEN.finditer(text):
        left, right = match.start() - 1, match.end()
        while left >= 0 and text[left] in " \t":
            left -= 1
        while right < len(text) and text[right] in " \t":
            right += 1
        if (left >= 0 and text[left] in "%٪") or (right < len(text) and text[right] in "%٪"):
            found.append(re.sub(r"[ \t]+", "", _normalize_digits(match.group())))
    return found


_MIXED_GLYPH = re.compile(r"(?<![\w])(?:[A-Za-z]+[۰-۹٠-٩]+|[۰-۹٠-٩]+[A-Za-z]+)[A-Za-z۰-۹٠-٩]*")
_PERCENT_WORD_WITH_FIELD = re.compile(r"درصد[ \t\u200c]*\((?P<value>[^()\n]{1,30})\)")


def numeric_notation_issues(text: str) -> list[dict]:
    """Flag malformed numeric glyphs and omitted observed units, never fix a value."""
    result = []

    def flag(start, end, reason):
        result.append({"start": start, "end": end, "text": text[start:end], "reason": reason,
                       "independent_adjudication_required": True})

    for match in _MIXED_GLYPH.finditer(text):
        flag(match.start(), match.end(), "mixed_latin_persian_numeric_glyph")
    for match in _PERCENT_WORD_WITH_FIELD.finditer(text):
        value = match["value"]
        if _numeric_tokens(value) and not _percentage_tokens(value):
            flag(match.start("value"), match.end("value"), "parenthesized_percent_unit_not_observed")
    for match in _NUMERIC_TOKEN.finditer(text):
        # A compact 5/6 digit year-month resembling a Persian date is ambiguous.
        # Do not silently split an identifier or guess the intended date.
        raw = re.sub(r"[ \t]+", "", _normalize_digits(match.group()))
        if re.fullmatch(r"(?:12|13|14|15)\d{3,4}/\d{1,2}", raw):
            flag(match.start(), match.end(), "compact_date_like_separator_missing")
        elif re.fullmatch(r"\d{3,4}/\d{1,2}/\d{1,3}", raw):
            a, b, c = raw.split("/")
            if len(a) != 4 or len(c) > 2 or not (1 <= int(b) <= 12 and 1 <= int(c) <= 31):
                flag(match.start(), match.end(), "date_like_shape_requires_review")
    return sorted(result, key=lambda x: (x["start"], x["end"], x["reason"]))

def numeric_word_conflicts(text: str) -> list[dict]:
    """Flag redundant printed number-words contradicting adjacent parenthesized digits.

    Simple 0..999 additive forms and an explicit single scale word (thousand,
    million, billion) are recognized conservatively. Ambiguous punctuation or
    mismatch creates candidates, never a correction.
    """
    normalized = text.translate(str.maketrans({"ي": "ی", "ك": "ک"}))
    result = []
    for match in _WRITTEN_DIGITS.finditer(normalized):
        words = re.split(r"[\s\u200c]+و[\s\u200c]+", match["words"])
        values = [_WORD_VALUES[word] for word in words]
        if len(values) > 1 and not (
            all(a > b > 0 for a, b in zip(values, values[1:]))
            and all(a >= 100 and a % 100 == 0 or a >= 20 and a % 10 == 0 for a in values[:-1])
            and len({3 if v >= 100 else 2 if v >= 10 else 1 for v in values}) == len(values)
        ):
            continue
        raw_digits = match["digits"]
        candidate = sum(values)
        if any(c.isalpha() for c in raw_digits):
            if any(c.isdecimal() for c in raw_digits):
                result.append({"observed_words": text[match.start("words"):match.end("words")],
                               "observed_digits": text[match.start("digits"):match.end("digits")],
                               "words_candidate": str(candidate), "reason": "number_words_conflict_with_mixed_glyphs",
                               "independent_adjudication_required": True})
            continue
        if len(raw_digits) > 3:
            continue
        digits = int(_normalize_digits(raw_digits))
        if digits != candidate:
            result.append({"observed_words": text[match.start("words"):match.end("words")],
                           "observed_digits": text[match.start("digits"):match.end("digits")],
                           "words_candidate": str(candidate), "reason": "number_words_disagree_with_digits",
                           "independent_adjudication_required": True})
    for match in _WRITTEN_SCALED.finditer(normalized):
        raw = _normalize_digits(match["digits"])
        candidate = _WORD_VALUES[match["coefficient"]] * _SCALE_VALUES[match["scale"]]
        observed_value = int(re.sub(r"[,٬،. \t]", "", raw))
        # Punctuation is observed, not normalized to a monetary fact.
        # A period or mixed grouping marks uncertain even if the arithmetic
        # interpretation happens to match the written amount.
        separators = {c for c in raw if c in ",٬،."}
        if observed_value != candidate or "." in separators or len(separators) > 1:
            result.append({"observed_words": text[match.start("words"):match.end("words")],
                           "observed_digits": text[match.start("digits"):match.end("digits")],
                           "words_candidate": str(candidate),
                           "reason": "number_words_disagree_with_digits" if observed_value != candidate else
                           "ambiguous_grouping_separators",
                           "independent_adjudication_required": True})
    return result


def _numeric_review(primary: str, secondary: str) -> dict:
    first_ordered, second_ordered = _numeric_tokens(primary), _numeric_tokens(secondary)
    first, second = Counter(first_ordered), Counter(second_ordered)
    percent_first, percent_second = _percentage_tokens(primary), _percentage_tokens(secondary)
    pfirst, psecond = Counter(percent_first), Counter(percent_second)
    answer = {
        "primary_only_tokens": sorted((first - second).elements()),
        "review_only_tokens": sorted((second - first).elements()),
        "comparison": "numeric_token_multiset_not_field_alignment",
        "ordered_tokens_agree": first_ordered == second_ordered,
        "agreement_is_not_verification": True,
        "percent_notation_agree": percent_first == percent_second,
        "primary_only_percent_tokens": sorted((pfirst - psecond).elements()),
        "review_only_percent_tokens": sorted((psecond - pfirst).elements()),
    }
    # The same multiset can conceal swapped article/date fields; no claim of
    # semantic alignment and no automatic correction. Report first disagreement.
    if first_ordered != second_ordered:
        i = next((i for i, (a, b) in enumerate(zip(first_ordered, second_ordered)) if a != b),
                 min(len(first_ordered), len(second_ordered)))
        answer["first_ordered_mismatch"] = {
            "token_index": i + 1,
            "primary": first_ordered[i] if i < len(first_ordered) else None,
            "review": second_ordered[i] if i < len(second_ordered) else None,
        }
    return answer


def extract_public_pdf_ocr(raw: bytes, *, expected_source_sha256: str, page_numbers: Sequence[int],
                           engine: OCREngine, limits: OCRLimits) -> dict:
    """Rasterize explicitly selected 1-based pages and return unverified OCR.

    Every page, all numeric/date/article fields (including missing or mistranscribed
    ones), and the complete document remain subject to independent adjudication.
    Page evidence hash binds the complete source digest, index and raster bytes;
    it is not a hash of an independently stored original PDF page byte stream.
    """
    limits.validate()
    deadline = time.monotonic() + limits.timeout_seconds
    if not isinstance(raw, bytes) or not raw.startswith(b"%PDF-"):
        raise PublicDocumentOCRError("ocr_invalid_pdf")
    if len(raw) > limits.max_source_bytes:
        raise PublicDocumentOCRError("ocr_source_bytes_limit")
    source_hash = sha256(raw).hexdigest()
    if not _digest(expected_source_sha256) or source_hash != expected_source_sha256:
        raise PublicDocumentOCRError("ocr_source_pin_mismatch")
    if not isinstance(page_numbers, (list, tuple)) or not page_numbers or len(page_numbers) > limits.max_pages:
        raise PublicDocumentOCRError("ocr_page_selection_limit")
    if any(type(number) is not int or number <= 0 for number in page_numbers) or len(set(page_numbers)) != len(page_numbers):
        raise PublicDocumentOCRError("ocr_invalid_page_selection")
    if engine is None or not callable(getattr(engine, "recognize", None)):
        raise PublicDocumentOCRError("ocr_engine_unavailable")
    try:
        import pypdfium2 as pdfium
        from pypdf import PdfReader
        from .parsers import _pdfium_lock
    except ImportError as exc:
        raise PublicDocumentOCRError("ocr_renderer_unavailable") from exc
    # Reject encrypted PDFs, even encryption permitting a blank password. No
    # credential handling or active content execution is provided by this tool.
    try:
        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted:
            raise PublicDocumentOCRError("ocr_encrypted_pdf_not_supported")
    except PublicDocumentOCRError:
        raise
    except Exception as exc:
        raise PublicDocumentOCRError("ocr_invalid_pdf") from exc
    scale = limits.dpi / 72.0
    text_bytes = 0
    total_pixels = 0
    pages = []
    identity = None
    try:
        acquired = _pdfium_lock.acquire(timeout=_remaining(deadline))
        if not acquired:
            raise PublicDocumentOCRError("ocr_timeout")
        try:
            with closing(pdfium.PdfDocument(raw)) as doc:
                count = len(doc)
                if max(page_numbers) > count:
                    raise PublicDocumentOCRError("ocr_invalid_page_selection")
                for number in page_numbers:
                    _remaining(deadline)
                    with closing(doc[number - 1]) as page:
                        width, height = page.get_size()
                        if not all(math.isfinite(value) and value > 0 for value in (width, height)):
                            raise PublicDocumentOCRError("ocr_invalid_page_geometry", number)
                        scaled_width, scaled_height = width * scale, height * scale
                        if not math.isfinite(scaled_width) or not math.isfinite(scaled_height):
                            raise PublicDocumentOCRError("ocr_page_pixel_limit", number)
                        pixels = math.ceil(scaled_width) * math.ceil(scaled_height)
                        if pixels > limits.max_pixels_per_page or total_pixels + pixels > limits.max_total_pixels:
                            raise PublicDocumentOCRError("ocr_page_pixel_limit", number)
                        with closing(page.render(scale=scale, grayscale=True, draw_annots=False,
                                                 may_draw_forms=False)) as bitmap:
                            with bitmap.to_pil() as image:
                                actual_width, actual_height = image.size
                                actual_pixels = actual_width * actual_height
                                if actual_pixels > limits.max_pixels_per_page or total_pixels + actual_pixels > limits.max_total_pixels:
                                    raise PublicDocumentOCRError("ocr_page_pixel_limit", number)
                                total_pixels += actual_pixels
                                buf = BytesIO()
                                image.save(buf, format="PNG", dpi=(limits.dpi, limits.dpi))
                                png = buf.getvalue()
                    # PDFium contexts and Pillow backing bitmap are closed
                    # before invoking the local engine. Keep only exact PNG.
                    available = limits.max_output_bytes - text_bytes
                    if available <= 0:
                        raise PublicDocumentOCRError("ocr_output_limit", number)
                    try:
                        observed = engine.recognize(png, timeout_seconds=_remaining(deadline), max_output_bytes=available)
                    except PublicDocumentOCRError as exc:
                        raise PublicDocumentOCRError(exc.code, number) from exc
                    except Exception as exc:
                        raise PublicDocumentOCRError("ocr_engine_failed", number) from exc
                    _remaining(deadline)
                    if not isinstance(observed, OCRObservation) or not isinstance(observed.text, bytes) or not _digest(observed.engine_sha256) or not _digest(observed.model_sha256) or not isinstance(observed.engine_name, str) or not observed.engine_name or observed.language != "fas":
                        raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                    if ((observed.review_text is None) != (observed.review_model_sha256 is None)
                            or observed.review_text is not None and
                            (not isinstance(observed.review_text, bytes) or not _digest(observed.review_model_sha256))):
                        raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                    if observed.detector_sha256 is not None and not _digest(observed.detector_sha256):
                        raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                    current = (observed.engine_name, observed.engine_sha256, observed.model_sha256, observed.language,
                               observed.review_model_sha256, observed.detector_sha256)
                    if identity is not None and current != identity:
                        raise PublicDocumentOCRError("ocr_engine_identity_changed", number)
                    identity = current
                    alternatives = observed.numeric_crop_candidates
                    if not isinstance(alternatives, tuple) or (alternatives and
                            (observed.engine_name != "ketab_onnx" or observed.review_text is None)):
                        raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                    for alternative in alternatives:
                        if not isinstance(alternative, dict) or set(alternative) != {
                                "line_number", "original_box", "expanded_box", "primary_candidate",
                                "review_candidate", "method", "status"} or alternative["status"] != "ocr_unverified" or alternative["method"] not in {"expanded_crop", "thin_ruling_review", "foreground_contrast_review"}:
                            raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        if type(alternative["line_number"]) is not int or alternative["line_number"] < 1:
                            raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        if any(not isinstance(alternative[k], str) for k in ("primary_candidate", "review_candidate")):
                            raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        for key in ("original_box", "expanded_box"):
                            box = alternative[key]
                            if (not isinstance(box, list) or len(box) != 4 or
                                any(type(v) is not int for v in box) or
                                not 0 <= box[0] < box[2] <= actual_width or
                                not 0 <= box[1] < box[3] <= actual_height):
                                raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        a, b = alternative["original_box"], alternative["expanded_box"]
                        if not (b[0] <= a[0] < a[2] <= b[2] and b[1] <= a[1] < a[3] <= b[3]):
                            raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                    weak_lines = observed.weak_contrast_numeric_lines
                    if not isinstance(weak_lines, tuple) or (weak_lines and observed.engine_name != "ketab_onnx"):
                        raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                    weak_line_numbers = set()
                    for item in weak_lines:
                        base_fields = {"line_number", "box", "page_contrast", "crop_contrast", "status"}
                        if not isinstance(item, dict):
                            raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        status = item.get("status")
                        if status == "suspected_low_contrast_numeric":
                            if set(item) != base_fields:
                                raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        elif status == "suspected_sparse_dark_foreground_numeric":
                            if (set(item) != base_fields | {"dark_pixels_per_mille", "pale_pixels_per_mille"}
                                or any(type(item[k]) is not int or not 0 <= item[k] <= 1000
                                       for k in ("dark_pixels_per_mille", "pale_pixels_per_mille"))):
                                raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        else:
                            raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        n = item["line_number"]
                        box = item["box"]
                        if (type(n) is not int or n < 1 or n in weak_line_numbers or
                            any(type(item[k]) is not int or not 0 <= item[k] <= 255 for k in ("page_contrast", "crop_contrast")) or
                            not isinstance(box, list) or len(box) != 4 or any(type(v) is not int for v in box) or
                            not 0 <= box[0] < box[2] <= actual_width or not 0 <= box[1] < box[3] <= actual_height):
                            raise PublicDocumentOCRError("ocr_engine_observation_invalid", number)
                        weak_line_numbers.add(n)
                    extra_bytes = sum(len(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                                 separators=(",", ":"), allow_nan=False).encode("utf-8"))
                                      for value in (alternatives, weak_lines) if value)
                    actual_output = len(observed.text) + len(observed.review_text or b"") + extra_bytes
                    if actual_output > available:
                        raise PublicDocumentOCRError("ocr_output_limit", number)
                    text_bytes += actual_output
                    try:
                        text = observed.text.decode("utf-8", errors="strict")
                        review_text = (observed.review_text.decode("utf-8", errors="strict")
                                       if observed.review_text is not None else None)
                    except UnicodeDecodeError as exc:
                        raise PublicDocumentOCRError("ocr_output_invalid_utf8", number) from exc
                    raster_hash = sha256(png).hexdigest()
                    evidence = sha256(f"shahab-ocr-page-v1\n{source_hash}\n{number}\n{raster_hash}".encode("ascii")).hexdigest()
                    projection = {
                        "page_number": number, "source_sha256": source_hash,
                        "page_evidence_sha256": evidence, "raster_sha256": raster_hash,
                        "width_pixels": actual_width, "height_pixels": actual_height,
                        "dpi": limits.dpi, "text_verbatim": text,
                        "text_sha256": sha256(observed.text).hexdigest(),
                        "status": "ocr_unverified" if text.strip() else "ocr_no_text",
                        "numeric_spans_unverified": [{"start": m.start(), "end": m.end(), "text": m.group()}
                                                     for m in _NUMERIC_TOKEN.finditer(text)],
                        "independent_adjudication_required": True,
                        "uncertainty": ["all_ocr_text_unverified", "dates_numbers_and_article_references_require_independent_adjudication",
                                        "omitted_or_nonnumeric_misrecognized_fields_may_not_appear_in_numeric_spans"],
                    }
                    if alternatives:
                        projection["numeric_crop_candidates_unverified"] = list(alternatives)
                    if weak_lines:
                        projection["weak_contrast_numeric_lines_unverified"] = list(weak_lines)
                        # Preserve raw recognition including suspect glyphs. Do
                        # not let faint watermark fragments masquerade as facts.
                        newlines = [m.start() for m in re.finditer("\n", text)]
                        for span in projection["numeric_spans_unverified"]:
                            line_number = bisect_right(newlines, span["start"]) + 1
                            if line_number in weak_line_numbers:
                                evidence_row = next(x for x in weak_lines if x["line_number"] == line_number)
                                span["visual_support"] = ("suspected_sparse_dark_foreground_review_required"
                                    if evidence_row["status"] == "suspected_sparse_dark_foreground_numeric"
                                    else "suspected_low_contrast_review_required")
                    notation = numeric_notation_issues(text)
                    if notation:
                        projection["numeric_notation_issues_unverified"] = notation
                    conflicts = numeric_word_conflicts(text)
                    if conflicts:
                        projection["numeric_word_conflicts"] = conflicts
                    if review_text is not None:
                        assert observed.review_text is not None
                        projection["review_observation"] = {
                            **({"language": "fas", "reader": "parisa_onnx"} if observed.engine_name == "ketab_onnx" else {"language": "script/Arabic", "psm": 6}),
                            "model_sha256": observed.review_model_sha256,
                            "text_verbatim": review_text, "text_sha256": sha256(observed.review_text).hexdigest(),
                            "numeric_word_conflicts": numeric_word_conflicts(review_text),
                            "numeric_notation_issues_unverified": numeric_notation_issues(review_text),
                            **_numeric_review(text, review_text),
                        }
                    # Charge new derived diagnostics to the same signed output budget.
                    extra_diagnostics = {"primary_notation": notation}
                    if review_text is not None:
                        extra_diagnostics["review_notation"] = projection["review_observation"]["numeric_notation_issues_unverified"]
                        for k in ("percent_notation_agree", "primary_only_percent_tokens", "review_only_percent_tokens"):
                            extra_diagnostics[k] = projection["review_observation"][k]
                    extra_diagnostic_bytes = len(json.dumps(extra_diagnostics, ensure_ascii=False,
                        sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")) if (notation or review_text is not None) else 0
                    if text_bytes + extra_diagnostic_bytes > limits.max_output_bytes:
                        raise PublicDocumentOCRError("ocr_output_limit", number)
                    text_bytes += extra_diagnostic_bytes
                    pages.append(projection)
        finally:
            _pdfium_lock.release()
    except PublicDocumentOCRError:
        raise
    except Exception as exc:
        raise PublicDocumentOCRError("ocr_render_failed") from exc
    _remaining(deadline)
    if not any(page["text_verbatim"].strip() for page in pages):
        raise PublicDocumentOCRError("ocr_no_text")
    assert identity is not None
    return {"document_type": "pdf_ocr", "source_sha256": source_hash, "pages_total": count,
            "pages_selected": list(page_numbers), "pages": pages, "total_pixels": total_pixels,
            "output_bytes": text_bytes, "engine": {"name": identity[0], "sha256": identity[1],
                                                     "model_sha256": identity[2], "language": identity[3],
                                                     **({"review_model_sha256": identity[4]} if identity[4] else {}),
                                                     **({"detector_sha256": identity[5]} if identity[5] else {})},
            "status": "ocr_unverified", "ocr_performed": True, "network_authority": False,
            "legal_acceptance": False, "independent_adjudication_required": True}
