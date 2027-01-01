"""Derive a narrow, origin-only public document referral from observed DOM.

No browser impersonation, caller-supplied header, cookie, redirects, or network
operation. The signed origin pair, fresh response bytes and response header
must be verified independently by the Host prior to invoking the helper.
An origin-only Referer is provided solely for a reviewed ordinary navigation
to a visibly observed exact link. A source that requires any other mechanism
remains unsupported.
"""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag


_POLICY = "strict-origin-when-cross-origin"
_HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+", re.ASCII)
_PATH = re.compile(r"/[A-Za-z0-9._~/-]*", re.ASCII)
_NONPUBLIC = frozenset({
    "login", "logout", "signin", "signout", "authenticate", "register", "admin",
    "delete", "remove", "pay", "payment", "transfer", "submit", "confirm", "withdraw",
    "password", "passwd", "token", "access_token", "refresh_token", "session",
    "session_id", "sessionid", "signature", "secret", "apikey", "api_key", "auth",
    "otp", "csrf", "xsrf", "authorization", "callback", "redirect", "returnurl",
})


def _origin(url, domains, *, only_origin):
    # Conservative initial protocol: no query, fragment, escaped paths,
    # alternate port, userinfo or ambiguous URL spelling. Host still resolves
    # and verifies the public destination IP during the actual dispatch.
    if (type(url) is not str or not url.isascii() or not url.isprintable()
            or url != url.strip() or any(ch in url for ch in ("\\", "%", "?", "#"))):
        return None
    try:
        p = urlsplit(url)
        port = p.port
    except ValueError:
        return None
    host = p.hostname
    if (p.scheme != "https" or not host or p.netloc != host or port is not None
            or p.username or p.password or host not in domains
            or not _HOST.fullmatch(host) or not re.fullmatch(r"[a-z][a-z0-9-]*", host.split(".")[-1])
            or host.endswith((".local", ".internal", ".localhost"))):
        return None
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        return None
    origin = "https://" + host
    if only_origin:
        return origin if url == origin else None
    if (not _PATH.fullmatch(p.path) or "//" in p.path
            or any(seg in (".", "..") or ((seg.lower() in _NONPUBLIC)
                   or re.match(r"(?:token|session|csrf|secret|password|apikey|redirect)[_.-]", seg, re.I))
                   for seg in p.path.split("/"))
            or url != origin + p.path):
        return None
    return origin


def validate_public_referrer_pairs(pairs, domains):
    """Validate exact signed cross-origin pairs. Reject any malformed policy."""
    _valid_domains = set(domains)
    if type(pairs) is not list:
        raise ValueError("invalid_public_referrer_pairs")
    seen = set()
    for row in pairs:
        if type(row) is not dict or set(row) != {"source_origin", "target_origin"}:
            raise ValueError("invalid_public_referrer_pair")
        source = _origin(row["source_origin"], _valid_domains, only_origin=True)
        target = _origin(row["target_origin"], _valid_domains, only_origin=True)
        if not source or not target or source == target or (source, target) in seen:
            raise ValueError("invalid_public_referrer_pair")
        seen.add((source, target))
    return pairs


def _visibility(tag):
    """Conservative raw DOM evidence, not a claim about computed CSS layout."""
    for parent in (tag, *tag.parents):
        if not isinstance(parent, Tag):
            continue
        classes = parent.get("class", [])
        if (parent.name in ("template", "noscript", "script", "style")
                or parent.has_attr("hidden") or parent.has_attr("inert")
                or parent.has_attr("disabled") or str(parent.get("aria-hidden", "")).strip().lower() == "true"
                or str(parent.get("aria-disabled", "")).strip().lower() == "true"
                or (parent.name in ("details", "dialog") and not parent.has_attr("open"))
                or set(classes) & {"hidden", "d-none", "sr-only", "visually-hidden", "invisible"}
                or re.search(r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?:\.0*)?)\s*(?:!important)?\s*(?:;|$)",
                             str(parent.get("style", "")), re.I)):
            return False
    return True


def _link_has_content(anchor):
    for text in anchor.find_all(string=True):
        if type(text) is NavigableString and text.strip() and isinstance(text.parent, Tag) and _visibility(text.parent):
            return True
    return any(_visibility(img) and str(img.get("alt", "")).strip() for img in anchor.find_all("img"))


def _resolved_href(href, source_url):
    # Permit ordinary scheme-relative URLs as well as ordinary relative URLs;
    # do not rewrite backslashes, dot segments, credentials or escaped paths.
    if (type(href) is not str or not href.isascii() or not href.isprintable() or href != href.strip()
            or not href or any(ch in href for ch in ("\\", "%", "?", "#"))):
        return None
    try:
        p = urlsplit(href)
    except ValueError:
        return None
    if (p.scheme and (p.scheme != "https" or not p.netloc)
            or href.startswith("///") or any(part in (".", "..") for part in p.path.split("/"))):
        return None
    return urljoin(source_url, href)


def derive_public_referrer(body: bytes, source_url: str, target_url: str,
                           response_referrer_policy: str | None, pairs, domains) -> str | None:
    """Return only the observed source's public origin as a standard Referer.

    The caller supplies the independently observed source response header,
    not a policy inferred from a request or a tool argument. Exact signed
    HTTPS origin pair, explicit strict-origin-when-cross-origin policy, and a
    visible exact matching href are all mandatory. Any ambiguous or overriding
    directive is an ordinary unsupported case; no alternative/retry is derived.
    """
    domains = set(domains)
    checked = validate_public_referrer_pairs(pairs, domains)
    if type(body) is not bytes or type(response_referrer_policy) is not str:
        return None
    if response_referrer_policy.strip() != _POLICY:
        return None
    source = _origin(source_url, domains, only_origin=False)
    target = _origin(target_url, domains, only_origin=False)
    if not source or not target or source == target or not any(
            row["source_origin"] == source and row["target_origin"] == target for row in checked):
        return None
    soup = BeautifulSoup(body, "html.parser")
    if soup.find("base", href=True):
        return None
    for meta in soup.find_all("meta"):
        if (str(meta.get("name", "")).lower().strip() == "referrer"
                or str(meta.get("http-equiv", "")).lower().strip() in ("referrer", "referrer-policy", "refresh")):
            return None
    matched = False
    for link in soup.find_all("a", href=True):
        if _resolved_href(link["href"], source_url) != target_url or not _visibility(link):
            continue
        if not _link_has_content(link):
            continue
        # Different visible occurrences of the same URL must not imply
        # contradictory referrer behavior when only the target URL is bound.
        rel = link.get("rel", [])
        rel = rel.split() if isinstance(rel, str) else rel
        if ("noreferrer" in {str(x).lower() for x in rel}
                or link.has_attr("referrerpolicy") or link.has_attr("ping") or link.has_attr("attributionsrc")
                or any(key.lower().startswith("on") for key in link.attrs)):
            return None
        matched = True
    return source + "/" if matched else None
