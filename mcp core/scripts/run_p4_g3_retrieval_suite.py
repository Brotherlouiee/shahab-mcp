#!/usr/bin/env python3
"""Run frozen 46-question retrieval suite and negative controls for P4-G3."""
from __future__ import annotations
import collections, hashlib, importlib.util, json, os, pathlib, shutil, tempfile, time
ROOT=pathlib.Path(__file__).resolve().parents[1]; AUDIT=ROOT/'reports/TASK-4.1-P4-REMAINING-STATUS/graph-audit'; DOCS=ROOT/'docs'
HELPER=ROOT/'scripts/graph_retrieval_helper.py'; GRAPH=DOCS/'Graphify_MCP_Documents_Graph.json'; MANIFEST=DOCS/'Graphify_MCP_Documents_Graph.manifest.json'; GRAPHIFY=pathlib.Path(os.environ.get('SHAHAB_GRAPHIFY_EXECUTABLE','graphify'))
spec=importlib.util.spec_from_file_location('retrieval_helper',HELPER); helper=importlib.util.module_from_spec(spec); import sys;sys.modules[spec.name]=helper;spec.loader.exec_module(helper)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 suite=json.loads((AUDIT/'final-helper-retrieval-suite.json').read_text()); frozen=json.loads(json.dumps(suite['results']))
 # Current oracle is separate; preserve the frozen HIST-S09 expectation and require all current source passages.
 oracle=[]
 for row in frozen:
  item={'id':row['id'],'kind':row['kind'],'question':row['question'],'expected_source_anchors':row.get('expected_source_anchors',[]),'essential_node_ids':row.get('essential_node_ids',[])}
  if item['id']=='HIST-S09-failure-vs-absence':
   item['frozen_historical_expected_anchors']=item['expected_source_anchors'][:]
   item['expected_source_anchors']=[['SHAHAB_MCP_ENGINEERING_LESSONS.md',89],['SHAHAB_MCP_ENGINEERING_LESSONS.md',107],['BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md',129]]
   item['adjudication']='Current-only oracle update. Frozen line 87 and historical result remain unchanged; owner decision required to adopt 89.'
  oracle.append(item)
 oracle_path=AUDIT/'retrieval-oracle-current.json';oracle_path.write_text(json.dumps({'schema_version':1,'based_on':'two approved source documents','frozen_suite_modified':False,'case_count':len(oracle),'cases':oracle,'owner_decisions':{'HIST-S09-failure-vs-absence':'PENDING: approve 87→89 current locator reconciliation'}},ensure_ascii=False,indent=2)+'\n')
 context=helper.load_context(GRAPH,DOCS,graphify_executable=GRAPHIFY)
 source_by_name={n:(DOCS/n).read_text(encoding='utf-8').splitlines() for n in helper.DOC_NAMES}
 results=[]; totals=collections.Counter(); fallback=0; calls=[]; elapsed=[]; total_out_bytes=0; token_states=collections.Counter(); direct_fallback_lines=0
 start=time.monotonic()
 for case in oracle:
  t=time.monotonic(); out=helper.retrieve(case['question'],context,budget=1800,depth=1); elapsed.append((time.monotonic()-t)*1000)
  found={(x['source_file'],int(x['line'])) for x in out.get('source_evidence',[]) if isinstance(x.get('line'),int)}
  expected={(f,int(l)) for f,l in case['expected_source_anchors']}; hit=expected&found
  line_checks=all(1<=x['line']<=len(source_by_name[x['source_file']]) and x['text']==source_by_name[x['source_file']][x['line']-1] for x in out.get('source_evidence',[]) if x.get('source_file') in source_by_name and isinstance(x.get('line'),int))
  pc=int(out.get('graphify_execution',{}).get('calls',out.get('graphify_calls',0)));calls.append(pc)
  fallback+=bool(out.get('telemetry',{}).get('direct_source_fallback_used'));direct_fallback_lines+=out.get('telemetry',{}).get('direct_source_fallback_scanned_lines',0)
  total_out_bytes+=out.get('telemetry',{}).get('output_bytes_utf8',0);token_states[out.get('token_budget',{}).get('status','UNKNOWN')]+=1
  essentials=set(case.get('essential_node_ids',[])); retrieved_ids={x.get('id') for x in out.get('nodes',[])}
  row={'id':case['id'],'kind':case['kind'],'question':case['question'],'expected_source_anchors':[list(x) for x in expected],'matched_source_anchors':[list(x) for x in sorted(hit)],'anchor_recall':len(hit)/len(expected) if expected else None,'retrieved_evidence_lines':len(out.get('source_evidence',[])),'source_line_integrity':line_checks,'expected_essential_nodes':len(essentials),'matched_essential_nodes':len(essentials&retrieved_ids),'essential_coverage':len(essentials&retrieved_ids)/len(essentials) if essentials else None,'graphify_calls':pc,'elapsed_ms':round(elapsed[-1],3),'fallback_used':bool(out.get('telemetry',{}).get('direct_source_fallback_used')),'direct_fallback_scanned_lines':out.get('telemetry',{}).get('direct_source_fallback_scanned_lines',0),'parallel_relation_groups_returned':out.get('parallel_relation_groups_returned',0),'result_status':out.get('status'),'token_budget':out.get('token_budget'),'output_bytes_utf8':out.get('telemetry',{}).get('output_bytes_utf8'),'result':out}
  results.append(row);totals['expected_anchors']+=len(expected);totals['matched_anchors']+=len(hit);totals['full_anchor_cases']+=bool(expected and expected<=found);totals['source_integrity_failures']+=not line_checks;totals['over_two_cli_calls']+=pc>2
 # Direct-source comparator: one in-memory pass over both approved documents per question, independent of graph.
 source_line_corpus=[set(helper.terms(line)) for lines in source_by_name.values() for line in lines]
 source_df=collections.Counter(term for doc in source_line_corpus for term in doc)
 source_idf={term:__import__('math').log((len(source_line_corpus)+1)/(count+1))+1.0 for term,count in source_df.items()}
 def direct(question,k=20):
  query=helper.query_counter(question); rows=[]
  for name,lines in source_by_name.items():
   for ln,text in enumerate(lines,1):
    score=helper.score_terms(query,text,source_idf)
    if score>0: rows.append((score,name,ln))
  return {(name,ln) for _,name,ln in sorted(rows,key=lambda x:(-x[0],x[1],x[2]))[:k]}
 direct_cases=[];d_hit=0;d_total=0
 for c in oracle:
  found=direct(c['question']); expected={(f,int(l)) for f,l in c['expected_source_anchors']}; hit=found&expected; d_hit+=len(hit);d_total+=len(expected)
  direct_cases.append({'id':c['id'],'expected_anchor_count':len(expected),'matched_anchors':[list(x) for x in sorted(hit)],'anchor_recall':len(hit)/len(expected) if expected else None,'returned_source_lines':len(found)})
 # Baseline result is immutable; only read its recorded results.
 old={r['id']:r for r in frozen}
 old_anchor_hits=sum(len(r.get('source_anchor_hits',[])) for r in frozen);old_anchor_total=sum(len(r.get('expected_source_anchors',[])) for r in frozen)
 old_full=sum((r.get('source_anchor_coverage')==1.0) for r in frozen)
 old_current_anchor_hits=0;old_current_anchor_total=0;old_current_full=0
 for case in oracle:
  expected={(f,int(l)) for f,l in case['expected_source_anchors']}; old_hits={(x.get('file'),int(x.get('line'))) for x in old[case['id']].get('source_anchor_hits',[]) if isinstance(x.get('line'),int)}
  old_current_anchor_hits+=len(expected&old_hits);old_current_anchor_total+=len(expected);old_current_full+=bool(expected and expected<=old_hits)
 # Negative controls for approved-source hashes and source whitelist.
 neg={};
 with tempfile.TemporaryDirectory(prefix='p4g3-negative-') as td:
  temp=pathlib.Path(td); shutil.copytree(DOCS,temp/'docs'); td_docs=temp/'docs'
  (td_docs/helper.DOC_NAMES[0]).write_text((td_docs/helper.DOC_NAMES[0]).read_text()+'\n tamper\n')
  try: helper.load_context(td_docs/'Graphify_MCP_Documents_Graph.json',td_docs,graphify_executable=GRAPHIFY);neg['source_hash_mismatch']='FAILED_TO_REJECT'
  except helper.RetrievalError:neg['source_hash_mismatch']='PASS_FAIL_CLOSED'
  # Whitelisted-source tamper with internally consistent output hashes still fails on provenance.
  shutil.rmtree(td_docs);shutil.copytree(DOCS,td_docs); gp=td_docs/'Graphify_MCP_Documents_Graph.json'; graph=json.loads(gp.read_text());graph['nodes'][0]['source_file']='unapproved/elsewhere.md';gp.write_text(json.dumps(graph,ensure_ascii=False,indent=2)+'\n'); man=json.loads((td_docs/'Graphify_MCP_Documents_Graph.manifest.json').read_text());man['outputs']['Graphify_MCP_Documents_Graph.json']=sha(gp);man['output_metadata']['Graphify_MCP_Documents_Graph.json']={'sha256':sha(gp),'size_bytes':gp.stat().st_size};(td_docs/'Graphify_MCP_Documents_Graph.manifest.json').write_text(json.dumps(man,ensure_ascii=False,indent=2)+'\n')
  try: helper.load_context(gp,td_docs,graphify_executable=GRAPHIFY);neg['unapproved_source_reference']='FAILED_TO_REJECT'
  except helper.RetrievalError:neg['unapproved_source_reference']='PASS_FAIL_CLOSED'
 # Parallel relation variant test on a natural query constructed from an actual relation group;
 # production receives only that query. Check normal output, not debug.
 graph=context['graph']; nodes={n['id']:n for n in graph['nodes']}; groups=collections.defaultdict(list)
 for e in graph['links']:groups[(e['source'],e['target'])].append(e)
 pair=next((key for key,edges in groups.items() if len(edges)>1),None); parallel={}
 if pair:
  query=' '.join(str(nodes[x].get('label','')) for x in pair)
  out=helper.retrieve(query,context,budget=1800,depth=1)
  returned=[e for e in out.get('relationships',[]) if (e.get('source'),e.get('target'))==pair]
  parallel={'natural_query':query,'result_status':out.get('status'),'graphify_calls':out.get('graphify_execution',{}).get('calls'),'expected_variants':sorted(e.get('relation','') for e in groups[pair]),'returned_variants':sorted(e.get('relation','') for e in returned),'pass':collections.Counter(e.get('relation') for e in returned)==collections.Counter(e.get('relation') for e in groups[pair])}
 # Complete condition-bearing excerpt and no-evidence behavior.
 qcond='Explain current RSS empty feed behavior, parser failure, not_found and response status distinctions.'; cond=helper.retrieve(qcond,context,budget=1800,depth=1)
 cond_pass=all(item['text']==source_by_name[item['source_file']][item['line']-1] for item in cond.get('source_evidence',[]) if item.get('source_file') in source_by_name and isinstance(item.get('line'),int))
 none=helper.retrieve('zxqv qqqq blorpt unresolved nonexistent constellation',context,budget=1800,depth=1)
 neg['condition_bearing_excerpt_integrity']='PASS' if cond_pass else 'FAIL';neg['ambiguous_question_status']=cond.get('status');neg['no_evidence_status']=none.get('status');neg['no_evidence_has_claims']=bool(none.get('nodes') or none.get('relationships') or none.get('source_evidence'))
 # S09 current line trio must be returned in full for gate to pass.
 s09=next(r for r in results if r['id']=='HIST-S09-failure-vs-absence'); s09_lines={(x['source_file'],x['line']) for x in s09['result'].get('source_evidence',[])}; required={('SHAHAB_MCP_ENGINEERING_LESSONS.md',89),('SHAHAB_MCP_ENGINEERING_LESSONS.md',107),('BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md',129)};neg['s09_current_oracle_full_lines']={'required':[list(x) for x in sorted(required)],'returned':[list(x) for x in sorted(s09_lines&required)],'pass':required<=s09_lines}
 report={'schema_version':1,'suite':'46 operational cases: 28 historical, 10 GQ, 8 supplemental scenarios','suite_runner_sha256':sha(pathlib.Path(__file__)),'historical_suite_sha256':sha(AUDIT/'final-helper-retrieval-suite.json'),'current_oracle_sha256':sha(oracle_path),'graph_sha256':sha(GRAPH),'helper_sha256':sha(HELPER),'graphify_version':'0.9.125','depth':1,'output_token_limit':1800,'results':results,'summary':{'cases':len(results),'full_current_anchor_cases':totals['full_anchor_cases'],'anchor_hits':f"{totals['matched_anchors']}/{totals['expected_anchors']}",'anchor_recall':round(totals['matched_anchors']/max(1,totals['expected_anchors']),4),'source_excerpt_integrity_failures':totals['source_integrity_failures'],'essential_nodes_expected':sum(r['expected_essential_nodes'] for r in results),'essential_nodes_matched':sum(r['matched_essential_nodes'] for r in results),'full_essential_cases':sum(bool(r['expected_essential_nodes'] and r['essential_coverage']==1.0) for r in results),'source_anchor_precision_proxy':round(totals['matched_anchors']/max(1,sum(r['retrieved_evidence_lines'] for r in results)),4),'max_graphify_query_calls':max(calls,default=0),'mean_graphify_query_calls':round(sum(calls)/max(1,len(calls)),3),'questions_with_direct_source_fallback':fallback,'direct_fallback_scanned_lines_total':direct_fallback_lines,'mean_elapsed_ms':round(sum(elapsed)/max(1,len(elapsed)),3),'max_elapsed_ms':round(max(elapsed,default=0),3),'output_bytes_total':total_out_bytes,'token_measurement':dict(token_states),'previous_helper_frozen_full_anchor_cases':old_full,'previous_helper_frozen_anchor_hits':f'{old_anchor_hits}/{old_anchor_total}','previous_helper_current_oracle_full_cases':old_current_full,'previous_helper_current_oracle_anchor_hits':f'{old_current_anchor_hits}/{old_current_anchor_total}','direct_source_comparator_anchor_hits':f'{d_hit}/{d_total}','direct_source_comparator_cases':[x for x in direct_cases]},'negative_controls':neg,'parallel_relation_control':parallel,'elapsed_suite_ms':round((time.monotonic()-start)*1000,3),'acceptance':'OPEN: token limit NOT_MEASURED without compatible installed tokenizer; source semantic oracle full-claim adjudication remains open; S09 needs owner approval.'}
 (AUDIT/'retrieval-suite-current-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n'); print(json.dumps({'summary':report['summary']|{'direct_source_comparator_cases':'omitted'},'negative_controls':neg,'parallel_relation_control':parallel,'s09':s09['matched_source_anchors']},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
