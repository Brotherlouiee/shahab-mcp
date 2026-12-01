"""Read an existing verified Graphify graph, never generate or modify a graph."""
from __future__ import annotations
import argparse, hashlib, json, re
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
 words=set(re.findall(r'\w+',norm(query)))
 if not words:return fallback('empty query')
 def score(n):
  label=norm(n.get('label',''));body=norm(n.get('rationale',''))
  return sum(3*(w in label)+(w in body) for w in words)
 def row(n):
  source=str(n.get('source_file','')).replace('\\','/').rsplit('/',1)[-1]
  return {'label':n.get('label'),'source_file':source if source in DOCS else None,'source_location':n.get('source_location'),'read_actual_source':True}
 ordered=sorted((n for n in nodes.values() if score(n)>0 and row(n)['source_file']),key=lambda n:(-score(n),str(n['id'])))[:limit]
 if not ordered:return fallback('no matching source-backed label')
 out=[]
 for n in ordered:
  item=row(n);related=[]
  for edge in links:
   a,b=edge.get('source'),edge.get('target');other=b if a==n['id'] else a if b==n['id'] else None
   if other in nodes and other!=n['id'] and row(nodes[other])['source_file']:
    related.append({**row(nodes[other]),'relation':edge.get('relation'),'confidence':edge.get('confidence','UNKNOWN')})
   if len(related)>=3:break
  out.append({**item,'related':related})
 return {'status':'VERIFIED_FILES_LOOKUP','note':'hash agreement is not proof of graph correctness; verify actual source lines','matches':out}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('query');p.add_argument('--limit',type=int,default=5,choices=range(1,11));a=p.parse_args();print(json.dumps(lookup(ROOT/'docs',a.query,a.limit),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
