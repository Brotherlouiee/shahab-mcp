#!/usr/bin/env python3
"""Independent fail-closed validator for the P4-G3 delivered graph package."""
from __future__ import annotations
import argparse, collections, hashlib, json, pathlib, re, sys

BASE = pathlib.Path(__file__).resolve().parents[1]
AUDIT = BASE / 'reports/TASK-4.1-P4-REMAINING-STATUS/graph-audit'
DOC_NAMES = ('SHAHAB_MCP_ENGINEERING_LESSONS.md','BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md')

def sha(p: pathlib.Path) -> str: return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def fail_if(issues, condition, message):
    if condition: issues.append(message)
def walk_citations(x):
    if isinstance(x,dict):
        if 'source_file' in x or 'source_location' in x: yield x
        for v in x.values(): yield from walk_citations(v)
    elif isinstance(x,list):
        for v in x: yield from walk_citations(v)
def locator_numbers(loc):
    if not isinstance(loc,str): return []
    s=loc
    m=re.search(r'(?:lines?|خط(?:وط)?|سطر|سطور)\s*[:،]?\s*(.*)$',s,re.I)
    if m: s=m.group(1)
    s=re.sub(r'\b(?:TK|PR|F|C|GQ|S)\d+[A-Z]?\b',' ',s,re.I)
    vals=[]
    for a,b in re.findall(r'(?<!\d)L?(\d+)(?:\s*[-–]\s*L?(\d+))?',s):
        x,y=int(a),int(b or a)
        if x<10000 and y<10000: vals.extend(range(x,min(y,x+200)+1))
    return vals


