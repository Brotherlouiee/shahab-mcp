#!/usr/bin/env python3
"""R17 semantic delta: build through real Graphify from two current mother documents.

The prior *audited semantic extraction*, not the previous graph, is reused only
after exact source revalidation. The old graph is solely a preservation comparator.
Run in a fresh checkout with graphifyy==0.9.124 and the actual graphify CLI.
"""
import argparse
import collections
import copy
import hashlib
import importlib.metadata
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess

P = "BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md"
L = "SHAHAB_MCP_ENGINEERING_LESSONS.md"
DOCS = (P, L)
OLD = "4a5dedfb5a7bbd33d22e288c6385f5bdddee552c"
PREFIX = "docs_bank_public_mcp_development_playbook_quality_"
LP = "docs_shahab_mcp_engineering_lessons_pr20_"
CHANGED = {P: {3, 138, 140, 142, 154, 160, 175, 177}, L: {3, 220, 222}}
REVIEWS = {
    P: {3: "Version metadata only", 138: "Roles retained; executor implements new tests; designer audits own criteria",
        140: "Independent specifications frozen before development; executable delivery deferred",
        142: "Frozen criteria and old tests protected; executor writes new tests against criteria",
        154: "Prior no-arbitrary-limits retained and extended to designer and reviewer",
        160: "Scope and proportional evidence retained; new test implementation reviewed at delivery",
        175: "Prior mutation semantics retained; versions 3/4 extend historical v2",
        177: "V2 historical; v3 deferred execution; v4 current with explicit validity-audit gate"},
    L: {3: "Version metadata only", 220: "Independent design frozen; executor writes new executable tests; prior cookie and budget lessons retained",
        222: "Role assignment clarified; historical limits of evidence unchanged"}}

