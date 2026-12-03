"""Bounded real MCP calls; outcome capture is not a 20-question score."""
import asyncio,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters
ROOT=Path(__file__).resolve().parents[1]
DEADLINE=datetime.fromisoformat('2026-12-03T10:52:30+00:00')
def save(out): (ROOT/'reports'/'all_tools_live.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
async def main():
 p=StdioServerParameters(command=sys.executable,args=['-m','bank_project','--profile',str(ROOT/'config'/'bank_profile.json')],env=os.environ.copy())
 out={'started_at_utc':datetime.now(timezone.utc).isoformat(),'transport':'MCP SDK stdio','calls':[],'note':'Not a semantic 20-question score; unresolved identifiers are placeholders.'}
 order=['sitemap','categories','services','list_pages','read_page','service_details','search','documents','read_document','digital_systems','contact','branches','news','rss','faq']
 ids={'page_id':'unresolved','category_id':'unresolved','service_id':'unresolved','document_id':'unresolved'}
 async with Client(p,read_timeout_seconds=45) as c:
  out['registered_tools']=[t.name for t in (await c.list_tools()).tools];save(out)
  for name in order:
   remaining=(DEADLINE-datetime.now(timezone.utc)).total_seconds()
   if remaining<=5:out['deadline_reached']=True;break
   args={}
   if name=='list_pages':args={'category_id':ids['category_id']}
   if name=='read_page':args={'page_id':ids['page_id']}
   if name=='service_details':args={'service_id':ids['service_id']}
   if name=='read_document':args={'document_id':ids['document_id']}
   if name=='search':args={'query':'تسهیلات'}
   row={'tool':'tb_'+name,'arguments':args,'started_at_utc':datetime.now(timezone.utc).isoformat()}
   try:
    r=await asyncio.wait_for(c.call_tool('tb_'+name,args),timeout=min(30,remaining-2))
    obj=getattr(r,'structuredContent',None) or getattr(r,'structured_content',None)
    row.update(is_error=bool(getattr(r,'isError',False)),result=obj if isinstance(obj,dict) else None)
    if row['result'] is None:row['content']=[x.model_dump(mode='json') for x in r.content]
    data=(obj or {}).get('data') or {};items=data.get('items') or []
    for key in ids:
     for item in items:
      if isinstance(item,dict) and item.get(key):ids[key]=item[key];break
   except Exception as e:row['exception']=type(e).__name__+': '+str(e)[:500]
   row['finished_at_utc']=datetime.now(timezone.utc).isoformat();out['calls'].append(row);save(out)
 out['finished_at_utc']=datetime.now(timezone.utc).isoformat();save(out)
 print(json.dumps({'called':len(out['calls']),'registered':len(out['registered_tools'])}))
asyncio.run(main())
