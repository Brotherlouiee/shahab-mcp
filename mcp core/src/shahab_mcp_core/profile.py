from __future__ import annotations
from dataclasses import dataclass
import json
import re
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
import soupsieve
from .banking import BankingConfig

ROUTE_KEYS = {"home", "sitemap", "services", "documents", "news", "faq", "contact", "branches", "digital_systems", "rss"}

class ContentExtractionRule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    rule_id: str | None = Field(default=None, pattern=r"^[a-z][a-z0-9_-]{1,63}$")
    root_selector: str | None = Field(default=None, min_length=1, max_length=500)
    remove_selectors: list[str] = Field(default_factory=list, max_length=32)

    @field_validator("root_selector")
    @classmethod
    def valid_root_selector(cls, value):
        if value is not None:
            try: soupsieve.compile(value)
            except Exception as exc: raise ValueError("content_root_selector_invalid") from exc
        return value

    @field_validator("remove_selectors")
    @classmethod
    def valid_remove_selectors(cls, values):
        if len(set(values)) != len(values): raise ValueError("duplicate_content_removal_selector")
        for value in values:
            if not isinstance(value, str) or not value.strip() or len(value) > 500:
                raise ValueError("content_removal_selector_invalid")
            try: soupsieve.compile(value)
            except Exception as exc: raise ValueError("content_removal_selector_invalid") from exc
        return values

class ContentExtractionConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    default: ContentExtractionRule = Field(default_factory=ContentExtractionRule)
    by_route: dict[str, ContentExtractionRule] = Field(default_factory=dict)
    by_operation: dict[str, ContentExtractionRule] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_scopes(self):
        if set(self.by_route) - ROUTE_KEYS: raise ValueError("unknown_content_extraction_route")
        if set(self.by_operation) - {"read_page", "service_details"}:
            raise ValueError("unknown_content_extraction_operation")
        return self

class RuntimeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    state_dir: str = "state"
    evidence_dir: str = "evidence"
    cache_ttl_seconds: int = Field(default=300, ge=0, le=86400)
    max_response_bytes: int = Field(default=4_000_000, ge=1024)
    timeout_seconds: float = Field(default=12.0, gt=0, allow_inf_nan=False)
    connect_timeout_seconds: float = Field(default=5.0, gt=0, allow_inf_nan=False)
    max_redirects: int = Field(default=4, ge=0)
    replay_directory: str | None = None
    @field_validator("state_dir", "evidence_dir", "replay_directory")
    @classmethod
    def relative_safe_path(cls, value):
        if value is None: return value
        path = Path(value)
        if path.is_absolute() or ".." in path.parts or value in {"", "."}:
            raise ValueError("runtime_paths_must_be_nonempty_relative_paths_without_parent_traversal")
        return value

class BankProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal[1] = 1
    bank_id: str
    bank_name: str
    tool_prefix: str
    official_domains: list[str]
    base_url: str
    source_routes: dict[str, list[str]] = Field(default_factory=dict)
    category_routes: dict[str, list[str]] = Field(default_factory=dict)
    # Optional language aliases of configured categories, never new destinations.
    category_aliases: dict[str, list[str]] = Field(default_factory=dict)
    read_contracts: dict[str, str] = Field(default_factory=dict)
    selectors: dict[str, str] = Field(default_factory=dict)
    content_extraction: ContentExtractionConfig = Field(default_factory=ContentExtractionConfig)
    # Optional additive banking-domain rules; old Profiles remain valid.
    banking: BankingConfig = Field(default_factory=BankingConfig)
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)

    @field_validator("bank_id")
    @classmethod
    def valid_bank_id(cls, value):
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,31}", value): raise ValueError("invalid_bank_id")
        return value
    @field_validator("tool_prefix")
    @classmethod
    def valid_tool_prefix(cls, value):
        if not re.fullmatch(r"[a-z][a-z0-9]{0,7}", value): raise ValueError("invalid_tool_prefix")
        return value
    @field_validator("bank_name")
    @classmethod
    def valid_bank_name(cls, value):
        if not value.strip() or len(value) > 120: raise ValueError("invalid_bank_name")
        return value.strip()
    @field_validator("official_domains")
    @classmethod
    def valid_domains(cls, value):
        if not value: raise ValueError("official_domains_required")
        if len(set(value)) != len(value): raise ValueError("duplicate_official_domain")
        for host in value:
            if host != host.lower() or host.endswith(".") or "*" in host or ":" in host or "/" in host or "@" in host:
                raise ValueError("official_domains_must_be_exact_lowercase_hostnames")
            if not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))+", host):
                raise ValueError("invalid_official_domain")
        return value
    @model_validator(mode="after")
    def validate_routes(self):
        domains = set(self.official_domains)
        def check_url(value: str, label: str):
            parsed = urlsplit(value)
            if (parsed.scheme != "https" or parsed.hostname not in domains or parsed.username or parsed.password
                    or parsed.port not in (None, 443) or parsed.fragment):
                raise ValueError(f"{label}_outside_https_official_allowlist")
        check_url(self.base_url, "base_url")
        if set(self.source_routes) - ROUTE_KEYS: raise ValueError("unknown_source_route_key")
        for mapping_name, mapping in (("source_routes", self.source_routes), ("category_routes", self.category_routes)):
            for key, urls in mapping.items():
                if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", key): raise ValueError(f"invalid_{mapping_name}_key")
                if not isinstance(urls, list): raise ValueError(f"{mapping_name}_values_must_be_lists")
                for url in urls: check_url(url, mapping_name)
        for key, aliases in self.category_aliases.items():
            if not self.category_routes.get(key) or not aliases or any(not item.strip() for item in aliases):
                raise ValueError("category_aliases_require_configured_category")
            if len(set(aliases)) != len(aliases):
                raise ValueError("duplicate_category_alias")
        for rule in self.banking.service_classification_rules:
            if set(rule.source_routes) - set(self.source_routes):
                raise ValueError("service_classification_source_route_not_configured")
            if set(rule.category_keys) - set(self.category_routes):
                raise ValueError("service_classification_category_not_configured")
            if any(not self.category_routes.get(key) for key in rule.category_keys):
                raise ValueError("service_classification_category_source_missing")
        for rule in self.banking.document_discovery_rules:
            if set(rule.source_routes) - set(self.source_routes):
                raise ValueError("document_discovery_source_route_not_configured")
        for rule in self.banking.digital_system_rules:
            if set(rule.source_routes) - set(self.source_routes):
                raise ValueError("digital_system_source_route_not_configured")
            if rule.service_url:
                check_url(rule.service_url, "digital_system_service_url")
        for key, selector in self.selectors.items():
            if not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", key) or not selector.strip() or len(selector) > 500:
                raise ValueError("invalid_selector_definition")
            try: soupsieve.compile(selector)
            except Exception as exc: raise ValueError("invalid_selector_definition") from exc
        return self

