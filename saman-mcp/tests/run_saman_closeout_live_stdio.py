from __future__ import annotations
import asyncio, json, os, sys, tempfile, time
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT=Path(os.environ.get('SHAHAB_ROOT',Path(__file__).resolve().parents[1]))
REPORT=Path(os.environ.get('CLOSEOUT_REPORT',ROOT/'reports'/'saman_closeout_live_stdio.json'))
if hasattr(sys.stdout, 'reconfigure'):
 sys.stdout.reconfigure(encoding='utf-8')

def save(payload):
 REPORT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

async def main():
 started=time.monotonic(); trace=[]; checks={}; limits=[]
 with tempfile.TemporaryDirectory(prefix='saman-closeout-cold-') as state:
  env=dict(os.environ); env.update({'PYTHONPATH':str(ROOT/'src'),'SAMAN_MCP_STATE_DIR':state,'SAMAN_MCP_CAPTURE':'1'})
  env.pop('SAMAN_MCP_OFFLINE',None); env.pop('SAMAN_MCP_REPLAY_DIR',None)
  params=StdioServerParameters(command=sys.executable,args=['-m','saman_mcp.server'],cwd=str(ROOT),env=env)
  async with Client(params,read_timeout_seconds=60) as client:
   registered=await client.list_tools()
   checks['tools_registered']=len(registered.tools)==15
   async def call(name,args):
    t=time.monotonic(); r=await client.call_tool(name,args); data=r.structured_content
    trace.append({'tool':name,'arguments':args,'elapsed_seconds':round(time.monotonic()-t,3),'is_error':r.is_error,'response':data})
    return data
   branches=await call('sb_branches',{'city':'\u0634\u06cc\u0631\u0627\u0632','limit':200})
   codes={str(x.get('branch_code')) for x in branches.get('data',{}).get('branches',[])}
   checks['branch_codes_9101_9103_9104']= {'matched':sorted(codes & {'9101','9103','9104'}),'all_three':{'9101','9103','9104'}<=codes}
   checks['branch_source_live']=branches.get('freshness')=='live' and bool(branches.get('sources'))
   docs=await call('sb_documents',{'limit':100})
   docs_rows=docs.get('data',{}).get('documents',[])
   checks['cold_documents_listed']=docs.get('status') in {'ok','partial'} and bool(docs_rows)
   docs_search=await call('sb_search',{'query':'کارت','content_type':'document','limit':20})
   checks['search_document_projection']=bool(docs_search.get('data',{}).get('items'))
   if docs_rows:
    d=docs_rows[0]; read=await call('sb_read_document',{'document_id':d['document_id'],'page_range':'1-2','max_chars':1200})
    checks['document_id_to_read']=read.get('status') in {'ok','partial'} and read.get('coverage',{}).get('document_read') is True
   else: limits.append('circular-letters route produced no current public document links')
   deposits=await call('sb_services',{'category_id':'deposits','limit':100})
   services=deposits.get('data',{}).get('services',[])
   indices={}
   for target in ('/deposit/short-term','/deposit/long-term'):
    row=next((x for x in services if (x.get('source_url') or '').rstrip('/').endswith(target)),None)
    if row:
     detail=await call('sb_service_details',{'service_id':row['service_id']})
     indices[target]={'row':row,'detail':detail}
   checks['deposit_short_long_live']=set(indices)=={'/deposit/short-term','/deposit/long-term'} and deposits.get('freshness')=='live'
   checks['deposit_index_cards']={k:len(v['detail'].get('data',{}).get('index_cards',[])) for k,v in indices.items()}
   for target,v in indices.items():
    cards=v['detail'].get('data',{}).get('index_cards',[])
    child=next((c for c in cards if c.get('source_url') and c.get('source_url').rstrip('/') not in {target,'/deposit'}),None)
    if child:
     child_detail=await call('sb_service_details',{'service_id':child['service_id']})
     checks.setdefault('deposit_child_read',{})[target]={'source_url':child['source_url'],'status':child_detail.get('status'),'has_content':bool(child_detail.get('data'))}
   systems={}
   for q in ('موبایلت','نت‌بانک'):
    systems[q]=await call('sb_digital_systems',{'query':q})
   checks['digital_system_queries']={q:len(x.get('data',{}).get('systems',[])) for q,x in systems.items()}
   feeds=await call('sb_rss',{'limit':20})
   feed_rows=feeds.get('data',{}).get('feeds',[])
   checks['rss_discovered']=bool(feed_rows)
   if feed_rows:
    feed_read=await call('sb_rss',{'feed_id':feed_rows[0]['feed_id'],'limit':10})
    checks['rss_feed_read']={'status':feed_read.get('status'),'xml_valid':feed_read.get('coverage',{}).get('xml_feed_validated'),'items':feed_read.get('coverage',{}).get('items')}
   else: limits.append('no official RSS feed discovered in this live round')
 payload={'mission':'SHAHAB-SAMAN-PUBLIC-MCP-ONE-PASS-CLOSEOUT','test_name':'live MCP/STDIO operational workflow; independent model execution not asserted','started_at_local':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'duration_seconds':round(time.monotonic()-started,3),'online':True,'tls_verification':'httpx default verify=True retained','login_or_write':False,'registered_tool_count':len(registered.tools),'checks':checks,'limitations':limits,'trace':trace}
 save(payload)
 print(json.dumps({k:v for k,v in payload.items() if k!='trace'},ensure_ascii=False,indent=2))

if __name__=='__main__':
 try: asyncio.run(main())
 except Exception as exc:
  save({'mission':'SHAHAB-SAMAN-PUBLIC-MCP-ONE-PASS-CLOSEOUT','test_name':'live MCP/STDIO operational workflow; independent model execution not asserted','online':True,'outcome':'FAILED','exception_type':type(exc).__name__,'message':str(exc)[:1000]})
  raise



