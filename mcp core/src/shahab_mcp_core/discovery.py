"""Agent-directed, read-only public site discovery using the existing Core.

A SiteProfile is an ephemeral source identity, not a published BankProfile.
Observation is not authorization: every network dispatch still uses the
existing SourceClient and Host budget/redirect authority.
"""
from __future__ import annotations

import hashlib
import re
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit
from bs4 import BeautifulSoup

from .adapter_base import AdapterBase
from .contracts import discovery_tools
from .models import response
from .parsers import (
    entity_id, normalize, normalize_search, parse_html, parse_structured_json,
    parse_document, parse_sitemap_xml, searchable_content,
)
from .profile import LoadedSiteProfile, build_observed_bank_profile, validate_observed_bank_profile, _draft_json
from .source import SourceClient, SourceError
from .discovery_config import configured_candidates
from .public_interstitial import is_public_access_interstitial, INTERSTITIAL_WARNING

# These names identify credential-like fields, not product-specific filters.
# Observations report the existence of a form or link, never raw hidden values.
_NONPUBLIC_ACTIONS = frozenset({"login","logout","signin","signout","authenticate","register","delete","remove","pay","payment","transfer","submit","confirm","withdraw"})
_SENSITIVE = frozenset({
    "password", "passwd", "access_token", "refresh_token", "auth_token",
    "token", "session", "session_id", "sessionid", "session_checksum", "api_key", "apikey", "authorization",
    "secret", "otp", "csrf", "csrf_token", "xsrf", "signature",
})


def _sensitive(name):
    # A token can be named _token, formCSRFToken[form_id] or secToken.
    # Split camel-case and bracketed names without exposing their values.
    name = re.sub(r"([A-Z])([A-Z][a-z])", r"\1_\2", str(name))
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()
    parts = re.findall(r"[a-z0-9]+", name)
    return name.replace("-", "_") in _SENSITIVE or any(p in _SENSITIVE for p in parts)


def _safe_observation(value, base, domains):
    """Report a URL only when it has no credentials or credential-like query."""
    try:
        if not isinstance(value, str) or not value.strip() or value.strip().startswith(("#", "\\")):
            return None, False
        reference = urlsplit(value.strip())
        # Browser HTTP(S) path separators include backslashes. Never rewrite
        # an authority, a query, or a scheme-relative ambiguous reference.
        if "\\" in reference.netloc or (reference.scheme and not reference.netloc):
            return None, False
        normalized_path = reference.path.replace("\\", "/")
        if not reference.netloc and normalized_path.startswith("//"):
            return None, False
        target = urlsplit(urljoin(base, reference._replace(path=normalized_path).geturl()))
        if (target.scheme not in ("http", "https") or not target.hostname
                or target.username or target.password
                or any(_sensitive(k) for k, _ in parse_qsl(target.query, keep_blank_values=True))):
            return None, False
        url = SourceClient.canonical_url(target._replace(fragment="").geturl())
        # Observation does not establish read-only effect. Reject visibly
        # transaction/authentication action targets; do not make those eligible.
        action_parts={unquote(part).lower() for part in target.path.split("/") if part}
        action_values={str(v).lower() for key,v in parse_qsl(target.query) if key.lower() in {"action","operation","method"}}
        eligible = (target.scheme == "https" and target.hostname in domains
                    and target.port in (None, 443) and not (action_parts|action_values)&_NONPUBLIC_ACTIONS)
        return url, eligible
    except (ValueError, TypeError, SourceError):
        return None, False


