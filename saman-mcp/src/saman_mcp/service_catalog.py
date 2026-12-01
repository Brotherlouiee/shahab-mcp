"""Parse structured service cards from captured official Saman public pages.

Cards are restricted to the page content's .box-list structure and explicit
.more-list/.lnk-row links. Global navigation is deliberately excluded.
"""
from __future__ import annotations

import hashlib
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from .service_parser import normalize
from .bank_profile import BANK_ID, OFFICIAL_DOMAINS, PROFILE

OFFICIAL_HOSTS = OFFICIAL_DOMAINS

FAMILY_INDEX_ROUTES = PROFILE["source_routes"]["service_families"]

KNOWN_INDEX_PATHS = {
    "/loans",
    "/sme/loans/working-capital",
    "/top-clients/loans/personal-loans",
    "/deposit",
    "/deposit/deposit-services",
    "/deposit/short-term",
    "/deposit/long-term",
    "/deposit/free-interest",
    "/guarantee",
    "/saving",
    "/insurance",
    "/e-services",
    "/e-services/pay-service",
}


def family_for_url(url: str) -> str:
    path = urlsplit(url).path.rstrip("/") or "/"
    if path.startswith("/deposit/deposit-services"):
        return "deposit_services"
    if path.startswith("/deposit"):
        return "deposits"
    if path.startswith("/sme/loans") or path.startswith("/top-clients/loans") or path.startswith("/loans"):
        return "loans"
    if path.startswith("/guarantee"):
        return "guarantees"
    if path.startswith("/saving"):
        return "savings_investments"
    if path.startswith("/insurance"):
        return "insurance"
    if path.startswith("/e-services/pay-service"):
        return "payments"
    if path.startswith("/e-services"):
        return "digital_services"
    return "other"


def _official_link(base_url: str, href: str | None) -> str | None:
    if not href:
        return None
    absolute = urljoin(base_url, href)
    parsed = urlsplit(absolute)
    if (parsed.scheme != "https" or parsed.hostname not in OFFICIAL_HOSTS
            or parsed.username or parsed.password or parsed.fragment):
        return None
    return absolute


def parse_service_index_cards(raw: bytes, *, source_url: str, observed_at: str) -> list[dict]:
    """Extract content cards, not navigation links, from an official index page."""
    parsed_source = urlsplit(source_url)
    if parsed_source.scheme != "https" or parsed_source.hostname not in OFFICIAL_HOSTS:
        raise ValueError("untrusted_service_index_source")
    soup = BeautifulSoup(raw, "html.parser")
    content_root = soup.find(id="ViewPanel") or soup.find("main") or soup.body or soup
    digest = hashlib.sha256(raw).hexdigest()
    page_title = normalize(soup.title.get_text(" ", strip=True)) if soup.title else None
    source_family = family_for_url(source_url)
    output: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for card_number, card in enumerate(content_root.select(".box-list"), start=1):
        if card.find_parent(id="imenus0") or card.find_parent(class_="search-suggestion"):
            continue
        title_node = card.select_one(".title-list, h1, h2, h3, h4, h5")
        description_node = card.select_one(".txt-list")
        title = normalize(title_node.get_text(" ", strip=True)) if title_node else ""
        description = normalize(description_node.get_text(" ", strip=True)) if description_node else ""
        anchors = card.select(".more-list a[href], a.lnk-row[href]")
        accepted_internal = False
        for anchor in anchors:
            raw_href = anchor.get("href")
            target = _official_link(source_url, raw_href)
            if not target:
                continue
            if target.rstrip("/") == source_url.rstrip("/"):
                continue
            accepted_internal = True
            key = (target, source_url)
            if key in seen:
                continue
            seen.add(key)
            path = urlsplit(target).path.rstrip("/") or "/"
            target_family = family_for_url(target)
            is_index = path in KNOWN_INDEX_PATHS
            link_title = title or normalize(anchor.get_text(" ", strip=True)) or path.rsplit("/", 1)[-1]
            output.append({
                "service_id": hashlib.sha256((BANK_ID + "\0" + target).encode("utf-8")).hexdigest()[:24],
                "title": link_title[:300],
                "service_type": "official_index" if is_index else "official_service_page",
                "family_id": target_family if target_family != "other" else source_family,
                "source_family_id": source_family,
                "source_url": target,
                "source_page_title": page_title,
                "source_index_url": source_url,
                "source_sha256": digest,
                "observed_at": observed_at,
                "description": description[:1200] or None,
                "link_text": normalize(anchor.get_text(" ", strip=True))[:100] or None,
                "card_number": card_number,
                "completeness": "link_only",
            })
        # Official page-local card remains usable when its published destination
        # is outside the profile's verified host allowlist. Never fetch that URL.
        if not accepted_internal and title and description and anchors:
            anchor = anchors[0]
            raw_href = anchor.get("href") or ""
            raw_target = urljoin(source_url, raw_href)
            outbound = urlsplit(raw_target)
            if outbound.scheme == "https" and outbound.hostname and not outbound.username and not outbound.password:
                card_id = hashlib.sha256((BANK_ID + "\0" + source_url + "\0card:" + str(card_number)).encode("utf-8")).hexdigest()[:24]
                output.append({
                    "service_id": card_id, "title": title[:300],
                    "service_type": "official_service_card", "family_id": source_family,
                    "source_family_id": source_family, "source_url": source_url,
                    "published_outbound_url": raw_target,
                    "source_page_title": page_title, "source_index_url": source_url,
                    "source_sha256": digest, "observed_at": observed_at,
                    "description": description[:1200] or None,
                    "link_text": normalize(anchor.get_text(" ", strip=True))[:100] or None,
                    "card_number": card_number, "completeness": "official_card_content_only",
                    "destination_origin_verified": False,
                })
    return output
