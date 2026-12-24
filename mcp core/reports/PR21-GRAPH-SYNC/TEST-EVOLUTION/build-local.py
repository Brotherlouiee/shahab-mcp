#!/usr/bin/env python3
"""Build a native Graphify graph from the two exact mother documents.
Prior audited extraction is revalidated against old source, never old graph as extraction input.
The previous graph is used only as a regression comparator.
"""
import argparse, collections, copy, hashlib, importlib.metadata, importlib.util
import json, pathlib, re, shutil, subprocess
P="BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md"
L="SHAHAB_MCP_ENGINEERING_LESSONS.md"
DOCS=(P,L)
OLD="7105e882e6127802f1c0766b9a7cae7e9ad8170c"
SOURCE="6547b98deef6bce23d355d8e974d6199b35746ea"
INPUT_HASH={P:"f2922d8924935d6dff0ba1a854461c15442ab55e65d6cbcd26169b153aca80e6",L:"ee627c5bd164993a5099a23d76bfefe60839abfeff106fe7828a9d314f765bae"}
PREFIX="docs_bank_public_mcp_development_playbook_quality_"
EVIDENCE="reports/PR21-GRAPH-SYNC/TEST-EVOLUTION"
NAMES=("Graphify_MCP_Documents_Graph.json","Graphify_MCP_Documents_Graph.md","Graphify_MCP_Documents_Graph.manifest.json")
# Host-agent semantic extraction of all substantive added paragraphs, with source locators.
NEW=[
 ("test_evolution_purpose",P,235,"مهندسی تکاملی آزمون‌ها — test evolution scope","هدف افزایش قدرت کشف نقص و پوشش معتبر است؛ توسعه آزمون در چارچوب Q01–Q09، نه گیت موازی یا تغییر دامنه."),
 ("test_behavior_coherence",P,237,"انسجام معنایی و عدم تناقض آزمون‌ها — test coherence","شرایط، نسخه و سیاست یکسان نباید انتظار متضاد داشته باشند؛ تفاوت شرایط تناقض نیست؛ مرجع مستقل و Q07، ادامه کار مستقل."),
 ("test_valid_replacement",P,239,"جانشینی و تجمیع معتبر آزمون — test supersession","جانشینی کامل یا جزئی با حفظ پوشش و قدرت کشف نقص مرتبط، استقلال oracle، تشخیص شکست و سطح اثبات؛ نه صرف تعداد assertion یا CI."),
 ("test_accumulated_knowledge",P,239,"دانش انباشتی آزمون‌ها — cumulative test knowledge","تاریخچه و تعهد پوشش رفتار معتبر حفظ می‌شود، نه اجرای ابدی تابع؛ نتیجه جانشین را PASS اجرای اصل گزارش نکن؛ معیار منسوخ با Q07."),
 ("test_sustainable_capacity",P,241,"پایداری اجرایی و اقتصادی آزمون — sustainable test capacity","زمان، منابع و ظرفیت واقعی سیستم و مالک؛ ابتدا بهینه‌سازی اجرا و افزونگی؛ عدم حذف کنترل امنیت و پوشش معتبر."),
 ("test_execution_lanes",P,243,"تفکیک هدف و سطح اثبات آزمون — evidence-aware execution","رگرسیون محصول، Wheel، کنترل تاریخی/هارنس، پذیرش مستقل؛ انتخاب متأثر و reuse شاهد نامتأثر؛ عدم خلط import یا OS و عدم live بدون مجوز."),
 ("test_lightweight_traceability",P,245,"ردیابی سبک و بازنگری نظام آزمون — lean test traceability","ماتریس، ledger و Git موجود؛ بدون درصد یا سقف ثابت، سامانه و گیت موازی؛ Graphify در نقطه یکپارچه‌سازی، نه شرط هر تغییر."),
 ("test_p03_boundary",P,247,"مرز اجرای سیاست در P03 — frozen mission boundary","۳۵۷ رخداد و ۳۵۵ شناسه از پنج مجموعه منتخب، نه شمار دائمی؛ ۱۴۷ شناسه تاریخی، ۱۶۵ الزام و ۳۶ خانواده و ۲۱ اقدام محفوظ؛ هیچ PASS یا مجوز خودکار."),
 ("test_p03_static_evidence",L,299,"درس P03: طبقه‌بندی ایستای رگرسیون — historical test audit","۹۵ مستقیم، ۸ آماده‌سازی، ۵ تطبیق، ۲۴ تاریخی، ۱۵ هارنس؛ فرزند ممکن است 0.2.6 یا سورس وارد کند؛ شمارش ایستا نه اجرای dev13."),
 ("test_p03_engineering_cause",L,301,"ریشه هزینه و شاهد نامعتبر آزمون — test evidence pitfalls","تعداد آزمون معیار کافی سلامت یا هزینه نیست؛ انباشت مکانیکی و تجمیع بی‌اثبات، شاهد نامعتبر می‌سازند؛ آزمون جامع لزوماً قوی‌تر نیست."),
 ("test_p03_general_lesson",L,303,"درس عمومی تکامل مجموعه فعال — regression suite engineering","دانش و پوشش معتبر حفظ، بهینه‌سازی اجرا و حل تعارض با Q07؛ ردیابی نسخه و لایه شاهد؛ پایداری بدون گیت و محدودیت عمومی."),
 ("test_p03_lesson_boundary",L,305,"حد شواهد درس P03 — test audit is not acceptance","نتیجه اصل، جانشین و عدم اجرا جدا؛ صرفه‌جویی احراز نشده؛ معیارهای جاری محفوظ؛ گراف قدیم تا ساخت واقعی تاریخی است.")
]
EDGES=[
 ("governance","defines","test_evolution_purpose",P,235),
 ("test_evolution_purpose","requires","test_behavior_coherence",P,237),
 ("q07_change_control","governs","test_behavior_coherence",P,237),
 ("q05_independent_oracle","supports","test_behavior_coherence",P,237),
 ("test_evolution_purpose","requires","test_valid_replacement",P,239),
 ("test_valid_replacement","preserves","test_accumulated_knowledge",P,239),
 ("q06_three_levels","governs","test_valid_replacement",P,239),
 ("q07_change_control","governs","test_valid_replacement",P,239),
 ("test_evolution_purpose","requires","test_sustainable_capacity",P,241),
 ("test_valid_replacement","supports","test_sustainable_capacity",P,241),
 ("test_execution_lanes","supports","test_sustainable_capacity",P,243),
 ("test_evolution_purpose","defines","test_execution_lanes",P,243),
 ("q09_no_arbitrary_limits","governs","test_execution_lanes",P,243),
 ("test_lightweight_traceability","supports","test_accumulated_knowledge",P,245),
 ("test_lightweight_traceability","supports","test_sustainable_capacity",P,245),
 ("test_p03_boundary","preserves","q02_frozen_criteria",P,247),
 ("test_p03_static_evidence","supports","test_p03_boundary",L,299),
 ("test_p03_static_evidence","motivates","test_execution_lanes",L,299),
 ("test_p03_engineering_cause","motivates","test_valid_replacement",L,301),
 ("test_p03_general_lesson","applies","test_evolution_purpose",L,303),
 ("test_p03_general_lesson","applies","test_behavior_coherence",L,303),
 ("test_p03_general_lesson","applies","test_sustainable_capacity",L,303),
 ("test_p03_lesson_boundary","reinforces","test_p03_boundary",L,305)
]
def req(ok,why):
    if not ok: raise ValueError(why)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(b): return hashlib.sha256(b).hexdigest()
