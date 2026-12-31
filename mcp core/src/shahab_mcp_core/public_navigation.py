"""Ephemeral, same-context navigation of independently reviewed public links.

No browser, network, cookie, challenge, or signing implementation lives here.
The Host must verify the signed rule, anonymous/public browser state, actual
visible anchor observation, current document identity, and public-IP pin before
calling. It must enforce that pin, the exact approved URL and the same browser
context at dispatch (including redirect checks). This helper is not authority
to make a request, expose a session, or resume an access-control challenge.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import math
import re
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import parse_qsl, urlsplit


class PublicNavigationError(ValueError):
    """Stable, data-free error code. Never include an observed URL or value."""


def _deny(code: str) -> None:
    raise PublicNavigationError(code) from None


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*\Z")
_PATH = re.compile(r"/[A-Za-z0-9._~/!$&'()*+,;=:@-]*\Z")
_HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\Z")
_TLD = re.compile(r"(?:[a-z]{2,}|xn--[a-z0-9-]+)\Z")
_BAD_SUFFIXES = frozenset({
    "localhost", "local", "localdomain", "internal", "lan", "home",
    "onion", "invalid", "test", "example",
})
_BAD_PERCENT = re.compile(r"%(?![0-9a-fA-F]{2})")
_ENCODED_CONTROL = re.compile(r"%(?:0[0-9a-f]|1[0-9a-f]|7f)", re.I)


def _sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def _identifier(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_path(path: str) -> bool:
    # Require an exact browser-normalized path, never normalize/rewrite one.
    # Percent-encoded paths, dot-segments and ambiguous slash forms are denied.
    return (isinstance(path, str) and _PATH.fullmatch(path) is not None
            and "//" not in path and not set(path.split("/")) & {".", ".."})


def _valid_origin(origin: str) -> bool:
    # Canonical HTTPS default port, ordinary public DNS hostname only. The
    # actual IP pin must separately be checked before dispatch.
    if not isinstance(origin, str) or not origin.startswith("https://"):
        return False
    host = origin[len("https://"):]
    labels = host.split(".")
    return (len(labels) >= 2 and all(_HOST_LABEL.fullmatch(x) for x in labels)
            and _TLD.fullmatch(labels[-1]) is not None
            and labels[-1] not in _BAD_SUFFIXES)


def _finite_timestamp(value: object) -> bool:
    try:
        return type(value) in (float, int) and math.isfinite(value)
    except OverflowError:
        return False


def _public_pin(value: object) -> bool:
    if not isinstance(value, str) or "%" in value:
        return False
    try:
        ip = ipaddress.ip_address(value)
        return (ip.is_global and not any((
            ip.is_multicast, ip.is_reserved, ip.is_private, ip.is_loopback,
            ip.is_link_local, ip.is_unspecified, getattr(ip, "is_site_local", False),
            getattr(ip, "ipv4_mapped", None) is not None,
        )))
    except ValueError:
        return False


@dataclass(frozen=True, slots=True)
class PublicNavigationRule:
    """One exact read-only navigation path and reviewed query field names.

    Values are never issued by this policy. They come exclusively from the
    actual rendered anchor href, consumed unchanged within the same context.
    """

    path: str
    allowed_query_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not _valid_path(self.path):
            _deny("invalid_public_navigation_path")
        names = self.allowed_query_names
        if (not isinstance(names, tuple)
                or any(not isinstance(name, str) or _NAME.fullmatch(name) is None for name in names)
                or len(set(names)) != len(names)):
            _deny("invalid_public_navigation_query_names")


@dataclass(frozen=True, slots=True)
class PublicNavigationScope:
    """One Host-verified signed public, same-origin navigation grant.

    authority_sha256 identifies the exact already-verified signed policy; this
    helper neither signs it nor treats a caller's hash as signature proof.
    UTC Unix timestamps are signed grant expiry/activation times.
    """

    authority_sha256: str
    origin: str
    rules: tuple[PublicNavigationRule, ...]
    approved_at: float
    expires_at: float

    def __post_init__(self) -> None:
        if not _sha256(self.authority_sha256) or not _valid_origin(self.origin):
            _deny("invalid_public_navigation_scope")
        if (not isinstance(self.rules, tuple) or not self.rules
                or any(type(rule) is not PublicNavigationRule for rule in self.rules)
                or len({rule.path for rule in self.rules}) != len(self.rules)):
            _deny("invalid_public_navigation_rules")
        if (not _finite_timestamp(self.approved_at) or not _finite_timestamp(self.expires_at)
                or self.approved_at >= self.expires_at):
            _deny("invalid_public_navigation_lifetime")

    def _check_url(self, url: str) -> None:
        # The Host supplies the real, absolute, browser-resolved href. Do not
        # urljoin, normalize, decode/re-encode, manufacture, or strip query data.
        if (not isinstance(url, str) or not url.startswith(self.origin + "/")
                or any(ord(c) < 33 or ord(c) > 126 for c in url)
                or "\\" in url or "#" in url or _BAD_PERCENT.search(url)
                or _ENCODED_CONTROL.search(url)):
            _deny("public_navigation_url_outside_scope")
        try:
            parsed = urlsplit(url)
            if parsed.scheme + "://" + parsed.netloc != self.origin or not _valid_path(parsed.path):
                _deny("public_navigation_url_outside_scope")
        except ValueError:
            _deny("public_navigation_url_outside_scope")
        rule = next((r for r in self.rules if r.path == parsed.path), None)
        if rule is None:
            _deny("public_navigation_url_outside_scope")
        # Reject duplicate/undeclared query keys and ambiguous raw separators.
        # Empty values are permitted, but no malformed query fields.
        try:
            if ";" in parsed.query or (not parsed.query and "?" in url):
                _deny("public_navigation_query_outside_scope")
            pairs = parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=True,
                              encoding="utf-8", errors="strict")
            names = tuple(name for name, _ in pairs)
        except (ValueError, UnicodeError):
            _deny("public_navigation_query_outside_scope")
        if len(set(names)) != len(names) or not set(names) <= set(rule.allowed_query_names):
            _deny("public_navigation_query_outside_scope")


@dataclass(frozen=True, slots=True)
class PublicLinkHandle:
    """The ONLY values safe to return to an agent. No destination/session URL."""

    handle_id: str
    source_sha256: str
    occurrence_sha256: str
    network_authority: bool = field(default=False, init=False)


class InternalNavigationTarget:
    """Host-only transient dispatch input. NEVER return as a tool result.

    No dataclass, dict, custom JSON, or pickle export. Its repr is opaque.
    The exact URL must be passed to the *same* ordinary browser only and never
    copied into a model argument, evidence, telemetry, or persistent registry.
    """

    __slots__ = ("_exact_url", "_context_id", "_pinned_public_ip")

    def __init__(self, exact_url: str, context_id: str, pinned_public_ip: str):
        object.__setattr__(self, "_exact_url", exact_url)
        object.__setattr__(self, "_context_id", context_id)
        object.__setattr__(self, "_pinned_public_ip", pinned_public_ip)

    def __setattr__(self, name, value):
        raise AttributeError("public_navigation_target_immutable")

    @property
    def url(self) -> str:
        """Host-only exact URL: no mutation or regeneration is permitted."""
        return self._exact_url

    @property
    def context_id(self) -> str:
        return self._context_id

    @property
    def pinned_public_ip(self) -> str:
        return self._pinned_public_ip

    def __repr__(self) -> str:
        return "<InternalNavigationTarget redacted>"

    def __reduce_ex__(self, protocol: int):
        raise TypeError("public_navigation_target_not_serializable")


@dataclass(frozen=True, slots=True, repr=False)
class _LinkRecord:
    context_id: str
    document_id: str
    source_url: str
    source_sha256: str
    href: str
    pin: str

    def __repr__(self) -> str:
        return "<PublicNavigationRecord redacted>"


class PublicNavigationRegistry:
    """One process-local registry bound to one verified grant and one context.

    No on-disk registry, cache, browser storage, exported cookies, or reusable
    session tokens. The Host owns this instance. Consume burns the handle on
    every attempt and compares source and context before returning the exact
    transient target. Closing/revoking the grant destroys outstanding handles.
    """

    __slots__ = ("_scope", "_clock", "_lock", "_records", "_seen",
                 "_context", "_context_closed", "_closed", "_mac_key",
                 "_active_document", "_retired_documents")

    def __init__(self, scope: PublicNavigationScope, *, clock: Callable[[], float] = time.time):
        if type(scope) is not PublicNavigationScope or not callable(clock):
            _deny("invalid_public_navigation_registry")
        self._scope = scope
        self._clock = clock
        self._lock = threading.RLock()
        self._records: dict[str, _LinkRecord] = {}
        self._seen: set[str] = set()
        self._context: str | None = None
        self._context_closed = False
        self._closed = False
        self._mac_key = secrets.token_bytes(32)
        self._active_document: tuple[str, str, str] | None = None
        self._retired_documents: set[str] = set()

    def __repr__(self) -> str:
        return "<PublicNavigationRegistry ephemeral>"

    def __reduce_ex__(self, protocol: int):
        raise TypeError("public_navigation_registry_not_serializable")

    def _require_active(self) -> None:
        if self._closed or self._context_closed:
            _deny("public_navigation_registry_closed")
        now = self._clock()
        if (not _finite_timestamp(now) or now < self._scope.approved_at
                or now >= self._scope.expires_at):
            self.close()
            _deny("public_navigation_scope_inactive")

    @staticmethod
    def _require_public(access_state: str, pinned_public_ip: str) -> None:
        # An authentication, access-control, challenge, CAPTCHA, denial, or
        # unknown browser state is never advanced by this capability.
        if access_state != "public":
            _deny("public_navigation_access_blocked")
        if not _public_pin(pinned_public_ip):
            _deny("public_navigation_destination_not_public")

    def _require_context(self, context_id: str, document_id: str, source_url: str,
                         source_sha256: str) -> None:
        if not _identifier(context_id) or not _identifier(document_id) or not _sha256(source_sha256):
            _deny("invalid_public_navigation_observation")
        self._scope._check_url(source_url)
        if self._context is not None and context_id != self._context:
            _deny("public_navigation_context_mismatch")

    def _mac(self, *parts: str) -> str:
        # Keyed commitment avoids exposing a brute-forceable hash of an
        # ephemeral/private query token. The key never leaves this object.
        value = json.dumps(parts, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        return hmac.new(self._mac_key, value, hashlib.sha256).hexdigest()

    def register_visible_link(
        self, *, context_id: str, document_id: str, source_url: str,
        source_sha256: str, observed_link_id: str, href: str, visible: bool,
        read_only: bool, access_state: str, pinned_public_ip: str,
        link_kind: str = "anchor",
    ) -> PublicLinkHandle:
        """Register one trusted, visible, ordinary read-only DOM anchor.

        The caller must use a normal anonymous public browser, obtain the
        resolved exact href and verify the public destination pin. Never call
        with an agent-supplied href or with hidden/interactive/protected data.
        """
        with self._lock:
            self._require_active()
            self._require_public(access_state, pinned_public_ip)
            self._require_context(context_id, document_id, source_url, source_sha256)
            if (visible is not True or read_only is not True or link_kind != "anchor"
                    or not _identifier(observed_link_id)):
                _deny("public_navigation_link_not_reviewed_visible_anchor")
            self._scope._check_url(href)
            if href == source_url:
                _deny("public_navigation_same_document")
            # A browser context has one current document. Once an ordinary
            # navigation is authorized from a document, none of its old handles
            # can race the new navigation, even if dispatch outcome is unknown.
            doc_key = self._mac("document", context_id, document_id)
            doc = (doc_key, source_url, source_sha256)
            if doc_key in self._retired_documents:
                _deny("public_navigation_document_retired")
            if self._active_document is not None and self._active_document[0] == doc_key:
                if self._active_document != doc:
                    _deny("public_navigation_observation_mismatch")
            occurrence = self._mac("occurrence", self._scope.authority_sha256, context_id,
                                   document_id, source_sha256, observed_link_id, source_url, href)
            destination = self._mac("destination", context_id, document_id, source_url, href)
            node = self._mac("node", context_id, document_id, observed_link_id)
            if occurrence in self._seen or destination in self._seen or node in self._seen:
                _deny("public_navigation_observation_replay")
            if self._active_document is not None and self._active_document[0] != doc_key:
                self._retired_documents.add(self._active_document[0])
                self._records.clear()
            self._active_document = doc
            token = secrets.token_urlsafe(32)
            while token in self._records:
                token = secrets.token_urlsafe(32)
            self._records[token] = _LinkRecord(context_id, document_id, source_url,
                                                source_sha256, href, pinned_public_ip)
            self._seen.update((occurrence, destination, node))
            self._context = context_id
            return PublicLinkHandle(token, source_sha256, occurrence)

    def consume_for_navigation(
        self, *, handle_id: str, context_id: str, document_id: str, source_url: str,
        source_sha256: str, access_state: str, pinned_public_ip: str,
    ) -> InternalNavigationTarget:
        """Burn a handle and mint one transient Host-only exact dispatch input.

        The trusted adapter MUST still enforce current public pin, same context,
        any redirect grant, and public-only browser state. This method cannot
        verify network or DOM state itself; it must never become an agent API.
        """
        with self._lock:
            self._require_active()
            if not isinstance(handle_id, str):
                _deny("public_navigation_handle_unknown_or_consumed")
            record = self._records.pop(handle_id, None)
            if record is None:
                _deny("public_navigation_handle_unknown_or_consumed")
            self._require_public(access_state, pinned_public_ip)
            self._require_context(context_id, document_id, source_url, source_sha256)
            if (record.context_id != context_id or record.document_id != document_id
                    or record.source_url != source_url or record.source_sha256 != source_sha256):
                _deny("public_navigation_observation_mismatch")
            if record.pin != pinned_public_ip:
                _deny("public_navigation_pin_changed")
            self._scope._check_url(record.href)
            doc = (self._mac("document", context_id, document_id), source_url, source_sha256)
            if self._active_document != doc:
                _deny("public_navigation_observation_mismatch")
            self._retired_documents.add(doc[0])
            self._active_document = None
            self._records.clear()
            return InternalNavigationTarget(record.href, context_id, pinned_public_ip)

    def invalidate_context(self, context_id: str) -> None:
        """Called by Host when the context closes or stops being public."""
        with self._lock:
            if self._context is None or self._context == context_id:
                self._context_closed = True
                self._records.clear()
                self._seen.clear()
                self._active_document = None
                self._retired_documents.clear()
                self._mac_key = b""

    def close(self) -> None:
        """Expire/revoke the grant; all pending observations become unusable."""
        with self._lock:
            self._closed = True
            self._records.clear()
            self._seen.clear()
            self._context = None
            self._active_document = None
            self._retired_documents.clear()
            self._mac_key = b""
