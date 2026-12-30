from __future__ import annotations
import re
from datetime import datetime, timezone
from .models import response
from .parsers import parse_html, parse_service_cards, searchable_text, searchable_content, normalize_search, safe_link
from .source import SourceError
from .banking import classify_service
from .authorization import ReadAuthorization

class CatalogMixin:
    def _sitemap(self, refresh=False, limit=100, page_token=None):
        """Refresh exact configured public roots, never traverse links automatically."""
        from .adapter_base import RouteResults

        for key, route_urls in self.bank.category_routes.items():
            for route_url in route_urls:
                self._category(key, route_url, title=key.replace("_", " "))

        results=RouteResults()
        refresh_targets={}
        skipped=0
        if refresh:
            # Publication/Host still owns the request budget and authorization.
            # Only exact configured source routes qualify; do not turn an observed
            # href into a new request or widen the current published destination.
            seeds={self.client.canonical_url(url)
                   for urls in self.bank.source_routes.values() for url in urls}
            roots=self.bank.category_routes or {key:urls for key,urls in self.bank.source_routes.items()
                                                if key!="rss"}
            for key, urls in roots.items():
                for url in urls:
                    canonical=self.client.canonical_url(url)
                    if canonical not in seeds:
                        skipped+=1
                        continue
                    refresh_targets.setdefault(canonical,[]).append((key,url))
            for canonical, memberships in refresh_targets.items():
                try:
                    result=self._fetch(canonical,force_refresh=True)
                except SourceError as exc:
                    results.failures.append({"requested_url":canonical,"url":canonical,
                        "status":"error","error_code":exc.code,"status_code":exc.status_code,
                        "freshness":"offline","observed_at":None,"sha256":None,
                        "network_attempts":exc.network_attempts,"response_body_bytes":exc.response_body_bytes})
                    if exc.code in {"request_budget_exhausted","request_budget_authority_error",
                                    "request_budget_authority_unavailable","deadline_exceeded"}:
                        break
                    continue
                results.append(result)
                for key,url in memberships:
                    category=self._category(key,url,title=key.replace("_"," "),source=result)
                    if result.content_type in {"text/html","application/xhtml+xml","application/xml","text/xml",""}:
                        parsed=self._parse_html(result.body,url=result.final_url,route=key,operation="sitemap")
                        self._register_page(url,parsed,category["category_id"],result,
                            node_type="category" if key in {"services","news","documents","faq","branches","contact","digital_systems"} else "page",
                            source_route=key)

        rows = self.registry.values("pages") + self.registry.values("categories")
        rows.sort(key=lambda item: (item.get("node_type", ""), item.get("title", ""),
                                    item.get("page_id", item.get("category_id", ""))))
        selected, next_token = self._page_slice(rows, page_token, self._limit(limit))
        status = "partial" if selected else "not_found"
        warnings=["sitemap returns registered observations only; automatic link traversal is disabled"]
        coverage={"observed_nodes":len(rows),"automatic_discovery":False}
        if not refresh:
            return response(status,{"items":selected,"next_page_token":next_token},
                            freshness="cached",coverage=coverage,warnings=warnings)
        coverage.update(refresh_requested=True,configured_refresh_targets=len(refresh_targets),
                        successful_refresh_sources=len(results),failed_refresh_sources=len(results.failures),
                        skipped_unpublished_category_sources=skipped)
        warnings.extend(self._route_warnings(results))
        if skipped:
            warnings.append("category_source_not_in_configured_public_source_routes")
        if not refresh_targets:
            warnings.append("no_configured_public_refresh_sources")
            status="not_supported"
        elif not results:
            status=self._route_status(results,status)
            if any(f["error_code"] in {"request_budget_exhausted","request_budget_authority_error",
                                       "request_budget_authority_unavailable"} for f in results.failures):
                status="blocked"
        return response(status,{"items":selected,"next_page_token":next_token},
                        sources=self._source_rows(results),freshness=self._freshness(results),
                        coverage=coverage,warnings=warnings,error=self._route_error(results))

    def _categories(self,parent_id=None,query=None,limit=50):
        for key, route_urls in self.bank.category_routes.items():
            for route_url in route_urls:
                self._category(key, route_url, title=key.replace("_", " "))
        rows=self.registry.values('categories')
        rows += [r for r in self.registry.values('pages') if r.get('node_type') in {'category','root'}]
        if parent_id: rows=[r for r in rows if parent_id in r.get('parent_ids',[])]
        if query:
            needle=normalize_search(query).casefold()
            rows=[r for r in rows if needle and any(needle in normalize_search(x).casefold()
                  for x in [r.get('title',''),r.get('category_key',''),*r.get('category_aliases',[])])]
        # A category_id on a page expresses membership, not page identity.
        unique={('page',r['page_id']) if r.get('page_id') else ('category',r['category_id']):r for r in rows}
        return response('ok' if unique else 'not_found',{'items':list(unique.values())[:self._limit(limit)]},freshness='cached',coverage={'automatic_discovery':False},warnings=['only configured or previously observed categories are returned'])

    def _list_pages(self,category_id,include_descendants=False,limit=50,page_token=None):
        rows=[r for r in self.registry.values('pages') if category_id in self._category_ids_for('pages',r)
              or (include_descendants and category_id in r.get('parent_ids',[]))]
        page,next_token=self._page_slice(rows,page_token,self._limit(limit))
        return response('ok' if page else 'not_found',{'items':page,'next_page_token':next_token},freshness='cached',coverage={'registered_pages':len(rows)})

    def _read_page(self,page_id=None,reference_id=None,max_chars=12000):
        if reference_id is not None:
            if page_id is not None:return response('blocked',warnings=['page_id_and_reference_id_are_mutually_exclusive'])
            return self._read_selected_reference(reference_id,max_chars=max_chars)
        if not page_id:return response('blocked',warnings=['page_id_or_reference_id_required'])
        row=self.registry.get('pages',page_id)
        if not row:return response('not_found',warnings=['page_id_not_observed'])
        url=row.get('url')
        if not url:return response('error',warnings=['registry_url_missing'])
        result=self._fetch(url)
        if result.content_type in {'application/json','application/ld+json'} or result.content_type.endswith('+json'):
            from .parsers import parse_structured_json
            structured=parse_structured_json(result.body,max_bytes=self.bank.runtime.max_response_bytes,max_nodes=2000)
            self.registry.put("pages","page",url,{**row,"search_content":searchable_content(structured),
                "content_source_url":result.final_url,"content_source_sha256":result.sha256,
                "content_observed_at":result.observed_at}, "page_id")
            return response('ok',{'page_id':page_id,'title':row.get('title'),'structured_data':structured,
                'lists':[],'key_values':[]},sources=[result.source_ref()],freshness=result.freshness)
        if not result.content_type.startswith(('text/','application/xhtml+xml','application/xml')):return response('error',sources=[result.source_ref()],freshness=result.freshness,warnings=['source_not_html'])
        parsed=self._parse_html(result.body,url=result.final_url,route=row.get('source_route'),operation='read_page',max_text=self._limit(max_chars))
        self._register_page(url,parsed,row.get('category_id'),result,node_type=row.get('node_type','page'),source_route=row.get('source_route'))
        data={'page_id':page_id,'title':parsed['title'],'text':parsed['text'],'headings':parsed['headings'],
            'text_truncated':parsed['truncated'],'truncated_text_characters':parsed['removal_report']['truncated_text_characters'],
            'links':parsed['links'],'tables':parsed['tables'],'lists':parsed.get('lists',[]),
            'key_values':parsed.get('key_values',[]),'structured_data':parsed.get('structured_data',[]),
            'extraction':{'status':parsed['extraction_status'],'rule_id':parsed.get('extraction_rule_id'),
                'root_selector':parsed.get('content_root_selector'),'remove_selectors':parsed.get('remove_selectors')}}
        return response('partial' if parsed['extraction_status']=='partial' else 'ok',data,
            sources=[result.source_ref()],freshness=result.freshness,warnings=parsed['extraction_warnings'])

    def _read_selected_reference(self,reference_id,max_chars=12000):
        reference=self._observed_references.get(reference_id)
        if not reference or reference.get('session_id')!=self.session_id or reference.get('bank_id')!=self.bank.bank_id:
            return response('blocked',warnings=['destination_not_observed_in_this_bank_session'],
                error={'code':'destination_not_observed_in_this_bank_session','origin':'mission_policy'})
        try:
            seed_urls={self.client.canonical_url(u) for u in self.bank.source_routes.get('digital_systems',[])}
            parent=self.client.canonical_url(reference.get('parent_source_url'))
        except (SourceError, ValueError, TypeError):
            parent=None
            seed_urls=set()
        if parent not in seed_urls or len(reference.get('parent_source_sha256',''))!=64:
            return response('blocked',warnings=['destination_parent_evidence_invalid'],
                error={'code':'destination_parent_evidence_invalid','origin':'mission_policy'})
        url=reference.get('url')
        # A selected destination is still bounded to this bank's existing exact
        # HTTPS allowlist. Authorization does not broaden the Profile allowlist.
        if not isinstance(url,str) or safe_link(url,url,self.bank.official_domains) is None:
            return response('blocked',warnings=['destination_outside_bank_allowlist'],
                error={'code':'destination_outside_bank_allowlist','origin':'mission_policy'})
        url=self.client.canonical_url(url)
        provider=self.authorization_provider
        if provider is None:
            return response('blocked',warnings=['host_authorization_provider_unavailable'],
                error={'code':'host_authorization_provider_unavailable','origin':'mission_policy'})
        try:
            grant=provider.authorize_read(bank_id=self.bank.bank_id,session_id=self.session_id,
                operation='read_selected_destination',exact_url=url,reference=dict(reference))
        except Exception:
            grant=None
        if not isinstance(grant,ReadAuthorization) or not grant.valid_for(bank_id=self.bank.bank_id,session_id=self.session_id,
                operation='read_selected_destination',exact_url=url,method=getattr(grant,'method','')):
            return response('blocked',warnings=['destination_authorization_missing_or_invalid'],
                error={'code':'destination_authorization_missing_or_invalid','origin':'mission_policy'})
        try:
            if grant.method=='POST':
                result=self.client.post_read(url,grant,bank_id=self.bank.bank_id,session_id=self.session_id,
                    operation='read_selected_destination',max_bytes=self.bank.runtime.max_response_bytes)
            elif grant.method=='GET':
                result=self._fetch(url,operation='read_selected_destination',
                    max_bytes=min(grant.max_bytes,self.bank.runtime.max_response_bytes),
                    ttl_seconds=0,force_refresh=True)
            else:
                return response('blocked',warnings=['destination_authorization_method_unsupported'],
                    error={'code':'destination_authorization_method_unsupported','origin':'mission_policy'})
        except SourceError as exc:
            blocked=exc.code in {'blocked','blocked_destination','deadline_exceeded','timeout','network_unavailable','dns_error','tls_error','transport_error',
                'redirect_limit','redirect_loop','redirect_invalid','redirect_unauthorized','redirect_authorization_error',
                'response_too_large','unsupported_content_type'}
            return response('blocked' if blocked else 'error',freshness='offline',warnings=[exc.code],
                error={'code':exc.code,'origin':'source_client'})
        if not grant.valid_for(bank_id=self.bank.bank_id,session_id=self.session_id,
                operation='read_selected_destination',exact_url=url,method=grant.method):
            return response('blocked',freshness='offline',warnings=['destination_authorization_expired_during_read'],
                error={'code':'destination_authorization_expired_during_read','origin':'mission_policy'})
        if not result.content_type.startswith(('text/','application/xhtml+xml','application/xml')):
            if result.content_type in {'application/json','application/ld+json'} or result.content_type.endswith('+json'):
                from .parsers import parse_structured_json
                structured=parse_structured_json(result.body,max_bytes=min(self.bank.runtime.max_response_bytes,grant.max_bytes),max_nodes=2000)
                data={'reference_id':reference_id,'title':reference.get('label') or url,'text':searchable_content(structured),
                    'headings':[],'links':[],'external_references':[],'link_occurrences':[],'tables':[],
                    'lists':[],'key_values':[],'structured_data':structured,
                    'extraction':{'status':'complete','rule_id':None,'removal_report':None},
                    'authorization':{'ref':grant.authorization_ref,'method':grant.method,'exact_url':grant.exact_url,
                        'expires_at_utc':grant.expires_at_utc,'read_only_evidence_ref':grant.read_only_evidence_ref},
                    'observed_reference':{'parent_source_url':reference['parent_source_url'],
                        'parent_source_sha256':reference['parent_source_sha256'],'observed_at':reference['observed_at']}}
                return response('ok',data,sources=[result.source_ref()],freshness=result.freshness)
            return response('not_supported',sources=[result.source_ref()],freshness=result.freshness,
                warnings=['selected_destination_not_html'])
        parsed=self._parse_html(result.body,url=result.final_url,route='digital_systems',
            operation='read_page',max_text=self._limit(max_chars))
        data={'reference_id':reference_id,'title':parsed.get('title'),'text':parsed.get('text',''),
            'text_truncated':parsed['truncated'],'truncated_text_characters':parsed['removal_report']['truncated_text_characters'],
            'headings':parsed.get('headings',[]),'links':parsed.get('links',[]),
            'external_references':parsed.get('external_references',[]),
            'link_occurrences':parsed.get('link_occurrences',[]),'tables':parsed.get('tables',[]),
            'lists':parsed.get('lists',[]),'key_values':parsed.get('key_values',[]),
            'extraction':{'status':parsed['extraction_status'],'rule_id':parsed.get('extraction_rule_id'),
                'removal_report':parsed.get('removal_report')},
            'authorization':{'ref':grant.authorization_ref,'method':grant.method,
                'exact_url':grant.exact_url,'expires_at_utc':grant.expires_at_utc,
                'read_only_evidence_ref':grant.read_only_evidence_ref},
            'observed_reference':{'parent_source_url':reference['parent_source_url'],
                'parent_source_sha256':reference['parent_source_sha256'],'observed_at':reference['observed_at']}}
        return response('partial' if parsed['extraction_status']=='partial' else 'ok',data,
            sources=[result.source_ref()],freshness=result.freshness,warnings=parsed.get('extraction_warnings'))

    def _services(self,category_id=None,limit=50,page_token=None):
        urls=self._urls('services')
        if not urls:return self._unconfigured('services')
        results,records=self._fetch_html_route('services')
        observations={}
        for rec in records:
            result=rec['result']
            if not result.content_type.startswith(('text/','application/xhtml+xml')):continue
            for item in parse_service_cards(result.body,url=result.final_url,profile=self.bank,
                    source_sha256=result.sha256,observed_at=result.observed_at):
                item.update(classify_service(item.get("title",""),"services",
                    self.bank.banking.service_classification_rules))
                category_ids=[]
                for key in item["category_keys"]:
                    for category_url in self.bank.category_routes.get(key,[]):
                        category=self._category(key,category_url,title=key.replace("_"," "))
                        category_ids.append(category["category_id"])
                item["category_ids"]=list(dict.fromkeys(category_ids))
                primary=item["primary_category_key"]
                if primary and self.bank.category_routes.get(primary):
                    item["category_id"]=self._category(primary,self.bank.category_routes[primary][0],
                        title=primary.replace("_"," "))["category_id"]
                elif len(item["category_ids"])==1:item["category_id"]=item["category_ids"][0]
                else:item["category_id"]=None
                observations.setdefault(item["service_id"],[]).append((item,rec.get("page")))
        unique={}
        for service_id,items in observations.items():
            service_rows=[item for item,_ in items]
            stored_item=dict(service_rows[-1])
            category_ids=list(dict.fromkeys(key for item in service_rows for key in item["category_ids"]))
            type_values={item["service_type"] for item in service_rows if item["classification_status"]=="classified"}
            status_values={item["classification_status"] for item in service_rows}
            if len(type_values)==1 and "conflict" not in status_values:
                stored_item["service_type"]=next(iter(type_values));stored_item["classification_status"]="classified"
            elif len(type_values)>1 or "conflict" in status_values:
                stored_item["service_type"]="unclassified";stored_item["classification_status"]="conflict"
            elif "classified" not in status_values:
                stored_item["service_type"]="unclassified";stored_item["classification_status"]="unclassified"
            stored_item["category_ids"]=category_ids
            primary_ids=list(dict.fromkeys(item["category_id"] for item in service_rows if item.get("category_id")))
            stored_item["category_id"]=primary_ids[0] if len(primary_ids)==1 else None
            stored_item["classification_evidence"]=[]
            for item in service_rows:
                for evidence in item["classification_evidence"]:
                    if evidence not in stored_item["classification_evidence"]:
                        stored_item["classification_evidence"].append(evidence)
            existing=self.registry.get("services",service_id)
            if existing and existing.get("search_index_version")==2:
                for key in ("search_content","content_source_url","content_source_sha256","content_observed_at"):
                    if key in existing:stored_item[key]=existing[key]
            stored=self.registry.put('services','service',stored_item['url'],stored_item,'service_id')
            for item,page in items:
                witness={"source_url":item["source_url"],"source_sha256":item["source_sha256"],
                    "observed_at":item["observed_at"],"evidence_type":"service_card_link",
                    "details":{"title":item["title"]}}
                if page and page.get("page_id"):
                    self.registry.put_relation("page_mentions_service",page["page_id"],service_id,witness)
                for key in item.get("category_keys",[]):
                    for category_url in self.bank.category_routes.get(key,[]):
                        category=self._category(key,category_url,title=key.replace("_"," "))
                        rule_ids=[e["rule_id"] for e in item["classification_evidence"]
                                  if key in e.get("category_keys",[])]
                        terms=list(dict.fromkeys(t for e in item["classification_evidence"]
                                  if key in e.get("category_keys",[]) for t in e.get("matched_title_terms",[])))
                        membership={**witness,"evidence_type":"profile_classification_rule",
                                    "details":{"category_key":key,"rule_ids":rule_ids,"matched_title_terms":terms}}
                        self.registry.put_relation("service_member_of_category",service_id,
                                                   category["category_id"],membership)
            unique[stored["service_id"]]=stored
        rows=list(unique.values())
        if not self.bank.selectors.get('service_card'):
            return response(self._route_status(results,'not_supported'),{'items':[]},sources=self._source_rows(results),freshness=self._freshness(results),warnings=['service_card_selector_not_configured',*self._route_warnings(results)],error=self._route_error(results))
        if category_id:rows=[x for x in rows if category_id in self._category_ids_for('services',x)]
        selected,next_token=self._page_slice(rows,page_token,self._limit(limit))
        return response(self._route_status(results,'ok' if selected else 'not_found'),{'items':selected,'services':selected,'next_page_token':next_token},sources=self._source_rows(results),freshness=self._freshness(results),warnings=self._route_warnings(results),error=self._route_error(results))

    def _service_details(self,service_id):
        row=self.registry.get('services',service_id)
        if not row:return response('not_found',warnings=['service_id_not_observed'])
        result=self._fetch(row['url'])
        parsed=self._parse_html(result.body,url=result.final_url,route=row.get('source_route','services'),
                                operation='service_details',max_text=None)
        stored=self.registry.put("services","service",row["url"],{**row,
            "search_content":searchable_content(parsed),"content_source_url":result.final_url,
            "content_source_sha256":result.sha256,"content_observed_at":result.observed_at},"service_id")
        detail_page=self._register_page(result.final_url,parsed,row.get('category_id'),result,
            node_type='page',parent_id=service_id,source_route=row.get('source_route','services'))
        self.registry.put_relation('page_mentions_service',detail_page['page_id'],service_id,{
            'source_url':result.final_url,'source_sha256':result.sha256,'observed_at':result.observed_at,
            'evidence_type':'observed_service_detail_page','details':{'service_url':row['url']}})
        from .parsers import entity_id
        for link in parsed.get('links',[]):
            doc=self._document_candidate(link,{'result':result,'page':detail_page},route=row.get('source_route') or 'services')
            if not doc:continue
            self.registry.put_relation('service_has_document',service_id,doc['document_id'],{
                'source_url':result.final_url,'source_sha256':result.sha256,'observed_at':result.observed_at,
                'evidence_type':'service_detail_document_link','details':{'document_url':doc['url'],'anchor_text':link.get('text')}})
        data={'service_id':stored["service_id"],'title':parsed['title'] or row.get('title'),
            'text':parsed['text'],'headings':parsed['headings'],'tables':parsed['tables'],
            'text_truncated':parsed['truncated'],'truncated_text_characters':parsed['removal_report']['truncated_text_characters'],
            'lists':parsed.get('lists',[]),'key_values':parsed.get('key_values',[]),
            'structured_data':parsed.get('structured_data',[]),'links':parsed['links'],
            'completeness':'observed_structure_only','extraction':{'status':parsed['extraction_status'],
                'rule_id':parsed.get('extraction_rule_id'),'root_selector':parsed.get('content_root_selector'),
                'remove_selectors':parsed.get('remove_selectors')}}
        return response('partial' if parsed['extraction_status']=='partial' else 'ok',data,
            sources=[result.source_ref()],freshness=result.freshness,warnings=parsed['extraction_warnings'])

    def _category_ids_for(self,bucket,row):
        if bucket=="services":kind,relation="service","service_member_of_category"
        elif bucket=="pages":kind,relation="page","page_belongs_to_category"
        else:kind,relation=None,None
        identifier=row.get(kind+"_id") if kind else None
        identifiers={edge["target_id"] for edge in self.registry.relations(
            source_id=identifier,relation_type=relation)} if identifier else set()
        legacy=row.get("category_id")
        if legacy and self.registry.get("categories",legacy):identifiers.add(legacy)
        identifiers.update(x for x in row.get("category_ids",[]) if self.registry.get("categories",x))
        return identifiers

    def _search(self,query,category_id=None,content_type=None,limit=20):
        normalized=normalize_search(query)
        if not normalized:raise ValueError('query_required')
        terms=normalized.split();rows=[];indexed=0;legacy=0
        for bucket in ('pages','services','documents'):
            for item in self.registry.values(bucket):
                indexed+=1
                if category_id and category_id not in self._category_ids_for(bucket,item):continue
                actual_type=item.get('content_type') or item.get('service_type') or item.get('document_type')
                if content_type and actual_type!=content_type:continue
                # Legacy flattened text and its page summary can contain navigation.
                # Retain identifiers and titles until the usual next read refreshes the index.
                values={"title":item.get("title") or ""}
                if "search_content" in item:
                    if item.get("search_index_version")==2:
                        values["search_content"]=item["search_content"]
                    else:
                        legacy+=1
                elif bucket!="pages":
                    values["summary"]=item.get("summary") or ""
                fields={key:normalize_search(re.sub(r"https?://\S+", "", str(value), flags=re.I))[:40000]
                        for key,value in values.items()}
                combined=" ".join(fields.values())
                if not all(term in combined for term in terms):continue
                matches=[key for key,value in fields.items() if all(term in value for term in terms)]
                title=fields['title'];body=fields.get('search_content','')
                score=(100 if normalized in title else 0)+sum(term in title for term in terms)*10+(30 if normalized in body else 0)+sum(term in body for term in terms)
                field = "search_content" if "search_content" in matches else (matches or ["title"])[0]
                prefix = "content_" if field=="search_content" else ""
                observed=item.get(prefix+"observed_at") or item.get("observed_at")
                source_url=item.get(prefix+"source_url") or item.get("source_url") or item.get("url")
                source_hash=item.get(prefix+"source_sha256") or item.get("source_sha256")
                snippet_source=str(values[field])
                snippet_match=normalize_search(snippet_source)
                pos=snippet_match.find(normalized)
                if pos<0:pos=min((snippet_match.find(term) for term in terms if snippet_match.find(term)>=0),default=0)
                snippet=snippet_source[max(0,pos-120):pos+len(normalized)+180][:300]
                row={**item,"service_id":item.get("service_id"),"matched_fields":matches,
                    "match_type":"previously_read_content" if body and 'search_content' in matches else "metadata",
                    "rank_score":score,"snippet":snippet,"snippet_source_url":source_url,
                    "snippet_source_sha256":source_hash,"snippet_observed_at":observed}
                stable_id=str(item.get('page_id') or item.get('service_id') or item.get('document_id') or item.get('url') or '')
                rows.append((row,score,stable_id))
        rows.sort(key=lambda pair:(-pair[1],pair[2]))
        selected=[row for row,_,_ in rows[:self._limit(limit)]]
        return response('ok' if rows else 'not_found',{'items':selected,
            'search_scope':'registered_and_previously_read_content','whole_site_search':False},
            freshness='offline',warnings=['legacy_search_content_requires_reread'] if legacy else [],
            coverage={'indexed_items':indexed,'returned':len(selected),'whole_site_search':False,
                'ranking':'exact-title-phrase, title-term-coverage, exact-content-phrase, content-term-coverage; stable-id-tiebreak'})


