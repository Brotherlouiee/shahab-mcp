from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from bs4 import BeautifulSoup, Comment, NavigableString, Tag
import soupsieve
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
from io import BytesIO
import unicodedata
from threading import Lock
import csv
import json
import re
from hashlib import sha256
from .profile import BankProfile

_DIGIT_TRANSLATION = str.maketrans("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669", "01234567890123456789")


def normalize(text: str) -> str:
    """Normalize Persian/Arabic letters and numerals for parsing and matching."""
    return " ".join((text or "").translate(_DIGIT_TRANSLATION)
                    .replace("\u064a", "\u06cc").replace("\u0649", "\u06cc").replace("\u0643", "\u06a9")
                    .replace("\u200c", " ").replace("\u200f", " ").split())


def normalize_search(text: str) -> str:
    """Search-only Unicode normalization; never use this to rewrite source output."""
    text=(text or "").translate(_DIGIT_TRANSLATION).replace("\u200c", " ").replace("\u200f", " ")
    text="".join(ch for ch in unicodedata.normalize("NFKC",text)
                 if unicodedata.category(ch) not in {"Mn","Cf"})
    return " ".join(text.replace("\u064a", "\u06cc").replace("\u0649", "\u06cc")
                    .replace("\u0643", "\u06a9").split())


def searchable_text(value, *, max_chars: int = 40000) -> str:
    """Flatten previously observed public structures for bounded local search."""
    parts=[]
    budget=[0]
    secret_keys={"password","token","authorization","cookie","secret","access_token","refresh_token"}
    def visit(node, depth=0):
        if budget[0]>=max_chars or depth>24:return
        if isinstance(node,dict):
            for key,item in node.items():
                if str(key).casefold() in secret_keys:continue
                visit(str(key),depth+1);visit(item,depth+1)
        elif isinstance(node,(list,tuple)):
            for item in node:visit(item,depth+1)
        elif isinstance(node,(str,int,float)) and not isinstance(node,bool):
            value=normalize(str(node))
            if value:
                parts.append(value);budget[0]+=len(value)+1
    visit(value)
    return normalize(" ".join(parts))[:max_chars]


def searchable_content(value, *, max_chars: int = 40000) -> str:
    """Boundedly flatten observed content while preserving its original Unicode for snippets."""
    if isinstance(value, _ParsedHTML):
        value = value.index_text
    elif isinstance(value, dict) and "document_type" in value:
        value = value.get("text", value.get("rows", []))
    parts=[];used=0
    secret_keys={"password","token","authorization","cookie","secret","access_token","refresh_token"}
    def visit(node,depth=0):
        nonlocal used
        if used>=max_chars or depth>24:return
        if isinstance(node,dict):
            for key,item in node.items():
                if str(key).casefold() in secret_keys:continue
                if str(key).casefold() in {"url","href","src","@context","@type"}:continue
                visit(item,depth+1)
        elif isinstance(node,(list,tuple)):
            for item in node:visit(item,depth+1)
        elif isinstance(node,(str,int,float)) and not isinstance(node,bool):
            text=re.sub(r"https?://\S+", "", str(node), flags=re.I).strip()
            if text:
                text=text[:max_chars-used];parts.append(text);used+=len(text)+1
    visit(value)
    return " ".join(parts)[:max_chars]


def parse_contact_channels(raw: bytes, *, address_selector: str | None = None) -> list[dict]:
    """Extract phone, fax, email, and address values only when marked as contact data."""
    soup = BeautifulSoup(raw, "html.parser")
    for node in soup.select("script,style,noscript,template"):
        node.decompose()
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()
    label_pattern = re.compile(r"(\u062a\u0644\u0641\u0646\s*\u06af\u0648\u06cc\u0627|\u062a\u0644\u0641\u0646|\u0634\u0645\u0627\u0631\u0647\s*\u062a\u0645\u0627\u0633|\u0634\u0645\u0627\u0631\u0647\s*\u062a\u0644\u0641\u0646|\u062a\u0645\u0627\u0633(?:\s*\u0628\u0627)?|\u0641\u06a9\u0633|\u0646\u0645\u0627\u0628\u0631|fax|telephone|phone|contact(?:\\s+center)?|email|\u067e\u0633\u062a\s*\u0627\u0644\u06a9\u062a\u0631\u0648\u0646\u06cc\u06a9|\u0631\u0627\u06cc\u0627\u0646\u0627\u0645\u0647|\u0622\u062f\u0631\u0633|\u0646\u0634\u0627\u0646\u06cc|address)", re.I)
    phone_pattern = re.compile(r"(?<!\d)(?:(?:\+?98|0098)[\s().-]*)?0?\d(?:[\s().-]*\d){6,11}(?!\d)")
    email_pattern = re.compile(r"(?<![\w.+-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.-])", re.I)

    # A short regional service number is valid only with an explicit contact
    # centre label immediately before it. Do not relax ordinary phone/fax rules.
    short_phone_pattern = re.compile(r"0[1-9]\d\s*[-–]\s*\d{4}")
    contact_center_short_pattern = re.compile(
        r"(?P<label>مرکز(?:\s+[^\W\d_]+){0,3}\s+ارتباط(?:ات)?(?:\s+با\s+مشتریان)?|مرکز\s+تماس|call\s+center|contact\s+center)"
        r"\s*[:：]?\s*(?P<value>0[1-9]\d\s*[-–]\s*\d{4})(?!\d|\s*[-–]\s*\d)", re.I)

    def add(kind: str, value: str, label: str | None, evidence_type: str) -> None:
        normalized = normalize(value).strip(" \t.,;:??()[]")
        if kind in {"phone", "fax"}:
            digits = re.sub(r"\D", "", normalized)
            # Flattened numbered navigation is not a telephone number, even
            # when its digits happen to follow a distant contact label.
            groups = normalized.split()
            if len(groups) >= 3 and all(g.isdecimal() for g in groups):
                numbers = [int(g) for g in groups]
                if all(after == before + 1 for before, after in zip(numbers, numbers[1:])):
                    return
            is_short = (kind == "phone" and evidence_type == "contact_center_short_number"
                        and short_phone_pattern.fullmatch(normalized) is not None)
            if not (8 <= len(digits) <= 13 or is_short): return
            key = (kind, digits)
        elif kind == "email":
            if not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", normalized): return
            key = (kind, normalized.casefold())
        else:
            if len(normalized) < 5: return
            key = (kind, normalized.casefold())
        if key in seen: return
        seen.add(key)
        rows.append({"channel_type": kind, "value": normalized,
                     "label": normalize(label or "") or None, "evidence_type": evidence_type})

    # Addresses require a locally bounded semantic/label/selector witness.
    # A page title or navigation label "نشانی" is not an address field.
    address_label = re.compile(r"(?:آدرس|نشانی|address)", re.I)
    address_inline = re.compile(r"^(?:آدرس|نشانی|address)\s*[:：]\s*(.+)$", re.I)

    def address_value(value: str, label: str, evidence_type: str) -> None:
        candidate = normalize(value).strip(" :?;-")
        if candidate and not re.search(r"(?:https?://|www\.)", candidate, re.I):
            add("address", candidate, label, evidence_type)

    def visible_address_node(node: Tag) -> bool:
        for parent in (node, *node.parents):
            if not isinstance(parent, Tag):
                continue
            if (parent.name in {"head", "nav", "script", "style", "noscript", "template"}
                    or parent.has_attr("hidden") or str(parent.get("aria-hidden", "")).casefold() == "true"
                    or re.search(r"(?:display\s*:\s*none|visibility\s*:\s*hidden)", str(parent.get("style", "")), re.I)):
                return False
        return True

    def scan_labeled(text: str, evidence_type: str = "visible_text") -> None:
        text = normalize(text)
        labels = list(label_pattern.finditer(text))
        for index, label_match in enumerate(labels):
            label = label_match.group(0)
            end = labels[index + 1].start() if index + 1 < len(labels) else min(len(text), label_match.end() + 48)
            segment = text[label_match.end():end]
            folded = label.casefold()
            if folded in {"\u0641\u06a9\u0633", "\u0646\u0645\u0627\u0628\u0631", "fax"}:
                kind = "fax"
            elif any(x in folded for x in ("email", "\u0627\u0644\u06a9\u062a\u0631\u0648\u0646\u06cc\u06a9", "\u0631\u0627\u06cc\u0627\u0646\u0627\u0645\u0647")):
                kind = "email"
            elif folded in {"\u0622\u062f\u0631\u0633", "\u0646\u0634\u0627\u0646\u06cc", "address"}:
                kind = "address"
            else:
                kind = "phone"
            if kind in {"phone", "fax"}:
                match = phone_pattern.search(segment)
                if match: add(kind, match.group(0), label, evidence_type)
            elif kind == "email":
                match = email_pattern.search(segment)
                if match: add(kind, match.group(0), label, evidence_type)
            # Deliberately do not infer addresses from the flattened page text.
        for match in email_pattern.finditer(text):
            prefix = text[max(0, match.start()-40):match.start()]
            if re.search(r"(?:email|\u067e\u0633\u062a\s*\u0627\u0644\u06a9\u062a\u0631\u0648\u0646\u06cc\u06a9|\u0631\u0627\u06cc\u0627\u0646\u0627\u0645\u0647)\s*[:?]?\s*$", prefix, re.I):
                add("email", match.group(0), "email", evidence_type)

    for anchor in soup.select('a[href^="tel:"]'):
        href = anchor.get("href", "")[4:].strip()
        label = anchor.get_text(" ", strip=True) or anchor.parent.get_text(" ", strip=True)
        add("phone", href, label, "tel_link")
    for anchor in soup.select('a[href^="mailto:"]'):
        href = anchor.get("href", "")[7:].split("?", 1)[0].strip()
        label = anchor.get_text(" ", strip=True) or anchor.parent.get_text(" ", strip=True)
        add("email", href, label, "mailto_link")
    visible_text = soup.get_text(" ", strip=True)
    scan_labeled(visible_text)
    for match in contact_center_short_pattern.finditer(normalize(visible_text)):
        add("phone", match.group("value"), match.group("label"), "contact_center_short_number")
    for node in soup.select("address,[itemprop='streetAddress']"):
        if visible_address_node(node):
            address_value(node.get_text(" ", strip=True), "نشانی", "semantic_address")
    if address_selector:
        for node in soup.select(address_selector):
            if visible_address_node(node):
                address_value(node.get_text(" ", strip=True), "نشانی", "profile_address_selector")
    for node in soup.select("p,li,div,span,dd"):
        # A labelled value stays inside its own local block, not across the
        # title/menu or another block on the page.
        if (not visible_address_node(node) or node.find(["p","div","li","table","section","nav","ul","ol","dl","a"])):
            continue
        match = address_inline.fullmatch(normalize(node.get_text(" ", strip=True)))
        if match:
            address_value(match.group(1), "نشانی", "local_address_label")
    for row in soup.select("tr"):
        cells = [normalize(cell.get_text(" ", strip=True)) for cell in row.find_all(["th", "td"], recursive=False)]
        for index, label in enumerate(cells[:-1]):
            if label_pattern.search(label): scan_labeled(f"{label}: {cells[index+1]}", "table_header_value")
            if visible_address_node(row) and address_label.fullmatch(label.strip(" :：")):
                address_value(cells[index+1], label, "table_header_value")
    return rows

