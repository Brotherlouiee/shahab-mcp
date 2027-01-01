"""Trusted ordinary-browser provider interface, not a browser backend.

Host must supply a verified ordinary anonymous provider. It must independently
revalidate actual visible DOM anchors, enforce public destination IP pins and
admit initial/redirect destinations BEFORE dispatch. No HTTP client, direct URL
navigation by agents, cookie access, challenge solving, stealth or fallback.

All Browser* observations and receipts are private provider/Host objects,
never model output, logs or persistence. Only PublicNavigationResult is safe
to return. Fixture receipt verification is not live MCP acceptance.
"""
from __future__ import annotations

import math
import re
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol
from urllib.parse import parse_qsl, unquote_plus, urlsplit

from .public_navigation import (
    InternalNavigationTarget, PublicLinkHandle, PublicNavigationError,
    PublicNavigationRegistry, PublicNavigationScope, _identifier, _public_pin, _sha256,
)

_REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})
_PROVIDER_ERRORS = frozenset({
    "ordinary_browser_provider_unavailable", "ordinary_browser_network_failure",
    "ordinary_browser_access_blocked", "ordinary_browser_observation_changed",
    "ordinary_browser_receipt_invalid", "ordinary_browser_scope_denied",
})
_URL_TEXT = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>\"']+")
_PRIVATE_HEADER = re.compile(r"(?im)\b(?:set-cookie|cookie|authorization)\s*:[^\r\n]*")
_PRIVATE_FIELD = re.compile(
    r"(?i)\b(?:session(?:_?id|_?checksum)?|sid|cs|checksum|csrf(?:_?token)?|"
    r"access_?token|auth_?token|api_?key|password)\s*[:=]\s*[^\s&,;]+"
)


class OrdinaryBrowserProviderError(PublicNavigationError):
    """Only data-free standardized failure codes; no arbitrary error details."""

    def __init__(self, code: str):
        super().__init__(code if isinstance(code, str) and code in _PROVIDER_ERRORS
                         else "ordinary_browser_network_failure")


def _deny(code: str) -> None:
    raise OrdinaryBrowserProviderError(code) from None


class _Private:
    __slots__ = ()

    def __repr__(self) -> str:
        return "<ordinary-browser internal redacted>"

    def __reduce_ex__(self, protocol: int):
        raise TypeError("ordinary_browser_internal_not_serializable")


@dataclass(frozen=True, slots=True, repr=False)
class BrowserLinkObservation(_Private):
    context_id: str
    document_id: str
    source_url: str
    source_sha256: str
    occurrence_id: str  # provider-local visible DOM locator identity
    href: str  # exact resolved browser href; never an agent argument
    label: str
    pinned_public_ip: str
    visible: bool
    read_only: bool
    access_state: str
    ordinary_anonymous: bool
    link_kind: str = "anchor"


@dataclass(frozen=True, slots=True, repr=False)
class BrowserDocumentSnapshot(_Private):
    context_id: str
    document_id: str  # new identity for every new document/projection
    source_url: str
    source_sha256: str
    pinned_public_ip: str
    access_state: str  # public only; challenge/denied/auth/unknown block
    ordinary_anonymous: bool
    public_text: str  # actual visible text only; no raw HTML or metadata
    links: tuple[BrowserLinkObservation, ...]


@dataclass(frozen=True, slots=True, repr=False)
class BrowserNavigationHop(_Private):
    url: str
    pinned_public_ip: str  # actual independently verified destination peer
    http_status: int
    tls_verified: bool


@dataclass(frozen=True, slots=True, repr=False)
class BrowserNavigationReceipt(_Private):
    nonce: str  # adapter request nonce
    provider_receipt_id: str  # actual private provider-owned evidence
    context_id: str
    source_document_id: str
    source_sha256: str
    occurrence_id: str
    hops: tuple[BrowserNavigationHop, ...]
    final_document_sha256: str
    final_document: BrowserDocumentSnapshot


