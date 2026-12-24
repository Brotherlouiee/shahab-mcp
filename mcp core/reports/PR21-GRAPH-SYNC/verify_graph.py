import json, pathlib, shutil, importlib.util, difflib, hashlib, sys, collections, re
p=pathlib.Path('snapshot/mcp core');out=pathlib.Path(sys.argv[1]);dd=out/'corpus/docs';out.joinpath('logs').mkdir(exist_ok=True)
for n in ['Graphify_MCP_Documents_Graph.json','Graphify_MCP_Documents_Graph.md','Graphify_MCP_Documents_Graph.manifest.json']:shutil.copyfile(out/n,dd/n)
spec=importlib.util.spec_from_file_location('lookup_knowledge',p/'scripts/lookup_knowledge.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
g=json.loads((out/'Graphify_MCP_Documents_Graph.json').read_text());d=json.loads((p/'reports/TASK-4.1-P4-REMAINING-STATUS/graph-audit/retrieval-oracle-current.json').read_text());names=m.DOCS;lm={}
for n in names:
 a=(pathlib.Path('base/drafts-v3')/n).read_text().splitlines();b=(dd/n).read_text().splitlines();lm[n]={x+1:y+1 for op,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if op in ('equal','replace') and j-i==l-k for x,y in zip(range(i,j),range(k,l))}
idx={}
for n in g['nodes']:idx.setdefault((n['label'],n['source_file'].split('/')[-1],n['source_location']),[]).append(n['id'])
Q=A=N=ta=tn=0;fail=[];rows=[]
for c in d['cases']:
 r=m.lookup(dd,c['question']);flat=[];anchors=set();ids=set()
 for a in r.get('matches',[]):flat+=[a]+a.get('related',[])
 for a in flat:
  n=a['source_file'];lines=m.locs(a['source_location'],len((dd/n).read_text().splitlines()));anchors.update((n,l) for l in lines);ii=idx.get((a['label'],n,a['source_location']),[]);ids.update(ii if len(ii)==1 else [])
 expa={(n,lm[n][l]) for n,l in c['expected_source_anchors']};expn=set(c['essential_node_ids']);ha=expa&anchors;hn=expn&ids;Q+=ha==expa and hn==expn;A+=len(ha);ta+=len(expa);N+=len(hn);tn+=len(expn);rows.append({'id':c['id'],'expected_anchors':sorted(expa),'hit_anchors':sorted(ha),'missing_nodes':sorted(expn-hn),'result':r});
 if ha!=expa or hn!=expn:fail.append((c['id'],sorted(expa-ha),sorted(expn-hn)))
print('Historical rebased same questions Q A N:',Q,len(d['cases']),A,ta,N,tn,'gaps',fail);(out/'logs/historical-retrieval.json').write_text(json.dumps({'Q':[Q,len(d['cases'])],'A':[A,ta],'N':[N,tn],'gaps':fail,'rows':rows},ensure_ascii=False,indent=2)+'\n')
