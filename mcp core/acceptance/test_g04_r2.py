"""Independent tests for G04-R2 assessment, provenance, plan and replay safety."""
from __future__ import annotations
import hashlib,json,sys,tempfile,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent; G04=ROOT/'g04'; sys.path.insert(0,str(G04));sys.path.insert(0,str(ROOT))
from g04_evaluator import evaluate_questions,normalize_fa,_witnesses
from g04_diagnostics import diagnose
from g04_replay import load_archive,run_replay,ReplayError
from g04_runner import read_json

class G04R2Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.plan=read_json(G04/'tourism_20q_plan.json');cls.questions=read_json(G04/'questions.json')
 def test_v3_plan_exact_counts_order_and_bidirectional_mapping(self):
  p=self.plan; calls=p['calls']; by={x['call_id']:x for x in calls}
  self.assertEqual(p['schema_version'],3);self.assertEqual(len(calls),44)
  self.assertEqual(sum(x['call_kind']!='conditional' for x in calls),42)
  self.assertEqual(sum(x['call_kind']=='conditional' for x in calls),2)
  self.assertEqual(sum(x['group']=='retrieval' for x in calls),14)
  self.assertEqual(len(set(x['tool'] for x in calls)),15);self.assertEqual(p['budgets']['max_calls'],49)
  for q,ids in p['question_to_call_ids'].items():
   self.assertEqual(len(ids),len(set(ids)))
   for cid in ids:self.assertIn(q,by[cid]['question_ids'])
  for c in calls:
   for q in c['question_ids']:self.assertIn(c['call_id'],p['question_to_call_ids'][q])
  positions={x['call_id']:i for i,x in enumerate(calls)}
  self.assertLess(positions['read_home_seed'],positions['list_site_pages'])
  self.assertLess(positions['services_catalog'],positions['list_services_category_pages'])
  queries={c['arguments']['live'].get('query') for c in calls if c['call_id'].startswith('search_recent_')}
  self.assertEqual(queries,{'تسهیلات','حساب','خدمات دیجیتال'})
  self.assertEqual([x for x in p['question_to_call_ids']['Q10'] if x.startswith('detail_')],['detail_marriage_loan','detail_working_capital','detail_home_repair'])
  self.assertNotIn('detail_fx_accounts',p['question_to_call_ids']['Q09'])
 def test_persian_normalization_preserves_semantics(self):
  self.assertEqual(normalize_fa('ي ك ۱۲۳  سپرده‌گذاری'),normalize_fa('ی ک 123 سپرده گذاری'))
  self.assertIn('%',normalize_fa('۴٪'))
  self.assertIn('بدون سود',normalize_fa('بدون سود'))
 def test_witness_pointer_and_multi_source_binding(self):
  call={'call_id':'run:search','plan_call_id':'search_guarantee','response_sha256':'r'*64,'structured':{'sources':[{'url':'https://a.invalid','sha256':'a'},{'url':'https://b.invalid','sha256':'b'}],'data':{'items':[{'title':'سند','snippet':'شرط ضامن','source_url':'https://b.invalid/doc','source_sha256':'b'}]}}}
  ws=_witnesses(call)
  item=next(w for w in ws if w['raw_value']=='شرط ضامن')
  self.assertEqual(item['json_pointer'],'/structured/data/items/0/snippet')
  self.assertEqual(item['source_binding'],'ITEM_EXPLICIT');self.assertEqual(item['source_url'],'https://b.invalid/doc')
  call['structured']['data']={'text':'یک مقدار'}
  self.assertEqual(_witnesses(call)[0]['source_binding'],'UNRESOLVED')
 def test_null_metadata_and_empty_response_do_not_become_positive_evidence(self):
  calls=[{'plan_call_id':'detail_working_capital','call_id':'r:detail_working_capital','status':'RESPONSE_RECEIVED','business_status':'ok','response_sha256':'a'*64,'structured':{'status':'ok','data':{'rate':None,'rate_terms':'ارجاع به مصوبه بانک مرکزی','field_status':{'rate':'observed'},'coverage':{'complete':False},'title':'فهرست خدمات'}}}]
  q=evaluate_questions(self.plan,self.questions,calls,'live','2026-12-06T00:00:00+00:00')
  q7=next(x for x in q if x['id']=='Q07'); needs={x['id']:x for x in q7['needs']}
  self.assertEqual(needs['working_capital_rate']['status'],'OBSERVED_REFERENCE_ONLY')
  # The reference does not satisfy a numeric amount/interest rate need.
  self.assertIsNone(q7['answer']);self.assertIsNone(q7['score'])
  self.assertEqual(q[0]['status'],'PARTIAL_EVIDENCE')
 def test_need_scope_and_specific_values_prevent_false_positive_evidence(self):
  calls=[
   {'plan_call_id':'services_catalog','call_id':'r:catalog','status':'RESPONSE_RECEIVED','business_status':'ok','response_sha256':'a'*64,'structured':{'status':'ok','data':{'services':[{'title':'تسهیلات ارزی مبلغ ۱۲ میلیارد ریال نرخ ۴ درصد مدت ۳۶ ماه'}]}}},
   {'plan_call_id':'detail_fx_loan','call_id':'r:fx','status':'RESPONSE_RECEIVED','business_status':'partial','response_sha256':'b'*64,'structured':{'status':'partial','data':{'title':'تسهیلات ارزی','service_type':'loan','published_intro':['وام ارزی غیرریالی برای مصارف خاص و اشخاص دارای مجوز است.'],'amount_statements':None,'rate_statements':None,'repayment_statements':None,'field_status':{'maximum_amount':'not_observed','rate':'not_observed','repayment_period':'not_observed'}}}},
   {'plan_call_id':'detail_savings','call_id':'r:savings','status':'RESPONSE_RECEIVED','business_status':'partial','response_sha256':'c'*64,'structured':{'status':'partial','data':{'title':'افتتاح حساب پس‌انداز','introduction':'شرایط افتتاح حساب و مدارک لازم در صفحه آمده است.'}}},
   {'plan_call_id':'digital_catalog','call_id':'r:digital','status':'RESPONSE_RECEIVED','business_status':'ok','response_sha256':'d'*64,'structured':{'status':'ok','data':{'systems':[{'name':'همراه بانک؛ فعال‌سازی، انتقال و پرداخت'}]}}},
   {'plan_call_id':'detail_home_repair','call_id':'r:repair','status':'RESPONSE_RECEIVED','business_status':'partial','response_sha256':'e'*64,'structured':{'status':'partial','data':{'title':'تسهیلات تعمیر مسکن','description':'تسهیلات با وثیقه و مدارک لازم؛ سقف ۴۰ میلیارد ریال تهران و بازپرداخت ۳۶ ماهه.'}}},
  ]
  qs=evaluate_questions(self.plan,self.questions,calls,'live','2026-12-06T00:00:00+00:00'); by={q['id']:q for q in qs}
  n9={n['id']:n for n in by['Q09']['needs']}
  for key in ('fx_loan_amount','fx_loan_rate','fx_loan_term'):self.assertEqual(n9[key]['status'],'NOT_OBSERVED')
  n20={n['id']:n for n in by['Q20']['needs']}
  for key in ('account_opening_stage','digital_activation_stage','repair_loan_stage','stage_dependencies'):self.assertEqual(n20[key]['status'],'NOT_OBSERVED')
  # Catalog text must not satisfy question 9's scoped loan amount/rate/term.
  self.assertIsNone(by['Q09']['answer']);self.assertIsNone(by['Q20']['score'])
 def test_r1_capture_failure_modes_use_context_not_bare_keywords(self):
  calls=[
   {'plan_call_id':'detail_savings','call_id':'r:s','status':'RESPONSE_RECEIVED','business_status':'partial','response_sha256':'f'*64,'structured':{'status':'partial','data':{'benefit_statements':['حداقل موجودی برای شرکت در قرعه‌کشی 2 میلیون ریال است و باید 90 روز متوالی حفظ شود.'],'eligibility':['دارنده سپرده حق برداشت از حساب فرزند را دارد.']}}},
   {'plan_call_id':'detail_home_repair','call_id':'r:h','status':'RESPONSE_RECEIVED','business_status':'partial','response_sha256':'g'*64,'structured':{'status':'partial','data':{'maximum_amount':None,'amount_statements':['مبلغ برای هر مترمربع 140 میلیون ریال است؛ تهران تا سقف 40 میلیارد ریال و شهرستان تا سقف 20 میلیارد ریال.'],'conditions':['سن متقاضی باید 18 سال باشد.']}}},
  ]
  qs=evaluate_questions(self.plan,self.questions,calls,'live','2026-12-06T00:00:00+00:00'); by={q['id']:q for q in qs}
  n4={n['id']:n for n in by['Q04']['needs']};self.assertEqual(n4['deposit_period']['status'],'PARTIAL');self.assertEqual(n4['withdrawal']['status'],'NOT_OBSERVED')
  n8={n['id']:n for n in by['Q08']['needs']};self.assertEqual(n8['tehran_cap']['status'],'OBSERVED_TEXT');self.assertEqual(n8['county_cap']['status'],'OBSERVED_TEXT');self.assertEqual(n8['repair_repayment']['status'],'NOT_OBSERVED');self.assertEqual(n8['structured_amount_field']['status'],'PARTIAL')
  q17_call={'plan_call_id':'search_guarantee','call_id':'r:g','status':'RESPONSE_RECEIVED','business_status':'ok','response_sha256':'h'*64,'structured':{'status':'ok','data':{'items':[{'title':'قرارداد صدور ضمانت‌نامه.pdf','snippet':'قرارداد صدور ضمانت‌نامه.pdf','url':'https://example.invalid/guarantee.pdf'}],'whole_site_search':False,'search_scope':'registered_and_previously_read_content'}}}
  q17=evaluate_questions(self.plan,self.questions,[q17_call],'live','2026-12-06T00:00:00+00:00'); n17={n['id']:n for n in next(q for q in q17 if q['id']=='Q17')['needs']}
  self.assertEqual(n17['guarantee']['status'],'OBSERVED_REFERENCE_ONLY')
 def test_conflicting_account_amounts_are_preserved_and_not_cross_assigned(self):
  c={'plan_call_id':'detail_current_deposit','call_id':'r:current','status':'RESPONSE_RECEIVED','business_status':'partial','response_sha256':'i'*64,'structured':{'status':'partial','data':{'sections':['برای اشخاص حقیقی افتتاح حساب با حداقل مبلغ 1 میلیون ریال انجام می‌شود.','برای اشخاص حقوقی شرایط افتتاح حساب حداقل مبلغ 5 میلیون ریال است.']}}}
  qs=evaluate_questions(self.plan,self.questions,[c],'live','2026-12-06T00:00:00+00:00');q=next(x for x in qs if x['id']=='Q02');n=next(x for x in q['needs'] if x['id']=='opening_conditions')
  self.assertEqual(n['status'],'CONFLICTING');self.assertEqual(len({e['raw_value'] for e in n['evidence']}),2)
  self.assertTrue(all(e['plan_call_id']=='detail_current_deposit' for e in n['evidence']))
 def test_qard_rate_negation_is_not_a_numeric_rate_or_opening_amount(self):
  c={'plan_call_id':'detail_savings','call_id':'r:qard','status':'RESPONSE_RECEIVED','business_status':'partial','response_sha256':'j'*64,'structured':{'status':'partial','data':{'title':'قرض‌الحسنه','interest_rate_statements':['این حساب بدون سود است.'],'benefit_statements':['جایزه 2 میلیون ریالی دارد.']}}}
  qs=evaluate_questions(self.plan,self.questions,[c],'live','2026-12-06T00:00:00+00:00');q=next(x for x in qs if x['id']=='Q04');n=next(x for x in q['needs'] if x['id']=='rate_or_reference')
  self.assertEqual(n['status'],'NOT_APPLICABLE');self.assertIsNone(q['answer']);self.assertIsNone(q['score'])
 def test_conditional_page_call_requires_same_run_token_and_is_single_page(self):
  from g04_workflow import WorkflowEngine
  class Adapter:
   def __init__(self,token):self.token=token;self.sent=[]
   async def call_tool(self,name,args):
    self.sent.append((name,args))
    if name=='first':return {'transport_status':'RESPONSE_RECEIVED','structured':{'status':'ok','data':{'next_page_token':self.token}},'raw':{'data':{'next_page_token':self.token}}}
    return {'transport_status':'RESPONSE_RECEIVED','structured':{'status':'ok','data':{'items':[1],'next_page_token':'must-not-follow'}},'raw':{'items':[1]}}
  import asyncio
  async def run(token):
   plan={'calls':[{'call_id':'first','tool':'first','group':'news','question_ids':['Q18'],'arguments':{'live':{}}},{'call_id':'second','tool':'news','group':'news','question_ids':['Q18'],'call_kind':'conditional','arguments':{'live':{'page_token':{'$value':{'from_call_id':'first','path':'data.next_page_token'}}}}}]}
   a=Adapter(token);r=await WorkflowEngine(max_calls=2,max_per_group=2,deadline_seconds=5).run(plan,a,'live');return a,r
  no_token,r0=asyncio.run(run(None));self.assertEqual([x[0] for x in no_token.sent],['first']);self.assertEqual(r0['results'][1]['status'],'NOT_RUN')
  yes_token,r1=asyncio.run(run('page-1'));self.assertEqual([x[0] for x in yes_token.sent],['first','news']);self.assertEqual(yes_token.sent[1][1]['page_token'],'page-1')
  self.assertEqual(len(r1['results']),2)
 def test_diagnostics_do_not_overattribute_unknown_transport_or_policy(self):
  calls=[{'call_id':'r:timeout','plan_call_id':'timeout','tool':'search','status':'TIMEOUT','call_kind':'required','question_ids':['Q18'],'response_sha256':None},{'call_id':'r:unsupported','plan_call_id':'unsupported','tool':'branch','status':'RESPONSE_RECEIVED','business_status':'not_supported','call_kind':'required','question_ids':['Q15'],'response_sha256':'k'*64,'raw_response':{'message':'unsupported'}}]
  qs=evaluate_questions(self.plan,self.questions,calls,'live','2026-12-06T00:00:00+00:00');d=diagnose(self.plan,self.questions,calls,qs,run_id='attribution-negative',run_kind='OFFLINE_FIXTURE')
  timeout=next(f for f in d['findings'] if 'r:timeout' in f['call_ids']);self.assertEqual(timeout['primary_component'],'G04');self.assertTrue(any(x['component']=='ENVIRONMENT' and x['certainty']=='UNKNOWN' for x in timeout['attributions']))
  unsupported=next(f for f in d['findings'] if 'r:unsupported' in f['call_ids']);self.assertEqual(unsupported['primary_component'],'UNKNOWN');self.assertFalse(any(x['component']=='POLICY' and x['certainty']=='CONFIRMED' for x in unsupported['attributions']))
 def test_diagnostics_schema_rejects_missing_finding_evidence_and_oversize_stays_redacted(self):
  from g04_diagnostics import validate_diagnosis
  calls=[{'call_id':'r:large','plan_call_id':'large','tool':'read','status':'RESPONSE_OVERSIZE','call_kind':'required','question_ids':['Q16'],'response_sha256':'l'*64,'response_bytes':1048577,'structured':None,'raw_response':None,'error':'payload omitted'}]
  qs=evaluate_questions(self.plan,self.questions,calls,'live','2026-12-06T00:00:00+00:00');d=diagnose(self.plan,self.questions,calls,qs,run_id='oversize-r2',run_kind='OFFLINE_FIXTURE')
  validate_diagnosis(d);payload=json.dumps(d,ensure_ascii=False)
  self.assertNotIn('x'*200,payload);self.assertEqual(d['record_assessments'][0]['status'],'ISSUE_DETECTED')
  broken=json.loads(json.dumps(d));broken['findings'][0]['observed_effect']=None
  with self.assertRaises(ValueError):validate_diagnosis(broken)
 def test_diagnostics_schema_and_unknown_attribution(self):
  from jsonschema import Draft202012Validator
  schema=read_json(G04/'g04_diagnostics.schema.json')
  calls=[{'call_id':'r:news_page_2','plan_call_id':'news_page_2','tool':'news','status':'NOT_RUN','call_kind':'conditional','question_ids':['Q18'],'response_sha256':None}]
  qs=evaluate_questions(self.plan,self.questions,calls,'live','2026-12-06T00:00:00+00:00')
  d=diagnose(self.plan,self.questions,calls,qs,run_id='synthetic-r2',run_kind='OFFLINE_FIXTURE')
  Draft202012Validator(schema).validate(d)
  self.assertEqual(d['record_assessments'][0]['status'],'CONDITIONAL_SKIP_EXPECTED')
  self.assertEqual(d['counts']['records_assessed'],1)
 def test_replay_package_and_malicious_member_rejected(self):
  source=G04/'artifacts'/'offline-fixture-evidence.zip'
  if not source.exists(): self.skipTest('baseline synthetic evidence package unavailable')
  plan,questions,result,calls,archive_sha,manifest=load_archive(source)
  self.assertEqual(len(calls),42)
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/'replay';summary=run_replay(source,out)
   self.assertEqual(summary['records'],42);self.assertEqual(summary['questions'],20)
   assessment=json.loads((out/'assessment.json').read_text(encoding='utf-8'))
   diagnosis=json.loads((out/'diagnosis.json').read_text(encoding='utf-8'))
   self.assertEqual(assessment['semantic_acceptance'],'GOLD_PENDING');self.assertIsNone(assessment['semantic_scores'])
   self.assertEqual(len(assessment['questions']),20);self.assertEqual(diagnosis['counts']['records_assessed'],42)
   self.assertTrue(all(q['answer'] is None and q['score'] is None and q['needs'] for q in assessment['questions']))
   self.assertEqual((out/'result.json').exists(),True)
   with zipfile.ZipFile(out/'evidence.zip') as z:self.assertIsNone(z.testzip())
   second=Path(td)/'replay2';run_replay(source,second)
   self.assertEqual((out/'evidence.zip').read_bytes(),(second/'evidence.zip').read_bytes())
   bad=Path(td)/'bad.zip'
   with zipfile.ZipFile(source) as a,zipfile.ZipFile(bad,'w') as b:
    for n in a.namelist():b.writestr(n,a.read(n))
    b.writestr('../escape','x')
   with self.assertRaises(ReplayError):load_archive(bad)
   extra=Path(td)/'extra.zip'
   with zipfile.ZipFile(source) as a,zipfile.ZipFile(extra,'w') as b:
    for n in a.namelist():b.writestr(n,a.read(n))
    b.writestr('unexpected.json','{}')
   with self.assertRaisesRegex(ReplayError,'archive_members_invalid'):load_archive(extra)
   corrupt=Path(td)/'corrupt.zip'
   with zipfile.ZipFile(source) as a,zipfile.ZipFile(corrupt,'w') as b:
    for n in a.namelist():b.writestr(n,'tampered' if n=='report.md' else a.read(n))
   with self.assertRaisesRegex(ReplayError,'manifest_sha256_mismatch'):load_archive(corrupt)

if __name__=='__main__':unittest.main()
