from __future__ import annotations
import importlib.util, json, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("profile_runner",ROOT/"tests"/"run_profile_acceptance.py")
runner=importlib.util.module_from_spec(spec); spec.loader.exec_module(runner)

class ProfileRunnerTests(unittest.TestCase):
 def test_loads_independent_synthetic_profile_without_bank_constants(self):
  profile={"bank_name":"Synthetic North","official_domains":["public.example.test"],"tool_prefix":"sn","mcp_command":"python","mcp_args":[],"project_root":".","state_dir":"./state","families":["catalog"]}
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"profile.json";p.write_text(json.dumps(profile),encoding="utf-8")
   self.assertEqual(runner.load_profile(p)["official_domains"],["public.example.test"])
 def test_source_has_no_saman_domain_or_environment_constants(self):
  source=(ROOT/"tests"/"run_profile_acceptance.py").read_text(encoding="utf-8")
  self.assertNotIn("sb24.com",source)
  self.assertNotIn("SAMAN_MCP_",source)
 def test_dynamic_output_path_reference(self):
  data={"catalog":{"data":{"services":[{"service_id":"generated-id"}]}}}
  self.assertEqual(runner.resolve_json_path(None,"catalog.data.services[0].service_id",data),"generated-id")

 def test_profile_content_assertions_cover_join_filter_and_independent_search(self):
  outputs={"catalog":{"data":{"documents":[{"document_id":"doc-7"}]}},"read":{"data":{"document_id":"doc-7","content":"official text"}}}
  branches={"data":{"branches":[{"branch_code":"A1","city":"North"},{"branch_code":"A2","city":"North"}]}}
  checks=runner.evaluate_content_assertions(branches,[{"path":"data.branches","op":"all_match","expected":{"city":"North"}},{"path":"data.branches","op":"contains_object","expected":{"branch_code":"A2","city":"North"}}],outputs)
  self.assertTrue(all(item["passed"] for item in checks))
  joined=runner.evaluate_content_assertions(outputs["read"],[{"path":"data.document_id","op":"equals_output","expected_from":"catalog.data.documents[0].document_id"},{"path":"data.content","op":"contains","expected":"official"}],outputs)
  self.assertTrue(all(item["passed"] for item in joined))
  digital=runner.evaluate_content_assertions({"data":{"systems":[{"official_name":"North Mobile"}]}},[{"path":"data.systems","op":"contains_object","expected":{"official_name":{"op":"contains","value":"Mobile"}}}],outputs)
  self.assertTrue(digital[0]["passed"])

 def test_profile_content_assertion_rejects_wrong_real_content(self):
  checks=runner.evaluate_content_assertions({"data":{"branches":[{"branch_code":"A1","city":"South"}]}},[{"path":"data.branches","op":"all_match","expected":{"city":"North"}},{"path":"data.branches","op":"contains_object","expected":{"branch_code":"A2"}}],{})
  self.assertEqual([item["passed"] for item in checks],[False,False])

if __name__=="__main__":unittest.main(verbosity=2)