class BrowserClickAuthorization(_Private):
    """Transient, provider-only gate for one ordinary click; no URL commands.

    Before initial dispatch provider MUST revalidate DOM anchor and call
    authorize_initial; before each redirect call authorize_redirect. If the
    runtime cannot enforce these checks before network I/O, it is unavailable.
    """
    __slots__ = ("_scope", "_clock", "_target", "_observation", "_nonce",
                 "_admitted", "_redirect_codes", "_closed", "_violated", "_lock")

    def __init__(self, scope: PublicNavigationScope, clock: Callable[[], float],
                 target: InternalNavigationTarget, observation: BrowserLinkObservation):
        self._scope, self._clock = scope, clock
        self._target, self._observation = target, observation
        self._nonce = secrets.token_urlsafe(32)
        self._admitted: list[tuple[str, str]] = []
        self._redirect_codes: list[int] = []
        self._closed = self._violated = False
        self._lock = threading.RLock()

    @property
    def nonce(self) -> str:
        return self._nonce

    @property
    def context_id(self) -> str:
        return self._target.context_id

    @property
    def document_id(self) -> str:
        return self._observation.document_id

    @property
    def source_sha256(self) -> str:
        return self._observation.source_sha256

    @property
    def occurrence_id(self) -> str:
        return self._observation.occurrence_id

    @property
    def exact_href(self) -> str:
        """For provider comparison only; navigate by visible locator."""
        return self._target.url

    @property
    def pinned_public_ip(self) -> str:
        return self._target.pinned_public_ip

    def _admit(self, url: str, pinned_public_ip: str) -> None:
        now = self._clock()
        if (self._closed or self._violated or type(now) not in (float, int)
                or not math.isfinite(now)
                or not self._scope.approved_at <= now < self._scope.expires_at
                or not _public_pin(pinned_public_ip)):
            _deny("ordinary_browser_scope_denied")
        self._scope._check_url(url)
        if any(existing == url for existing, _ in self._admitted):
            _deny("ordinary_browser_scope_denied")
        self._admitted.append((url, pinned_public_ip))

    def authorize_initial(self, *, url: str, pinned_public_ip: str,
                          observation: BrowserLinkObservation) -> None:
        with self._lock:
            try:
                if (self._admitted or url != self._target.url
                        or pinned_public_ip != self._target.pinned_public_ip
                        or type(observation) is not BrowserLinkObservation
                        or observation != self._observation
                        or observation.visible is not True or observation.read_only is not True
                        or observation.ordinary_anonymous is not True or observation.access_state != "public"
                        or observation.link_kind != "anchor"):
                    _deny("ordinary_browser_scope_denied")
                self._admit(url, pinned_public_ip)
            except Exception:
                self._violated = True
                _deny("ordinary_browser_scope_denied")

    def authorize_redirect(self, *, from_url: str, to_url: str, status: int,
                           pinned_public_ip: str) -> None:
        with self._lock:
            try:
                if (not self._admitted or self._admitted[-1][0] != from_url
                        or type(status) is not int or status not in _REDIRECT_CODES):
                    _deny("ordinary_browser_scope_denied")
                self._admit(to_url, pinned_public_ip)
                self._redirect_codes.append(status)
            except Exception:
                self._violated = True
                _deny("ordinary_browser_scope_denied")

    def host_admitted_exact_destination(self, url: str, public_ip: str) -> bool:
        """Private trusted Host comparison; no new authority or URL exposure."""
        with self._lock:
            now = self._clock()
            return (not self._closed and not self._violated and bool(self._admitted)
                    and self._scope.approved_at <= now < self._scope.expires_at
                    and self._admitted[-1] == (url, public_ip))

    def _matches_receipt(self, hops: tuple[BrowserNavigationHop, ...]) -> bool:
        with self._lock:
            return (not self._violated and bool(self._admitted)
                    and len(self._admitted) == len(hops)
                    and self._admitted == [(hop.url, hop.pinned_public_ip) for hop in hops]
                    and self._redirect_codes == [hop.http_status for hop in hops[:-1]])

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._admitted.clear()
            self._redirect_codes.clear()


class OrdinaryBrowserProvider(Protocol):
    """Trusted Host integration; deliberately no built-in provider.

    Must enforce anonymous public state. Never continue a challenge, protected
    session or access denial through this interface.
    """

    def observe_public_document(self, context_id: str) -> BrowserDocumentSnapshot:
        """Read current live visible document; do not issue a new request."""
        ...

    def revalidate_visible_link(self, *, context_id: str, document_id: str,
                                source_sha256: str, occurrence_id: str) -> BrowserLinkObservation:
        """Reobserve exact anchor, DOM witness, and actual public destination pin."""
        ...

    def click_exact_visible_link(self, authorization: BrowserClickAuthorization) -> BrowserNavigationReceipt:
        """Revalidate again and ordinary click by locator (not URL navigation).

        Enforce pre-dispatch initial/redirect admissions and actual pin/TLS,
        return actual receipt and fresh visible public final document.
        """
        ...

    def verify_navigation_receipt(self, receipt: BrowserNavigationReceipt,
                                  authorization: BrowserClickAuthorization) -> bool:
        """Verify independent provider-owned actual evidence; no new request."""
        ...


