"""Classify an access-transfer interstitial, never execute its code or cookies.

HTTP 200 is transport success, not retrieval of the requested public content.
Multiple independent structural markers are required; ordinary pages that use
cookies or describe access checking remain ordinary pages.
"""
from __future__ import annotations

import re
from bs4 import BeautifulSoup

INTERSTITIAL_WARNING = "public_access_intermediary_requires_ordinary_browser"
_MARKERS = (
    "transferring to the website", "checking your browser", "verifying your browser",
    "checking if the site connection is secure", "please wait while we verify",
    "در حال انتقال به وب سایت", "در حال انتقال به وب‌سایت", "در حال بررسی مرورگر",
)


def is_public_access_interstitial(body: bytes, source_encoding: str | None = None) -> bool:
    if not isinstance(body, bytes) or not body:
        return False
    soup = BeautifulSoup(body, "html.parser", from_encoding=source_encoding)
    # Do not mistake a regular public article/form describing a challenge for
    # a transfer page. Do not classify ordinary cookie-using applications.
    if soup.find("form") or any(a.get("href", "").strip() not in ("", "#") for a in soup.find_all("a")):
        return False
    heading = " ".join(t.get_text(" ", strip=True) for t in soup.select("title,h1,h2,h3"))
    visible = " ".join((soup.body or soup).stripped_strings)
    text = re.sub(r"\s+", " ", heading + " " + visible).casefold()
    if not any(marker.casefold() in text for marker in _MARKERS):
        return False
    # Read only the existence of control primitives, not their values. Nothing
    # from script text is exported, evaluated, copied into a request, or replayed.
    scripts = " ".join(str(script.string or "") for script in soup.find_all("script") if not script.get("src"))
    cookie = re.search(r"\bdocument\s*\.\s*cookie\b", scripts) is not None
    navigation = re.search(r"\blocation\b", scripts) is not None
    refresh = any(str(m.get("http-equiv", "")).casefold() == "refresh" for m in soup.find_all("meta"))
    return cookie and (navigation or refresh)
