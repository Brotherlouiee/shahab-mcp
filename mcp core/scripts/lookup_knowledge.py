"""Read an existing verified Graphify graph, never generate or modify a graph."""
from __future__ import annotations
import argparse, hashlib, json, re, math
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOCS=('SHAHAB_MCP_ENGINEERING_LESSONS.md','BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md')
GRAPHS=('Graphify_MCP_Documents_Graph.json','Graphify_MCP_Documents_Graph.md')
MANIFEST='Graphify_MCP_Documents_Graph.manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def fallback(reason):return {'status':'FALLBACK_TO_TEXT','reason':reason,'reference':'BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md §4 (knowledge map); read only related lessons sections'}
def norm(s):return str(s).casefold().replace('ي','ی').replace('ك','ک').replace('\u200c',' ')
def lookup(docdir,query,limit=5):
 try:
  m=read(docdir/MANIFEST)
  if not m.get('graphify_version') or not m.get('graphify_command'):return fallback('Graphify CLI version/command missing')
  for group,names in [('inputs',DOCS),('outputs',GRAPHS)]:
   if set(m[group])!=set(names):return fallback('manifest scope mismatch')
   if any(m[group][n]!=sha(docdir/n) for n in names):return fallback('graph or source hash mismatch')
  g=read(docdir/GRAPHS[0]);nodes={n['id']:n for n in g['nodes']};links=g.get('links',[])
 except (OSError,ValueError,TypeError,KeyError) as e:return fallback(type(e).__name__)
 query_clauses=[set(re.findall(r'\w+',part)) for part in re.split(r'[,;?!،؛/]+|\b(?:and|or)\b|(?<=\s)و(?=\s)|(?<=\s)یا(?=\s)',norm(query))]
 query_clauses=[part for part in query_clauses if part]
 if not query_clauses:return fallback('empty query')
 document_frequency=Counter()
 for node in nodes.values():
  terms=set(re.findall(r'\w+',norm(node.get('label','')+' '+node.get('rationale','')+' '+str(node.get('id','')).replace('_',' '))))
  document_frequency.update(terms)
 def score_terms(n,words):
  label=set(re.findall(r'\w+',norm(n.get('label',''))));body=set(re.findall(r'\w+',norm(n.get('rationale',''))))
  identifier=set(re.findall(r'\w+',norm(str(n.get('id','')).replace('_',' '))))
  value=0.0
  for word in words:
   weight=math.log((len(nodes)+1)/(document_frequency[word]+1))+1
   value+=(4*weight if word in label else 0)+(weight if word in body else 0)+(3*weight if word in identifier else 0)
  return value
 def clause_scores(n):return [score_terms(n,part) for part in query_clauses]
 def score(n):
  values=sorted(clause_scores(n),reverse=True)
  return values[0]+0.15*sum(values[1:])
 def row(n):
  source=str(n.get('source_file','')).replace('\\','/').rsplit('/',1)[-1]
  return {'label':n.get('label'),'source_file':source if source in DOCS else None,'source_location':n.get('source_location'),'read_actual_source':True}
 candidates=[n for n in nodes.values() if score(n)>0 and row(n)['source_file']]
 ordered=[];covered_clauses=set()
 while candidates and len(ordered)<limit:
  candidates.sort(key=lambda n:(-sum(value*(0.25 if index in covered_clauses else 1.0) for index,value in enumerate(clause_scores(n))),str(n['id'])))
  selected=candidates.pop(0)
  if sum(value*(0.25 if index in covered_clauses else 1.0) for index,value in enumerate(clause_scores(selected)))<=0:break
  ordered.append(selected)
  covered_clauses.update(index for index,value in enumerate(clause_scores(selected)) if value>0)
 if not ordered:return fallback('no matching source-backed label')
 out=[]
 matched_ids={n['id'] for n in ordered}
 emitted_related=set()
 for n in ordered:
  item=row(n);related=[]
  neighbors=[]
  for edge in links:
   a,b=edge.get('source'),edge.get('target');other=b if a==n['id'] else a if b==n['id'] else None
   if other in nodes and other!=n['id'] and other not in matched_ids and row(nodes[other])['source_file']:
    relation=edge.get('relation');confidence=edge.get('confidence','UNKNOWN')
    key=(other,relation,confidence)
    if key not in emitted_related:neighbors.append((nodes[other],relation,confidence,key))
  neighbors.sort(key=lambda x:(-score(x[0]),str(x[0]['id']),str(x[1]),str(x[2])))
  for neighbor,relation,confidence,key in neighbors:
   if key in emitted_related:continue
   emitted_related.add(key)
   related.append({**row(neighbor),'relation':relation,'confidence':confidence})
   if len(related)>=3:break
  out.append({**item,'related':related})
 return {'status':'VERIFIED_FILES_LOOKUP','note':'hash agreement is not proof of graph correctness; verify actual source lines','matches':out}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('query');p.add_argument('--limit',type=int,default=5,choices=range(1,11));a=p.parse_args();print(json.dumps(lookup(ROOT/'docs',a.query,a.limit),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
