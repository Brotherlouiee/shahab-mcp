"""Typed, observed public static resource edges; never a general URL grant."""
from __future__ import annotations

import re
from urllib.parse import unquote, urlsplit
from bs4 import BeautifulSoup

KINDS = frozenset({"Script", "Stylesheet", "Image", "Font", "Manifest"})
EXTENSIONS = {"Script": {"js", "mjs"}, "Stylesheet": {"css"},
              "Image": {"png", "jpg", "jpeg", "webp", "gif", "svg", "ico", "avif", "bmp"},
              "Font": {"woff", "woff2", "ttf", "otf", "eot"}, "Manifest": {"json", "webmanifest"}}
PROHIBITED = frozenset({"api", "private", "account", "accounts", "session", "sessions", "auth", "admin", "customer", "internal", "graphql", "rpc", "token", "secure", "transactions"})


def origin(value):
    p = urlsplit(value)
    return f"{p.scheme}://{p.netloc}"


def eligible_static(url, kind, origins, domains):
    from .discovery import _safe_observation, _sensitive
    if kind not in KINDS or not isinstance(url, str):
        return False
    try:
        p = urlsplit(url)
        path = unquote(p.path)
        parts = set(path.lower().split("/"))
        return (p.scheme == "https" and origin(url) in origins and not p.query and not p.fragment
                and not parts & PROHIBITED and not any(_sensitive(part) for part in parts)
                and path.rsplit(".", 1)[-1].lower() in EXTENSIONS[kind]
                and _safe_observation(url, url, domains) == (url, True))
    except (TypeError, ValueError):
        return False


def _js_imports(text):
    # Tokenize comments and quoted strings as indivisible units. Only actual
    # import/export syntax and literal module references are considered. A
    # string containing the word import, a URL in fetch(), or arbitrary API
    # string cannot create a resource edge.
    tokens = re.finditer(r"//[^\r\n]*|/\*[\s\S]*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|[A-Za-z_$][A-Za-z0-9_$]*|[^\s]", text)
    seq = [m.group(0) for m in tokens if not m.group(0).startswith(("//", "/*"))]
    def literal(t):
        if len(t) > 2 and t[0] in ("\"", "'") and t[-1] == t[0] and "\\" not in t[1:-1]:
            return t[1:-1]
        return None
    active = False
    for i,t in enumerate(seq):
        if t == ";": active = False
        elif t in ("import", "export") and (i == 0 or seq[i-1] not in (".", "?.")):
            active = True
            if i+1 < len(seq):
                value=literal(seq[i+1])
                if value: yield value
                elif i+3<len(seq) and seq[i+1]=="(" and seq[i+3]==")":
                    value=literal(seq[i+2])
                    if value: yield value
        elif t == "from" and active and i+1 < len(seq):
            value=literal(seq[i+1])
            if value: yield value
            active=False


def static_edges(body, content_type, parent_url, policy, domains):
    """Return exact typed edges from a just-fetched public parent, not a crawl."""
    from .discovery import _safe_observation
    options = policy.get("observed_static") if isinstance(policy, dict) else None
    if not options or origin(parent_url) not in options["origins"]:
        return {}
    origins=set(options["origins"]); result={}
    def add(raw, kind):
        url, safe = _safe_observation(raw, parent_url, domains)
        if safe and eligible_static(url, kind, origins, domains):
            result.setdefault(url,set()).add(kind)
    mime=content_type.split(";",1)[0].strip().lower()
    if mime in ("text/html","application/xhtml+xml"):
        soup=BeautifulSoup(body,"html.parser")
        # A base tag changes resolution; allow only if the declared base itself
        # is an approved origin, otherwise deny rather than guess its meaning.
        base=soup.find("base", href=True)
        if base:
            resolved,ok=_safe_observation(base.get("href"),parent_url,domains)
            if not ok or origin(resolved) not in origins: return {}
            parent_url=resolved
        for node in soup.select("script[src],link[href],img[src],source[src],img[srcset],source[srcset]"):
            if node.name=="script":
                if (node.get("type") or "").lower() in ("", "module", "text/javascript", "application/javascript", "application/ecmascript", "text/ecmascript"):
                    add(node.get("src"),"Script")
            elif node.name=="link":
                rel=set(node.get("rel") or []); a=node.get("as")
                kind=("Script" if "modulepreload" in rel or ("preload" in rel and a=="script") else
                      "Stylesheet" if "stylesheet" in rel or ("preload" in rel and a=="style") else
                      "Manifest" if "manifest" in rel else "Image" if "icon" in rel or ("preload" in rel and a=="image") else
                      "Font" if "preload" in rel and a=="font" else None)
                if kind: add(node.get("href"),kind)
            else:
                if node.get("src"): add(node.get("src"),"Image")
                for candidate in (node.get("srcset") or "").split(","):
                    values=candidate.strip().split()
                    if values: add(values[0],"Image")
    elif mime in ("application/javascript","text/javascript","application/ecmascript","text/ecmascript"):
        for value in _js_imports(body.decode("utf-8",errors="replace")):
            add(value,"Script")
    elif mime=="text/css":
        css=re.sub(r"/\*[\s\S]*?\*/","",body.decode("utf-8",errors="replace"))
        for m in re.finditer(r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)'\"\s]+))\s*\)",css,re.I):
            value=next(x for x in m.groups() if x is not None)
            for kind in ("Stylesheet","Image","Font"): add(value,kind)
        for m in re.finditer(r"@import\s+(['\"])([^'\"]+)\1",css,re.I): add(m.group(2),"Stylesheet")
    return result
