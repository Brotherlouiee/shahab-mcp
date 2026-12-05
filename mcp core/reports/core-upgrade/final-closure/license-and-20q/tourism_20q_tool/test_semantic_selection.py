import unittest
import json
from pathlib import Path
from semantic_selection import select, resolve_selector, SelectionError, AmbiguousSelection

class SemanticSelectionTests(unittest.TestCase):
 def test_first_irrelevant_second_relevant_selected(self):
  items=[{'bank_id':'tourism','category_keys':['loans'],'title':'وام مسکن','service_id':'a'}, {'bank_id':'tourism','category_keys':['loans'],'title':'وام ازدواج','service_id':'b'}]
  x,t=select(items,{'bank_id':'tourism','category_key':'loans','title_terms_any':['وام ازدواج'],'id_field':'service_id'})
  self.assertEqual(x['service_id'],'b'); self.assertEqual(t['selected_index'],1)
 def test_wrong_bank_rejected(self):
  with self.assertRaises(SelectionError): select([{'bank_id':'other','title':'وام ازدواج','service_id':'x'}],{'bank_id':'tourism','title_terms_any':['وام ازدواج'],'id_field':'service_id'})
 def test_wrong_category_rejected(self):
  with self.assertRaises(SelectionError): select([{'bank_id':'tourism','category_keys':['accounts'],'title':'وام ازدواج','service_id':'x'}],{'bank_id':'tourism','category_key':'loans','title_terms_any':['وام ازدواج'],'id_field':'service_id'})
 def test_equal_top_candidates_ambiguous(self):
  rows=[{'title':'وام ازدواج','service_id':'1'},{'title':'وام ازدواج','service_id':'2'}]
  with self.assertRaises(AmbiguousSelection): select(rows,{'title_terms_any':['وام ازدواج'],'id_field':'service_id'})
 def test_empty_collection(self):
  with self.assertRaises(SelectionError): select([],{'id_field':'id'})
 def test_missing_id(self):
  with self.assertRaises(SelectionError): select([{'title':'وام ازدواج'}],{'title_terms_any':['وام ازدواج'],'id_field':'service_id'})
 def test_bad_shape(self):
  with self.assertRaises(SelectionError): select({'items':[]},{'id_field':'id'})
 def test_unicode_normalization(self):
  x,_=select([{'title':'همراه‌بانک','id':'x'}],{'title_terms_any':['همراه بانک'],'id_field':'id'})
  self.assertEqual(x['id'],'x')
 def test_schema_specific_title_field(self):
  x,_=select([{'service_title':'تسهیلات ازدواج','service_id':'x'}],{'title_terms_any':['وام ازدواج','تسهیلات ازدواج'],'id_field':'service_id'})
  self.assertEqual(x['service_id'],'x')
 def test_dependency_missing(self):
  with self.assertRaises(SelectionError): resolve_selector({'source':'missing.data.items','id_field':'id'}, {})
 def test_selector_records_trace(self):
  val,trace=resolve_selector({'source':'c.data.items','id_field':'category_id','entity_type':'category','bank_id':'tourism','category_key':'accounts'}, {'c':{'data':{'items':[{'bank_id':'tourism','category_key':'accounts','category_id':'runtime-id'}]}}})
  self.assertEqual(val,'runtime-id'); self.assertEqual(trace['source_call'],'c')
 def test_not_found_does_not_infer_nonexistence(self):
  with self.assertRaises(SelectionError) as e: select([],{'title_terms_any':['وام ازدواج'],'id_field':'service_id'})
  self.assertEqual(str(e.exception),'no_semantic_match')
 def test_tie_not_broken_by_array_order(self):
  with self.assertRaises(AmbiguousSelection): select([{'title':'سپرده','id':'b'},{'title':'سپرده','id':'a'}],{'title_terms_any':['سپرده'],'id_field':'id'})
 def test_plan_has_20_questions_15_tools_and_no_first_item_refs(self):
  plan=json.loads((Path(__file__).parents[1]/'TOURISM_20Q_PLAN.json').read_text(encoding='utf-8'))
  self.assertEqual([q['id'] for q in plan['questions']],list(range(1,21)))
  self.assertEqual(plan['total_max_score'],200)
  self.assertEqual({c['tool'] for c in plan['calls']},{'sitemap','categories','list_pages','read_page','services','service_details','search','documents','read_document','digital_systems','contact','branches','news','rss','faq'})
  self.assertNotIn('items[0]',json.dumps(plan,ensure_ascii=False))
  self.assertEqual(plan['core_version'],'0.2.5.dev6')
  self.assertEqual(plan['core_wheel']['sha256'],'22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3')
 def test_every_call_argument_matches_installed_wheel_contract(self):
  from shahab_mcp_core.contracts import TOOL_BY_NAME
  plan=json.loads((Path(__file__).parents[1]/'TOURISM_20Q_PLAN.json').read_text(encoding='utf-8'))
  for call in plan['calls']:
   schema=TOOL_BY_NAME[call['tool']].json_schema()
   for key,value in call.get('arguments',{}).items():
    self.assertIn(key,schema['properties'],(call['key'],key))
    if isinstance(value,dict) and '$select' in value:
     selector=value['$select']; self.assertEqual(selector['entity_type'] in {'category','service','search_result','document','page','feed','news_item','digital_system','item'},True)
     self.assertTrue(selector['source'].endswith('.data.items'))
     self.assertTrue(selector['id_field'])
   required=set(schema.get('required',[]))
   self.assertTrue(required.issubset(set(call.get('arguments',{}))),(call['key'],required))
 def test_plan_dependencies_point_to_declared_calls_and_are_acyclic(self):
  plan=json.loads((Path(__file__).parents[1]/'TOURISM_20Q_PLAN.json').read_text(encoding='utf-8'))
  keys={c['key'] for c in plan['calls']}; prior=set()
  def refs(x):
   if isinstance(x,dict):
    if '$select' in x: yield x['$select']['source'].split('.',1)[0]
    elif '$ref' in x: yield x['$ref'].split('.',1)[0]
    else:
     for y in x.values(): yield from refs(y)
   elif isinstance(x,list):
    for y in x: yield from refs(y)
  for c in plan['calls']:
   deps=set(refs(c.get('arguments',{})))
   self.assertTrue(deps.issubset(keys),(c['key'],deps-keys))
   self.assertTrue(deps.issubset(prior),(c['key'],deps-prior))
   prior.add(c['key'])
 def test_live_gate_rejects_unapproved_plan_and_hash_drift(self):
  from run_tourism_20q import approval_error, WHEEL_SHA
  plan={'status':'READY_FOR_OWNER_APPROVAL'}
  approval={'approved':True,'approval_ref':'owner-record','approved_by':'owner','approved_plan_sha256':'a'*64}
  profile={'bank_id':'tourism','tool_prefix':'tb'}
  plan['status']='DRAFT_FOR_OWNER_APPROVAL'
  self.assertEqual(approval_error(plan,approval,'a'*64,WHEEL_SHA,'shahab_mcp_core-0.2.5.dev6-py3-none-any.whl',profile),'plan status is not pending owner approval')
  plan['status']='READY_FOR_OWNER_APPROVAL'; approval['approved']=False
  self.assertEqual(approval_error(plan,approval,'a'*64,WHEEL_SHA,'shahab_mcp_core-0.2.5.dev6-py3-none-any.whl',profile),'approval record is incomplete')
  approval['approved']=True
  approval['approved_plan_sha256']='b'*64
  self.assertEqual(approval_error(plan,approval,'a'*64,WHEEL_SHA,'shahab_mcp_core-0.2.5.dev6-py3-none-any.whl',profile),'approved plan SHA mismatch')
 def test_live_gate_rejects_wrong_wheel_or_profile(self):
  from run_tourism_20q import approval_error, WHEEL_SHA
  plan={'status':'READY_FOR_OWNER_APPROVAL','approval_ref':None}
  approval={'approved':True,'approval_ref':'owner-record','approved_by':'owner','approved_plan_sha256':'a'*64}
  profile={'bank_id':'tourism','tool_prefix':'tb'}
  self.assertEqual(approval_error(plan,approval,'a'*64,'0'*64,'shahab_mcp_core-0.2.5.dev6-py3-none-any.whl',profile),'candidate Wheel SHA mismatch')
  self.assertEqual(approval_error(plan,approval,'a'*64,WHEEL_SHA,'shahab_mcp_core-0.2.5.dev6-py3-none-any.whl',{'bank_id':'other','tool_prefix':'tb'}),'Tourism Profile identity/prefix mismatch')

if __name__=='__main__': unittest.main(verbosity=2)
