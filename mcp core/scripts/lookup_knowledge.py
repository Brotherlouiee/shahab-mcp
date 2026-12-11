"""Read an existing verified Graphify graph, never generate or modify a graph."""
from __future__ import annotations
import argparse, hashlib, json, re, math, unicodedata
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOCS=('SHAHAB_MCP_ENGINEERING_LESSONS.md','BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md')
GRAPHS=('Graphify_MCP_Documents_Graph.json','Graphify_MCP_Documents_Graph.md')
MANIFEST='Graphify_MCP_Documents_Graph.manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def fallback(reason):return {'status':'FALLBACK_TO_TEXT','reason':reason,'reference':'BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md §4 (knowledge map); read only related lessons sections'}
# Stop words affect retrieval ranking only, never interpretation of source evidence.
STOP=set('a an the of to in on at for from by with as is are was were be been being have has had do does did can could should would may might must will shall it its this that these those which who whom what where when why how and or if then than before after while during into through about between among each all any both either such also use using make keep get need needful tell explain describe define distinguish separate check verify prove نشان بده از به در با برای را که این آن و یا چه چگونه چطور کدام آیا است هستند بود باشد شود شده می باید کنیم کنید کنم کن دارد دارند داشته باشد کردن کرد کنیم کنید خود هر همه یک دو تا هنگام پیش پس اگر وقتی سپس میان بین روی نسبت مورد درباره نیز فقط همین'.split())
def norm(s):return unicodedata.normalize('NFKC',str(s or '')).casefold().replace('ي','ی').replace('ك','ک').replace('\u200c',' ').replace('_',' ')
def terms(s):
 return {t for t in re.findall(r'[^\W_]+',norm(s)) if t not in STOP and (len(t)>1 or t.isdigit())}
def locs(value, line_count):
 s=str(value).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')).replace('–','-').replace('—','-')
 if 'خطوط' in s:s=s.rsplit('خطوط',1)[1]
 elif 'خط ' in s:s=s.rsplit('خط ',1)[1]
 if not re.fullmatch(r'[\sL\d,،\-]+',s):raise ValueError('unsupported source locator')
 result=set()
 # Require complete comma-delimited components, not arbitrary numbers in headings/PR IDs.
 for part in re.split(r'[,،]',s):
  match=re.fullmatch(r'\s*L?(\d+)\s*(?:-\s*L?(\d+)\s*)?',part)
  if not match:raise ValueError('invalid source locator')
  a=int(match.group(1));b=int(match.group(2) or a)
  if not 1<=a<=b<=line_count:raise ValueError('source locator out of bounds')
  result.update(range(a,b+1))
 if not result:raise ValueError('empty source locator')
 return result

def lookup(docdir,query,limit=5):
 try:
  m=read(docdir/MANIFEST)
  if not m.get('graphify_version') or not m.get('graphify_command'):return fallback('Graphify CLI version/command missing')
  for group,names in [('inputs',DOCS),('outputs',GRAPHS)]:
   if set(m[group])!=set(names):return fallback('manifest scope mismatch')
   if any(m[group][n]!=sha(docdir/n) for n in names):return fallback('graph or source hash mismatch')
  g=read(docdir/GRAPHS[0]);nodes={n['id']:n for n in g['nodes']};links=g.get('links',[])
  source_lines={name:(docdir/name).read_text(encoding='utf-8-sig').splitlines() for name in DOCS}
  fields={};refs={};source_names={}
  for i,n in nodes.items():
   name=str(n.get('source_file','')).replace('\\','/').rsplit('/',1)[-1]
   if name not in DOCS:raise ValueError('unapproved graph node source')
   lines=locs(n.get('source_location'),len(source_lines[name]))
   source_names[i]=name;refs[i]={(name,l) for l in lines}
   fields[i]=(terms(n.get('label')),terms(n.get('rationale')),terms(i),[terms(source_lines[name][l-1]) for l in sorted(lines)])
 except (OSError,ValueError,TypeError,KeyError) as e:return fallback(type(e).__name__)
 q=terms(query)
 if not q:return fallback('empty query')
 df=Counter()
 for a,b,ident,src in fields.values():df.update(a|b|ident|set().union(*src))
 weights={t:1+math.log((len(nodes)+1)/(v+1)) for t,v in df.items()}
 def meta(i):
  a,b,ident,src=fields[i]
  return math.fsum(weights.get(t,1)*((4 if t in a else 0)+(1 if t in b else 0)+(3 if t in ident else 0)) for t in sorted(q))
 def srcscore(i):
  a,b,ident,src=fields[i]
  return max((math.fsum(weights.get(t,1) for t in sorted(q&line))/math.sqrt(max(len(line),1)) for line in src),default=0)
 def ranks(fn):
  scores={i:fn(i) for i in nodes}
  return {i:k+1 for k,i in enumerate(sorted((i for i in nodes if scores[i]>0),key=lambda i:(-scores[i],i)))}
 mr=ranks(meta);sr=ranks(srcscore)
 def rel(i):return (1/(10+mr[i]) if i in mr else 0)+(1/(10+sr[i]) if i in sr else 0)
 ordered=[];covered=set()
 while len(ordered)<limit:
  candidates=[i for i in nodes if rel(i)>0 and i not in ordered]
  if not candidates:break
  def priority(i):return rel(i)*(1-.5*len(refs[i]&covered)/max(1,len(refs[i])))
  selected=min(candidates,key=lambda i:(-priority(i),i))
  ordered.append(selected);covered.update(refs[selected])
 if not ordered:return fallback('no matching source-backed label')
 def row(i):
  n=nodes[i]
  return {'label':n.get('label'),'source_file':source_names[i],'source_location':n.get('source_location'),'read_actual_source':True}
 out=[];emitted=set(ordered)
 for i in ordered:
  neighbors={}
  for edge in links:
   a,b=edge.get('source'),edge.get('target');other=b if a==i else a if b==i else None
   if other in nodes and other!=i and other not in emitted:
    pair=(edge.get('relation'),edge.get('confidence','UNKNOWN'))
    if other not in neighbors or tuple(map(str,pair))<tuple(map(str,neighbors[other])):neighbors[other]=pair
  related=[]
  for j in sorted(neighbors,key=lambda j:(-rel(j),j))[:3]:
   relation,confidence=neighbors[j];emitted.add(j)
   related.append({**row(j),'relation':relation,'confidence':confidence})
  out.append({**row(i),'related':related})
 return {'status':'VERIFIED_FILES_LOOKUP','note':'hash agreement is not proof of graph correctness; verify actual source lines','matches':out}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('query');p.add_argument('--limit',type=int,default=5,choices=range(1,11));a=p.parse_args();print(json.dumps(lookup(ROOT/'docs',a.query,a.limit),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
