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
