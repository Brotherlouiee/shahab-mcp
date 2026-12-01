import asyncio,json,os,sys,tempfile,time
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters
ROOT=Path(os.environ.get('SHAHAB_ROOT',Path(__file__).resolve().parents[1])); OUT=Path(os.environ.get('CLOSEOUT_FOLLOWUP',ROOT/'reports'/'saman_closeout_followup.json'))
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
async def main():
 trace=[]; checks={}; started=time.monotonic()
 with tempfile.TemporaryDirectory(prefix='saman-closeout-followup-') as state:
  env=dict(os.environ); env.update({'PYTHONPATH':str(ROOT/'src'),'SAMAN_MCP_STATE_DIR':state,'SAMAN_MCP_CAPTURE':'1'}); env.pop('SAMAN_MCP_OFFLINE',None);env.pop('SAMAN_MCP_REPLAY_DIR',None)
  async with Client(StdioServerParameters(command=sys.executable,args=['-m','saman_mcp.server'],cwd=str(ROOT),env=env),read_timeout_seconds=60) as c:
   async def call(n,a):
    t=time.monotonic();r=await c.call_tool(n,a);d=r.structured_content;trace.append({'tool':n,'arguments':a,'elapsed_seconds':round(time.monotonic()-t,3),'is_error':r.is_error,'response':d});return d
   docs=await call('sb_documents',{'limit':100})
   search=await call('sb_search',{'query':'کارت','content_type':'document','limit':20})
   checks['document_title_search']={'listed':len(docs.get('data',{}).get('documents',[])),'matches':len(search.get('data',{}).get('items',[])),'match_ids_from_registry':{x['item_id'] for x in search.get('data',{}).get('items',[])} <= {x['document_id'] for x in docs.get('data',{}).get('documents',[])},'status':search.get('status')}
   loans=await call('sb_services',{'category_id':'loans','limit':100})
   rows=loans.get('data',{}).get('services',[]); target=next((x for x in rows if (x.get('source_url') or '').endswith('/sme/loans/working-capital/equipment-loan')),None)
   checks['equipment_service_found']=bool(target)
   if target:
    q09=await call('sb_service_details',{'service_id':target['service_id']}); checks['Q09']={'status':q09.get('status'),'freshness':q09.get('freshness'),'financing_ratio':q09.get('data',{}).get('financing_ratio'),'repayment_period':q09.get('data',{}).get('repayment_period'),'rate':q09.get('data',{}).get('rate'),'maximum_amount':q09.get('data',{}).get('maximum_amount'),'sources':q09.get('sources')}
 payload={'mission':'SHAHAB-SAMAN-PUBLIC-MCP-ONE-PASS-CLOSEOUT','test_name':'focused live MCP/STDIO follow-up for exact document query and Q09; independent model execution not asserted','online':True,'tls_verification':'default verify=True','duration_seconds':round(time.monotonic()-started,3),'checks':checks,'trace':trace}
 OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({k:v for k,v in payload.items() if k!='trace'},ensure_ascii=False,indent=2))
asyncio.run(main())