@dataclass(frozen=True, slots=True)
class PublicNavigationLink:
    label: str
    handle: PublicLinkHandle


@dataclass(frozen=True, slots=True)
class PublicNavigationResult:
    """Safe projection. No network-authority or mission acceptance grant."""
    status: str
    code: str | None = None
    source_sha256: str | None = None
    public_text: str = ""
    links: tuple[PublicNavigationLink, ...] = ()
    text_redacted: bool = False
    provider_available: bool = False
    navigation_attempted: bool = False
    browser_receipt_verified: bool = False
    network_authority: bool = field(default=False, init=False)
    live_acceptance: bool = field(default=False, init=False)


def _safe_text(value: str, urls: tuple[str, ...]) -> tuple[str, bool]:
    """Withhold URLs and observed query values, even innocent identifiers.

    Redaction makes the projection partial, never exact-content acceptance.
    Provider is separately responsible for visible public-only DOM text.
    """
    if not isinstance(value, str):
        _deny("ordinary_browser_observation_changed")
    original = value
    tokens = set()
    for url in sorted(set(urls), key=len, reverse=True):
        if not isinstance(url, str) or not url:
            continue
        value = value.replace(url, "[link]")
        try:
            query = urlsplit(url).query
            tokens.update(v for _, v in parse_qsl(query, keep_blank_values=True) if v)
            for item in query.split("&"):
                _, sep, raw = item.partition("=")
                if sep and raw:
                    tokens.update((raw, unquote_plus(raw)))
        except (ValueError, UnicodeError):
            pass
    value = _URL_TEXT.sub("[link]", value)
    value = _PRIVATE_HEADER.sub("[redacted]", value)
    value = _PRIVATE_FIELD.sub("[redacted]", value)
    # No observed query value is exported, even if it is short or appears
    # inside another string. This conservatively marks the projection partial.
    if tokens:
        pattern = "|".join(re.escape(token) for token in sorted(tokens, key=len, reverse=True) if token)
        if pattern:
            value = re.sub(pattern, "[redacted]", value)
    return value, value != original


