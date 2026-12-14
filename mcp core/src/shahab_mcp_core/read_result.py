"""Small public-record response profiles for the bounded read path."""
from .parsers import parse_html
from .read_codec import safe_xml, strict_loads
from .source import FetchResult

_PUBLIC = frozenset("id code name title province city address text status value label phone branch_code query number rank".split())
_SOAP = ("http://schemas.xmlsoap.org/soap/envelope/", "http://www.w3.org/2003/05/soap-envelope")


def _records(rows, continuation=None):
    if not isinstance(rows, list) or len(rows) > 1024:
        return "error", [], None
    if not rows:
        return "not_found", [], None
    if continuation is not None and not (
        type(continuation) is int and 0 <= continuation < 2**63 or
        isinstance(continuation, str) and 0 < len(continuation) <= 512 and continuation.isprintable()
    ):
        return "error", [], None
    items = []
    for row in rows:
        if not isinstance(row, dict):
            return "error", [], None
        public = {key: value for key, value in row.items() if key in _PUBLIC}
        if not public:
            return "partial", items, None
        for value in public.values():
            if isinstance(value, str):
                if len(value.encode("utf-8")) > 8192:
                    return "error", [], None
            elif type(value) not in (int, float, bool, type(None)):
                return "error", [], None
        items.append(public)
    return "ok", items, continuation


def _xml_records(raw):
    root = safe_xml(raw)
    if root.tag in {f"{{{ns}}}Envelope" for ns in _SOAP}:
        namespace = root.tag.rsplit("}", 1)[0] + "}"
        bodies = root.findall(namespace + "Body")
        if len(bodies) != 1 or len(bodies[0]) != 1:
            return "error", [], None
        root = bodies[0][0]
    if any(node.tag.rsplit("}", 1)[-1].lower() in ("fault", "error", "errors") for node in root.iter()):
        return "error", [], None
    if root.tag.rsplit("}", 1)[-1] not in ("items", "results", "SearchResponse"):
        return "partial", [], None
    rows = []
    for item in root:
        if item.tag.rsplit("}", 1)[-1] != "item":
            return "partial", [], None
        fields = {}
        for element in item:
            name = element.tag.rsplit("}", 1)[-1]
            if name in fields or len(element):
                return "error", [], None
            fields[name] = element.text or ""
        rows.append(fields or {"text": (item.text or "").strip()})
    if not rows and (root.text or "").strip():
        return "partial", [], None
    return _records(rows)


def extract_result(result: FetchResult, domains: list[str]) -> tuple[str, list[dict], str | int | None]:
    """Project only known fields. The caller retains the original FetchResult for provenance."""
    raw, mime = result.body, result.content_type
    if result.status_code != 200 or not raw:
        return "error", [], None
    try:
        if mime == "application/json":
            obj = strict_loads(raw)
            if not isinstance(obj, dict) or "error" in obj or "errors" in obj or obj.get("ok") is False:
                return "error", [], None
            if "items" not in obj:
                return "partial", [], None
            return _records(obj["items"], obj.get("next"))
        if mime == "text/html":
            tables = parse_html(raw, url=result.final_url, allowed_domains=domains)["tables"]
            rows = []
            for table in tables:
                header = None
                for row in table["rows"]:
                    cells = row["cells"]
                    if row["header"]:
                        header = [key.lower() for key in cells]
                    elif not header or len(header) != len(cells) or len(set(header)) != len(header):
                        return "partial", [], None
                    else:
                        rows.append(dict(zip(header, cells)))
            return _records(rows) if rows else ("partial", [], None)
        if mime in ("application/xml", "text/xml", "application/soap+xml"):
            return _xml_records(raw)
        if mime == "text/plain":
            text = raw.decode("utf-8").strip()
            return _records([{"text": text}]) if text else ("partial", [], None)
    except (ValueError, RecursionError):
        pass
    return "error", [], None


def one(nodes):
    if len(nodes) != 1:
        raise ValueError("ambiguous_read_path")
    return nodes[0]


def locate(node, path):
    """Literal JSON keys/indices or exact XML child tags. No expression language."""
    for key in path:
        if isinstance(node, dict) and isinstance(key, str) and key in node:
            node = node[key]
        elif isinstance(node, list) and type(key) is int and 0 <= key < len(node):
            node = node[key]
        elif hasattr(node, "tag"):
            node = one([child for child in node if child.tag == key])
        else:
            raise ValueError("missing_read_path")
    return node


