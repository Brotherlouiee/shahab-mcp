from __future__ import annotations
import asyncio,json,os,sys,tempfile,tomllib,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from shahab_mcp_core.contracts import TOOLS
from scripts.new_bank import generate, CORE_VERSION, ROOT, _approved_candidate, _verify_wheel
from scripts.run_20q_acceptance import validate_plan

class GeneratorTests(unittest.IsolatedAsyncioTestCase):
 async def test_generated_project_is_independent_and_runs_stdio(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'new-bank';generate('Example Bank','example_bank','bank.example.test',out)
   cfg=json.loads((out/'config'/'bank_profile.json').read_text(encoding='utf-8'))
   self.assertEqual(cfg['bank_id'],'example_bank');self.assertEqual(cfg['official_domains'],['bank.example.test']);self.assertFalse(cfg['source_routes']);self.assertFalse(cfg['selectors'])
   self.assertEqual(len(TOOLS),15)
   env=dict(os.environ);env['PYTHONPATH']=str(out/'src')
   params=StdioServerParameters(command=sys.executable,args=['-m','bank_project'],env=env,cwd=out)
   async with Client(params,read_timeout_seconds=15) as client:
    tools=(await client.list_tools()).tools
    self.assertEqual(len(tools),15);self.assertIn('exampleb_services',{t.name for t in tools})
    result=await client.call_tool('exampleb_services',{})
    self.assertEqual(result.structured_content['status'],'not_supported')
 def test_template_uses_current_core_version_and_preserves_bank_name(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'generated'; name='بانک «نمونه» "نام" {{DOMAIN}}';generate(name,'example_bank','bank.example.test',out)
   self.assertEqual(json.loads((out/'config'/'bank_profile.json').read_text(encoding='utf-8'))['bank_name'],name)
   project=tomllib.loads((out/'pyproject.toml').read_text(encoding='utf-8'))['project']
   self.assertEqual(project['dependencies'],[f'shahab-mcp-core=={CORE_VERSION}'])
   artifact=json.loads((out/'core_artifact.json').read_text(encoding='utf-8'))
   self.assertEqual(artifact['version'],'0.2.6')
   self.assertEqual(artifact['wheel_sha256'],'e3f3ac79834c4f6287fa591267307699746a01f0da422a80437428817978dc00')
   self.assertEqual(artifact['version'],CORE_VERSION)
   self.assertEqual(artifact['wheel_sha256'],_approved_candidate()['wheel_sha256'])
   self.assertEqual(artifact['mcp_sdk'],'2.3.0')
   self.assertEqual(artifact['repository_reference'],_approved_candidate()['wheel_path'])
   self.assertFalse((out/'src'/'shahab_mcp_core').exists())
   readme=(out/'README.md').read_text(encoding='utf-8')
   self.assertIn('0.2.6',readme);self.assertIn(name.strip(),readme)
   for token in ('{{CORE_VERSION}}','{{CORE_SHA256}}','{{CORE_SDK_VERSION}}','{{BANK_NAME_TEXT}}'):
    self.assertNotIn(token,readme)
 def test_generator_rejects_wrong_artifact_instead_of_downgrading(self):
  candidate=_approved_candidate()
  wrong=ROOT/'dist'/'shahab_mcp_core-0.2.4-py3-none-any.whl'
  with self.assertRaisesRegex(ValueError,'sha256_mismatch'):
   _verify_wheel(wrong,candidate)
 def test_generated_profile_and_plan_are_unconfigured_and_draft(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'generated';generate('Example Bank','example_bank','bank.example.test',out)
   candidate=_approved_candidate()
   profile=json.loads((out/'config'/'bank_profile.json').read_text(encoding='utf-8'))
   self.assertFalse(profile['source_routes']);self.assertFalse(profile['category_routes']);self.assertFalse(profile['selectors'])
   self.assertNotIn('authorization',profile)
   plan=json.loads((ROOT/'template'/'acceptance_20q_plan.json').read_text(encoding='utf-8'))
   self.assertEqual(plan['status'],'DRAFT');self.assertEqual(plan['approval_ref'],'')
   self.assertEqual(plan['mode'],'offline');self.assertEqual(plan['core_version'],CORE_VERSION)
   self.assertEqual(plan['core_wheel']['sha256'],candidate['wheel_sha256'])
   with self.assertRaises(ValueError):
    validate_plan(plan)
 def test_generator_refuses_core_directory(self):
  with self.assertRaises(ValueError):generate('Example','example_bank','bank.example.test',ROOT/'new-bank-must-not-exist')
 def test_generator_refuses_existing_nonempty_destination(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'existing';out.mkdir();(out/'user.txt').write_text('preserve')
   with self.assertRaises(FileExistsError):generate('Example','example_bank','bank.example.test',out)
   self.assertEqual((out/'user.txt').read_text(),'preserve')
if __name__=='__main__':unittest.main(verbosity=2)



