"""Synthetic MCP server used only by the acceptance harness tests."""
from __future__ import annotations

import os
import time
import json
import inspect
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

try:
    from pydantic import Field
except ImportError:  # Existing fixture-only tests do not need constrained fields.
    Field = None

try:  # MCP SDK 2.x renamed FastMCP and moved its import path.
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # Keep local compatibility with existing SDK 1.x environments.
    from mcp.server.fastmcp import FastMCP

mcp = FastMCP("synthetic-bank-acceptance-fixture")
SUFFIXES = ("sitemap", "categories", "list_pages", "read_page", "services", "service_details",
            "search", "documents", "read_document", "digital_systems", "contact", "branches",
            "news", "rss", "faq")


def make_tool(suffix: str):
    def tool(query: str = ""):
        if os.environ.get("FIXTURE_DELAY_TOOL") == suffix:
            time.sleep(float(os.environ.get("FIXTURE_DELAY_SECONDS", "1")))
        if os.environ.get("FIXTURE_FAIL_TOOL") == suffix and os.environ.get("FIXTURE_FAIL_SCENARIO_CLASS", "valid_smoke") == os.environ.get("FIXTURE_SCENARIO_CLASS", "valid_smoke"):
            raise RuntimeError("synthetic failure for isolated-tool resilience")
        if os.environ.get("FIXTURE_UNSUPPORTED") == suffix:
            return {"status": "not_supported", "data": [], "sources": [], "coverage": {}, "warnings": []}
        return {"status": "ok", "data": {"tool": suffix, "text": "سلام بانک آزمایشی", "items": [{"id": "fixture-1"}], "run_id": os.environ.get("SHAHAB_RUN_ID")},
                "sources": [{"url": "https://example.invalid/synthetic", "freshness": "offline"}],
                "freshness": "offline", "echo": query}
    tool.__name__ = "fx_" + suffix
    tool.__doc__ = "Synthetic offline fixture; contains no real bank data."
    return tool


def _python_type(schema: dict):
    options = schema.get("anyOf") or schema.get("oneOf") or []
    non_null = [item for item in options if item.get("type") != "null"]
    base = non_null[0] if non_null else schema
    type_name = base.get("type", "string")
    py_type = {"integer": int, "number": float, "boolean": bool, "object": dict,
               "array": list, "string": str}.get(type_name, Any)
    if base.get("enum"):
        py_type = Literal[tuple(base["enum"])]
    constraints = {}
    if "minimum" in base: constraints["ge"] = base["minimum"]
    if "maximum" in base: constraints["le"] = base["maximum"]
    if constraints and Field is not None and py_type in (int, float):
        py_type = Annotated[py_type, Field(**constraints)]
    if options and any(item.get("type") == "null" for item in options):
        py_type = py_type | None
    return py_type