# Independent host-agent semantic extraction from the actual new paragraphs.
# The locators are verified before any graph is produced.
NEW = [
    ("r17_bilateral_governance", P, 284, "تضمین کیفیت دوطرفه R17 — bidirectional quality governance",
     "همه قابلیت‌ها و خود معیار و verifier؛ بسط Q01–Q09، نه سامانه موازی؛ امنیت و تاریخچه محفوظ."),
    ("r17_criterion_validity", P, 286, "اعتبارسنجی خود معیار پیش از freeze — criterion validity",
     "تعریف دامنه معتبر/نامعتبر از مرجع مستقل؛ تفکیک صحت، امنیت، مجوز، ظرفیت؛ دلیل ضرورت رد پیش از pin."),
    ("r17_restriction_inventory", P, 288, "دفتر قیود مؤثر در قرارداد — restriction inventory",
     "همه محدودیت‌های طراحی و مسیر واقعی با شناسه، اثر، مرجع، دلیل، مرز و آزمون؛ قید کشف‌نشده یا بی‌دلیل مانع PASS."),
    ("r17_budget_capacity", P, 288, "تفکیک بودجه، default، ظرفیت و قید محصول — resource limits",
     "حد اجرای مصوب، safe default، ظرفیت واقعی و محدودیت عمومی جدا؛ مصرف و backpressure متناسب؛ نه حد دلخواه و نه نامحدود."),
    ("r17_valid_direction", P, 290, "پذیرش رفتار معتبر ACCEPT_VALID — false rejection prevention",
     "آزمون معتبر، معادل، مرز، پروفایل متفاوت و تعامل طبق ریسک؛ دلیل مستقل برای عدم کاربرد."),
    ("r17_invalid_direction", P, 290, "رد رفتار نامعتبر REJECT_INVALID — false acceptance prevention",
     "رد ورودی نامعتبر یا نامجاز با oracle مستقل و کنترل امنیت؛ عدم کاربرد فقط دلیل مصوب."),
    ("r17_equivalence", P, 290, "هم‌ارزی معنایی و byte exact — representation fidelity",
     "بایت دقیق در صورت الزام واقعی قرارداد؛ تفاوت غایب/خالی و تکرار هم‌معنا/متعارض حفظ؛ نرمال‌سازی بدون پنهان‌کردن اختلاف."),
    ("r17_fixture_fidelity", P, 292, "وفاداری ساختاری fixture به شاهد — fixture fidelity",
     "ویژگی‌های مؤثر capture هنگام پالایش راز حفظ شوند؛ تفاوت عمدی مستند؛ داده مصنوعی جای live یا جامعیت نیست."),
    ("r17_mutation_both_directions", P, 294, "اثربخشی دوطرفه — false rejection and false acceptance mutation",
     "جهش افزودن منع زائد و جهش پذیرش نادرست، یا روش مستقل مصوب هر جهت؛ شکست assertion مرتبط؛ بدون تماس واقعی."),
    ("r17_l3_axes", P, 296, "هشت محور L3 در نسخه ۴ — criterion_validity and false_rejection",
     "شش محور تاریخی به‌اضافه دو محور جدید؛ شواهد مستقل هر قید و جهت؛ قید حل‌نشده مانع PASS."),
    ("r17_holistic_correction", P, 298, "اصلاح جامع خانواده محدودیت — holistic correction",
     "ممیزی همه مسیرهای مشترک، پروفایل، کدک، معیار، آزمون و نسخه متأثر؛ Q07 و pin جدید؛ یک مورد دلیل جامعیت نیست."),
    ("r17_cookie_example", P, 300, "نمونه تکرار HttpOnly بدون تعارض — cookie duplicate false rejection",
     "تکرار یکسان با تعارض امنیتی متفاوت؛ استاندارد و scope، Jar و هدر واقعی؛ dev12 و A10 مثال نه قاعده بانکی."),
    ("r17_v4_gate", P, 302, "قرارداد ماشینی نسخه ۴ — validity_audit",
     "فهرست رفتار، جهات، مرجع، قیود، روش اثربخشی، دو محور L3 و review؛ ماشین اثبات معنا نمی‌کند."),
    ("r17_dev12_evidence", L, 289, "درس dev12: توقف زنده در GET اول — observed evidence",
     "چهار کوکی، یک پذیرش، HttpOnly تکراری بدون تعارض؛ POST ارسال نشد؛ fixture آفلاین تکرار نداشت و A10 منع کلی داشت."),
    ("r17_frozen_wrong_criterion", L, 291, "freeze معیار معیوب — wrong criterion protected by green tests",
     "ثبات معیار دلیل صحت آن نیست؛ fixture ساده‌شده و CI سبز می‌توانند رد نادرست را پنهان کنند."),
    ("r17_general_lesson", L, 293, "درس عمومی ممیزی قیود — generalized restriction prevention",
     "مرجع مستقل، آزمون دوطرفه، جهش افزودن منع، حفظ شاهد، چند پروفایل و ترکیب متناسب؛ نه تضعیف امنیت."),
    ("r17_lesson_boundary", L, 295, "تفکیک اصلاح QA از پذیرش محصول — governance is not live acceptance",
     "ChatGPT طراحی/ممیزی، مالک تصویب، Codex اجرا؛ نسخه‌های تاریخی حفظ؛ verifier نه اثبات رفع همه نقص‌ها.")
]
EDGES = [
    ("governance", "defines", "r17_bilateral_governance", P, 284),
    ("r17_bilateral_governance", "requires", "r17_criterion_validity", P, 286),
    ("q02_frozen_criteria", "requires", "r17_criterion_validity", P, 286),
    ("q09_no_arbitrary_limits", "requires", "r17_restriction_inventory", P, 288),
    ("r17_restriction_inventory", "distinguishes", "r17_budget_capacity", P, 288),
    ("r17_bilateral_governance", "requires", "r17_valid_direction", P, 290),
    ("r17_bilateral_governance", "requires", "r17_invalid_direction", P, 290),
    ("r17_valid_direction", "requires", "r17_equivalence", P, 290),
    ("q05_independent_oracle", "requires", "r17_fixture_fidelity", P, 292),
    ("l3_effectiveness", "requires", "r17_mutation_both_directions", P, 294),
    ("r17_mutation_both_directions", "tests", "r17_valid_direction", P, 294),
    ("r17_mutation_both_directions", "tests", "r17_invalid_direction", P, 294),
    ("l3_adequacy", "requires", "r17_l3_axes", P, 296),
    ("r17_l3_axes", "requires", "r17_restriction_inventory", P, 296),
    ("r17_l3_axes", "requires", "r17_criterion_validity", P, 296),
    ("r17_holistic_correction", "change_requires", "q07_change_control", P, 298),
    ("r17_cookie_example", "illustrates", "r17_valid_direction", P, 300),
    ("machine_gate_trust_boundary", "enforces_structure_of", "r17_v4_gate", P, 302),
    ("r17_v4_gate", "requires", "r17_l3_axes", P, 302),
    ("r17_v4_gate", "requires", "r17_restriction_inventory", P, 302),
    ("r17_dev12_evidence", "illustrates", "r17_cookie_example", L, 289),
    ("r17_dev12_evidence", "supports", "r17_frozen_wrong_criterion", L, 291),
    ("r17_frozen_wrong_criterion", "addressed_by", "r17_criterion_validity", L, 293),
    ("r17_general_lesson", "requires", "r17_mutation_both_directions", L, 293),
    ("r17_general_lesson", "requires", "r17_holistic_correction", L, 293),
    ("r17_general_lesson", "qualified_by", "r17_lesson_boundary", L, 295)
]
RATIONAL = {
    "q01_roles": "مالک تصویب؛ ChatGPT طراحی مستقل و ممیزی خود معیار/سورس/آزمون؛ Codex پیاده‌سازی محصول و کد آزمون/runner جدید، اجرا و پیشنهاد، نه پذیرش.",
    "q02_frozen_criteria": "مشخصات مستقل رفتار، oracle، انتظار، assertion، شناسه و lane قبل از توسعه؛ فایل اجرایی تازه deferred؛ آزمون تاریخی منجمد، فایل نهایی با هش و ممیزی.",
    "independent_pins": "pin مستقل معیار و مراجع منجمد پیش از توسعه؛ هش فایل اجرایی جدید در نامزد نهایی؛ خودبازنویسی معیار و هش مجاز نیست.",
    "q03_no_test_weakening": "تعریف مصوب و آزمون مرجع تاریخی محافظت می‌شوند؛ مجری کد آزمون جدید را طبق مشخصات ثابت می‌نویسد؛ تغییر اثرگذار Q07.",
    "q09_no_arbitrary_limits": "منع قید تقلیلی بدون شاهد و مصوبه بر طراح، مجری و ممیز نیز حاکم است؛ ضمیمه R17، امنیت و دامنه مصوب محفوظ.",
    "l3_audit_standard": "تمام رفتارها و تعاملات، شش محور تاریخی؛ نسخه ۴ دو محور criterion_validity و false_rejection اضافه می‌کند؛ هیچ تعداد/ابزار ثابت عمومی.",
    "mutation_fault_contract": "مشخصات جهش و انتظار مستقل قبل از توسعه نسخه‌های ۳ و ۴، نسخه ۲ تاریخی؛ مسیرهای آزمون و runner نهایی محافظت شوند.",
    "contract_v2_effectiveness": "نسخه ۲ تاریخی و نسخه ۱ فقط preflight؛ نسخه ۳ deferred، نسخه ۴ جاری R17؛ verifier ساختار و شواهد، نه داور معنایی."
}

