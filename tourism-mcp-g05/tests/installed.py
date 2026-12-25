"""Private replay required. Run in a new lab with config/offline.json and replay/."""
import sys,json,asyncio,hashlib
from bs4 import BeautifulSoup
from xml.etree import ElementTree

def normalized(text):
    letters=str.maketrans('يىك۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','ییک01234567890123456789')
    return ' '.join(text.translate(letters).replace(chr(8204),' ').replace(chr(8207),' ').split())
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urljoin
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from shahab_mcp_core.contracts import TOOLS
from shahab_mcp_core.server import READ_ONLY_ANNOTATIONS

root=Path(sys.argv[1]).resolve()
profile=root/'config/offline.json'
assert json.loads(profile.read_text(encoding='utf8'))['runtime']['replay_directory']=='replay'
params=StdioServerParameters(command=sys.executable,args=['-I','-B','-m','bank_project','--profile',str(profile)],cwd=str(root))
rows=[]
def now():return datetime.now(timezone.utc).isoformat()
async def call(client,key,args,invalid=False):
    t=now()
    r=await client.call_tool('tourism_'+key,args)
    data=r.structured_content
    with (root/'trace.jsonl').open('a',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps([t,key,args,r.model_dump(mode='json')],ensure_ascii=False)+'\n')
    assert bool(r.is_error)==invalid,key
    if not invalid:
        assert set(['status','data','sources','observed_at','freshness','coverage','warnings','error'])<=data.keys()
        assert data['freshness']!='live'
        for ref in data['sources']:
            if ref.get('sha256'):
                assert hashlib.sha256((root/'replay'/(ref['sha256']+'.body')).read_bytes()).hexdigest()==ref['sha256']
    rows.append([t,key,'invalid' if invalid else 'valid','rejected' if invalid else data['status']])
    return None if invalid else data
async def check_feed(c,key,count):
    feeds=(await call(c,'rss',{}))['data']['items']
    assert len(feeds)==1
    r=await call(c,'rss',{'feed_id':feeds[0]['feed_id']})
    raw=(root/'replay'/(key+'.body')).read_bytes()
    source=r['sources'][0]
    assert source['sha256']==hashlib.sha256(raw).hexdigest()
    assert source['requested_url']==source['url']==feeds[0]['feed_url']
    expected=ElementTree.fromstring(raw).findall('./channel/item')
    actual=r['data']['items']
    assert r['status']=='ok' and len(expected)==len(actual)==count
    assert r['coverage']['feed_empty']==(count==0)
    for x,y in zip(expected,actual,strict=True):
        assert normalized(x.findtext('title'))==y['title']
        assert x.findtext('link')==y['url']
        assert x.findtext('pubDate')==y['published_at']
    print('PASS RSS',key,count)

async def run():
    if (root/'replay/038.json').exists():
        async with Client(params,read_timeout_seconds=45) as c:
            await check_feed(c,'038',20)
        return
    async with Client(params,read_timeout_seconds=45) as c:
        tools=(await c.list_tools()).tools
        assert len(tools)==15
        schemas={t.name:t.model_dump(mode='json',by_alias=True) for t in tools}
        (root/'contract.json').write_text(json.dumps(schemas,indent=2))
        for spec in TOOLS:
            t=schemas['tourism_'+spec.name]
            assert all(t['annotations'][k]==v for k,v in READ_ONLY_ANNOTATIONS.items())
            assert set(t['inputSchema']['properties'])=={x[0] for x in spec.fields}
            await call(c,spec.name,{spec.fields[0][0]:{}},True)
        async def get(k,**args):return await call(c,k,args)
        tree=(await get('sitemap'))['data']
        cats=(await get('categories'))['data']['unique_ids']
        pages=(await get('list_pages',category_id=cats['home']))['data']['items']
        assert tree['entry_pages']['home'] in [p['page_id'] for p in pages]
        assert 'گردشگری' in (await get('read_page',page_id=pages[0]['page_id']))['data']['title']
        services=(await get('services'))['data']
        raw=(root/'replay/132.body').read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        anchors={(normalized(a.get_text(' ',strip=True)),urljoin('https://www.tourismbank.ir/',a['href']))
                 for a in BeautifulSoup(raw,'html.parser').select('a[href]')}
        assert len(services['items'])==42
        for row in services['items']:
            assert row['source_sha256']==digest and (row['title'],row['url']) in anchors, row['title']
        kinds={row['title']:row['service_type'] for row in services['items']}
        assert kinds['انواع حساب ارزی']=='account' and kinds['ضمانت نامه ارزی']=='guarantee'
        assert kinds['مدیریت سپرده های چند امضایی']=='digital_service'
        assert kinds['کارت هدیه']=='card' and kinds['گردش کارت']=='loan'
        sid=services['unique_ids']['سپرده جاری']
        assert 'جاری' in (await get('service_details',service_id=sid))['data']['text']
        assert (await get('search',query='سپرده'))['data']['items']
        assert (await get('search',query='xyznevermatched9988'))['status']=='not_found'
        systems=(await get('digital_systems'))['data']['systems']
        assert {s['system_name'] for s in systems}=={'تلفن بانک','همراه بانک','اینترنت بانک'}
        for system in systems:
            assert system['source_sha256']==digest and (system['system_name'],system['url']) in anchors
        docs=(await get('documents'))['data']
        doc=docs['unique_ids']['برگ درخواست افتتاح حساب']
        assert (await get('read_document',document_id=doc))['data']['document_type']=='pdf'
        assert (await get('contact'))['data']['items']
        for filters,count in [({'limit':100},13),({'limit':200,'from_date':'2026-11-14','to_date':'2026-12-13'},2)]:
            data=(await get('news',**filters))['data']
            assert len(data['items'])==count and data['next_page_token'] is None
        news=(await get('news',limit=5))['data']
        assert news['next_page_token']
        assert (await get('news',limit=5,page_token=news['next_page_token']))['data']['items']
        r=await get('branches')
        assert r['status']=='partial' and r['warnings'] and not r['data']['items']
        for province,city in [('تهران','تهران'),('فارس','شیراز'),('اصفهان','کاشان')]:
            branch=await get('branches',province=province,city=city)
            assert branch['status']=='partial' and not branch['data']['items']
        empty=await get('branches',query='xyznevermatched9988')
        assert empty['status']=='partial' and not empty['data']['items']
        r=await get('faq')
        raw=(root/'replay/175.body').read_bytes()
        assert r['sources'][0]['sha256']==hashlib.sha256(raw).hexdigest()
        sections=BeautifulSoup(raw,'html.parser').find_all('section',itemtype='http://schema.org/Question')
        sections=[node for node in sections if node.find(itemprop='acceptedAnswer')]
        assert len(sections)==len(r['data']['items'])==10 and r['status']=='ok'
        for node,item in zip(sections,r['data']['items'],strict=True):
            for prop,field in [('name','question'),('acceptedAnswer','answer')]:
                expected=normalized(node.find(itemprop=prop).get_text(' ',strip=True))
                assert expected and expected==item[field]
        assert not (await get('faq',query='xyznevermatched9988'))['data']['items']
        await check_feed(c,'141',0)
        first=(await get('services',limit=5))['data']
        second=(await get('services',page_token=first['next_page_token']))['data']
        assert [x['service_id'] for x in first['items']+second['items']]==[x['service_id'] for x in services['items']]
    async with Client(params,read_timeout_seconds=45) as c:
        assert 'جاری' in (await call(c,'service_details',{'service_id':sid}))['data']['text']
    print('PASS')
try:asyncio.run(run())
finally:(root/'matrix.json').write_text(json.dumps(rows,indent=2))