def validate_v4():
    """PR21 graph package: structural and evidence integrity, not owner approval."""
    d=BASE/'docs'; e=BASE/'reports/PR21-GRAPH-SYNC'; issues=[]
    def ck(cond,msg):
        if not cond: issues.append(msg)
    try:
        m=read(d/'Graphify_MCP_Documents_Graph.manifest.json'); g=read(d/'Graphify_MCP_Documents_Graph.json')
        ck(m['manifest_version']==4,'manifest version')
        ck(set(m['inputs'])==set(DOC_NAMES),'source set')
        for name in DOC_NAMES: ck(sha(d/name)==m['inputs'][name],'source hash '+name)
        for name in ('Graphify_MCP_Documents_Graph.json','Graphify_MCP_Documents_Graph.md'): ck(sha(d/name)==m['outputs'][name],'output hash '+name)
        ck(m['evidence_root']=='reports/PR21-GRAPH-SYNC','evidence root')
        for name,h in m['evidence'].items():
            p=(e/name).resolve(); ck(p.is_relative_to(e.resolve()) and sha(p)==h,'evidence hash '+name)
        ns,es,hs=g['nodes'],g['links'],g['hyperedges']; ids={n['id'] for n in ns}; sig=lambda r:(r['source'],r['target'],r['relation'])
        counts=(len(ns),len(es),len(hs)); ck(counts==(221,284,3),'reviewed counts'); ck(len(ids)==len(ns),'node uniqueness'); ck(g['directed'] and g['multigraph'],'graph flags'); ck(g['graph']['hyperedges']==hs,'hyperedge mirror')
        ck(all(r['source'] in ids and r['target'] in ids and r['source']!=r['target'] for r in es),'edge endpoints'); ck(len({sig(r) for r in es})==len(es),'duplicate relation signature'); ck(len({(r['source'],r['target']) for r in es})==279,'pair count'); ck(all(n.get('community') is not None for n in ns),'community assignment'); ck(all(set(h['nodes'])<=ids for h in hs),'hyperedge endpoints')
        base=e/'baseline-graph.json'; ck(sha(base)=='42c514009eb5639837bcb3caf6f45fe0b29cfe8d713a017a6e22661bb7c53f7d','fixed historical baseline hash'); old=read(base)
        ck({n['id']:n['label'] for n in old['nodes']}.items()<={n['id']:n['label'] for n in ns}.items(),'baseline nodes'); ck({sig(r) for r in old['links']}<={sig(r) for r in es},'baseline relations'); ck({(h['id'],tuple(h['nodes'])) for h in old['hyperedges']}<={ (h['id'],tuple(h['nodes'])) for h in hs},'baseline hyperedges')
        texts={name:(d/name).read_text(encoding='utf-8').splitlines() for name in DOC_NAMES}
        for group in (ns,es,hs):
            for r in group:
                for c in walk_citations(r):
                    if 'source_file' not in c: continue
                    name=pathlib.PurePosixPath(c['source_file']).name; loc=locator_numbers(c.get('source_location')); ck(name in texts and bool(loc) and all(1<=i<=len(texts[name]) for i in loc),'source locator '+str(c.get('source_file')))
        md=(d/'Graphify_MCP_Documents_Graph.md').read_text(encoding='utf-8'); blocks=re.findall(r'```json\s*\n(.*?)\n```',md,re.S); ck(len(blocks)==4,'MD blocks'); ck([json.loads(x) for x in blocks[1:]]==[ns,es,hs],'MD record equivalence')
        audit=read(e/'source-line-audit.json')['records']; expected={(name,i+1,line) for name,lines in texts.items() for i,line in enumerate(lines)}; actual={(pathlib.PurePosixPath(r['source_file']).name,r['line'],r['text']) for r in audit}; ck(len(audit)==565 and actual==expected,'source audit coverage/text')
        ck(len(read(e/'semantic-item-audit.json')['records'])==sum(counts),'semantic inventory')
        hist=read(e/'logs/historical-retrieval.json'); ck([hist[k] for k in ('Q','A','N')]==[[46,46],[40,40],[52,52]] and not hist['gaps'],'retrieval regression evidence'); targeted=read(e/'logs/new-governance-retrieval.json'); ck(len(targeted)==14 and all(r['pass'] for r in targeted),'new diagnostic evidence')
        print(json.dumps({'status':'FAIL' if issues else 'PASS','counts':counts,'issues':issues,'owner_review':'PENDING','scope':'structure and recorded evidence; not new semantic acceptance'},ensure_ascii=False,indent=2)); return int(bool(issues))
    except Exception as exc:
        print(json.dumps({'status':'FAIL','error':repr(exc)},ensure_ascii=False)); return 2

