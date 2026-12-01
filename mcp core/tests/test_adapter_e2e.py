from __future__ import annotations
import json,tempfile,unittest
from pathlib import Path
import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.registry import PublicRegistry
from shahab_mcp_core.source import SourceClient

class AdapterE2ETests(unittest.TestCase):
 def test_discovery_services_details_and_evidence(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td); cfg=root/'config'/'bank_profile.json';cfg.parent.mkdir()
   cfg.write_text(json.dumps({'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample Bank','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{'home':['https://bank.example.test/'],'services':['https://bank.example.test/services']},'category_routes':{},'selectors':{'service_card':'.card','service_title':'h2','service_link':'a'},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
   profile=load_profile(cfg)
   def handler(req):
    if req.url.path=='/services':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><div class="card"><h2>Public loan guide</h2><a href="https://bank.example.test/loan">Read</a></div></main>')
    if req.url.path=='/loan':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><h1>Public loan guide</h1><p>Eligibility and documents</p><table><tr><th>Item</th></tr><tr><td>Identity</td></tr></table></main>')
    return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><h1>Public information</h1><a href="https://bank.example.test/services">Services</a></main>')
   client=SourceClient(profile,transport=httpx.MockTransport(handler));adapter=GenericBankAdapter(profile,client,PublicRegistry(profile))
   discovery=adapter.call('sitemap',{});self.assertEqual(discovery.status,'not_found');self.assertFalse(discovery.data['items']);self.assertEqual(discovery.coverage['automatic_discovery'],False)
   listed=adapter.call('services',{});self.assertEqual(listed.status,'ok');self.assertEqual(listed.data['items'][0]['title'],'Public loan guide')
   detail=adapter.call('service_details',{'service_id':listed.data['items'][0]['service_id']});self.assertEqual(detail.status,'ok');self.assertIn('Eligibility',detail.data['text']);self.assertEqual(len(detail.data['tables']),1)
   searched=adapter.call('search',{'query':'Eligibility'})
   self.assertEqual(searched.status,'ok')
   self.assertTrue(any(item['service_id']==detail.data['service_id'] and item['match_type']=='previously_read_content' for item in searched.data['items']))
   restarted=GenericBankAdapter(profile,client,PublicRegistry(profile))
   after_restart=restarted.call('search',{'query':'documents'})
   self.assertTrue(any(item['service_id']==detail.data['service_id'] for item in after_restart.data['items']))
   self.assertEqual(len(list((root/'evidence'/'raw').glob('*.body'))),2);client.close()
 def test_news_only_returns_articles_and_applies_dates_honestly(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cfg=root/'config'/'bank_profile.json';cfg.parent.mkdir()
   cfg.write_text(json.dumps({'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{'news':['https://bank.example.test/news']},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
   profile=load_profile(cfg)
   html=b'<main><article><h2><a href="https://bank.example.test/news/1">Public notice</a></h2><time datetime="2026-05-10">10 May 2026</time><p>Official announcement</p></article><article><h2><a href="https://bank.example.test/news/2">Undated notice</a></h2><p>Announcement</p></article><a href="https://bank.example.test/about">About us</a></main>'
   client=SourceClient(profile,transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'text/html'},content=html)))
   adapter=GenericBankAdapter(profile,client,PublicRegistry(profile))
   result=adapter.call('news',{'from_date':'2026-05-01','to_date':'2026-05-20'})
   self.assertEqual(result.status,'partial')
   self.assertEqual([row['title'] for row in result.data['items']],['Public notice'])
   self.assertTrue(result.data['date_filters_applied']);self.assertTrue(result.warnings)
   self.assertFalse(result.data['whole_site_search'])
   client.close()
 def test_read_document_content_is_searchable_after_registration(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cfg=root/'config'/'bank_profile.json';cfg.parent.mkdir()
   cfg.write_text(json.dumps({'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{'documents':['https://bank.example.test/docs']},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
   profile=load_profile(cfg)
   csv=b'Name,Requirement\\nCollateral certificate,Required\\n'
   def handler(req):
    if req.url.path=='/docs':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><a href="https://bank.example.test/requirements.csv">Requirements</a></main>')
    return httpx.Response(200,headers={'content-type':'text/csv'},content=csv)
   client=SourceClient(profile,transport=httpx.MockTransport(handler));adapter=GenericBankAdapter(profile,client,PublicRegistry(profile))
   listed=adapter.call('documents',{});self.assertEqual(listed.status,'ok')
   read=adapter.call('read_document',{'document_id':listed.data['items'][0]['document_id']})
   self.assertEqual(read.status,'ok')
   search=adapter.call('search',{'query':'Collateral certificate'})
   self.assertTrue(any(item['document_id']==read.data['document_id'] and item['match_type']=='previously_read_content' for item in search.data['items']))
   client.close()
 def test_contact_tool_returns_phone_text_and_tel_with_provenance(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cfg=root/'config'/'bank_profile.json';cfg.parent.mkdir()
   cfg.write_text(json.dumps({'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{'contact':['https://bank.example.test/contact']},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
   profile=load_profile(cfg)
   body='<main><p>Contact: \u06f0\u06f2\u06f1-\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8</p><a href=\"tel:+98-912-345-6789\">Support</a></main>'.encode()
   client=SourceClient(profile,transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'text/html'},content=body)))
   result=GenericBankAdapter(profile,client,PublicRegistry(profile)).call('contact',{'channel_type':'phone'})
   self.assertEqual(result.status,'ok');self.assertEqual({x['value'] for x in result.data['items']},{'021-12345678','+98-912-345-6789'})
   self.assertTrue(all(x['source_sha256'] for x in result.data['items']));client.close()
 def test_digital_links_are_not_reported_as_verified_systems(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cfg=root/'config'/'bank_profile.json';cfg.parent.mkdir()
   cfg.write_text(json.dumps({'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{'digital_systems':['https://bank.example.test/digital']},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
   profile=load_profile(cfg);calls=[]
   body=b'<main><a href="https://bank.example.test/mobile">Mobile banking</a><a href="https://apps.example.test/app">Download app</a></main>'
   client=SourceClient(profile,transport=httpx.MockTransport(lambda req:(calls.append(req.url.path) or httpx.Response(200,headers={'content-type':'text/html'},content=body))))
   adapter=GenericBankAdapter(profile,client,PublicRegistry(profile))
   result=adapter.call('digital_systems',{})
   self.assertEqual(result.status,'partial');self.assertEqual(result.data['systems'],[])
   self.assertEqual({row['reference_type'] for row in result.data['external_references']},{'official_page_link_not_system','unverified_external_reference'})
   unsupported=adapter.call('digital_systems',{'platform':'android'})
   self.assertEqual(unsupported.status,'not_supported');self.assertEqual(calls,['/digital'])
   filtered=adapter.call('digital_systems',{'query':'Mobile'})
   self.assertEqual(len(filtered.data['external_references']),1);self.assertEqual(filtered.data['external_references'][0]['identity_status'],'unverified_as_digital_system')
   client.close()
 def test_access_denied_is_a_blocked_result(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cfg=root/'config'/'bank_profile.json';cfg.parent.mkdir()
   cfg.write_text(json.dumps({'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{'services':['https://bank.example.test/services']},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
   profile=load_profile(cfg);client=SourceClient(profile,transport=httpx.MockTransport(lambda req:httpx.Response(403)))
   result=GenericBankAdapter(profile,client,PublicRegistry(profile)).call('services',{})
   self.assertEqual(result.status,'blocked');self.assertEqual(result.error['code'],'http_error');client.close()
if __name__=='__main__':unittest.main(verbosity=2)