def safe_link(base_url: str, href: str | None, domains: set[str] | frozenset[str]) -> str | None:
    if not href: return None
    parsed=urlsplit(urljoin(base_url, href))
    if parsed.scheme != "https" or parsed.hostname not in domains or parsed.username or parsed.password or parsed.port not in (None,443) or parsed.fragment:
        return None
    return parsed.geturl()

def parse_structured_json(raw: bytes, *, max_bytes: int=4_000_000, max_nodes: int=2000) -> Any:
    if len(raw)>max_bytes: raise ValueError("structured_data_too_large")
    parsed=json.loads(raw.decode("utf-8-sig"))
    count=[0]
    def clean(value,depth=0):
        count[0]+=1
        if count[0]>max_nodes or depth>24: return "[truncated]"
        if isinstance(value,dict):
            return {str(k)[:200]:clean(v,depth+1) for k,v in list(value.items())[:500] if str(k).casefold() not in {"password","token","authorization","cookie","secret","access_token","refresh_token"}}
        if isinstance(value,list): return [clean(v,depth+1) for v in value[:500]]
        if isinstance(value,str): return value[:8000]
        if value is None or isinstance(value,(bool,int,float)): return value
        return str(value)[:8000]
    return clean(parsed)


def _link_local_context(anchor: Tag, label: str) -> tuple[str | None, str | None, dict | None]:
    """Return bounded DOM-local context; never fall back to page-wide text."""
    pieces: list[str] = []
    kinds: list[str] = []
    location: dict[str, Any] = {}

    def add(value: str | None, kind: str, cap: int = 300) -> None:
        value = normalize(value or "")
        if not value or value.casefold() == normalize(label).casefold():
            return
        if value not in pieces:
            pieces.append(value[:cap])
            kinds.append(kind)

    # Rows and list items are the closest meaningful relationship unit.
    block = anchor.find_parent(["li", "tr", "dt", "dd", "p", "h1", "h2", "h3", "h4", "h5", "h6"])
    if block is not None:
        local = BeautifulSoup(str(block), "html.parser").find(block.name)
        if local is not None and block.name in {"li", "dt", "dd"}:
            for nested in local.select("ul,ol"):
                nested.decompose()
        add(local.get_text(" ", strip=True) if local else block.get_text(" ", strip=True), block.name, 600)
        parent = block.parent if isinstance(block.parent, Tag) else None
        siblings = parent.find_all(block.name, recursive=False) if parent else []
        location.update({"block_tag": block.name, "block_index": siblings.index(block) if block in siblings else None})

        # Some card/list templates put the title link in a heading and its
        # description in a sibling paragraph within the same list item. The
        # heading is the closest block, but is not the full local relationship
        # unit. Include only that containing item (excluding nested menus) when
        # it contributes text beyond the title; never widen to the page or
        # neighboring cards.
        if block.name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            item = block.find_parent(["li", "tr"])
            if item is not None:
                item_parent = item.parent if isinstance(item.parent, Tag) else None
                item_siblings = item_parent.find_all(item.name, recursive=False) if item_parent else []
                location.update({"list_item_tag": item.name,
                                 "list_item_index": item_siblings.index(item) if item in item_siblings else None})
                local_item = BeautifulSoup(str(item), "html.parser").find(item.name)
                if local_item is not None and item.name == "li":
                    for nested in local_item.select("ul,ol"):
                        nested.decompose()
                item_text = local_item.get_text(" ", strip=True) if local_item else item.get_text(" ", strip=True)
                normalized_item = normalize(item_text)
                if normalized_item and normalized_item.casefold() != normalize(label).casefold():
                    add(normalized_item, "list_item_context", 600)

    # Some public pages place a short explanatory paragraph immediately before
    # a link rather than wrapping both in one component. Preserve only the
    # immediately preceding structural block (never a page-wide text fallback).
    if block is None and not pieces:
        previous = anchor.previous_sibling
        while isinstance(previous, NavigableString) and not normalize(str(previous)):
            previous = previous.previous_sibling
        if isinstance(previous, Tag) and previous.name in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote"}:
            add(previous.get_text(" ", strip=True), f"preceding_sibling_{previous.name}", 300)
            location.update({"preceding_sibling_tag": previous.name})

    # Add a heading or accessible label from the nearest semantic component.
    scope = anchor.find_parent(["nav", "section", "article", "aside"])
    if scope is not None:
        location.update({"scope_tag": scope.name})
        accessible = scope.get("aria-label") or scope.get("aria-labelledby")
        if accessible:
            if scope.get("aria-labelledby") and not scope.get("aria-label"):
                label_node = scope.find(id=scope.get("aria-labelledby"))
                accessible = label_node.get_text(" ", strip=True) if label_node else ""
            add(str(accessible), "semantic_scope_label")
        for heading in scope.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
            if heading is anchor or heading in anchor.parents:
                break
            if heading.find_parent(scope.name) is scope:
                heading_text=heading.get_text(" ", strip=True)
                add(heading_text, "section_heading")
                location.setdefault("section_heading", normalize(heading_text)[:160])

    # Keep a bounded, concrete DOM path so duplicate labels/URLs in header,
    # navigation and body remain distinguishable in source evidence.
    path_nodes = [anchor]
    for ancestor in anchor.parents:
        if not isinstance(ancestor, Tag):
            continue
        path_nodes.append(ancestor)
        if ancestor is scope or len(path_nodes) >= 10:
            break
    location["dom_path"] = [
        {"tag": node.name,
         **({"id": str(node.get("id"))[:120]} if node.get("id") else {}),
         **({"classes": [str(value)[:80] for value in node.get("class", [])[:8]]}
            if node.get("class") else {})}
        for node in path_nodes
    ]

    # A small sibling-link group supplies structural context for icon-only or
    # label-only navigation links without importing unrelated page content.
    group = anchor.find_parent(["ul", "ol", "dl", "nav"])
    if group is not None and len(pieces) < 3 and "list_item_context" not in kinds:
        parent_item = anchor.find_parent("li")
        ancestor_item = parent_item.find_parent("li") if parent_item else None
        if ancestor_item is not None:
            local_ancestor = BeautifulSoup(str(ancestor_item), "html.parser").find("li")
            if local_ancestor is not None:
                for nested in local_ancestor.select("ul,ol"):
                    nested.decompose()
            add(local_ancestor.get_text(" ", strip=True) if local_ancestor else "", "parent_list_label", 200)
        candidates = group.find_all("li", recursive=False) if group.name in {"ul", "ol"} else []
        labels = []
        for item in candidates:
            if item is parent_item:
                continue
            text = normalize(item.get_text(" ", strip=True))
            if text and text.casefold() != normalize(label).casefold():
                labels.append(text[:160])
            if len(labels) == 3:
                break
        if labels:
            add(" | ".join(labels), "sibling_link_group", 480)
            location["group_tag"] = group.name
            location["group_item_count"] = len(candidates)

    if not pieces:
        return None, None, location or None
    primary = kinds[0] if kinds[0] in {"li", "tr", "dt", "dd", "p", "h1", "h2", "h3", "h4", "h5", "h6"} else "+".join(dict.fromkeys(kinds))
    return " | ".join(pieces)[:1000], primary, location or None

