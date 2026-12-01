from __future__ import annotations
from .models import response
from .parsers import parse_html, parse_service_cards, searchable_text
from .source import SourceError

class CatalogMixin:
    def _sitemap(self, refresh=False, limit=100, page_token=None):
        """Return only already registered nodes and configured categories; never crawl."""
        for key, route_urls in self.bank.category_routes.items():
            for route_url in route_urls:
                self._category(key, route_url, title=key.replace("_", " "))
        rows = self.registry.values("pages") + self.registry.values("categories")
        rows.sort(key=lambda item: (item.get("node_type", ""), item.get("title", ""),
                                    item.get("page_id", item.get("category_id", ""))))
        selected, next_token = self._page_slice(rows, page_token, self._limit(limit, 200))
        status = "partial" if selected else "not_found"
        return response(status, {"items": selected, "next_page_token": next_token},
                        freshness="cached", coverage={"observed_nodes": len(rows),
                        "automatic_discovery": False},
                        warnings=["sitemap returns registered observations only; automatic link traversal is disabled"])

    def _categories(self,parent_id=None,query=None,limit=50):
        for key, route_urls in self.bank.category_routes.items():
            for route_url in route_urls:
                self._category(key, route_url, title=key.replace("_", " "))
        rows=self.registry.values('categories')
        rows += [r for r in self.registry.values('pages') if r.get('node_type') in {'category','root'}]
        if parent_id: rows=[r for r in rows if parent_id in r.get('parent_ids',[])]
        if query: rows=[r for r in rows if query.casefold() in r.get('title','').casefold()]
        unique={r.get('category_id') or r.get('page_id'):r for r in rows}
        return response('ok' if unique else 'not_found',{'items':list(unique.values())[:self._limit(limit,200)]},freshness='cached',coverage={'automatic_discovery':False},warnings=['only configured or previously observed categories are returned'])

    def _list_pages(self,category_id,include_descendants=False,limit=50,page_token=None):
        rows=[r for r in self.registry.values('pages') if r.get('category_id')==category_id or (include_descendants and category_id in r.get('parent_ids',[]))]
        page,next_token=self._page_slice(rows,page_token,self._limit(limit,200))
        return response('ok' if page else 'not_found',{'items':page,'next_page_token':next_token},freshness='cached',coverage={'registered_pages':len(rows)})

    def _read_page(self,page_id,max_chars=12000):
        row=self.registry.get('pages',page_id)
        if not row:return response('not_found',warnings=['page_id_not_observed'])
        url=row.get('url')
        if not url:return response('error',warnings=['registry_url_missing'])
        result=self.client.fetch(url)
        if result.content_type in {'application/json','application/ld+json'} or result.content_type.endswith('+json'):
            from .parsers import parse_structured_json
            structured=parse_structured_json(result.body,max_bytes=self.bank.runtime.max_response_bytes,max_nodes=2000)
            self.registry.put("pages","page",url,{**row,"search_content":searchable_text(structured),
                "content_source_url":result.final_url,"content_source_sha256":result.sha256,
                "content_observed_at":result.observed_at}, "page_id")
            return response('ok',{'page_id':page_id,'title':row.get('title'),'structured_data':structured,
                'lists':[],'key_values':[]},sources=[result.source_ref()],freshness=result.freshness)
        if not result.content_type.startswith(('text/','application/xhtml+xml','application/xml')):return response('error',sources=[result.source_ref()],freshness=result.freshness,warnings=['source_not_html'])
        parsed=parse_html(result.body,url=result.final_url,allowed_domains=self.bank.official_domains,max_text=self._limit(max_chars,40000))
        self._register_page(url,parsed,row.get('category_id'),result,node_type=row.get('node_type','page'))
        return response('ok',{'page_id':page_id,'title':parsed['title'],'text':parsed['text'],'headings':parsed['headings'],
            'links':parsed['links'],'tables':parsed['tables'],'lists':parsed.get('lists',[]),
            'key_values':parsed.get('key_values',[]),'structured_data':parsed.get('structured_data',[])},
            sources=[result.source_ref()],freshness=result.freshness)

    def _services(self,category_id=None,limit=50,page_token=None):
        urls=self._urls('services')
        if not urls:return self._unconfigured('services')
        results,records=self._fetch_html_route('services')
        rows=[]
        for rec in records:
            result=rec['result']
            if not result.content_type.startswith(('text/','application/xhtml+xml')):continue
            rows.extend(parse_service_cards(result.body,url=result.final_url,profile=self.bank,source_sha256=result.sha256,observed_at=result.observed_at))
        unique={}
        for item in rows:
            existing=next((r for r in self.registry.values("services") if r.get("url")==item["url"]),None)
            if existing:
                for key in ("search_content","content_source_url","content_source_sha256","content_observed_at"):
                    if key in existing:item[key]=existing[key]
            stored=self.registry.put('services','service',item['url'],item,'service_id')
            unique[stored["service_id"]]=stored
        rows=list(unique.values())
        if not self.bank.selectors.get('service_card'):
            return response('not_supported',{'items':[]},sources=self._source_rows(results),freshness=self._freshness(results),warnings=['service_card_selector_not_configured'])
        if category_id:rows=[x for x in rows if x.get('category_id')==category_id]
        selected,next_token=self._page_slice(rows,page_token,self._limit(limit,200))
        return response('ok' if selected else 'not_found',{'items':selected,'services':selected,'next_page_token':next_token},sources=self._source_rows(results),freshness=self._freshness(results))

    def _service_details(self,service_id):
        row=self.registry.get('services',service_id)
        if not row:return response('not_found',warnings=['service_id_not_observed'])
        result=self.client.fetch(row['url'])
        parsed=parse_html(result.body,url=result.final_url,allowed_domains=self.bank.official_domains)
        stored=self.registry.put("services","service",row["url"],{**row,
            "search_content":searchable_text(parsed),"content_source_url":result.final_url,
            "content_source_sha256":result.sha256,"content_observed_at":result.observed_at},"service_id")
        return response('ok',{'service_id':stored["service_id"],'title':parsed['title'] or row.get('title'),
            'text':parsed['text'],'headings':parsed['headings'],'tables':parsed['tables'],
            'lists':parsed.get('lists',[]),'key_values':parsed.get('key_values',[]),
            'structured_data':parsed.get('structured_data',[]),'links':parsed['links'],
            'completeness':'observed_structure_only'},sources=[result.source_ref()],freshness=result.freshness)

    def _search(self,query,category_id=None,content_type=None,limit=20):
        normalized=searchable_text(query,max_chars=500)
        if not normalized:raise ValueError('query_required')
        rows=[];indexed=0
        for bucket in ('pages','services','documents'):
            for item in self.registry.values(bucket):
                indexed+=1
                if category_id and item.get('category_id')!=category_id:continue
                actual_type=item.get('content_type') or item.get('service_type') or item.get('document_type')
                if content_type and actual_type!=content_type:continue
                fields={key:searchable_text(item.get(key),max_chars=40000) for key in
                        ('title','summary','url','document_type','search_content')}
                matches=[key for key,value in fields.items() if normalized in value]
                if not matches:continue
                matched=next((fields[key] for key in matches if fields[key]),"")
                pos=matched.find(normalized)
                rows.append({**item,"matched_fields":matches,"match_type":"previously_read_content" if "search_content" in matches else "metadata",
                    "snippet":matched[max(0,pos-120):pos+len(normalized)+180] if pos>=0 else matched[:300]})
        return response('ok' if rows else 'not_found',{'items':rows[:self._limit(limit,100)],
            'search_scope':'registered_and_previously_read_content','whole_site_search':False},
            freshness='cached',coverage={'indexed_items':indexed,'whole_site_search':False})


