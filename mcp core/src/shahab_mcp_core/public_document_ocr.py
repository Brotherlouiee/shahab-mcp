"""Optional, local OCR for exact public PDF bytes. Never adjudicates legal text.

The Host, not an agent, supplies the engine, artifact pins and explicit limits.
No network access is performed here. The Host must enforce the public-read
scope, run this in its existing isolated worker, and account its deadline and
native resource usage. PDFium rasterization is synchronous: elapsed time is
checked before/after it, not a substitute for the Host's worker deadline.
"""
from __future__ import annotations

import math
import os
import re
import subprocess
import tempfile
import time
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
            return executable, directory
        except (OSError, TypeError, RuntimeError) as exc:
            raise PublicDocumentOCRError("ocr_engine_unavailable") from exc

    def recognize(self, png: bytes, *, timeout_seconds: float, max_output_bytes: int) -> OCRObservation:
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
                command = [str(executable), "stdin", "stdout", "--tessdata-dir", str(directory), "-l", "fas", "--psm", "3"]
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
                return OCRObservation(result[0], "tesseract", self.executable_sha256, self.model_sha256, "fas")
        except OSError as exc:
            raise PublicDocumentOCRError("ocr_engine_unavailable") from exc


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
    required_engine = {"executable", "executable_sha256", "tessdata_directory", "model_sha256"}
    if type(engine) is not dict or not required_engine.issubset(engine) or set(engine) - (required_engine | {"library_directory"}):
        raise PublicDocumentOCRError("ocr_policy_invalid")
    if any(not _policy_absolute_path(engine[key]) for key in ("executable", "tessdata_directory")) or (
        "library_directory" in engine and not _policy_absolute_path(engine["library_directory"])
    ) or any(not _digest(engine[key]) for key in ("executable_sha256", "model_sha256")):
        raise PublicDocumentOCRError("ocr_policy_invalid")
    if type(limits) is not dict or set(limits) != set(OCRLimits.__dataclass_fields__):
        raise PublicDocumentOCRError("ocr_policy_invalid")
    OCRLimits(**limits).validate()
    return {"engine": dict(engine), "limits": dict(limits)}


def configured_ocr(policy: dict, *, timeout_ceiling: float) -> tuple[TesseractEngine, OCRLimits]:
    """Bind a verified local engine to the remaining authorization deadline."""
    started = time.monotonic()
    config = validate_ocr_policy(policy)
    if type(timeout_ceiling) not in (int, float) or not math.isfinite(timeout_ceiling) or timeout_ceiling <= 0:
        raise PublicDocumentOCRError("ocr_invalid_limits")
    limits = OCRLimits(**config["limits"])
    deadline = started + min(limits.timeout_seconds, timeout_ceiling)
    args = config["engine"]
    engine = TesseractEngine(executable=Path(args["executable"]), executable_sha256=args["executable_sha256"],
                            tessdata_directory=Path(args["tessdata_directory"]), model_sha256=args["model_sha256"],
                            library_directory=Path(args["library_directory"]) if "library_directory" in args else None)
    # Validation can be performed on a different publishing platform; if a
    # runtime does not provide the configured native executable fail explicitly.
    if not engine.executable.is_absolute() or not engine.tessdata_directory.is_absolute():
        raise PublicDocumentOCRError("ocr_engine_unavailable")
    engine._verified()
    return engine, replace(limits, timeout_seconds=_remaining(deadline))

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
                                image.save(buf, format="PNG")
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
                    current = (observed.engine_name, observed.engine_sha256, observed.model_sha256, observed.language)
                    if identity is not None and current != identity:
                        raise PublicDocumentOCRError("ocr_engine_identity_changed", number)
                    identity = current
                    if len(observed.text) > available:
                        raise PublicDocumentOCRError("ocr_output_limit", number)
                    text_bytes += len(observed.text)
                    try:
                        text = observed.text.decode("utf-8", errors="strict")
                    except UnicodeDecodeError as exc:
                        raise PublicDocumentOCRError("ocr_output_invalid_utf8", number) from exc
                    raster_hash = sha256(png).hexdigest()
                    evidence = sha256(f"shahab-ocr-page-v1\n{source_hash}\n{number}\n{raster_hash}".encode("ascii")).hexdigest()
                    pages.append({
                        "page_number": number, "source_sha256": source_hash,
                        "page_evidence_sha256": evidence, "raster_sha256": raster_hash,
                        "width_pixels": actual_width, "height_pixels": actual_height,
                        "dpi": limits.dpi, "text_verbatim": text,
                        "text_sha256": sha256(observed.text).hexdigest(),
                        "status": "ocr_unverified" if text.strip() else "ocr_no_text",
                        "numeric_spans_unverified": [{"start": m.start(), "end": m.end(), "text": m.group()}
                                                     for m in re.finditer(r"\d+(?:[./\-٫٬،:]\d+)*", text)],
                        "independent_adjudication_required": True,
                        "uncertainty": ["all_ocr_text_unverified", "dates_numbers_and_article_references_require_independent_adjudication",
                                        "omitted_or_nonnumeric_misrecognized_fields_may_not_appear_in_numeric_spans"],
                    })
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
                                                     "model_sha256": identity[2], "language": identity[3]},
            "status": "ocr_unverified", "ocr_performed": True, "network_authority": False,
            "legal_acceptance": False, "independent_adjudication_required": True}
