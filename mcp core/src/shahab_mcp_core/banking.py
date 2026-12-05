"""Banking-domain classification and typed relation contracts.

This module contains shared mechanics only. Bank-specific labels and rules are
provided by each bank Profile; no bank's vocabulary is inferred here.
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


SERVICE_TYPES = frozenset({
    "account", "deposit", "loan", "card", "payment", "guarantee",
    "digital_service", "other", "unclassified",
})
DOCUMENT_TYPES = frozenset({"pdf", "xlsx", "csv", "txt"})

# Generic evidence vocabulary. These rules create only an unverified candidate
# annotation; they must never create a system entity or relation.
_DIGITAL_SYSTEM_CANDIDATE_ALIASES = {
    "mobile_banking": ("همراه بانک", "موبایل بانک", "mobile banking", "mobile bank"),
    "internet_banking": ("اینترنت بانک", "بانکداری اینترنتی", "internet banking", "online banking"),
}
_DIGITAL_SYSTEM_NONCHANNEL_LABELS = (
    "سوالات متداول", "پرسش و پاسخ", "راهنمای", "راهنما", "خبر", "اخبار",
    "اطلاعیه", "مقاله", "تبلیغ", "دانلود", "faq", "question and answer",
    "guide", "news", "article", "advertisement", "download",
)
_DIGITAL_SYSTEM_CONTEXT_TERMS = (
    "خدمات بانکی", "خدمات بانکداری", "خدمات غیرحضوری", "بانکداری الکترونیک",
    "bank services", "banking services", "electronic banking",
)
_DIGITAL_SYSTEM_CANDIDATE_RULE_VERSION = "banking-digital-candidate-v1"


def classify_digital_system_candidate(
    anchor_text: str,
    source_context: str,
    *,
    target_host_is_official: bool,
) -> dict | None:
    """Return a conservative, unverified candidate annotation from public evidence.

    The anchor must name a known generic channel, the configured bank page must
    link to an exact allowlisted host, the source context must independently
    support a banking-service reading, and the anchor must not be an editorial
    or help/document link. This function does not establish identity, ownership,
    destination availability, capability, or a service relationship.
    """
    if not target_host_is_official or not isinstance(anchor_text, str) or not isinstance(source_context, str):
        return None
    from .parsers import normalize_search

    label = normalize_search(anchor_text).casefold()
    context = normalize_search(source_context).casefold()
    if not label or any(normalize_search(term).casefold() in label for term in _DIGITAL_SYSTEM_NONCHANNEL_LABELS):
        return None

    matches = []
    for system_type, aliases in _DIGITAL_SYSTEM_CANDIDATE_ALIASES.items():
        for alias in aliases:
            normalized_alias = normalize_search(alias).casefold()
            if normalized_alias in label:
                matches.append((system_type, normalized_alias))
    system_types = {system_type for system_type, _ in matches}
    if len(system_types) != 1:
        return None

    system_type = next(iter(system_types))
    alias = next(alias for candidate_type, alias in matches if candidate_type == system_type)
    remaining_context = context.replace(label, " ").replace(alias, " ")
    context_term = next((normalize_search(term).casefold() for term in _DIGITAL_SYSTEM_CONTEXT_TERMS
                         if normalize_search(term).casefold() in remaining_context), None)
    if not context_term:
        return None
    return {
        "candidate_status": "unverified_candidate",
        "system_type": system_type,
        "rule_version": _DIGITAL_SYSTEM_CANDIDATE_RULE_VERSION,
        "matched_anchor": alias,
        "matched_context_term": context_term,
        "identity_verified": False,
        "destination_verified": False,
        "capability_verified": False,
    }


class ServiceClassificationRule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,63}$")
    service_type: str
    source_routes: list[str] = Field(default_factory=list)
    title_terms: list[str] = Field(default_factory=list)
    category_keys: list[str] = Field(default_factory=list)
    primary_category_key: str | None = None

    @model_validator(mode="after")
    def validate_rule(self):
        if self.service_type not in SERVICE_TYPES - {"unclassified"}:
            raise ValueError("service_classification_type_invalid")
        if not self.source_routes and not self.title_terms:
            raise ValueError("service_classification_match_required")
        if len(set(self.source_routes)) != len(self.source_routes):
            raise ValueError("duplicate_service_classification_source_route")
        if len(set(self.category_keys)) != len(self.category_keys):
            raise ValueError("duplicate_service_classification_category")
        if self.primary_category_key and self.primary_category_key not in self.category_keys:
            raise ValueError("primary_category_must_be_a_rule_category")
        if any(not x.strip() for x in self.title_terms):
            raise ValueError("empty_service_classification_term")
        return self


class DocumentDiscoveryRule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,63}$")
    source_routes: list[str] = Field(min_length=1)
    document_type: Literal["pdf", "xlsx", "csv", "txt"]
    url_path_prefixes: list[str] = Field(default_factory=list)
    title_terms: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_rule(self):
        if not self.url_path_prefixes and not self.title_terms:
            raise ValueError("document_discovery_match_required")
        if len(set(self.source_routes)) != len(self.source_routes):
            raise ValueError("duplicate_document_discovery_route")
        if any(not x.startswith("/") or "?" in x or "#" in x for x in self.url_path_prefixes):
            raise ValueError("document_discovery_path_prefix_invalid")
        if any(not x.strip() for x in self.title_terms):
            raise ValueError("document_discovery_title_term_empty")
        return self


class DigitalSystemRule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,63}$")
    source_routes: list[str] = Field(min_length=1)
    system_name: str = Field(min_length=1, max_length=120)
    system_type: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,63}$")
    platform: Literal["web", "android", "ios", "other"] = "other"
    anchor_terms: list[str] = Field(min_length=1, max_length=20)
    context_terms: list[str] = Field(min_length=1, max_length=20)
    service_url: str | None = None
    service_relation_terms: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_rule(self):
        if any(not x.strip() for x in self.anchor_terms + self.context_terms + self.service_relation_terms):
            raise ValueError("digital_system_rule_term_empty")
        if bool(self.service_url) != bool(self.service_relation_terms):
            raise ValueError("digital_system_service_relation_needs_url_and_terms")
        return self


class BankingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    service_classification_rules: list[ServiceClassificationRule] = Field(default_factory=list)
    document_discovery_rules: list[DocumentDiscoveryRule] = Field(default_factory=list)
    digital_system_rules: list[DigitalSystemRule] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_unique_rule_ids(self):
        ids = [rule.rule_id for rule in self.service_classification_rules]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate_service_classification_rule_id")
        for field, rules in (("document", self.document_discovery_rules), ("digital_system", self.digital_system_rules)):
            ids = [rule.rule_id for rule in rules]
            if len(ids) != len(set(ids)):
                raise ValueError(f"duplicate_{field}_rule_id")
        return self


# The tuple values are the required source and destination entity kinds.
RELATION_TYPES: dict[str, tuple[str, str]] = {
    "service_member_of_category": ("service", "category"),
    "page_belongs_to_category": ("page", "category"),
    "page_mentions_service": ("page", "service"),
    # Reserved contracts for the later document and system work; no extraction
    # or unverified-system assertion is performed in this step.
    "service_has_document": ("service", "document"),
    "service_uses_system": ("service", "system"),
}


def category_identifier(bank_id: str, category_key: str) -> str:
    """Stable category ID independent of title and source URL."""
    if not isinstance(category_key, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", category_key):
        raise ValueError("category_key_invalid")
    from .parsers import entity_id
    return entity_id(bank_id, "category", "semantic-key:" + category_key)


def classify_service(title: str, source_route: str, rules: list[ServiceClassificationRule]) -> dict:
    """Apply explicit Profile rules; unmatched and conflicting results stay explicit."""
    from .parsers import normalize

    normalized_title = normalize(title or "").casefold()
    matches = []
    for rule in rules:
        if rule.source_routes and source_route not in rule.source_routes:
            continue
        terms = [term for term in rule.title_terms if normalize(term).casefold() in normalized_title]
        if rule.title_terms and not terms:
            continue
        matches.append({
            "rule_id": rule.rule_id,
            "service_type": rule.service_type,
            "category_keys": list(rule.category_keys),
            "primary_category_key": rule.primary_category_key,
            "matched_source_route": source_route if rule.source_routes else None,
            "matched_title_terms": terms,
        })

    types = {match["service_type"] for match in matches}
    category_keys = list(dict.fromkeys(key for match in matches for key in match["category_keys"]))
    primary_keys = list(dict.fromkeys(match["primary_category_key"] for match in matches
                                      if match["primary_category_key"]))
    primary = primary_keys[0] if len(primary_keys) == 1 else None
    if primary and primary not in category_keys:
        primary = None
    if len(types) == 1:
        service_type = next(iter(types))
        status = "classified"
    elif len(types) > 1:
        service_type = "unclassified"
        status = "conflict"
    else:
        service_type = "unclassified"
        status = "unclassified"
    return {
        "service_type": service_type,
        "classification_status": status,
        "category_keys": category_keys,
        "primary_category_key": primary,
        "classification_evidence": matches,
    }