def _table_rows(table):
    # Sparse rectangles, one per physical cell. Never expand spans into copies.
    trs = [tr for tr in table.select("tr") if tr.find_parent("table") is table]
    merged = table.find(attrs={"rowspan": True}) or table.find(attrs={"colspan": True})
    occupied = {}
    for y, tr in enumerate(trs):
        nodes = tr.find_all(["th", "td"], recursive=False)
        cells = [normalize(c.get_text(" ", strip=True)) for c in nodes]
        if not merged and not any(cells):
            continue
        row = {"header": any(c.name == "th" for c in nodes), "cells": cells}
        if merged:
            row["layout"] = []
            x = 0
            for node in nodes:
                def span(key):
                    raw = node.get(key, "").strip()
                    return int(raw) if re.fullmatch(r"[1-9][0-9]?", raw) else 1
                height = min(span("rowspan"), len(trs)-y)
                width = span("colspan")
                while occupied.get(x, 0) > y:
                    x += 1
                for col in range(x, x+width):
                    if occupied.get(col, 0) > y:
                        width = col-x
                        break
                    if height > 1:
                        occupied[col] = y+height
                row["layout"].append({"row": y, "column": x, "rowspan": height,
                                      "colspan": width, "header": node.name == "th"})
                x += width
        yield row, nodes


class _ParsedHTML(dict):
    """Keep index-only prose out of serialized page and link evidence."""
    index_text: str


def _embedded_public_documents(root, body_hash: str, max_text: int | None, reviewed_display_selectors=()) -> list[dict]:
    """Project complete escaped document fragments from visible DOM text.

    This is inert extraction, not execution or navigation. The original DOM and
    link inventory remain intact; links in the derived fragment confer no
    authority. Reject code examples, hidden text, and interactive/active markup.
    """
    docs=[]
    structural={"div","article","section","table","p"}
    excluded={"code","pre","script","style","noscript","template","textarea","input"}
    active={"script","style","noscript","template","form","input","button","textarea",
            "select","iframe","object","embed","link","meta","svg","math","video","audio"}
    reviewed={}
    for selector in reviewed_display_selectors:
        for component in root.select(selector):
            if component.name=="a-unsafe-html":
                reviewed[id(component)]=selector
    for node in root.find_all(string=True):
        if not isinstance(node,NavigableString) or isinstance(node,Comment):
            continue
        selected=None
        blocked=False
        for parent in node.parents:
            if not isinstance(parent,Tag):
                continue
            if parent.name in excluded:
                blocked=True;break
            hidden=(parent.has_attr("hidden") or parent.get("aria-hidden")=="true"
                    or re.search(r"(?:display\s*:\s*none|visibility\s*:\s*hidden)",str(parent.get("style","")),re.I))
            if hidden:
                # Explicitly reviewed public APEX display component only; an
                # unrelated hidden ancestor is still excluded. Never use inputs.
                if id(parent) in reviewed and parent.name=="a-unsafe-html" and selected is None:
                    selected=reviewed[id(parent)]
                else:
                    blocked=True;break
        if blocked:
            continue
        literal=str(node).strip()
        start=re.match(r"<(div|article|section|table|p)(?:\s|>)",literal,re.I)
        if not start or not re.search(r"</(?:div|article|section|table|p)>\s*$",literal,re.I):
            continue
        fragment=BeautifulSoup(literal,"html.parser")
        top=[child for child in fragment.contents if not (isinstance(child,NavigableString) and not str(child).strip())]
        if any(not isinstance(child,Tag) or child.name not in structural for child in top):
            continue
        if fragment.find(list(active)):
            continue
        paragraphs=[normalize(x.get_text(" ",strip=True)) for x in fragment.select("p")]
        paragraphs=[x for x in paragraphs if x]
        tables=[{"rows":[row for row,_ in _table_rows(table)]} for table in fragment.select("table")]
        tables=[t for t in tables if t["rows"]]
        if not tables and len(paragraphs)<2:
            continue
        visible=normalize(fragment.get_text(" ",strip=True))
        if not visible:
            continue
        docs.append({"source_body_sha256":body_hash,
            "fragment_sha256":sha256(literal.encode("utf-8")).hexdigest(),
            "projection":"reviewed_public_display_escaped_html" if selected else "inert_visible_escaped_html",
            **({"reviewed_display_selector":selected} if selected else {}),
            "text":visible[:max_text],"paragraphs":paragraphs,"tables":tables,
            "truncated":max_text is not None and len(visible)>max_text,
            "network_authority":False})
    return docs