def read(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def dump(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def locs(s):
    out=[]
    for part in str(s).split(","):
        a,_,b=part.partition("-")
        out.extend(range(int(a),int(b or a)+1))
    return sorted(set(out))
def compress(nums):
    a=sorted(set(nums)); req(bool(a),"empty locator")
    result=[]; start=last=a[0]
    for i in a[1:]:
        if i==last+1: last=i
        else:
            result.append(str(start) if start==last else f"{start}-{last}")
            start=last=i
    result.append(str(start) if start==last else f"{start}-{last}")
    return ",".join(result)
def mapped(n,i): return i+16 if n==P and i>=233 else i
def signature(e): return e["source"],e["relation"],e["target"]
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--repo",type=pathlib.Path,required=True)
    a.add_argument("--out",type=pathlib.Path,required=True)
    v=a.parse_args(); repo=v.repo.resolve(); out=v.out.resolve(); core=repo/"mcp core"; base=core/"docs"
    out.mkdir(parents=True,exist_ok=False); logs=out/"logs"; logs.mkdir()
    corpus=out/"corpus"/"docs"; corpus.mkdir(parents=True)
    prior=core/"reports/PR21-GRAPH-SYNC"
    prev=read(base/NAMES[2])
    req(importlib.metadata.version("graphifyy")=="0.9.124","wrong native engine")
    req(prev["source_commit"]==OLD,"unexpected previous source commit")
    for n,h in prev["outputs"].items(): req(sha(base/n)==h,"old output mismatch "+n)
    old_graph=read(base/NAMES[0])
    ex_path=prior/"R17/semantic-extraction.json"
    req(sha(ex_path)==prev["evidence"]["semantic-extraction.json"],"prior semantic extraction hash mismatch")
    ex=read(ex_path)
    old={}; current={}
    for n in DOCS:
        b=(repo.parent/"baseline"/n).read_bytes()
        cur=(base/n).read_bytes()
        req(digest(b)==prev["inputs"][n],"old source hash "+n)
        req(digest(cur)==INPUT_HASH[n] and (base/n).read_bytes()==cur,"current source hash "+n)
        old[n]=b.decode("utf-8").splitlines(); current[n]=cur.decode("utf-8").splitlines()
        shutil.copyfile(base/n,corpus/n)
    req(current[P][:232]+current[P][248:]==old[P],"unreviewed Playbook delta")
    req(len(current[L])==len(old[L])+10 and all(a==b for i,(a,b) in enumerate(zip(old[L],current[L]),1) if i!=3),"unreviewed Lessons delta")
    req("بازنگری ۱۵" in current[L][2],"metadata revision mismatch")
    prior_nodes={n["id"]:n["label"] for n in old_graph["nodes"]}
    req(prior_nodes=={n["id"]:n["label"] for n in ex["nodes"]},"old extraction node mismatch")
    req(collections.Counter(map(signature,old_graph["links"]))==collections.Counter(map(signature,ex["edges"])),"old extraction relation mismatch")
    old_h={h["id"]:h["nodes"] for h in old_graph["hyperedges"]}
    req(old_h=={h["id"]:h["nodes"] for h in ex["hyperedges"]},"old hyperedge mismatch")
    witness_count=0; rebased_count=0
    def rebase(obj):
        nonlocal witness_count,rebased_count
        if isinstance(obj,list):
            for x in obj: rebase(x)
            return
        if not isinstance(obj,dict): return
        if "source_file" in obj and "source_location" in obj:
            n=pathlib.PurePosixPath(obj["source_file"]).name
            req(n in old,"unknown source "+n)
            nums=locs(obj["source_location"])
            req(all(1<=i<=len(old[n]) for i in nums),"old locator out of bounds")
            for i in nums:
                if not(n==L and i==3): req(old[n][i-1]==current[n][mapped(n,i)-1],"source locator witness changed")
            newnums=[mapped(n,i) for i in nums]
            if newnums!=nums:
                obj["source_location"]=compress(newnums); rebased_count+=1
            if "line_numbers" in obj: obj["line_numbers"]=[mapped(n,i) for i in obj["line_numbers"]]
            for w in obj.get("exact_source_text",[]):
                i=w["line"]; req(w["text"]==old[n][i-1],"prior exact witness mismatch")
                w["line"]=mapped(n,i); w["text"]=current[n][w["line"]-1]; witness_count+=1
            if "source_change_review" in obj:
                obj["source_change_review"]={str(mapped(n,int(i))):v for i,v in obj["source_change_review"].items()}
            if n==L and 3 in nums and "exact_source_text" in obj:
                obj.setdefault("source_change_review",{})["3"]="Revision metadata only; operative knowledge preserved."
        for k,x in obj.items():
            if k not in ("exact_source_text","line_numbers","source_change_review"): rebase(x)
    rebase(ex)
    req(witness_count==1838,"historical witness count changed")
    def witness(n,i):
        return {"source_file":"docs/"+n,"source_location":str(i),"line_numbers":[i],"exact_source_text":[{"line":i,"text":current[n][i-1]}]}
    newloc={(n,i) for _,n,i,_,_ in NEW}
    for n,indices in [(P,range(233,249)),(L,range(296,306))]:
        for i in indices:
            s=current[n][i-1] if i<=len(current[n]) else ""
            req(not s.strip() or s.startswith("#") or (n,i) in newloc,"unmapped substantive source line "+n+":"+str(i))
    for k,n,i,label,why in NEW:
        ev=witness(n,i); req(bool(current[n][i-1].strip()),"empty new witness")
        ex["nodes"].append({"id":PREFIX+k,"label":label,"file_type":"concept","source_file":ev["source_file"],"source_location":str(i),"rationale":why,"source_evidence":[ev],"_origin":"semantic"})
    for a,r,b,n,i in EDGES:
        source,target=PREFIX+a,PREFIX+b
        ex["edges"].append({"source":source,"target":target,"relation":r,"confidence":"EXTRACTED","confidence_score":1.0,"weight":1.0,"source_file":"docs/"+n,"source_location":str(i),"_origin":"semantic","relation_evidence":{"claim_status":"EXTRACTED","source_file":"docs/"+n,"source_location":str(i),"proposition":source+" --"+r+"--> "+target}})
    ex["coverage"]={"docs/"+n:len(current[n]) for n in DOCS}
    ids={n["id"] for n in ex["nodes"]}; sigs=collections.Counter(map(signature,ex["edges"]))
    req(len(ids)==len(ex["nodes"]) and all(v==1 for v in sigs.values()),"duplicates")
    req(all(a in ids and b in ids and a!=b for a,_,b in sigs),"invalid endpoint")
    dump(out/"semantic-extraction.json",ex)
    dump(out/"source-delta-audit.json",{"source_commit":SOURCE,"previous_source_commit":OLD,"source_hashes":INPUT_HASH,"historical_witnesses_revalidated":witness_count,"rebased_source_objects":rebased_count,"playbook_inserted_lines":[233,248],"lessons_metadata_line":3,"lessons_appended_lines":[296,305],"new_claims":NEW,"new_relations":EDGES,"prior_graph_used_as_extraction_input":False})
    from graphify.build import build_from_json
    from graphify.cluster import cluster,score_all
    from graphify.export import to_json
    native=copy.deepcopy(ex)
    for obj in native["nodes"]+native["edges"]+native["hyperedges"]:
        obj["source_file"]=str(out/"corpus"/obj["source_file"])
        for ev in obj.get("source_evidence",[]):
            ev.pop("exact_source_text",None); ev.pop("line_numbers",None)
    native["coverage"]={str(out/"corpus"/k):v for k,v in native["coverage"].items()}
    graph=build_from_json(native,root=str(out/"corpus"),directed=True,dedup=False)
    req(set(graph.nodes)==ids,"native build lost IDs")
    communities=cluster(graph)
    graph_path=out/NAMES[0]
    req(to_json(graph,communities,str(graph_path),original_links=copy.deepcopy(ex["edges"]),community_labels={k:"Community "+str(k) for k in communities}),"native export failed")
    g=read(graph_path)
    req(g["directed"] is True and {n["id"] for n in g["nodes"]}==ids and collections.Counter(map(signature,g["links"]))==sigs,"export topology mismatch")
    req(old_h=={h["id"]:h["nodes"] for h in g["hyperedges"]},"hyperedges lost")
    req(all(n["label"]==prior_nodes[n["id"]] for n in g["nodes"] if n["id"] in prior_nodes),"historical labels changed")
    req(all(n.get("community") is not None for n in g["nodes"]),"unassigned node")
    req(all(n["source_file"] in ("docs/"+P,"docs/"+L) for n in g["nodes"]),"nonportable source")
    md=out/NAMES[1]
    parts=["# گراف دانش اسناد توسعه MCP شهاب — تکامل نظام آزمون‌ها\n","استخراج از دو سند مادر دقیق، با حفظ دانش تاریخی و ساخت بومی Graphify.\n"]
    for title,obj in [("Graph metadata",{k:v for k,v in g.items() if k not in ("nodes","links","hyperedges")}),("Nodes",g["nodes"]),("Directed Relations",g["links"]),("Hyperedges",g["hyperedges"])]:
        body=json.dumps(obj,ensure_ascii=False,indent=2)
        fence=chr(96)*max(3,1+max((len(x) for x in re.findall(r"\x60+",body)),default=0))
        parts.append("## "+title+"\n\n"+fence+"json\n"+body+"\n"+fence+"\n")
        req(json.loads(body)==obj,"MD parity")
    md.write_text("\n".join(parts),encoding="utf-8")
    def cli(args,name):
        p=subprocess.run(["graphify",*args],capture_output=True,check=False)
        (logs/name).write_bytes(p.stdout+b"\n"+p.stderr)
        req(p.returncode==0,"CLI failed: "+name)
        return p.stdout.decode("utf-8",errors="replace")
    req("0.9.124" in cli(["--version"],"version.txt"),"CLI version")
    cli(["diagnose","multigraph","--graph",str(graph_path),"--json","--directed"],"diagnose.json")
    for key,n,line,label,_ in NEW:
        response=cli(["query",label,"--graph",str(graph_path),"--depth","1","--budget","3000","--no-tests"],"query-"+key+".txt")
        req(label in response,"native query did not retrieve "+key)
    # Native retrieval check of the prior R17 additions, with unchanged labels.
    r17=[n for n in old_graph["nodes"] if n["id"].startswith(PREFIX+"r17_")]
    req(len(r17)==17,"previous R17 query inventory mismatch")
    for n in r17:
        response=cli(["query",n["label"],"--graph",str(graph_path),"--depth","1","--budget","3000","--no-tests"],"prior-"+n["id"].split(PREFIX)[1]+".txt")
        req(n["label"] in response,"prior native query gap "+n["id"])
    from graphify.export import to_html
    to_html(graph,communities,str(out/"graph.html"))
    (logs/"export-html.txt").write_text("Native Graphify to_html API output\n",encoding="utf-8")
    req((out/"graph.html").is_file(),"native HTML absent")
    manifest={"manifest_version":4,"status":"NATIVE_BUILD_PENDING_RETRIEVAL","graphify_version":"0.9.124","graphify_executable":"graphify","graphify_command":"graphify diagnose multigraph --graph Graphify_MCP_Documents_Graph.json --json --directed","source_commit":SOURCE,"generation_method":"Revalidated source-backed prior extraction and host-agent semantic delta, actual native Graphify build and CLI","inputs":INPUT_HASH,"outputs":{p.name:sha(p) for p in (graph_path,md)},"source_metadata":{n:{"sha256":INPUT_HASH[n],"lines":len(current[n]),"size_bytes":(base/n).stat().st_size} for n in DOCS},"graph_counts":{"nodes":len(ids),"directed_edges":len(g["links"]),"hyperedges":len(g["hyperedges"]),"directed_unique_endpoint_pairs":len({(e["source"],e["target"]) for e in g["links"]}),"unassigned_nodes":0,"assigned_communities":len(communities)},"preservation":{"all_previous_node_ids":True,"all_previous_directed_relation_signatures":True,"all_previous_hyperedge_members":True,"all_previous_labels":True,"prior_graph_used_as_extraction_input":False},"cohesion":score_all(graph,communities),"acceptance":{"native_build":"PASS","cli_new_claim_queries":[len(NEW),len(NEW)],"prior_r17_cli_queries":[17,17],"historical_retrieval_regression":"NOT_RUN","owner_review":"PENDING"},"evidence_root":EVIDENCE,"evidence":{}}
    dump(out/NAMES[2],manifest)
    for n in NAMES: shutil.copyfile(out/n,corpus/n)
    # Reuse the frozen questions/essential IDs and historical expected source anchors, rebased mechanically.
    spec=importlib.util.spec_from_file_location("lookup",core/"scripts/lookup_knowledge.py")
    lookup=importlib.util.module_from_spec(spec); spec.loader.exec_module(lookup)
    historical=read(prior/"logs/historical-retrieval.json")
    previous_rows={r["id"]:r for r in historical["rows"]}
    oracle=read(core/"reports/TASK-4.1-P4-REMAINING-STATUS/graph-audit/retrieval-oracle-current.json")
    req(len(oracle["cases"])==46,"frozen historical query inventory")
    idx=collections.defaultdict(list)
    for n in g["nodes"]: idx[(n["label"],pathlib.PurePosixPath(n["source_file"]).name,n["source_location"])].append(n["id"])
    results=[]
    for c in oracle["cases"]:
        expected={(n,mapped(n,i)) for n,i in previous_rows[c["id"]]["expected_anchors"]}
        essential=set(c["essential_node_ids"]); answer=lookup.lookup(corpus,c["question"])
        req(answer.get("status")=="VERIFIED_FILES_LOOKUP","historical lookup fallback "+str(answer.get("reason")))
        anchors,hits=set(),set()
        for match in answer.get("matches",[]):
            for m in [match,*match.get("related",[])]:
                n=m["source_file"]; anchors.update((n,i) for i in lookup.locs(m["source_location"],len(current[n])))
                choices=idx[(m["label"],n,m["source_location"])]
                if len(choices)==1: hits.update(choices)
        results.append({"id":c["id"],"missing_anchors":sorted(expected-anchors),"missing_nodes":sorted(essential-hits),"pass":expected<=anchors and essential<=hits})
    dump(logs/"historical-retrieval.json",results)
    passed=sum(r["pass"] for r in results)
    manifest["acceptance"]["historical_retrieval_regression"]=[passed,len(results)]
    manifest["evidence"]={str(p.relative_to(out)):sha(p) for p in [out/"semantic-extraction.json",out/"source-delta-audit.json",out/"graph.html",*sorted(logs.iterdir())]}
    manifest["status"]="NATIVE_BUILD_AND_RETRIEVAL_PASS; OWNER_REVIEW_PENDING" if passed==len(results) else "HISTORICAL_RETRIEVAL_REGRESSION"
    dump(out/NAMES[2],manifest)
    print(json.dumps({"status":manifest["status"],"counts":manifest["graph_counts"],"acceptance":manifest["acceptance"],"gaps":[r for r in results if not r["pass"]]},ensure_ascii=False))
    req(passed==len(results),"historical retrieval regression")
if __name__=="__main__": main()
