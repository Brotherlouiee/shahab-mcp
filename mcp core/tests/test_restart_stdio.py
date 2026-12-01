from __future__ import annotations
import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters

class RestartStdioTests(unittest.IsolatedAsyncioTestCase):
 async def test_configured_categories_keep_stable_ids_without_discovery(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/'config').mkdir()
   profile={'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{},'category_routes':{'services':['https://bank.example.test/services']},'selectors':{},'runtime':{'state_dir':'state','evidence_dir':'evidence'}};cfg=root/'config'/'bank_profile.json';cfg.write_text(json.dumps(profile),encoding='utf-8')
   params=lambda:StdioServerParameters(command=sys.executable,args=['-m','shahab_mcp_core','--profile',str(cfg)],cwd=root)
   async with Client(params(),read_timeout_seconds=15) as first:
    result=(await first.call_tool('sample_sitemap',{})).structured_content
    self.assertEqual(result['status'],'partial');category=next(x for x in result['data']['items'] if x.get('category_type')=='configured_route');first_id=category['category_id']
   async with Client(params(),read_timeout_seconds=15) as second:
    again=(await second.call_tool('sample_sitemap',{})).structured_content;category2=next(x for x in again['data']['items'] if x.get('category_type')=='configured_route');self.assertEqual(category2['category_id'],first_id)
    pages=(await second.call_tool('sample_list_pages',{'category_id':first_id,'limit':50})).structured_content;self.assertFalse(pages['data']['items'])
if __name__=='__main__':unittest.main(verbosity=2)
