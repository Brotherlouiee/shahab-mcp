"""Deterministic data-only extension manifest for installed built-in codecs.

Manifest values select identifiers from this module's closed table. They never
name Python objects or affect imports, paths, commands, or network access.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from dataclasses import dataclass

from .read_codec import strict_loads

CONTRACT_VERSION = 1
_ID = re.compile(r"[a-z][a-z0-9]*(?:[.-][a-z0-9]+){1,7}")
_CAPABILITY = re.compile(r"[a-z][a-z0-9-]{0,31}")
_MISSING = object()


@dataclass(frozen=True)
class Extension:
    extension_id: str
    kind: str
    contract_version: int
    media_types: tuple[str, ...]
    capabilities: tuple[str, ...]
    implementation: str


def canonical_bytes(value: object) -> bytes:
    """Return the one deterministic UTF-8 representation used for manifests."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def serialize_manifest(extensions: list[dict]) -> bytes:
    """Serialize an already-authored manifest using the canonical wire form."""
    return canonical_bytes({"contract_version": CONTRACT_VERSION, "extensions": extensions})


def manifest_sha256(raw: bytes | str) -> str:
    """Integrity receipt only; it is not an authority or trust decision."""
    return hashlib.sha256(parse_manifest(raw).canonical).hexdigest()


@dataclass(frozen=True)
class ParsedManifest:
    extensions: tuple[Extension, ...]
    canonical: bytes


def parse_manifest(raw: bytes | str) -> ParsedManifest:
    if type(raw) is str:
        try:
            raw = raw.encode("utf-8")
        except UnicodeError as exc:
            raise ValueError("invalid_extension_manifest") from exc
    if type(raw) is not bytes:
        raise ValueError("invalid_extension_manifest")
    try:
        document = strict_loads(raw)
        if type(document) is not dict or set(document) != {"contract_version", "extensions"}:
            raise ValueError("invalid_extension_manifest")
        if type(document["contract_version"]) is not int or document["contract_version"] != CONTRACT_VERSION:
            raise ValueError("unsupported_extension_contract")
        rows = document["extensions"]
        if type(rows) is not list:
            raise ValueError("invalid_extension_manifest")

        parsed: list[Extension] = []
        ids: set[str] = set()
        aliases: set[str] = set()
        for row in rows:
            fields = {"id", "kind", "contract_version", "media_types", "capabilities", "implementation"}
            if type(row) is not dict or set(row) != fields:
                raise ValueError("invalid_extension_entry")
            extension_id, kind, version = row["id"], row["kind"], row["contract_version"]
            implementation = row["implementation"]
            media_types, capabilities = row["media_types"], row["capabilities"]
            if (type(extension_id) is not str or not _ID.fullmatch(extension_id)
                    or extension_id in ids or kind not in ("codec", "protocol")
                    or type(version) is not int or version != CONTRACT_VERSION
                    or type(implementation) is not str or not _ID.fullmatch(implementation)
                    or type(media_types) is not list or type(capabilities) is not list
                    or any(type(v) is not str for v in media_types + capabilities)):
                raise ValueError("invalid_extension_entry")
            if len(media_types) != len(set(media_types)) or len(capabilities) != len(set(capabilities)):
                raise ValueError("duplicate_extension_value")
            if any(not _CAPABILITY.fullmatch(value) for value in capabilities):
                raise ValueError("invalid_extension_capability")
            if kind == "codec":
                if (set(capabilities) not in ({"encode", "decode"}, {"decode"}) or not media_types
                        or any(not re.fullmatch(r"[a-z0-9!#$&^_.+-]+/[a-z0-9!#$&^_.+-]+", v)
                                           for v in media_types)
                        or any(v in aliases for v in media_types)):
                    raise ValueError("conflicting_extension_media_type")
                aliases.update(media_types)
            elif media_types or set(capabilities) - {"unary", "stream", "client-stream", "server-stream", "bidirectional-stream"}:
                raise ValueError("protocol_declaration_not_supported")
            ids.add(extension_id)
            parsed.append(Extension(extension_id, kind, version, tuple(media_types),
                                    tuple(capabilities), implementation))
        canonical = canonical_bytes(document)
        return ParsedManifest(tuple(parsed), canonical)
    except (KeyError, TypeError, RecursionError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid_extension_manifest") from exc


def _opaque_encode(value: object, options: dict) -> bytes:
    if options.get("charset", "utf-8") != "utf-8" or "exact_decimal" in options:
        raise ValueError("invalid_extension_options")
    if type(value) is not str:
        raise ValueError("invalid_opaque_value")
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, TypeError) as exc:
        raise ValueError("invalid_opaque_value") from exc


