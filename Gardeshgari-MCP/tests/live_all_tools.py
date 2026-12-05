"""Explicit opt-in smoke runner. Never follows links or submits bank requests.

This file is intentionally not named ``test_*.py``: it makes real HTTPS
requests and must only be invoked deliberately after the separate acceptance
gate. IDs for dependent calls come from earlier responses in the same run.
"""
import asyncio,json,os,sys,re
from datetime import datetime,timezone
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters
ROOT=Path(__file__).resolve().parents[1]
TOOLS=('sitemap','categories','services','list_pages','read_page','service_details','search','documents','read_document','digital_systems','contact','branches','news','rss','faq')
REQUIRED={'list_pages':'category_id','read_page':'page_id','service_details':'service_id','read_document':'document_id'}
def save(out): (ROOT/'reports'/'all_tools_live.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
def first_id(items,key):
    for item in items:
        value=item.get(key) if isinstance(item,dict) else None
        if isinstance(value,str) and value.strip(): return value
    return None
def data_items(result):
    obj=getattr(result,'structuredContent',None) or getattr(result,'structured_content',None) or {}
    data=obj.get('data') or {} if isinstance(obj,dict) else {}
    return obj, data, data.get('items') or []
def quality_record(payload):
    payload=payload if isinstance(payload,dict) else {}
    sources=payload.get('sources') or []
    source_checks=[{'has_url':bool(s.get('url') or s.get('requested_url')),
                    'sha256_valid':bool(re.fullmatch(r'[0-9a-f]{64}',str(s.get('sha256',''))))}
                   for s in sources if isinstance(s,dict)]
    data=payload.get('data') or {}; items=data.get('items') or []
    return {'envelope_present':isinstance(payload.get('status'),str),
            'status':payload.get('status'),'freshness':payload.get('freshness'),
            'coverage':payload.get('coverage') or {},'warnings':payload.get('warnings') or [],
            'sources_count':len(sources),'sources_have_url_and_sha256':bool(source_checks) and all(x['has_url'] and x['sha256_valid'] for x in source_checks),
            'source_checks':source_checks,'items_count':len(items),
            'human_semantic_review_required':True}
def contract_errors(observed, expected):
    errors=[]
    actual_props=(observed or {}).get('properties') or {}; expected_props=expected.get('properties') or {}
    if set(actual_props)!=set(expected_props): errors.append('property_names_mismatch')
    if set((observed or {}).get('required') or [])!=set(expected.get('required') or []): errors.append('required_fields_mismatch')
    for key, spec in expected_props.items():
        got=actual_props.get(key)
        if not isinstance(got,dict): continue
        base=(spec.get('anyOf') or [spec])[0]
        for field in ('type','description','minimum','maximum','default'):
            if field in base and got.get(field)!=base[field]: errors.append(f'{key}.{field}_mismatch')
            elif field=='default' and 'default' in spec and got.get('default')!=spec['default']: errors.append(f'{key}.default_mismatch')
    return sorted(set(errors))
async def main():
 if os.environ.get('TOURISM_LIVE_TEST_ACK')!='YES':
  raise SystemExit('Live calls are disabled by default. Set TOURISM_LIVE_TEST_ACK=YES only after explicit acceptance authorization.')
 budget=float(os.environ.get('TOURISM_LIVE_BUDGET_SECONDS','600'))
 timeout=float(os.environ.get('TOURISM_LIVE_CALL_TIMEOUT_SECONDS','30'))
 if budget<=0 or timeout<=0: raise SystemExit('Live budget and per-call timeout must be positive seconds.')
 deadline=asyncio.get_running_loop().time()+budget
 p=StdioServerParameters(command=sys.executable,args=['-m','bank_project','--profile',str(ROOT/'config'/'bank_profile.json')],env=os.environ.copy())
 out={'started_at_utc':datetime.now(timezone.utc).isoformat(),'transport':'MCP SDK stdio','calls':[],'note':'Tool smoke only; not a semantic acceptance score. Dependent identifiers are taken from this run.','budget_seconds':budget,'per_call_timeout_seconds':timeout}
 ids={}
 async with Client(p,read_timeout_seconds=45) as c:
  listed=(await c.list_tools()).tools
  from shahab_mcp_core.contracts import TOOL_BY_NAME
  out['registered_tools']=[t.name for t in listed]
  expected={'tb_'+n for n in TOOLS}; actual=set(out['registered_tools'])
  schemas={t.name:t.input_schema for t in listed}
  schema_errors={name:contract_errors(schemas.get('tb_'+name),TOOL_BY_NAME[name].json_schema()) for name in TOOLS}
  out['tool_contract_check']={'expected_count':15,'actual_count':len(actual),'missing':sorted(expected-actual),'unexpected':sorted(actual-expected),'schema_errors':{k:v for k,v in schema_errors.items() if v},'passed':expected==actual and all(not v for v in schema_errors.values())}
  out['input_schemas']={k:v for k,v in schemas.items() if k in expected}
  save(out)
  for name in TOOLS:
   if asyncio.get_running_loop().time()>=deadline:
    out['budget_exhausted']=True;break
   args={}
   if name=='list_pages' and ids.get('category_id'): args={'category_id':ids['category_id']}
   if name=='read_page' and ids.get('page_id'): args={'page_id':ids['page_id']}
   if name=='service_details' and ids.get('service_id'): args={'service_id':ids['service_id']}
   if name=='read_document' and ids.get('document_id'): args={'document_id':ids['document_id']}
   if name=='search':args={'query':'تسهیلات'}
   row={'tool':'tb_'+name,'arguments':args,'started_at_utc':datetime.now(timezone.utc).isoformat()}
   required=REQUIRED.get(name)
   if required and not args.get(required):
    row.update(status='skipped_missing_observed_id',skip_reason=f'No {required} was returned by a prior tool in this run.',is_error=None)
    row['finished_at_utc']=datetime.now(timezone.utc).isoformat();out['calls'].append(row);save(out);continue
   try:
    r=await asyncio.wait_for(c.call_tool('tb_'+name,args),timeout=min(timeout,max(0.1,deadline-asyncio.get_running_loop().time())))
    obj=getattr(r,'structuredContent',None) or getattr(r,'structured_content',None)
    result_obj=obj if isinstance(obj,dict) else None
    payload=(result_obj or {}).get('structuredContent') or result_obj or {}
    row.update(is_error=bool(getattr(r,'isError',False)),result=result_obj)
    if row['result'] is None:row['content']=[x.model_dump(mode='json') for x in r.content]
    row['response_quality']=quality_record(payload)
    _,data,items=data_items(r)
    for key in ('category_id','page_id','service_id','document_id','feed_id'):
     value=first_id(items,key)
     if value and key not in ids: ids[key]=value
    row['dependent_ids_available']=sorted(ids)
    row['outcome_class']=row['response_quality']['status'] or ('tool_error' if row['is_error'] else 'unclassified')
   except Exception as e:row['exception']=type(e).__name__+': '+str(e)[:500]
   row['finished_at_utc']=datetime.now(timezone.utc).isoformat();out['calls'].append(row);save(out)
 out['finished_at_utc']=datetime.now(timezone.utc).isoformat();save(out)
 print(json.dumps({'called':len(out['calls']),'registered':len(out['registered_tools'])}))
if __name__=='__main__':
 asyncio.run(main())