def document(result):
    mime = result.content_type
    if mime == "application/json":
        data = strict_loads(result.body)
        if isinstance(data, dict) and ("error" in data or "errors" in data or data.get("ok") is False):
            raise ValueError("application_error")
        return data
    if mime == "text/html":
        from bs4 import BeautifulSoup
        raw = result.body.decode("utf8")
        dom = BeautifulSoup(raw, "html.parser")
        dom._read_exact = raw
        return dom
    if mime == "text/plain":
        return result.body.decode("utf8").strip()
    root = safe_xml(result.body)
    if any(n.tag.rsplit("}", 1)[-1].lower() in ("fault", "error", "errors") for n in root.iter()):
        raise ValueError("application_error")
    return root


def scalar(node):
    if hasattr(node, "tag"):
        if len(node):
            raise ValueError("invalid_read_leaf")
        return node.text or ""
    return node


def validate_profile(profile, mime):
    import re
    fields = profile["fields"]
    if (set(profile) != {"path", "fields", "empty"} or not fields or len(fields) > 32
            or len(set(fields.values())) != len(fields) or not set(fields.values()) <= _PUBLIC
            or any(not 0 < len(k) <= 128 or re.search(
                r"token|cookie|secret|password|private|credential|authorization|session|account|card|iban|csrf|رمز|حساب|کارت",
                k, re.I) for k in fields)):
        raise ValueError("invalid_projection")
    path = profile["path"]
    if not isinstance(path, list) or len(path) > 12 or not all(
            isinstance(k, str) and 0 < len(k) <= 256 or type(k) is int and 0 <= k < 1024 for k in path):
        raise ValueError("invalid_path")
    if mime == "text/html":
        if len(path) != 2 or path[0] not in ("table", "div", "section", "ul"):
            raise ValueError("invalid_container")
    elif mime == "text/plain":
        if path or fields != {"text": "text"}:
            raise ValueError("invalid_text")
    elif mime != "application/json" and len(path) < 2:
        raise ValueError("invalid_xml_path")
    if type(profile["empty"]) is not bool:
        raise ValueError("invalid_empty_rule")


def project(doc, profile, mime):
    """An empty result needs a positively identified collection."""
    path, fields = profile["path"], profile["fields"]
    rows = []
    if mime == "application/json":
        rows = locate(doc, path)
    elif mime == "text/plain":
        rows = [{"text": doc}] if doc else []
    elif mime == "text/html":
        if doc.find("form") or doc.find(role="alert"):
            return "partial", []
        container = one(doc.find_all(path[0], id=path[1]))
        if path[0] == "table":
            header = None
            for tr in container.find_all("tr"):
                cells = [c.get_text(strip=True) for c in tr.find_all(["td", "th"], recursive=False)]
                if header is None:
                    if not tr.th or not fields.keys() <= set(cells) or len(cells) != len(set(cells)):
                        return "partial", []
                    header = cells
                elif len(cells) != len(header) or tr.th:
                    return "partial", []
                else:
                    rows.append(dict(zip(header, cells)))
            if not header:
                return "partial", []
        else:
            for entry in container.find_all(recursive=False):
                if not entry.has_attr("data-row"):
                    return "partial", []
                rows.append({k: one(entry.find_all(attrs={"data-field": k})).get_text(strip=True)
                             for k in fields})
    else:
        if doc.tag != path[0]:
            return "partial", []
        container = locate(doc, path[1:-1])
        for child in container:
            if child.tag != path[-1]:
                return "partial", []
            rows.append({k: scalar(locate(child, [k])) for k in fields})
        if not rows and (container.text or "").strip():
            return "partial", []
    if not isinstance(rows, list) or len(rows) > 1024:
        return "error", []
    if not rows and not profile["empty"]:
        return "partial", []
    if any(not isinstance(row, dict) or not fields.keys() <= row.keys() for row in rows):
        return "partial", []
    mapped = [{dest: row[src] for src, dest in fields.items()} for row in rows]
    return _records(mapped)[:2]