def _opaque_decode(raw: bytes, options: dict) -> dict:
    if options.get("charset", "utf-8") != "utf-8" or "exact_decimal" in options or type(raw) is not bytes:
        raise ValueError("invalid_extension_options")
    return {"size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _json_encode(value: object, options: dict) -> bytes:
    if options.get("charset", "utf-8") != "utf-8" or options.get("exact_decimal", False):
        raise ValueError("invalid_extension_options")
    try:
        return json.dumps(value, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":")).encode("utf-8")
    except (ValueError, TypeError, RecursionError) as exc:
        raise ValueError("invalid_json_value") from exc


def _json_decode(raw: bytes, options: dict) -> object:
    if options.get("charset", "utf-8") != "utf-8" or options.get("exact_decimal", False):
        raise ValueError("invalid_extension_options")
    if type(raw) is not bytes:
        raise ValueError("invalid_json_value")
    return strict_loads(raw)


DOCUMENT_MEDIA = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "png": "image/png",
    "jpeg": "image/jpeg",
    "zip": "application/zip",
    "rar": "application/vnd.rar",
}

_ARCHIVE_MEDIA={"zip":frozenset({"application/zip","application/x-zip-compressed"}),
                "rar":frozenset({"application/vnd.rar","application/x-rar-compressed","application/x-rar"})}
_ARCHIVE_OPTIONS={"max_expanded_bytes","max_records","max_depth","max_chars","max_rows","max_columns","max_pixels"}

def document_media_types(kind):
    return _ARCHIVE_MEDIA.get(kind,frozenset({DOCUMENT_MEDIA[kind]}))



def validate_document_options(kind, options):
    common = {"extension_manifest", "extension_id", "media_type"}
    fields = {
        "pdf": {"max_chars"},
        "xlsx": {"sheet", "max_rows", "max_columns", "max_expanded_bytes"},
        "docx": {"max_chars", "max_records", "max_expanded_bytes"},
        "png": {"max_pixels"},
        "jpeg": {"max_pixels"},
        "zip": _ARCHIVE_OPTIONS, "rar": _ARCHIVE_OPTIONS,
    }.get(kind, set())
    if (kind not in DOCUMENT_MEDIA or set(options) != common | fields or
            options["media_type"] not in document_media_types(kind) or
            any(type(options[k]) is not int or options[k] <= 0
                for k in fields - {"sheet"}) or
            ("sheet" in fields and (type(options["sheet"]) is not str or not options["sheet"]))):
        raise ValueError("invalid_document_consumer_options")


def _document_decode(kind, raw, options):
    validate_document_options(kind, options)
    if type(raw) is not bytes:
        raise ValueError("invalid_document_bytes")
    # Require the existing Host-authenticated R2 native admission before any
    # native parser loads or allocates. The active budget is established by
    # read_flow only after the Host verifies the worker's OS envelope.
    from .read_resources import _active_r2
    budget = _active_r2.get()
    if budget is None or budget.admitted_envelope is None or budget.checkpoint is None:
        raise ValueError("resource_runtime_unverified")
    budget.checkpoint()
    if kind in ("zip","rar"):
        from .read_archive import decode_archive
        return decode_archive(raw,kind,options,budget)
    from .parsers import parse_document
    digest = hashlib.sha256(raw).hexdigest()
    common = {"url": "", "claimed_type": kind, "content_type": DOCUMENT_MEDIA[kind],
              "strict_consumer": True}
    evidence = {"size": len(raw), "sha256": digest}
    if kind == "pdf":
        parsed = parse_document(raw, max_chars=options["max_chars"], **common)
        budget.checkpoint()
        return [{"text": parsed["text"], **evidence}]
    if kind == "docx":
        parsed = parse_document(raw, max_chars=options["max_chars"],
                                max_records=options["max_records"],
                                max_expanded_bytes=options["max_expanded_bytes"], **common)
        budget.checkpoint()
        return [dict(block, **evidence) for block in parsed["blocks"]]
    if kind in ("png", "jpeg"):
        parsed = parse_document(raw, max_pixels=options["max_pixels"], **common)
        budget.checkpoint()
        return [{"width": parsed["width"], "height": parsed["height"],
                 "frames": parsed["frames"], "format": parsed["format"], **evidence}]
    parsed = parse_document(raw, sheet=options["sheet"], max_rows=options["max_rows"],
                            max_columns=options["max_columns"],
                            max_expanded_bytes=options["max_expanded_bytes"], **common)
    budget.checkpoint()
    return [{"row": r, "column": c, "value": value, **evidence}
            for r, row in enumerate(parsed["rows"], 1)
            for c, value in enumerate(row, 1)]


