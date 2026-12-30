from __future__ import annotations
from datetime import datetime, timezone
from hashlib import sha256
import json
from urllib.parse import urlsplit
from uuid import uuid4
from bs4 import BeautifulSoup
from .contracts import TOOLS
from .models import MCPResponse, response
from .parsers import entity_id, parse_html, parse_structured_json, searchable_text, searchable_content
from .profile import LoadedProfile, LoadedSiteProfile
from .registry import PublicRegistry
from .source import FetchResult, SourceClient, SourceError
from .authorization import ReadAuthorizationProvider

class RouteResults(list):
    def __init__(self):super().__init__();self.failures=[]

class AdapterBase:
    def __init__(self, profile: LoadedProfile | LoadedSiteProfile, client: SourceClient | None = None, registry: PublicRegistry | None = None, tool_specs=TOOLS, *, authorization_provider: ReadAuthorizationProvider | None = None):
        self.profile=profile; self.client=client or SourceClient(profile); self.registry=registry or PublicRegistry(profile); self.bank=profile.profile
        self.authorization_provider=authorization_provider
        self.scope_id=profile.profile.site_id if isinstance(profile, LoadedSiteProfile) else profile.profile.bank_id
        if authorization_provider is not None and hasattr(self.client,"set_budget_authority"):
            self.client.set_budget_authority(authorization_provider)
        self.session_id=uuid4().hex
        self._observed_references={}
        self.tool_specs=tuple(tool_specs); self.tool_names={spec.name for spec in self.tool_specs}
    def call(self, tool_name: str, arguments: dict) -> MCPResponse:
        if tool_name not in self.tool_names:return response("not_supported",warnings=["unknown_tool"])
        method=getattr(self,"_"+tool_name,None)
        if method is None:return response("not_supported",warnings=["adapter_method_not_configured"])
        try:return method(**arguments)
        except SourceError as exc:
            blocked=exc.code in {"blocked","blocked_destination","deadline_exceeded","timeout","network_unavailable","transport_error","dns_error","tls_error","redirect_limit","redirect_loop","redirect_invalid","redirect_unauthorized","redirect_authorization_error","request_budget_exhausted","request_budget_authority_unavailable","request_budget_authority_error"} or exc.status_code in {401,403,429}
            details={"code":exc.code,"message":"Public source could not be read or validated",
                "network_attempts":str(exc.network_attempts),"response_body_bytes":str(exc.response_body_bytes)}
            # Retain only the numeric HTTP status observed from the peer; never expose response bodies or headers.
            if type(exc.status_code) is int and 100 <= exc.status_code <= 599:
                details["status_code"] = str(exc.status_code)
            if hasattr(exc,"diagnostic"):
                details["diagnostic_json"] = json.dumps(exc.diagnostic,separators=(",",":"))
            if exc.redirect_chain:details["redirect_chain_json"]=json.dumps(exc.redirect_chain,ensure_ascii=False,separators=(",",":"))
            return response("blocked" if blocked else "error",freshness="offline",warnings=[exc.code],error=details)
        except (ValueError,KeyError,TypeError) as exc:
            return response("error",warnings=["invalid_source_or_argument",type(exc).__name__],error={"code":"invalid_source_or_argument","message":"Source data or arguments could not be validated"})
        except Exception as exc:
            return response("error",warnings=["adapter_unexpected_error",type(exc).__name__],error={"code":"adapter_unexpected_error","message":"Adapter could not safely process the public source"})
    def _read_contract(self, operation, filters, *, limit=None, incremental_consumer=None):
        from .read_flow import execute
        return execute(self.client, self.session_id, operation, filters, limit=limit,
                       incremental_consumer=incremental_consumer)

    def _urls(self, route: str) -> list[str]:return list(self.bank.source_routes.get(route,[]))
    def _fetch(self,url: str,*,operation="read_source",redirect_authorizer=None,**kwargs):
        # Core routes fail closed on redirects unless a trusted caller supplies
        # exact per-hop authorization. Host membership alone is not sufficient.
        provider=self.authorization_provider
        if redirect_authorizer is not None:
            authorizer=redirect_authorizer
        elif provider is not None:
            authorizer=lambda current,target,status,method:provider.authorize_redirect(
                bank_id=self.scope_id,session_id=self.session_id,operation=operation,
                current_url=current,target_url=target,status_code=status,method=method) is True
        else:
            authorizer=lambda current,target,status,method:False
        cache_authorizer=None;replay_authorizer=None
        if provider is not None:
            cache_authorizer=lambda result:provider.authorize_cache(bank_id=self.scope_id,session_id=self.session_id,
                operation=operation,method=result.method,exact_url=result.requested_url,
                request_sha256=result.request_sha256,source=result.source_ref()) is True
            replay_authorizer=lambda result:provider.authorize_replay(bank_id=self.scope_id,session_id=self.session_id,
                operation=operation,method=result.method,request_sha256=result.request_sha256,
                artifact={**result.source_ref(),"replay_metadata":result.replay_metadata}) is True
        return self.client.fetch(url,operation=operation,redirect_authorizer=authorizer,
            cache_authorizer=cache_authorizer,replay_authorizer=replay_authorizer,**kwargs)
    @staticmethod
    def _source_rows(results: list[FetchResult]) -> list[dict]:
        found={}
        for result in results:
            if isinstance(result,dict):
                found[(result.get('requested_url'),result.get('status'),result.get('error_code'))]=result
                continue
            ref=result.source_ref()
            key=(ref.get("requested_url"),ref.get("url"),ref.get("observed_at"),ref.get("status_code"))
            found[key]=ref
        return list(found.values())+list(getattr(results,'failures',[]))
    @staticmethod
    def _freshness(results: list[FetchResult]) -> str:
        states={x.freshness for x in results}
        if not states:return "offline"
        if len(states)>1:return "mixed"
        return next(iter(states))
    @staticmethod
    def _route_status(results, success_status):
        failures=getattr(results,'failures',[])
        if not failures:return success_status
        if results:return 'partial'
        blocked={'blocked','blocked_destination','deadline_exceeded','timeout','network_unavailable','transport_error','dns_error','tls_error','redirect_limit','redirect_loop','redirect_invalid','redirect_unauthorized','redirect_authorization_error','request_budget_exhausted','request_budget_authority_error','request_budget_authority_unavailable'}
        return 'blocked' if any(x.get('error_code') in blocked or x.get('status_code') in {401,403,429} for x in failures) else 'error'
    @staticmethod
    def _route_warnings(results):
        return ['one_or_more_configured_sources_failed'] if getattr(results,'failures',[]) else []
    @staticmethod
    def _route_error(results):
        failures=getattr(results,'failures',[])
        if failures and not results:
            code=failures[0].get('error_code','source_unavailable')
            return {'code':code,'message':'Public source could not be read or validated'}
        return None
    def _unconfigured(self, route: str, data=None) -> MCPResponse:
        return response("not_supported",data or {},coverage={"route":route,"configured":False},warnings=["public_route_not_configured"])
    @staticmethod
    def _limit(value: int) -> int:
        if type(value) is not int or value < 1:
            raise ValueError("invalid_delivery_limit")
        return value
    @staticmethod
    def _page_slice(rows: list, token: str|None, limit: int):
        try:offset=max(0,int(token or 0))
        except (TypeError,ValueError):raise ValueError("invalid_page_token")
        selected=rows[offset:offset+limit];return selected,str(offset+limit) if offset+limit<len(rows) else None
    def _parse_html(self,raw,*,url,route=None,operation=None,max_text=40000,adapter_override=None):
        """Apply extraction rules in order: default, route, operation, adapter override."""
        config=self.bank.content_extraction
        root=None;removals=["script","style","noscript","template"];rule_ids=[]
        rules=[config.default]
        if route:rules.append(config.by_route.get(route))
        if operation:rules.append(config.by_operation.get(operation))
        for rule in rules:
            if not rule:continue
            if rule.root_selector is not None:root=rule.root_selector
            removals.extend(rule.remove_selectors)
            if rule.rule_id:rule_ids.append(rule.rule_id)
        if adapter_override is not None:
            if not isinstance(adapter_override,dict) or set(adapter_override)-{"root_selector","remove_selectors"}:
                raise ValueError("adapter_content_override_invalid")
            if "root_selector" in adapter_override:
                if not isinstance(adapter_override["root_selector"],str) or not adapter_override["root_selector"].strip():
                    raise ValueError("adapter_content_root_override_invalid")
                root=adapter_override["root_selector"]
            extra=adapter_override.get("remove_selectors",[])
            if not isinstance(extra,(list,tuple)) or any(not isinstance(x,str) or not x.strip() for x in extra):
                raise ValueError("adapter_content_removal_override_invalid")
            removals.extend(extra);rule_ids.append("adapter_override")
        return parse_html(raw,url=url,allowed_domains=self.bank.official_domains,max_text=max_text,
            content_root_selector=root,remove_selectors=tuple(dict.fromkeys(removals)),
            extraction_rule_id="+".join(rule_ids) if rule_ids else None)
    def _register_page(self,url,parsed,category_id,source,*,node_type="page",parent_id=None,source_route=None):
        row={"title":parsed.get("title") or url,"summary":parsed.get("text","")[:500],"category_id":category_id,
             "node_type":node_type,"source_url":source.final_url,"source_sha256":source.sha256,"observed_at":source.observed_at,
             "source_route":source_route,
             "access_status":"observed","parent_ids":[parent_id] if parent_id else [],"content_type":source.content_type,
              "search_content":searchable_content(parsed),"content_source_url":source.final_url,
              "content_source_sha256":source.sha256,"content_observed_at":source.observed_at}
        stored=self.registry.put("pages","page",url,row,"page_id")
        if category_id:
            self.registry.put_relation("page_belongs_to_category",stored["page_id"],category_id,{
                "source_url":source.final_url,"source_sha256":source.sha256,"observed_at":source.observed_at,
                "evidence_type":"configured_source_route","details":{"node_type":node_type}})
        return stored
    def _category(self,key,url=None,*,title=None,source=None):
        if not url:raise ValueError("category_source_url_required")
        row={"title":title or key.replace("_"," ").title(),"category_type":"configured_route",
             "source_url":source.final_url if source else url,"source_sha256":source.sha256 if source else None,
             "observed_at":source.observed_at if source else None,"evidence_status":"observed" if source else "configured_not_fetched",
             "source_urls":[{"url":url,"source_url":source.final_url if source else url,
                 "source_sha256":source.sha256 if source else None,"observed_at":source.observed_at if source else None,
                 "evidence_status":"observed" if source else "configured_not_fetched"}]}
        aliases=self.bank.category_aliases.get(key)
        if aliases:row["category_aliases"]=aliases
        return self.registry.put("categories","category",url,row,"category_id",identity_key=key)
    def _fetch_html_route(self,route,*,refresh=False):
        urls=self._urls(route);results=RouteResults();records=[]
        for url in urls:
            try:result=self._fetch(url,force_refresh=refresh)
            except SourceError as exc:
                results.failures.append({'requested_url':url,'url':url,'status':'error','error_code':exc.code,
                    'status_code':exc.status_code,'freshness':'offline','observed_at':None,'sha256':None,
                    'network_attempts':exc.network_attempts,'response_body_bytes':exc.response_body_bytes})
                if exc.code in {"deadline_exceeded","timeout"}:
                    kind=getattr(exc,"diagnostic",{}).get("transport_kind")
                    if kind is not None:
                        results.failures[-1]["transport_kind"]=kind
                # A spent per-source timeout is not the Host/request deadline.
                # Never repeat that source; the next distinct source must reserve
                # its own dispatch under the same authoritative remaining budget.
                if exc.code in {"request_budget_exhausted","request_budget_authority_error",
                                "request_budget_authority_unavailable"}:
                    break
                if exc.code=="deadline_exceeded" and exc.network_attempts==0:
                    break
                continue
            results.append(result);category=self._category(route,url,title=route.replace("_"," "),source=result)
            if result.content_type in {"application/json","application/ld+json"} or result.content_type.endswith("+json"):
                structured=parse_structured_json(result.body,max_bytes=self.bank.runtime.max_response_bytes)
                parsed={"title":route,"text":"","headings":[],"links":[],"external_references":[],"tables":[],"structured_data":structured}
                page=self._register_page(url,parsed,category["category_id"],result,node_type="page",source_route=route)
                records.append({"page":page,"parsed":parsed,"result":result})
            elif result.content_type in {"text/html","application/xhtml+xml","application/xml","text/xml",""}:
                parsed=self._parse_html(result.body,url=result.final_url,route=route)
                page=self._register_page(url,parsed,category["category_id"],result,node_type="category" if route in {"services","news","documents","faq","branches","contact","digital_systems"} else "page",source_route=route)
                records.append({"page":page,"parsed":parsed,"result":result})
            else:records.append({"page":None,"parsed":None,"result":result})
        return results,records

    def _record_observed_reference(self, link: dict, source: FetchResult, *, occurrence_index: int) -> dict:
        url=link.get("url")
        if not isinstance(url,str) or not url:return {}
        parent_hash=source.sha256
        occurrence_id=link.get("occurrence_id") or str(occurrence_index)
        identity=f"{self.bank.bank_id}\0{self.session_id}\0{parent_hash}\0{occurrence_id}\0{url}"
        reference_id=sha256(identity.encode("utf-8")).hexdigest()[:24]
        record={"reference_id":reference_id,"url":url,"bank_id":self.bank.bank_id,
            "session_id":self.session_id,"parent_source_url":source.final_url,
            "parent_source_sha256":parent_hash,"observed_at":source.observed_at,
            "href_raw":link.get("href_raw"),"label":link.get("text"),
            "context":link.get("context"),"context_type":link.get("context_type"),
            "occurrence_id":occurrence_id}
        self._observed_references[reference_id]=record
        return record

def safe_link_for_bank(url: str, profile) -> str|None:
    parsed=urlsplit(url)
    if parsed.scheme!="https" or parsed.hostname not in profile.official_domains or parsed.username or parsed.password or parsed.port not in (None,443) or parsed.fragment:return None
    return parsed.geturl()