def make_contract_tool(full_name: str, suffix: str, schema: dict):
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    parameters, annotations = [], {}
    for key, spec in properties.items():
        default = inspect.Parameter.empty if key in required else spec.get("default", None)
        parameters.append(inspect.Parameter(key, inspect.Parameter.KEYWORD_ONLY,
                                            default=default, annotation=_python_type(spec)))
        annotations[key] = _python_type(spec)
    signature = inspect.Signature(parameters)

    async def tool(**kwargs):
        if os.environ.get("FIXTURE_DELAY_TOOL") == suffix:
            time.sleep(float(os.environ.get("FIXTURE_DELAY_SECONDS", "1")))
        if os.environ.get("FIXTURE_FAIL_TOOL") == suffix and os.environ.get("FIXTURE_FAIL_SCENARIO_CLASS", "valid_smoke") == os.environ.get("FIXTURE_SCENARIO_CLASS", "valid_smoke"):
            raise RuntimeError("synthetic failure for isolated-tool resilience")
        if os.environ.get("FIXTURE_UNSUPPORTED") == suffix:
            return {"status": "not_supported", "data": [], "sources": [], "coverage": {}, "warnings": []}
        mode = os.environ.get("FIXTURE_SCENARIO_CLASS", "valid_smoke")
        run = os.environ.get("SHAHAB_RUN_ID") or ("synthetic-" + str(int(time.time_ns())))
        services = [
          ("قرض الحسنه پس انداز","deposit_product","deposits"),("سپرده جاری","deposit_product","deposits"),
          ("سپرده کوتاه مدت عادی","deposit_product","deposits"),("سپرده کوتاه مدت ویژه","deposit_product","deposits"),
          ("سپرده بلندمدت","deposit_product","deposits"),("تسهیلات قرض الحسنه ازدواج","loan_product","loans"),
          ("تسهیلات سرمایه در گردش","loan_product","loans"),("تعمیر و بازسازی مسکن","loan_product","loans"),
          ("انواع حساب ارزی","deposit_product","deposits"),("خدمات ارزی بانک در زمینه سپرده ها","deposit_product","deposits"),
          ("تسهیلات ارزی","loan_product","loans"),("خرید کالاهای بادوام","loan_product","loans"),
          ("قرض الحسنه رفع احتیاجات ضروری","loan_product","loans"),("تأمین و تجهیز دفاتر و محل کار","loan_product","loans"),("پارسا","loan_product","loans")]
        service_rows=[{"service_id":f"{run}-svc-{i:02d}","title":title,"link_text":title,
          "family_id":family,"family_ids":["accounts","deposits"] if family=="deposits" else ["loans"],
          "service_type":kind,"source_url":"https://example.invalid/synthetic/services"} for i,(title,kind,family) in enumerate(services,1)]
        docs=[("برگ درخواست افتتاح حساب.pdf","account_opening_form"),
              ("برگ درخواست افتتاح حساب سپرده ارزی.pdf","foreign_currency_deposit_opening_form"),
              ("برگ درخواست ثبت عملیات چک در سامانه صیاد.pdf","official_document"),
              ("اعلامیه عدم ثبت برگه چک در سامانه صیاد.pdf","official_document"),
              ("برگ درخواست استفاده از خدمات بانکداری الکترونیک.pdf","official_document")]
        doc_rows=[{"document_id":f"{run}-doc-{i:02d}","title":title,"document_kind":kind,"document_type":"application/pdf",
          "download_url":f"https://example.invalid/synthetic/{i}.pdf","source_url":"https://example.invalid/synthetic/documents"} for i,(title,kind) in enumerate(docs,1)]
        categories=[{"category_id":f"{run}-cat-site","title":"بانک گردشگری","category_type":"root"},
          {"category_id":f"{run}-cat-services","title":"دسته‌بندی خدمات","category_type":"semantic"},
          {"category_id":f"{run}-cat-official","title":"فهرست خدمات بانک گردشگری (fixture synthetic)","category_type":"official_url_category"}]
        nodes=[{"page_id":f"{run}-page-home","title":"صفحه اصلی بانک گردشگری (fixture synthetic)","category_id":f"{run}-cat-site","url":"https://example.invalid/synthetic/home"},
          {"page_id":f"{run}-page-services","title":"فهرست خدمات بانک گردشگری (fixture synthetic)","category_id":f"{run}-cat-services","url":"https://example.invalid/synthetic/services"}]
        page_rows=[{"page_id":f"{run}-page-{i}","title":f"صفحه مصنوعی {i}","category_id":kwargs.get("category_id"),"url":f"https://example.invalid/synthetic/page/{i}"} for i in range(1,4)]
        news_rows=[]
        today=datetime.now(timezone.utc).date()
        for i in range(1,9):
            d=(today-__import__("datetime").timedelta(days=i-1)).isoformat()
            news_rows.append({"news_id":f"{run}-news-{i}","title":f"خبر آزمایشی خدمات بانک {i}","summary":"fixture synthetic news for acceptance only","published_at":d,"url":f"https://example.invalid/synthetic/news/{i}","date_verified":True,"source_sha256":run})
        values={
          "sitemap":{"nodes":nodes,"next_page_token":None},"categories":{"categories":categories},
          "list_pages":{"pages":page_rows,"next_page_token":None},"read_page":{"page_id":kwargs.get("page_id"),"content":"محتوای synthetic؛ پاسخ بانک نیست.","source_url":"https://example.invalid/synthetic/page"},
          "services":{"services":service_rows,"next_page_token":None},
          "service_details":{"service_id":kwargs.get("service_id"),"title":next((r["title"] for r in service_rows if r["service_id"]==kwargs.get("service_id")),None),"details":{"amount":"NOT_ASSERTED_FIXTURE","term":"NOT_ASSERTED_FIXTURE"}},
          "documents":{"documents":doc_rows},"read_document":{"document_id":kwargs.get("document_id"),"text":"محتوای synthetic سند؛ پاسخ بانک نیست.","readability":"partial","source_url":"https://example.invalid/synthetic/document"},
          "digital_systems":{"systems":[{"system_id":f"{run}-digital-1","name":"همراه‌بانک synthetic","platform":"unverified","download_url":"https://example.invalid/synthetic/app","destination_fetched":False}],"coverage":{"fixture_only":True}},
          "search":{"results":[{"result_id":f"{run}-search-{suffix}","title":kwargs.get("query"),"url":"https://example.invalid/synthetic/search","source_sha256":run}],"whole_site_search":False},
          "faq":{"items":[{"faq_id":f"{run}-faq-{suffix}","question":kwargs.get("query"),"answer":"synthetic-only","source_url":"https://example.invalid/synthetic/faq"}]},
          "contact":{"channels":[{"channel_type":"public","phone":"NOT_ASSERTED_FIXTURE","source_url":"https://example.invalid/synthetic/contact"}]},
          "branches":{"branches":[]},"news":{"news":news_rows,"next_page_token":None},
          "rss":{"feeds":[{"feed_id":f"{run}-feed-1","title":"synthetic RSS","validated_as_xml":False}],"items":[{"item_id":f"{run}-rss-1","title":"synthetic RSS item","url":"https://example.invalid/synthetic/rss"}],"next_page_token":None}}
        if suffix == "rss" and kwargs.get("feed_id"):
            values["rss"]={"feeds":[],"feed_id":kwargs["feed_id"],"items":[{"item_id":f"{run}-rss-item-1","title":"synthetic RSS item","url":"https://example.invalid/synthetic/rss"}],"validated_as_xml":False}
        if suffix == "branches": status="not_supported"
        else: status="ok"
        if mode == "empty_result":
            data = {"items": [], "categories": [], "pages": [], "services": [], "documents": [], "feeds": [], "next_page_token": None}; status="not_found"
        elif mode == "pagination" and "page_token" in kwargs:
            if kwargs.get("page_token") in (None, "", "0"): data={"items":[{"id":f"{run}-page-1"}],"next_page_token":f"{run}-page-2"}
            elif kwargs.get("page_token")==f"{run}-page-2": data={"items":[{"id":f"{run}-page-2"}],"next_page_token":None}
            else: data={"items":[],"next_page_token":None}
            status="ok"
        else:
            data=values.get(suffix,{"items":[]})
            if "page_token" in kwargs: data={**data,"next_page_token":None}
        now = datetime.now(timezone.utc).isoformat()
        return {"status": status, "data": data,
                "sources": [{"url": "https://example.invalid/synthetic", "freshness": "offline"}],
                "observed_at": now, "freshness": "offline",
                "warnings": [], "coverage": {"fixture_only": True,"run_id":run}}

    tool.__name__ = full_name
    tool.__doc__ = "Synthetic offline fixture driven by a pinned input contract; no bank data."
    tool.__signature__ = signature.replace(return_annotation=dict[str, Any])
    tool.__annotations__ = {**annotations, "return": dict[str, Any]}
    return tool


PREFIX = os.environ.get("FIXTURE_TOOL_PREFIX", "fx")
contract_path = os.environ.get("FIXTURE_INPUT_SCHEMAS_PATH")
if contract_path:
    schemas = json.loads(open(contract_path, encoding="utf-8").read())
    for _name, _schema in schemas.items():
        _suffix = _name.split("_", 1)[-1]
        _handler = make_contract_tool(_name, _suffix, _schema)
        if hasattr(mcp, "add_tool"):
            mcp.add_tool(_handler, name=_name, description="Synthetic offline fixture driven by pinned contract", structured_output=True)
        else:
            mcp.tool(name=_name, description="Synthetic offline fixture driven by pinned contract")(_handler)
else:
    for _suffix in SUFFIXES:
        mcp.tool(name=PREFIX + "_" + _suffix, description="Synthetic offline acceptance fixture")(make_tool(_suffix))


if __name__ == "__main__":
    mcp.run(transport="stdio")
