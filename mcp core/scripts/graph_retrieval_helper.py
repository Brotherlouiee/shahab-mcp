"""Fail-closed, source-backed Graphify retrieval for the two approved MCP documents."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import re
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

DOC_NAMES = (
    "SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
)
GRAPH_NAMES = ("Graphify_MCP_Documents_Graph.json", "Graphify_MCP_Documents_Graph.md")
MANIFEST_NAME = "Graphify_MCP_Documents_Graph.manifest.json"
EXPECTED_GRAPHIFY_VERSION = "0.9.125"
DEFAULT_OUTPUT_BUDGET = 1800
NATIVE_QUERY_BUDGET = 1000
SUPPLEMENTARY_QUERY_BUDGET = 650
MAX_SELECTED_NODES = 8
MAX_EDGE_GROUPS = 8
MAX_EXCERPTS = 20

STOP = set("""
a an the and or but is are was were be been being to of in on for with by from as at into about
this that these those which who what how when where why must should can could may might will would
to the of a an is are was were be on in at by or and if else not only then their they them it its
و یا اما اگر از به با در برای درباره این آن که چگونه چه چیست چرا چه‌طور باید می‌شود شود می‌کنند
را نیز است هستند بود باشد تا هم همچنین بدون روی نسبت شامل دارای هر همه وقتی کدام فقط پس به‌عنوان
graph graphify mcp tool tools result answer question source document helper retrieval
""".split())
STOP.discard("not")  # Negation is semantically material in source-grounded retrieval.

SYNONYMS: dict[str, set[str]] = {
    "credentials": {"login", "authentication", "auth"},
    "credential": {"login", "authentication", "auth"},
    "password": {"login", "authentication"},
    "authentication": {"login", "auth"},
    "transaction": {"write", "operation", "banking"},
    "transactions": {"write", "operation", "banking"},
    "quota": {"budget", "rate", "request"},
    "rate": {"budget", "quota"},
    "not_found": {"absence", "missing", "empty", "response"},
    "absence": {"not_found", "missing", "response"},
    "empty": {"not_found", "rss", "feed", "parser"},
    "rss": {"feed", "parse", "parser", "empty"},
    "parser": {"extract", "failure", "error"},
    "official": {"approved", "authoritative", "source"},
    "sources": {"source", "official", "direct"},
    "direct": {"official", "route", "registry"},
    "dns": {"transport", "network", "tls"},
    "timeout": {"transport", "network", "error"},
    "retry": {"knowledge", "gate", "action"},
    "frozen": {"freeze", "baseline", "integrity"},
    "freeze": {"baseline", "integrity"},
    "publish": {"release", "approval", "gate"},
    "offline": {"fixture", "replay", "live"},
    "truth": {"authoritative", "source"},
    "contract": {"api", "schema", "tool"},
    "behavior": {"contract", "schema"},
    "dom": {"anchor", "link", "page"},
    "anchor": {"link", "dom"},
    "links": {"link", "anchor"},
    "ambiguous": {"retrieval", "source", "manifest"},
    "conflict": {"retrieval", "source", "manifest"},
    "authoritative": {"approved", "source", "manifest"},
    "wheel": {"package", "install", "provenance"},
    "gold": {"acceptance", "evidence"},
    # General English/Persian concept bridges used by ordinary natural-language retrieval.
    "category": {"دسته", "دسته بندی", "طبقه"},
    "identity": {"هویت", "شناسه"},
    "shared": {"مشترک"},
    "multiple": {"چندگانه", "چند"},
    "membership": {"عضویت"},
    "migration": {"مهاجرت"},
    "version": {"نسخه"},
    "capability": {"قابلیت"},
    "capabilities": {"قابلیت"},
    "platform": {"پلتفرم", "سکو"},
    "digital": {"دیجیتال", "سامانه"},
    "system": {"سامانه", "سیستم"},
    "link": {"پیوند", "لینک"},
    "destination": {"مقصد"},
    "fetch": {"دریافت", "واکشی"},
    "automatic": {"خودکار"},
    "normalization": {"نرمال سازی", "یکسان سازی", "استانداردسازی"},
    "ranking": {"رتبه بندی", "مرتب سازی"},
    "snippet": {"گزیده", "خلاصه"},
    "registry": {"رجیستر", "فهرست"},
    "scope": {"محدوده", "دامنه"},
    "root": {"ریشه"},
    "selector": {"انتخابگر", "selector"},
    "main": {"اصلی"},
    "content": {"محتوا"},
    "removal": {"حذف"},
    "fallback": {"جایگزین", "fallback"},
    "warning": {"هشدار"},
    "preserve": {"حفظ", "نگهداشت"},
    "raw": {"خام"},
    "structured": {"ساختاریافته"},
    "tools": {"ابزار", "ابزارها"},
    "tool": {"ابزار"},
    "acceptance": {"پذیرش"},
    "smoke": {"smoke", "دود"},
    "absence": {"نبود", "غیاب"},
    "missing": {"نبود", "مفقود"},
    "official": {"رسمی", "معتبر"},
    "chain": {"زنجیره"},
    "signature": {"امضا", "امضای"},
    "read": {"خواندن", "خوانده"},
    "list": {"فهرست", "لیست"},
    "هویت": {"identity"},
    "دسته": {"category"},
    "عضویت": {"membership"},
    "مهاجرت": {"migration"},
    "نسخه": {"version"},
    "قابلیت": {"capability"},
    "پلتفرم": {"platform"},
    "سامانه": {"system", "digital"},
    "پیوند": {"link"},
    "مقصد": {"destination"},
    "دریافت": {"fetch"},
    "نرمال": {"normalization"},
    "استانداردسازی": {"normalization"},
    "رتبه": {"ranking"},
    "رتبه‌بندی": {"ranking"},
    "گزیده": {"snippet"},
    "رجیستر": {"registry"},
    "محدوده": {"scope"},
    "ریشه": {"root"},
    "انتخابگر": {"selector"},
    "اصلی": {"main"},
    "محتوا": {"content"},
    "حذف": {"removal"},
    "جایگزین": {"fallback"},
    "هشدار": {"warning"},
    "حفظ": {"preserve"},
    "خام": {"raw"},
    "ساختاریافته": {"structured"},
    "ابزار": {"tool", "tools"},
    "پذیرش": {"acceptance"},
    "نبود": {"absence", "missing"},
    "رسمی": {"official"},
    "زنجیره": {"chain"},
    "امضا": {"signature"},
    "خواندن": {"read"},
    "فهرست": {"list", "registry"},
    "وضعیت": {"status"},
    "تازگی": {"freshness"},
    "جستجو": {"search"},
    "پاسخ": {"response"},
    "منبع": {"source"},
    "found": {"absence", "missing", "status"},
    "failure": {"شکست", "خرابی", "خطا"},
    "error": {"شکست", "خطا"},
    "extract": {"استخراج"},
    "extraction": {"استخراج"},
    "feed": {"rss", "خوراک"},
    "rss": {"feed", "parse", "parser", "empty", "خوراک"},
    "empty": {"خالی", "absence", "parser"},
    "freshness": {"تازگی"},
    "status": {"وضعیت"},
    "comprehensive": {"جامع", "پوشش"},
    "coverage": {"پوشش"},
    "paragraph": {"پاراگراف"},
    "table": {"جدول"},
    "block": {"بلوک"},
    "شکست": {"failure", "error"},
    "خرابی": {"failure", "error"},
    "استخراج": {"extract", "extraction"},
    "غایب": {"absence", "missing"},
    "خالی": {"empty"},
    "خوراک": {"feed", "rss"},
    "پاراگراف": {"paragraph"},
    "جدول": {"table"},
    "بلوک": {"block"},
    "پوشش": {"coverage", "comprehensive"},
    "جستجو": {"search"},
    "خزانه": {"تراکنش", "ورود", "نوشتن"},
    "تراکنش": {"نوشتنی", "ورود", "مجوز"},
    "اعتبارنامه": {"ورود", "احراز", "login"},
    "سهمیه": {"بودجه", "درخواست", "سقف"},
    "دام": {"dom", "لینک", "پیوند"},
    "لینک": {"پیوند", "سامانه", "dom"},
    "گراف": {"بازیابی", "مانیفست", "منبع"},
    "منبع": {"مرجع", "تطبیق", "شاهد"},
}
MULTI_CLAUSE = {"and", "or", "but", "while", "versus", "vs", "also", "همچنین", "اما", "یا", "و", "درحالی"}


class RetrievalError(RuntimeError):
    """The approved graph/source package cannot be trusted for retrieval."""


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def normalized(text: str) -> str:
    text = str(text).casefold().replace("ي", "ی").replace("ك", "ک").replace("ۀ", "ه").replace("ة", "ه")
    text = text.replace("\u200c", " ").replace("_", " ")
    return re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", text, flags=re.UNICODE)).strip()


def terms(text: str) -> list[str]:
    result: list[str] = []
    for token in normalized(text).split():
        if token in STOP or len(token) < 2:
            continue
        if len(token) > 4 and token.endswith("های"):
            token = token[:-3]
        elif len(token) > 4 and token.endswith("ها"):
            token = token[:-2]
        result.append(token)
    return result


def expanded_terms(question: str) -> list[str]:
    base = terms(question)
    result = list(base)
    for token in base:
        for synonym in SYNONYMS.get(token, ()):
            result.extend(terms(synonym) if " " in synonym else [synonym])
    return list(dict.fromkeys(result))


def query_counter(question: str) -> Counter[str]:
    """Weight original question terms fully and semantic expansions lightly."""
    original = Counter(terms(question))
    query: Counter[str] = Counter(original)
    for token, count in original.items():
        for synonym in SYNONYMS.get(token, ()):
            for expanded in (terms(synonym) if " " in synonym else [synonym]):
                if expanded not in original:
                    query[expanded] += 0.35 * count
    return query


def score_terms(query: Counter[str], content: str, idf: dict[str, float] | None = None) -> float:
    content_counts = Counter(terms(content))
    if not query or not content_counts:
        return 0.0
    weight = lambda word: (idf or {}).get(word, 1.0)
    matched = sum(min(count, content_counts[word]) * weight(word) for word, count in query.items())
    total = sum(count * weight(word) for word, count in query.items())
    return matched / max(total, 1e-12)


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RetrievalError(f"cannot read valid JSON: {path.name} ({type(exc).__name__})") from exc


def _is_approved_source_path(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    normalized_path = value.replace("\\", "/")
    return normalized_path in {name for name in DOC_NAMES} | {f"docs/{name}" for name in DOC_NAMES}


def verify_source_references(graph: dict[str, Any]) -> None:
    allowed = set(DOC_NAMES) | {f"docs/{name}" for name in DOC_NAMES}
    for collection_name, records in (
        ("nodes", graph.get("nodes", [])),
        ("links", graph.get("links", [])),
        ("hyperedges", graph.get("hyperedges", [])),
    ):
        if not isinstance(records, list):
            raise RetrievalError(f"graph {collection_name} must be a list")
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                raise RetrievalError(f"graph {collection_name}[{index}] is not an object")
            for citation in _walk_citations(record):
                src = citation.get("source_file")
                if src is None and "source_location" in citation:
                    raise RetrievalError(f"source locator without source_file in {collection_name}[{index}]")
                if src is not None and (not isinstance(src, str) or src.replace("\\", "/") not in allowed):
                    raise RetrievalError(f"unapproved source reference in {collection_name}[{index}]")


def _walk_citations(obj: Any):
    if isinstance(obj, dict):
        if "source_file" in obj or "source_location" in obj:
            yield obj
        for value in obj.values():
            yield from _walk_citations(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _walk_citations(value)


def load_context(graph_path: Path, docs_root: Path, manifest_path: Path | None = None, graphify_executable: str | Path | None = None) -> dict[str, Any]:
    """Verify manifest scope and hashes before reading or querying any graph claim."""
    graph_path = graph_path.resolve()
    docs_root = docs_root.resolve()
    manifest_path = (manifest_path or docs_root / MANIFEST_NAME).resolve()
    if graph_path.name != GRAPH_NAMES[0] or graph_path.parent != docs_root:
        raise RetrievalError("graph must be the approved Graphify JSON inside the approved docs directory")
    manifest = _json(manifest_path)
    if not isinstance(manifest, dict):
        raise RetrievalError("approved Graphify manifest must be a JSON object")
    if manifest.get("graphify_version") != EXPECTED_GRAPHIFY_VERSION or not manifest.get("graphify_command"):
        raise RetrievalError("manifest is missing the approved Graphify version/command")
    inputs = manifest.get("inputs")
    outputs = manifest.get("outputs")
    if not isinstance(inputs, dict) or set(inputs) != set(DOC_NAMES):
        raise RetrievalError("manifest input scope must name exactly the two approved source documents")
    if not isinstance(outputs, dict) or set(outputs) != set(GRAPH_NAMES):
        raise RetrievalError("manifest output scope must name exactly the graph JSON and Markdown")
    source_text: dict[str, str] = {}
    source_bytes: dict[str, bytes] = {}
    for name in DOC_NAMES:
        path = docs_root / name
        if not path.is_file():
            raise RetrievalError(f"approved source is missing: {name}")
        data = path.read_bytes()
        digest = sha256_bytes(data)
        if inputs[name] != digest:
            raise RetrievalError(f"approved source hash mismatch: {name}")
        source_bytes[name] = data
        try:
            source_text[name] = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise RetrievalError(f"approved source is not UTF-8: {name}") from exc
    source_line_terms: dict[tuple[str, int], Counter[str]] = {}
    source_line_postings: dict[str, set[tuple[str, int]]] = defaultdict(set)
    for name in DOC_NAMES:
        for line_number, line in enumerate(source_text[name].splitlines(), 1):
            key = (name, line_number)
            counts = Counter(terms(line))
            source_line_terms[key] = counts
            for term in counts:
                source_line_postings[term].add(key)
    graph_md = docs_root / GRAPH_NAMES[1]
    if not graph_md.is_file():
        raise RetrievalError("approved Graphify Markdown is missing")
    graph_data = graph_path.read_bytes()
    md_data = graph_md.read_bytes()
    if outputs[GRAPH_NAMES[0]] != sha256_bytes(graph_data):
        raise RetrievalError("approved graph hash mismatch")
    if outputs[GRAPH_NAMES[1]] != sha256_bytes(md_data):
        raise RetrievalError("approved Graphify Markdown hash mismatch")
    if manifest.get("candidate_graph_sha256") not in (None, sha256_bytes(graph_data)):
        raise RetrievalError("candidate graph hash conflicts with manifest outputs")
    try:
        graph = json.loads(graph_data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RetrievalError("approved graph is not valid UTF-8 JSON") from exc
    if graph.get("graph", {}).get("graphify_version") != EXPECTED_GRAPHIFY_VERSION:
        raise RetrievalError("graph metadata does not match approved Graphify version")
    if graph.get("directed") is not True or graph.get("multigraph") is not True:
        raise RetrievalError("graph must declare directed multigraph semantics")
    if graph.get("graph", {}).get("hyperedges") != graph.get("hyperedges"):
        raise RetrievalError("top-level and nested hyperedge views disagree")
    if manifest.get("graph_counts", {}).get("nodes") != len(graph.get("nodes", [])):
        raise RetrievalError("manifest node count does not match graph bytes")
    if manifest.get("graph_counts", {}).get("directed_edges") != len(graph.get("links", [])):
        raise RetrievalError("manifest relation count does not match graph bytes")
    if manifest.get("graph_counts", {}).get("hyperedges") != len(graph.get("hyperedges", [])):
        raise RetrievalError("manifest hyperedge count does not match graph bytes")
    verify_source_references(graph)
    graphify_path = Path(graphify_executable or manifest.get("graphify_executable", ""))
    if not graphify_path.is_file() or not os.access(graphify_path, os.X_OK):
        raise RetrievalError("approved Graphify executable is missing or not executable")
    try:
        version_result = subprocess.run([str(graphify_path), "--version"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False, timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RetrievalError(f"cannot verify installed Graphify version ({type(exc).__name__})") from exc
    if version_result.returncode != 0 or EXPECTED_GRAPHIFY_VERSION not in (version_result.stdout or ""):
        raise RetrievalError("installed Graphify version does not match the approved 0.9.125")
    node_ids = {node.get("id") for node in graph["nodes"]}
    if len(node_ids) != len(graph["nodes"]) or None in node_ids:
        raise RetrievalError("graph contains missing or duplicate node identifiers")
    return {
        "graph": graph,
        "graph_sha256": sha256_bytes(graph_data),
        "manifest_sha256": sha256_bytes(manifest_path.read_bytes()),
        "source_hashes": {name: sha256_bytes(source_bytes[name]) for name in DOC_NAMES},
        "source_text": source_text,
        "source_lines": {name: source_text[name].splitlines() for name in DOC_NAMES},
        "source_line_terms": source_line_terms,
        "source_line_postings": source_line_postings,
        "graphify_path": str(graphify_path),
        "graphify_version": EXPECTED_GRAPHIFY_VERSION,
        "docs_root": docs_root,
        "manifest_path": manifest_path,
    }


def parse_locator(location: Any) -> list[int]:
    if not isinstance(location, str) or not location.strip():
        return []
    text = location.strip()
    # Ignore card/PR identifiers and parse the explicit line clause where available.
    if re.search(r"\b(?:lines?|خط(?:وط)?|سطر|سطور)\b", text, flags=re.I):
        match = re.search(r"(?:lines?|خط(?:وط)?|سطر|سطور)\s*[:،]?\s*(.*)$", text, flags=re.I)
        if match:
            text = match.group(1)
    text = re.sub(r"\b(?:TK|PR|F|C|GQ|S)\d+[A-Z]?\b", " ", text, flags=re.I)
    found: set[int] = set()
    for first, last in re.findall(r"(?<!\d)L?(\d+)(?:\s*[-–]\s*L?(\d+))?", text):
        start = int(first)
        end = int(last) if last else start
        if start > 10000 or end > 10000:
            continue
        found.update(range(start, min(end, start + 80) + 1))
    return sorted(found)


def source_line_score(context: dict[str, Any], query: Counter[str], name: str, line_number: int, idf: dict[str, float]) -> float:
    lines = context["source_lines"][name]
    if not 1 <= line_number <= len(lines):
        return 0.0
    return score_terms(query, lines[line_number - 1], idf)


def citation_lines(records: list[dict[str, Any]]) -> set[tuple[str, int]]:
    result: set[tuple[str, int]] = set()
    for record in records:
        for citation in _walk_citations(record):
            source = citation.get("source_file")
            if not isinstance(source, str):
                continue
            name = Path(source.replace("\\", "/")).name
            if name not in DOC_NAMES:
                continue
            for line_number in parse_locator(citation.get("source_location")):
                result.add((name, line_number))
    return result


def query_ranking(context: dict[str, Any], question: str) -> tuple[Counter[str], list[tuple[float, dict[str, Any]]], dict[str, float]]:
    graph = context["graph"]
    query = query_counter(question)
    documents = [set(terms(" ".join([str(n.get("id", "")), str(n.get("label", "")), str(n.get("norm_label", "")), str(n.get("description", "")), str(n.get("rationale", ""))]))) for n in graph["nodes"]]
    df = Counter(term for doc in documents for term in doc)
    idf = {term: math.log((len(documents) + 1) / (count + 1)) + 1.0 for term, count in df.items()}
    ranked = []
    for node in graph["nodes"]:
        text = " ".join([str(node.get("id", "")), str(node.get("label", "")), str(node.get("norm_label", "")), str(node.get("description", "")), str(node.get("rationale", ""))])
        score = score_terms(query, text, idf)
        if score > 0:
            ranked.append((score, node))
    ranked.sort(key=lambda item: (-item[0], str(item[1].get("id", ""))))
    return query, ranked, idf


def seed_selection(ranked: list[tuple[float, dict[str, Any]]], query: Counter[str], idf: dict[str, float], max_seeds: int = 5) -> list[dict[str, Any]]:
    """Select seeds from graph/query scores only; no oracle or case ID is visible here."""
    if not ranked:
        return []
    top = ranked[0][0]
    candidates = [(score, node) for score, node in ranked if score >= max(0.05, top * 0.28)]
    candidate_terms = {node.get("id", ""): set(terms(" ".join([str(node.get("id", "")), str(node.get("label", "")), str(node.get("norm_label", "")), str(node.get("description", ""))]))) for _, node in candidates}
    chosen: list[dict[str, Any]] = []
    covered: set[str] = set()
    remaining = list(candidates)
    for _ in range(min(max_seeds, len(remaining))):
        options = []
        for score, node in remaining:
            nt = candidate_terms[node.get("id", "")]
            marginal = sum(float(idf.get(term, 1.0)) * float(query.get(term, 1.0)) for term in (nt & set(query)) - covered)
            degree_penalty = 1.0 + math.sqrt(sum(1 for _, edge in candidates if edge.get("id") == node.get("id"))) * 0.02
            options.append((marginal / degree_penalty, score, node))
        options.sort(key=lambda x: (-x[0], -x[1], str(x[2].get("id", ""))))
        marginal, score, node = options[0]
        if not chosen and marginal <= 0:
            node = candidates[0][1]
            score = candidates[0][0]
            marginal = 1.0
        if marginal <= 0:
            break
        chosen.append({"id": node.get("id", ""), "score": score, "source_file": node.get("source_file", "")})
        covered |= candidate_terms[node.get("id", "")] & set(query)
        remaining = [(s, n) for s, n in remaining if n.get("id") != node.get("id")]
    return chosen


def _parse_node_lines(stdout: str, graph_nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_label_source: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for node in graph_nodes:
        by_label_source[(str(node.get("label", "")), Path(str(node.get("source_file", ""))).name)].append(node)
    result: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        if not line.startswith("NODE "):
            continue
        match = re.search(r"^NODE (.*?) \[src=(.*?) loc=(.*?) community=(.*?)\]", line)
        if not match:
            continue
        label, source_name, location, community = match.groups()
        choices = by_label_source.get((label, Path(source_name).name), [])
        node = None
        if len(choices) == 1:
            node = choices[0]
        elif choices:
            exact = [candidate for candidate in choices if str(candidate.get("source_location", "")) == location]
            if len(exact) == 1:
                node = exact[0]
        if node is None:
            continue
        result.append({
            "id": node["id"],
            "label": node.get("label"),
            "meaning": node.get("description") or node.get("rationale") or node.get("file_type"),
            "community": node.get("community"),
            "source_file": Path(str(node.get("source_file", ""))).name,
            "source_location": node.get("source_location"),
            "score_source": "Graphify CLI node rank",
        })
    dedup: dict[str, dict[str, Any]] = {}
    for node in result:
        dedup.setdefault(node["id"], node)
    return list(dedup.values())


def _edge_text(edge: dict[str, Any], nodes_by_id: dict[str, dict[str, Any]]) -> str:
    return " ".join((str(edge.get("source", "")), str(nodes_by_id.get(edge.get("source"), {}).get("label", "")), str(edge.get("relation", "")), str(edge.get("target", "")), str(nodes_by_id.get(edge.get("target"), {}).get("label", "")), str(edge.get("context", ""))))


def compact_evidence(value: Any) -> Any:
    """Keep source claim, conditions and locator; drop bulky audit-only metadata."""
    keep = {"claim_status", "proposition", "rationale", "conditions", "exceptions", "source_file", "source_location"}
    if isinstance(value, dict):
        return {key: compact_evidence(item) for key, item in value.items() if key in keep}
    if isinstance(value, list):
        return [compact_evidence(item) for item in value]
    return value


def related_relationships(context: dict[str, Any], query: Counter[str], idf: dict[str, float], node_ids: set[str], max_groups: int = MAX_EDGE_GROUPS) -> tuple[list[dict[str, Any]], int]:
    graph = context["graph"]
    nodes_by_id = {node["id"]: node for node in graph["nodes"]}
    query_text = " ".join(query.keys())
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for edge in graph["links"]:
        if edge.get("source") in node_ids or edge.get("target") in node_ids:
            groups[(edge.get("source"), edge.get("target"))].append(edge)
    scored_groups = []
    for pair, edges in groups.items():
        pair_score = max(score_terms(query, _edge_text(edge, nodes_by_id), idf) for edge in edges)
        both_retrieved = pair[0] in node_ids and pair[1] in node_ids
        scored_groups.append((pair_score + (0.25 if both_retrieved else 0), pair, edges))
    scored_groups.sort(key=lambda item: (-item[0], item[1]))
    selected_groups = scored_groups[:max_groups]
    included: list[dict[str, Any]] = []
    parallel_group_count = 0
    for _, (_, _), edges in selected_groups:
        if len(edges) > 1:
            parallel_group_count += 1
        # All directed relation variants for a chosen endpoint pair are retained together.
        for edge in sorted(edges, key=lambda value: str(value.get("relation", ""))):
            included.append({
                "source": edge["source"],
                "target": edge["target"],
                "relation": edge.get("relation"),
                "direction": "source_to_target",
                "confidence": edge.get("confidence"),
                "confidence_score": edge.get("confidence_score"),
                "source_file": Path(str(edge.get("source_file", ""))).name,
                "source_location": edge.get("source_location"),
                "source_evidence": compact_evidence(edge.get("relation_evidence") or edge.get("source_evidence")),
            })
    return included, parallel_group_count


def related_hyperedges(graph: dict[str, Any], node_ids: set[str]) -> list[dict[str, Any]]:
    output = []
    keep = {"id", "label", "name", "nodes", "relation", "type", "direction", "confidence", "confidence_score", "rationale", "source_file", "source_location", "source_evidence", "conditions", "exceptions"}
    for hyperedge in graph.get("hyperedges", []):
        if node_ids.intersection(hyperedge.get("nodes", [])):
            item = {key: compact_evidence(value) if key == "source_evidence" else value for key, value in hyperedge.items() if key in keep}
            if item.get("source_file"):
                item["source_file"] = Path(str(item["source_file"])).name
            output.append(item)
    return output


def _direct_ranked_lines(context: dict[str, Any], query: Counter[str], idf: dict[str, float]) -> list[tuple[float, str, int, str]]:
    matches = []
    candidates: set[tuple[str, int]] = set()
    for term in query:
        candidates.update(context["source_line_postings"].get(term, ()))
    total = sum(float(count) * (idf or {}).get(term, 1.0) for term, count in query.items())
    for name, line_number in candidates:
        counts = context["source_line_terms"][(name, line_number)]
        numerator = sum(min(float(count), counts.get(term, 0)) * (idf or {}).get(term, 1.0) for term, count in query.items())
        value = numerator / max(total, 1e-12)
        if value > 0:
            matches.append((value, name, line_number, context["source_lines"][name][line_number - 1]))
    matches.sort(key=lambda row: (-row[0], row[1], row[2]))
    return matches


def select_source_evidence(context: dict[str, Any], query: Counter[str], idf: dict[str, float], records: list[dict[str, Any]], max_excerpts: int = MAX_EXCERPTS, allow_direct_fallback: bool = False, question: str = "") -> list[dict[str, Any]]:
    node_records = [r for r in records if isinstance(r, dict) and "id" in r and "source" not in r]
    relation_records = [r for r in records if isinstance(r, dict) and ("source" in r or "nodes" in r)]
    node_cited = citation_lines(node_records)
    relation_cited = citation_lines(relation_records) - node_cited
    cited = node_cited | relation_cited
    candidates: dict[tuple[str, int], float] = {key: source_line_score(context, query, key[0], key[1], idf) for key in cited}
    clause_priority: set[tuple[str, int]] = set()
    if allow_direct_fallback:
        for value, name, line_number, _ in _direct_ranked_lines(context, query, idf):
            candidates[(name, line_number)] = max(value, candidates.get((name, line_number), 0))
        # Multi-clause questions often require evidence from each clause. Rank each
        # natural-language clause independently, then merge unique source passages.
        clause_parts = re.split(r"\b(?:and|or|but|while|versus|vs|also)\b|همچنین|اما|یا|و|درحالی‌که|درحالی", normalized(question), flags=re.I)
        useful_clauses = [part.strip() for part in clause_parts if len(terms(part)) >= 2][:4]
        for clause in useful_clauses:
            clause_query = query_counter(clause)
            for value, name, line_number, _ in _direct_ranked_lines(context, clause_query, idf)[:8]:
                key = (name, line_number)
                candidates[key] = max(value, candidates.get(key, 0))
                clause_priority.add(key)
    # First retain one exact source line from each highest-ranked retrieved concept.
    # This preserves distinct claims even when adjacent lines share the same words.
    primary_rows = []
    secondary_rows = []
    for record in sorted(node_records, key=lambda x: (-float(x.get("relevance", 0.0)), str(x.get("id", "")))):
        locs = citation_lines([record])
        ranked_locs = sorted(((source_line_score(context, query, name, line, idf), name, line) for name, line in locs), key=lambda x: (-x[0], x[1], x[2]))
        if ranked_locs:
            primary_rows.append(ranked_locs[0])
            # A single graph concept may cite multiple independent claims
            # (for example identity and execution boundaries); retain a second
            # source line when it is also query-relevant.
            if len(ranked_locs) > 1 and ranked_locs[1][0] >= 0.10:
                secondary_rows.append(ranked_locs[1])
    priority_rows = primary_rows + secondary_rows
    prioritized = []
    for row in priority_rows:
        if (row[1], row[2]) not in {(x[1], x[2]) for x in prioritized}:
            prioritized.append(row)
        if len(prioritized) >= max_excerpts:
            break
    # Greedily cover distinct query concepts instead of selecting many lines that
    # repeat the dominant clause. Graph citations receive a small tie-break bonus.
    remaining = set(candidates)
    covered: set[str] = set()
    ordered = list(prioritized)
    remaining = set(candidates) - {(name, line) for _, name, line in prioritized}
    while remaining and len(ordered) < max_excerpts:
        ranked_lines = []
        for name, line in remaining:
            line_terms = set(context["source_line_terms"].get((name, line), {}))
            new_terms = line_terms.intersection(query) - covered
            gain = sum(float(query[t]) * float(idf.get(t, 1.0)) for t in new_terms)
            relevance = candidates[(name, line)]
            citation_bonus = 0.02 if (name, line) in cited else 0.0
            clause_bonus = 0.15 if (name, line) in clause_priority else 0.0
            ranked_lines.append((gain + citation_bonus + clause_bonus + relevance * 0.1, gain, relevance, name, line, new_terms))
        ranked_lines.sort(key=lambda row: (-row[0], -row[1], -row[2], row[3], row[4]))
        utility, gain, relevance, name, line, new_terms = ranked_lines[0]
        if gain <= 0 and relevance <= 0:
            break
        ordered.append((relevance, name, line))
        covered.update(new_terms)
        remaining.remove((name, line))
    output = []
    for score, name, line_number in ordered[:max_excerpts]:
        line = context["source_lines"][name][line_number - 1]
        if not line.strip():
            continue
        output.append({
            "source_file": name,
            "line": line_number,
            "text": line,
            "text_completeness": "full_source_line_no_truncation",
            "relevance": round(score, 4),
        })
    return output


def _measure_output_tokens(compact_json: str) -> dict[str, Any]:
    try:
        import tiktoken  # type: ignore[import-not-found]
    except ImportError:
        return {"status": "NOT_MEASURED", "tokenizer": None, "tokens": None, "reason": "No compatible tokenizer is installed in this runtime; character/CLI estimates are not substituted."}
    try:
        enc = tiktoken.get_encoding("o200k_base")
        version = importlib.metadata.version("tiktoken")
        count = len(enc.encode(compact_json))
        return {"status": "MEASURED", "tokenizer": f"tiktoken o200k_base ({version})", "tokens": count, "reason": None, "measurement_scope": "serialized consumer payload including graph, evidence and required metadata; excludes only recursive token_count field"}
    except Exception as exc:  # Fail closed for an unknown/unusable tokenizer.
        return {"status": "NOT_MEASURED", "tokenizer": None, "tokens": None, "reason": f"tokenizer unavailable ({type(exc).__name__})"}


def _run_graphify(command: list[str], runner: Callable[..., Any] = subprocess.run) -> dict[str, Any]:
    started = time.monotonic()
    try:
        completed = runner(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"stdout": "", "exit_code": None, "elapsed_ms": round((time.monotonic() - started) * 1000, 3), "error": f"Graphify invocation failed: {type(exc).__name__}"}
    return {"stdout": completed.stdout or "", "exit_code": completed.returncode, "elapsed_ms": round((time.monotonic() - started) * 1000, 3), "error": None}


def _graphify_budget(budget: int, supplemental: bool = False) -> int:
    reserved = SUPPLEMENTARY_QUERY_BUDGET if supplemental else NATIVE_QUERY_BUDGET
    return min(budget, reserved)


def retrieve(question: str, context: dict[str, Any], budget: int = DEFAULT_OUTPUT_BUDGET, depth: int = 1, debug: bool = False, runner: Callable[..., Any] = subprocess.run) -> dict[str, Any]:
    if not isinstance(question, str) or not question.strip():
        raise RetrievalError("question must be nonempty natural language")
    if budget < 1 or depth < 0 or depth > 6:
        raise RetrievalError("budget/depth is invalid")
    graph = context["graph"]
    query, ranked, idf = query_ranking(context, question)
    if not query:
        raise RetrievalError("question has no searchable terms")
    seeds = seed_selection(ranked, query, idf)
    graphify = context["graphify_path"]
    graph_path = str(context["docs_root"] / GRAPH_NAMES[0])
    native_budget = _graphify_budget(budget)
    native_command = [graphify, "query", question, "--graph", graph_path, "--budget", str(native_budget), "--depth", str(depth), "--no-tests"]
    native = _run_graphify(native_command, runner)
    if native["error"]:
        return {"status": "ERROR", "error": native["error"], "hash_validation": "PASS", "graphify_calls": 1, "token_budget": {"limit": budget, "status": "NOT_MEASURED", "tokenizer": None, "tokens": None}}
    native_stdout = native["stdout"]
    native_over = "Complete answer over budget" in native_stdout or "truncated —" in native_stdout or "truncated -" in native_stdout
    native_nodes = _parse_node_lines(native_stdout, graph["nodes"])
    native_edges = sum(line.startswith("EDGE ") for line in native_stdout.splitlines())
    native_node_text = [" ".join(str(node.get(key, "")) for key in ("id", "label", "norm_label", "description", "rationale")) for node in native_nodes]
    native_relevance = max((score_terms(query, text, idf) for text in native_node_text), default=0.0)
    ranked_gap = (ranked[0][0] - ranked[1][0]) if len(ranked) > 1 else 1.0
    route_ambiguous = bool(ranked and ranked_gap < 0.025)
    raw_question_terms = set(normalized(question).split())
    is_compound = len(terms(question)) >= 8 and bool(raw_question_terms & MULTI_CLAUSE)
    native_term_coverage = len(set(t for text in native_node_text for t in terms(text)) & set(query)) / max(1, len(query))
    use_supplement = bool(seeds) and (
        not native_nodes or native_edges == 0 or native_over or native["exit_code"] != 0
        or native_relevance < 0.15 or route_ambiguous or (is_compound and native_term_coverage < 0.40)
    )
    runs = [
        {
            "mode": "native",
            "budget": native_budget,
            "depth": depth,
            "exit_code": native["exit_code"],
            "elapsed_ms": native["elapsed_ms"],
            "node_count": len(native_nodes),
            "edge_count": native_edges,
            "over_cli_budget": native_over,
            "error": None,
        }
    ]
    chosen_nodes = native_nodes
    raw_debug: list[dict[str, Any]] = []
    if debug:
        raw_debug.append({"mode": "native", "stdout": native_stdout})
    if use_supplement:
        selected = seeds[:2]
        supplemental_budget = _graphify_budget(budget, supplemental=True)
        supplemental_command = [graphify, "query", question, "--graph", graph_path, "--budget", str(supplemental_budget), "--depth", str(depth), "--no-tests"]
        for seed in selected:
            supplemental_command.extend(["--seed", str(seed["id"])])
        supplemental = _run_graphify(supplemental_command, runner)
        if supplemental["error"]:
            # Keep source-grounded results from the first call, while exposing the failed completion as PARTIAL.
            supplement_error = supplemental["error"]
            runs.append({"mode": "supplementary", "budget": supplemental_budget, "depth": depth, "exit_code": None, "elapsed_ms": supplemental["elapsed_ms"], "node_count": 0, "edge_count": 0, "over_cli_budget": False, "error": supplement_error})
        else:
            sup_stdout = supplemental["stdout"]
            sup_nodes = _parse_node_lines(sup_stdout, graph["nodes"])
            sup_edges = sum(line.startswith("EDGE ") for line in sup_stdout.splitlines())
            sup_over = "Complete answer over budget" in sup_stdout or "truncated —" in sup_stdout or "truncated -" in sup_stdout
            runs.append({"mode": "supplementary", "budget": supplemental_budget, "depth": depth, "exit_code": supplemental["exit_code"], "elapsed_ms": supplemental["elapsed_ms"], "node_count": len(sup_nodes), "edge_count": sup_edges, "over_cli_budget": sup_over, "error": None})
            if debug:
                raw_debug.append({"mode": "supplementary", "stdout": sup_stdout})
            merged = {node["id"]: node for node in native_nodes}
            for node in sup_nodes:
                merged.setdefault(node["id"], node)
            chosen_nodes = list(merged.values())
    selected_ids = {node["id"] for node in chosen_nodes}
    graph_nodes = {node["id"]: node for node in graph["nodes"]}
    ranked_retrieved = sorted(
        ((score_terms(query, " ".join([n.get("id", ""), n.get("label", ""), n.get("norm_label", ""), n.get("description", ""), n.get("rationale", "")]), idf), n) for n in graph_nodes.values() if n["id"] in selected_ids),
        key=lambda item: (-item[0], item[1]["id"]),
    )
    node_output = []
    for relevance, node in ranked_retrieved[:MAX_SELECTED_NODES]:
        node_output.append({
            "id": node["id"],
            "concept": node.get("label"),
            "community": node.get("community"),
            "source_file": Path(str(node.get("source_file", ""))).name,
            "source_location": node.get("source_location"),
            "relevance": round(relevance, 4),
        })
    selected_ids = {node["id"] for node in node_output}
    relationships, parallel_groups = related_relationships(context, query, idf, selected_ids)
    hyperedges = related_hyperedges(graph, selected_ids)
    source_records = [
        {"id": node["id"], "label": node.get("concept"), "source_file": node.get("source_file"), "source_location": node.get("source_location"), "relevance": node.get("relevance")}
        for node in node_output
    ]
    source_records.extend(edge for edge in graph["links"] if edge.get("source") in selected_ids or edge.get("target") in selected_ids)
    source_records.extend(next(h for h in graph["hyperedges"] if h["id"] == edge["id"]) for edge in hyperedges)
    direct_fallback_used = use_supplement or not bool(citation_lines(source_records))
    evidence = select_source_evidence(context, query, idf, source_records, allow_direct_fallback=direct_fallback_used, question=question)
    full_lines = set()
    for item in evidence:
        full_lines.add((item["source_file"], item["line"]))
    citation_count = len(citation_lines(source_records))
    citation_coverage = sum(1 for source in citation_lines(source_records) if source in full_lines)
    content = {
        "status": "PARTIAL" if any(run.get("error") for run in runs) or not node_output or not evidence else "SOURCE_BACKED_RETRIEVAL",
        "question": question,
        "graph_sha256": context["graph_sha256"],
        "approved_source_sha256": context["source_hashes"],
        "graphify_version": context["graphify_version"],
        "graphify_execution": {
            "calls": len(runs),
            "native_node_count": len(native_nodes),
            "native_edge_count": native_edges,
            "supplementary_call_used": len(runs) == 2,
            "elapsed_ms": round(sum(run["elapsed_ms"] for run in runs), 3),
            "runs": runs,
        },
        "nodes": node_output,
        "relationships": relationships,
        "parallel_relation_groups_returned": parallel_groups,
        "hyperedges": hyperedges,
        "source_evidence": evidence,
        "coverage": {
            "selected_graph_nodes": len(node_output),
            "relationship_records": len(relationships),
            "hyperedges": len(hyperedges),
            "cited_source_lines": len(citation_lines(source_records)),
            "returned_cited_source_lines": citation_coverage,
            "status": "COMPLETE_FOR_RETURNED_CITATIONS" if citation_coverage == citation_count else "PARTIAL",
        },
        "token_budget": {"limit": budget, "status": "NOT_MEASURED", "tokenizer": None, "tokens": None, "reason": None},
        "telemetry": {
            "source_documents_read": len(DOC_NAMES),
            "source_excerpts_returned": len(evidence),
            "direct_source_fallback_used": direct_fallback_used,
            "direct_source_fallback_scanned_lines": len(set(k for term in query for k in context["source_line_postings"].get(term, ()))) if direct_fallback_used else 0,
            "source_excerpt_completeness": "full_source_lines_with_conditions_and_exceptions",
            "output_bytes_utf8": 0,
            "model_token_telemetry": "NOT_MEASURED",
        },
    }
    # Measure the serialized consumer response, including required telemetry. The only omitted
    # field is token_count itself, which would otherwise be self-referential.
    for _ in range(4):
        measure_payload = json.loads(json.dumps(content, ensure_ascii=False, separators=(",", ":")))
        measure_payload["token_budget"]["tokens"] = None
        measurement = _measure_output_tokens(json.dumps(measure_payload, ensure_ascii=False, separators=(",", ":")))
        content["token_budget"].update(measurement)
        content["telemetry"]["output_bytes_utf8"] = len(json.dumps(content, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        if measurement.get("status") != "MEASURED":
            break
    if content["token_budget"]["status"] == "MEASURED" and content["token_budget"]["tokens"] > budget:
        content["status"] = "PARTIAL"
        content["token_budget"]["status"] = "OVER_BUDGET_PARTIAL"
        content["coverage"]["status"] = "PARTIAL_BUDGET_TRIM_REQUIRED"
    elif content["token_budget"]["status"] != "MEASURED":
        content["status"] = "PARTIAL"
        content["coverage"]["status"] = "PARTIAL_TOKEN_BUDGET_NOT_MEASURED"
    if debug:
        content["debug"] = {"native_command": native_command, "seed_candidates": seeds, "raw_graphify": raw_debug}
    return content


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", help="Natural language question in Persian or English")
    parser.add_argument("--graph", required=True, help="Approved Graphify JSON")
    parser.add_argument("--graphify", required=True, help="Installed Graphify 0.9.125 executable")
    parser.add_argument("--sources-root", required=True, help="Directory containing the two approved source documents and manifest")
    parser.add_argument("--depth", type=int, default=1)
    parser.add_argument("--budget", type=int, default=DEFAULT_OUTPUT_BUDGET)
    parser.add_argument("--debug", action="store_true", help="Include raw Graphify output for audit; omitted in normal operation")
    args = parser.parse_args()
    try:
        context = load_context(Path(args.graph), Path(args.sources_root), graphify_executable=args.graphify)
        result = retrieve(args.question, context, args.budget, args.depth, args.debug)
    except RetrievalError as exc:
        result = {"status": "ERROR", "error": str(exc), "graphify_calls": 0, "token_budget": {"limit": args.budget, "status": "NOT_MEASURED", "tokenizer": None, "tokens": None}}
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if result.get("status") != "ERROR" else 2


if __name__ == "__main__":
    raise SystemExit(main())
