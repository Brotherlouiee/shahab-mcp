from __future__ import annotations
import json, tempfile, unittest
from pathlib import Path
from io import BytesIO
import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.parsers import parse_document
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.registry import PublicRegistry
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.server import build_server

class Step02Tests(unittest.TestCase):
 def make(self, root, routes, *, content_extraction=None, banking=None, selectors=None, runtime=None):
  config={'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample Bank','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':routes,'category_routes':{},'selectors':selectors or {},'runtime':runtime or {'state_dir':'state','evidence_dir':'evidence'}}
  if content_extraction:config['content_extraction']=content_extraction
  if banking:config['banking']=banking
  path=root/'config'/'bank_profile.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(config),encoding='utf-8')
  return load_profile(path)
 def test_minimal_profile_adds_candidate_annotation_without_identity_or_destination_fetch(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);profile=self.make(root,{'digital_systems':['https://bank.example.test/digital']})
   calls=[]
   body=('''<main><p>بانک خدمات بانکی و بانکداری الکترونیک ارائه می‌کند.</p>
     <a href="https://bank.example.test/mobile">همراه‌بانک</a>
     <a href="https://app-store.example.test/mobile">همراه بانک</a>
     <a href="https://bank.example.test/faq">سوالات متداول همراه بانک</a>
     <a href="https://bank.example.test/generic">سامانه</a></main>''').encode()
   def handler(req):
    calls.append((req.method,str(req.url)))
    if req.url.path!='/digital':self.fail('candidate destination must not be fetched')
    return httpx.Response(200,headers={'content-type':'text/html'},content=body)
   client=SourceClient(profile,transport=httpx.MockTransport(handler));adapter=GenericBankAdapter(profile,client,PublicRegistry(profile))
   result=adapter.call('digital_systems',{})
   self.assertEqual(result.status,'partial');self.assertEqual(result.data['systems'],[])
   refs=result.data['external_references'];annotated=[x for x in refs if x.get('candidate_classification')]
   self.assertEqual(len(annotated),1);ref=annotated[0]
   self.assertEqual(ref['label'],'همراه بانک')
   self.assertEqual(ref['identity_status'],'unverified_as_digital_system')
   self.assertFalse(ref['destination_fetched'])
   self.assertEqual(ref['candidate_classification']['candidate_status'],'unverified_candidate')
   self.assertFalse(ref['candidate_classification']['identity_verified'])
   self.assertEqual(ref['candidate_classification']['evidence']['anchor_text'],'همراه بانک')
   self.assertEqual(ref['candidate_classification']['evidence']['source_sha256'],result.sources[0]['sha256'])
   self.assertEqual(calls,[('GET','https://bank.example.test/digital')])
   client.close()
 def test_generic_candidate_rule_reuses_across_three_isolated_synthetic_banks(self):
  cases=[('alpha_bank','alpha.example.test','همراه بانک','mobile_banking'),
         ('beta_bank','beta.example.test','اینترنت بانک','internet_banking'),
         ('gamma_bank','gamma.example.test','Online banking','internet_banking')]
  for bank_id,host,label,expected_type in cases:
   with self.subTest(bank=bank_id),tempfile.TemporaryDirectory() as td:
    root=Path(td);path=root/'config'/'bank_profile.json';path.parent.mkdir(parents=True)
    profile_data={'schema_version':1,'bank_id':bank_id,'bank_name':bank_id.title(),'tool_prefix':'bank',
      'official_domains':[host],'base_url':f'https://{host}/',
      'source_routes':{'digital_systems':[f'https://{host}/digital']},'category_routes':{},'selectors':{},
      'runtime':{'state_dir':'state','evidence_dir':'evidence'}}
    path.write_text(json.dumps(profile_data,ensure_ascii=False),encoding='utf-8')
    profile=load_profile(path);body=f'<main><p>خدمات بانکی برای مشتریان</p><a href="https://{host}/channel">{label}</a></main>'.encode()
    calls=[];client=SourceClient(profile,transport=httpx.MockTransport(lambda req:(calls.append(str(req.url)) or httpx.Response(200,headers={'content-type':'text/html'},content=body))))
    registry=PublicRegistry(profile);adapter=GenericBankAdapter(profile,client,registry);result=adapter.call('digital_systems',{})
    candidates=[x for x in result.data['external_references'] if x.get('candidate_classification')]
    self.assertEqual(len(candidates),1);self.assertEqual(candidates[0]['candidate_classification']['system_type'],expected_type)
    self.assertEqual(candidates[0]['candidate_classification']['rule_version'],'banking-digital-candidate-v1')
    self.assertEqual(result.data['systems'],[]);self.assertEqual(registry.values('systems'),[])
    self.assertEqual(calls,[f'https://{host}/digital']);client.close()
 def test_service_system_relation_stays_absent_without_exact_profile_url(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);profile=self.make(root,{'services':['https://bank.example.test/services'],'digital_systems':['https://bank.example.test/digital']},selectors={'service_card':'.card','service_title':'h2','service_link':'a'},banking={'digital_system_rules':[{'rule_id':'mobile','source_routes':['digital_systems'],'system_name':'Sample Mobile','system_type':'mobile_banking','anchor_terms':['mobile banking'],'context_terms':['mobile banking access'],'service_url':'https://bank.example.test/other','service_relation_terms':['loan services']}]})
   def handler(req):
    if req.url.path=='/services':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><div class="card"><h2>Loan</h2><a href="/loan">Details</a></div></main>')
    return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><p>Mobile banking access for loan services.</p><a href="/mobile">Mobile banking</a></main>')
   client=SourceClient(profile,transport=httpx.MockTransport(handler));registry=PublicRegistry(profile);adapter=GenericBankAdapter(profile,client,registry)
   service=adapter.call('services',{}).data['items'][0];result=adapter.call('digital_systems',{'service_id':service['service_id']})
   self.assertEqual(result.status,'partial');self.assertEqual(result.data['association_status'],'association_not_observed')
   self.assertEqual(registry.relations(source_id=service['service_id'],relation_type='service_uses_system'),[])
   client.close()
 def test_content_extraction_is_applied_and_raw_evidence_kept(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);profile=self.make(root,{'home':['https://bank.example.test/']},content_extraction={'by_route':{'home':{'rule_id':'home-body','root_selector':'#article','remove_selectors':['.ad']}}})
   body=b'<html><head><title>Bank</title><script type="application/ld+json">{"@type":"Thing","name":"Evidence"}</script></head><body><header>HEADER NOISE</header><main id="article"><h1>Title</h1><div class="ad">AD NOISE</div><p>Body</p><table><tr><th>Fee</th><td>None</td></tr></table><ul><li>Requirement</li></ul></main><footer>FOOTER NOISE</footer></body></html>'
   client=SourceClient(profile,transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'text/html'},content=body)))
   adapter=GenericBankAdapter(profile,client,PublicRegistry(profile));listed=adapter.call('categories',{})
   page=adapter.call('read_page',{'page_id':'missing'});self.assertEqual(page.status,'not_found')
   # Explicitly register/read through the route used by the shared fetcher.
   _,records=adapter._fetch_html_route('home');page_id=records[0]['page']['page_id'];result=adapter.call('read_page',{'page_id':page_id})
   self.assertEqual(result.status,'ok');self.assertIn('Body',result.data['text']);self.assertNotIn('NOISE',result.data['text']);self.assertNotIn('AD NOISE',result.data['text'])
   self.assertEqual(result.data['extraction']['rule_id'],'home-body');self.assertEqual(len(result.data['tables']),1);self.assertEqual(len(result.data['lists']),1);self.assertTrue(result.data['structured_data'])
   self.assertEqual((root/'evidence'/'raw'/(result.sources[0]['sha256']+'.body')).read_bytes(),body);client.close()
 def test_extensionless_document_rule_and_observed_service_relation(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);profile=self.make(root,{'services':['https://bank.example.test/services']},selectors={'service_card':'.card','service_title':'h2','service_link':'a'},banking={'document_discovery_rules':[{'rule_id':'terms-doc','source_routes':['services'],'document_type':'pdf','url_path_prefixes':['/files/loan-terms/']}]})
   calls=[]
   from pypdf import PdfWriter
   writer=PdfWriter();writer.add_blank_page(width=100,height=100);buf=BytesIO();writer.write(buf);pdf=buf.getvalue()
   def handler(req):
    calls.append(req.url.path)
    if req.url.path=='/services':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><div class="card"><h2>Public loan</h2><a href="/loan">Details</a></div></main>')
    if req.url.path=='/loan':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><h1>Loan details</h1><a href="/files/loan-terms/">Loan terms</a></main>')
    return httpx.Response(200,headers={'content-type':'application/pdf'},content=pdf)
   client=SourceClient(profile,transport=httpx.MockTransport(handler));adapter=GenericBankAdapter(profile,client,PublicRegistry(profile))
   svc=adapter.call('services',{}).data['items'][0]
   self.assertEqual(adapter.call('documents',{'service_id':svc['service_id']}).data['association_status'],'association_not_observed')
   detail=adapter.call('service_details',{'service_id':svc['service_id']});self.assertEqual(detail.status,'ok')
   found=adapter.call('documents',{'service_id':svc['service_id']});self.assertEqual(found.status,'ok');doc=found.data['items'][0]
   self.assertEqual(doc['verification_status'],'unverified_candidate');self.assertEqual(doc['discovery_rule_ids'],['terms-doc']);self.assertIn('/loan',calls);self.assertEqual(calls.count('/files/loan-terms/'),0)
   read=adapter.call('read_document',{'document_id':doc['document_id']});self.assertEqual(read.status,'ok');self.assertEqual(read.data['document_type'],'pdf');self.assertEqual(calls.count('/files/loan-terms/'),1)
   self.assertEqual(parse_document(pdf,url=doc['url'],content_type='application/pdf',claimed_type='pdf')['document_type'],'pdf');client.close()
 def test_invalid_claim_and_text_encoding_rejected(self):
  with self.assertRaisesRegex(ValueError,'document_type_mismatch'):
   parse_document(b'<html>not a pdf</html>',url='https://bank.example.test/a.pdf',content_type='text/html')
  with self.assertRaisesRegex(ValueError,'text_encoding_invalid'):
   parse_document(b'\xff\xfe\xff',url='https://bank.example.test/a.txt',content_type='text/plain')
  with self.assertRaisesRegex(ValueError,'document_type_mismatch'):
   parse_document(b'Name,Value\nFee,None',url='https://bank.example.test/a.txt',content_type='text/csv')
  with self.assertRaisesRegex(ValueError,'document_type_mismatch'):
   parse_document(b'%PDF-1.4',url='https://bank.example.test/a.pdf',content_type='text/html')
  with self.assertRaisesRegex(ValueError,'document_too_large'):
   parse_document(b'x'*20_000_001,url='https://bank.example.test/a.txt',content_type='text/plain')
  from zipfile import ZipFile
  bomb=BytesIO()
  with ZipFile(bomb,'w') as archive:
   archive.writestr('[Content_Types].xml','0'*10_000_001)
   archive.writestr('xl/workbook.xml','<workbook/>')
  with self.assertRaisesRegex(ValueError,'xlsx_archive_limits_exceeded'):
   parse_document(bomb.getvalue(),url='https://bank.example.test/a.xlsx',content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
  traversal=BytesIO()
  with ZipFile(traversal,'w') as archive:
   archive.writestr('[Content_Types].xml','types');archive.writestr('xl/workbook.xml','<workbook/>');archive.writestr('../outside.txt','x')
  with self.assertRaisesRegex(ValueError,'xlsx_archive_unsafe'):
   parse_document(traversal.getvalue(),url='https://bank.example.test/a.xlsx',content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
  text=parse_document('راهنما'.encode(),url='https://bank.example.test/guide.txt',content_type='text/plain')
  self.assertEqual(text['document_type'],'text');self.assertEqual(text['text'],'راهنما')
  from openpyxl import Workbook
  from pypdf import PdfWriter
  workbook=Workbook();workbook.active.append(['نام','مقدار']);workbook.active.append(['کارمزد','بدون'])
  xlsx_io=BytesIO();workbook.save(xlsx_io);xlsx=xlsx_io.getvalue();workbook.close()
  pdf_writer=PdfWriter();pdf_writer.add_blank_page(width=100,height=100);pdf_io=BytesIO();pdf_writer.write(pdf_io);pdf=pdf_io.getvalue()
  accepted=(
   (pdf,'/a.pdf','application/pdf; charset=binary','pdf'),
   (pdf,'/a.pdf','application/octet-stream','pdf'),
   (xlsx,'/a.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','xlsx'),
   (xlsx,'/a.xlsx','application/octet-stream','xlsx'),
   ('نام,مقدار\nکارمزد,بدون'.encode(),'/a.csv','text/csv; charset=utf-8','csv'),
   ('نام,مقدار\nکارمزد,بدون'.encode(),'/a.csv','application/octet-stream','csv'),
   ('راهنما'.encode(),'/a.txt','text/plain; charset=utf-8','text'),
   ('راهنما'.encode(),'/a.txt','application/octet-stream','text'),
  )
  for body,path,mime,kind in accepted:
   with self.subTest(path=path,mime=mime):self.assertEqual(parse_document(body,url='https://bank.example.test'+path,content_type=mime)['document_type'],kind)
  rejected=(
   (pdf,'/a.pdf','text/html'),(pdf,'/a.pdf','application/json'),
   (xlsx,'/a.xlsx','text/html'),(xlsx,'/a.xlsx','application/pdf'),
   (b'a,b\n1,2','/a.csv','text/plain'),(b'a,b\n1,2','/a.csv','application/pdf'),
   (b'guide','/a.txt','text/csv'),(b'guide','/a.txt','application/json'),
  )
  for body,path,mime in rejected:
   with self.subTest(path=path,mime=mime),self.assertRaisesRegex(ValueError,'document_type_mismatch'):
    parse_document(body,url='https://bank.example.test'+path,content_type=mime)
  self.assertEqual(parse_document(b'opaque',url='https://bank.example.test/file.bin',content_type='application/octet-stream')['document_type'],'unsupported')
  with self.assertRaisesRegex(ValueError,'invalid_xlsx'):
   parse_document(b'PK\x03\x04broken',url='https://bank.example.test/a.xlsx',content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
 def test_extraction_operation_overrides_route_and_unmatched_root_is_partial(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);profile=self.make(root,{'home':['https://bank.example.test/']},content_extraction={'by_route':{'home':{'rule_id':'route-rule','root_selector':'main'}},'by_operation':{'read_page':{'rule_id':'read-rule','root_selector':'#article'}}})
   client=SourceClient(profile,transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><p>route</p><article id="article"><p>operation</p></article></main>')))
   adapter=GenericBankAdapter(profile,client,PublicRegistry(profile));parsed=adapter._parse_html(b'<main><p>route</p><article id="article"><p>operation</p></article></main>',url='https://bank.example.test/',route='home',operation='read_page')
   self.assertEqual(parsed['text'],'operation');self.assertEqual(parsed['extraction_rule_id'],'route-rule+read-rule')
   missing=adapter._parse_html(b'<main>body</main>',url='https://bank.example.test/',adapter_override={'root_selector':'#missing'})
   self.assertEqual(missing['extraction_status'],'partial');self.assertEqual(missing['text'],'');client.close()
 def test_profile_named_system_stays_unverified_and_destination_is_never_fetched(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);profile=self.make(root,{'digital_systems':['https://bank.example.test/digital']},banking={'digital_system_rules':[{'rule_id':'mobile-app','source_routes':['digital_systems'],'system_name':'Sample Mobile Banking','system_type':'mobile_banking','platform':'android','anchor_terms':['mobile banking'],'context_terms':['mobile banking services']}]})
   calls=[];body=b'<main><p>Mobile banking services are offered.</p><a href="https://app.example.test/a">Mobile banking</a></main>'
   client=SourceClient(profile,transport=httpx.MockTransport(lambda req:(calls.append(str(req.url)) or httpx.Response(200,headers={'content-type':'text/html'},content=body))))
   adapter=GenericBankAdapter(profile,client,PublicRegistry(profile));result=adapter.call('digital_systems',{'platform':'android'})
   self.assertEqual(result.status,'ok');self.assertEqual(len(result.data['systems']),1);system=result.data['systems'][0]
   self.assertTrue(system['official_source_names_system']);self.assertFalse(system['destination_independently_verified']);self.assertFalse(system['capability_independently_verified']);self.assertFalse(system['destination_fetched'])
   import asyncio
   sdk_result=asyncio.run(build_server(profile,adapter).call_tool('sample_digital_systems',{'platform':'android'}))
   self.assertEqual(sdk_result.structured_content['status'],'ok')
   self.assertEqual(calls,['https://bank.example.test/digital']);client.close()
 def test_source_response_size_guard_remains_active_for_documents(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);profile=self.make(root,{'documents':['https://bank.example.test/docs']},runtime={'state_dir':'state','evidence_dir':'evidence','max_response_bytes':1024})
   client=SourceClient(profile,transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'application/pdf'},content=b'x'*2048)))
   from shahab_mcp_core.source import SourceError
   with self.assertRaisesRegex(SourceError,'response_too_large'):
    client.fetch('https://bank.example.test/large.pdf',accept='application/pdf')
   client.close()
 def test_system_service_relation_requires_exact_profile_url_and_source_terms(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);profile=self.make(root,{'services':['https://bank.example.test/services'],'digital_systems':['https://bank.example.test/digital']},selectors={'service_card':'.card','service_title':'h2','service_link':'a'},banking={'digital_system_rules':[{'rule_id':'loan-mobile','source_routes':['digital_systems'],'system_name':'Loan Mobile','system_type':'mobile_banking','platform':'android','anchor_terms':['mobile banking'],'context_terms':['mobile banking access'],'service_url':'https://bank.example.test/loan','service_relation_terms':['loan services']}]})
   def handler(req):
    if req.url.path=='/services':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><div class="card"><h2>Loan</h2><a href="/loan">Details</a></div></main>')
    return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><p>Mobile banking access for loan services.</p><a href="https://app.example.test/loan">Mobile banking</a></main>')
   client=SourceClient(profile,transport=httpx.MockTransport(handler));registry=PublicRegistry(profile);adapter=GenericBankAdapter(profile,client,registry)
   service=adapter.call('services',{}).data['items'][0];result=adapter.call('digital_systems',{'service_id':service['service_id']})
   self.assertEqual(result.status,'ok');self.assertEqual(len(result.data['systems']),1)
   edges=registry.relations(source_id=service['service_id'],relation_type='service_uses_system');self.assertEqual(len(edges),1);self.assertEqual(edges[0]['witnesses'][0]['evidence_type'],'profile_digital_system_rule')
   client.close()
 def test_conflicting_digital_system_rules_do_not_create_named_system(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);base={'source_routes':{'digital_systems':['https://bank.example.test/digital']},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}
   rules=[{'rule_id':'mobile-one','source_routes':['digital_systems'],'system_name':'App One','system_type':'mobile_banking','anchor_terms':['mobile banking'],'context_terms':['mobile services']},{'rule_id':'mobile-two','source_routes':['digital_systems'],'system_name':'App Two','system_type':'mobile_banking','anchor_terms':['mobile banking'],'context_terms':['mobile services']}]
   profile=self.make(root,base['source_routes'],banking={'digital_system_rules':rules})
   client=SourceClient(profile,transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><p>Mobile services</p><a href="https://app.example.test/">Mobile banking</a></main>')))
   adapter=GenericBankAdapter(profile,client,PublicRegistry(profile));result=adapter.call('digital_systems',{})
   self.assertEqual(result.status,'partial');self.assertEqual(result.data['systems'],[])
   self.assertEqual(result.data['external_references'][0]['identity_status'],'conflicting_profile_rules');self.assertFalse(result.data['external_references'][0]['destination_fetched'])
   client.close()

class Step02SDKTests(unittest.IsolatedAsyncioTestCase):
 async def test_sdk_service_document_chain_uses_real_ids_and_semantic_payload(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);config={'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{'services':['https://bank.example.test/services']},'selectors':{'service_card':'.card','service_title':'h2','service_link':'a'},'banking':{'document_discovery_rules':[{'rule_id':'loan-terms','source_routes':['services'],'document_type':'csv','url_path_prefixes':['/files/terms/']}]},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}
   path=root/'profile.json';path.write_text(json.dumps(config),encoding='utf-8');profile=load_profile(path)
   def handler(req):
    if req.url.path=='/services':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><div class="card"><h2>Public loan</h2><a href="/loan">Details</a></div></main>')
    if req.url.path=='/loan':return httpx.Response(200,headers={'content-type':'text/html'},content=b'<main><a href="/files/terms/">Terms CSV</a></main>')
    return httpx.Response(200,headers={'content-type':'text/csv'},content='نام,مقدار\nکارمزد,بدون'.encode())
   adapter=GenericBankAdapter(profile,SourceClient(profile,transport=httpx.MockTransport(handler)),PublicRegistry(profile));server=build_server(profile,adapter)
   listed=await server.call_tool('sample_services',{});service=listed.structured_content['data']['items'][0]['service_id']
   detail=await server.call_tool('sample_service_details',{'service_id':service});self.assertEqual(detail.structured_content['status'],'ok')
   documents=await server.call_tool('sample_documents',{'service_id':service});document=documents.structured_content['data']['items'][0]['document_id']
   read=await server.call_tool('sample_read_document',{'document_id':document});self.assertEqual(read.structured_content['status'],'ok');self.assertIn('کارمزد',read.structured_content['data']['rows'][1][0])