def main():
    try:
        if read(BASE/'docs/Graphify_MCP_Documents_Graph.manifest.json').get('manifest_version')==4: return validate_v4()
    except Exception: pass

    ap=argparse.ArgumentParser(); ap.add_argument('--json',action='store_true'); a=ap.parse_args()
    issues=[]; checks={}
    dp=BASE/'docs'; gp=dp/'Graphify_MCP_Documents_Graph.json'; mp=dp/'Graphify_MCP_Documents_Graph.md'; manp=dp/'Graphify_MCP_Documents_Graph.manifest.json'
    try: g=read(gp); man=read(manp); md=mp.read_text(encoding='utf-8')
    except Exception as e:
        print(json.dumps({'status':'FAIL','error':f'{type(e).__name__}: {e}'},ensure_ascii=False)); return 2
    checks['graph_sha256']=sha(gp); checks['source_sha256']={x:sha(dp/x) for x in DOC_NAMES}
    fail_if(issues, set(man.get('inputs',{}))!=set(DOC_NAMES),'manifest input keys differ from approved source set')
    for name in DOC_NAMES: fail_if(issues,man.get('inputs',{}).get(name)!=sha(dp/name),f'manifest input hash mismatch: {name}')
    outs=man.get('outputs',{})
    fail_if(issues,set(outs)!= {'Graphify_MCP_Documents_Graph.json','Graphify_MCP_Documents_Graph.md'},'manifest output keys differ from graph JSON/MD')
    for name,p in [('Graphify_MCP_Documents_Graph.json',gp),('Graphify_MCP_Documents_Graph.md',mp)]: fail_if(issues,outs.get(name)!=sha(p),f'manifest output hash mismatch: {name}')
    ns=g.get('nodes',[]); es=g.get('links',[]); hs=g.get('hyperedges',[]); counts={'nodes':len(ns),'directed_edges':len(es),'hyperedges':len(hs)}
    checks['counts']=counts
    fail_if(issues,len(ns)!=170 or len(es)!=200 or len(hs)!=3,'graph count mismatch against reviewed candidate')
    ids=[n.get('id') for n in ns]; byid=set(ids)
    fail_if(issues,len(byid)!=len(ids) or None in byid,'node IDs are missing or duplicated')
    fail_if(issues,g.get('directed') is not True or g.get('multigraph') is not True,'graph direction/multigraph flags are invalid')
    fail_if(issues,g.get('graph',{}).get('hyperedges')!=hs,'nested and top-level hyperedges differ')
    pairs=collections.defaultdict(list)
    for i,e in enumerate(es):
        pairs[(e.get('source'),e.get('target'))].append(e)
        if e.get('source') not in byid or e.get('target') not in byid: issues.append(f'dangling relation endpoint at {i}')
    parallel=[x for x in pairs.values() if len(x)>1]
    checks['endpoint_pairs']=len(pairs); checks['parallel_endpoint_groups']=len(parallel)
    fail_if(issues,len(pairs)!=195 or len(parallel)!=5,'expected 195 endpoint pairs and five parallel-relation groups')
    unassigned=[n.get('id') for n in ns if n.get('community') is None]
    checks['unassigned_community_nodes']=len(unassigned)
    fail_if(issues,bool(unassigned),'nodes without Graphify community labels exist')
    for i,h in enumerate(hs):
        if not isinstance(h.get('nodes'),list) or any(x not in byid for x in h['nodes']): issues.append(f'invalid hyperedge members at {i}')
        for member in h.get('nodes',[]):
            if member not in byid: issues.append(f'dangling hyperedge member at {i}: {member}')
    # Provenance and current locator bounds.
    source_text={x:(dp/x).read_text(encoding='utf-8').splitlines() for x in DOC_NAMES}; loc_count=0; invalid=[]
    for kind,records in [('nodes',ns),('links',es),('hyperedges',hs)]:
        for idx,r in enumerate(records):
            for cite in walk_citations(r):
                sf=cite.get('source_file')
                if sf is not None:
                    sf=sf.replace('\\','/') if isinstance(sf,str) else None
                    basename=pathlib.PurePosixPath(sf).name if sf else None
                    if basename not in DOC_NAMES or sf not in {basename,f'docs/{basename}'}: invalid.append(f'{kind}[{idx}] source_file={sf!r}')
                    if basename in DOC_NAMES:
                        nums=locator_numbers(cite.get('source_location'))
                        for line in nums:
                            loc_count+=1
                            if line<1 or line>len(source_text[basename]): invalid.append(f'{kind}[{idx}] {basename}:{line} out of range')
    checks['locator_numbers_checked']=loc_count; checks['invalid_source_refs_or_locators']=invalid[:30]
    fail_if(issues,bool(invalid),'invalid source file or locator found')
    # Baseline identity and directed relationship preservation.
    baseline=read(AUDIT/'baseline/Graphify_MCP_Documents_Graph.json')
    base_nodes={n['id'] for n in baseline['nodes']}; missing_nodes=sorted(base_nodes-byid)
    sig=lambda e:(e.get('source'),e.get('relation'),e.get('target'))
    base_sigs=collections.Counter(sig(e) for e in baseline['links']); cand_sigs=collections.Counter(sig(e) for e in es)
    missing_rels=list((base_sigs-cand_sigs).elements())
    checks['baseline']={'nodes':len(base_nodes),'relations':sum(base_sigs.values()),'hyperedges':len(baseline['hyperedges']),'missing_node_ids':missing_nodes,'missing_relation_signatures':missing_rels}
    fail_if(issues,len(base_nodes)!=87 or missing_nodes,'historical 87-node baseline not preserved')
    fail_if(issues,sum(base_sigs.values())!=82 or missing_rels,'historical 82 directed relations not preserved')
    bhs={h.get('id'):h for h in baseline.get('hyperedges',[])}; chs={h.get('id'):h for h in hs}
    fail_if(issues,any(k not in chs for k in bhs),'historical hyperedge not preserved')
    # Markdown must mirror the exact JSON records in each section.
    for title,key,expected in [('## Nodes (170)','nodes',ns),('## Directed Relations (200)','links',es),('## Hyperedges (3)','hyperedges',hs)]:
        m=re.search(re.escape(title)+r'\s*```json\s*(.*?)\s*```',md,re.S)
        if not m: issues.append(f'Markdown section missing: {title}'); continue
        try: block=json.loads(m.group(1))
        except Exception: issues.append(f'Markdown JSON invalid: {title}'); continue
        if block!=expected: issues.append(f'Markdown {key} differ from graph JSON')
    # Extraction and semantic-crosswalk inventory are checked against actual extraction output.
    ex=read(AUDIT/'extraction/combined-source-extraction.json'); cross=read(AUDIT/'complete-semantic-crosswalk.json'); lineaudit=read(AUDIT/'source-line-proposition-audit.json')
    checks['crosswalk']={'extraction_nodes':len(ex.get('nodes',[])),'extraction_relations':len(ex.get('edges',[])),'extraction_hyperedges':len(ex.get('hyperedges',[])),'records':len(cross.get('records',[])),'source_lines_audited':len(lineaudit.get('records',[])),'source_line_status_counts':lineaudit.get('source_lines_by_status')}
    fail_if(issues,len(ex.get('nodes',[]))!=116 or len(ex.get('edges',[]))!=77 or len(ex.get('hyperedges',[]))!=2,'source extraction counts mismatch')
    fail_if(issues,len(cross.get('records',[]))!=237,'semantic crosswalk must contain 195 source extraction mappings plus 42 reviewed candidate-only relations')
    candidate_review=read(AUDIT/'candidate-only-relation-semantic-review.json')
    checks['candidate_only_relation_review']={'rows':candidate_review.get('row_count'),'counts':candidate_review.get('counts'),'graph_input_sha256':candidate_review.get('graph_input_sha256')}
    fail_if(issues,candidate_review.get('row_count')!=42,'candidate-only semantic review must disposition all 42 relations')
    fail_if(issues,candidate_review.get('graph_input_sha256')!=sha(gp),'candidate-only semantic review hash does not match final graph bytes')
    fail_if(issues,len(lineaudit.get('records',[]))!=504,'source-line audit must cover all 504 lines')
    fail_if(issues,man.get('graph_counts',{}).get('unassigned_nodes')!=0,'manifest reports unassigned nodes')
    fail_if(issues,man.get('graph_counts',{}).get('directed_unique_endpoint_pairs')!=195,'manifest endpoint pair count mismatch')
    # Semantic review and token gate remain non-passing unless evidence changes their status.
    gate=man.get('acceptance',{})
    open_gates={k:v for k,v in gate.items() if v in ('OPEN','PENDING','NOT_MEASURED') or (isinstance(v,str) and ('PENDING' in v or 'OPEN' in v or 'NOT_MEASURED' in v))}
    checks['open_acceptance_gates']=open_gates
    status='PASS' if not issues else 'FAIL'
    result={'status':status,'checks':checks,'issues':issues,'semantic_or_token_gates_open':bool(open_gates)}
    print(json.dumps(result,ensure_ascii=False,indent=2 if a.json else None))
    # Structural validator itself exits 0 when file invariants pass; semantic acceptance stays explicit.
    return 0 if not issues else 1
if __name__=='__main__': raise SystemExit(main())
