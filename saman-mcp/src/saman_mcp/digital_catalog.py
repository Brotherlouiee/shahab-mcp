"""Evidence-first normalization for bank-linked digital routes.

This module identifies entities and published links from captured official HTML.
It never fetches or authenticates to linked destinations.
"""
from __future__ import annotations
from collections import Counter, OrderedDict
from hashlib import sha256
import re
from urllib.parse import urljoin, urlsplit, urlunsplit
from bs4 import BeautifulSoup
from .bank_profile import BANK_ID


def _text(value: str) -> str:
    value = value.replace("‌", " ").replace("‏", " ").replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"\s+", " ", value).strip().casefold()


_RULES = [
    ("mobillet", "موبایلت (موبایل‌بانک سامان)", "banking_channel", "independent_system", ("موبایلت", "mobillet"), ("/mobillet", "dl.sb24.com/mobillet")),
    ("corporate_netbank", "نت‌بانک شرکتی", "banking_channel_variant", "specialized_variant", ("نت بانک شرکتی",), ("corporate-netbank",)),
    ("netbank", "نت‌بانک سامان", "banking_channel", "independent_system", ("نت بانک", "netbank", "internet banking"), ("ib.sb24.com/webbank",)),
    ("blubank", "بلوبانک سامان", "related_digital_bank", "related_system", ("بلوبانک", "blubank"), ("/blubank",)),
    ("loan_portal", "سامانه تسهیلات", "linked_service", "linked_entrypoint", ("سامانه تسهیلات",), ("loan.sb24.com",)),
    ("car_allocation", "سامانه وکالتی خرید خودرو", "linked_service", "linked_entrypoint", ("وکالتی خرید خودرو",), ("vekalati.sb24.com",)),
    ("gift_card_statement", "صورت‌حساب کارت هدیه و بن‌کارت", "linked_service", "linked_entrypoint", ("صورت حساب کارت هدیه", "صورت‌حساب کارت هدیه"), ("statement.sb24.com",)),
    ("tamakon_inquiry", "استعلام اصالت گواهی تمکن", "linked_service", "capability_entrypoint", ("استعلام اصالت گواهی تمکن",), ("tamakoninquiry.sb24.com",)),
    ("tamakon_request", "صدور گواهی تمکن", "linked_service", "capability_entrypoint", ("صدور گواهی تمکن",), ("tamakonrequest.sb24.com",)),
    ("loan_contract_forms", "سامانه فرم‌های قرارداد تسهیلات", "linked_service", "linked_entrypoint", ("سامانه فرم های قرارداد", "سامانه فرم‌های قرارداد"), ("loancontract.sb24.com",)),
    ("payment_gateway", "درگاه پرداخت اینترنتی", "linked_service", "linked_entrypoint", ("درگاه پرداخت", "درگاه اینترنتی"), ("link.sb24.com/ztzlzt",)),
    ("pos_request", "درخواست دستگاه کارت‌خوان", "linked_service", "capability_entrypoint", ("ثبت دستگاه کارتخوان", "درخواست دستگاه کارتخوان"), ("link.sb24.com/yfvlnf",)),
    ("shareholder_portal", "پرتال سهامداران", "linked_service", "linked_entrypoint", ("پرتال سهامداران",), ("saham.sb24.com",)),
    ("telephone_bank", "تلفن‌بانک", "banking_channel", "independent_system_candidate", ("تلفن بانک",), ("telephone-bank",)),
]


def _rule(label: str, url: str):
    label_n, url_n = _text(label), url.casefold()
    for key, name, system_type, entity_kind, labels, urls in _RULES:
        if any(_text(pattern) in label_n for pattern in labels) or any(pattern in url_n for pattern in urls):
            if key == "mobillet" and "/e-services/e-banking/mobillet/open-account" in url_n:
                return ("mobillet_open_account", "افتتاح حساب در موبایلت", "capability", "capability")
            return key, name, system_type, entity_kind
    if "app.sb24.com/open-account" in url.casefold():
        return "account_opening_entry", "درگاه شروع افتتاح حساب", "linked_service", "unverified_entrypoint"
    return None


def _canonical_url(url: str) -> str:
    """Normalize URL identity without dropping query parameters or changing host."""
    parsed = urlsplit(url)
    path = parsed.path.rstrip("/") or "/"
    return urlunsplit((parsed.scheme.casefold(), parsed.netloc.casefold(), path, parsed.query, ""))


