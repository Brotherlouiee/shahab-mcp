#!/usr/bin/env python3
"""Deterministic directed traversal for the Graphify semantic relation sidecar."""
import argparse, json, collections

def find_path(graph, semmap, start, goal):
    known={n['id'] for n in graph['nodes']}
    if start not in known or goal not in known: return None
    adj=collections.defaultdict(list)
    edge_by_id={e['edge_id']:e for e in semmap['relations']}
    for e in semmap['relations']:
        adj[e['source']].append((e['target'],e,False))
        if e['direction']=='symmetric_conceptual_relation': adj[e['target']].append((e['source'],e,True))
    q=collections.deque([start]); prev={start:None}
    while q:
        u=q.popleft()
        if u==goal:break
        for v,e,reverse in adj[u]:
            if v not in prev: prev[v]=(u,e,reverse);q.append(v)
    if goal not in prev:return None
    nodes=[goal]; links=[]; cur=goal
    while cur!=start:
        u,e,rev=prev[cur];links.append({'edge_id':e['edge_id'],'source':u,'target':cur,'semantic_relation':e['semantic_relation'],'traversal_reversed':rev,'claim_status':e['claim_status'],'evidence':e['evidence']});nodes.append(u);cur=u
    return {'nodes':list(reversed(nodes)),'edges':list(reversed(links))}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--graph',required=True);p.add_argument('--map',required=True);p.add_argument('--start',required=True);p.add_argument('--goal',required=True);a=p.parse_args()
    g=json.load(open(a.graph,encoding='utf-8'));m=json.load(open(a.map,encoding='utf-8'))
    ans=find_path(g,m,a.start,a.goal);print(json.dumps(ans,ensure_ascii=False,indent=2));raise SystemExit(0 if ans else 4)
