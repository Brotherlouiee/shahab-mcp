"""Non-bank mock transport. Positive and negative cases and recorder evidence."""
import json, tempfile, hashlib, httpx
from pathlib import Path
from bank_project.adapter import BankAdapter
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient
from unittest.mock import patch
from shahab_mcp_core import content
base='https://fixture.example.test/'
bodies={'branches':'<table><tr><th>کد</th><th>شهر</th></tr><tr><td>0017</td><td>شهرنمونه</td></tr></table>',
        'faq':'<dl><dt>پرسش نمونه</dt><dd>پاسخ نمونه</dd></dl>',
        'rss':'<rss version="2.0"><channel><item><title>خبر نمونه</title><link>'+base+'item</link></item></channel></rss>'}
def serve(req):
    assert req.method=='GET' and req.url.host=='fixture.example.test'
    key=req.url.path[1:]
    return httpx.Response(200,headers={'content-type':'text/xml' if key=='rss' else 'text/html'},content=bodies[key].encode())
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    f=root/'config/profile.json'
    f.parent.mkdir()
    p=json.loads((Path(__file__).resolve().parents[1]/'config/bank_profile.json').read_text())
    p.update(bank_id='synthetic',base_url=base,official_domains=['fixture.example.test'],source_routes={k:[base+k] for k in bodies},category_routes={},banking={})
    f.write_text(json.dumps(p))
    profile=load_profile(f)
    client=SourceClient(profile,transport=httpx.MockTransport(serve))
    bank=BankAdapter(profile,client=client)
    with patch.object(content,'parse_faq',wraps=content.parse_faq) as parser:
        assert bank.call('faq',{'query':'پرسش'}).data['items'][0]['answer']=='پاسخ نمونه'
        assert parser.call_count==1
        assert not bank.call('faq',{'query':'ناشناخته'}).data['items']
    assert '0017' in str(bank.call('branches',{'city':'شهرنمونه'}).data)
    assert not bank.call('branches',{'city':'ناموجود'}).data['items']
    feed=bank.call('rss',{}).data['items'][0]['feed_id']
    assert bank.call('rss',{'feed_id':feed}).data['items'][0]['title']=='خبر نمونه'
    assert bank.call('rss',{'feed_id':'invalid'}).status=='not_found'
    for k,b in bodies.items():
        h=hashlib.sha256(b.encode()).hexdigest()
        raw=root/'evidence/raw'
        assert (raw/(h+'.body')).read_bytes()==b.encode()
        assert json.loads((raw/(h+'.json')).read_text())['sha256']==h
    client.close()
    print('PASS synthetic FAQ branches RSS, content.parse_faq spy, 3 recorder body/metadata pairs')
