from __future__ import annotations
from urllib.parse import urlsplit
from .models import response
from .banking import classify_digital_system_candidate
from .parsers import document_url_claim, parse_contact_channels, parse_document, parse_faq, parse_html, parse_rss, safe_link, searchable_content, parse_public_date, parse_public_news, sort_public_news

class ContentMixin:
    def _documents(self,category_id=None,service_id=None,page_id=None,document_type=None,limit=50):
        results=[]
        if service_id:
            service=self.registry.get('services',service_id)
            if not service:return response('not_found',{'items':[]},warnings=['service_id_not_observed'])
            related={edge['target_id'] for edge in self.registry.relations(source_id=service_id,relation_type='service_has_document')}
            rows=[row for row in self.registry.values('documents') if row.get('document_id') in related]
            if not rows:return response('partial',{'items':[],'association_status':'association_not_observed'},freshness='cached',warnings=['no_service_document_relation_was_observed'])
        else:
            urls=self._urls('documents')
            if not urls:return self._unconfigured('documents')
            results,records=self._fetch_html_route('documents');rows=[]
            for rec in records:
                parsed=rec['parsed'];source=rec['result']
                if not parsed:continue
                for link in parsed['links']:
                    doc=self._document_candidate(link,rec,route='documents')
                    if doc:rows.append(doc)
        if category_id:rows=[r for r in rows if r.get('category_id')==category_id]
        if page_id:rows=[r for r in rows if r.get('page_id')==page_id]
        if document_type:rows=[r for r in rows if document_type.casefold() in {r.get('claimed_document_type','').casefold(),r.get('document_type','').casefold()}]
        selected=rows[:self._limit(limit,200)]
        return response(self._route_status(results,'ok' if selected else 'not_found'),{'items':selected},sources=self._source_rows(results),freshness=self._freshness(results),warnings=self._route_warnings(results))

    def _document_candidate(self,link,rec,*,route):
        url=link.get('url') or '';path=urlsplit(url).path.lower()
        claimed=document_url_claim(url);rule_ids=[]
        label=(link.get('text') or '').casefold()
        for rule in self.bank.banking.document_discovery_rules:
            if route not in rule.source_routes:continue
            if rule.document_type!=claimed and claimed is not None:continue
            if claimed is None and not any(path.startswith(prefix.casefold()) for prefix in rule.url_path_prefixes) and not any(term.casefold() in label for term in rule.title_terms):continue
            claimed=rule.document_type;rule_ids.append(rule.rule_id)
        if not claimed:return None
        source=rec['result'];page=rec.get('page') or {}
        item={'title':link.get('text') or url,'document_type':'spreadsheet' if claimed=='xlsx' else claimed,
              'claimed_document_type':claimed,'verification_status':'unverified_candidate','verification_method':None,
              'discovery_rule_ids':rule_ids,'page_id':page.get('page_id'),'category_id':page.get('category_id'),
              'source_url':source.final_url,'source_sha256':source.sha256,'observed_at':source.observed_at,
              'url':url,'anchor_text':link.get('text')}
        return self.registry.put('documents','document',url,item,'document_id')

    def _read_document(self,document_id,page_range=None,sheet=None,max_rows=100,max_chars=12000):
        row=self.registry.get('documents',document_id)
        if not row:return response('not_found',warnings=['document_id_not_observed'])
        result=self._fetch(row['url'],accept='application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv,text/plain,application/octet-stream')
        data=parse_document(result.body,url=result.final_url,content_type=result.content_type,page_range=page_range,sheet=sheet,max_rows=self._limit(max_rows,1000),max_chars=self._limit(max_chars,40000),claimed_type=row.get('claimed_document_type'))
        stored=self.registry.put("documents","document",row["url"],{**row,"search_content":searchable_content(data),
            "content_source_url":result.final_url,"content_source_sha256":result.sha256,
            "content_observed_at":result.observed_at,"actual_content_type":result.content_type,
            "detected_document_type":data.get('document_type'),'verification_method':'content_signature_and_parser' if data.get('document_type') in {'pdf','xlsx','csv','text'} else 'unsupported',
            "verification_status":'verified_content' if data.get('document_type') in {'pdf','xlsx','csv','text'} else 'unsupported'},"document_id")
        data["document_id"]=stored["document_id"]
        warnings=data.get("extraction_warnings",[])
        status="not_supported" if data.get("document_type")=="unsupported" else "ok"
        if "pdf_font_mapping_uncertain" in warnings:
            status="partial"
        return response(status,data,warnings=warnings,sources=[result.source_ref()],freshness=result.freshness)

    def _digital_systems(self,platform=None,query=None,service_id=None):
        if service_id and not self.registry.get('services',service_id):return response('not_found',{'systems':[],'external_references':[]},warnings=['service_id_not_observed'])
        applicable=[rule for rule in self.bank.banking.digital_system_rules if 'digital_systems' in rule.source_routes]
        if (platform or service_id) and not applicable:
            return response('not_supported',{'systems':[],'external_references':[]},warnings=['digital_system_classification_not_configured'])
        urls=self._urls("digital_systems")
        if not urls:return self._unconfigured("digital_systems",{"systems":[],"external_references":[]})
        results,records=self._fetch_html_route("digital_systems");refs=[];systems=[]
        for rec in records:
            parsed=rec.get("parsed")
            if not parsed:continue
            candidates=parsed.get("link_occurrences")
            if candidates is None:
                candidates=[{**link,"classification":"internal_allowed"} for link in parsed.get("links",[])]
                candidates.extend({**link,"classification":"external_or_unapproved"} for link in parsed.get("external_references",[]))
            for occurrence_index,link in enumerate(candidates):
                label=link.get("text") or ""
                url=link.get("url") or ""
                invalid=link.get("classification")=="invalid"
                if not url and not invalid:continue
                identity=("invalid_link" if invalid else "official_page_link_not_system" if link.get("classification")=="internal_allowed" else "unverified_external_reference")
                ref={"label":label or None,"url":url,"reference_type":identity,
                    "identity_status":"unverified_as_digital_system","destination_fetched":False,
                    "source_url":rec["result"].final_url,"source_sha256":rec["result"].sha256,
                    "observed_at":rec["result"].observed_at,
                    "occurrence_id":link.get("occurrence_id"),"href_raw":link.get("href_raw"),
                    "context":link.get("context"),"context_type":link.get("context_type"),
                    "context_location":link.get("context_location"),"scope":link.get("scope"),
                    "excluded_by_selector":link.get("excluded_by_selector"),
                    "not_fetched_reason":"destination_requires_explicit_selection_and_separate_host_authorization"}
                registered=self._record_observed_reference(link,rec["result"],occurrence_index=occurrence_index) if url else {}
                if registered:ref["reference_id"]=registered["reference_id"]
                if invalid:
                    ref["invalid_href_reason"]=link.get("reason")
                    refs.append(ref)
                    continue
                matched=[]
                context=(link.get("context") or "").casefold()
                for rule in self.bank.banking.digital_system_rules:
                    if 'digital_systems' not in rule.source_routes:continue
                    if not any(term.casefold() in label.casefold() for term in rule.anchor_terms):continue
                    if not any(term.casefold() in context for term in rule.context_terms):continue
                    matched.append(rule)
                if matched:
                    types={x.system_type for x in matched}
                    names={x.system_name for x in matched};platforms={x.platform for x in matched}
                    if len(types)==1 and len(names)==1 and len(platforms)==1 and (not platform or next(iter(platforms))==platform):
                        rule=matched[0]
                        entity=self.registry.put('systems','system',url,{'title':rule.system_name,'system_name':rule.system_name,
                            'system_type':rule.system_type,'platform':rule.platform,'official_source_link_observed':True,
                            'official_source_names_system':True,'destination_independently_verified':False,
                            'capability_independently_verified':False,'destination_fetched':False,
                            'matched_rule_ids':[x.rule_id for x in matched],'source_url':ref['source_url'],
                            'source_sha256':ref['source_sha256'],'observed_at':ref['observed_at']},'system_id')
                        if all(row.get('system_id')!=entity.get('system_id') for row in systems):systems.append(entity)
                        ref['identity_status']='official_source_names_system'
                        if service_id:
                            for rule in matched:
                                if rule.service_url and self.registry.get('services',self.registry.get('services',service_id).get('service_id')) and self.registry.get('services',service_id).get('url')==rule.service_url and all(t.casefold() in context for t in rule.service_relation_terms):
                                    self.registry.put_relation('service_uses_system',service_id,entity['system_id'],{'source_url':ref['source_url'],'source_sha256':ref['source_sha256'],'observed_at':ref['observed_at'],'evidence_type':'profile_digital_system_rule','details':{'rule_id':rule.rule_id,'matched_terms':rule.service_relation_terms}})
                    elif len(types)>1 or len(names)>1 or len(platforms)>1:
                        ref['identity_status']='conflicting_profile_rules'
                if ref['identity_status']=='unverified_as_digital_system' and not link.get("excluded_by_selector") and link.get("visibility_status")=="source_markup_observed":
                    candidate=classify_digital_system_candidate(
                        label, link.get('context') or '',
                        target_host_is_official=urlsplit(url).hostname in self.bank.official_domains,
                    )
                    if candidate:
                        ref['candidate_classification']={**candidate,'evidence':{
                            'anchor_text':label,'source_url':ref['source_url'],
                            'source_sha256':ref['source_sha256'],'observed_at':ref['observed_at'],
                        }}
                refs.append(ref)
        observed_reference_count=len(refs)
        if query:
            query_text=query.casefold()
            refs=[x for x in refs if query_text in str(x.get('label') or '').casefold()
                  or query_text in str(x.get('context') or '').casefold()
                  or query_text in str(x.get('url') or '').casefold()]
            systems=[x for x in systems if query_text in (x.get('system_name','')+' '+x.get('url','')).casefold()]
        if platform:systems=[x for x in systems if x.get('platform')==platform]
        if service_id:
            related={e['target_id'] for e in self.registry.relations(source_id=service_id,relation_type='service_uses_system')}
            systems=[x for x in systems if x['system_id'] in related]
            if not systems:return response('partial',{'systems':[],'external_references':refs,'association_status':'association_not_observed'},warnings=['service_system_relation_not_observed'])
        status="ok" if systems else "partial" if refs else "not_found"
        return response(self._route_status(results,status),{"systems":systems,"external_references":refs,"items":systems},
            sources=self._source_rows(results),freshness=self._freshness(results),
            coverage={"identified_systems":len(systems),"unverified_references":len(refs),
                      "observed_link_occurrences":observed_reference_count,
                      "destination_fetched":False,"complete_inventory":False},
            warnings=["public links are evidence of links only; destination identity and operation were not verified",*self._route_warnings(results)])

    def _contact(self,channel_type=None,department=None):
        urls=self._urls('contact')
        if not urls:return self._unconfigured('contact')
        results,records=self._fetch_html_route('contact');items=[]
        for rec in records:
            if not rec['parsed']:continue
            for contact in parse_contact_channels(rec['result'].body,address_selector=self.bank.selectors.get('contact_address')):
                items.append({**contact,'source_url':rec['result'].final_url,'source_sha256':rec['result'].sha256,'observed_at':rec['result'].observed_at})
        if channel_type:items=[x for x in items if channel_type.casefold()==str(x.get('channel_type','')).casefold()]
        if department:items=[x for x in items if department.casefold() in str(x.get('label') or '').casefold()]
        return response(self._route_status(results,'ok' if items else 'not_found'),{'items':items[:200]},sources=self._source_rows(results),freshness=self._freshness(results),warnings=self._route_warnings(results))

    def _branches(self,province=None,city=None,branch_code=None,query=None,limit=50,page_token=None):
        urls=self._urls('branches')
        if not urls:return self._unconfigured('branches')
        results,records=self._fetch_html_route('branches');items=[]
        for rec in records:
            if rec['parsed']:
                for table in rec['parsed']['tables']:
                    rows=table['rows'];headers=[]
                    for row in rows:
                        if row['header']:headers=row['cells'];continue
                        items.append({'fields':dict(zip(headers,row['cells'])) if headers else row['cells'],'source_url':rec['result'].final_url,'source_sha256':rec['result'].sha256,'observed_at':rec['result'].observed_at})
        def match(item):
            text=str(item.get('fields',item)).casefold()
            return all(not val or val.casefold() in text for val in (province,city,branch_code,query))
        items=[x for x in items if match(x)];selected,next_token=self._page_slice(items,page_token,self._limit(limit,200))
        return response(self._route_status(results,'ok' if selected else 'not_found'),{'items':selected,'next_page_token':next_token},sources=self._source_rows(results),freshness=self._freshness(results),warnings=self._route_warnings(results))

    def _news(self,query=None,category_id=None,from_date=None,to_date=None,limit=20,page_token=None):
        urls=self._urls("news")
        if not urls:return self._unconfigured("news")
        start=parse_public_date(from_date) if from_date else None
        end=parse_public_date(to_date) if to_date else None
        if (from_date and not start) or (to_date and not end):
            return response("error",{"items":[]},warnings=["invalid_or_unsupported_date_filter"])
        if start and end and start>end:
            return response("error",{"items":[]},warnings=["from_date_after_to_date"])
        results,records=self._fetch_html_route("news");items=[];warnings=[]
        for rec in records:
            result=rec["result"]
            if not result.content_type.startswith(("text/html","application/xhtml+xml")):continue
            parsed=parse_public_news(result.body,url=result.final_url,profile=self.bank,
                source_sha256=result.sha256,observed_at=result.observed_at,limit=500)
            for item in parsed:
                item["category_id"]=rec["page"].get("category_id")
                if query and query.casefold() not in (item["title"]+" "+(item.get("summary") or "")).casefold():continue
                if category_id and item["category_id"]!=category_id:continue
                items.append(item)
        date_requested=bool(from_date or to_date)
        undated=sum(not item.get("date_verified") for item in items)
        if date_requested:
            dated=[item for item in items if item.get("date_verified")]
            if not dated:
                return response("not_supported",{"items":[],"date_filters_applied":False},
                    sources=self._source_rows(results),freshness=self._freshness(results),
                    coverage={"news_candidates":len(items),"dated_candidates":0,"unfiltered_candidates_returned":0},
                    warnings=["no news item had a parseable published date; date filter was not applied"])
            items=[item for item in dated
                   if (start is None or parse_public_date(item["published_date"])>=start)
                   and (end is None or parse_public_date(item["published_date"])<=end)]
            if undated:warnings.append("undated_news_items_excluded_from_date_filtered_results")
        items=sort_public_news(items)
        selected,next_token=self._page_slice(items,page_token,self._limit(limit,100))
        status="partial" if warnings and selected else "ok" if selected else "not_found"
        status=self._route_status(results,status)
        return response(status,{"items":selected,"next_page_token":next_token,
            "date_filters_applied":date_requested,"whole_site_search":False},
            sources=self._source_rows(results),freshness=self._freshness(results),
            coverage={"news_candidates":len(items)+undated,"dated_candidates":sum(bool(item.get("date_verified")) for item in items),
                      "undated_candidates_excluded":undated if date_requested else 0,
                      "date_filters_applied":date_requested,"whole_site_search":False},warnings=[*warnings,*self._route_warnings(results)])

    def _rss(self,feed_id=None,limit=20):
        if not feed_id:
            urls=self._urls('rss');items=[]
            if not urls:return self._unconfigured('rss')
            for url in urls:
                row=self.registry.put('feeds','feed',url,{'title':url,'feed_url':url,'configured':True},'feed_id');items.append(row)
            return response('ok',{'items':items},freshness='cached',coverage={'configured_feed_count':len(items)})
        feed=self.registry.get('feeds',feed_id)
        if not feed:return response('not_found',warnings=['feed_id_not_configured'])
        result=self._fetch(feed['url'],accept='application/rss+xml,application/atom+xml,application/xml,text/xml')
        items=parse_rss(result.body,feed_url=result.final_url,profile=self.bank,source_sha256=result.sha256,observed_at=result.observed_at,limit=self._limit(limit,100))
        return response('ok',{'items':items},sources=[result.source_ref()],freshness=result.freshness,
            coverage={'configured_feed':True,'feed_empty':not bool(items)})

    def _faq(self,category_id=None,service_id=None,query=None,limit=20):
        if service_id:return response('not_supported',{'items':[]},warnings=['faq_service_association_not_configured'])
        urls=self._urls('faq')
        if not urls:return self._unconfigured('faq')
        results,records=self._fetch_html_route('faq');items=[]
        for rec in records:
            if not rec['result'].content_type.startswith(('text/html','application/xhtml+xml')):continue
            parsed_items=parse_faq(rec['result'].body,url=rec['result'].final_url,profile=self.bank,source_sha256=rec['result'].sha256,observed_at=rec['result'].observed_at)
            for item in parsed_items:item['category_id']=rec['page'].get('category_id')
            items.extend(parsed_items)
        if category_id:items=[x for x in items if x.get('category_id')==category_id]
        if query:items=[x for x in items if query.casefold() in (x['question']+' '+x['answer']).casefold()]
        return response(self._route_status(results,'ok' if items else 'not_found'),{'items':items[:self._limit(limit,100)]},sources=self._source_rows(results),freshness=self._freshness(results),warnings=self._route_warnings(results))
