"""Saman public loan-product parser reused from the independently tested P05 path."""
from __future__ import annotations

import hashlib
import re
from bs4 import BeautifulSoup, Tag
from .bank_profile import BANK_ID

TRACKED = ("conditions", "documents", "rate", "rate_terms", "fee_rate", "fee_terms",
           "repayment_period", "maximum_amount", "financing_ratio")

_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_NUMBER_WORDS = {"یک": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5, "شش": 6,
                 "هفت": 7, "هشت": 8, "نه": 9, "ده": 10, "بیست": 20,
                 "سی": 30, "چهل": 40, "پنجاه": 50, "شصت": 60,
                 "هفتاد": 70, "هشتاد": 80, "نود": 90}


def _number(text: str) -> int | None:
    normalized = normalize(text).translate(_PERSIAN_DIGITS).replace(",", "").replace("٬", "")
    if normalized.isdigit():
        return int(normalized)
    words = normalized.split()
    if len(words) == 1:
        return _NUMBER_WORDS.get(words[0])
    if len(words) == 2 and words[0] in _NUMBER_WORDS and words[1] in {"و", "و‌"}:
        return _NUMBER_WORDS[words[0]]
    return None


def _absolute_amount(text: str) -> dict | None:
    normalized = normalize(text)
    match = re.search(r"(?:(?:سقف|حداکثر(?: مبلغ)?)\s*)?([0-9۰-۹٠-٩,٬]+|[\u0600-\u06ff]+)\s*(میلیارد|میلیون|هزار)?\s*(ریال|تومان)", normalized)
    if not match:
        return None
    value = _number(match.group(1))
    if value is None:
        return None
    scale_word = match.group(2)
    scale = {None: 1, "هزار": 1_000, "میلیون": 1_000_000, "میلیارد": 1_000_000_000}[scale_word]
    currency = "IRR" if match.group(3) == "ریال" else "IRT"
    display = match.group(0).strip()
    return {"amount": value * scale, "currency": currency, "unit": "rial" if currency == "IRR" else "toman",
            "display_text": display}


