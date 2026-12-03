from __future__ import annotations
import json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.adapter_base import AdapterBase
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.registry import PublicRegistry
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.parsers import normalize, normalize_search


def make_profile(root):
    path=root/'config'/'bank_profile.json';path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps({'schema_version':1,'bank_id':'step03_bank','bank_name':'Fixture',
        'tool_prefix':'fixture','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/',
        'source_routes':{},'category_routes':{},'selectors':{},
        'runtime':{'state_dir':'state','evidence_dir':'evidence','cache_ttl_seconds':60}}),encoding='utf-8')
    return load_profile(path)


class Step03SearchTests(unittest.TestCase):
    def test_normalization_handles_arabic_letters_marks_and_zwnj(self):
        source='كِتاب‌خانه'
        self.assertEqual(normalize_search(source), 'کتاب خانه')
        self.assertEqual(normalize(source), 'کِتاب خانه')

    def test_persian_arabic_phrase_ranking_provenance_and_no_fetch(self):
        with tempfile.TemporaryDirectory() as td:
            profile=make_profile(Path(td));registry=PublicRegistry(profile);calls=[]
            registry.put('pages','page','https://bank.example.test/a',{'page_id':'page-b','title':'شرایط ویژه',
                'summary':'مدارک مهم وام','search_content':'مدارک مهم شرایط ویژه وام','source_url':'https://bank.example.test/a',
                'source_sha256':'a'*64,'observed_at':'2026-01-01T00:00:00Z'},'page_id')
            registry.put('pages','page','https://bank.example.test/b',{'page_id':'page-a','title':'وام',
                'search_content':'مدارک مهم شرایط ویژه وام','source_url':'https://bank.example.test/b',
                'source_sha256':'b'*64,'observed_at':'2026-01-02T00:00:00Z'},'page_id')
            client=SourceClient(profile,transport=httpx.MockTransport(lambda req:(calls.append(req.method) or httpx.Response(500))))
            result=GenericBankAdapter(profile,client,registry).call('search',{'query':'مدارک شرايط'})
            self.assertEqual(result.status,'ok');self.assertEqual(len(result.data['items']),2)
            self.assertEqual(result.data['items'][0]['title'],'شرایط ویژه')
            self.assertEqual(result.data['items'][0]['snippet_source_sha256'],'a'*64)
            self.assertFalse(result.data['whole_site_search']);self.assertEqual(calls,[])
            self.assertEqual(result.freshness,'offline')

    def test_unread_candidate_body_does_not_match_and_search_is_deterministic(self):
        with tempfile.TemporaryDirectory() as td:
            profile=make_profile(Path(td));registry=PublicRegistry(profile)
            registry.put('documents','document','https://bank.example.test/doc',{'document_id':'doc-1','title':'راهنما',
                'summary':'فایل معرفی','url':'https://bank.example.test/doc','document_type':'pdf'},'document_id')
            client=SourceClient(profile,transport=httpx.MockTransport(lambda req:self.fail('search must not fetch')))
            adapter=GenericBankAdapter(profile,client,registry)
            self.assertEqual(adapter.call('search',{'query':'شرایط تسهیلات'}).status,'not_found')
            self.assertEqual(adapter.call('search',{'query':'   '}).status,'error')