class PublicNavigationAdapter:
    """One Host-verified scope, provider and ordinary anonymous browser context."""

    def __init__(self, scope: PublicNavigationScope, context_id: str,
                 provider: OrdinaryBrowserProvider | None, *,
                 clock: Callable[[], float] = time.time):
        if type(scope) is not PublicNavigationScope or not _identifier(context_id) or not callable(clock):
            _deny("ordinary_browser_scope_denied")
        self._scope, self._provider = scope, provider
        self._context_id, self._clock = context_id, clock
        self._registry = PublicNavigationRegistry(scope, clock=clock)
        self._lock = threading.RLock()
        self._current: BrowserDocumentSnapshot | None = None
        self._pending: dict[str, BrowserLinkObservation] = {}
        self._projection: PublicNavigationResult | None = None
        self._redaction_urls: set[str] = set()  # private context lifetime only
        self._closed = False

    def __repr__(self) -> str:
        return "<PublicNavigationAdapter ephemeral>"

    def __reduce_ex__(self, protocol: int):
        raise TypeError("ordinary_browser_adapter_not_serializable")

    @property
    def available(self) -> bool:
        return self._provider is not None and not self._closed

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._registry.close()
            self._pending.clear()
            self._redaction_urls.clear()
            self._current = self._projection = None

    def _failure(self, code: str, *, attempted: bool = False, close: bool = True) -> PublicNavigationResult:
        available = self._provider is not None
        if type(code) is not str or code not in _PROVIDER_ERRORS | {"public_navigation_handle_unknown_or_consumed"}:
            code = "ordinary_browser_network_failure"
        if close:
            self.close()
        return PublicNavigationResult(
            status="error" if code == "ordinary_browser_network_failure" else "blocked",
            code=code, provider_available=available, navigation_attempted=attempted)

    def _require_active(self) -> None:
        now = self._clock()
        try:
            if (type(now) not in (float, int) or not math.isfinite(now)
                    or not self._scope.approved_at <= now < self._scope.expires_at):
                _deny("ordinary_browser_scope_denied")
        except (ValueError, TypeError, OverflowError):
            _deny("ordinary_browser_scope_denied")

    def _validate_snapshot(self, snapshot: BrowserDocumentSnapshot) -> None:
        self._require_active()
        if (type(snapshot) is not BrowserDocumentSnapshot
                or snapshot.context_id != self._context_id
                or not _identifier(snapshot.document_id) or not _sha256(snapshot.source_sha256)
                or not _public_pin(snapshot.pinned_public_ip)
                or not isinstance(snapshot.links, tuple) or not isinstance(snapshot.public_text, str)):
            _deny("ordinary_browser_observation_changed")
        if snapshot.access_state != "public" or snapshot.ordinary_anonymous is not True:
            _deny("ordinary_browser_access_blocked")
        self._scope._check_url(snapshot.source_url)
        occurrences = set()
        for link in snapshot.links:
            if (type(link) is not BrowserLinkObservation
                    or link.context_id != snapshot.context_id or link.document_id != snapshot.document_id
                    or link.source_url != snapshot.source_url or link.source_sha256 != snapshot.source_sha256
                    or not _identifier(link.occurrence_id) or not isinstance(link.label, str)
                    or not isinstance(link.href, str) or link.occurrence_id in occurrences):
                _deny("ordinary_browser_observation_changed")
            occurrences.add(link.occurrence_id)

    def _project(self, snapshot: BrowserDocumentSnapshot, *,
                 attempted: bool = False, verified: bool = False) -> PublicNavigationResult:
        self._validate_snapshot(snapshot)
        self._redaction_urls.update((snapshot.source_url, *(link.href for link in snapshot.links)))
        urls = tuple(self._redaction_urls)
        text, redacted = _safe_text(snapshot.public_text, urls)
        pending, projected, seen_hrefs = {}, [], set()
        for link in snapshot.links:
            if (link.visible is not True or link.read_only is not True or link.link_kind != "anchor"
                    or link.access_state != "public" or link.ordinary_anonymous is not True
                    or not _public_pin(link.pinned_public_ip)):
                continue
            try:
                self._scope._check_url(link.href)
            except PublicNavigationError:
                continue
            if link.href == snapshot.source_url or link.href in seen_hrefs:
                continue
            seen_hrefs.add(link.href)
            handle = self._registry.register_visible_link(
                context_id=link.context_id, document_id=link.document_id,
                source_url=link.source_url, source_sha256=link.source_sha256,
                observed_link_id=link.occurrence_id, href=link.href, visible=link.visible,
                read_only=link.read_only, access_state=link.access_state,
                pinned_public_ip=link.pinned_public_ip, link_kind=link.link_kind,
            )
            label, label_redacted = _safe_text(link.label, urls)
            redacted |= label_redacted
            pending[handle.handle_id] = link
            projected.append(PublicNavigationLink(label, handle))
        result = PublicNavigationResult(
            status="partial" if redacted or not (text.strip() or projected) else "ok",
            source_sha256=snapshot.source_sha256, public_text=text, links=tuple(projected),
            text_redacted=redacted, provider_available=True, navigation_attempted=attempted,
            browser_receipt_verified=verified,
        )
        self._current, self._pending, self._projection = snapshot, pending, result
        return result

    def _validate_receipt(self, receipt: BrowserNavigationReceipt,
                          auth: BrowserClickAuthorization) -> BrowserDocumentSnapshot:
        if (type(receipt) is not BrowserNavigationReceipt or not _identifier(receipt.provider_receipt_id)
                or receipt.nonce != auth.nonce or receipt.context_id != auth.context_id
                or receipt.source_document_id != auth.document_id
                or receipt.source_sha256 != auth.source_sha256 or receipt.occurrence_id != auth.occurrence_id
                or not isinstance(receipt.hops, tuple) or not receipt.hops):
            _deny("ordinary_browser_receipt_invalid")
        for i, hop in enumerate(receipt.hops):
            if (type(hop) is not BrowserNavigationHop or type(hop.http_status) is not int
                    or hop.tls_verified is not True or not _public_pin(hop.pinned_public_ip)):
                _deny("ordinary_browser_receipt_invalid")
            try:
                self._scope._check_url(hop.url)
            except PublicNavigationError:
                _deny("ordinary_browser_receipt_invalid")
            if i < len(receipt.hops) - 1:
                if hop.http_status not in _REDIRECT_CODES:
                    _deny("ordinary_browser_receipt_invalid")
            elif not 200 <= hop.http_status < 300:
                _deny("ordinary_browser_receipt_invalid")
        if not auth._matches_receipt(receipt.hops):
            _deny("ordinary_browser_receipt_invalid")
        final = receipt.final_document
        self._validate_snapshot(final)
        if (final.document_id == auth.document_id or final.source_url != receipt.hops[-1].url
                or final.pinned_public_ip != receipt.hops[-1].pinned_public_ip
                or final.source_sha256 != receipt.final_document_sha256):
            _deny("ordinary_browser_receipt_invalid")
        assert self._provider is not None
        if self._provider.verify_navigation_receipt(receipt, auth) is not True:
            _deny("ordinary_browser_receipt_invalid")
        self._redaction_urls.update(hop.url for hop in receipt.hops)
        return final

    def list_public_links(self) -> PublicNavigationResult:
        """Read current visible state and supply only opaque link handles."""
        with self._lock:
            if self._provider is None:
                return self._failure("ordinary_browser_provider_unavailable")
            if self._closed:
                return self._failure("ordinary_browser_scope_denied")
            try:
                self._require_active()
                snapshot = self._provider.observe_public_document(self._context_id)
                self._validate_snapshot(snapshot)
                if self._current is not None:
                    if snapshot != self._current or self._projection is None:
                        _deny("ordinary_browser_observation_changed")
                    # Same freshly-observed UI: no fresh grants or dispatch.
                    previous = self._projection
                    return PublicNavigationResult(
                        status=previous.status, source_sha256=previous.source_sha256,
                        public_text=previous.public_text, links=previous.links,
                        text_redacted=previous.text_redacted, provider_available=True,
                    )
                return self._project(snapshot)
            except OrdinaryBrowserProviderError as exc:
                return self._failure(exc.args[0] if exc.args else "")
            except PublicNavigationError:
                return self._failure("ordinary_browser_scope_denied")
            except Exception:
                return self._failure("ordinary_browser_network_failure")

    def follow_public_link(self, handle_id: str) -> PublicNavigationResult:
        """Burn opaque handle, revalidate exact DOM, click once, verify receipt."""
        with self._lock:
            if self._provider is None:
                return self._failure("ordinary_browser_provider_unavailable")
            if self._closed:
                return self._failure("ordinary_browser_scope_denied")
            if not isinstance(handle_id, str):
                return self._failure("public_navigation_handle_unknown_or_consumed", close=False)
            observation = self._pending.pop(handle_id, None)
            if observation is None:
                return self._failure("public_navigation_handle_unknown_or_consumed", close=False)
            authorization, attempted = None, False
            try:
                self._require_active()
                current = self._provider.revalidate_visible_link(
                    context_id=self._context_id, document_id=observation.document_id,
                    source_sha256=observation.source_sha256, occurrence_id=observation.occurrence_id,
                )
                if type(current) is not BrowserLinkObservation:
                    _deny("ordinary_browser_observation_changed")
                if current.access_state != "public" or current.ordinary_anonymous is not True:
                    _deny("ordinary_browser_access_blocked")
                if (current != observation or current.visible is not True or current.read_only is not True
                        or current.link_kind != "anchor" or not _public_pin(current.pinned_public_ip)):
                    _deny("ordinary_browser_observation_changed")
                target = self._registry.consume_for_navigation(
                    handle_id=handle_id, context_id=current.context_id, document_id=current.document_id,
                    source_url=current.source_url, source_sha256=current.source_sha256,
                    access_state=current.access_state, pinned_public_ip=current.pinned_public_ip,
                )
                self._pending.clear()
                self._projection = self._current = None
                authorization = BrowserClickAuthorization(self._scope, self._clock, target, current)
                attempted = True  # ambiguous outcomes must not be resent
                receipt = self._provider.click_exact_visible_link(authorization)
                final = self._validate_receipt(receipt, authorization)
                return self._project(final, attempted=True, verified=True)
            except OrdinaryBrowserProviderError as exc:
                return self._failure(exc.args[0] if exc.args else "", attempted=attempted)
            except PublicNavigationError:
                return self._failure("ordinary_browser_scope_denied", attempted=attempted)
            except Exception:
                return self._failure("ordinary_browser_network_failure", attempted=attempted)
            finally:
                if authorization is not None:
                    authorization.close()