def _external_reference_type(url: str) -> str:
    """Classify the kind of published reference, never its ownership or runtime behavior."""
    host = (urlsplit(url).hostname or "").casefold()
    if host in {"ble.ir", "rubika.ir", "aparat.com", "www.aparat.com",
                "linkedin.com", "www.linkedin.com", "instagram.com", "www.instagram.com"}:
        return "external_social_channel"
    if re.fullmatch(r"(?:www\.)?iran-kfunds\d+\.ir", host) or host in {"kardan.ir", "www.kardan.ir", "samanbourse.ir", "www.samanbourse.ir"}:
        return "external_investment_or_market_reference"
    if host == "career.hrcando.ir":
        return "external_recruitment_reference"
    if host in {"cbi.ir", "www.cbi.ir", "iranfoia.ir", "www.iranfoia.ir", "amlak.mrud.ir"}:
        return "public_authority_or_information_reference"
    if host == "sigma.ir" or host.endswith(".sigma.ir"):
        return "external_corporate_portal_reference"
    if host.endswith(".sb24.com") or host == "sb24.com":
        return "bank_domain_entrypoint_unverified"
    return "external_reference_unclassified"


def parse_digital_systems(pages: list[dict]) -> dict:
    """Group observed links by explicit rules and retain source evidence."""
    entities: OrderedDict[str, dict] = OrderedDict()
    external_references: OrderedDict[str, dict] = OrderedDict()
    for page in pages:
        source_url, body = page["source_url"], page["body"]
        digest = sha256(body).hexdigest()
        if digest != page["sha256"]:
            raise ValueError("digital source hash mismatch")
        soup = BeautifulSoup(body, "html.parser")
        for anchor in soup.select("a[href]"):
            label = " ".join(anchor.get_text(" ", strip=True).split())
            url = urljoin(source_url, anchor.get("href", ""))
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                continue
            host = (parsed.hostname or "").casefold()
            is_mobillet_page = source_url.rstrip("/") == "https://www.sb24.com/mobillet"
            partner_store = is_mobillet_page and host in {
                "sibche.com", "www.sibche.com", "sibapp.com", "www.sibapp.com", "sibirani.com", "www.sibirani.com"}
            image_alts = [image.get("alt", "").strip().casefold() for image in anchor.select("img[alt]")]
            image_sources = [image.get("src", "").casefold() for image in anchor.select("img[src]")]
            pwa_entry = is_mobillet_page and host == "app.sb24.com" and any("pwa-mobilet" in src for src in image_sources)
            if pwa_entry or partner_store:
                match = (_RULES[0][0], _RULES[0][1], "banking_channel", "independent_system")
            else:
                match = _rule(label, url)
            if not match:
                if host not in {"www.sb24.com", "sb24.com"}:
                    canonical_url = _canonical_url(url)
                    reference_type = _external_reference_type(url)
                    route = external_references.setdefault(canonical_url, {
                        "reference_id": sha256((BANK_ID + "-reference:" + canonical_url).encode("utf-8")).hexdigest()[:20],
                        "url": canonical_url, "observed_urls": [], "label": label or None, "labels": [],
                        "entity_kind": reference_type, "reference_type": reference_type,
                        "identity_status": "bank_page_link_only_destination_not_fetched",
                        "ownership_status": "not_verified", "destination_fetched": False, "evidence": []})
                    if url not in route["observed_urls"]: route["observed_urls"].append(url)
                    if label and label not in route["labels"]: route["labels"].append(label)
                    evidence = {"source_url": source_url, "source_sha256": digest,
                                "observed_at": page.get("observed_at"), "observed_url": url, "label": label or None}
                    if evidence not in route["evidence"]: route["evidence"].append(evidence)
                continue
            key, name, system_type, entity_kind = match
            row = entities.setdefault(key, {
                "system_id": sha256((BANK_ID + "-digital:" + key).encode("utf-8")).hexdigest()[:20],
                "official_name": name, "aliases": [], "system_type": system_type,
                "entity_kind": entity_kind, "description": None, "supported_services": [],
                "platforms": [], "platform_details": [], "versions": [], "entrypoints": [],
                "download_urls": [], "official_store_urls": [], "help_urls": [],
                "activation_requirements": None, "authentication_required": None,
                "related_systems": [], "sources": [],
                "identity_status": "identified_from_official_link_label" if entity_kind == "independent_system" else "linked_identity_not_independently_verified"})
            if label and label not in row["aliases"] and label != name:
                row["aliases"].append(label)
            source = {"url": source_url, "sha256": digest, "observed_at": page.get("observed_at"), "evidence_text": label or None}
            if source not in row["sources"]: row["sources"].append(source)
            canonical_url = _canonical_url(url)
            route = {"url": canonical_url, "observed_urls": [url], "label": label or None,
                     "source_url": source_url, "source_sha256": digest, "observed_at": page.get("observed_at"),
                     "scheme": parsed.scheme, "destination_fetched": False}
            prior = next((item for item in row["entrypoints"] if item["url"] == canonical_url), None)
            evidence = {"source_url": source_url, "source_sha256": digest, "observed_at": page.get("observed_at"),
                        "label": label or None, "observed_url": url}
            if prior:
                if url not in prior["observed_urls"]: prior["observed_urls"].append(url)
                if evidence not in prior["evidence"]: prior["evidence"].append(evidence)
            else:
                route["evidence"] = [evidence]
                row["entrypoints"].append(route)
            lower_label = _text(label)
            if key == "mobillet" and url.casefold().endswith(".apk"):
                detail = {"platform": "android", "availability": "published_by_official_page", "access_url": url,
                          "download_url": url, "distribution_channel": "bank-hosted APK link", "evidence_url": source_url,
                          "evidence_text": label or "APK link", "observed_at": page.get("observed_at"), "source_sha256": digest,
                          "artifact_fetched": False}
                if detail not in row["platform_details"]: row["platform_details"].append(detail)
                if "android" not in row["platforms"]: row["platforms"].append("android")
                if url not in row["download_urls"]: row["download_urls"].append(url)
            elif key == "mobillet" and pwa_entry:
                detail = {"platform": "pwa", "availability": "unverified", "access_url": url,
                          "download_url": None, "distribution_channel": "official page image identifies a PWA asset; runtime not checked",
                          "evidence_url": source_url, "evidence_text": "; ".join(x for x in image_alts if x) or None,
                          "observed_at": page.get("observed_at"), "source_sha256": digest,
                          "destination_fetched": False, "artifact_fetched": False}
                if detail not in row["platform_details"]: row["platform_details"].append(detail)
            elif key == "mobillet" and "ios" in lower_label:
                detail = {"platform": "ios", "availability": "published_by_official_page", "access_url": url if host == "app.sb24.com" else None,
                          "download_url": None, "distribution_channel": "official page link label mentions iOS; runtime and app-store status not checked",
                          "evidence_url": source_url, "evidence_text": label, "observed_at": page.get("observed_at"),
                          "source_sha256": digest, "destination_fetched": False}
                if "ios" not in row["platforms"]: row["platforms"].append("ios")
                if detail not in row["platform_details"]: row["platform_details"].append(detail)
            elif key == "mobillet" and partner_store:
                if url not in row["official_store_urls"]: row["official_store_urls"].append(url)
                detail = {"platform": "unknown", "availability": "unverified", "access_url": None, "download_url": None,
                          "distribution_channel": host, "evidence_url": source_url,
                          "evidence_text": label or "bank page links to a Mobillet-named partner URL; platform not explicit on anchor",
                          "observed_at": page.get("observed_at"), "source_sha256": digest, "destination_fetched": False}
                if detail not in row["platform_details"]: row["platform_details"].append(detail)
            elif key == "netbank" and host == "ib.sb24.com":
                if "web" not in row["platforms"]: row["platforms"].append("web")
                if "webbankold" in url.casefold():
                    canonical_version_url = _canonical_url(url)
                    version = next((item for item in row["versions"] if item["url"] == canonical_version_url), None)
                    evidence = {"evidence_url": source_url, "source_sha256": digest, "label": label or None,
                                "observed_at": page.get("observed_at"), "observed_url": url}
                    if version:
                        if evidence not in version["evidence"]: version["evidence"].append(evidence)
                    else:
                        row["versions"].append({"name": "legacy webbank route", "url": canonical_version_url,
                            "status": "officially_linked_not_runtime_checked", "evidence": [evidence]})
                else:
                    detail = {"platform": "web", "availability": "published_by_official_page", "access_url": url,
                              "download_url": None, "distribution_channel": "officially linked web entrypoint",
                              "evidence_url": source_url, "evidence_text": label or "Netbank link",
                              "observed_at": page.get("observed_at"), "source_sha256": digest, "destination_fetched": False}
                    if detail not in row["platform_details"]: row["platform_details"].append(detail)
            elif key == "corporate_netbank":
                relation = {"system_id": sha256((BANK_ID + "-digital:netbank").encode("utf-8")).hexdigest()[:20],
                            "relationship": "specialized corporate banking variant; identity relationship not runtime-verified"}
                if relation not in row["related_systems"]: row["related_systems"].append(relation)
    unverified = {(row["system_id"], detail["platform"]) for row in entities.values()
                  for detail in row["platform_details"] if detail["availability"] == "unverified"}
    reference_rows = list(external_references.values())
    unclassified_rows = [row for row in reference_rows if row["reference_type"] == "external_reference_unclassified"]
    reference_types = dict(Counter(row["reference_type"] for row in reference_rows))
    return {"systems": list(entities.values()), "external_references": reference_rows,
        "unclassified_routes": unclassified_rows, "coverage": {
        "entities_observed": len(entities), "external_references_observed": len(reference_rows),
        "external_reference_types": reference_types, "unclassified_external_routes": len(unclassified_rows),
        "independent_systems_identified": sum(x["entity_kind"] == "independent_system" for x in entities.values()),
        "officially_published_platform_claims": sum(len(x["platforms"]) for x in entities.values()),
        "unverified_platform_claims": len(unverified), "platforms_confirmed": False,
        "complete_digital_system_inventory": False}}
