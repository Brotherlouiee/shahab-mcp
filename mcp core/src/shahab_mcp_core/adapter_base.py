from __future__ import annotations
from datetime import datetime, timezone
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
from .contracts import TOOLS
from .models import MCPResponse, response
from .parsers import entity_id, parse_html, parse_structured_json, searchable_text
from .profile import LoadedProfile
from .registry import PublicRegistry
from .source import FetchResult, SourceClient, SourceError

class AdapterBase:
    def __init__(self, profile: LoadedProfile, client: SourceClient | None = None, registry: PublicRegistry | None = None, tool_specs=TOOLS):
        self.profile=profile; self.client=client or SourceClient(profile); self.registry=registry or PublicRegistry(profile); self.bank=profile.profile
        self.tool_specs=tuple(tool_specs); self.tool_names={spec.name for spec in self.tool_specs}
    def call(self, tool_name: str, arguments: dict) -> MCPResponse:
        if tool_name not in self.tool_names:return response("not_supported",warnings=["unknown_tool"])
        method=getattr(self,"_"+tool_name,None)
        if method is None:return response("not_supported",warnings=["adapter_method_not_configured"])
        try:return method(**arguments)
        except SourceError as exc:
            blocked=exc.code in {"blocked","timeout","network_unavailable","transport_error","redirect_limit","redirect_invalid"} or exc.status_code in {401,403,429}
            return response("blocked" if blocked else "error",freshness="offline",warnings=[exc.code],error={"code":exc.code,"message":"Public source could not be read or validated"})
        except (ValueError,KeyError,TypeError) as exc:
            return response("error",warnings=["invalid_source_or_argument",type(exc).__name__],error={"code":"invalid_source_or_argument","message":"Source data or arguments could not be validated"})
        except Exception as exc:
            return response("error",warnings=["adapter_unexpected_error",type(exc).__name__],error={"code":"adapter_unexpected_error","message":"Adapter could not safely process the public source"})
    def _urls(self, route: str) -> list[str]:return list(self.bank.source_routes.get(route,[]))
    @staticmethod
    def _source_rows(results: list[FetchResult]) -> list[dict]:
        found={}
        for result in results:
            ref=result.source_ref()
            key=(ref.get("requested_url"),ref.get("url"),ref.get("observed_at"),ref.get("status_code"))
            found[key]=ref
        return list(found.values())
    @staticmethod
    def _freshness(results: list[FetchResult]) -> str:
        states={x.freshness for x in results};return "live" if "live" in states else "cached" if "cached" in states else "offline"
    def _unconfigured(self, route: str, data=None) -> MCPResponse:
        return response("not_supported",data or {},coverage={"route":route,"configured":False},warnings=["public_route_not_configured"])
    @staticmethod
    def _limit(value: int, maximum: int=100) -> int:return max(1,min(int(value),maximum))
    @staticmethod
    def _page_slice(rows: list, token: str|None, limit: int):
        try:offset=max(0,int(token or 0))
        except (TypeError,ValueError):raise ValueError("invalid_page_token")
        selected=rows[offset:offset+limit];return selected,str(offset+limit) if offset+limit<len(rows) else None
    def _register_page(self,url,parsed,category_id,source,*,node_type="page",parent_id=None):
        row={"title":parsed.get("title") or url,"summary":parsed.get("text","")[:500],"category_id":category_id,
             "node_type":node_type,"source_url":source.final_url,"source_sha256":source.sha256,"observed_at":source.observed_at,
             "access_status":"observed","parent_ids":[parent_id] if parent_id else [],"content_type":source.content_type,
              "search_content":searchable_text(parsed),"content_source_url":source.final_url,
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
        return self.registry.put("categories","category",url,row,"category_id",identity_key=key)
    def _fetch_html_route(self,route,*,refresh=False):
        urls=self._urls(route);results=[];records=[]
        for url in urls[:50]:
            result=self.client.fetch(url,force_refresh=refresh);results.append(result);category=self._category(route,url,title=route.replace("_"," "),source=result)
            if result.content_type in {"application/json","application/ld+json"} or result.content_type.endswith("+json"):
                structured=parse_structured_json(result.body,max_bytes=self.bank.runtime.max_response_bytes)
                parsed={"title":route,"text":"","headings":[],"links":[],"external_references":[],"tables":[],"structured_data":structured}
                page=self._register_page(url,parsed,category["category_id"],result,node_type="page")
                records.append({"page":page,"parsed":parsed,"result":result})
            elif result.content_type in {"text/html","application/xhtml+xml","application/xml","text/xml",""}:
                parsed=parse_html(result.body,url=result.final_url,allowed_domains=self.bank.official_domains)
                page=self._register_page(url,parsed,category["category_id"],result,node_type="category" if route in {"services","news","documents","faq","branches","contact","digital_systems"} else "page")
                records.append({"page":page,"parsed":parsed,"result":result})
            else:records.append({"page":None,"parsed":None,"result":result})
        return results,records

def safe_link_for_bank(url: str, profile) -> str|None:
    parsed=urlsplit(url)
    if parsed.scheme!="https" or parsed.hostname not in profile.official_domains or parsed.username or parsed.password or parsed.port not in (None,443) or parsed.fragment:return None
    return parsed.geturl()

