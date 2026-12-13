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

    # D04: exercise the installed generic error path without depending on a PDF.
    import sys
    from importlib.metadata import version
    from pydantic import ValidationError
    from shahab_mcp_core.source import SourceError
    from shahab_mcp_core.adapter import GenericBankAdapter
    assert version('shahab-mcp-core')=='0.2.5'
    generic=GenericBankAdapter(profile,client=client)
    with patch.object(client,'fetch',side_effect=SourceError('replay_source_missing')):
        try:
            generic.call('rss',{'feed_id':feed})
        except ValidationError as exc:
            fields={e['loc']:e['type'] for e in exc.errors()}
            assert fields=={('error',k):'string_type' for k in ('network_attempts','response_body_bytes')}
            print('D04 reproduced',fields)
        else:
            raise AssertionError('Expected Core 0.2.5 validation defect')

    # D06: reuse the existing Core test host, never install it as a live authority.
    from bank_project.__main__ import main
    from shahab_mcp_core.authorization import ReadAuthorizationProvider
    from shahab_mcp_core import server, adapter_base
    from contextlib import redirect_stderr
    from io import StringIO
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'mcp core'))
    from tests.test_task041_budget_contract import SharedHostBudget
    class TestHost(SharedHostBudget, ReadAuthorizationProvider):
        pass
    host=TestHost(request_limit=2,byte_limit=10000000)
    sent=[]
    def observe(request):
        assert len(host.active)==1 and host.requests==len(sent)+1
        sent.append(request.method)
        return serve(request)
    def exercise(loaded,adapter,*,authorization_provider):
        assert adapter.client.budget_authority is authorization_provider is host
        assert adapter.call('faq',{}).status=='ok'
        assert adapter.call('branches',{}).status=='ok'
        try:
            adapter._fetch(base+'rss')
        except SourceError as e:
            assert e.code=='request_budget_exhausted'
        else:
            raise AssertionError('dispatch should be denied')
        assert sent==['GET','GET'] and host.requests==2 and len(host.settled)==2 and not host.active
        adapter.client.close()
    with patch.object(sys,'argv',['bank_project','--profile',str(f)]), \
         patch.object(server,'run_stdio',side_effect=exercise) as start, \
         patch.object(adapter_base,'SourceClient',side_effect=lambda p:SourceClient(p,transport=httpx.MockTransport(observe))):
        for invalid in [None,object(),ReadAuthorizationProvider()]:
            err=StringIO()
            with redirect_stderr(err):
                try:main(authorization_provider=invalid)
                except SystemExit as exc:assert exc.code==2
                else:raise AssertionError('untrusted launch')
            assert 'request_budget_authority_unavailable' in err.getvalue()
            start.assert_not_called()
        main(authorization_provider=host)
        start.assert_called_once()
        print('PASS D06 missing/incomplete/default authority denied; 2 reservations before dispatch; third denied')
