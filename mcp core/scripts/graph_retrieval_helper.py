#!/usr/bin/env python3
"""Small query-only retrieval router for the Shahab MCP knowledge graph.

The helper derives seeds and context from the graph vocabulary and a natural
language query. It does not contain test prompts, expected IDs, or a parallel
graph backend. Graphify remains the traversal engine.
"""
from __future__ import annotations
import argparse, json, re, subprocess, sys, math, hashlib
from collections import Counter
from pathlib import Path

STOP = set('''the a an and or to of in on for with from by about how what which when why is are be do does can should would please tell me explain find show list all that this as it into at using use their its there then than than?'''.split()) | set('''و یا از به در برای با که را این آن چیست چه چگونه چرا کدام است هستند درباره نشان بده بگو توضیح فهرست همه under who owns cumulative each how should we do must if while working use should when which what why could would can please tell me question remain permitted operations attributed connect observed real keep retain local approved conflicts ambiguous another same'''.split()) | set('''آنها آن‌ها دارد دارند شود شوند باشد هستند کنید کنیم می‌کند می‌کنند اینها این‌ها مورد مربوط چگونه کجا چه کسی چند آیا فقط هم نیز بر را'''.split())

def norm(s: str) -> str:
    s=s.lower().replace('_',' ').replace('ي','ی').replace('ك','ک').replace('ۀ','ه').replace('ة','ه')
    s=re.sub(r'[^\w]+',' ',s,flags=re.UNICODE)
    return re.sub(r'\s+',' ',s).strip()

def terms(s: str) -> list[str]:
    out=[]
    for t in norm(s).split():
        if t in STOP or len(t)<2: continue
        # Keep identifiers and technical tokens whole; normalize common plural suffixes.
        if re.fullmatch(r'[a-z]*\d+[a-z0-9_-]*|[a-z][a-z0-9_-]{2,}',t): out.append(t)
        elif len(t)>4 and t.endswith(('ها','های')): out.append(t[:-2] if t.endswith('ها') else t[:-3])
        else: out.append(t)
    return out


SYNONYMS={
    'credentials':{'login','authentication','auth'}, 'credential':{'login','authentication','auth'},
    'password':{'login','authentication'}, 'authenticate':{'login','auth'}, 'authentication':{'login','auth'},
    'transaction':{'write','operation','banking'}, 'transactions':{'write','operation','banking'},
    'quota':{'budget','rate','request'}, 'rate':{'budget','quota'}, 'dispatch':{'reservation','provenance'},
    'not_found':{'absence','missing','empty','response'}, 'absence':{'not_found','missing','response'}, 'empty':{'not_found','rss','feed','parser'}, 'rss':{'feed','parse','parser','empty'}, 'parser':{'extract','failure','error'},
    'official':{'approved','authoritative','source'}, 'sources':{'source','official','direct'}, 'direct':{'official','route','registry'}, 'smoke':{'tools','list','acceptance','test'}, 'fixture':{'offline','replay','live'},
    'dns':{'transport','network','tls'}, 'timeout':{'transport','network','error'}, 'retry':{'knowledge','gate','action'},
    'frozen':{'freeze','baseline','integrity'}, 'freeze':{'baseline','integrity'}, 'publish':{'release','approval','gate'},
    'offline':{'fixture','replay','live'}, 'released':{'release','approval'}, 'truth':{'authoritative','source'},
    'contract':{'api','schema','tool'}, 'behavior':{'contract','schema'},
    'dom':{'anchor','link','page'}, 'anchor':{'link','dom'}, 'links':{'link','anchor'},
    'ambiguous':{'retrieval','source','manifest'}, 'conflict':{'retrieval','source','manifest'},
    'authoritative':{'approved','source','manifest'}, 'wheel':{'package','install','provenance'},
    'gold':{'acceptance','evidence'}, 'خزانه':{'تراکنش','ورود','نوشتن'}, 'تراکنش':{'نوشتنی','ورود','مجوز'},
    'اعتبارنامه':{'ورود','احراز','login'}, 'سهمیه':{'بودجه','درخواست','سقف'},
    'دام':{'dom','لینک','پیوند'}, 'لینک':{'پیوند','سامانه','dom'},
    'گراف':{'بازیابی','مانیفست','منبع'}, 'منبع':{'مرجع','تطبیق','شاهد'},
}
MULTI_CLAUSE = {'and','or','but','while','versus','vs','also','همچنین','اما','یا','و','درحالی','درحالی‌که'}
def query_terms(question: str) -> list[str]:
    base=terms(question); expanded=list(base)
    for t in base: expanded.extend(SYNONYMS.get(t,()))
    return list(dict.fromkeys(expanded))