def parse_html(raw: bytes, *, url: str, allowed_domains, max_text: int | None = 40000,
               content_root_selector: str | None = None,
               remove_selectors: tuple[str, ...] = ("script", "style", "noscript", "template"),
               extraction_rule_id: str | None = None, source_encoding: str | None = None,
               reviewed_display_selectors: tuple[str, ...] = ()) -> dict:
    """Extract common visible HTML text, lists, tables, links and contact data.

    Bank adapters may select an observed content root and add controls to remove;
    selectors remain adapter configuration and no links are fetched here.
    """
    soup=BeautifulSoup(raw,"html.parser",from_encoding=source_encoding)
    structured=[]
    for script in soup.select('script[type="application/ld+json"]')[:50]:
        try: structured.append(parse_structured_json(script.string.encode('utf-8') if script.string else script.get_text().encode('utf-8'),max_bytes=250_000,max_nodes=2000))
        except (ValueError,UnicodeError): continue
    title=normalize(soup.title.get_text(" ",strip=True)) if soup.title else ""
    warnings=[]
    if content_root_selector:
        try: root=soup.select_one(content_root_selector)
        except soupsieve.SelectorSyntaxError:
            root=None; warnings.append("content_root_selector_invalid")
        if root is None:
            if not warnings: warnings.append("content_root_selector_not_matched")
            root=soup.new_tag("_empty_content")
    else:
        root=soup.find("main") or soup.find(id="main") or soup.find("article") or soup.body or soup
    selected_removals=[];invalid_removal=False
    for selector in remove_selectors:
        try:
            soupsieve.compile(selector)
            selected_removals.append((selector,root.select(selector)))
        except (soupsieve.SelectorSyntaxError,TypeError):
            invalid_removal=True
    # Keep an untouched DOM for link evidence. Content-root and removal rules
    # may shape extracted prose, but must never erase the link inventory.
    link_soup=BeautifulSoup(raw,"html.parser",from_encoding=source_encoding)
    selected_root_missing=False
    if content_root_selector:
        try:link_root=link_soup.select_one(content_root_selector)
        except soupsieve.SelectorSyntaxError:link_root=None
        selected_root_missing=link_root is None
    else:
        link_root=link_soup.find("main") or link_soup.find(id="main") or link_soup.find("article") or link_soup.body or link_soup
    if link_root is None:link_root=link_soup
    link_selected_removals=[]
    if not invalid_removal:
        for selector in remove_selectors:
            try:link_selected_removals.append((selector,link_root.select(selector)))
            except (soupsieve.SelectorSyntaxError,TypeError):pass
    raw_anchors=link_soup.select("a[href]")
    removal_counts=[]
    if invalid_removal:
        warnings.append("content_removal_selector_invalid; removals_skipped")
    else:
        for selector,nodes in selected_removals:
            removal_counts.append({"selector":selector,"matched_nodes":len(nodes)})
            for node in nodes: node.decompose()
    visible_text=normalize(root.get_text(" ",strip=True))
    text=visible_text[:max_text]
    truncated_chars=len(visible_text)-len(text)
    heading_nodes=[x for x in root.select("h1,h2,h3,h4") if normalize(x.get_text(" ",strip=True))]
    headings=[normalize(x.get_text(" ",strip=True)) for x in heading_nodes]
    heading_rows=[{"level":int(x.name[1]),"text":normalize(x.get_text(" ",strip=True))} for x in heading_nodes]
    links=[]; external=[]; invalid_links=[]; link_occurrences=[]
    body_hash=sha256(raw).hexdigest()
    root_node=link_root
    for index,a in enumerate(raw_anchors):
        raw_href=a.get("href")
        label_raw=a.get_text(" ",strip=True)
        label=normalize(label_raw)[:300]
        raw_context,context_type,context_location=_link_local_context(a,label)
        in_selected_root=(not selected_root_missing) and (a is root_node or root_node in a.parents)
        removal_selector=None
        if not invalid_removal:
            for selector,nodes in link_selected_removals:
                if any(node is a or node in a.parents for node in nodes):
                    removal_selector=selector;break
        hidden=any(isinstance(parent,Tag) and (parent.has_attr("hidden") or parent.get("aria-hidden")=="true" or parent.name in {"script","style","noscript","template"}) for parent in [a,*a.parents])
        raw_url=raw_href if isinstance(raw_href,str) else ""
        reported_href=raw_url
        try:
            resolved=urljoin(url,raw_url);parsed=urlsplit(resolved)
            if not raw_url.strip():reason="empty_href"
            elif raw_url.strip().startswith("#"):reason="fragment_only"
            elif parsed.scheme not in {"http","https"}:reason="unsupported_scheme"
            elif not parsed.hostname:reason="missing_host"
            elif parsed.username or parsed.password:
                host=f"[{parsed.hostname}]" if ":" in parsed.hostname else parsed.hostname
                try:
                    if parsed.port is not None:host+=f":{parsed.port}"
                except ValueError:pass
                reported_href=parsed._replace(netloc=f"[REDACTED]@{host}").geturl()
                reason="credentials_in_url"
            else:reason=None
        except ValueError:
            resolved=None;parsed=None;reason="malformed_url"
        occurrence={"occurrence_id":sha256(f"{body_hash}\0{index}\0{raw_url}".encode()).hexdigest()[:24],
            "href_raw":reported_href,"label_raw":label_raw,"text":label or None,
            "context":raw_context,"context_type":context_type,"context_location":context_location,
            "context_missing_reason":"no_local_nonlabel_context" if raw_context is None else None,
            "scope":"selected_root" if in_selected_root else "outside_selected_root",
            "visibility_status":"hidden_or_nonvisible_markup" if hidden else "source_markup_observed",
            "excluded_by_selector":removal_selector,"source_body_sha256":body_hash}
        if reason:
            invalid_links.append({**occurrence,"reason":reason})
            link_occurrences.append({**occurrence,"url":None,"classification":"invalid","reason":reason})
            continue
        resolved_no_fragment=parsed._replace(fragment="").geturl();parsed=urlsplit(resolved_no_fragment)
        row={**occurrence,"url":resolved_no_fragment,"fragment_removed":bool(urlsplit(resolved).fragment)}
        allowed=(parsed.scheme=="https" and parsed.hostname in allowed_domains and not parsed.username
                 and not parsed.password and parsed.port in (None,443))
        if allowed:
            links.append(row);link_occurrences.append({**row,"classification":"internal_allowed"})
        else:
            external_row={**row,"destination_fetched":False,"identity_status":"unverified_external_reference",
                          "not_fetched_reason":"destination_not_implicitly_authorized"}
            external.append(external_row);link_occurrences.append({**external_row,"classification":"external_or_unapproved"})
    tables=[];key_values=[];lists=[]
    for table in root.select("table"):
        rows=[]
        for row,nodes in _table_rows(table):
            rows.append(row)
            cells=row["cells"]
            if cells and nodes[0].name=="th" and all(c.name=="td" for c in nodes[1:]) and cells[0] and any(cells[1:]):
                key_values.append({"label":cells[0],"value":" ".join(x for x in cells[1:] if x),"evidence_type":"table_header_value"})
        if rows: tables.append({"rows":rows})
    for node in root.select("dl"):
        terms=node.find_all("dt",recursive=False);values=node.find_all("dd",recursive=False)
        for term,value in zip(terms,values):
            label=normalize(term.get_text(" ",strip=True));item=normalize(value.get_text(" ",strip=True))
            if label and item:key_values.append({"label":label,"value":item,"evidence_type":"definition_list"})
    for node in root.select("ul,ol"):
        if node.find_parent(["ul","ol"]) is not None:continue
        items=[normalize(li.get_text(" ",strip=True)) for li in node.find_all("li",recursive=False)]
        items=[item for item in items if item]
        if items:lists.append({"ordered":node.name=="ol","items":items})
    contact_html=str(root).encode("utf-8") if content_root_selector or remove_selectors != ("script", "style", "noscript", "template") else raw
    parsed = _ParsedHTML({"title":title or None,"text":text,"headings":headings,"heading_rows":heading_rows,
            "links":links,"external_references":external,"link_occurrences":link_occurrences,
            "invalid_links":invalid_links,"tables":tables,"lists":lists,
            "key_values":key_values,"structured_data":structured,"contact_channels":parse_contact_channels(contact_html),
            "truncated":truncated_chars>0,
            "extraction_status":"partial" if warnings else "complete","extraction_warnings":warnings,
            "extraction_rule_id":extraction_rule_id,"content_root_selector":content_root_selector,
            "remove_selectors":list(remove_selectors),
            "removal_report":{"selectors":removal_counts,"invalid_selector_present":invalid_removal,
                "link_occurrence_count":len(link_occurrences),"invalid_link_count":len(invalid_links),
                "truncated_text_characters":truncated_chars}})
    embedded=_embedded_public_documents(root,body_hash,max_text,reviewed_display_selectors)
    if embedded:
        parsed["embedded_documents"]=embedded
    for node in root.select('nav, footer, [role="navigation"], [role="menu"], [role="contentinfo"], .menu, .navbar, .footer, [class*="-menu"], [class*="menu-"]'):
        node.decompose()
    parsed.index_text = normalize(root.get_text(" ",strip=True))[:max_text]
    return parsed

def _persian_month_names():
    words=("0641 0631 0648 0631 062f 06cc 0646","0627 0631 062f 06cc 0628 0647 0634 062a",
           "062e 0631 062f 0627 062f","062a 06cc 0631","0645 0631 062f 0627 062f",
           "0634 0647 0631 06cc 0648 0631","0645 0647 0631","0622 0628 0627 0646",
           "0622 0630 0631","062f 06cc","0628 0647 0645 0646","0627 0633 0641 0646 062f")
    return {"".join(chr(int(part,16)) for part in word.split()):index
            for index,word in enumerate(words,start=1)}


_PERSIAN_MONTHS=_persian_month_names()
_ENGLISH_MONTHS={name.casefold():index for index,name in enumerate(
    ("January","February","March","April","May","June","July","August","September","October","November","December"),start=1)}


