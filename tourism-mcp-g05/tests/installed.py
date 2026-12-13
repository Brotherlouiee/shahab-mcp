"""Private replay required. Run in a new lab with config/offline.json and replay/."""
import sys,json,asyncio,hashlib
from datetime import datetime,timezone
from pathlib import Path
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
async def run():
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
        sid=services['unique_ids']['سپرده جاری']
        assert 'جاری' in (await get('service_details',service_id=sid))['data']['text']
        assert (await get('search',query='سپرده'))['data']['items']
        assert (await get('search',query='xyznevermatched9988'))['status']=='not_found'
        systems=(await get('digital_systems'))['data']['systems']
        assert len(systems)>=2
        docs=(await get('documents'))['data']
        doc=docs['unique_ids']['برگ درخواست افتتاح حساب']
        assert (await get('read_document',document_id=doc))['data']['document_type']=='pdf'
        for key in ['contact','news']:
            assert (await get(key))['data']['items']
        for key in ['branches','faq']:
            r=await get(key)
            assert r['status']=='partial' and r['warnings'] and r['sources']
        feed=(await get('rss'))['data']['items']
        assert len(feed)==1
        assert (await get('rss',feed_id=feed[0]['feed_id']))['status']=='ok'
        first=(await get('services',limit=5))['data']
        second=(await get('services',page_token=first['next_page_token']))['data']
        assert [x['service_id'] for x in first['items']+second['items']]==[x['service_id'] for x in services['items']]
    async with Client(params,read_timeout_seconds=45) as c:
        assert 'جاری' in (await call(c,'service_details',{'service_id':sid}))['data']['text']
    print('PASS')
try:asyncio.run(run())
finally:(root/'matrix.json').write_text(json.dumps(rows,indent=2))