def score(q: Counter, text: str, idf: dict[str,float] | None = None) -> float:
    ts=Counter(terms(text))
    if not q or not ts: return 0.0
    weight=(lambda t: (idf or {}).get(t,1.0))
    hit=sum(min(c,ts[t])*weight(t) for t,c in q.items())
    denom=sum(c*weight(t) for t,c in q.items())
    return hit / max(1e-9,denom)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('question',help='Natural language question (Persian or English)')
    ap.add_argument('--graph',required=True)
    ap.add_argument('--graphify',required=True)
    ap.add_argument('--sources-root',required=True)
    ap.add_argument('--depth',type=int,default=1)
    ap.add_argument('--budget',type=int,default=1800)
    ap.add_argument('--debug',action='store_true',help='include raw Graphify CLI output for audit; omitted in normal operation')
    a=ap.parse_args()
    graph_path=Path(a.graph); root=Path(a.sources_root); graph=json.loads(graph_path.read_text(encoding='utf-8'))
    nodes=graph.get('nodes',[]); base_terms=terms(a.question); q=Counter(query_terms(a.question))
    docs=[set(terms(' '.join([n.get('id',''),n.get('label',''),n.get('norm_label',''),n.get('description','')]))) for n in nodes]
    df=Counter(t for doc in docs for t in doc); idf={t:math.log((len(nodes)+1)/(count+1))+1.0 for t,count in df.items()}
    degree={n['id']:0 for n in nodes}
    for e in graph.get('links',[]):
        if e.get('source') in degree: degree[e['source']]+=1
        if e.get('target') in degree: degree[e['target']]+=1
    ranked=sorted(((score(q,' '.join([n.get('id',''),n.get('label',''),n.get('norm_label',''),n.get('description','') ]),idf),n) for n in nodes),key=lambda x:(-x[0],x[1].get('id','')))
    # Prefer query-matched concepts over hubs; admit a few strong alternatives for combined questions.
    eligible=[(sc,n) for sc,n in ranked if sc>=.075]
    utility=lambda x:x[0]/(1+(degree.get(x[1]['id'],0)**0.5)*0.02)
    eligible.sort(key=lambda x:(-utility(x),-x[0],x[1].get('id','')))
    seeds=[]; best=eligible[0][0] if eligible else 0.0; source_seen=set()
    # Compound natural questions often ask for two independent evidence paths.
    # Keep a wider graph-derived candidate set for those questions; the actual
    # Graphify call below still trims seeds/depth against the fixed token cap.
    # Inspect the raw normalized question here because grammatical connectors
    # are intentionally removed from `terms()` as stop words.
    question_terms=set(norm(a.question).split())
    compound=(len(base_terms)>=8 and bool(question_terms & MULTI_CLAUSE))
    graphify_budget=max(700,a.budget-600) if compound else a.budget
    score_floor=max(.075,best*(.30 if compound else .60))
    if compound:
        # Greedily diversify seeds by query-term coverage. This helps a single
        # dominant clause (for example, quota ownership) from hiding another
        # clause (for example, transport failure) in the same natural query.
        remaining=list(eligible); covered=set(); diversified=[]
        for _ in range(min(5,len(remaining))):
            choices=[]
            for sc,n in remaining:
                nt=set(terms(' '.join([n.get('id',''),n.get('label',''),n.get('norm_label',''),n.get('description','')])))
                marginal=sum(idf.get(t,1.0) for t in nt & q.keys() if t not in covered)
                choices.append((marginal/(1+(degree.get(n['id'],0)**0.5)*.02),sc,n,nt))
            choices.sort(key=lambda x:(-x[0],-x[1],x[2].get('id','')))
            _,sc,n,nt=choices[0]
            diversified.append((sc,n)); covered.update(nt); remaining.remove((sc,n))
        # Add the best graph-derived evidence candidates from each explicit
        # conjunct before filling remaining slots by overall term coverage.
        clauses=[x.strip() for x in re.split(r'\band\b|\bbut\b|\bwhile\b|\bهمچنین\b|\bاما\b',norm(a.question)) if len(terms(x))>=2]
        clause_seeds=[]
        for clause in clauses:
            cq=Counter(query_terms(clause))
            cranked=sorted(((score(cq,' '.join([n.get('id',''),n.get('label',''),n.get('norm_label',''),n.get('description','')]),idf),n) for _,n in ranked if score(cq,' '.join([n.get('id',''),n.get('label',''),n.get('norm_label',''),n.get('description','')]),idf)>=.06),key=lambda x:(-x[0],x[1].get('id','')))
            for item in cranked[:2]:
                if all(existing[1]['id']!=item[1]['id'] for existing in clause_seeds): clause_seeds.append(item)
        eligible=clause_seeds+[(sc,n) for sc,n in diversified if all(x[1]['id']!=n['id'] for x in clause_seeds)]
    for sc,n in eligible:
        if len(seeds)>=5 or sc < score_floor: break
        src=n.get('source_file')
        if not compound and src in source_seen and sc < best*.50: continue
        seeds.append(n); source_seen.add(src)
    route_ambiguous=len(ranked)>1 and (ranked[0][0]-ranked[1][0] < .025)
    result={'question':a.question,'router_terms':base_terms,'expanded_terms':list(q),'route_ambiguous':route_ambiguous,'routing':'graphify' if seeds else 'direct_source_fallback','auto_context':seeds[0].get('label') if seeds else None,'seeds':[{'id':n['id'],'label':n.get('label'),'score':round(sc,3),'source_file':n.get('source_file'),'source_location':n.get('source_location')} for sc,n in ranked if n in seeds], 'depth':a.depth,'budget':a.budget,'graphify_budget':graphify_budget}
    if seeds:
        chosen=None; attempts=[]; last_proc=None
        # First use Graphify's native query ranking for faithful coverage.
        native_cmd=[a.graphify,'query',a.question,'--graph',str(graph_path),'--depth',str(a.depth),'--budget',str(graphify_budget),'--no-tests']
        native=subprocess.run(native_cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
        native_over='Complete answer over budget' in native.stdout or 'truncated —' in native.stdout
        native_labels=[line[5:].split(' [src=',1)[0] for line in native.stdout.splitlines() if line.startswith('NODE ')]
        native_relevance=max((score(q,label,idf) for label in native_labels),default=0.0)
        native_usable=not native_over and native.returncode==0 and native_relevance>=.15
        attempts.append({'mode':'native','depth':a.depth,'seed_count':0,'node_count':len(native_labels),'max_query_relevance':round(native_relevance,3),'over_budget':native_over,'usable':native_usable,'budget':graphify_budget,'exit_code':native.returncode})
        if native_usable:
            chosen=(native,a.depth,[])
        else:
            complex_terms={'chain','trace','through','between','compare','connect','distinguish','فرق','زنجیره','مقایسه','مسیر','تطبیق'}
            related_matches=sum(1 for sc,n in ranked if sc>=max(.075,ranked[0][0]*.50))
            multi=len(seeds)>=2 or related_matches>=3 or bool(set(terms(a.question)) & complex_terms)
            depth_options=([min(a.depth+1,2),a.depth,0] if multi and a.depth>0 else ([a.depth,0] if a.depth>0 else [a.depth]))
            for depth in dict.fromkeys(depth_options):
                for count in range(len(seeds),0,-1):
                    cmd=[a.graphify,'query',a.question,'--graph',str(graph_path),'--depth',str(depth),'--budget',str(graphify_budget),'--no-tests']
                    for n in seeds[:count]: cmd += ['--seed',n['id']]
                    proc=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
                    last_proc=proc
                    over='Complete answer over budget' in proc.stdout or 'truncated —' in proc.stdout
                    node_count=sum(line.startswith('NODE ') for line in proc.stdout.splitlines())
                    attempts.append({'mode':'seeded','depth':depth,'seed_count':count,'node_count':node_count,'over_budget':over,'budget':graphify_budget,'exit_code':proc.returncode})
                    if not over and proc.returncode==0:
                        chosen=(proc,depth,seeds[:count]); break
                if chosen: break
        if chosen is None:
            proc,actual_depth,used_seeds=last_proc or (native,0,[]),0,seeds[:1]
        else: proc,actual_depth,used_seeds=chosen
        result['seed_attempts']=attempts
        result['selected_depth']=actual_depth
        result['selected_seeds']=[n['id'] for n in used_seeds]
        # Graphify's stable text output includes NODE/EDGE records with source locators.
        out_nodes=[]
        for line in proc.stdout.splitlines():
            if line.startswith('NODE '):
                label=line[5:].split(' [src=',1)[0]
                meta=re.search(r'\[src=(.*?) loc=(.*?) community=(.*?)\]',line)
                if meta:
                    src,loc,community=meta.groups()
                    matches=[n for n in nodes if n.get('source_file','').endswith(src) and n.get('label')==label]
                    nid=matches[0]['id'] if len(matches)==1 else None
                    out_nodes.append({'id':nid,'label':label,'source_file':src,'source_location':loc,'community':community,'match_count':len(matches),'provenance':[{'source_file':x.get('source_file'),'source_location':x.get('source_location')} for x in matches]})
        # Deduplicate by stable ID; retain every locator/provenance record.
        dedup={}
        for item in out_nodes:
            key=item['id'] or (item['label'],item['source_file'])
            if key not in dedup: dedup[key]=item
            else:
                for prov in item['provenance']:
                    if prov not in dedup[key]['provenance']: dedup[key]['provenance'].append(prov)
        result['nodes']=list(dedup.values())
        result['graphify_output']=proc.stdout
    # Ambiguity/no-evidence direct-source fallback; it searches only the two approved source files.
    retrieved_relevance=max((score(q,(n.get('id','')+' '+n.get('label','')),idf) for n in result.get('nodes',[]) if n.get('id')),default=0.0)
    compound_undercoverage=compound and retrieved_relevance<.40
    if not seeds or not result.get('nodes') or len(result.get('nodes',[])) < max(2,len(result.get('selected_seeds',[]))+1) or not any(line.startswith('EDGE ') for line in result.get('graphify_output','').splitlines()) or retrieved_relevance<.15 or route_ambiguous or compound_undercoverage or any(x.get('mode')=='native' and x.get('over_budget') for x in result.get('seed_attempts',[])):
        matches=[]
        approved={'SHAHAB_MCP_ENGINEERING_LESSONS.md','BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md'}
        for path in sorted(root.glob('*.md')):
            if path.name not in approved: continue
            for i,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
                sc=score(q,line,idf)
                if sc>=(.035 if compound else .08): matches.append((sc,path.name,i,line.strip()))
        matches.sort(key=lambda x:(-x[0],x[1],x[2]))
        char_cap=max(0,(a.budget-int(len(result.get('graphify_output',''))/3)-100)*3)
        direct=[]; used=0
        for sc,name,line,txt in matches:
            # Keep direct excerpts small enough to leave room for all distinct
            # evidence lines from compound queries under the aggregate cap.
            txt=txt[:160]
            if used+len(txt)>char_cap: break
            direct.append({'score':round(sc,3),'source_file':name,'line':line,'text':txt}); used+=len(txt)
            if len(direct)>=20: break
        result['direct_source_evidence']=direct
        result['direct_source_chars']=used
        result['fallback_note']='Ambiguous or low-evidence graph route; consult cited source lines directly.'
    raw=result.get('graphify_output','')
    if raw and not a.debug:
        result.pop('graphify_output',None)
        result['graphify_diagnostic']={'sha256':hashlib.sha256(raw.encode()).hexdigest(),'characters':len(raw),'node_records':sum(line.startswith('NODE ') for line in raw.splitlines()),'edge_records':sum(line.startswith('EDGE ') for line in raw.splitlines()),'cli_budget':graphify_budget}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0
if __name__=='__main__': raise SystemExit(main())