def _jalali_to_gregorian(year: int, month: int, day: int):
    from datetime import date
    if not 1<=month<=12 or not 1<=day<=(31 if month<=6 else 30 if month<=11 else 30):
        return None
    leap=year%33 in {1,5,9,13,17,22,26,30}
    if month==12 and day==30 and not leap:return None
    jy=year+1595
    days=-355668+365*jy+(jy//33)*8+((jy%33+3)//4)+day
    days+=(month-1)*31 if month<7 else (month-7)*30+186
    gy=400*(days//146097);days%=146097
    if days>36524:
        gy+=100*((days-1)//36524);days=(days-1)%36524
        if days>=365:days+=1
    gy+=4*(days//1461);days%=1461
    if days>365:
        gy+=(days-1)//365;days=(days-1)%365
    gd=days+1
    leap_greg=(gy%4==0 and (gy%100!=0 or gy%400==0))
    month_days=[0,31,29 if leap_greg else 28,31,30,31,30,31,31,30,31,30,31]
    gm=1
    while gm<=12 and gd>month_days[gm]:
        gd-=month_days[gm];gm+=1
    try:return date(gy,gm,gd)
    except ValueError:return None


def parse_public_date(value: str | None):
    """Parse Gregorian, numeric Jalali, or Persian/English month-name dates."""
    from datetime import date
    if not value:return None
    text=normalize(value).casefold()
    match=re.search(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)",text)
    if match:
        year,month,day=map(int,match.groups())
        return _jalali_to_gregorian(year,month,day) if 1300<=year<1600 else _valid_gregorian(year,month,day)
    match=re.search(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?!\d)",text)
    if match:
        day,month,year=map(int,match.groups())
        return _jalali_to_gregorian(year,month,day) if 1300<=year<1600 else _valid_gregorian(year,month,day)
    match=re.search(r"(?<!\d)(\d{1,2})\s+([\w]+)\s+(\d{4})(?!\d)",text,re.UNICODE)
    if match:
        day,word,year=int(match.group(1)),match.group(2),int(match.group(3))
        month=_PERSIAN_MONTHS.get(word)
        if month:return _jalali_to_gregorian(year,month,day)
        month=_ENGLISH_MONTHS.get(word)
        if month:return _valid_gregorian(year,month,day)
    match=re.search(r"(?<!\d)(\d{4})\s+([\w]+)\s+(\d{1,2})(?!\d)",text,re.UNICODE)
    if match:
        year,word,day=int(match.group(1)),match.group(2),int(match.group(3))
        month=_PERSIAN_MONTHS.get(word)
        if month:return _jalali_to_gregorian(year,month,day)
        month=_ENGLISH_MONTHS.get(word)
        if month:return _valid_gregorian(year,month,day)
    return None


def _valid_gregorian(year: int, month: int, day: int):
    from datetime import date
    try:return date(year,month,day)
    except ValueError:return None


def sort_public_news(items: list[dict]) -> list[dict]:
    """Return public news cards newest first using their verified ISO date."""
    return sorted(items, key=lambda item: item.get("published_date") or "", reverse=True)


def parse_public_news(raw: bytes, *, url: str, profile, source_sha256: str,
                      observed_at: str, limit: int | None=None) -> list[dict]:
    """Extract only article/card structures with title, official link, and optional observed date."""
    soup=BeautifulSoup(raw,"html.parser")
    item_selector=profile.selectors.get("news_item")
    title_selector=profile.selectors.get("news_title")
    date_selector=profile.selectors.get("news_date")
    summary_selector=profile.selectors.get("news_summary")
    news_path_prefix=profile.selectors.get("news_path_prefix")
    if item_selector:
        try:nodes=soup.select(item_selector)
        except Exception as exc:raise ValueError("invalid_news_item_selector") from exc
    else:nodes=soup.select("article,[itemtype*=NewsArticle],[data-news-item]")
    output=[];seen=set()
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("invalid_delivery_limit")
    for node in nodes if limit is None else nodes[:limit]:
        title_node=node.select_one(title_selector) if title_selector else None
        # A configured news title selector is an explicit content contract.
        # An unmatched card is not a news article; do not broaden it to arbitrary links.
        if title_selector and title_node is None:continue
        if title_node is None:title_node=node.select_one("h1,h2,h3,h4,[itemprop=headline]")
        if title_node is None:title_node=node.select_one("a[href]")
        anchor=title_node if title_node and title_node.name=="a" else (title_node.find("a",href=True) if title_node else None)
        if anchor is None:anchor=node.find("a",href=True)
        if anchor is None:continue
        target=safe_link(url,anchor.get("href"),profile.official_domains)
        title=normalize((title_node or anchor).get_text(" ",strip=True))
        if not target or not title:continue
        if news_path_prefix and not urlsplit(target).path.startswith(news_path_prefix):continue
        date_node=node.select_one(date_selector) if date_selector else None
        if date_node is None:date_node=node.select_one("time[datetime],time,[itemprop=datePublished],[itemprop=dateModified]")
        date_text=(date_node.get("datetime") or date_node.get("content") or date_node.get_text(" ",strip=True)) if date_node else ""
        published=parse_public_date(date_text)
        if published is None and not date_selector:
            text=normalize(node.get_text(" ",strip=True))
            for candidate in re.finditer(r"(?<!\d)(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4}|\d{1,2}\s+[\w]+\s+\d{4})(?!\d)",text,re.UNICODE):
                published=parse_public_date(candidate.group(0))
                if published:
                    date_text=candidate.group(0);break
        summary_node=node.select_one(summary_selector) if summary_selector else node.select_one("[itemprop=description],p")
        summary=normalize(summary_node.get_text(" ",strip=True)) if summary_node else ""
        if not summary:
            summary=normalize(node.get_text(" ",strip=True))
        key=target
        if key in seen:continue
        seen.add(key)
        output.append({"title":title,"url":target,"summary":summary[:1000] or None,
                       "published_date":published.isoformat() if published else None,
                       "date_source_text":date_text or None,"source_url":url,
                       "source_sha256":source_sha256,"observed_at":observed_at,
                       "date_verified":published is not None})
    return output


def parse_sitemap_xml(raw: bytes, *, base_url: str, allowed_domains, limit: int=1000) -> list[str]:
    if len(raw)>10_000_000: raise ValueError("sitemap_too_large")
    root=ElementTree.fromstring(raw); urls=[]
    for element in root.iter():
        if element.tag.rsplit("}",1)[-1].lower()=="loc" and element.text:
            value=element.text.strip()
            if safe_link(base_url,value,allowed_domains): urls.append(value)
            if len(urls)>=limit: break
    return list(dict.fromkeys(urls))

def parse_service_cards(raw: bytes, *, url: str, profile: BankProfile, source_sha256: str, observed_at: str) -> list[dict]:
    selector=profile.selectors.get("service_card")
    if not selector: return []
    soup=BeautifulSoup(raw,"html.parser"); out=[]
    try: cards=soup.select(selector)
    except Exception as exc: raise ValueError("invalid_service_card_selector") from exc
    title_selector=profile.selectors.get("service_title")
    link_selector=profile.selectors.get("service_link")
    for card in cards:
        try:
            title_node=card.select_one(title_selector) if title_selector else card
            link_node=card.select_one(link_selector) if link_selector else (card if card.name=="a" else card.select_one("a[href]"))
        except Exception as exc: raise ValueError("invalid_service_item_selector") from exc
        title=normalize(title_node.get_text(" ",strip=True)) if title_node else ""
        item_url=safe_link(url,link_node.get("href") if link_node else None,set(profile.official_domains))
        if not title or not item_url: continue
        sid=entity_id(profile.bank_id,"service",item_url)
        out.append({"service_id":sid,"title":title,"service_type":"unclassified","classification_status":"unclassified",
                    "category_id":None,"category_ids":[],"source_url":url,
                    "source_sha256":source_sha256,"observed_at":observed_at,"url":item_url})
    # Keep repeated cards for the same service: each card can carry distinct
    # source evidence or category context. The registry/adapter deduplicates the
    # service entity while preserving all evidenced relations.
    return out

def parse_public_sections(raw: bytes, *, url: str, profile: BankProfile, source_sha256: str, observed_at: str) -> dict:
    parsed=parse_html(raw,url=url,allowed_domains=profile.official_domains)
    soup=BeautifulSoup(raw,"html.parser"); sections=[]
    for node in soup.select("main section, main article, #main section, #main article"):
        heading=node.find(["h1","h2","h3","h4"])
        body=parse_html(str(node).encode("utf-8"),url=url,allowed_domains=profile.official_domains)
        if heading or body["text"]:
            sections.append({"heading":normalize(heading.get_text(" ",strip=True)) if heading else None,"text":body["text"],
                             "headings":body["headings"],"tables":body["tables"],"links":body["links"],
                             "evidence":{"source_url":url,"source_sha256":source_sha256,"observed_at":observed_at}})
    if not sections and parsed["text"]:
        sections=[{"heading":None,"text":parsed["text"],"headings":parsed["headings"],"tables":parsed["tables"],"links":parsed["links"],
                   "evidence":{"source_url":url,"source_sha256":source_sha256,"observed_at":observed_at}}]
    return {"title":parsed["title"],"sections":sections,"source_url":url,"source_sha256":source_sha256,
            "observed_at":observed_at,"completeness":"observed_structure_only"}

def parse_faq(raw: bytes, *, url: str, profile: BankProfile, source_sha256: str, observed_at: str) -> list[dict]:
    soup=BeautifulSoup(raw,"html.parser"); item_sel=profile.selectors.get("faq_item"); q_sel=profile.selectors.get("faq_question"); a_sel=profile.selectors.get("faq_answer")
    if item_sel:
        try: items=soup.select(item_sel)
        except Exception as exc: raise ValueError("invalid_faq_selector") from exc
    else: items=[]
    pairs=[]
    for item in items:
        q=item.select_one(q_sel) if q_sel else item.find(["h2","h3","h4","dt"])
        a=item.select_one(a_sel) if a_sel else item.find(["p","dd"])
        question=normalize(q.get_text(" ",strip=True)) if q else ""
        answer=normalize(a.get_text(" ",strip=True)) if a else ""
        if question and answer: pairs.append((question,answer))
    if not pairs:
        for dt in soup.select("dt"):
            dd=dt.find_next_sibling("dd")
            if dd:
                q=normalize(dt.get_text(" ",strip=True)); a=normalize(dd.get_text(" ",strip=True))
                if q and a:pairs.append((q,a))
    return [{"faq_id":entity_id(profile.bank_id,"faq",url+"#"+str(i)),"question":q,"answer":a,
             "source_url":url,"source_sha256":source_sha256,"observed_at":observed_at} for i,(q,a) in enumerate(pairs)]

def parse_rss(raw: bytes, *, feed_url: str, profile: BankProfile, source_sha256: str, observed_at: str, limit: int) -> list[dict]:
    if type(limit) is not int or limit < 1: raise ValueError("invalid_delivery_limit")
    if len(raw)>profile.runtime.max_response_bytes: raise ValueError("feed_too_large")
    root=ElementTree.fromstring(raw); items=[]
    def child_text(node, names):
        for child in node:
            if child.tag.rsplit("}",1)[-1].lower() in names:
                if child.tag.rsplit("}",1)[-1].lower()=="link" and child.get("href"):return child.get("href")
                return normalize("".join(child.itertext()))
        return None
    for node in root.iter():
        if node.tag.rsplit("}",1)[-1].lower() not in {"item","entry"}:continue
        title=child_text(node,{"title"}); link=child_text(node,{"link"}); summary=child_text(node,{"description","summary","content"}); date=child_text(node,{"pubdate","published","updated","date"})
        if title or link:
            items.append({"title":title,"url":safe_link(feed_url,link,set(profile.official_domains)) if link else None,
                          "summary":summary,"published_at":date,"source_url":feed_url,"source_sha256":source_sha256,"observed_at":observed_at})
        if len(items)>=limit:break
    return items

# PDFium is not thread-safe, including across different documents.
_pdfium_lock = Lock()
_unmapped = re.compile(r"/(?:[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]{0,16}uni[0-9A-Fa-f]{4,}|g\d+\b)")


def _numbered_glyph_entries(font, differences):
    """Match subset glyph IDs only when every declared advance agrees."""
    from importlib.resources import files

    name = font.get("/BaseFont")
    if ("/ToUnicode" in font or font.get("/Subtype") != "/Type1"
            or not re.fullmatch(r"/(?:[A-Z]{6}\+)?BMitraBold", str(name))):
        return []
    descriptor = font.get("/FontDescriptor")
    if not descriptor or descriptor.get_object().get("/FontName") != name:
        return []
    first, last = font.get("/FirstChar"), font.get("/LastChar")
    if not (isinstance(first, int) and isinstance(last, int) and 0 <= first <= last <= 255):
        return []
    widths = font["/Widths"] if "/Widths" in font else []
    if not isinstance(widths, list) or len(widths) != last-first+1:
        return []
    ref = json.loads(files(__package__).joinpath("data", "bmitra-bold-201.json").read_bytes())
    if descriptor.get_object().get("/FontBBox") != ref["bbox"]:
        return []
    entries = {}
    code = None
    for glyph in differences:
        if isinstance(glyph, int):
            code = glyph
            continue
        match = re.fullmatch(r"/g([0-9]{1,3})", str(glyph))
        if not match or code is None or not first <= code <= last or code in entries:
            return []
        mapping = ref["glyphs"].get(match[1])
        if not mapping or mapping[0] != widths[code-first]:
            return []
        entries[code] = f"<{code:02X}> <{mapping[1]}>"
        code += 1
    return list(entries.values()) if len(entries) == len(widths) else []


# Calibri Bold 6.23 contextual forms verified with HarfBuzz (fa).
# GID -> component GIDs, SHA-256 of parent and component glyf records, Unicode.
_RTL_OUTLINES = {
    5623: ((4753, 6292), "70d67af76159abdb9eaf2fd51ad892638474029c7bd9492669267772d803e313", "0628"),
    5915: ((5907,), "8a2648e4a9dd1d73e2b989656cd187bcc1a18469a7fc26968deee5d4865737e2", "06A9"),
    5678: ((4774, 6293), "86f90bac164b12e15fedff081278ca54fd3a3bc570c16c1579d7e097c58ec11b", "06CC"),
}


def _identity_cmap(font):
    """Repair explicit replacement entries only under a proven code=CID=GID mapping."""
    import struct

    if font.get("/Encoding") != "/Identity-H" or "/ToUnicode" not in font:
        return None
    original = font["/ToUnicode"].get_data()
    if b"<FFFD>" not in original.upper():
        return None
    try:
        cid = font["/DescendantFonts"][0].get_object()
        if cid.get("/Subtype") != "/CIDFontType2" or cid.get("/CIDToGIDMap") != "/Identity":
            return None
        data = memoryview(cid["/FontDescriptor"]["/FontFile2"].get_data())
        version, count = struct.unpack_from(">IH", data)
        if version != 0x10000 or count > 256:
            return None
        tables = {}
        for i in range(count):
            tag, offset, size = struct.unpack_from(">4s4xII", data, 12+16*i)
            if offset+size > len(data) or tag in tables:
                return None
            tables[tag] = data[offset:offset+size]
        if struct.unpack_from(">h", tables[b"head"], 50)[0] != 1:
            return None
        loca, glyf = tables[b"loca"], tables[b"glyf"]
        verified = {}
        for gid, (components, expected, value) in _RTL_OUTLINES.items():
            if (gid+2)*4 > len(loca):
                continue
            digest = sha256()
            for index in (gid, *components):
                start, end = struct.unpack_from(">II", loca, 4*index)
                if not 0 <= start < end <= len(glyf):
                    break
                digest.update(glyf[start:end])
            else:
                if digest.hexdigest() == expected:
                    verified[gid] = value.encode("ascii")
    except (KeyError, IndexError, TypeError, AttributeError, struct.error):
        return None

    def repair(block):
        def replace(pair):
            value = verified.get(int(pair[2], 16))
            return pair[0] if not value else pair[1] + value + b">"
        return re.sub(rb"(<([0-9a-f]{4})>\s*<)fffd>", replace, block[0], flags=re.I)

    adjusted = re.sub(rb"beginbfchar\b.*?\bendbfchar", repair, original, flags=re.S)
    return adjusted if adjusted != original else None


def _pdfium_cmap(font):
    """Supply Unicode only for fonts with explicit glyph evidence."""
    if font.get("/Subtype") == "/Type0":
        return _identity_cmap(font)
    encoding = font.get("/Encoding")
    if font.get("/Subtype") not in ("/Type1", "/TrueType") or not encoding:
        return None
    encoding = encoding.get_object()
    if not isinstance(encoding, dict):
        return None
    code = None
    entries = []
    ligatures = {}
    for name in encoding.get("/Differences", []):
        if isinstance(name, int):
            code = name
            continue
        if code is None or not 0 <= code <= 255:
            return None
        match = re.fullmatch(r"/uni((?:[0-9A-Fa-f]{4}){1,8})(?:\..*)?", str(name))
        if match:
            value = match[1].upper()
            units = re.findall("....", value)
            # PDFium reverses the entire RTL run, including letters inside a
            # single glyph. Preorder only explicitly named RTL ligatures.
            if len(units) > 1 and all(unicodedata.bidirectional(chr(int(u,16))) == "AL" for u in units):
                visual = "".join(reversed(units))
                ligatures[value.encode()] = visual.encode()
                value = visual
            entries.append(f"<{code:02X}> <{value}>")
        code += 1
    if "/ToUnicode" in font:
        if not ligatures:
            return None
        original = font["/ToUnicode"].get_data()
        # One-byte source codes: only a destination can be this long.
        def reorder(match):
            return b"<" + ligatures.get(match[1].upper(), match[1]) + b">"
        adjusted = re.sub(rb"<([0-9A-Fa-f]{8,32})>", reorder, original)
        return adjusted if adjusted != original else None
    if not entries:
        entries = _numbered_glyph_entries(font, encoding.get("/Differences", []))
    if not entries:
        return None
    lines = ["begincmap", "/CMapType 2 def", "1 begincodespacerange",
             "<00> <FF>", "endcodespacerange"]
    for i in range(0, len(entries), 100):
        block = entries[i:i+100]
        lines.extend([f"{len(block)} beginbfchar", *block, "endbfchar"])
    return "\n".join([*lines, "endcmap"]).encode("ascii")


def _pdfium_pages(reader, indices):
    """Create an in-memory extraction copy without mutating source evidence."""
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject

    writer = PdfWriter()
    seen = set()
    for index in indices:
        page = writer.add_page(reader.pages[index])
        resources = page.get("/Resources")
        if not resources:
            continue
        fonts = resources.get_object().get("/Font")
        if not fonts:
            continue
        for ref in fonts.get_object().values():
            font = ref.get_object()
            if id(font) in seen:
                continue
            seen.add(id(font))
            cmap = _pdfium_cmap(font)
            if cmap:
                stream = DecodedStreamObject()
                stream.set_data(cmap)
                font[NameObject("/ToUnicode")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def _pdf_text(reader, raw, start, end):
    pages = [reader.pages[i].extract_text() or "" for i in range(start, end)]
    broken = [i for i, text in enumerate(pages) if _unmapped.search(text)]
    warnings = []
    if broken:
        import pypdfium2 as pdfium
        from contextlib import closing
        from pypdf.errors import PdfReadError
        indices = [start+i for i in broken]
        try:
            prepared = _pdfium_pages(reader, indices)
            indices = range(len(broken))
        except (PdfReadError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            prepared = raw
        try:
            with _pdfium_lock, closing(pdfium.PdfDocument(prepared)) as doc:
                for i, index in zip(broken, indices):
                    with closing(doc[index]) as page, closing(page.get_textpage()) as layer:
                        # PDFium resolves visual RTL runs. Fold Arabic presentation forms.
                        text = unicodedata.normalize("NFKC", layer.get_text_bounded())
                        text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "\ufffd", text.replace("\r\n","\n"))
                        pages[i] = text if not _unmapped.search(text) else ""
        except pdfium.PdfiumError:
            for i in broken:
                if _unmapped.search(pages[i]):
                    pages[i] = ""
        if any(not pages[i].strip() or "\ufffd" in pages[i] for i in broken):
            warnings.append("pdf_font_mapping_uncertain")
    # A nonempty selectable text layer is not necessarily the document text:
    # some scanned publications contain only a website watermark and image(s).
    # Never claim OCR or accept an incomplete strict document on that basis.
    for i, text in enumerate(pages):
        layer=text.strip()
        if layer and not all(re.fullmatch(r"(?:https?://|www\.)[^\s]+", token,re.I)
                             for token in layer.split()):
            continue
        resources=reader.pages[start+i].get("/Resources")
        if resources is None:
            continue
        xobjects=resources.get_object().get("/XObject")
        if xobjects is None:
            continue
        if any(obj.get_object().get("/Subtype")=="/Image" for obj in xobjects.get_object().values()):
            warnings.append("pdf_image_text_layer_requires_visual_or_ocr")
            break
    if not any(text.strip() for text in pages):
        warnings.append("pdf_text_unavailable")
    return "\n".join(pages), warnings


def _docx_body(raw, *, max_chars, max_records, max_expanded_bytes):
    """Existing document consumer's Word SDK path: body paragraphs/tables only."""
    import zipfile
    from .read_codec import safe_xml
    if (type(max_records) is not int or max_records <= 0 or
            type(max_chars) is not int or max_chars <= 0 or
            type(max_expanded_bytes) is not int or max_expanded_bytes <= 0):
        raise ValueError("invalid_docx_consumer_bounds")
    try:
        # Validate archive structure and total expansion before the SDK opens it.
        # The approved R2 native envelope covers actual SDK allocation lifetime.
        with zipfile.ZipFile(BytesIO(raw)) as archive:
            names=archive.namelist()
            info=archive.infolist()
            if (len(names)!=len(set(names)) or
                    sum(x.file_size for x in info)>max_expanded_bytes or
                    any(x.flag_bits & 1 for x in info) or
                    any(n.startswith(("/", "\\")) or "\\" in n or
                        ".." in n.split("/") or re.match(r"[A-Za-z]:",n) or
                        n.lower().endswith("vbaproject.bin") or
                        n.lower().startswith(("word/activex/","word/embeddings/"))
                        for n in names) or
                    not {"[Content_Types].xml","_rels/.rels","word/document.xml"}.issubset(names)):
                raise ValueError("docx_archive_unsafe")
            types=safe_xml(archive.read("[Content_Types].xml"))
            expected="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
            if ([x.get("ContentType") for x in types if x.get("PartName")=="/word/document.xml"]!=[expected] or
                    any("macroenabled" in x.get("ContentType","").lower() for x in types)):
                raise ValueError("docx_document_type_mismatch")
            # Validate XML with the existing DTD/entity/XInclude guards.
            for name in names:
                if not name.lower().endswith((".xml",".rels")):continue
                root=safe_xml(archive.read(name))
                if name.lower().endswith(".rels"):
                    # python-docx's PackageReader skips external parts, and
                    # Unmarshaller retains only their string target_ref.
                    # Hyperlink and attached-template references are inert in
                    # this body-text consumer: never open, fetch, render or
                    # deliver target references. Other external active
                    # relationships remain rejected.
                    rel_ns="http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
                    inert={rel_ns+"hyperlink",rel_ns+"attachedTemplate"}
                    if any(x.get("TargetMode","").lower()=="external" and
                           x.get("Type") not in inert for x in root):
                        raise ValueError("docx_external_active_relationship")
                if name=="word/document.xml" and any(
                        x.tag.rsplit("}",1)[-1] in ("altChunk","object","OLEObject") for x in root.iter()):
                    raise ValueError("docx_active_content")
            if archive.testzip() is not None:raise ValueError("invalid_docx")
    except (zipfile.BadZipFile, KeyError) as exc:raise ValueError("invalid_docx") from exc
    from docx import Document
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    try: document=Document(BytesIO(raw))
    except Exception as exc:raise ValueError("invalid_docx") from exc
    rows=[]
    chars=0
    def walk(container,prefix="",in_cell=False):
        nonlocal chars
        for bi,block in enumerate(container.iter_inner_content(),1):
            path=f"{prefix}{bi}"
            if isinstance(block,Paragraph):
                text=block.text
                chars+=len(text)
                if len(rows)>=max_records or chars>max_chars:
                    raise ValueError("docx_consumer_limits_exceeded")
                rows.append(dict(kind="cell_paragraph" if in_cell else "paragraph",path=path,text=text))
            elif isinstance(block,Table):
                for ri,row in enumerate(block.rows,1):
                    # Grid coordinates include omitted leading cells. Merged
                    # cells represent their occupied grid positions in order.
                    for ci,cell in enumerate(row.cells,1+row.grid_cols_before):
                        walk(cell,f"{path}/r{ri}/c{ci}/",True)
    walk(document)
    return dict(document_type="docx",blocks=rows,scope="main_document_body")


def _image_document(raw,kind,*,max_pixels):
    """Exact format-only Pillow verification+decode, not OCR or pixel analysis."""
    import warnings
    from PIL import Image,ImageFile
    expected={"png":"PNG","jpeg":"JPEG"}[kind]
    if type(max_pixels) is not int or max_pixels<=0 or ImageFile.LOAD_TRUNCATED_IMAGES:
        raise ValueError("invalid_image_consumer_bounds")
    def dimensions(image):
        width,height=image.size
        if image.format!=expected or width<=0 or height<=0:
            raise ValueError("image_type_mismatch")
        return width,height
    with warnings.catch_warnings():
        warnings.simplefilter("error",Image.DecompressionBombWarning)
        # Exact closed format selection; no TIFF, ImageMath, OCR, EXIF access
        # or arithmetic. Inspect dimensions before any pixel load.
        with Image.open(BytesIO(raw),formats=[expected]) as image:
            width,height=dimensions(image)
            frames=getattr(image,"n_frames",1)
            if type(frames) is not int or frames<=0 or width*height*frames>max_pixels:
                raise ValueError("image_consumer_limits_exceeded")
            image.verify()
        with Image.open(BytesIO(raw),formats=[expected]) as image:
            if dimensions(image)!=(width,height) or getattr(image,"n_frames",1)!=frames:
                raise ValueError("image_dimension_mismatch")
            pixels=0
            for index in range(frames):
                # APNG seek may load the previous frame; upfront total pixel
                # capacity was already checked. Recheck actual frame sizes.
                if index:image.seek(index)
                w,h=dimensions(image)
                pixels+=w*h
                if pixels>max_pixels:raise ValueError("image_consumer_limits_exceeded")
                image.load()
    return dict(document_type=kind,format=expected,width=width,height=height,
                frames=frames,size=len(raw),sha256=sha256(raw).hexdigest())


def document_url_claim(url: str) -> str | None:
    """Infer an unverified type from a filename in an observed public URL.

    Some file portals use a bare query of the form numeric-id/filename.ext
    instead of a filename in the path. Do not treat arbitrary query parameters
    or redirect URLs as filenames. The downloaded bytes still need verification.
    """
    parts = urlsplit(url)
    suffix = parts.path.rsplit(".", 1)[-1].lower() if "." in parts.path else ""
    if suffix in {"pdf", "xlsx", "csv", "txt"}:
        return suffix
    if not parts.path.endswith("/"):
        return None
    match = re.fullmatch(r"[0-9]+/[^/?#=&\\]+\.(pdf|xlsx|csv|txt)", parts.query, re.I)
    return match.group(1).lower() if match else None


def parse_document(raw: bytes, *, url: str, content_type: str, page_range: str | None=None, sheet: str | None=None,
                  max_rows: int=100, max_chars: int=12000, claimed_type: str | None=None,
                  strict_consumer: bool=False, max_columns: int | None=None,
                  max_expanded_bytes: int | None=None, max_records: int | None=None,
                  max_pixels: int | None=None) -> dict:
    mime=content_type.split(";",1)[0].strip().lower()
    if len(raw)>20_000_000: raise ValueError("document_too_large")
    # Only the manifest-selected strict read-plan consumer admits these
    # types; legacy document claims and parser behavior are unchanged.
    if strict_consumer and claimed_type in ("docx","png","jpeg"):
        from .read_extensions import DOCUMENT_MEDIA
        if mime!=DOCUMENT_MEDIA[claimed_type]:raise ValueError("document_type_mismatch")
        if claimed_type=="docx":
            return _docx_body(raw,max_chars=max_chars,max_records=max_records,
                              max_expanded_bytes=max_expanded_bytes)
        return _image_document(raw,claimed_type,max_pixels=max_pixels)
    url_claim=document_url_claim(url)
    mime_claim={"application/pdf":"pdf","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":"xlsx","text/csv":"csv","text/plain":"txt"}.get(mime)
    effective_claim=claimed_type or url_claim
    if claimed_type and url_claim and claimed_type!=url_claim: raise ValueError("document_claim_mismatch")
    if mime_claim and effective_claim and mime_claim!=effective_claim: raise ValueError("document_type_mismatch")
    pdf_magic=raw.startswith(b"%PDF-")
    xlsx_mime=mime=="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    xlsx_claim=xlsx_mime or effective_claim=="xlsx"
    if pdf_magic or mime=="application/pdf" or effective_claim=="pdf":
        if not pdf_magic or (mime not in {"application/pdf","application/octet-stream",""}):
            raise ValueError("document_type_mismatch")
        from pypdf import PdfReader
        try: reader=PdfReader(BytesIO(raw),strict=strict_consumer)
        except Exception as exc: raise ValueError("invalid_pdf") from exc
        if strict_consumer and reader.is_encrypted:raise ValueError("invalid_pdf")
        total=len(reader.pages); start,end=0,total
        if page_range:
            match=re.fullmatch(r"(\d+)(?:-(\d+))?",page_range.strip())
            if not match:raise ValueError("invalid_page_range")
            start=int(match.group(1))-1;end=int(match.group(2) or match.group(1))
            if start<0 or end<start or end>total:raise ValueError("page_range_out_of_bounds")
        text,warnings=_pdf_text(reader,raw,start,end)
        if strict_consumer and (warnings or len(text)>max_chars):
            raise ValueError("document_consumer_incomplete")
        return {"document_type":"pdf","pages_total":total,"page_range":{"start":start+1,"end":end},"text":text[:max_chars],"ocr_performed":False,"ocr_available":False,**({"extraction_warnings":warnings} if warnings else {})}
    if xlsx_claim:
        if mime not in {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","application/octet-stream",""}:
            raise ValueError("document_type_mismatch")
        import zipfile
        try:
            with zipfile.ZipFile(BytesIO(raw)) as archive:
                names=archive.namelist()
                info=archive.infolist()
                if len(info)>2000 or sum(x.file_size for x in info)>40_000_000 or any(x.file_size>10_000_000 for x in info):
                    raise ValueError("xlsx_archive_limits_exceeded")
                if any(x.flag_bits & 1 for x in info) or any(x.filename.startswith(("/","\\")) or ".." in x.filename.split("/") for x in info):
                    raise ValueError("xlsx_archive_unsafe")
                if not {"[Content_Types].xml","xl/workbook.xml"}.issubset(names):
                    raise ValueError("invalid_xlsx")
                if strict_consumer:
                    if (len(names)!=len(set(names)) or max_expanded_bytes is None or
                            sum(x.file_size for x in info)>max_expanded_bytes or
                            any("\\" in n or n.lower().endswith("vbaproject.bin") or
                                n.lower().startswith("xl/externallinks/") for n in names)):
                        raise ValueError("xlsx_archive_unsafe")
                    from .read_codec import safe_xml
                    types=safe_xml(archive.read("[Content_Types].xml"))
                    if any("macroenabled" in x.get("ContentType","").lower() for x in types):
                        raise ValueError("xlsx_archive_unsafe")
                    if archive.testzip() is not None:raise ValueError("invalid_xlsx")
        except zipfile.BadZipFile as exc: raise ValueError("invalid_xlsx") from exc
        from openpyxl import load_workbook
        try: book=load_workbook(BytesIO(raw),read_only=True,data_only=True,**({"keep_links":False} if strict_consumer else {}))
        except Exception as exc: raise ValueError("invalid_xlsx") from exc
        try:
            ws=book[sheet] if sheet and sheet in book.sheetnames else book.active
            if sheet and sheet not in book.sheetnames:raise ValueError("sheet_not_found")
            rows=[]
            if strict_consumer:
                import math
                if (max_columns is None or
                        ws.max_row is not None and (type(ws.max_row) is not int or ws.max_row>max_rows) or
                        ws.max_column is not None and (type(ws.max_column) is not int or ws.max_column>max_columns)):
                    # Streaming OpenXML producers can legitimately omit the dimension hint.
                    raise ValueError("xlsx_consumer_limits_exceeded")
                # Ignore unreliable dimension hints; independently parse the
                # worksheet with the same SDK while limiting materialized rows
                # and columns. The native worker envelope covers SDK scratch.
                ws.reset_dimensions()
                for row in ws.iter_rows(values_only=True):
                    if len(rows)>=max_rows or len(row)>max_columns:
                        raise ValueError("xlsx_consumer_limits_exceeded")
                    if any(type(v) not in (str,int,float,bool,type(None)) or
                           type(v) is float and not math.isfinite(v) for v in row):
                        raise ValueError("xlsx_unsupported_cell_type")
                    rows.append(list(row))
                width=max((len(row) for row in rows),default=0)
                for row in rows:row.extend([None]*(width-len(row)))
                return {"document_type":"xlsx","sheet":ws.title,"rows":rows,"max_rows":max_rows,"truncated":False}
            for row in ws.iter_rows(values_only=True):
                rows.append([str(v) if v is not None else None for v in row])
                if len(rows)>=max_rows:break
            return {"document_type":"xlsx","sheet":ws.title,"rows":rows,"max_rows":max_rows,"truncated":ws.max_row>len(rows)}
        finally:book.close()
    if mime.startswith("text/") or effective_claim in {"txt","csv"}:
        declared_text_type=effective_claim
        allowed_mimes={"application/octet-stream",""}
        if declared_text_type=="csv":allowed_mimes.add("text/csv")
        elif declared_text_type=="txt":allowed_mimes.add("text/plain")
        else:allowed_mimes.update({"text/plain","text/csv"})
        if mime not in allowed_mimes:
            raise ValueError("document_type_mismatch")
        try: text=raw.decode("utf-8-sig",errors="strict")
        except UnicodeDecodeError as exc: raise ValueError("text_encoding_invalid") from exc
        if "\x00" in text: raise ValueError("text_content_not_readable")
        if effective_claim=="csv" or mime=="text/csv":
            rows=list(csv.reader(text.splitlines()))[:max_rows]
            return {"document_type":"csv","rows":rows,"truncated":len(text.splitlines())>len(rows)}
        return {"document_type":"text","text":text[:max_chars],"truncated":len(text)>max_chars}
    return {"document_type":"unsupported","text":None,"warning":"document_type_not_supported_no_ocr"}

def stable_digest_id(material: str, length: int=24) -> str:
    """Hash caller-normalized identity material without inventing domain semantics."""
    import hashlib
    if not isinstance(material,str) or not material: raise ValueError("identity_material_required")
    if not 8<=length<=64: raise ValueError("identity_length_out_of_range")
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:length]


def stable_url_id(url: str, *, site_id: str | None=None, scheme: str="bank_scoped_v1", length: int=20) -> str:
    """Stable URL identity; supports legacy unscoped IDs and bank-scoped IDs."""
    if scheme not in {"legacy_url_v1","bank_scoped_v1"}: raise ValueError("identity_scheme_invalid")
    if scheme=="bank_scoped_v1" and not site_id: raise ValueError("site_id_required_for_scoped_identity")
    material=url if scheme=="legacy_url_v1" else f"{site_id}\0{url}"
    return stable_digest_id(material,length)


def entity_id(bank_id: str, kind: str, value: str, length: int=24) -> str:
    import hashlib
    return hashlib.sha256(f"{bank_id}\0{kind}\0{value}".encode("utf-8")).hexdigest()[:length]
