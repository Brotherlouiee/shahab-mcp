from __future__ import annotations
from dataclasses import dataclass
from typing import Any,get_args

POSITIVE_DELIVERY_FIELDS=frozenset({"limit","max_chars","max_rows"})

@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    fields: tuple[tuple[str, type, Any, str], ...]

    def json_schema(self, *, read_contract=False) -> dict:
        props={}; required=[]
        for name,kind,default,description in self.fields:
            args=get_args(kind); nullable=type(None) in args
            base=next((item for item in args if item is not type(None)),str) if nullable else kind
            if read_contract and name=="limit":
                # A reviewed read derives its omitted delivery limit from the
                # approved contract, not the generic GET presentation default.
                nullable=True
                default=None
                description += " Omit or null to use the approved record budget."
            json_type="boolean" if base is bool else "integer" if base is int else "string"
            value={"type":json_type,"description":description}
            if base is int and name in POSITIVE_DELIVERY_FIELDS:
                # Presentation requests are agent-selected. The actual Host
                # and read contract enforce the approved execution budgets.
                value["minimum"]=1
            row={"anyOf":[value,{"type":"null"}],"description":description} if nullable else value
            if default is not ...:row["default"]=default
            props[name]=row
            if default is ...:required.append(name)
        return {"type":"object","properties":props,"required":required,"additionalProperties":False}

TOOLS=(
 ToolSpec("sitemap","Return configured or previously registered public nodes; automatic link traversal is disabled.",(("refresh",bool,False,"Refresh configured public category source URLs with fresh authorized GETs; no automatic link traversal."),("limit",int,100,"Maximum returned nodes."),("page_token",str|None,None,"Opaque offset token."))),
 ToolSpec("categories","List configured or observed public categories.",(("parent_id",str|None,None,"Optional parent category."),("query",str|None,None,"Filter category title."),("limit",int,50,"Maximum results."))),
 ToolSpec("list_pages","List pages in an observed category.",(("category_id",str,...,"Category identifier."),("include_descendants",bool,False,"Include descendants when known."),("limit",int,50,"Maximum results."),("page_token",str|None,None,"Opaque offset token."))),
 ToolSpec("read_page","Fetch a registered page, or read one explicit destination only by a reference_id issued during this session and separately authorized by the host.",(("page_id",str|None,None,"Registered page identifier."),("reference_id",str|None,None,"Opaque reference_id returned by digital_systems; requires separate host authorization."),("max_chars",int,12000,"Maximum extracted characters."))),
 ToolSpec("services","List services from configured public service indexes.",(("category_id",str|None,None,"Optional category identifier."),("limit",int,50,"Maximum results."),("page_token",str|None,None,"Opaque offset token."))),
 ToolSpec("service_details","Read one observed public service page.",(("service_id",str,...,"Service identifier from services."),)),
 ToolSpec("search","Search observed public page titles and summaries.",(("query",str,...,"Search terms."),("category_id",str|None,None,"Optional category filter."),("content_type",str|None,None,"Optional page content type."),("limit",int,20,"Maximum results."))),
 ToolSpec("documents","List observed public document links.",(("category_id",str|None,None,"Optional category identifier."),("service_id",str|None,None,"Optional service identifier."),("page_id",str|None,None,"Optional parent page identifier."),("document_type",str|None,None,"Optional document type."),("limit",int,50,"Maximum results."))),
 ToolSpec("read_document","Fetch and extract a supported public document.",(("document_id",str,...,"Document identifier from documents."),("page_range",str|None,None,"PDF page range such as 1-2."),("sheet",str|None,None,"XLSX sheet name."),("max_rows",int,100,"Maximum table rows."),("max_chars",int,12000,"Maximum text characters."))),
 ToolSpec("digital_systems","List published links to digital channels without asserting destination identity.",(("platform",str|None,None,"Optional platform filter."),("query",str|None,None,"Optional label filter."),("service_id",str|None,None,"Optional service identifier."))),
 ToolSpec("contact","Read public contact channels from configured pages.",(("channel_type",str|None,None,"Optional channel type."),("department",str|None,None,"Optional department label."))),
 ToolSpec("branches","Read public branch tables from configured GET pages only.",(("province",str|None,None,"Optional province filter."),("city",str|None,None,"Optional city filter."),("branch_code",str|None,None,"Branch code as text."),("query",str|None,None,"Optional text filter."),("limit",int,50,"Maximum results."),("page_token",str|None,None,"Opaque offset token."))),
 ToolSpec("news","Read public news links and metadata.",(("query",str|None,None,"Optional title filter."),("category_id",str|None,None,"Optional category filter."),("from_date",str|None,None,"Inclusive date filter when dates are parseable."),("to_date",str|None,None,"Inclusive date filter when dates are parseable."),("limit",int,20,"Maximum results."),("page_token",str|None,None,"Opaque offset token."))),
 ToolSpec("rss","Discover public feeds or read one feed by feed_id.",(("feed_id",str|None,None,"Feed identifier returned by discovery."),("limit",int,20,"Maximum feed items."))),
 ToolSpec("faq","Read question-answer pairs from configured public FAQ pages.",(("category_id",str|None,None,"Optional category identifier."),("service_id",str|None,None,"Optional service identifier."),("query",str|None,None,"Optional text filter."),("limit",int,20,"Maximum results."))),
)
# Neutral public-source contract; bank-specific contracts remain in TOOLS.
GENERIC_TOOLS=(
 ToolSpec("list_pages","List previously observed pages in a public source.",(("category_id",str,...,"Observed category identifier."),("include_descendants",bool,False,"Include descendants when already known."),("limit",int,50,"Maximum results."),("page_token",str|None,None,"Opaque offset token."))),
 ToolSpec("read_page","Read one previously observed public page.",(("page_id",str,...,"Observed page identifier."),("max_chars",int,12000,"Maximum extracted characters."))),
 ToolSpec("search","Search previously observed public content.",(("query",str,...,"Search terms."),("category_id",str|None,None,"Optional category filter."),("content_type",str|None,None,"Optional content type."),("limit",int,20,"Maximum results."))),
)
GENERIC_TOOL_BY_NAME={x.name:x for x in GENERIC_TOOLS}