def _form_observations(body, url, domains):
    """Observe actual form metadata without submitting, inventing, or leaking values."""
    soup = BeautifulSoup(body, "html.parser")
    result = []
    for form in soup.find_all("form"):
        action, internal = _safe_observation(form.get("action") or url, url, domains)
        fields = []
        for field in form.find_all(["input", "select", "textarea", "button"]):
            name = field.get("name")
            if not name:
                continue
            kind = (field.get("type") or field.name).lower()
            withheld = _sensitive(name) or kind in ("hidden", "password")
            field_row = {"name": name, "type": kind, "required": field.has_attr("required"),
                         "disabled": field.has_attr("disabled"), "sensitive_value_withheld": withheld}
            # Only explicitly present public select choices. Hidden and secret
            # values (including CSRF fields declared as text) never leave Core.
            if field.name == "select" and not withheld:
                field_row["options"] = [{"label": normalize(o.get_text(" ", strip=True)),
                                         "value": o.get("value", o.get_text(" ", strip=True)),
                                         "disabled": o.has_attr("disabled")}
                                        for o in field.find_all("option")]
            fields.append(field_row)
        result.append({"method": (form.get("method") or "get").upper(),
                       "action": action, "same_scope_https": internal,
                       "encoding": form.get("enctype") or "application/x-www-form-urlencoded",
                       "fields": fields, "effect": "unverified",
                       "submission_authorized": False, "status": "observed_not_submitted"})
    return result

def _asset_observations(body, url, domains, charset=None):
    """Same-scope public script/manifest references observed in actual HTML.
    These are data reads, not execution or implied form authorization."""
    soup = BeautifulSoup(body, "html.parser", from_encoding=charset)
    rows = []
    digest = hashlib.sha256(body).hexdigest()
    for i, node in enumerate(soup.select("script[src], link[href]")):
        rel = set(node.get("rel") or [])
        if node.name == "script":
            raw, kind = node.get("src"), "script"
        elif "modulepreload" in rel or ("preload" in rel and node.get("as") == "script"):
            raw, kind = node.get("href"), "script_preload"
        elif "manifest" in rel:
            raw, kind = node.get("href"), "manifest"
        else:
            continue
        target, eligible = _safe_observation(raw, url, domains)
        rows.append({"url": target, "eligible": eligible, "kind": kind,
                     "occurrence_id": hashlib.sha256(f"{digest}\\0asset\\0{i}\\0{raw}".encode()).hexdigest()[:24]})
    return rows

# Only literal module declarations and literal API paths are considered. No
# execution, string evaluation, inferred endpoints or guessed HTTP methods.
_SCRIPT_IMPORT = re.compile(r"""\b(?:from\s*|import\s*(?:\(\s*)?)["']((?:\./|/)[^"'\s]+?\.(?:mjs|js))["']""")
_API_LITERAL = re.compile(r"""["'`]((?:https://[A-Za-z0-9.-]+)?/api/[A-Za-z0-9._/-]+)["'`]""", re.I)


_CONFIG_LITERAL = re.compile(r"""\.get\(\s*["']((?:(?:\.\./|\./|/)[^"'\s]+?\.json))["']""")

def _script_observations(body, url, domains, charset=None):
    text = body.decode(charset or "utf-8-sig", errors="replace")
    digest = hashlib.sha256(body).hexdigest()
    rows = []
    for kind, pattern in (("script_import", _SCRIPT_IMPORT), ("api_literal", _API_LITERAL), ("configuration_get", _CONFIG_LITERAL)):
        seen = set()
        for match in pattern.finditer(text):
            raw = match.group(1)
            target, internal = _safe_observation(raw, url, domains)
            if not target or target in seen:
                continue
            seen.add(target)
            rows.append({"url": target, "eligible": internal and kind == "script_import",
                         "requires_review": internal and kind in ("api_literal", "configuration_get"), "kind": kind,
                         "occurrence_id": hashlib.sha256(f"{digest}\\0{kind}\\0{match.start()}\\0{raw}".encode()).hexdigest()[:24]})
    return rows



