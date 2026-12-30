"""Existing document consumer: exact synthetic TLS bytes and authorized public GET."""
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import http.server,json,socket,ssl,tempfile,threading,unittest
from pathlib import Path
from urllib.parse import urlsplit
from unittest.mock import patch
import httpx
from test_read_flow import fixture
from test_wire import certificate
import test_host_authority as hm
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.adapter import GenericBankAdapter
PDF='application/pdf';XLSX='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

def pdf_bytes():
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
    w=PdfWriter();page=w.add_blank_page(200,100)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
    data=DecodedStreamObject();data.set_data(b'BT /F1 14 Tf 10 40 Td (Public fixture value) Tj ET')
    page[NameObject('/Contents')]=w._add_object(data);buf=BytesIO();w.write(buf);return buf.getvalue()

def excel_bytes():
    from openpyxl import Workbook
    w=Workbook();s=w.active;s.title='Conditions';s.append(['Product','Rate','Note']);s.append(['Public loan',4,None]);buf=BytesIO();w.save(buf);w.close();return buf.getvalue()

@contextmanager
def consumer(root,url,claimed,transport=None,max_response=65536):
    p,plan,_,path,profile=fixture(root,bank='alpha')
    url=SourceClient.canonical_url(url);domain=urlsplit(url).hostname
    cfg=json.loads(profile.read_text());cfg.update(official_domains=[domain],base_url='https://'+domain+'/',source_routes={'documents':[url]},read_contracts={})
    cfg['runtime']['max_response_bytes']=max_response;profile.write_text(json.dumps(cfg));loaded=load_profile(profile)
    p.update(version=hm.VERSION,domains=[domain],seeds=[url],reads=[],profile_sha256=hm.digest(profile),requests=1,response_bytes=max_response,total_bytes=max_response)
    hm.validate(p,plan,loaded.profile,path,profile)
    host=hm.Host(p,root/'audit.jsonl',60,loaded=loaded);provider=hm.Provider(host.channel());client=SourceClient(loaded,transport=transport);adapter=GenericBankAdapter(loaded,client=client,authorization_provider=provider)
    doc=adapter.registry.put('documents','document',url,{'url':url,'title':'public fixture or declared exact public seed','claimed_document_type':claimed},'document_id')
    try:yield adapter,host,doc['document_id']
    finally:
        client.close();host.close();assert not host.active and host.reserved==0 and host.failure is None and not provider.failed

class ConsumerTests(unittest.TestCase):
    def actual(self,claimed,mime,raw,expected=True,max_response=65536):
        with tempfile.TemporaryDirectory(prefix='p17_doc_') as td:
            root=Path(td);ca,key=certificate(root);seen=[]
            class Peer(http.server.BaseHTTPRequestHandler):
                def log_message(self,*a):pass
                def do_GET(self):
                    seen.append(self.path);self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            peer=http.server.HTTPServer(('127.0.0.1',0),Peer);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(ca,key);peer.socket=ctx.wrap_socket(peer.socket,server_side=True)
            t=threading.Thread(target=peer.serve_forever,daemon=True);t.start();original=socket.getaddrinfo
            def dns(name,*args,**kwargs):return original('127.0.0.1' if name=='alpha.example.test' else name,*args,**kwargs)
            def dispatch(req):
                assert str(req.url)=='https://alpha.example.test/file.'+claimed
                with patch('socket.getaddrinfo',side_effect=dns),httpx.Client(verify=ssl.create_default_context(cafile=str(ca)),trust_env=False) as c:
                    return c.get('https://alpha.example.test:'+str(peer.server_port)+req.url.path,headers={'Accept':req.headers['Accept']})
            try:
                with consumer(root,'https://alpha.example.test/file.'+claimed,claimed,httpx.MockTransport(dispatch),max_response) as (app,host,doc):
                    result=app.call('read_document',{'document_id':doc})
                    if expected:
                        self.assertEqual(result.status,'ok');self.assertEqual(result.freshness,'live');self.assertEqual(result.sources[0]['sha256'],sha256(raw).hexdigest());self.assertEqual(host.used,len(raw));self.assertEqual(result.data['document_type'],claimed)
                        if claimed=='pdf':self.assertIn('Public fixture value',result.data['text']);self.assertEqual(result.data['pages_total'],1)
                        if claimed=='xlsx':self.assertEqual(result.data['rows'],[['Product','Rate','Note'],['Public loan','4',None]])
                    else:
                        self.assertNotEqual(result.status,'ok')
                        if len(raw)>max_response:
                            self.assertEqual(result.error['code'],'response_too_large')
                            self.assertEqual(host.used,max_response)
                            self.assertEqual(int(result.error['response_body_bytes']),len(raw))
                    self.assertEqual(host.requests,1);self.assertEqual(seen,['/file.'+claimed])
            finally:peer.shutdown();peer.server_close();t.join()
    def test_pdf_existing_consumer(self):self.actual('pdf',PDF,pdf_bytes())
    def test_xlsx_existing_consumer(self):self.actual('xlsx',XLSX,excel_bytes())
    def test_bad_magic_and_budget(self):
        for kind,mime,raw,size in [('pdf',PDF,b'not a PDF',65536),('xlsx',XLSX,b'PK\x03\x04broken',65536),('pdf',PDF,b'x'*2048,1024)]:
            with self.subTest(kind=kind,budget=size):self.actual(kind,mime,raw,False,size)

if __name__=='__main__':unittest.main()
