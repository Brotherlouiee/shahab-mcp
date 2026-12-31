"""Evidence-bound, read-only public search GET projection.

This module neither authenticates a signature nor performs network I/O. The
caller must independently verify the signed contract and the current response's
source identity, then run the existing Host dispatch/DNS/budget controls.
Only a *fresh, exact raw proof* can be used to project a URL. An inline script
proof represents an explicitly reviewed script digest; it is not a JS engine,
a general static analyzer, nor a permission to execute browser code.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from hashlib import sha256
import ipaddress
import json
import re
from urllib.parse import urlencode, urljoin, urlsplit
import unicodedata

from bs4 import BeautifulSoup
from bs4.element import Tag


class PublicSearchContractError(ValueError):
    """The signed public-search contract or its live evidence does not match."""


def _require(condition, reason="invalid_public_search_contract"):
    if not condition:
        raise PublicSearchContractError(reason)


_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*", re.ASCII)
_DIGEST = re.compile(r"[a-f0-9]{64}", re.ASCII)
_PATH = re.compile(r"/[A-Za-z0-9._~/-]*", re.ASCII)
_HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+", re.ASCII)
_NONPUBLIC = frozenset({
    "login", "logout", "signin", "signout", "authenticate", "register",
    "delete", "remove", "pay", "payment", "transfer", "submit", "confirm",
    "withdraw", "admin", "account", "profile", "reset", "callback", "redirect",
})
# Parameter names controlling credentials, navigation, methods or state are
# deliberately not part of a public search vocabulary.
_FORBIDDEN_NAMES = frozenset({
    "password", "passwd", "token", "session", "sessionid", "sid", "checksum",
    "csrf", "xsrf", "secret", "signature", "authorization", "auth", "apikey",
    "credential", "cookie", "otp", "redirect", "redirecturl", "return", "returnurl",
    "next", "continue", "callback", "url", "destination", "target", "location",
    "action", "method", "operation", "command", "endpoint", "host", "protocol",
})


def _safe_name(name):
    if type(name) is not str or not _NAME.fullmatch(name):
        return False
    split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()
    parts = re.split(r"[-_]", split)
    joined = "".join(parts)
    return not (set(parts) & _FORBIDDEN_NAMES or joined in _FORBIDDEN_NAMES or
                any(x in joined for x in ("token", "password", "session", "csrf", "xsrf", "secret",
                                           "credential", "redirect", "returnurl", "apikey")))


def _endpoint(url):
    _require(type(url) is str and url.isascii() and url.isprintable()
             and "\\" not in url and "%" not in url and "?" not in url and "#" not in url)
    try:
        p = urlsplit(url)
        port = p.port
    except ValueError as exc:
        raise PublicSearchContractError("invalid_public_search_endpoint") from exc
    _require(p.scheme == "https" and p.hostname and p.netloc == p.hostname
             and port is None and not p.username and not p.password and
             _HOST.fullmatch(p.hostname) and not p.hostname.endswith((".local", ".internal", ".localhost"))
             and _PATH.fullmatch(p.path) and "//" not in p.path
             and all(segment not in (".", "..") for segment in p.path.split("/"))
             and not (set(p.path.lower().split("/")) & _NONPUBLIC), "invalid_public_search_endpoint")
    try:
        ipaddress.ip_address(p.hostname)
    except ValueError:
        # Reject browser-permissive numeric encodings of IPv4, including
        # shortened/dotted numeric domains. DNS is still verified by Host.
        _require(bool(re.fullmatch(r"[a-z][a-z0-9-]*", p.hostname.split(".")[-1])), "invalid_public_search_endpoint")
    else:
        raise PublicSearchContractError("ip_literal_public_search_endpoint")
    return p


def _is_text_value(value):
    if type(value) is not str or not value or value != value.strip():
        return False
    # Reject delimiters and URI-like values often used for open redirects or
    # injected query strings. Persian ZWNJ is normal orthography.
    return not any(ch in value for ch in ("&", "=", "#", "?", "%", "/", "\\", ":", "@")) and all(
        (unicodedata.category(ch)[0] not in ("C", "Z") or ch in (" ", "\u200c"))
        for ch in value
    )


def _is_select_value(value):
    return _is_text_value(value)


@dataclass(frozen=True)
class PublicSearchField:
    name: str
    kind: str
    required: bool
    control_selector: str
    max_length: int | None = None
    values: tuple[str, ...] = ()
    date_format: str | None = None

    @classmethod
    def from_dict(cls, name, row):
        _require(_safe_name(name) and type(row) is dict)
        required_keys = {"kind", "required", "control_selector"}
        _require(type(row.get("required")) is bool and type(row.get("control_selector")) is str
                 and bool(row["control_selector"].strip()))
        kind = row.get("kind")
        if kind == "text":
            _require(set(row) == required_keys | {"max_length"}
                     and type(row["max_length"]) is int and row["max_length"] > 0)
            return cls(name, kind, row["required"], row["control_selector"], row["max_length"])
        if kind == "date":
            _require(set(row) == required_keys | {"format"} and row["format"] in ("YYYY/MM/DD", "YYYY-MM-DD"))
            return cls(name, kind, row["required"], row["control_selector"], date_format=row["format"])
        _require(kind == "select" and set(row) == required_keys | {"values"}
                 and type(row["values"]) is list and bool(row["values"])
                 and all(_is_select_value(v) for v in row["values"])
                 and len(set(row["values"])) == len(row["values"]))
        return cls(name, kind, row["required"], row["control_selector"], values=tuple(row["values"]))

    def as_dict(self):
        result = dict(kind=self.kind, required=self.required, control_selector=self.control_selector)
        if self.kind == "text":
            result["max_length"] = self.max_length
        elif self.kind == "date":
            result["format"] = self.date_format
        else:
            result["values"] = list(self.values)
        return result


@dataclass(frozen=True)
class PublicSearchContract:
    source_url: str
    source_sha256: str
    action_url: str
    form_selector: str
    fields: tuple[PublicSearchField, ...]
    query_bytes: int
    proof_kind: str
    script_selector: str | None = None
    script_sha256: str | None = None
    script_literals: tuple[str, ...] = ()
    source_binding: str = "exact_raw"
    form_shape_sha256: str | None = None

    @classmethod
    def from_dict(cls, row):
        required_keys = {
            "source_url", "source_sha256", "action_url", "form_selector", "fields", "query_bytes", "proof"
        }
        _require(type(row) is dict and required_keys <= set(row) <= required_keys | {"source_binding", "form_shape_sha256"})
        binding = row.get("source_binding", "exact_raw")
        shape_sha = row.get("form_shape_sha256")
        if binding == "exact_raw":
            _require("form_shape_sha256" not in row)
        else:
            _require(binding == "reviewed_live_shape" and type(shape_sha) is str and _DIGEST.fullmatch(shape_sha),
                     "missing_reviewed_public_form_shape")
        source, action = _endpoint(row["source_url"]), _endpoint(row["action_url"])
        _require(source.netloc == action.netloc, "cross_origin_public_search")
        _require(type(row["source_sha256"]) is str and _DIGEST.fullmatch(row["source_sha256"])
                 and type(row["form_selector"]) is str and bool(row["form_selector"].strip())
                 and type(row["query_bytes"]) is int and row["query_bytes"] > 0
                 and type(row["fields"]) is dict and bool(row["fields"]))
        fields = tuple(PublicSearchField.from_dict(name, spec) for name, spec in row["fields"].items())
        _require(len({f.control_selector for f in fields}) == len(fields), "duplicate_public_search_control")
        proof = row["proof"]
        _require(type(proof) is dict)
        kind = proof.get("kind")
        if kind == "form_get":
            _require(set(proof) == {"kind"} and binding == "exact_raw")
            return cls(row["source_url"], row["source_sha256"], row["action_url"], row["form_selector"],
                       fields, row["query_bytes"], kind)
        _require(kind == "reviewed_get_script" and set(proof) == {"kind", "script_selector", "script_sha256", "script_literals"}
                 and type(proof["script_selector"]) is str and bool(proof["script_selector"].strip())
                 and type(proof["script_sha256"]) is str and _DIGEST.fullmatch(proof["script_sha256"])
                 and type(proof["script_literals"]) is list and bool(proof["script_literals"])
                 and all(type(v) is str and bool(v.strip()) for v in proof["script_literals"])
                 and len(set(proof["script_literals"])) == len(proof["script_literals"]))
        # The signed reviewed literals must establish the exact navigation path
        # and each GET parameter name. No generic "script was present" proof.
        _require(any(action.path == literal or action.path.lstrip("/") == literal
                     for literal in proof["script_literals"]), "missing_reviewed_get_path")
        _require(all(any(re.search(r"(?<![A-Za-z0-9_-])" + re.escape(field.name) + r"(?![A-Za-z0-9_-])", literal)
                         for literal in proof["script_literals"]) for field in fields), "missing_reviewed_get_parameter")
        return cls(row["source_url"], row["source_sha256"], row["action_url"], row["form_selector"],
                   fields, row["query_bytes"], kind, proof["script_selector"], proof["script_sha256"],
                   tuple(proof["script_literals"]), binding, shape_sha)

    def as_dict(self):
        proof = {"kind": self.proof_kind}
        if self.proof_kind == "reviewed_get_script":
            proof.update(script_selector=self.script_selector, script_sha256=self.script_sha256,
                         script_literals=list(self.script_literals))
        result = dict(source_url=self.source_url, source_sha256=self.source_sha256, action_url=self.action_url,
                      form_selector=self.form_selector, fields={f.name: f.as_dict() for f in self.fields},
                      query_bytes=self.query_bytes, proof=proof)
        if self.source_binding != "exact_raw":
            result["source_binding"] = self.source_binding
        if self.form_shape_sha256 is not None:
            result["form_shape_sha256"] = self.form_shape_sha256
        return result


def _validated(contract):
    if isinstance(contract, PublicSearchContract):
        # A hand-constructed dataclass must not bypass the checked constructor.
        return PublicSearchContract.from_dict(contract.as_dict())
    return PublicSearchContract.from_dict(contract)


def _one(root, selector, kind):
    try:
        nodes = root.select(selector)
    except Exception as exc:
        raise PublicSearchContractError("invalid_public_search_selector") from exc
    _require(len(nodes) == 1 and nodes[0].name in kind, "public_search_selector_mismatch")
    return nodes[0]


def _public_control(node):
    for tag in (node, *node.parents):
        if not isinstance(tag, Tag):
            continue
        if (tag.name in ("template", "noscript") or tag.has_attr("hidden") or tag.has_attr("inert")
                or tag.has_attr("disabled") or str(tag.get("aria-hidden", "")).lower() == "true"
                or re.search(r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b",
                             str(tag.get("style", "")), re.I)):
            return False
    return True


def _form_action(source_url, form):
    action = str(form.get("action", ""))
    if not action:
        return source_url
    # Relative links only in a normal absolute-path/relative-path form.
    _require(action == action.strip() and action.isascii() and action.isprintable() and not action.startswith("//") and "\\" not in action and "%" not in action
             and "?" not in action and "#" not in action and not any(p in (".", "..") for p in action.split("/")))
    target = urljoin(source_url, action)
    _endpoint(target)
    return target


_FORM_SHAPE_ATTRS = ("id", "name", "method", "action", "enctype", "target",
                     "accept-charset", "onsubmit", "class", "style", "role", "novalidate")
_CONTROL_SHAPE_ATTRS = ("id", "name", "type", "required", "disabled", "readonly",
                        "multiple", "maxlength", "minlength", "pattern", "min", "max",
                        "step", "form", "hidden", "inert", "aria-hidden", "class", "style",
                        "inputmode", "onchange", "oninput", "onclick", "aria-disabled")


def _shape_attrs(node, names):
    # Deliberately exclude the current input value and all hidden control
    # values. Only the final hash of the selected public control shape leaves
    # this function. No anonymous session state or credentials are propagated.
    return {key: node.attrs[key] for key in names if key in node.attrs}


def _control_shape(node, field):
    row = {"field": field.name, "selector": field.control_selector, "tag": node.name,
           "attrs": _shape_attrs(node, _CONTROL_SHAPE_ATTRS)}
    if node.name == "select":
        row["public_options"] = [
            {"option": str(o.get("value", o.get_text())), "label": o.get_text(strip=True),
             "disabled": not _public_control(o)}
            for o in node.find_all("option")
        ]
    return row


def _checked_proof(body: bytes, source_url: str, contract, *, observed_source_sha256=None):
    """Verify the signed reference and/or independent current receipt and return proof shape hash."""
    contract = _validated(contract)
    _require(type(body) is bytes and source_url == contract.source_url, "public_search_source_mismatch")
    actual = sha256(body).hexdigest()
    if contract.source_binding == "exact_raw":
        _require(actual == contract.source_sha256, "public_search_source_mismatch")
    else:
        # This argument must come from the Host's independent current-source
        # receipt, not from a caller's public search arguments or a copied
        # signed reference digest.
        _require(type(observed_source_sha256) is str, "public_search_live_receipt_required")
    if observed_source_sha256 is not None:
        _require(type(observed_source_sha256) is str and actual == observed_source_sha256,
                 "public_search_current_receipt_mismatch")
    soup = BeautifulSoup(body, "html.parser")
    # A document base can change native form resolution or script navigation.
    _require(not soup.find("base", href=True), "public_search_base_override")
    form = _one(soup, contract.form_selector, ("form",))
    _require(_public_control(form), "nonpublic_search_form")
    if contract.proof_kind == "form_get":
        _require(str(form.get("method", "get")).lower() == "get"
                 and _form_action(source_url, form) == contract.action_url, "public_search_get_form_mismatch")
    else:
        script = _one(soup, contract.script_selector, ("script",))
        _require(not script.get("src") and script.string is not None, "public_search_inline_script_required")
        # Digest over exact inline text as decoded by the HTML parser (UTF-8
        # re-encoded). The raw body has already been independently bound.
        script_text = str(script.string)
        _require(sha256(script_text.encode("utf-8")).hexdigest() == contract.script_sha256
                 and all(literal in script_text for literal in contract.script_literals),
                 "public_search_reviewed_script_mismatch")
    seen = set()
    controls = []
    for field in contract.fields:
        node = _one(form, field.control_selector, ("input", "textarea", "select"))
        _require(id(node) not in seen and _public_control(node) and not node.has_attr("form")
                 and not node.has_attr("readonly") and node.find_parent("form") is form,
                 "nonpublic_search_control")
        seen.add(id(node))
        raw_name = node.get("name")
        _require(raw_name is None or _safe_name(str(raw_name)), "credential_named_search_control")
        if contract.proof_kind == "form_get":
            _require(raw_name == field.name, "public_search_form_name_mismatch")
        # Required DOM controls cannot be downgraded by a signed projection.
        _require(not node.has_attr("required") or field.required, "public_search_required_mismatch")
        if field.kind in ("text", "date"):
            _require(node.name == "textarea" or (node.name == "input" and str(node.get("type", "text")).lower() in
                     tuple(["text", "search"] + (["date"] if field.kind == "date" else []))), "nonpublic_search_text_control")
            limit = node.get("maxlength")
            if limit is not None:
                maximum = len(field.date_format) if field.kind == "date" else field.max_length
                _require(str(limit).isdigit() and maximum <= int(limit), "public_search_length_mismatch")
            # Never copy a pre-filled form value, especially stateful data.
        else:
            _require(node.name == "select" and not node.has_attr("multiple"), "nonpublic_search_select_control")
            options = {str(option.get("value", option.get_text())) for option in node.find_all("option")
                       if _public_control(option)}
            _require(set(field.values) <= options, "public_search_select_mismatch")
        controls.append(_control_shape(node, field))
    # Bind only the reviewed form and selected controls, not surrounding
    # markup, timestamps, hidden state fields or pre-filled control values.
    shape = {"form": {"selector": contract.form_selector, "tag": form.name,
                      "attrs": _shape_attrs(form, _FORM_SHAPE_ATTRS)},
             "controls": sorted(controls, key=lambda item: item["field"])}
    proof_digest = sha256(json.dumps(shape, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
                          .encode("ascii")).hexdigest()
    if contract.source_binding == "reviewed_live_shape":
        _require(proof_digest == contract.form_shape_sha256, "public_search_live_shape_mismatch")
    return contract, proof_digest


def verify_public_search_contract(body: bytes, source_url: str, contract, *,
                                  observed_source_sha256=None) -> PublicSearchContract:
    """Recompute raw/DOM/script proof, with no source traversal or I/O.

    For reviewed_live_shape, observed_source_sha256 is mandatory and must
    come from an independently verified fresh Host receipt.
    """
    verified, _ = _checked_proof(body, source_url, contract, observed_source_sha256=observed_source_sha256)
    return verified


def reviewed_public_search_shape_sha256(reference_body: bytes, source_url: str, exact_contract) -> str:
    """Compute the digest for owner review from an exact raw reviewed script sample.

    This is a review-time projection, not a runtime authority grant.
    """
    contract = _validated(exact_contract)
    _require(contract.source_binding == "exact_raw" and contract.proof_kind == "reviewed_get_script",
             "public_search_exact_review_reference_required")
    _, digest = _checked_proof(reference_body, source_url, contract)
    return digest


def _pairs(arguments):
    if isinstance(arguments, Mapping):
        return list(arguments.items())
    _require(isinstance(arguments, Sequence) and not isinstance(arguments, (bytes, str)), "invalid_public_search_arguments")
    pairs = list(arguments)
    _require(all(isinstance(pair, (list, tuple)) and len(pair) == 2 for pair in pairs), "invalid_public_search_arguments")
    return pairs


def _build_verified_url(contract, arguments):
    supplied = {}
    fields = {field.name: field for field in contract.fields}
    for name, value in _pairs(arguments):
        _require(type(name) is str and name in fields and name not in supplied, "unknown_or_duplicate_public_search_argument")
        field = fields[name]
        _require(type(value) is str, "invalid_public_search_argument")
        if field.kind == "text":
            _require(_is_text_value(value) and len(value) <= field.max_length, "invalid_public_search_text")
        elif field.kind == "date":
            separator = "/" if field.date_format == "YYYY/MM/DD" else "-"
            # Both Persian and Arabic decimal digits are allowed. This checks
            # only argument shape, not legal/calendar date interpretation.
            match = re.fullmatch(r"([0-9\u06f0-\u06f9\u0660-\u0669]{4})" + separator + r"([0-9\u06f0-\u06f9\u0660-\u0669]{2})" + separator + r"([0-9\u06f0-\u06f9\u0660-\u0669]{2})", value)
            _require(match is not None and int(match.group(1)) > 0 and 1 <= int(match.group(2)) <= 12
                     and 1 <= int(match.group(3)) <= 31, "invalid_public_search_date")
        else:
            _require(value in field.values, "invalid_public_search_selection")
        supplied[name] = value
    _require(bool(supplied) and all(not f.required or f.name in supplied for f in contract.fields),
             "required_public_search_argument_missing")
    # Stable order based on the signed field order. Values cannot supply URI
    # syntax; percent encoding is introduced only by the actual URL encoder.
    query = urlencode([(f.name, supplied[f.name]) for f in contract.fields if f.name in supplied],
                      encoding="utf-8", errors="strict")
    _require(len(query.encode("ascii")) <= contract.query_bytes, "public_search_query_budget")
    return contract.action_url + "?" + query


def project_public_search_url(body: bytes, source_url: str, contract, arguments, *, observed_source_sha256=None) -> str:
    """Return a canonical GET destination only after checking raw proof."""
    return _build_verified_url(verify_public_search_contract(body, source_url, contract,
                               observed_source_sha256=observed_source_sha256), arguments)


def verify_public_search_destination(body: bytes, source_url: str, contract, arguments, candidate: str,
                                     *, redirects=(), observed_source_sha256=None) -> str:
    """Independent Host-side comparison. A redirect is not this contract's GET."""
    _require(not redirects, "public_search_redirect_not_authorized")
    expected = project_public_search_url(body, source_url, contract, arguments,
                                        observed_source_sha256=observed_source_sha256)
    _require(type(candidate) is str and candidate == expected, "public_search_destination_mismatch")
    return expected