def _redact_structured(value):
    if isinstance(value, dict):
        return {k: ("[WITHHELD]" if _sensitive(k) else _redact_structured(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact_structured(v) for v in value]
    return value


class SiteDiscoveryAdapter(AdapterBase):
    """Public-site tools backed by the same Core parser, registry and transport."""

    def __init__(self, profile: LoadedSiteProfile, client=None, registry=None,
                 tool_specs=None, *, authorization_provider=None):
        if not isinstance(profile, LoadedSiteProfile):
            raise TypeError("discovery_requires_site_profile")
        # A SiteProfile alone never grants network access.
        if authorization_provider is None:
            raise ValueError("discovery_requires_host_authority")
        super().__init__(profile, client, registry, discovery_tools(profile.profile) if tool_specs is None else tool_specs,
                         authorization_provider=authorization_provider)

    def _profile_draft_result(self, action):
        coverage={"observed_only":True,"network_dispatches":0,"operational_bank_profile":False}
        try:
            artifact=action()
        except (TypeError, ValueError) as exc:
            reason=str(exc)
            reason=reason if re.fullmatch(r"[a-z0-9_]+",reason) else "profile_draft_schema_invalid"
            return response("partial", {"artifact":None,"issues":[reason]}, freshness="cached", coverage=coverage)
        return response("ok", {"artifact":artifact,"issues":[]}, freshness="cached", coverage=coverage)

    def _draft_bank_profile(self, tool_prefix, source_routes_json, category_routes_json="{}"):
        return self._profile_draft_result(lambda: build_observed_bank_profile(
            self.bank, lambda ident: self.registry.get("pages",ident),
            tool_prefix=tool_prefix, source_routes=_draft_json(source_routes_json),
            category_routes=_draft_json(category_routes_json)))

    def _validate_bank_profile_draft(self, artifact_json):
        return self._profile_draft_result(lambda: validate_observed_bank_profile(
            self.bank, lambda ident: self.registry.get("pages",ident), _draft_json(artifact_json)))

    def _open_site(self):
        return self._read_url(self.bank.base_url, max_chars=None)

    def _read_page(self, page_id, max_chars=None):
        row = self.registry.get("pages", page_id)
        if not row:
            return response("not_found", warnings=["page_id_not_observed"])
        if max_chars is not None:
            self._limit(max_chars)
        public_referrer=None
        if self.bank.public_referrer_pairs:
            import json
            from .public_referral import derive_public_referrer
            digest=row.get("source_sha256", "")
            if re.fullmatch(r"[a-f0-9]{64}",digest):
                root=self.profile.resolve_project_path(self.bank.runtime.evidence_dir)/"raw"
                body=root/(digest+".body");meta=root/(digest+".json")
                if (body.is_file() and meta.is_file() and body.resolve()==body and meta.resolve()==meta and not body.is_symlink() and not meta.is_symlink()):
                    raw=body.read_bytes()
                    if hashlib.sha256(raw).hexdigest()==digest:
                        matching=[o for o in json.loads(meta.read_bytes()).get("observations",[]) if o.get("sha256")==digest and o.get("url")==row.get("source_url") and o.get("observed_at")==row.get("observed_at") and o.get("freshness")=="live" and o.get("tls_verification")=="verified"]
                        if len(matching)==1:
                            public_referrer=derive_public_referrer(raw,row["source_url"],row["url"],matching[0].get("response_referrer_policy"),self.bank.public_referrer_pairs,set(self.bank.official_domains))
        return self._read_url(row["url"], max_chars=max_chars, prior=row, public_referrer=public_referrer)

    def _search_public(self, page_id, search_id, arguments_json, max_chars=None):
        from .public_search_contract import PublicSearchContract, project_public_search_url
        row = self.registry.get("pages", page_id)
        reviewed = self.bank.public_search_contracts.get(search_id)
        if row is None or reviewed is None or row.get("evidence_status") != "fetched":
            return response("not_supported", warnings=["public_search_requires_verified_source_and_contract"])
        if max_chars is not None:
            self._limit(max_chars)
        contract = PublicSearchContract.from_dict(reviewed)
        digest = row.get("content_source_sha256", "")
        if not re.fullmatch(r"[a-f0-9]{64}",digest) or row.get("content_source_url") != contract.source_url:
            return response("not_supported", warnings=["public_search_source_changed"])
        raw = self.profile.resolve_project_path(self.bank.runtime.evidence_dir) / "raw" / (digest + ".body")
        if raw.is_symlink() or not raw.is_file() or raw.resolve() != raw:
            return response("not_supported", warnings=["public_search_source_unavailable"])
        arguments = _draft_json(arguments_json)
        target = project_public_search_url(raw.read_bytes(), contract.source_url, contract, arguments, observed_source_sha256=digest)
        # The trusted Host independently recomputes this exact request against
        # its verified receipt. No arbitrary target, no generated POST, no redirects.
        return self._read_url(target, max_chars=max_chars, deny_redirect=True)

    def _ocr_public_document(self, page_id, pages_json):
        import time
        from .public_document_ocr import PublicDocumentOCRError, configured_ocr, extract_public_pdf_ocr
        row = self.registry.get("pages", page_id)
        if self.bank.public_ocr is None or row is None or row.get("evidence_status") != "fetched" or row.get("actual_content_type") != "application/pdf":
            return response("not_supported", warnings=["ocr_requires_fetched_public_pdf_and_signed_policy"])
        digest = row.get("content_source_sha256", "")
        if not re.fullmatch(r"[a-f0-9]{64}", digest):
            return response("not_supported", warnings=["ocr_source_unavailable"])
        raw = self.profile.resolve_project_path(self.bank.runtime.evidence_dir) / "raw" / (digest + ".body")
        if raw.is_symlink() or not raw.is_file() or raw.resolve() != raw:
            return response("not_supported", warnings=["ocr_source_unavailable"])
        deadline = getattr(self.authorization_provider, "deadline", None)
        if not isinstance(deadline, (float,int)) or deadline <= time.monotonic():
            return response("not_supported", warnings=["ocr_authority_deadline_unavailable"])
        try:
            engine, limits = configured_ocr(self.bank.public_ocr, timeout_ceiling=deadline-time.monotonic())
            data = extract_public_pdf_ocr(raw.read_bytes(), expected_source_sha256=digest,
                                          page_numbers=_draft_json(pages_json), engine=engine, limits=limits)
        except PublicDocumentOCRError as exc:
            return response("not_supported", warnings=[exc.code])
        return response("partial", data, freshness="cached", warnings=["ocr_text_unverified"],
                        coverage={"network_dispatches":0,"legal_acceptance":False,"independent_adjudication_required":True})

    def _render_page(self, page_id=None, max_chars=None):
        from .browser_render import render_public_page, policy_allows, RenderResource
        import json
        import time
        from pathlib import Path

        policy = self.bank.browser_render
        if policy is None:
            return response("not_supported", warnings=["browser_scope_not_published"])
        if max_chars is not None:
            self._limit(max_chars)
        row = self.registry.get("pages", page_id) if page_id else None
        if page_id and not row:
            return response("not_found", warnings=["page_id_not_observed"])
        url = row["url"] if row else self.bank.base_url
        domains = set(self.bank.official_domains)
        if not policy_allows(policy, url, self.bank.base_url, domains):
            return response("not_supported", warnings=["browser_page_not_authorized"])
        # Use the existing Host Provider's monotonic deadline; no local
        # synthetic duration or request limit.
        deadline = getattr(self.authorization_provider, "deadline", None)
        if not isinstance(deadline, (float,int)) or deadline <= time.monotonic():
            return response("not_supported", warnings=["browser_authority_deadline_unavailable"])
        sources, failures, pending = [], [], {}
        intermediary_seen = False
        def load_resource(uri, kind, cors=None):
            nonlocal intermediary_seen
            if intermediary_seen:raise SourceError(INTERSTITIAL_WARNING)
            if uri in pending and cors is None:
                return pending.pop(uri)
            try:
                result = self._fetch(uri, accept="*/*", ttl_seconds=0, force_refresh=True, browser_resource=True,
                    **({"browser_cors":cors} if cors is not None else {}))
            except SourceError as exc:
                failures.append((uri, exc, cors.get("method") if cors else "GET"))
                raise
            sources.append(result.source_ref())
            if result.content_type.split(";",1)[0].strip().lower() in ("text/html","application/xhtml+xml") and is_public_access_interstitial(result.body,result.response_charset):
                # Never execute a transfer/challenge page in the synthetic
                # mediated renderer. An ordinary public browser provider is needed.
                intermediary_seen=True
                raise SourceError(INTERSTITIAL_WARNING)
            headers = result.browser_headers or (("Content-Type", result.content_type),)
            final = RenderResource(result.status_code, result.body, headers)
            if result.redirect_chain:
                # The core has already fetched and accounted for the exact
                # approved hops. Fulfill only the actual observed responses;
                # no second network request by the browser.
                for hop in reversed(result.redirect_chain):
                    target = hop["to_url"]
                    if not policy_allows(policy,target,self.bank.base_url,domains):
                        raise SourceError("browser_redirect_not_authorized")
                    pending[target] = final
                    final = RenderResource(hop["status_code"], b"", (("Location",target),))
            return final
        view = None
        rendering_error = None
        try:
            view = render_public_page(url,policy,root=self.bank.base_url,domains=domains,
                deadline=deadline,max_bytes=self.bank.runtime.max_response_bytes,loader=load_resource)
        except SourceError as exc:
            if not sources:
                if failures:
                    raise failures[0][1]
                # A local browser configuration failure must not fabricate a
                # network failure or leave a half-populated registry.
                return response("not_supported", warnings=[exc.code])
            rendering_error = exc.code
        warnings = []
        if intermediary_seen:
            view=None
            warnings.append(INTERSTITIAL_WARNING)
        if view is None or not view.complete or failures:
            warnings.append("browser_render_partial")
        if rendering_error and rendering_error not in warnings:
            warnings.append(rendering_error)
        # Status codes remain exact; never include bodies or request headers.
        failure_data = [{"url":uri,"code":exc.code,"status_code":exc.status_code,
                         "network_attempts":exc.network_attempts,"response_body_bytes":exc.response_body_bytes,
                         **({"method":method} if method!="GET" else {})}
                        for uri,exc,method in failures]
        projection = {"url":view.url if view else url,"text":view.text if view else "",
                      "links":list(view.links) if view else [],"source_sha256":[s["sha256"] for s in sources]}
        # Only the visible projection, not raw HTML, cookies or browser state,
        # is retained in the same session evidence directory.
        raw = json.dumps(projection,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
        projection_sha = hashlib.sha256(raw).hexdigest()
        if len(raw) > self.bank.runtime.max_response_bytes:
            return response("partial",{"url":url,"text":"","links":[],"projection_sha256":None},
                            sources=sources,freshness="live",warnings=["browser_projection_too_large"],
                            coverage={"method":"controlled_browser_render","failures":failure_data})
        path = self.profile.resolve_project_path(self.bank.runtime.evidence_dir)/"rendered"
        path.mkdir(parents=True, exist_ok=True)
        target = path/(projection_sha+".json")
        if path.is_symlink() or target.is_symlink() or target.resolve()!=target:
            raise SourceError("untrusted_browser_projection_path")
        if target.exists():
            if target.read_bytes()!=raw:
                raise SourceError("browser_projection_identity_mismatch")
        else:
            with target.open("xb") as f:
                f.write(raw)
        # Existing registry reused; the actual document source remains the
        # root GET receipt. Derived links carry the projection identity for
        # independent Host validation, not a new grant.
        links=[]
        root_ref = next((s for s in sources if s["requested_url"]==url),None)
        for link in projection["links"]:
            item=dict(link)
            target_url=item["url"]
            if root_ref and policy_allows(policy,target_url,self.bank.base_url,domains):
                existing=self.registry.get("pages",entity_id(self.scope_id,"page",target_url))
                if existing is None:
                    existing=self.registry.put("pages","page",target_url,
                        {"title":item["label"],"source_url":root_ref["url"],"source_sha256":root_ref["sha256"],
                         "observed_at":root_ref["observed_at"],"rendered_projection_sha256":projection_sha,
                         "evidence_status":"rendered_link"},"page_id")
                item["page_id"]=existing["page_id"]
            links.append(item)
        text=projection["text"]
        if max_chars is not None and len(text)>max_chars:
            text=text[:max_chars]
            warnings.append("agent_selected_text_presentation_limit")
        return response("partial" if warnings else "ok",
            {"url":projection["url"],"text":text,"links":links,"projection_sha256":projection_sha,
             "rendered":view is not None,"denied_resources":view.denied_count if view else 0},
            sources=sources,freshness="live",warnings=warnings,
            coverage={"method":"controlled_browser_render","failures":failure_data,
                      "automatic_traversal":False,"browser_direct_network":False,
                      "denied_public_resources":list(view.denied_public) if view else [],
                      "diagnostics_truncated":view.diagnostics_truncated if view else False})

    def _read_url(self, url, *, max_chars, prior=None, deny_redirect=False, public_referrer=None):
        result = self._fetch(url, accept="text/html, application/xhtml+xml, application/json, application/xml, text/xml, application/pdf, text/plain, */*",
                             **({"redirect_authorizer": lambda *_: False} if deny_redirect or public_referrer else {}),
                             **({"public_referrer":public_referrer} if public_referrer else {}))
        src = result.source_ref()
        mime = result.content_type.split(";", 1)[0].strip().lower()
        body, final = result.body, result.final_url
        data = {"url": final, "content_type": mime, "bytes": len(body), "sha256": result.sha256}
        warnings, candidates = [], []
        status = "ok"
        domains = set(self.bank.official_domains)
        if mime in ("text/html", "application/xhtml+xml"):
            if is_public_access_interstitial(body, result.response_charset):
                # Do not register this as fetched content or expose script or
                # challenge identifiers. Preserve only the actual source receipt.
                return response("partial", {**data,"public_access_intermediary":True,"text":"","links":[],"forms":[]},
                                sources=[src],freshness=result.freshness,warnings=[INTERSTITIAL_WARNING],
                                coverage={"public_content_available":False,"automatic_traversal":False})
            parsed = parse_html(body, url=final, allowed_domains=domains, max_text=max_chars,
                                source_encoding=result.response_charset,reviewed_display_selectors=tuple(self.bank.reviewed_display_selectors))
            data.update(title=parsed["title"], text=parsed["text"], headings=parsed["heading_rows"],
                        tables=parsed["tables"], lists=parsed["lists"], key_values=parsed["key_values"],
                        contact_channels=parsed["contact_channels"],
                        structured_data=_redact_structured(parsed["structured_data"]),
                        forms=_form_observations(body, final, domains),
                        truncated=parsed["truncated"])
            warnings.extend(parsed["extraction_warnings"])
            if parsed.get("embedded_documents"):
                data["embedded_documents"]=parsed["embedded_documents"]
            searches = []
            from .public_search_contract import verify_public_search_contract, PublicSearchContractError
            for search_id, contract in self.bank.public_search_contracts.items():
                try:
                    verify_public_search_contract(body, final, contract, observed_source_sha256=result.sha256)
                except PublicSearchContractError:
                    continue
                searches.append({"search_id": search_id, "fields": contract["fields"], "network_authority": False})
            if searches:
                data["public_searches"] = searches
            # Preserve the original visible Unicode beside the existing normalized
            # representation so adjudication can distinguish script normalization
            # from loss of meaning (notably Persian digits).
            original_soup = BeautifulSoup(body,"html.parser",from_encoding=result.response_charset)
            original_root = original_soup.find("main") or original_soup.find(id="main") or original_soup.find("article") or original_soup.body or original_soup
            for node in original_root.select("script,style,noscript,template"):
                node.decompose()
            original = " ".join(original_root.get_text(" ",strip=True).split())
            data["source_text"] = original[:max_chars]
            if max_chars is not None and len(original) > max_chars:
                data["truncated"] = True
            for link in parsed["link_occurrences"]:
                target, eligible = _safe_observation(link.get("url") or "", final, domains) if link.get("url") else (None, False)
                visible = link.get("visibility_status") != "hidden_or_nonvisible_markup"
                item = {"url": target, "label": link.get("text"), "occurrence_id": link["occurrence_id"],
                        "label_raw": link.get("label_raw"), "context": link.get("context"),
                        "context_type": link.get("context_type"), "context_location": link.get("context_location"),
                        "source_url": final, "source_sha256": result.sha256, "observed_at": result.observed_at,
                        "classification": ("internal_allowed" if eligible else link["classification"]), "visible": visible,
                        "destination_fetched": False, "authorization": "not_granted_by_observation"}
                # Record only actual same-scope links as read-page candidates;
                # Host must independently validate a selected candidate.
                if eligible and visible and target != final:
                    stored = self.registry.put("pages","page",target,
                        {"title":link.get("text"),"source_url":final,"source_sha256":result.sha256,
                         "observed_at":result.observed_at,"link_occurrence_id":link["occurrence_id"],
                         "evidence_status":"observed_link"},"page_id", observation_only=True)
                    item["page_id"] = stored["page_id"]
                    item["destination_fetched"] = stored.get("evidence_status") == "fetched"
                candidates.append(item)

            assets = _asset_observations(body, final, domains, result.response_charset)
            candidates.extend(self._register_observations(assets, final, result))
            data["assets"] = [c for c in candidates if c.get("kind")]
            data["links"] = candidates
            if assets and not original.strip():
                status = "partial"
                warnings.append("script_dependent_content_observed")
            if data["truncated"]:
                status = "partial"
                warnings.append("agent_selected_text_presentation_limit")
        elif mime in ("application/javascript", "text/javascript", "application/ecmascript", "text/ecmascript"):
            # Never execute source code or claim that a bundle is rendered page
            # content. Do not emit whole bundles (possible embedded credentials).
            candidates = self._register_observations(
                _script_observations(body, final, domains, result.response_charset), final, result)
            data["links"] = candidates
            data["assets"] = candidates
            status = "partial"
            warnings.append("javascript_resource_observed_not_executed")
        elif mime in ("application/json",) or mime.endswith("+json"):
            recipes = self.bank.configured_gets
            candidates, reviewed_fields = configured_candidates(
                body, final, result.observed_at, recipes, domains)
            if reviewed_fields is not None:
                # The config is not general business content. Reveal only its
                # independently reviewed public base URL, never other fields.
                data["structured_data"] = reviewed_fields
                verified = []
                for item in candidates:
                    recipe = next(r for r in recipes if r["config_url"] == final
                                  and r["base_url"].rstrip("/") + r["operation_path"] == item["url"].split("?")[0])
                    if all((self.registry.get("pages", entity_id(self.scope_id, "page", proof["url"])) or {}).get(
                        "content_source_sha256") == proof["sha256"] for proof in recipe["script_proofs"]):
                        verified.append(item)
                data["links"] = self._register_observations(verified, final, result)
                data["assets"] = data["links"]
                status = "partial"
                warnings.append("configuration_observed_reviewed_operation_not_fetched")
            else:
                data["structured_data"] = _redact_structured(parse_structured_json(body, max_bytes=len(body)))
        elif mime in ("application/xml", "text/xml"):
            # Existing sitemap parser returns observed URLs only. No traversal.
            urls = parse_sitemap_xml(body, base_url=final, allowed_domains=domains, limit=len(body))
            for target in urls:
                target, eligible = _safe_observation(target, final, domains)
                if eligible:
                    stored = self.registry.get("pages", entity_id(self.scope_id, "page", target))
                    if stored is None:
                        stored = self.registry.put("pages", "page", target,
                            {"source_url": final, "source_sha256": result.sha256,
                             "observed_at": result.observed_at, "evidence_status": "observed_sitemap"},
                            "page_id")
                    candidates.append({"url": target, "page_id": stored["page_id"],
                        "source_url": final, "source_sha256": result.sha256,
                        "observed_at": result.observed_at, "authorization": "not_granted_by_observation"})
            data["links"] = candidates
            if not candidates:
                data["text"] = body.decode("utf-8", errors="replace")[:max_chars]
                if max_chars is not None and len(body.decode("utf-8", errors="replace")) > max_chars:
                    status = "partial"
                    warnings.append("agent_selected_text_presentation_limit")
        elif mime.startswith("text/"):
            decoded = body.decode(result.response_charset or "utf-8-sig", errors="replace")
            data["text"] = decoded[:max_chars]
            if max_chars is not None and len(decoded) > max_chars:
                status = "partial"
                warnings.append("agent_selected_text_presentation_limit")
        elif mime in ("application/pdf", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"):
            if max_chars is None:
                status = "partial"
                warnings.append("document_observed_choose_extraction_presentation_limit")
            else:
                data["document"] = parse_document(body, url=final, content_type=mime, max_chars=max_chars)
                warnings.extend(data["document"].get("extraction_warnings", []))
        else:
            status = "partial"
            warnings.append("observed_media_requires_reviewed_specialized_decoder")
        if warnings and status == "ok":
            status = "partial"
        # Preserve observed parent provenance for a selected linked destination.
        record = {**(prior or {}), "title": data.get("title"), "actual_content_type": mime,
                  "content_source_url": final, "content_source_sha256": result.sha256,
                  "content_observed_at": result.observed_at, "evidence_status": "fetched",
                  "search_content": searchable_content({k:v for k,v in data.items() if k != "links"})}
        if prior is None:
            record.update(source_url=final, source_sha256=result.sha256, observed_at=result.observed_at)
        page = self.registry.put("pages", "page", url, record, "page_id")
        data["page_id"] = page["page_id"]
        return response(status, data, sources=[src], freshness=result.freshness,
            warnings=warnings, coverage={"scope": "agent_selected_source_only", "automatic_traversal": False})

    def _register_observations(self, assets, final, result):
        candidates = []
        for asset in assets:
            review = asset.get("requires_review", False)
            item = {"url": asset["url"], "label": asset["kind"], "kind": asset["kind"],
                    "occurrence_id": asset["occurrence_id"], "source_url": final,
                    "source_sha256": result.sha256, "observed_at": result.observed_at,
                    "classification": "requires_independent_review" if review else (
                        "internal_allowed" if asset["eligible"] else "external_or_unapproved"),
                    "destination_fetched": False, "authorization": (
                        "requires_independently_reviewed_GET_contract" if review else "not_granted_by_observation")}
            # API references can be identified without dispatch. Host must
            # validate the exact independently reviewed GET and raw occurrence.
            if (asset["eligible"] or review) and asset["url"] != final:
                stored = self.registry.put("pages", "page", asset["url"],
                    {"title": asset["kind"], "source_url": final, "source_sha256": result.sha256,
                     "observed_at": result.observed_at, "link_occurrence_id": asset["occurrence_id"],
                     "evidence_status": "observed_api_candidate" if review else "observed_asset"},
                    "page_id", observation_only=True)
                item["page_id"] = stored["page_id"]
                item["destination_fetched"] = stored.get("evidence_status") == "fetched"
            candidates.append(item)
        return candidates

    def _list_pages(self, category_id=None, include_descendants=False, limit=50, page_token=None):
        if category_id is not None and self.registry.get("categories", category_id) is None:
            return response("not_found", {"items":[]}, warnings=["category_id_not_observed"])
        rows = sorted((r for r in self.registry.values("pages") if category_id is None or r.get("category_id") == category_id), key=lambda r:r["page_id"])
        rows = [{k:v for k,v in r.items() if k != "search_content"} for r in rows]
        page, token = self._page_slice(rows, page_token, self._limit(limit))
        return response("ok" if page else "not_found", {"items":page, "next_page_token":token},
            coverage={"observed_only":True,"network_dispatches":0,"total_observed":len(rows)})

    def _search(self, query, category_id=None, content_type=None, limit=20):
        q = normalize_search(query)
        if not q:
            raise ValueError("empty_search")
        rows = []
        for r in sorted(self.registry.values("pages"),key=lambda r:r["page_id"]):
            if category_id is not None and r.get("category_id") != category_id:
                continue
            if content_type is not None and r.get("actual_content_type") != content_type:
                continue
            if q in normalize_search(str(r.get("title") or "") + " " + str(r.get("search_content") or "")):
                rows.append({k:v for k,v in r.items() if k != "search_content"})
        return response("ok" if rows else "not_found", {"items":rows[:self._limit(limit)]},
            coverage={"observed_only":True,"network_dispatches":0,"total_observed_matches":len(rows)})