def req(ok, why):
    if not ok:
        raise ValueError(why)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def locs(value):
    out = []
    for item in value.split(","):
        a, _, b = item.partition("-")
        out.extend(range(int(a), int(b or a) + 1))
    return sorted(set(out))

def signature(e):
    return e["source"], e["relation"], e["target"]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--core", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    core, out = args.core.resolve(), args.out.resolve()
    repo = core.parent
    out.mkdir(parents=True, exist_ok=False)
    logs = out / "logs"
    logs.mkdir()
    prior = core / "reports/PR21-GRAPH-SYNC"
    base = core / "docs"
    previous = read(base / "Graphify_MCP_Documents_Graph.manifest.json")
    req(importlib.metadata.version("graphifyy") == "0.9.124", "Graphify version differs")
    for n, h in previous["outputs"].items():
        req(sha(base / n) == h, "old graph output changed: " + n)
    previous_graph = read(base / "Graphify_MCP_Documents_Graph.json")
    extraction_path = prior / "semantic-extraction.json"
    req(sha(extraction_path) == previous["extraction"]["extraction_sha256"], "prior extraction mismatch")
    extraction = read(extraction_path)
    old, current = {}, {}
    corpus = out / "corpus" / "docs"
    corpus.mkdir(parents=True)
    for n in DOCS:
        raw = subprocess.check_output(["git", "-C", str(repo), "show", OLD + ":mcp core/docs/" + n])
        req(hashlib.sha256(raw).hexdigest() == previous["inputs"][n], "old source mismatch: " + n)
        old[n] = raw.decode("utf-8").splitlines()
        current[n] = (base / n).read_text(encoding="utf-8").splitlines()
        req(len(current[n]) >= len(old[n]), "source deleted")
        actual = {i for i, (a, b) in enumerate(zip(old[n], current[n]), 1) if a != b}
        req(actual == CHANGED[n], "unreviewed source change: " + n + " " + str(actual))
        shutil.copyfile(base / n, corpus / n)
    def witness(n, nums):
        return {"source_file": "docs/" + n, "source_location": ",".join(map(str, nums)),
                "line_numbers": nums, "exact_source_text": [{"line": i, "text": current[n][i-1]} for i in nums]}
    affected = []
    for kind in ("nodes", "edges", "hyperedges"):
        for item in extraction[kind]:
            n = pathlib.PurePosixPath(item["source_file"]).name
            nums = locs(item["source_location"])
            req(all(1 <= i <= len(old[n]) for i in nums), "invalid historical locator")
            touched = set(nums) & CHANGED[n]
            for w in item.get("source_evidence", []):
                wn = pathlib.PurePosixPath(w["source_file"]).name
                for row in w.get("exact_source_text", []):
                    i = row["line"]
                    req(row["text"] == old[wn][i-1], "prior witness mismatch")
                    row["text"] = current[wn][i-1]
                for i in set(w.get("line_numbers", [])) & CHANGED[wn]:
                    w.setdefault("source_change_review", {})[str(i)] = REVIEWS[wn][i]
                    touched.add(i)
            if touched:
                ident = item.get("id") if kind != "edges" else " -- ".join(signature(item))
                affected.append({"kind": kind, "id": ident, "source": n, "changed_lines": sorted(touched)})
                if kind == "nodes" and item["id"].startswith(PREFIX):
                    key = item["id"][len(PREFIX):]
                    if key in RATIONAL:
                        item["rationale"] = RATIONAL[key]
                        if key == "contract_v2_effectiveness":
                            item["historical_claim_status"] = "HISTORICAL_ONLY"
    # Preserve the old labels and graph identifiers. New facts have new stable IDs.
    for key, n, line, label, rationale in NEW:
        ev = witness(n, [line])
        req(bool(current[n][line-1].strip()), "new empty claim anchor")
        extraction["nodes"].append({"id": PREFIX + key, "label": label, "file_type": "concept",
            "source_file": ev["source_file"], "source_location": str(line),
            "rationale": rationale, "source_evidence": [ev], "_origin": "semantic"})
    for a, rel, b, n, line in EDGES:
        source, target = PREFIX + a, PREFIX + b
        ev = witness(n, [line])
        extraction["edges"].append({"source": source, "target": target, "relation": rel,
            "confidence": "EXTRACTED", "confidence_score": 1.0, "weight": 1.0,
            "source_file": ev["source_file"], "source_location": str(line), "_origin": "semantic",
            "relation_evidence": {"claim_status": "EXTRACTED", "source_file": ev["source_file"],
                                  "source_location": str(line),
                                  "proposition": source + " --" + rel + "--> " + target}})
    refs = {(n, line) for _, n, line, _, _ in NEW}
    for n in DOCS:
        for i in range(len(old[n])+1, len(current[n])+1):
            line = current[n][i-1]
            req(not line.strip() or line.startswith("#") or (n, i) in refs,
                "unmapped new source claim: " + n + ":" + str(i))
    extraction["coverage"] = {"docs/" + n: len(current[n]) for n in DOCS}
    ids = {n["id"] for n in extraction["nodes"]}
    sigs = collections.Counter(map(signature, extraction["edges"]))
    req(len(ids) == len(extraction["nodes"]), "duplicate node ID")
    req(all(v == 1 for v in sigs.values()), "duplicate relation")
    req(all(e[0] in ids and e[2] in ids and e[0] != e[2] for e in sigs), "bad edge")
    oldids = {n["id"] for n in previous_graph["nodes"]}
    oldedges = collections.Counter(map(signature, previous_graph["links"]))
    req(oldids <= ids and not (oldedges - sigs), "prior knowledge loss")
    req({h["id"]: h["nodes"] for h in previous_graph["hyperedges"]} ==
        {h["id"]: h["nodes"] for h in extraction["hyperedges"]}, "historical hyperedges changed")
    dump(out / "semantic-extraction.json", extraction)
    dump(out / "source-delta-audit.json", {"baseline": OLD, "changed_source_review": REVIEWS,
        "affected_items": affected, "new_nodes": [x[0] for x in NEW], "new_edges": EDGES,
        "source_hashes": {n: sha(base / n) for n in DOCS}})
    from graphify.build import build_from_json
    from graphify.cluster import cluster, score_all
    from graphify.export import to_json
    native = copy.deepcopy(extraction)
    for obj in native["nodes"] + native["edges"] + native["hyperedges"]:
        obj["source_file"] = str(out / "corpus" / obj["source_file"])
        for ev in obj.get("source_evidence", []):
            ev.pop("exact_source_text", None)
            ev.pop("line_numbers", None)
    native["coverage"] = {str(out / "corpus" / k): v for k, v in native["coverage"].items()}
    graph = build_from_json(native, root=str(out / "corpus"), directed=True, dedup=False)
    req(set(graph.nodes) == ids, "native builder lost IDs")
    communities = cluster(graph)
    graph_path = out / "Graphify_MCP_Documents_Graph.json"
    # Keep exported evidence portable and omit verbatim source only from graph payload.
    edges = copy.deepcopy(extraction["edges"])
    req(to_json(graph, communities, str(graph_path), original_links=edges,
                community_labels={k: "Community " + str(k) for k in communities}), "native export failed")
    g = read(graph_path)
    req(g["directed"] is True and {n["id"] for n in g["nodes"]} == ids and
        collections.Counter(map(signature, g["links"])) == sigs, "native export changed topology")
    req({h["id"]: h["nodes"] for h in g["hyperedges"]} ==
        {h["id"]: h["nodes"] for h in extraction["hyperedges"]}, "native export changed hyperedges")
    req(all(n.get("community") is not None for n in g["nodes"]), "unassigned node")
    old_labels = {n["id"]: n["label"] for n in previous_graph["nodes"]}
    req(all(n["label"] == old_labels[n["id"]] for n in g["nodes"] if n["id"] in old_labels), "old label changed")
    md = out / "Graphify_MCP_Documents_Graph.md"
    parts = ["# گراف دانش اسناد توسعه MCP شهاب — R17\n",
             "استخراج معنایی از دو سند مادر؛ ساخت واقعی Graphify، بدون تغییر هویت دانش تاریخی.\n",
             "## Graph metadata\n\n" + chr(96)*3 + "json\n" +
             json.dumps({k:v for k,v in g.items() if k not in ("nodes","links","hyperedges")}, ensure_ascii=False, indent=2) + "\n" + chr(96)*3]
    for title, key in (("Nodes","nodes"), ("Directed Relations","links"), ("Hyperedges","hyperedges")):
        body = json.dumps(g[key], ensure_ascii=False, indent=2)
        fence = chr(96) * max(3, 1 + max((len(x) for x in re.findall(r"\x60+",body)), default=0))
        parts.append(f"## {title} ({len(g[key])})\n\n{fence}json\n{body}\n{fence}\n")
        req(json.loads(body) == g[key], "Markdown parity")
    md.write_text("\n".join(parts), encoding="utf-8")

    def cli(args, name):
        p = subprocess.run(["graphify", *args], capture_output=True, check=False)
        (logs / name).write_bytes(p.stdout + b"\n" + p.stderr)
        req(p.returncode == 0, "Graphify CLI failed: " + name)
        return p.stdout.decode("utf-8", errors="replace")
    cli(["--version"], "version.txt")
    cli(["diagnose","multigraph","--graph",str(graph_path),"--json","--directed"], "diagnose.json")
    for key, n, line, label, _ in NEW:
        response = cli(["query",label,"--graph",str(graph_path),"--depth","1","--budget","3000","--no-tests"],
                       "query-" + key + ".txt")
        req(label in response, "native query did not retrieve new claim: " + key)
    manifest_path = out / "Graphify_MCP_Documents_Graph.manifest.json"
    manifest = {"manifest_version": 4, "status": "NATIVE_BUILD_AND_NEW_RETRIEVAL_PASS; OWNER_REVIEW_PENDING",
        "graphify_version": "0.9.124", "graphify_executable": "graphify",
        "graphify_command": "graphify diagnose multigraph --graph Graphify_MCP_Documents_Graph.json --json --directed",
        "source_commit": subprocess.check_output(
            ["git","-C",str(repo),"rev-parse","HEAD"]).decode().strip(),
        "generation_method": "Independently authored source delta; revalidated prior semantic extraction; actual native Graphify build and CLI",
        "inputs": {n: sha(base/n) for n in DOCS}, "outputs": {p.name: sha(p) for p in (graph_path, md)},
        "source_metadata": {n: {"sha256": sha(base/n), "lines": len(current[n]),
                                "size_bytes": (base/n).stat().st_size} for n in DOCS},
        "graph_counts": {"nodes": len(ids), "directed_edges": len(g["links"]), "hyperedges": len(g["hyperedges"]),
                         "directed_unique_endpoint_pairs": len({(e["source"],e["target"]) for e in g["links"]}),
                         "unassigned_nodes": 0, "assigned_communities": len(communities)},
        "preservation": {"all_previous_node_ids": True, "all_previous_directed_relation_signatures": True,
                         "all_previous_hyperedge_members": True, "all_previous_labels": True,
                         "prior_graph_used_as_extraction_input": False},
        "cohesion": score_all(graph, communities),
        "acceptance": {"native_build": "PASS", "cli_new_claim_queries": [len(NEW),len(NEW)],
                       "historical_retrieval_regression": "NOT_RUN", "owner_review": "PENDING"},
        "evidence_root": "reports/PR21-GRAPH-SYNC/R17",
        "evidence": {}}
    dump(manifest_path, manifest)
    for p in (graph_path, md, manifest_path):
        shutil.copyfile(p, corpus / p.name)
    # Replay the exact old question set, expected anchors previously rebased to
    # the old graph's source, and independent essential node IDs. No new oracle.
    spec = importlib.util.spec_from_file_location("lookup", core / "scripts/lookup_knowledge.py")
    lookup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lookup)
    historical = read(prior / "logs/historical-retrieval.json")
    oracle = read(core / "reports/TASK-4.1-P4-REMAINING-STATUS/graph-audit/retrieval-oracle-current.json")
    previous_rows = {r["id"]: r for r in historical["rows"]}
    idx = collections.defaultdict(list)
    for n in g["nodes"]:
        idx[(n["label"], pathlib.PurePosixPath(n["source_file"]).name, n["source_location"])].append(n["id"])
    results = []
    for c in oracle["cases"]:
        expected = {tuple(x) for x in previous_rows[c["id"]]["expected_anchors"]}
        essential = set(c["essential_node_ids"])
        answer = lookup.lookup(corpus,c["question"])
        req(answer.get("status") == "VERIFIED_FILES_LOOKUP", "historical lookup fallback: " + str(answer.get("reason")))
        anchors, hits = set(), set()
        for match in answer.get("matches", []):
            for m in [match, *match.get("related",[])]:
                n = m["source_file"]
                anchors.update((n,i) for i in lookup.locs(m["source_location"],len(current[n])))
                choices = idx[(m["label"],n,m["source_location"])]
                if len(choices) == 1:
                    hits.update(choices)
        results.append({"id": c["id"], "missing_anchors": sorted(expected-anchors),
                        "missing_nodes": sorted(essential-hits), "pass": expected <= anchors and essential <= hits})
    dump(logs/"historical-retrieval.json", results)
    passed = sum(r["pass"] for r in results)
    manifest["acceptance"]["historical_retrieval_regression"] = [passed,len(results)]
    manifest["evidence"] = {str(p.relative_to(out)): sha(p) for p in
                            [out/"semantic-extraction.json", out/"source-delta-audit.json", *sorted(logs.iterdir())]}
    manifest["status"] = "NATIVE_BUILD_AND_RETRIEVAL_PASS; OWNER_REVIEW_PENDING" if passed == len(results) else "HISTORICAL_RETRIEVAL_REGRESSION"
    dump(manifest_path, manifest)
    if passed != len(results):
        print(json.dumps({"historical_gaps": [r for r in results if not r["pass"]]}, ensure_ascii=False))
    req(passed == len(results), "historical retrieval regression: " + str(passed) + "/" + str(len(results)))
    print(json.dumps({"status": manifest["status"], "counts": manifest["graph_counts"],
                      "acceptance": manifest["acceptance"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