def normalize(text: str) -> str:
    return " ".join(text.replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ").split())


def parse_product_html(raw: bytes, *, url: str, observed_at: str, title: str | None = None) -> list[dict]:
    soup = BeautifulSoup(raw, "html.parser")
    raw_sha256 = hashlib.sha256(raw).hexdigest()
    page_title = title or (soup.title.get_text(" ", strip=True) if soup.title else "")
    blocks = [node for node in soup.find_all("div") if node.get("class") == ["more-desc"]]
    if len(blocks) != 1:
        raise ValueError("product_section_changed")
    fields: dict[str, object] = {}
    evidence: dict[str, str] = {}
    for block in blocks[0].find_all("div"):
        if block.get("class") != ["desc"]:
            continue
        label_node = next((node for node in block.find_all("div") if node.get("class") == ["more-desc-title"]), None)
        heading = normalize(label_node.get_text(" ", strip=True)) if label_node else ""
        list_items = block.find_all("li")
        items = [normalize(node.get_text(" ", strip=True)) for node in list_items]
        if "شرایط" in heading and items:
            fields["conditions"] = items
            evidence["conditions"] = heading
        if "مدارک" in heading or any("مدارک و مستندات" in item or "مدارک زیر" in item for item in items):
            docs: list[str] = []
            top_items = [li for ul in block.find_all(["ul", "ol"], recursive=False)
                         for li in ul.find_all("li", recursive=False)]
            if not top_items:
                top_items = [li for li in list_items if li.find_parent(["ul", "ol"]) is not None
                             and not li.find_parent("li")]
            for item_node in top_items:
                item_text = normalize(item_node.get_text(" ", strip=True))
                nested = [normalize(child.get_text(" ", strip=True))
                          for child in item_node.find_all("li") if child is not item_node]
                if "مدارک و مستندات" in item_text or "مدارک زیر" in item_text:
                    if nested:
                        docs.extend(value for value in nested if value)
                    else:
                        tail = item_text.split(":", 1)[-1]
                        docs.extend(normalize(value) for value in re.split(r"[؛;]", tail) if normalize(value))
                elif "مدارک" in heading and item_text and not nested:
                    docs.append(item_text)
            if docs:
                fields["documents"] = docs
                evidence["documents"] = heading
        for item in items:
            percent = re.search(r"([0-9۰-۹٠-٩]+|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده|بیست|سی|چهل|پنجاه|شصت|هفتاد|هشتاد|نود)\s*درصد", item)
            if percent and any(word in item for word in ("تسهیلات", "وام", "مبلغ", "سرمایه", "تجهیزات")):
                pct = _number(percent.group(1))
                if pct is not None:
                    fields["financing_ratio"] = {"percentage": pct, "basis_statement": item,
                                                  "display_text": percent.group(0)}
                    evidence["financing_ratio"] = heading
            amount = _absolute_amount(item)
            if amount:
                fields["maximum_amount"] = amount
                evidence["maximum_amount"] = heading
            if "حداکثر ظرف مدت" in item or "مدت بازپرداخت" in item:
                fields["repayment_period"] = item
                evidence["repayment_period"] = heading
            if "نرخ سود" in item:
                rate_match = re.search(r"([0-9۰-۹٠-٩]+|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده|بیست|سی|چهل|پنجاه|شصت|هفتاد|هشتاد|نود)\s*درصد", item)
                rate_value = _number(rate_match.group(1)) if rate_match else None
                if rate_value is not None:
                    fields["rate"] = {"percentage": rate_value, "display_text": rate_match.group(0)}
                    evidence["rate"] = heading
                else:
                    fields["rate_terms"] = item
                    evidence["rate_terms"] = heading
            if "نرخ کارمزد" in item:
                fee_match = re.search(r"([0-9۰-۹٠-٩]+|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده|بیست|سی|چهل|پنجاه|شصت|هفتاد|هشتاد|نود)\s*درصد", item)
                fee_value = _number(fee_match.group(1)) if fee_match else None
                if fee_value is not None:
                    fields["fee_rate"] = {"percentage": fee_value, "display_text": fee_match.group(0)}
                    evidence["fee_rate"] = heading
                else:
                    fields["fee_terms"] = item
                    evidence["fee_terms"] = heading
    if not fields:
        raise ValueError("no_verified_product_fields")
    titles = [normalize(node.get_text(" ", strip=True)) for node in blocks[0].find_all("div")
              if node.get("class") == ["more-desc-title"]
              and normalize(node.get_text(" ", strip=True)).startswith("مزایا تسهیلات ")]
    if len(titles) == 1:
        page_title = titles[0].removeprefix("مزایا ")
    name = normalize(page_title)
    if name.startswith("مزایا "):
        name = name.removeprefix("مزایا ")
    if not name or len(name) > 200:
        raise ValueError("product_title_missing")
    item_id = hashlib.sha256((BANK_ID + "\0" + url).encode()).hexdigest()[:24]
    field_evidence = {key: {"source_url": url, "source_sha256": raw_sha256,
                            "observed_at": observed_at, "section_heading": heading,
                            "value": fields.get(key)}
                      for key, heading in evidence.items()}
    return [{"service_id": item_id, "title": name, "service_type": "loan",
             **{key: fields.get(key) for key in TRACKED},
             "description": None, "eligibility": fields.get("conditions"),
             "requirements": fields.get("conditions"), "required_documents": fields.get("documents"),
             "conditions": fields.get("conditions"), "fees": fields.get("fee_rate"),
             "restrictions": None, "application_channels": [], "attachments": [],
             "source_url": url, "observed_at": observed_at,
             "field_status": {key: "verified" if fields.get(key) else "not_observed" for key in TRACKED},
             "source_sha256": raw_sha256, "field_evidence": field_evidence,
             "completeness": "partial"}]


def _public_link(url: str, href: str | None) -> str | None:
    from urllib.parse import urljoin, urlsplit
    from .bank_profile import OFFICIAL_DOMAINS
    if not href:
        return None
    parsed = urlsplit(urljoin(url, href))
    if (parsed.scheme != "https" or parsed.hostname not in OFFICIAL_DOMAINS
            or parsed.username or parsed.password):
        return None
    return parsed.geturl()


def _generic_nodes(container: Tag, *, source_url: str) -> list[dict]:
    """Preserve visible source structure; never assign banking semantics."""
    content: list[dict] = []
    for child in container.find_all(["p", "ul", "ol", "table", "a"], recursive=True):
        if child.find_parent(["ul", "ol", "table"]) is not None:
            continue
        if child.name == "p":
            text = normalize(child.get_text(" ", strip=True))
            if text:
                links = [{"text": normalize(a.get_text(" ", strip=True)),
                          "url": _public_link(source_url, a.get("href"))}
                         for a in child.select("a[href]")]
                content.append({"type": "paragraph", "text": text,
                                "links": [x for x in links if x["url"]]})
        elif child.name in ("ul", "ol"):
            items = []
            for li in child.find_all("li", recursive=False):
                value = normalize(li.get_text(" ", strip=True))
                if value:
                    items.append(value)
            if items:
                content.append({"type": "list", "ordered": child.name == "ol", "items": items})
        elif child.name == "table":
            rows = []
            for tr in child.select("tr"):
                cells = [normalize(cell.get_text(" ", strip=True)) for cell in tr.find_all(["th", "td"], recursive=False)]
                if any(cells):
                    rows.append({"header": bool(tr.find("th", recursive=False)), "cells": cells})
            if rows:
                content.append({"type": "table", "rows": rows})
        elif child.name == "a" and child.find_parent(["p", "ul", "ol", "table"]) is None:
            text = normalize(child.get_text(" ", strip=True))
            href = _public_link(source_url, child.get("href"))
            if text and href:
                content.append({"type": "link", "text": text, "url": href})
    return content


def parse_public_sections_html(raw: bytes, *, url: str, observed_at: str,
                              service_id: str, title: str | None, family_id: str) -> dict | None:
    """Return explicit sections/cards/tables with provenance and no semantic inference."""
    from urllib.parse import urlsplit
    from .bank_profile import OFFICIAL_DOMAINS, BANK_ID
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in OFFICIAL_DOMAINS or parsed.username or parsed.password:
        raise ValueError("untrusted_service_detail_source")
    soup = BeautifulSoup(raw, "html.parser")
    digest = hashlib.sha256(raw).hexdigest()
    page_title = normalize(title or (soup.title.get_text(" ", strip=True) if soup.title else ""))
    container = soup.find("div", class_="more-desc")
    sections: list[dict] = []
    if container is not None:
        for node in container.select("div.desc"):
            heading_node = node.select_one(".more-desc-title")
            heading = normalize(heading_node.get_text(" ", strip=True)) if heading_node else ""
            content = _generic_nodes(node, source_url=url)
            cloned = BeautifulSoup(str(node), "html.parser")
            title_node = cloned.select_one(".more-desc-title")
            if title_node:
                title_node.decompose()
            text = normalize(cloned.get_text(" ", strip=True))
            items = [entry for block in content if block["type"] == "list" for entry in block["items"]]
            if heading or text or content:
                sections.append({"heading": heading or None, "text": text or None,
                                 "items": items, "content": content,
                                 "evidence": {"source_url": url, "source_sha256": digest,
                                              "observed_at": observed_at}})
    else:
        root = soup.find(id="ViewPanel") or soup.find("main")
        if root is not None:
            for number, card in enumerate(root.select(".box-list"), start=1):
                if card.find_parent(id="imenus0") or card.find_parent(class_="search-suggestion"):
                    continue
                title_node = card.select_one(".title-list, h1, h2, h3, h4, h5")
                heading = normalize(title_node.get_text(" ", strip=True)) if title_node else ""
                description_node = card.select_one(".txt-list")
                description = normalize(description_node.get_text(" ", strip=True)) if description_node else ""
                links = [{"type": "link", "text": normalize(a.get_text(" ", strip=True)),
                          "url": _public_link(url, a.get("href"))}
                         for a in card.select("a[href]")]
                links = [link for link in links if link["url"] and link["text"]]
                content = ([{"type": "paragraph", "text": description, "links": []}] if description else []) + links
                if heading or content:
                    sections.append({"heading": heading or None, "text": description or None,
                                     "items": [], "content": content,
                                     "evidence": {"source_url": url, "source_sha256": digest,
                                                  "observed_at": observed_at, "card_number": number}})
    if not sections:
        return None
    return {"service_id": service_id, "title": page_title or None, "family_id": family_id,
            "service_type": "official_service_page", "source_url": url, "source_sha256": digest,
            "observed_at": observed_at, "section_schema": "published_sections_v2",
            "sections": sections, "completeness": "observed_sections_only"}
