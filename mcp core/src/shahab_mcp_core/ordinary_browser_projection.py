"""Visible anonymous DOM projection from a real receipt, no storage/hidden data.

Only a fixed isolated-world expression is used by trusted Worker code. Link
destinations and query values stay within the Worker, use the existing redactor,
and do not become agent-controlled URL arguments. Projection SHA is not a raw
HTTP-body SHA. Interactive verification is never solved.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from .public_navigation_adapter import _safe_text
from .public_interstitial import _MARKERS

# Fixed expression evaluated only in the main frame's isolated world. No
# arbitrary script, forms/hidden values, cookies, storage or network calls.
VISIBLE_DOM_EXPRESSION = r"""(() => {
 const visible=(el)=>{const s=getComputedStyle(el);return [...el.getClientRects()].some(r=>r.width>0&&r.height>0) && s.visibility!='hidden' && s.display!='none' && s.opacity!='0' && el.getAttribute('aria-hidden')!='true';};
 const anchors=[...document.querySelectorAll('a[href]')].filter(visible).map(a=>({href:a.href,label:(a.innerText||a.getAttribute('aria-label')||'').trim()}));
 const challenge=[...document.querySelectorAll('iframe[src*="recaptcha" i],iframe[src*="hcaptcha" i],input[name*="captcha" i],input[id*="captcha" i]')].some(visible);
 return {url:location.href,title:document.title||'',text:document.body?.innerText||'',anchors,challenge};
})()"""
_INTERACTIVE = re.compile(r"(?i)verify (that )?you are human|verify your humanity|complete the captcha|security check.*human|کد امنیتی را وارد|تأیید کنید که ربات نیستید|اثبات انسان بودن")


@dataclass(frozen=True, slots=True)
class PublicDomProjection:
    data: dict
    projection_sha256: str
    projection_bytes: int


def classify_initial_public_dom(observation, *, expected_url: str, ceiling: int):
    """Return a typed result or a reason to wait for ordinary browser only.

    Empty/non-content and access-transfer pages never count as source content.
    No artificial fixed limit: explicit signed per-response ceiling applies.
    """
    if (type(observation) is not dict or set(observation)!={"url","title","text","anchors","challenge"}
            or observation["url"]!=expected_url or not all(type(observation[k]) is str for k in ("title","text"))
            or type(observation["anchors"]) is not list or type(observation["challenge"]) is not bool
            or type(ceiling) is not int or ceiling<=0):
        raise ValueError("ordinary_browser_projection_unverified")
    text=observation["text"].strip()
    combined=" ".join((observation["title"]+" "+text).split()).casefold()
    anchors=observation["anchors"]
    if observation["challenge"] or (not anchors and _INTERACTIVE.search(combined)):
        return "interactive_blocked", None
    if any(type(a) is not dict or set(a)!={"href","label"} or not isinstance(a["href"],str) or not isinstance(a["label"],str) for a in anchors):
        raise ValueError("ordinary_browser_projection_unverified")
    if not anchors and any(m.casefold() in combined for m in _MARKERS):
        # Data-free classification only; never execute, extract or replay
        # challenge values. The browser may naturally continue if authorised.
        return "intermediary", None
    if not text:
        return "empty", None
    if not anchors:
        # A public site root should expose a usable discovery surface. Do not
        # assert content acceptance solely from text/HTTP 200.
        return "no_discovery_links", None
    urls=tuple(a["href"] for a in anchors)+(expected_url,)
    cleaned,redacted=_safe_text(text,urls)
    title,changed=_safe_text(observation["title"],urls)
    labels=[]
    for a in anchors:
        label,removed=_safe_text(a["label"],urls)
        if label.strip():labels.append(label.strip())
        redacted=redacted or removed
    data={"title":title,"public_text":cleaned,"visible_link_labels":labels,
          "visible_link_count":len(anchors),"redacted":redacted or changed}
    raw=json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf8")
    if len(raw)>ceiling:
        raise ValueError("ordinary_browser_projection_budget_exhausted")
    return "projected", PublicDomProjection(data,hashlib.sha256(raw).hexdigest(),len(raw))


def project_initial_public_dom(observation, *, expected_url: str, ceiling: int):
    """Preserve the existing positive-only projection API."""
    kind, projection = classify_initial_public_dom(observation, expected_url=expected_url, ceiling=ceiling)
    if kind == "interactive_blocked":
        raise ValueError("ordinary_browser_access_blocked")
    return projection
