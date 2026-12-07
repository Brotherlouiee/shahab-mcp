from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters


POST_HOST = r'''import hashlib, httpx, json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from shahab_mcp_core.authorization import ReadAuthorization, ReadAuthorizationProvider
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.server import run_stdio
from shahab_mcp_core.source import SourceClient

root=Path(sys.argv[1]); settings=json.loads((root/'host.json').read_text())
events=root/'observer.jsonl'
def fixture_http(self):
    if self._client is None:
        def respond(request):
            payload=request.read().decode('utf-8')
            row={'method':request.method,'url':str(request.url),'body':payload}
            with events.open('a',encoding='utf-8') as out: out.write(json.dumps(row,separators=(',',':'))+'\n')
            if request.method=='GET':
                body=b'<html><main><h1>Available services</h1><a href="/api/catalog-read">Public catalog</a></main></html>'
                return httpx.Response(200,headers={'content-type':'text/html'},content=body)
            if request.method=='POST' and str(request.url)==settings['endpoint'] and payload==settings['body']:
                return httpx.Response(200,headers={'content-type':'application/json'},json={'items':[{'id':'synthetic-1','status':'available'}]})
            return httpx.Response(403,headers={'content-type':'application/json'},json={'error':'denied'})
        self._client=httpx.Client(transport=httpx.MockTransport(respond),verify=True,follow_redirects=False,trust_env=False)
    return self._client
SourceClient._http=fixture_http

class Host(ReadAuthorizationProvider):
    def __init__(self): self.used=False; self.requests=0; self.bytes=0
    def authorize_read(self,*,bank_id,session_id,operation,exact_url,reference):
        if self.used or bank_id!='fixture_bank' or operation!='read_selected_destination' or exact_url!=settings['endpoint'] or reference.get('parent_source_sha256')!=settings['seed_sha256']:
            return None
        self.used=True
        body=settings['body'].encode()
        return ReadAuthorization(bank_id=bank_id,session_id=session_id,operation=operation,exact_url=exact_url,method='POST',
            authorization_ref='SYNTHETIC_HOST_GRANT',expires_at_utc=(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat(),
            max_bytes=10000,request_body=body,request_schema={'type':'object','properties':{'query':{'type':'string','maxLength':40}},'required':['query'],'additionalProperties':False},
            request_body_sha256=hashlib.sha256(body).hexdigest(),read_only_evidence_ref='fixture-contract:read-only-v1',max_requests=1,repeat_safe=False)
    def reserve_dispatch(self,*,bank_id,operation,exact_url,method,request_bytes,max_response_bytes,deadline_seconds):
        if self.requests>=2 or request_bytes>4096 or max_response_bytes>2000000 or deadline_seconds<=0:return None
        self.requests+=1
        return {'n':self.requests,'max_bytes':max_response_bytes,'used':0}
    def record_response_bytes(self,reservation,count):
        if reservation.get('used',0)+count>reservation['max_bytes'] or self.bytes+count>4000000:return False
        reservation['used']=reservation.get('used',0)+count;self.bytes+=count;return True
    def settle_dispatch(self,reservation,*,response_bytes,outcome): return None

profile=load_profile(root/'bank_profile.json')
run_stdio(profile,authorization_provider=Host())
'''


class Task041HostBudgetPostStdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_host_authorized_synthetic_post_uses_real_mcp_stdio_and_shared_budget(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);domain='bank.example.test';seed=f'https://{domain}/services';endpoint=f'https://{domain}/api/catalog-read'
            seed_body=b'<html><main><h1>Available services</h1><a href="/api/catalog-read">Public catalog</a></main></html>'
            settings={'endpoint':endpoint,'body':'{"query":"catalog-status"}','seed_sha256':hashlib.sha256(seed_body).hexdigest()}
            (root/'host.json').write_text(json.dumps(settings),encoding='utf-8')
            (root/'bank_profile.json').write_text(json.dumps({'schema_version':1,'bank_id':'fixture_bank','bank_name':'Synthetic Fixture',
                'tool_prefix':'fx','official_domains':[domain],'base_url':f'https://{domain}/','source_routes':{'digital_systems':[seed]},
                'category_routes':{},'selectors':{},'runtime':{'state_dir':'state','evidence_dir':'evidence','cache_ttl_seconds':0,'max_response_bytes':2000000}}),encoding='utf-8')
            env={k:v for k,v in os.environ.items() if k not in {'PYTHONPATH','PYTHONHOME','SHAHAB_BANK_PROFILE'}}
            params=StdioServerParameters(command=sys.executable,args=['-I','-c',POST_HOST,str(root)],cwd=str(root),env=env)
            async with Client(params,read_timeout_seconds=30) as client:
                tools=(await client.list_tools()).tools
                self.assertEqual(len(tools),15)
                read_tool=next(t for t in tools if t.name=='fx_read_page')
                self.assertIn('reference_id',read_tool.input_schema['properties'])
                self.assertNotIn('payload',read_tool.input_schema['properties'])
                discovery=(await client.call_tool('fx_digital_systems',{})).structured_content
                ref=next(x for x in discovery['data']['external_references'] if x['url']==endpoint)
                result=(await client.call_tool('fx_read_page',{'reference_id':ref['reference_id']})).structured_content
                self.assertEqual(result['status'],'ok',result)
                self.assertEqual(result['data']['authorization']['method'],'POST')
                self.assertEqual(result['data']['authorization']['read_only_evidence_ref'],'fixture-contract:read-only-v1')
                self.assertEqual(result['data']['structured_data']['items'][0]['id'],'synthetic-1')
                denied=(await client.call_tool('fx_read_page',{'reference_id':ref['reference_id']})).structured_content
                self.assertEqual(denied['status'],'blocked')
            events=[json.loads(line) for line in (root/'observer.jsonl').read_text(encoding='utf-8').splitlines()]
            self.assertEqual([e['method'] for e in events],['GET','POST'])
            self.assertEqual(events[1]['body'],settings['body'])
            self.assertEqual(len(events),2)


if __name__=='__main__': unittest.main(verbosity=2)