# Session-bound public discovery extends the legacy neutral contract only for
# SiteProfile. Existing explicit neutral BankProfile consumers remain unchanged.
SITE_DISCOVERY_TOOLS=(
 ToolSpec("open_site","Read the independently authorized public site's entry URL; return observed content and link candidates, without following them.",()),
 ToolSpec("list_pages","List observed public page candidates; no network dispatch.",(("category_id",str|None,None,"Optional observed category identifier."),("include_descendants",bool,False,"Include descendants already observed; never crawl."),("limit",int,50,"Maximum returned records; presentation only."),("page_token",str|None,None,"Opaque offset token."))),
 ToolSpec("read_page","Read one observed, agent-selected page or public document by its page_id; Host authorization is required for every request.",(("page_id",str,...,"Identifier from an observed link or page."),("max_chars",int|None,None,"Optional extracted text presentation maximum; omit for full bounded source."))),
 ToolSpec("search","Search previously observed public content without network dispatch.",(("query",str,...,"Search terms."),("category_id",str|None,None,"Optional observed category filter."),("content_type",str|None,None,"Optional content type."),("limit",int,20,"Maximum presentation results."))),
)
BROWSER_RENDER_TOOL=ToolSpec("render_page","Render one independently authorized public page; each browser-induced GET is separately authorized and accounted. No navigation/clicks, login or automatic crawling.",(("page_id",str|None,None,"Observed page identifier; omit for the independently authorized entry URL."),("max_chars",int|None,None,"Optional presentation limit.")))
BROWSER_DISCOVERY_TOOLS=SITE_DISCOVERY_TOOLS+(BROWSER_RENDER_TOOL,)
SITE_DISCOVERY_TOOL_BY_NAME={x.name:x for x in SITE_DISCOVERY_TOOLS}

PROFILE_DRAFT_TOOLS=(
 ToolSpec("draft_bank_profile","Generate a non-operational standard BankProfile from agent-selected fetched page IDs. No network, authority or publication. JSON maps route keys to arrays of fetched page IDs.",(("tool_prefix",str,...,"Standard BankProfile tool prefix."),("source_routes_json",str,...,"JSON object: standard source route to fetched page IDs, including home."),("category_routes_json",str,"{}","JSON object: category key to fetched page IDs."))),
 ToolSpec("validate_bank_profile_draft","Independently rebuild a draft from the verified discovery registry using the standard BankProfile schema, checking its digest and provenance. No publication.",(("artifact_json",str,...,"Exact returned draft artifact as JSON."),)),
)

PUBLIC_SEARCH_TOOL=ToolSpec("search_public","Submit one independently reviewed public GET search using an already fetched form page. The Host recomputes the exact URL; no caller-supplied URL or POST.",(("page_id",str,...,"Fetched source form page ID."),("search_id",str,...,"Reviewed search contract identifier returned on source page."),("arguments_json",str,...,"JSON object of reviewed public search field names and values."),("max_chars",int|None,None,"Optional presentation limit.")))


PUBLIC_OCR_TOOL=ToolSpec("ocr_public_document","OCR selected pages of an already fetched public PDF using a pinned local engine. Returns unverified page-linked text, never authoritative legal content; no network.",(("page_id",str,...,"Previously fetched PDF page ID."),("pages_json",str,...,"JSON array of one-based selected PDF page numbers.")))


def discovery_tools(profile):
    """Single tool catalog with optional capabilities from the trusted site scope."""
    specs = BROWSER_DISCOVERY_TOOLS if profile.browser_render is not None else SITE_DISCOVERY_TOOLS
    if getattr(profile,"public_search_contracts",{}):
        specs = specs + (PUBLIC_SEARCH_TOOL,)
    if getattr(profile,"public_ocr",None) is not None:
        specs = specs + (PUBLIC_OCR_TOOL,)
    return specs + PROFILE_DRAFT_TOOLS if profile.bank_profile_candidate else specs
TOOL_BY_NAME={x.name:x for x in TOOLS}
