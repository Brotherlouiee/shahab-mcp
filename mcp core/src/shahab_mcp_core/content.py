from __future__ import annotations
from urllib.parse import urlsplit
from .models import response
from .parsers import parse_contact_channels, parse_document, parse_faq, parse_html, parse_rss, safe_link, searchable_text, parse_public_date, parse_public_news, sort_public_news

class ContentMixin:
    def _documents(self,category_id=None,service_id=None,page_id=None,document_type=None,limit=50):
        if service_id:return response('not_supported',{'items':[]},warnings=['document_service_association_not_configured'])
        urls=self._urls('documents')
        if not urls:return self._unconfigured('documents')
        results,records=self._fetch_html_route('documents');rows=[]
        allowed=set(self.bank.official_domains)
        for rec in records:
            parsed=rec['parsed'];source=rec['result']
            if not parsed:continue
            for link in parsed['links']:
                path=urlsplit(link['url']).path.lower()
                ext=path.rsplit('.',1)[-1] if '.' in path else ''
                if ext not in {'pdf','xlsx','csv','txt'}:continue
                doc_type='spreadsheet' if ext=='xlsx' else ext
                if document_type and document_type.casefold() not in {ext,doc_type}:continue
                item={'title':link['text'] or link['url'],'document_type':doc_type,'category_id':rec['page'].get('category_id'),'page_id':rec['page']['page_id'],'source_url':source.final_url,'source_sha256':source.sha256,'observed_at':source.observed_at,'url':link['url']}
                rows.append(self.registry.put('documents','document',link['url'],item,'document_id'))
        if category_id:rows=[r for r in rows if r.get('category_id')==category_id]
        if page_id:rows=[r for r in rows if r.get('page_id')==page_id]
        selected=rows[:self._limit(limit,200)]
        return response('ok' if selected else 'not_found',{'items':selected},sources=self._source_rows(results),freshness=self._freshness(results))

    def _read_document(self,document_id,page_range=None,sheet=None,max_rows=100,max_chars=12000):
        row=self.registry.get('documents',document_id)
        if not row:return response('not_found',warnings=['document_id_not_observed'])
        result=self.client.fetch(row['url'],accept='application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv,text/plain,application/octet-stream')
        data=parse_document(result.body,url=result.final_url,content_type=result.content_type,page_range=page_range,sheet=sheet,max_rows=self._limit(max_rows,1000),max_chars=self._limit(max_chars,40000))
        stored=self.registry.put("documents","document",row["url"],{**row,"search_content":searchable_text(data),
            "content_source_url":result.final_url,"content_source_sha256":result.sha256,
            "content_observed_at":result.observed_at},"document_id")
        data["document_id"]=stored["document_id"]
        return response('ok' if data.get('document_type')!='unsupported' else 'not_supported',data,sources=[result.source_ref()],freshness=result.freshness)

    def _digital_systems(self,platform=None,query=None,service_id=None):
        if platform:
            return response("not_supported",{"systems":[],"external_references":[]},
                            warnings=["platform classification is not configured for this profile"])
        if service_id:
            return response("not_supported",{"systems":[],"external_references":[]},
                            warnings=["service to digital system relation is not configured"])
        urls=self._urls("digital_systems")
        if not urls:return self._unconfigured("digital_systems",{"systems":[],"external_references":[]})
        results,records=self._fetch_html_route("digital_systems");refs=[];seen=set()
        for rec in records:
            parsed=rec.get("parsed")
            if not parsed:continue
            candidates=[(link,"official_page_link_not_system") for link in parsed.get("links",[])]
            candidates.extend((link,"unverified_external_reference") for link in parsed.get("external_references",[]))
            for link,identity in candidates:
                label=link.get("text") or ""
                url=link.get("url") or ""
                if query and query.casefold() not in (label+" "+url).casefold():continue
                key=(url,rec["result"].sha256)
                if not url or key in seen:continue
                seen.add(key)
                refs.append({"label":label or None,"url":url,"reference_type":identity,
                    "identity_status":"unverified_as_digital_system","destination_fetched":False,
                    "source_url":rec["result"].final_url,"source_sha256":rec["result"].sha256,
                    "observed_at":rec["result"].observed_at})
        status="partial" if refs else "not_found"
        return response(status,{"systems":[],"external_references":refs,"items":refs},
            sources=self._source_rows(results),freshness=self._freshness(results),
            coverage={"identified_systems":0,"unverified_references":len(refs),
                      "destination_fetched":False,"complete_inventory":False},
            warnings=["public links are evidence of links only; destination identity and operation were not verified"])

    def _contact(self,channel_type=None,department=None):
        urls=self._urls('contact')
        if not urls:return self._unconfigured('contact')
        results,records=self._fetch_html_route('contact');items=[]
        for rec in records:
            if not rec['parsed']:continue
            for contact in parse_contact_channels(rec['result'].body):
                items.append({**contact,'source_url':rec['result'].final_url,'source_sha256':rec['result'].sha256,'observed_at':rec['result'].observed_at})
        if channel_type:items=[x for x in items if channel_type.casefold()==str(x.get('channel_type','')).casefold()]
        if department:items=[x for x in items if department.casefold() in str(x.get('label') or '').casefold()]
        return response('ok' if items else 'not_found',{'items':items[:200]},sources=self._source_rows(results),freshness=self._freshness(results))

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
        return response('ok' if selected else 'not_found',{'items':selected,'next_page_token':next_token},sources=self._source_rows(results),freshness=self._freshness(results))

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
        return response(status,{"items":selected,"next_page_token":next_token,
            "date_filters_applied":date_requested,"whole_site_search":False},
            sources=self._source_rows(results),freshness=self._freshness(results),
            coverage={"news_candidates":len(items)+undated,"dated_candidates":sum(bool(item.get("date_verified")) for item in items),
                      "undated_candidates_excluded":undated if date_requested else 0,
                      "date_filters_applied":date_requested,"whole_site_search":False},warnings=warnings)

    def _rss(self,feed_id=None,limit=20):
        if not feed_id:
            urls=self._urls('rss');items=[]
            if not urls:return self._unconfigured('rss')
            for url in urls:
                row=self.registry.put('feeds','feed',url,{'title':url,'feed_url':url,'configured':True},'feed_id');items.append(row)
            return response('ok',{'items':items},freshness='cached',coverage={'configured_feed_count':len(items)})
        feed=self.registry.get('feeds',feed_id)
        if not feed:return response('not_found',warnings=['feed_id_not_configured'])
        result=self.client.fetch(feed['url'],accept='application/rss+xml,application/atom+xml,application/xml,text/xml')
        items=parse_rss(result.body,feed_url=result.final_url,profile=self.bank,source_sha256=result.sha256,observed_at=result.observed_at,limit=self._limit(limit,100))
        return response('ok' if items else 'not_found',{'items':items},sources=[result.source_ref()],freshness=result.freshness)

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
        return response('ok' if items else 'not_found',{'items':items[:self._limit(limit,100)]},sources=self._source_rows(results),freshness=self._freshness(results))