def _pdf_decode(raw, options):
    return _document_decode("pdf", raw, options)


def _xlsx_decode(raw, options):
    return _document_decode("xlsx", raw, options)


def _docx_decode(raw, options):
    return _document_decode("docx", raw, options)


def _png_decode(raw, options):
    return _document_decode("png", raw, options)


def _jpeg_decode(raw, options):
    return _document_decode("jpeg", raw, options)


def _zip_decode(raw, options):
    return _document_decode("zip", raw, options)


def _rar_decode(raw, options):
    return _document_decode("rar", raw, options)


@dataclass(frozen=True)
class _Builtin:
    kind: str
    format_name: str
    media_types: frozenset[str]
    capabilities: frozenset[str]
    encode: object
    decode: object


# Only implementations defined here can run. This table is the installed-code
# allowlist; manifest implementation strings are never imported or evaluated.
_INSTALLED = {
    "builtin.codec.json.v1": _Builtin("codec", "json", frozenset({"application/json"}),
                                      frozenset({"encode", "decode"}), _json_encode, _json_decode),
    "builtin.codec.opaque.v1": _Builtin("codec", "opaque", frozenset({"application/octet-stream"}),
                                        frozenset({"encode", "decode"}), _opaque_encode, _opaque_decode),
    "builtin.codec.pdf.v1": _Builtin("codec", "pdf", frozenset({DOCUMENT_MEDIA["pdf"]}),
                                     frozenset({"decode"}), None, _pdf_decode),
    "builtin.codec.xlsx.v1": _Builtin("codec", "xlsx", frozenset({DOCUMENT_MEDIA["xlsx"]}),
                                      frozenset({"decode"}), None, _xlsx_decode),
    "builtin.codec.docx.v1": _Builtin("codec", "docx", frozenset({DOCUMENT_MEDIA["docx"]}),
                                      frozenset({"decode"}), None, _docx_decode),
    "builtin.codec.png.v1": _Builtin("codec", "png", frozenset({DOCUMENT_MEDIA["png"]}),
                                     frozenset({"decode"}), None, _png_decode),
    "builtin.codec.jpeg.v1": _Builtin("codec", "jpeg", frozenset({DOCUMENT_MEDIA["jpeg"]}),
                                      frozenset({"decode"}), None, _jpeg_decode),
    "builtin.codec.zip.v1": _Builtin("codec", "zip", document_media_types("zip"),
                                    frozenset({"decode"}), None, _zip_decode),
    "builtin.codec.rar.v1": _Builtin("codec", "rar", document_media_types("rar"),
                                    frozenset({"decode"}), None, _rar_decode),
}


def resolve(raw: bytes | str, extension_id: str, media_type: str, *, kind: str = "codec") -> _Builtin:
    """Resolve an exact manifest entry through the closed installed table."""
    parsed = parse_manifest(raw)
    entry = next((item for item in parsed.extensions if item.extension_id == extension_id), None)
    if entry is None or entry.kind != kind:
        raise ValueError("unknown_extension")
    implementation = _INSTALLED.get(entry.implementation)
    if implementation is None:
        raise ValueError("unsupported_extension")
    if (implementation.kind != entry.kind or entry.contract_version != CONTRACT_VERSION
            or set(entry.capabilities) != implementation.capabilities
            or tuple(sorted(entry.media_types)) != tuple(sorted(implementation.media_types))
            or media_type not in implementation.media_types):
        raise ValueError("extension_contract_mismatch")
    return implementation


def dispatch(direction: str, kind: str, value: object, options: dict):
    """Return the selected handler result, or the private sentinel if unused."""
    has_manifest = "extension_manifest" in options
    has_id = "extension_id" in options
    has_media = "media_type" in options
    if not (has_manifest or has_id or has_media):
        return _MISSING
    if not (has_manifest and has_id and has_media) or type(options["extension_id"]) is not str:
        raise ValueError("invalid_extension_selection")
    handler = resolve(options["extension_manifest"], options["extension_id"], options["media_type"])
    if kind != handler.format_name:
        raise ValueError("extension_format_mismatch")
    if direction == "encode" and "encode" in handler.capabilities:
        return handler.encode(value, options)
    if direction == "decode":
        return handler.decode(value, options)
    raise ValueError("invalid_extension_direction")


def is_selected(value: object) -> bool:
    return value is not _MISSING