@dataclass(frozen=True)
class LoadedProfile:
    profile: BankProfile
    path: Path
    project_root: Path

    def resolve_project_path(self, relative: str) -> Path:
        root = self.project_root.resolve()
        result = (root / relative).resolve()
        if result != root and root not in result.parents:
            raise ValueError("resolved_path_outside_bank_project")
        return result

def load_profile(path: str | Path) -> LoadedProfile:
    profile_path = Path(path).resolve()
    raw = json.loads(profile_path.read_text(encoding="utf-8-sig"))
    profile = BankProfile.model_validate(raw)
    if profile_path.parent.name == "config": project_root = profile_path.parent.parent
    else: project_root = profile_path.parent
    return LoadedProfile(profile=profile, path=profile_path, project_root=project_root.resolve())

class SiteProfile(BaseModel):
    """Universal public-site configuration; contains no business-domain vocabulary."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal[1] = 1
    site_id: str
    site_name: str
    official_domains: list[str]
    base_url: str
    source_routes: dict[str, list[str]] = Field(default_factory=dict)
    # Optional reference to one independently reviewed, transient public-read
    # contract discovered from this site. This is not a BankProfile or grant.
    read_contracts: dict[str, str] = Field(default_factory=dict)
    # Reviewed source facts are not authority; the Host requires the same signed recipe.
    configured_gets: list[dict[str, Any]] = Field(default_factory=list, exclude_if=lambda value: not value)
    browser_render: dict[str, Any] | None = Field(default=None, exclude_if=lambda value: value is None)
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)

    @property
    def bank_id(self) -> str:
        # Existing read-flow protocol uses the bank_id wire field for source identity.
        return self.site_id

    @field_validator("site_id")
    @classmethod
    def valid_site_id(cls, value):
        if not re.fullmatch(r"[a-z][a-z0-9_-]{1,63}", value): raise ValueError("invalid_site_id")
        return value

    @field_validator("site_name")
    @classmethod
    def valid_site_name(cls, value):
        if not value.strip() or len(value) > 160: raise ValueError("invalid_site_name")
        return value.strip()

    @field_validator("official_domains")
    @classmethod
    def valid_site_domains(cls, value):
        if not value or len(set(value)) != len(value): raise ValueError("official_domains_required_and_unique")
        pattern = r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))+"
        for host in value:
            if host != host.lower() or host.endswith(".") or "*" in host or ":" in host or "/" in host or "@" in host:
                raise ValueError("official_domains_must_be_exact_lowercase_hostnames")
            if not re.fullmatch(pattern, host): raise ValueError("invalid_official_domain")
        return value

    @model_validator(mode="after")
    def validate_site_routes(self):
        domains = set(self.official_domains)
        def check_url(value: str):
            parsed = urlsplit(value)
            if parsed.scheme != "https" or parsed.hostname not in domains or parsed.username or parsed.password or parsed.port not in (None, 443) or parsed.fragment:
                raise ValueError("route_outside_https_official_allowlist")
        check_url(self.base_url)
        from .discovery_config import validate_configured_gets
        validate_configured_gets(self.configured_gets, self.base_url, domains)
        from .browser_render import validate_browser_policy
        validate_browser_policy(self.browser_render, self.base_url, domains)
        if self.browser_render is not None and self.read_contracts:
            raise ValueError("browser_render_not_post_contract")
        if self.configured_gets and self.read_contracts:
            raise ValueError("configured_gets_not_post_contract")
        if len(self.read_contracts) > 1 or any(
            not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", k) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", v)
            for k, v in self.read_contracts.items()
        ):
            raise ValueError("invalid_transient_read_contract_reference")
        for key, urls in self.source_routes.items():
            if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", key) or not isinstance(urls, list): raise ValueError("invalid_site_route")
            for url in urls: check_url(url)
        return self

@dataclass(frozen=True)
class LoadedSiteProfile:
    profile: SiteProfile
    path: Path
    project_root: Path

    def resolve_project_path(self, relative: str) -> Path:
        root = self.project_root.resolve()
        result = (root / relative).resolve()
        if result != root and root not in result.parents: raise ValueError("resolved_path_outside_site_project")
        return result

def load_site_profile(path: str | Path) -> LoadedSiteProfile:
    profile_path = Path(path).resolve()
    raw = json.loads(profile_path.read_text(encoding="utf-8-sig"))
    profile = SiteProfile.model_validate(raw)
    project_root = profile_path.parent.parent if profile_path.parent.name in {"config", "data"} else profile_path.parent
    return LoadedSiteProfile(profile=profile, path=profile_path, project_root=project_root.resolve())
