"""P17 independent typed public projection, link, and MIME receipt vectors."""
import http.server,json,ssl,tempfile,threading,unittest
from pathlib import Path
from test_wire import certificate,w
from test_payload import payload_plan
from test_read_flow import exercise,search,SourceError
from test_r17_projection import json_profile,json_data,html_profile,closed

class ProjectionMime(unittest.TestCase):
    def actual(self,media,raw,change,expected,positive=True):
        with tempfile.TemporaryDirectory() as td:
            ca,key=certificate(Path(td));received=[]
            class Peer(http.server.BaseHTTPRequestHandler):
                def log_message(self,*a):pass
                def do_POST(self):
                    received.append(self.path);self.rfile.read(int(self.headers['Content-Length']));self.send_response(200)
                    self.send_header('Content-Type',media);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            s=http.server.HTTPServer(('127.0.0.1',0),Peer);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(ca,key);s.socket=ctx.wrap_socket(s.socket,server_side=True)
            t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
            def setup(p):
                rule=change(p);rule['steps'][0]['wire']=dict(version='1.0',request=[],response=[],ratio=10,raw_limit=4096)
            try:
                with exercise(lambda req:w.perform(req,'127.0.0.1',s.server_port,ca),change=setup) as (app,host,sent):
                    if positive:
                        out=search(app);self.assertEqual(out.status,'ok');self.assertEqual(out.data['items'],expected)
                    else:
                        with self.assertRaises(SourceError):search(app)
                    self.assertEqual(len(received),1);self.assertEqual(host.reserved,0)
            finally:s.shutdown();s.server_close();t.join()
    def test_explicit_one_array_wildcard(self):
        raw=json_data();raw['items'][0]['variants']=[{'label':'first','secret_internal':'omit'},{'label':'second'}]
        expected=[dict(account_type='Savings',card_product={'name':'Public debit card','fees':[1,2]},error='none',labels=['first','second'])]
        def change(p):
            rule=payload_plan(p,'json','application/json',{});profile=json_profile()
            profile['fields']['variants']='labels';profile['extractors']['variants']={'path':['variants','*','label'],'wildcard':True}
            profile['schema']['properties']['labels']={'type':'array','items':{'type':'string'}};profile['schema']['required'].append('labels');profile['public_evidence']['labels']='declared public variant labels'
            rule['result']=profile;return rule
        self.actual('application/json',json.dumps(raw).encode(),change,expected)
        raw['items'][0]['variants'][1].pop('label');self.actual('application/json',json.dumps(raw).encode(),change,None,False)
    def test_explicit_html_link_and_title_attribute(self):
        raw=b'<main class="catalog"><article class="product"><h3 class="title">Public loan</h3><span class="code">P1</span><a class="public" href="/details" title="Exact title">Details</a></article></main>'
        def change(p):
            rule=payload_plan(p,'json','application/json',{});rule['steps'][0]['accept']='text/html';profile=html_profile()
            for k,v in [('url','href'),('description','title')]:
                profile['fields'][k]=k;profile['extractors'][k]={'selector':'a.public','value':v};profile['schema']['properties'][k]={'type':'string'};profile['schema']['required'].append(k);profile['public_evidence'][k]='explicit public product link/attribute'
            rule['result']=profile;return rule
        self.actual('text/html',raw,change,[dict(title='Public loan',code='P1',url='https://alpha.example.test/details',description='Exact title')])
        for bad in (b'javascript:alert(1)',b'https://user:pass@alpha.example.test/x',b'https://evil.example/x',b'/details?token=forbidden'):
            with self.subTest(bad=bad):self.actual('text/html',raw.replace(b'/details',bad),change,None,False)
    def test_wildcard_limit_and_encoded_secret_rejection(self):
        from shahab_mcp_core.read_projection import validate,project,check_no_secrets
        from shahab_mcp_core.read_fields import DEFAULT
        rp=json_profile();rp['fields']['variants']='labels';rp['extractors']['variants']={'path':['variants','*','label'],'wildcard':True}
        rp['schema']['properties']['labels']={'type':'array','items':{'type':'string'}};rp['schema']['required'].append('labels');rp['public_evidence']['labels']='public label list'
        raw=json_data();raw['items'][0]['variants']=[{'label':'first'},{'label':'second'}]
        caps=dict(DEFAULT,records=1);validate(rp,'application/json',caps)
        with self.assertRaises(ValueError):project(raw,rp,'application/json',caps)
        rp['extractors']['variants']['path']=['variants','*','*'];
        with self.assertRaises(ValueError):validate(rp,'application/json',DEFAULT)
        with self.assertRaises(ValueError):check_no_secrets({'url':'https://alpha.example.test/fixture%2Dsecret%2D937'},{'fixture-secret-937'})

    def test_actual_vendor_json_and_mime_mismatch(self):
        vendor='application/vnd.p17+json'
        def change(p):return payload_plan(p,'json','application/json',{},decoder=dict(format='json',media=vendor+'; charset=utf-8',options={'charset':'utf-8'}))
        raw=b'[{"name":"Exact literal"}]'
        self.actual(vendor+'; charset=UTF-8',raw,change,[{'name':'Exact literal'}]);self.actual('application/json',raw,change,None,False);self.actual(vendor,b'<wrong/>',change,None,False)
    def test_bom_precedence_and_exact_typed_text(self):
        def change(p):
            rule=payload_plan(p,'json','application/json',{},decoder=dict(format='text',media='text/plain; charset=utf-8',options={'charset':'utf-8'}));rule['result']['fields']={'text':'text'};return rule
        self.actual('text/plain; charset=utf-8',b'\xff\xfe'+ 'Public text \u00e9'.encode('utf-16le'),change,[{'text':'Public text \u00e9'}])

if __name__=='__main__':unittest.main()