class Step03FreshnessTests(unittest.TestCase):
    def test_rss_empty_is_success_and_unconfigured_does_not_fetch(self):
        with tempfile.TemporaryDirectory() as td:
            profile=make_profile(Path(td));calls=[]
            client=SourceClient(profile,transport=httpx.MockTransport(lambda req:(calls.append(req.url.path) or httpx.Response(200,headers={'content-type':'application/rss+xml'},content=b'<rss version="2.0"><channel><title>Bank news</title></channel></rss>'))))
            registry=PublicRegistry(profile);adapter=GenericBankAdapter(profile,client,registry)
            unconfigured=adapter.call('rss',{})
            self.assertEqual(unconfigured.status,'not_supported');self.assertEqual(calls,[])
            feed=registry.put('feeds','feed','https://bank.example.test/news.xml',{'url':'https://bank.example.test/news.xml'},'feed_id')
            empty=adapter.call('rss',{'feed_id':feed['feed_id']})
            self.assertEqual(empty.status,'ok');self.assertEqual(empty.data['items'],[])
            self.assertTrue(empty.coverage['feed_empty']);self.assertEqual(calls,['/news.xml'])
            client.close()

    def test_multi_source_keeps_success_and_error_separate(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'config'/'bank_profile.json';path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps({'schema_version':1,'bank_id':'step03_bank','bank_name':'Fixture',
                'tool_prefix':'fixture','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/',
                'source_routes':{'services':['https://bank.example.test/good','https://bank.example.test/bad']},
                'selectors':{'service_card':'article','service_title':'h2','service_link':'a'},
                'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
            profile=load_profile(path);calls=[]
            def handler(req):
                calls.append(req.url.path)
                return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><article><h2><a href="https://bank.example.test/loan">Loan</a></h2></article></main>') if req.url.path=='/good' else httpx.Response(404)
            client=SourceClient(profile,transport=httpx.MockTransport(handler));adapter=GenericBankAdapter(profile,client,PublicRegistry(profile))
            result=adapter.call('services',{})
            self.assertEqual(result.status,'partial');self.assertEqual(len(result.sources),2)
            self.assertEqual({row['status'] for row in result.sources if 'status' in row},{'error'})
            self.assertTrue(any(row.get('freshness')=='live' for row in result.sources))
            self.assertEqual(result.freshness,'live');self.assertEqual(calls.count('/bad'),1)
            client.close()

    def test_live_cache_and_replay_provenance_keep_source_time(self):
        with tempfile.TemporaryDirectory() as td:
            profile=make_profile(Path(td));clock=[100.0];wall=[datetime(2026,1,1,tzinfo=timezone.utc)];calls=[]
            def monotonic():return clock[0]
            def now():return wall[0]
            client=SourceClient(profile,transport=httpx.MockTransport(lambda req:(calls.append(1) or httpx.Response(200,headers={'content-type':'text/plain'},content=b'ok'))),clock=now,monotonic_clock=monotonic)
            live=client.fetch('https://bank.example.test/x',accept='text/plain',ttl_seconds=10)
            clock[0]+=3;wall[0]=datetime(2026,1,1,0,0,3,tzinfo=timezone.utc)
            cached=client.fetch('https://bank.example.test/x',accept='text/plain',ttl_seconds=10)
            ref=cached.source_ref()
            self.assertEqual(live.freshness,'live');self.assertEqual(cached.freshness,'cached')
            self.assertEqual(AdapterBase._freshness([live,cached]),'mixed')
            self.assertEqual(live.observed_at,cached.observed_at)
            self.assertEqual(ref['cache_origin'],'memory');self.assertTrue(ref['ttl_valid'])
            self.assertGreaterEqual(ref['age_seconds'],2.9);self.assertEqual(len(calls),1)
            clock[0]+=11
            expired=client.fetch('https://bank.example.test/x',accept='text/plain',ttl_seconds=10)
            self.assertEqual(expired.freshness,'live');self.assertEqual(len(calls),2)
            invalid=type(live)(live.requested_url,live.final_url,live.status_code,live.content_type,live.content_encoding,
                live.body,live.sha256,'bad-time','live',live.response_bytes,live.latency_ms)
            self.assertFalse(invalid.source_ref()['timestamp_valid']);self.assertIsNone(invalid.source_ref()['age_seconds'])
            future=type(live)(live.requested_url,live.final_url,live.status_code,live.content_type,live.content_encoding,
                live.body,live.sha256,'2027-01-01T00:00:00+00:00','live',live.response_bytes,live.latency_ms)
            self.assertFalse(future.source_ref()['timestamp_valid']);self.assertIsNone(future.source_ref()['age_seconds'])
            client.close()


if __name__=='__main__':unittest.main(verbosity=2)
