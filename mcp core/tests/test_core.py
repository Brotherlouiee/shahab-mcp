from __future__ import annotations
import hashlib,json,tempfile,unittest
from pathlib import Path
import httpx
from shahab_mcp_core.contracts import TOOLS
from shahab_mcp_core.profile import BankProfile,load_profile
from shahab_mcp_core.registry import PublicRegistry,StateError
from shahab_mcp_core.source import SourceClient,SourceError
from shahab_mcp_core.parsers import parse_document,parse_html,parse_sitemap_xml,parse_structured_json,parse_rss,parse_faq

FIX=Path(__file__).resolve().parent/'fixtures'

def profile(root,**overrides):
    data={'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample Bank','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{},'category_routes':{},'selectors':{},'runtime':{'state_dir':'state','evidence_dir':'evidence','cache_ttl_seconds':300}}
    data.update(overrides);p=root/'config'/'bank_profile.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data),encoding='utf-8');return load_profile(p)

class CoreTests(unittest.TestCase):
 def test_01_exactly_fifteen_unique_tools(self):
  self.assertEqual(len(TOOLS),15);self.assertEqual(len({t.name for t in TOOLS}),15)
 def test_02_profile_rejects_non_https_and_parent_paths(self):
  with self.assertRaises(Exception):BankProfile.model_validate({'bank_id':'sample_bank','bank_name':'x','tool_prefix':'s','official_domains':['bank.example.test'],'base_url':'http://bank.example.test'})
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(Exception):profile(Path(d),runtime={'state_dir':'../escape'})
 def test_03_url_allowlist_and_no_non_get(self):
  with tempfile.TemporaryDirectory() as d:
   p=profile(Path(d)); calls=[]
   def handler(req):calls.append(req.method);return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main>hello</main>')
   c=SourceClient(p,transport=httpx.MockTransport(handler));r=c.fetch('https://bank.example.test/');self.assertEqual(r.status_code,200)
   with self.assertRaises(SourceError):c.fetch('https://evil.example.test/')
   self.assertEqual(calls,['GET']);c.close()
 def test_04_redirect_to_unlisted_host_blocked(self):
  with tempfile.TemporaryDirectory() as d:
   for location in ('https://attacker.example.test/x','http://bank.example.test/x','//attacker.example.test/x','https://user@bank.example.test/x','https://bank.example.test:444/x','https://bank.example.test/x#fragment'):
    p=profile(Path(d));c=SourceClient(p,transport=httpx.MockTransport(lambda req,target=location:httpx.Response(302,headers={'location':target})))
    with self.assertRaises(SourceError) as cm:c.fetch('https://bank.example.test/')
    self.assertEqual(cm.exception.code,'blocked',location);c.close()
   p=profile(Path(d),runtime={'state_dir':'state','evidence_dir':'evidence','max_redirects':1})
   def over_limit(req):
    return httpx.Response(302,headers={'location':'/next' if req.url.path=='/' else '/final'})
   c=SourceClient(p,transport=httpx.MockTransport(over_limit))
   with self.assertRaises(SourceError) as cm:c.fetch('https://bank.example.test/',redirect_authorizer=lambda *args:True)
   self.assertEqual(cm.exception.code,'redirect_limit');c.close()
   c=SourceClient(profile(Path(d)),transport=httpx.MockTransport(lambda req:httpx.Response(301)))
   with self.assertRaises(SourceError) as cm:c.fetch('https://bank.example.test/')
   self.assertEqual(cm.exception.code,'redirect_invalid');c.close()
   calls=[]
   def relative(req):
    calls.append(req.url.path)
    if req.url.path=='/start':return httpx.Response(302,headers={'location':'/final'})
    return httpx.Response(200,headers={'content-type':'text/plain'},content=b'ok')
   c=SourceClient(profile(Path(d)),transport=httpx.MockTransport(relative));result=c.fetch('https://bank.example.test/start',accept='text/plain',redirect_authorizer=lambda *args:True)
   self.assertEqual(result.final_url,'https://bank.example.test/final');self.assertEqual(calls,['/start','/final']);self.assertEqual(len(result.redirect_chain),1);c.close()
   p=profile(Path(d),official_domains=['bank.example.test','www.bank.example.test'])
   c=SourceClient(p,transport=httpx.MockTransport(lambda req:httpx.Response(302,headers={'location':'https://www.bank.example.test/final'}) if req.url.host=='bank.example.test' else httpx.Response(200,headers={'content-type':'text/plain'},content=b'ok')))
   self.assertEqual(c.fetch('https://bank.example.test/',accept='text/plain',redirect_authorizer=lambda *args:True).final_url,'https://www.bank.example.test/final');c.close()
 def test_05_evidence_hash_matches_saved_body_and_cache(self):
  with tempfile.TemporaryDirectory() as d:
   p=profile(Path(d));calls=[]
   c=SourceClient(p,transport=httpx.MockTransport(lambda req:(calls.append(1) or httpx.Response(200,headers={'content-type':'text/html'},content=b'<p>bank</p>'))))
   a=c.fetch('https://bank.example.test/');b=c.fetch('https://bank.example.test/')
   saved=p.resolve_project_path('evidence/raw')/(a.sha256+'.body')
   self.assertEqual(hashlib.sha256(saved.read_bytes()).hexdigest(),a.sha256);self.assertEqual(b.freshness,'cached');self.assertEqual(len(calls),1);c.close()
 def test_06_registry_survives_restart_and_isolates_bank(self):
  with tempfile.TemporaryDirectory() as d:
   p=profile(Path(d));r=PublicRegistry(p);one=r.put('pages','page','https://bank.example.test/a',{'title':'A'},'page_id');r2=PublicRegistry(p);self.assertEqual(r2.get('pages',one['page_id'])['title'],'A')
   raw=json.loads(r2.path.read_text(encoding='utf-8'));raw['bank_id']='other_bank';r2.path.write_text(json.dumps(raw),encoding='utf-8')
   with self.assertRaises(StateError):PublicRegistry(p)
 def test_07_structured_html_and_sitemap_filters_hosts(self):
  parsed=parse_html(b'<main><h1>Products</h1><table><tr><th>Name</th><th>Value</th></tr><tr><th>Term</th><td>12 months</td></tr><tr><td><a href="https://evil.example/x">bad</a></td></tr></table><ul><li>Identity proof</li></ul><dl><dt>Fee</dt><dd>None</dd></dl></main>',url='https://bank.example.test/',allowed_domains={'bank.example.test'})
  self.assertEqual(parsed['headings'],['Products']);self.assertEqual(len(parsed['tables']),1);self.assertEqual(len(parsed['external_references']),1)
  self.assertEqual(parsed['lists'][0]['items'],['Identity proof']);self.assertIn({'label':'Term','value':'12 months','evidence_type':'table_header_value'},parsed['key_values']);self.assertIn({'label':'Fee','value':'None','evidence_type':'definition_list'},parsed['key_values']);self.assertEqual({item['label'] for item in parsed['key_values']},{'Term','Fee'})
  urls=parse_sitemap_xml(b'<urlset><url><loc>https://bank.example.test/a</loc></url><url><loc>https://evil.example/x</loc></url></urlset>',base_url='https://bank.example.test/',allowed_domains={'bank.example.test'});self.assertEqual(urls,['https://bank.example.test/a'])
 def test_08_xlsx_is_not_guessed_for_arbitrary_zip(self):
  result=parse_document(b'PK\x03\x04badzip',url='https://bank.example.test/file.docx',content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
  self.assertEqual(result['document_type'],'unsupported')
 def test_09_fixture_service_card_selector(self):
  from shahab_mcp_core.parsers import parse_service_cards
  p=BankProfile.model_validate({'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','selectors':{'service_card':'.card','service_title':'h2','service_link':'a'}})
  rows=parse_service_cards((FIX/'service_cards.html').read_bytes(),url='https://bank.example.test/services',profile=p,source_sha256='a'*64,observed_at='2030-01-01T00:00:00Z');self.assertEqual(rows[0]['title'],'Loan information')
 def test_10_json_and_jsonld_structured_extract_and_secret_filter(self):
  raw=b'{"products":[{"name":"Public loan","rate":4.5,"access_token":"not-for-output"}]}'
  data=parse_structured_json(raw)
  self.assertEqual(data['products'][0]['name'],'Public loan');self.assertNotIn('access_token',data['products'][0])
  html=b'<html><head><script type="application/ld+json">{"@type":"FAQPage","name":"Loans"}</script></head><body><main><h1>Loans</h1></main></body></html>'
  parsed=parse_html(html,url='https://bank.example.test/',allowed_domains={'bank.example.test'})
  self.assertEqual(parsed['structured_data'][0]['name'],'Loans')
 def test_11_external_links_with_credentials_are_not_emitted(self):
  parsed=parse_html(b'<main><a href="https://user:secret@evil.example/x#token">external</a></main>',url='https://bank.example.test/',allowed_domains={'bank.example.test'})
  self.assertEqual(parsed['external_references'],[])
 def test_12_positive_document_rss_and_faq_parsers(self):
  from io import BytesIO
  from openpyxl import Workbook
  from pypdf import PdfWriter
  csv_data=parse_document(b'Name,Value\nLoan,Public',url='https://bank.example.test/data.csv',content_type='text/csv')
  self.assertEqual(csv_data['rows'][1],['Loan','Public'])
  workbook=Workbook();ws=workbook.active;ws.title='Conditions';ws.append(['Product','Rate']);ws.append(['Public loan',4]);buf=BytesIO();workbook.save(buf)
  xlsx=parse_document(buf.getvalue(),url='https://bank.example.test/data.xlsx',content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',sheet='Conditions')
  self.assertEqual(xlsx['rows'][1],['Public loan','4'])
  writer=PdfWriter();writer.add_blank_page(width=100,height=100);pdf=BytesIO();writer.write(pdf)
  parsed_pdf=parse_document(pdf.getvalue(),url='https://bank.example.test/file.pdf',content_type='application/pdf')
  self.assertEqual(parsed_pdf['pages_total'],1)
  rss=b'<rss><channel><item><title>Public notice</title><link>https://bank.example.test/news/1</link><description>Notice text</description></item></channel></rss>'
  p=BankProfile.model_validate({'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/'})
  items=parse_rss(rss,feed_url='https://bank.example.test/feed.xml',profile=p,source_sha256='a'*64,observed_at='2030-01-01T00:00:00Z',limit=20)
  self.assertEqual(items[0]['title'],'Public notice');self.assertEqual(items[0]['url'],'https://bank.example.test/news/1')
  faq=parse_faq(b'<dl><dt>Who can apply?</dt><dd>Eligible customers.</dd></dl>',url='https://bank.example.test/faq',profile=p,source_sha256='b'*64,observed_at='2030-01-01T00:00:00Z')
  self.assertEqual(faq[0]['question'],'Who can apply?')
 def test_13_persian_arabic_letters_and_digits_normalize(self):
  from shahab_mcp_core.parsers import normalize
  self.assertEqual(normalize("\u064a \u0643 \u06f1\u06f2\u06f3\u06f4 \u0661\u0662\u0663\u0664"),"\u06cc \u06a9 1234 1234")
 def test_registry_instances_merge_concurrent_updates_and_refresh_reads(self):
  from concurrent.futures import ThreadPoolExecutor
  with tempfile.TemporaryDirectory() as d:
   p=profile(Path(d));left=PublicRegistry(p);right=PublicRegistry(p)
   writes=[(left,'https://bank.example.test/a','A'),(right,'https://bank.example.test/b','B')]
   with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(lambda row:row[0].put('pages','page',row[1],{'title':row[2]},'page_id'),writes))
   reopened=PublicRegistry(p)
   self.assertEqual({row['title'] for row in reopened.values('pages')},{'A','B'})
   self.assertEqual({row['title'] for row in right.values('pages')},{'A','B'})

 def test_public_date_parser_handles_gregorian_and_jalali_dates(self):
  from datetime import date
  from shahab_mcp_core.parsers import parse_public_date,_PERSIAN_MONTHS
  month=next(name for name,value in _PERSIAN_MONTHS.items() if value==2)
  self.assertEqual(parse_public_date('2026-05-10'),date(2026,5,10))
  self.assertEqual(parse_public_date('1405/02/20'),date(2026,5,10))
  self.assertEqual(parse_public_date('20 '+month+' 1405'),date(2026,5,10))
  self.assertIsNone(parse_public_date('2026-02-30'))

 def test_evidence_keeps_same_body_origins_and_replays_each(self):
  from concurrent.futures import ThreadPoolExecutor
  from hashlib import sha256
  from shahab_mcp_core.source import EvidenceRecorder,FetchResult
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)
   p=profile(root,runtime={'state_dir':'state','evidence_dir':'evidence','replay_directory':'evidence/raw'})
   body=b'<main>same public body</main>';digest=sha256(body).hexdigest()
   first=FetchResult('https://bank.example.test/a','https://bank.example.test/a',200,'text/html',None,body,digest,'2030-01-01T00:00:00Z','live',len(body),1.0)
   second=FetchResult('https://bank.example.test/b','https://bank.example.test/b',200,'text/html',None,body,digest,'2030-01-01T00:00:01Z','live',len(body),1.0)
   recorder=EvidenceRecorder(p)
   with ThreadPoolExecutor(max_workers=8) as pool:
    list(pool.map(recorder.save,[first,second]*8))
   metadata=json.loads((recorder.root/(digest+'.json')).read_text(encoding='utf-8'))
   self.assertEqual({row['requested_url'] for row in metadata['observations']},{first.requested_url,second.requested_url})
   self.assertEqual((recorder.root/(digest+'.body')).read_bytes(),body)
   replay=SourceClient(p).fetch(second.requested_url)
   self.assertEqual(replay.freshness,'offline');self.assertEqual(replay.requested_url,second.requested_url)
   self.assertEqual(replay.sha256,digest)

 def test_source_rejects_unrequested_content_type(self):
  with tempfile.TemporaryDirectory() as d:
   p=profile(Path(d));client=SourceClient(p,transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'image/png'},content=b'not an image')))
   with self.assertRaises(SourceError) as cm:client.fetch('https://bank.example.test/data')
   self.assertEqual(cm.exception.code,'unsupported_content_type');client.close()

 def test_14_contact_numbers_extract_from_text_and_tel_links(self):
  from shahab_mcp_core.parsers import parse_contact_channels
  raw="<main><p>\u0645\u0631\u06a9\u0632 \u062a\u0645\u0627\u0633: \u06f0\u06f2\u06f1-\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8</p><a href=\"tel:+98-912-345-6789\">\u067e\u0634\u062a\u06cc\u0628\u0627\u0646\u06cc</a><script>02199999999</script></main>".encode()
  rows=parse_contact_channels(raw)
  self.assertEqual({r["value"] for r in rows},{"021-12345678","+98-912-345-6789"})
  self.assertTrue(any(r["evidence_type"]=="tel_link" for r in rows))
 def test_15_news_sort_shared_core_newest_first(self):
  from shahab_mcp_core.parsers import sort_public_news
  rows=[{"published_date":"2026-04-21"},{"published_date":"2026-11-18"},{"published_date":None}]
  self.assertEqual([x.get("published_date") for x in sort_public_news(rows)],
                   ["2026-11-18","2026-04-21",None])

if __name__=='__main__':unittest.main(verbosity=2)
