from __future__ import annotations
import asyncio,json,sys,tempfile,unittest
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from shahab_mcp_core.contracts import GENERIC_TOOLS, TOOLS
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.server import build_server

class StdioTests(unittest.IsolatedAsyncioTestCase):
 async def test_actual_sdk_registration_and_stdio_roundtrip(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cfg=root/'config'/'bank_profile.json';cfg.parent.mkdir()
   cfg.write_text(json.dumps({'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample Bank','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{},'category_routes':{},'selectors':{},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
   profile=load_profile(cfg);server=build_server(profile)
   self.assertEqual(len(TOOLS),15)
   params=StdioServerParameters(command=sys.executable,args=['-m','shahab_mcp_core','--profile',str(cfg)])
   async with Client(params,read_timeout_seconds=15) as client:
    tools=(await client.list_tools()).tools
    self.assertEqual(len(tools),15)
    names={x.name for x in tools};self.assertIn('sample_sitemap',names);self.assertIn('sample_read_document',names)
    schemas={x.name:x.input_schema for x in tools};self.assertEqual(schemas['sample_sitemap']['properties']['limit']['minimum'],1);self.assertNotIn('maximum',schemas['sample_sitemap']['properties']['limit']);self.assertNotIn('maximum',schemas['sample_services']['properties']['limit'])
    self.assertTrue(all(x.annotations.read_only_hint and x.annotations.destructive_hint is False for x in tools))
    result=await client.call_tool('sample_services',{})
    self.assertFalse(getattr(result,'isError',False))
    structured=getattr(result,'structuredContent',None) or getattr(result,'structured_content',None)
    self.assertTrue(structured)
    self.assertEqual(structured.get('status'),'not_supported')
    large=await client.call_tool('sample_sitemap',{'limit':201})
    self.assertFalse(large.is_error)
    invalid=await client.call_tool('sample_sitemap',{'limit':0})
    self.assertTrue(invalid.is_error)
 async def test_neutral_contract_is_injected_without_changing_bank_contract(self):
  from shahab_mcp_core.adapter import GenericBankAdapter
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cfg=root/'profile.json'
   cfg.write_text(json.dumps({'schema_version':1,'bank_id':'sample_bank','bank_name':'Sample Bank','tool_prefix':'sample','official_domains':['bank.example.test'],'base_url':'https://bank.example.test/','source_routes':{},'category_routes':{},'selectors':{},'runtime':{'state_dir':'state','evidence_dir':'evidence'}}),encoding='utf-8')
   profile=load_profile(cfg)
   adapter=GenericBankAdapter(profile,tool_specs=GENERIC_TOOLS)
   server=build_server(profile,adapter)
   tools=await server.list_tools()
   self.assertEqual({tool.name for tool in tools},{'sample_list_pages','sample_read_page','sample_search'})
   self.assertEqual(len(TOOLS),15)
   self.assertEqual(len(GENERIC_TOOLS),3)
   self.assertEqual(adapter.call('search',{'query':'branch'}).status,'not_found')
   self.assertIn('unknown_tool',adapter.call('digital_systems',{}).warnings)

if __name__=='__main__':unittest.main(verbosity=2)







