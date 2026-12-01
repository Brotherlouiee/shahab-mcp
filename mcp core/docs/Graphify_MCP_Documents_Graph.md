# گراف دانش اسناد توسعه MCP شهاب

این فایل نمایش کامل گراف Graphify است. JSON کامل هر گره، هر پیوند و هر ابرپیوند در بخش‌های زیر آمده است؛ فراداده‌های گراف نیز در سربرگ حفظ شده‌اند.

## فراداده گراف

```json
{
  "directed": true,
  "multigraph": true,
  "graph": {
    "hyperedges": [
      {
        "id": "named_15_tool_contract",
        "label": "Named 15-tool MCP contract",
        "nodes": [
          "docs_bank_public_mcp_development_playbook_tool_sitemap",
          "docs_bank_public_mcp_development_playbook_tool_categories",
          "docs_bank_public_mcp_development_playbook_tool_list_pages",
          "docs_bank_public_mcp_development_playbook_tool_read_page",
          "docs_bank_public_mcp_development_playbook_tool_services",
          "docs_bank_public_mcp_development_playbook_tool_service_details",
          "docs_bank_public_mcp_development_playbook_tool_search",
          "docs_bank_public_mcp_development_playbook_tool_documents",
          "docs_bank_public_mcp_development_playbook_tool_read_document",
          "docs_bank_public_mcp_development_playbook_tool_digital_systems",
          "docs_bank_public_mcp_development_playbook_tool_contact",
          "docs_bank_public_mcp_development_playbook_tool_branches",
          "docs_bank_public_mcp_development_playbook_tool_news",
          "docs_bank_public_mcp_development_playbook_tool_rss",
          "docs_bank_public_mcp_development_playbook_tool_faq"
        ],
        "relation": "form",
        "confidence": "EXTRACTED",
        "confidence_score": 1.0,
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "84-100"
      }
    ],
    "schema_version": 1,
    "graphify_version": "0.9.124"
  }
}
```

## منشأ استخراج و اعتبارسنجی

- نسخه Graphify CLI: `0.9.124`.
- گردش اجرا: استخراج معنایی Graphify از دو سند مشخص‌شده، اصلاح هدفمند همان استخراج بر اساس ممیزی، سپس ساخت جهت‌دار و خوشه‌بندی با API داخلی Graphify (`build_from_json`, `cluster`, `score_all`, `to_json`)، و کنترل با CLI (`diagnose multigraph`, `explain`, `export html`).
- گراف قبلی به‌عنوان ورودی استخراج استفاده نشد؛ تنها استخراج فعلی از دو سند مرجع مبنا بود.
- فرمان‌های CLI اجراشده: `uv tool run --from graphifyy graphify --version`; `uv tool run --from graphifyy graphify diagnose multigraph --graph graphify-out/graph.json --json`; `uv tool run --from graphifyy graphify explain ... --graph graphify-out/graph.json`; `uv tool run --from graphifyy graphify export html --graph graphify-out/graph.json --labels graphify-out/.graphify_labels.json`.
- کنترل ارجاعات: همه مسیرهای منبع به یکی از دو سند زیر می‌رسند؛ هر ارجاع شماره‌خط در محدوده خطوط غیرخالی سند متناظر است. شناسه‌ها یکتا هستند، مقصد همه پیوندها معتبر است، هیچ گره جداافتاده‌ای باقی نمانده، و ۱۵ ابزار به‌صورت گره مستقل وجود دارند. روابط `EXTRACTED` و `INFERRED` و امتیاز اطمینان در JSON حفظ شده‌اند.
- منع مطلق خزشگر به‌صورت قاعده مستقل ثبت شده و هیچ یالی مجوز خزش، پیمایش بازگشتی یا گردآوری انبوه ایجاد نمی‌کند. محدودیت درخواست مستقیم HTTPS GET نیز گره مجزایی است.

### منابع ورودی

- `SHAHAB_MCP_ENGINEERING_LESSONS.md` — SHA-256 `32210d0013c9f7261500a72e78e7bd9799c0ae727d300c53a346ec69bfe5b447`
- `BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md` — SHA-256 `bd313dfee9dcaaa717f30908fdd99a5f04790e0453923590e3cb8eea42ca606a`

### آمار گراف

| شاخص | مقدار |
|---|---:|
| گره | 37 |
| پیوند خام | 87 |
| ابرپیوند | 1 |
| خوشه | 9 |
| ابزار مستقل | 15 از ۱۵ |

### کنترل ابزارها

`branches`, `categories`, `contact`, `digital_systems`, `documents`, `faq`, `list_pages`, `news`, `read_document`, `read_page`, `rss`, `search`, `service_details`, `services`, `sitemap`

## گره‌ها

### 1. Tool sitemap

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_sitemap",
  "label": "Tool sitemap",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Inputs: refresh, limit, page_token. Method: Read actual menu/submenu/footer/sitemap; maintain independent node and edge IDs and external references. Positive test: Test real map, multiple pages, preserved parent relations, and explicit gaps.",
  "file_type": "concept",
  "norm_label": "tool sitemap",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "86",
      "original_label": "Tool sitemap",
      "original_description": "Inputs: refresh, limit, page_token. Method: Read actual menu/submenu/footer/sitemap; maintain independent node and edge IDs and external references. Positive test: Test real map, multiple pages, preserved parent relations, and explicit gaps."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "86",
  "source_url": null
}
```

### 2. Four-layer boundaries

```json
{
  "id": "docs_bank_public_mcp_development_playbook_four_layer_boundaries",
  "label": "Four-layer boundaries",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Keep the generic shared core, shared banking layer, bank Profile, and bank Adapter in distinct roles; reuse shared code and do not duplicate it in bank-specific adapters.",
  "file_type": "concept",
  "norm_label": "four-layer boundaries",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "19",
      "original_label": "Four-layer boundaries",
      "original_description": "Architecture consists of shared generic core, shared banking contract/model, bank Profile, and bank-specific Adapter. Generic and banking logic stay in their respective layers."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "20,23-24,112",
      "original_label": "Shared four-layer architecture and code reuse",
      "original_description": "Consume generic code from the reference Wheel, not copied source; keep other-bank data out of runtime. Use four layers: generic core, shared banking layer, Profile, Adapter. Do not duplicate shared logic or force bank exceptions into core; document actual core gaps rather than parallelizing."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "19",
  "source_url": null
}
```

### 3. Time, cost, and rework measurement

```json
{
  "id": "docs_bank_public_mcp_development_playbook_time_cost_and_rework_measurement",
  "label": "Time, cost, and rework measurement",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Measure wall time through delivery, including wait, network, debug and tests; track active/test/wait separately, use monotonic process timing and UTC across pauses, and do not reset. Record rework and actual cost; use NOT_MEASURED when unavailable and avoid savings claims without comparable evidence.",
  "file_type": "concept",
  "norm_label": "time, cost, and rework measurement",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "42-44,47,49,51,168,170",
      "original_label": "Time, cost, and rework measurement",
      "original_description": "Wall time spans command acceptance through installed deliverable and tests, including waiting, network and debugging. Record active/discovery/test/wait separately; use monotonic process timing and UTC across pauses; do not reset. Checkpoint measures rework and cost from actual usage; use NOT_MEASURED when unavailable and do not infer savings."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "188-189,191-195,197-198,200",
      "original_label": "Time, cost, and rework evidence",
      "original_description": "Measure wall time through delivery, distinguishing active work, waiting and test runtime. Start before first action, record first code change and group times, do not reset, and avoid repeated attempts/reinstalls without new evidence. Benchmark comparable conditions; unknown cost stays unmeasured."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "42-44,47,49,51,168,170",
  "source_url": null
}
```

### 4. Fixed 20-question gaps

```json
{
  "id": "docs_bank_public_mcp_development_playbook_fixed_20_question_gaps",
  "label": "Fixed 20-question gaps",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Repeat the approved question set, plan, rubric and conditions; score correctness, completeness, source traceability, freshness and tool execution. Attribute gaps distinctly and do not equate answer quality with engineering acceptance.",
  "file_type": "concept",
  "norm_label": "fixed 20-question gaps",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "78,146,148,150,152,154,156",
      "original_label": "Fixed 20-question gaps",
      "original_description": "At each phase run the approved 20 questions with the same plan/rubric/conditions; use real SDK/STDIO and test unused tools separately. Score correctness, completeness, source traceability, freshness and tool execution; classify deductions and keep source limitations distinct from code/integration/retrieval/test gaps."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "179-184",
      "original_label": "Fixed 20-question evaluation and gap attribution",
      "original_description": "Repeat the approved 20 questions, plan and rubric; score five dimensions and attribute deductions by code, integration, retrieval/extraction, source limitation, test or unknown. Do not equate answer quality with engineering acceptance; test unused tools and invalid Persian traces separately."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "78,146,148,150,152,154,156",
  "source_url": null
}
```

### 5. Knowledge maintenance

```json
{
  "id": "docs_bank_public_mcp_development_playbook_knowledge_maintenance",
  "label": "Knowledge maintenance",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Return evidence-backed reusable lesson candidates; update shared knowledge only after steward review, merge duplicates, retain experiment evidence elsewhere, and do not promote unproven suggestions.",
  "file_type": "concept",
  "norm_label": "knowledge maintenance",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "162,164",
      "original_label": "Knowledge maintenance",
      "original_description": "At mission end return evidence, outcome and a reusable lesson candidate with cause, owner layer and test evidence. Rebuild the graph from the complete current documents with the real CLI and record source hashes/tool version; an old graph is stale."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "21,202,204",
      "original_label": "Knowledge base maintenance and provenance",
      "original_description": "Shared knowledge changes require steward line-by-line review; development returns evidence-backed lesson candidates. Keep experiment reports/evidence/status in other records, merge duplicates, and do not promote unproven suggestions to established lessons."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "162,164",
  "source_url": null
}
```

### 6. Core reuse without parallel implementation

```json
{
  "id": "docs_bank_public_mcp_development_playbook_core_reuse_without_parallel_implementation",
  "label": "Core reuse without parallel implementation",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Use existing core capabilities; do not copy code or create parallel paths. Do not put banking logic in generic core. In a fixed-core mission, document real gaps and do not conceal them with copied code; remove parallel implementation only after preserving behavior.",
  "file_type": "concept",
  "norm_label": "core reuse without parallel implementation",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "19,25-26",
      "original_label": "Core reuse without parallel implementation",
      "original_description": "Use existing core capabilities; do not copy code or create parallel paths. Do not put banking logic in generic core. In a fixed-core mission, document real gaps and do not conceal them with copied code; remove parallel implementation only after preserving behavior."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "19,25-26",
  "source_url": null
}
```

### 7. Live and regression content acceptance

```json
{
  "id": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "label": "Live and regression content acceptance",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Use technical MCP/STDIO tests, regression and live positive checks. Assert real content and provenance; fixtures/replay complement but do not replace live acceptance. Keep freshness, status, coverage and source limits distinct; verify Restart.",
  "file_type": "concept",
  "norm_label": "live and regression content acceptance",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "109,111,113,115-120,124-133,135",
      "original_label": "Live and regression content acceptance",
      "original_description": "Use shared runner, wheel/install checks, regression and live tests. Each tool with an active source needs real positive data and evidence; IDs come from list outputs, cached/historical items are not called live, and not_found is not positive. Gate also checks protocol, security, correctness, coverage, independence and safety."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "144-147,149-156,169-175",
      "original_label": "Live positive and regression acceptance",
      "original_description": "Run natural-question checks after technical MCP/STDIO tests; assert content, identity, IDs and fields. Real positive live evidence is required; replay/fixture complements regression but does not replace live value. Separate freshness, status, coverage and content; test restart and do not call cached responses fresh."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "109,111,113,115-120,124-133,135",
  "source_url": null
}
```

### 8. Absolute crawler ban and constrained source access

```json
{
  "id": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "label": "Absolute crawler ban and constrained source access",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 1,
  "community_name": "Absolute crawler ban and constrained source access",
  "contributor": null,
  "description": "Both documents prohibit crawler development/use, automatic traversal and bulk collection; the playbook owner mandate governs current work and allows only its explicitly bounded direct-source process.",
  "file_type": "rationale",
  "norm_label": "absolute crawler ban and constrained source access",
  "rationale": "The owner’s binding prohibition overrides any conflicting historical advice; targeted direct requests do not create crawler permission.",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "5",
      "original_label": "Absolute crawler ban and constrained source access",
      "original_description": "Owner mandate prohibits developing, installing, using, or running any crawler, including limited/targeted. Discovery is direct inspection of specified sitemap/menu/official API/feature URLs only; extract only that request response; automatic or recursive link traversal, frontier/BFS, and bulk collection are prohibited. The mandate overrides conflicting historical advice."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5",
      "original_label": "Historical document reiterates absolute crawler prohibition",
      "original_description": "Current domain is public official read-only HTTPS GET with no login, POST, financial or write operations. All crawler development/installation/execution, automatic/recursive traversal and bulk collection are prohibited. Direct specified requests and controlled redirects do not grant crawl authority; historical authentication/write chapters are future design knowledge only."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5",
  "source_url": null
}
```

### 9. Tool faq

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_faq",
  "label": "Tool faq",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 1,
  "community_name": "Absolute crawler ban and constrained source access",
  "contributor": null,
  "description": "Inputs: category_id, service_id, query, limit. Method: Use actual Q/A group; link question to category/service only with evidence. Positive test: Test multiple real pairs and filter; no fabricated association.",
  "file_type": "concept",
  "norm_label": "tool faq",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "100",
      "original_label": "Tool faq",
      "original_description": "Inputs: category_id, service_id, query, limit. Method: Use actual Q/A group; link question to category/service only with evidence. Positive test: Test multiple real pairs and filter; no fabricated association."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "100",
  "source_url": null
}
```

### 10. Tool read_page

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_read_page",
  "label": "Tool read_page",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 1,
  "community_name": "Absolute crawler ban and constrained source access",
  "contributor": null,
  "description": "Inputs: page_id, max_chars. Method: Resolve page identity and content root; preserve text, headings, tables, links, and truncation status. Positive test: Test text, structured page, and another family when present.",
  "file_type": "concept",
  "norm_label": "tool read_page",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "89",
      "original_label": "Tool read_page",
      "original_description": "Inputs: page_id, max_chars. Method: Resolve page identity and content root; preserve text, headings, tables, links, and truncation status. Positive test: Test text, structured page, and another family when present."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "89",
  "source_url": null
}
```

### 11. Tool branches

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_branches",
  "label": "Tool branches",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 1,
  "community_name": "Absolute crawler ban and constrained source access",
  "contributor": null,
  "description": "Inputs: province, city, branch_code, query, limit, page_token. Method: Use official HTML/API/file; parse actual headers/cells with table fallback; preserve branch code as string and filter. Positive test: Test two cities when present, one branch/code, and pagination.",
  "file_type": "concept",
  "norm_label": "tool branches",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "97",
      "original_label": "Tool branches",
      "original_description": "Inputs: province, city, branch_code, query, limit, page_token. Method: Use official HTML/API/file; parse actual headers/cells with table fallback; preserve branch code as string and filter. Positive test: Test two cities when present, one branch/code, and pagination."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "97",
  "source_url": null
}
```

### 12. Anonymous HTTPS GET only

```json
{
  "id": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "label": "Anonymous HTTPS GET only",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 1,
  "community_name": "Absolute crawler ban and constrained source access",
  "contributor": null,
  "description": "The current scope is 15 public information tools using anonymous HTTPS GET with valid TLS. POST is prohibited even for reads; login, banking operations, and writes are out of scope. The 60-minute and 7–8 banks/day goals are unproven; owner sets the mission cap, and acceptance and speed are reported separately.",
  "file_type": "rationale",
  "norm_label": "anonymous https get only",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "7",
      "original_label": "Anonymous HTTPS GET only",
      "original_description": "The current scope is 15 public information tools using anonymous HTTPS GET with valid TLS. POST is prohibited even for reads; login, banking operations, and writes are out of scope. The 60-minute and 7–8 banks/day goals are unproven; owner sets the mission cap, and acceptance and speed are reported separately."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7",
  "source_url": null
}
```

### 13. Tool list_pages

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_list_pages",
  "label": "Tool list_pages",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 2,
  "community_name": "Tool categories",
  "contributor": null,
  "description": "Inputs: category_id, include_descendants, limit, page_token. Method: Read registry and category listing, including descendants and pagination. Positive test: Test two categories or all available categories; no duplicates or omissions.",
  "file_type": "concept",
  "norm_label": "tool list_pages",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "88",
      "original_label": "Tool list_pages",
      "original_description": "Inputs: category_id, include_descendants, limit, page_token. Method: Read registry and category listing, including descendants and pagination. Positive test: Test two categories or all available categories; no duplicates or omissions."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "88",
  "source_url": null
}
```

### 14. Tool categories

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_categories",
  "label": "Tool categories",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 2,
  "community_name": "Tool categories",
  "contributor": null,
  "description": "Inputs: parent_id, query, limit. Method: Use sitemap registry and bank taxonomy; distinguish official from internal groups; derive readiness from valid graph. Positive test: Assert real parent/child relation and title search.",
  "file_type": "concept",
  "norm_label": "tool categories",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "87",
      "original_label": "Tool categories",
      "original_description": "Inputs: parent_id, query, limit. Method: Use sitemap registry and bank taxonomy; distinguish official from internal groups; derive readiness from valid graph. Positive test: Assert real parent/child relation and title search."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "87",
  "source_url": null
}
```

### 15. Stable identifiers, registry, and restart

```json
{
  "id": "docs_bank_public_mcp_development_playbook_stable_identifiers_registry_and_restart",
  "label": "Stable identifiers, registry, and restart",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 2,
  "community_name": "Tool categories",
  "contributor": null,
  "description": "Persist official routes, identifiers and relationships; separate discovery from execution. Tools resolve independently, issued identifiers remain usable after Restart, and cache is not a correctness prerequisite.",
  "file_type": "concept",
  "norm_label": "stable identifiers, registry, and restart",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "33-34,57,119",
      "original_label": "Stable identifiers, registry, and restart",
      "original_description": "Keep official route maps, identifiers and parent/child relations stable. Separate discovery from runtime; each tool can resolve a route independently from registry or a specified direct source; issued IDs survive restart and cache is not a correctness prerequisite."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "34,69-70,105,153,172",
      "original_label": "Stable registry identifiers and restart",
      "original_description": "Persist official routes, entity IDs and relationships; distinguish missing source data from extraction failure. Each tool must work independently, and IDs issued before restart must remain usable in a real second process."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "33-34,57,119",
  "source_url": null
}
```

### 16. Cache, errors, freshness, and evidence provenance

```json
{
  "id": "docs_bank_public_mcp_development_playbook_cache_errors_freshness_and_evidence_provenance",
  "label": "Cache, errors, freshness, and evidence provenance",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 2,
  "community_name": "Tool categories",
  "contributor": null,
  "description": "Separate transport/source/parser errors; HTTP 200 alone is insufficient. Preserve raw response bytes, URL, time, status and hash; cached results refer to the original capture and retain per-event provenance. Apply cache freshness to source observations.",
  "file_type": "concept",
  "norm_label": "cache, errors, freshness, and evidence provenance",
  "source_evidence": [
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "46-52,54,56",
      "original_label": "Cache, errors, freshness, and evidence provenance",
      "original_description": "Separate transport, source access, format and parser errors; HTTP 200 alone does not establish valid content. Save raw response bytes with URL, time, HTTP/TLS status and hash; relate cached responses to the original capture. Preserve per-event provenance even when body bytes match."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "46-52,54,56,137-139",
      "original_label": "Cache, errors, freshness, provenance",
      "original_description": "Keep DNS/TCP/TLS/HTTP/redirect errors distinct; preserve raw-body hash and request provenance. Cache refers to original capture, each retrieval event retains its own origin, and cached freshness must reflect the original observation."
    }
  ],
  "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
  "source_location": "46-52,54,56",
  "source_url": null
}
```

### 17. Tool services

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_services",
  "label": "Tool services",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 3,
  "community_name": "Tool services",
  "contributor": null,
  "description": "Inputs: category_id, limit, page_token. Method: Extract official cards from specified source; use direct route per known family. Positive test: List each known family and distinguish index pages from services.",
  "file_type": "concept",
  "norm_label": "tool services",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "90",
      "original_label": "Tool services",
      "original_description": "Inputs: category_id, limit, page_token. Method: Extract official cards from specified source; use direct route per known family. Positive test: List each known family and distinguish index pages from services."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "90",
  "source_url": null
}
```

### 18. Tool documents

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_documents",
  "label": "Tool documents",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 3,
  "community_name": "Tool services",
  "contributor": null,
  "description": "Inputs: category_id, service_id, page_id, document_type, limit. Method: Use official document routes in Profile and cold state; support forms/guides/reports/news, opaque IDs and official links. Positive test: Assert real document ID and relation to page or service.",
  "file_type": "concept",
  "norm_label": "tool documents",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "93",
      "original_label": "Tool documents",
      "original_description": "Inputs: category_id, service_id, page_id, document_type, limit. Method: Use official document routes in Profile and cold state; support forms/guides/reports/news, opaque IDs and official links. Positive test: Assert real document ID and relation to page or service."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "93",
  "source_url": null
}
```

### 19. Document and service family integrity

```json
{
  "id": "docs_bank_public_mcp_development_playbook_document_and_service_family_integrity",
  "label": "Document and service family integrity",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 3,
  "community_name": "Tool services",
  "contributor": null,
  "description": "Keep service families and index/detail relationships; use direct family routes. Keep official document routes in Profile and support cold-state document listing followed by reading through an opaque document ID.",
  "file_type": "concept",
  "norm_label": "document and service family integrity",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "90-94",
      "original_label": "Document and service family integrity",
      "original_description": "Keep service families and index/detail relationships; use direct family routes. Keep official document routes in Profile and support cold-state document listing followed by reading through an opaque document ID."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "90-94",
  "source_url": null
}
```

### 20. Tool read_document

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_read_document",
  "label": "Tool read_document",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 4,
  "community_name": "Tool service_details",
  "contributor": null,
  "description": "Inputs: document_id, page_range, sheet, max_rows, max_chars. Method: Use shared extraction when present; support PDF/XLSX only when real; check MIME/signature, size/unpack, text quality and required OCR. Positive test: Read real file for each supported format and assert hash/text/table; do not generalize XLSX support to XLS.",
  "file_type": "concept",
  "norm_label": "tool read_document",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "94",
      "original_label": "Tool read_document",
      "original_description": "Inputs: document_id, page_range, sheet, max_rows, max_chars. Method: Use shared extraction when present; support PDF/XLSX only when real; check MIME/signature, size/unpack, text quality and required OCR. Positive test: Read real file for each supported format and assert hash/text/table; do not generalize XLSX support to XLS."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "94",
  "source_url": null
}
```

### 21. Tool service_details

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_service_details",
  "label": "Tool service_details",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 4,
  "community_name": "Tool service_details",
  "contributor": null,
  "description": "Inputs: service_id. Method: Use shared general extraction and bank-specific mapping; preserve index/child relations; specialty fields only when needed, with honest fallback. Positive test: For each available permitted family assert identity, main content, constraints/fields, and source.",
  "file_type": "concept",
  "norm_label": "tool service_details",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "91",
      "original_label": "Tool service_details",
      "original_description": "Inputs: service_id. Method: Use shared general extraction and bank-specific mapping; preserve index/child relations; specialty fields only when needed, with honest fallback. Positive test: For each available permitted family assert identity, main content, constraints/fields, and source."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "91",
  "source_url": null
}
```

### 22. Public content, tables, and financial fields

```json
{
  "id": "docs_bank_public_mcp_development_playbook_public_content_tables_and_financial_fields",
  "label": "Public content, tables, and financial fields",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 4,
  "community_name": "Tool service_details",
  "contributor": null,
  "description": "Preserve titles, paragraphs, lists, headered tables, links and provenance. Extract financial fields only with evidence and constraints; distinguish missing data, parse failure, conflicts, units and numeric semantics.",
  "file_type": "concept",
  "norm_label": "public content, tables, and financial fields",
  "source_evidence": [
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "60-63,65-74",
      "original_label": "Public content, tables, and financial fields",
      "original_description": "Preserve main content, titles, paragraphs, lists, headered tables, valid links, and provenance. Retain general extraction alongside specialty fields. Report observed financial values with constraints; keep amount, basis, unit, rate, term and restrictions distinct; distinguish missing data, extraction failure, conflict, null and zero."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "60-63,65-74",
      "original_label": "Content extraction and financial semantics",
      "original_description": "General extraction preserves titles/text/lists/headered tables/valid links with provenance. Financial fields require evidence and constraints; missing fields do not prove absence. Preserve units and distinguish numeric meaning, conflicts and identifiers."
    }
  ],
  "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
  "source_location": "60-63,65-74",
  "source_url": null
}
```

### 23. PDF and XLSX quality controls

```json
{
  "id": "docs_bank_public_mcp_development_playbook_pdf_and_xlsx_quality_controls",
  "label": "PDF and XLSX quality controls",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 4,
  "community_name": "Tool service_details",
  "contributor": null,
  "description": "Preserve workbook cell relationships, units, dates and precision. For PDF distinguish valid receipt from adequate text extraction; record low-text pages and use OCR only when needed, permitted and tested. Reuse shared PDF/XLSX support.",
  "file_type": "concept",
  "norm_label": "pdf and xlsx quality controls",
  "source_evidence": [
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "77-79,86",
      "original_label": "PDF and XLSX quality controls",
      "original_description": "Preserve workbook cell coordinates/relationships, units, dates, provenance and numeric precision; distinguish zero/missing/drift. For PDF separately assess valid receipt and text extraction, page count and low-text pages; use OCR only when needed, permitted and tested. Validate MIME/signature and size; generic PDF/XLSX parsing should use core capability."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "77-79,86",
      "original_label": "PDF/XLSX and text extraction quality",
      "original_description": "Validate workbook structure, cell coordinates/units/provenance and numeric precision. For PDF distinguish receipt from adequate text extraction; record low-text pages and use only permitted tested OCR. Generic PDF/XLSX capability should be reused."
    }
  ],
  "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
  "source_location": "77-79,86",
  "source_url": null
}
```

### 24. Tool contact

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_contact",
  "label": "Tool contact",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 5,
  "community_name": "Tool contact",
  "contributor": null,
  "description": "Inputs: channel_type, department. Method: Use contact/organization sources and channel purpose; never submit forms. Positive test: Match phone/channel and filter to official source.",
  "file_type": "concept",
  "norm_label": "tool contact",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "96",
      "original_label": "Tool contact",
      "original_description": "Inputs: channel_type, department. Method: Use contact/organization sources and channel purpose; never submit forms. Positive test: Match phone/channel and filter to official source."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "96",
  "source_url": null
}
```

### 25. Tool digital_systems

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
  "label": "Tool digital_systems",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 5,
  "community_name": "Tool contact",
  "contributor": null,
  "description": "Inputs: platform, query, service_id. Method: Shared parser with bank rules; capture official introduction, identity, version, capabilities, partner, URL and evidence. Positive test: Assert real system, platform filter, URL/evidence; unknown rather than guess; runtime out of scope.",
  "file_type": "concept",
  "norm_label": "tool digital_systems",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "95",
      "original_label": "Tool digital_systems",
      "original_description": "Inputs: platform, query, service_id. Method: Shared parser with bank rules; capture official introduction, identity, version, capabilities, partner, URL and evidence. Positive test: Assert real system, platform filter, URL/evidence; unknown rather than guess; runtime out of scope."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "95",
  "source_url": null
}
```

### 26. Digital systems and contact channels

```json
{
  "id": "docs_bank_public_mcp_development_playbook_digital_systems_and_contact_channels",
  "label": "Digital systems and contact channels",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 5,
  "community_name": "Tool contact",
  "contributor": null,
  "description": "Verify official digital-system identity, version, capabilities, partner, platform and URL; distinguish public identification from private execution/authentication. Map contact channel/purpose to official evidence and do not submit forms.",
  "file_type": "concept",
  "norm_label": "digital systems and contact channels",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "95-96",
      "original_label": "Digital systems and contact channels",
      "original_description": "For digital systems capture official identity, version, capabilities, partner, URL and evidence; unknown details remain unknown and runtime is out of scope. Contact reports channel and department from official sources and does not submit forms."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "76,80,85,109,159",
      "original_label": "Digital systems/contact evidence",
      "original_description": "Verify system identity separately from version/capability/access route and platform; do not infer identity from a link or app label. Extract contacts from labeled text or valid tel, normalize digits but preserve label/provenance. Do not submit forms; distinguish public identification from private execution/authentication."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "95-96",
  "source_url": null
}
```

### 27. Tool rss

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_rss",
  "label": "Tool rss",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 6,
  "community_name": "Tool news",
  "contributor": null,
  "description": "Inputs: feed_id, limit. Method: Discover official alternate/feed and persist route; parse XML elements with is not None, namespace, date and description. Positive test: Discover then read actual feed_id, or document bounded search proving none found.",
  "file_type": "concept",
  "norm_label": "tool rss",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "99",
      "original_label": "Tool rss",
      "original_description": "Inputs: feed_id, limit. Method: Discover official alternate/feed and persist route; parse XML elements with is not None, namespace, date and description. Positive test: Discover then read actual feed_id, or document bounded search proving none found."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "99",
  "source_url": null
}
```

### 28. Tool news

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_news",
  "label": "Tool news",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 6,
  "community_name": "Tool news",
  "contributor": null,
  "description": "Inputs: query, category_id, from_date, to_date, limit, page_token. Method: Use index/archive and actual publication dates; link detail by page_id; sort and filter dates before limit. Positive test: Test multiple real news items, dates, filters, and reading detail.",
  "file_type": "concept",
  "norm_label": "tool news",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "98",
      "original_label": "Tool news",
      "original_description": "Inputs: query, category_id, from_date, to_date, limit, page_token. Method: Use index/archive and actual publication dates; link detail by page_id; sort and filter dates before limit. Positive test: Test multiple real news items, dates, filters, and reading detail."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "98",
  "source_url": null
}
```

### 29. News and RSS correctness

```json
{
  "id": "docs_bank_public_mcp_development_playbook_news_and_rss_correctness",
  "label": "News and RSS correctness",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 6,
  "community_name": "Tool news",
  "contributor": null,
  "description": "Sort and filter by actual publication date before limit; observation date is not publication date. Separate RSS discovery, XML retrieval and item parsing; validate XML date/description and distinguish empty feeds from parser errors.",
  "file_type": "concept",
  "norm_label": "news and rss correctness",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "98-99",
      "original_label": "News and RSS correctness",
      "original_description": "Use actual publication dates and sort/filter before limit; observation date is not publication date. Separate RSS discovery, XML retrieval, item extraction and error handling; validate namespace/date/description and distinguish empty feed from parser defect."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "81,87",
      "original_label": "News/RSS dates and parsing",
      "original_description": "Check RSS/Atom XML element existence with is not None and validate date/description against XML. Sort/filter news by actual publication date before limit; separately test feed discovery, retrieval, item extraction and error handling."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "98-99",
  "source_url": null
}
```

### 30. Installed Profile path and artifact boundary

```json
{
  "id": "docs_bank_public_mcp_development_playbook_installed_profile_path_and_artifact_boundary",
  "label": "Installed Profile path and artifact boundary",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 7,
  "community_name": "Installed Profile path and artifact boundary",
  "contributor": null,
  "description": "In installed Wheel acceptance, find the external bank-owned Profile by explicit path independently of module location; PYTHONPATH or editable success does not prove independent installation.",
  "file_type": "concept",
  "norm_label": "installed profile path and artifact boundary",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "23",
      "original_label": "Installed Profile path and artifact boundary",
      "original_description": "In installed Wheel acceptance, find the external bank-owned Profile by explicit path independently of module location; PYTHONPATH or editable success does not prove independent installation."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "23",
  "source_url": null
}
```

### 31. Pinned wheel and independent install verification

```json
{
  "id": "docs_bank_public_mcp_development_playbook_pinned_wheel_and_independent_install_verification",
  "label": "Pinned wheel and independent install verification",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 7,
  "community_name": "Installed Profile path and artifact boundary",
  "contributor": null,
  "description": "Use the versioned reference Wheel and exact dependency in an independent environment. Verify installed metadata/version, SHA-256, pip check, actual import path and absence of vendored core; do not treat editable/PYTHONPATH as independent acceptance or upgrade automatically.",
  "file_type": "concept",
  "norm_label": "pinned wheel and independent install verification",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "21-24",
      "original_label": "Pinned wheel and independent install verification",
      "original_description": "Verify the core version from pyproject and reference Wheel; use a compatible Python, exact bank dependency metadata, same reference artifact, independent environment, pip check, installed metadata/version agreement, SHA-256, actual import path, no vendoring, and no automatic upgrade. Editable/PYTHONPATH is not independent Wheel acceptance."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "20,92,111",
      "original_label": "Wheel pinning and integrity",
      "original_description": "Use the reference Wheel and exact bank dependency; check installed metadata/version, SHA-256, import path, absence of vendored core, and independent installation. Historical versions are archives; upgrades require tests and latest is not automatic."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "21-24",
  "source_url": null
}
```

### 32. Tool search

```json
{
  "id": "docs_bank_public_mcp_development_playbook_tool_search",
  "label": "Tool search",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 8,
  "community_name": "Tool search",
  "contributor": null,
  "description": "Inputs: query, category_id, content_type, limit. Method: Search valid bank corpus and registered docs, official search if present or registered text/title/summary; UTF-8 normalization must not alter evidence. Positive test: Use real Persian query, navigate result to detail, distinguish no-match, state coverage.",
  "file_type": "concept",
  "norm_label": "tool search",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "92",
      "original_label": "Tool search",
      "original_description": "Inputs: query, category_id, content_type, limit. Method: Search valid bank corpus and registered docs, official search if present or registered text/title/summary; UTF-8 normalization must not alter evidence. Positive test: Use real Persian query, navigate result to detail, distinguish no-match, state coverage."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "92",
  "source_url": null
}
```

### 33. Persian normalization and search

```json
{
  "id": "docs_bank_public_mcp_development_playbook_persian_normalization_and_search",
  "label": "Persian normalization and search",
  "_origin": "semantic",
  "author": null,
  "captured_at": null,
  "community": 8,
  "community_name": "Tool search",
  "contributor": null,
  "description": "Search registered/official content with UTF-8 normalization that does not alter evidence. Test real Persian input through CLI/STDIO/SDK and inspect raw traces for corruption.",
  "file_type": "concept",
  "norm_label": "persian normalization and search",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "92",
      "original_label": "Persian normalization and search",
      "original_description": "Search the valid registered corpus or official search with UTF-8 normalization that does not alter evidence. Positive check uses a real Persian query, result-to-detail navigation, separate no-match, and stated coverage."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "158,182",
      "original_label": "Persian search and normalization",
      "original_description": "Test actual Persian input and output through CLI/STDIO/SDK as UTF-8 and inspect raw traces; corruption invalidates that scenario and requires rerun."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "92",
  "source_url": null
}
```

### 34. Evidence-limited retry and stop rule

```json
{
  "id": "docs_bank_public_mcp_development_playbook_evidence_limited_retry_and_stop",
  "label": "Evidence-limited retry and stop rule",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "After an initial failure, try one permitted alternative only when it has a different cause or evidence; without new evidence do not repeat the same attempt. If time or evidence is insufficient, report PARTIAL/NOT_RUN or the unresolved barrier; do not bypass gates or continue an unbounded repair loop.",
  "file_type": "rationale",
  "norm_label": "evidence-limited retry and stop rule",
  "rationale": "Bounded retry prevents repeat work without new evidence and prevents time pressure from becoming a reason to bypass acceptance.",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "49,78",
      "original_label": "Evidence-limited retry and stop rule",
      "original_description": "One different evidence-based alternative; no repeated attempt without new evidence; stop at time cap and report actual barrier."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "147,200",
      "original_label": "Evidence-limited retry and stop rule",
      "original_description": "After one targeted retest and regression stop; time-box, checkpoint and do not repeat repairs/reinstalls without evidence."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "49,78",
  "source_url": null
}
```

### 35. Mission timer and checkpoint

```json
{
  "id": "docs_bank_public_mcp_development_playbook_mission_timer_checkpoint",
  "label": "Mission timer and checkpoint",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Measure wall time from accepted command through installed files and test outcome, including waits and failures; use monotonic timing per process and UTC across pauses, do not reset, and log work groups. Preserve a unique timer/checkpoint path, mission ID and token; update the checkpoint atomically after each capability and include evidence/status/next action.",
  "file_type": "concept",
  "norm_label": "mission timer and checkpoint",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "42-44,47,49,51,160,164",
      "original_label": "Mission timer and checkpoint",
      "original_description": "Track full mission wall time and categories; use stable mission ID and checkpoint with evidence and next action."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "188-189,191-195,197-198,200",
      "original_label": "Mission timer and checkpoint",
      "original_description": "Distinguish total wall time from test runtime; measure active/wait/test and rework; timer starts before first action and does not reset."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "42-44,47,49,51,160,164",
  "source_url": null
}
```

### 36. Mission preflight, owner inputs, and ambiguity gate

```json
{
  "id": "docs_bank_public_mcp_development_playbook_mission_preflight_owner_inputs_ambiguity_gate",
  "label": "Mission preflight, owner inputs, and ambiguity gate",
  "author": null,
  "captured_at": null,
  "community": 0,
  "community_name": "Live and regression content acceptance",
  "contributor": null,
  "description": "Use the shared core/Wheel and current documents as references; collect owner-provided bank identity, approved domain, destination/core paths, reference Wheel version/hash, mission type and time cap. Resolve material authorization, identity, domain or path ambiguity before writing; verify extractable environment details independently.",
  "file_type": "concept",
  "norm_label": "mission preflight, owner inputs, and ambiguity gate",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "11,13",
      "original_label": "Mission preflight, owner inputs, and ambiguity gate",
      "original_description": "Owner inputs include bank identity/domain/project/core path/Wheel version and hash/time cap/mission type; resolve material identity/authorization/path ambiguity before writing."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "11,13",
  "source_url": null
}
```

### 37. Pre-code graph, source, API, and capability lookup

```json
{
  "id": "docs_bank_public_mcp_development_playbook_precode_knowledge_and_capability_lookup",
  "label": "Pre-code graph, source, API, and capability lookup",
  "author": null,
  "captured_at": null,
  "community": 3,
  "community_name": "Tool services",
  "contributor": null,
  "description": "Use a valid graph to find the relevant passage, then inspect current source text and the real core API. Before coding, identify the installed capability and its inputs/outputs; bound initial investigation and avoid repeating research without evidence of change. Lessons also direct checking shared functions/contracts before implementation.",
  "file_type": "concept",
  "norm_label": "pre-code graph, source, api, and capability lookup",
  "source_evidence": [
    {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "55,61",
      "original_label": "Pre-code graph, source, API, and capability lookup",
      "original_description": "Read graph then exact text/API; establish installed capability/inputs/outputs before coding and stop when evidence is found."
    },
    {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "25-26",
      "original_label": "Pre-code graph, source, API, and capability lookup",
      "original_description": "Check shared function, request/response contract and known errors before implementation; do not repeat proven research absent source-change evidence."
    }
  ],
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "55,61",
  "source_url": null
}
```

## پیوندها

### 1. Absolute crawler ban and constrained source access → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,7",
  "weight": 1.0
}
```

### 2. Four-layer boundaries → Core reuse without parallel implementation

```json
{
  "source": "docs_bank_public_mcp_development_playbook_four_layer_boundaries",
  "target": "docs_bank_public_mcp_development_playbook_core_reuse_without_parallel_implementation",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "19",
  "weight": 1.0
}
```

### 3. Pinned wheel and independent install verification → Installed Profile path and artifact boundary

```json
{
  "source": "docs_bank_public_mcp_development_playbook_pinned_wheel_and_independent_install_verification",
  "target": "docs_bank_public_mcp_development_playbook_installed_profile_path_and_artifact_boundary",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "23",
  "weight": 1.0
}
```

### 4. Public content, tables, and financial fields → PDF and XLSX quality controls

```json
{
  "source": "docs_bank_public_mcp_development_playbook_public_content_tables_and_financial_fields",
  "target": "docs_bank_public_mcp_development_playbook_pdf_and_xlsx_quality_controls",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
  "source_location": "86",
  "weight": 1.0
}
```

### 5. Tool branches → Public content, tables, and financial fields

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_branches",
  "target": "docs_bank_public_mcp_development_playbook_public_content_tables_and_financial_fields",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "97",
  "weight": 1.0
}
```

### 6. Tool categories → Stable identifiers, registry, and restart

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_categories",
  "target": "docs_bank_public_mcp_development_playbook_stable_identifiers_registry_and_restart",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "87",
  "weight": 1.0
}
```

### 7. Tool contact → Digital systems and contact channels

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_contact",
  "target": "docs_bank_public_mcp_development_playbook_digital_systems_and_contact_channels",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "96",
  "weight": 1.0
}
```

### 8. Tool digital_systems → Digital systems and contact channels

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
  "target": "docs_bank_public_mcp_development_playbook_digital_systems_and_contact_channels",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "95",
  "weight": 1.0
}
```

### 9. Tool documents → Document and service family integrity

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_documents",
  "target": "docs_bank_public_mcp_development_playbook_document_and_service_family_integrity",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "93",
  "weight": 1.0
}
```

### 10. Tool list_pages → Stable identifiers, registry, and restart

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_list_pages",
  "target": "docs_bank_public_mcp_development_playbook_stable_identifiers_registry_and_restart",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "88",
  "weight": 1.0
}
```

### 11. Tool news → News and RSS correctness

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_news",
  "target": "docs_bank_public_mcp_development_playbook_news_and_rss_correctness",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "98",
  "weight": 1.0
}
```

### 12. Tool read_document → PDF and XLSX quality controls

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
  "target": "docs_bank_public_mcp_development_playbook_pdf_and_xlsx_quality_controls",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "94",
  "weight": 1.0
}
```

### 13. Tool read_page → Public content, tables, and financial fields

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_read_page",
  "target": "docs_bank_public_mcp_development_playbook_public_content_tables_and_financial_fields",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "89",
  "weight": 1.0
}
```

### 14. Tool rss → News and RSS correctness

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_rss",
  "target": "docs_bank_public_mcp_development_playbook_news_and_rss_correctness",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "99",
  "weight": 1.0
}
```

### 15. Tool search → Persian normalization and search

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_search",
  "target": "docs_bank_public_mcp_development_playbook_persian_normalization_and_search",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "92",
  "weight": 1.0
}
```

### 16. Tool service_details → Document and service family integrity

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_service_details",
  "target": "docs_bank_public_mcp_development_playbook_document_and_service_family_integrity",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "91",
  "weight": 1.0
}
```

### 17. Tool services → Document and service family integrity

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_services",
  "target": "docs_bank_public_mcp_development_playbook_document_and_service_family_integrity",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "90",
  "weight": 1.0
}
```

### 18. Tool sitemap → Stable identifiers, registry, and restart

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_sitemap",
  "target": "docs_bank_public_mcp_development_playbook_stable_identifiers_registry_and_restart",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "86",
  "weight": 1.0
}
```

### 19. Tool branches → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_branches",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,97",
  "weight": 1.0
}
```

### 20. Tool branches → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_branches",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,97",
  "weight": 1.0
}
```

### 21. Tool categories → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_categories",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,87",
  "weight": 1.0
}
```

### 22. Tool categories → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_categories",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,87",
  "weight": 1.0
}
```

### 23. Tool contact → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_contact",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,96",
  "weight": 1.0
}
```

### 24. Tool contact → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_contact",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,96",
  "weight": 1.0
}
```

### 25. Tool digital_systems → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,95",
  "weight": 1.0
}
```

### 26. Tool digital_systems → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,95",
  "weight": 1.0
}
```

### 27. Tool documents → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_documents",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,93",
  "weight": 1.0
}
```

### 28. Tool documents → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_documents",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,93",
  "weight": 1.0
}
```

### 29. Tool faq → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_faq",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,100",
  "weight": 1.0
}
```

### 30. Tool faq → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_faq",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,100",
  "weight": 1.0
}
```

### 31. Tool list_pages → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_list_pages",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,88",
  "weight": 1.0
}
```

### 32. Tool list_pages → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_list_pages",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,88",
  "weight": 1.0
}
```

### 33. Tool news → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_news",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,98",
  "weight": 1.0
}
```

### 34. Tool news → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_news",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,98",
  "weight": 1.0
}
```

### 35. Tool read_document → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,94",
  "weight": 1.0
}
```

### 36. Tool read_document → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,94",
  "weight": 1.0
}
```

### 37. Tool read_page → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_read_page",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,89",
  "weight": 1.0
}
```

### 38. Tool read_page → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_read_page",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,89",
  "weight": 1.0
}
```

### 39. Tool rss → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_rss",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,99",
  "weight": 1.0
}
```

### 40. Tool rss → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_rss",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,99",
  "weight": 1.0
}
```

### 41. Tool search → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_search",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,92",
  "weight": 1.0
}
```

### 42. Tool search → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_search",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,92",
  "weight": 1.0
}
```

### 43. Tool service_details → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_service_details",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,91",
  "weight": 1.0
}
```

### 44. Tool service_details → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_service_details",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,91",
  "weight": 1.0
}
```

### 45. Tool services → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_services",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,90",
  "weight": 1.0
}
```

### 46. Tool services → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_services",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,90",
  "weight": 1.0
}
```

### 47. Tool sitemap → Absolute crawler ban and constrained source access

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_sitemap",
  "target": "docs_bank_public_mcp_development_playbook_absolute_crawler_ban_and_constrained_source_access",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "5,86",
  "weight": 1.0
}
```

### 48. Tool sitemap → Anonymous HTTPS GET only

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_sitemap",
  "target": "docs_bank_public_mcp_development_playbook_anonymous_https_get_only",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "7,86",
  "weight": 1.0
}
```

### 49. Live and regression content acceptance → Fixed 20-question gaps

```json
{
  "source": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "target": "docs_bank_public_mcp_development_playbook_fixed_20_question_gaps",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "78,118",
  "weight": 1.0
}
```

### 50. Time, cost, and rework measurement → Fixed 20-question gaps

```json
{
  "source": "docs_bank_public_mcp_development_playbook_time_cost_and_rework_measurement",
  "target": "docs_bank_public_mcp_development_playbook_fixed_20_question_gaps",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "42,49,78",
  "weight": 1.0
}
```

### 51. Tool service_details → Public content, tables, and financial fields

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_service_details",
  "target": "docs_bank_public_mcp_development_playbook_public_content_tables_and_financial_fields",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "91",
  "weight": 1.0
}
```

### 52. Live and regression content acceptance → Fixed 20-question gaps

```json
{
  "source": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "target": "docs_bank_public_mcp_development_playbook_fixed_20_question_gaps",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
  "source_location": "144,146,179",
  "weight": 1.0
}
```

### 53. Public content, tables, and financial fields → PDF and XLSX quality controls

```json
{
  "source": "docs_bank_public_mcp_development_playbook_public_content_tables_and_financial_fields",
  "target": "docs_bank_public_mcp_development_playbook_pdf_and_xlsx_quality_controls",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
  "source_location": "60,77-78",
  "weight": 1.0
}
```

### 54. Tool branches → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_branches",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "97,118",
  "weight": 1.0
}
```

### 55. Tool categories → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_categories",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "87,118",
  "weight": 1.0
}
```

### 56. Tool contact → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_contact",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "96,118",
  "weight": 1.0
}
```

### 57. Tool digital_systems → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "95,118",
  "weight": 1.0
}
```

### 58. Tool documents → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_documents",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "93,118",
  "weight": 1.0
}
```

### 59. Tool faq → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_faq",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "100,118",
  "weight": 1.0
}
```

### 60. Tool list_pages → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_list_pages",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "88,118",
  "weight": 1.0
}
```

### 61. Tool news → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_news",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "98,118",
  "weight": 1.0
}
```

### 62. Tool read_document → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "94,118",
  "weight": 1.0
}
```

### 63. Tool read_page → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_read_page",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "89,118",
  "weight": 1.0
}
```

### 64. Tool rss → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_rss",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "99,118",
  "weight": 1.0
}
```

### 65. Tool search → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_search",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "92,118",
  "weight": 1.0
}
```

### 66. Tool service_details → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_service_details",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "91,118",
  "weight": 1.0
}
```

### 67. Tool services → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_services",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "90,118",
  "weight": 1.0
}
```

### 68. Tool sitemap → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_tool_sitemap",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "_origin": "semantic",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "86,118",
  "weight": 1.0
}
```

### 69. Knowledge maintenance → Mission timer and checkpoint

```json
{
  "source": "docs_bank_public_mcp_development_playbook_knowledge_maintenance",
  "target": "docs_bank_public_mcp_development_playbook_mission_timer_checkpoint",
  "relation": "conceptually_related_to",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "162,164",
  "weight": 1.0
}
```

### 70. Mission timer and checkpoint → Time, cost, and rework measurement

```json
{
  "source": "docs_bank_public_mcp_development_playbook_mission_timer_checkpoint",
  "target": "docs_bank_public_mcp_development_playbook_time_cost_and_rework_measurement",
  "relation": "conceptually_related_to",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "42-44,47,49,51,164",
  "weight": 1.0
}
```

### 71. Pre-code graph, source, API, and capability lookup → Core reuse without parallel implementation

```json
{
  "source": "docs_bank_public_mcp_development_playbook_precode_knowledge_and_capability_lookup",
  "target": "docs_bank_public_mcp_development_playbook_core_reuse_without_parallel_implementation",
  "relation": "conceptually_related_to",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "55,61",
  "weight": 1.0
}
```

### 72. Evidence-limited retry and stop rule → Tool services

```json
{
  "source": "docs_bank_public_mcp_development_playbook_evidence_limited_retry_and_stop",
  "target": "docs_bank_public_mcp_development_playbook_tool_services",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.65,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "49,78,90",
  "weight": 1.0
}
```

### 73. Cache, errors, freshness, and evidence provenance → Tool categories

```json
{
  "source": "docs_bank_public_mcp_development_playbook_cache_errors_freshness_and_evidence_provenance",
  "target": "docs_bank_public_mcp_development_playbook_tool_categories",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "87,104",
  "weight": 1.0
}
```

### 74. Cache, errors, freshness, and evidence provenance → Tool list_pages

```json
{
  "source": "docs_bank_public_mcp_development_playbook_cache_errors_freshness_and_evidence_provenance",
  "target": "docs_bank_public_mcp_development_playbook_tool_list_pages",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "88,104",
  "weight": 1.0
}
```

### 75. Cache, errors, freshness, and evidence provenance → Tool read_page

```json
{
  "source": "docs_bank_public_mcp_development_playbook_cache_errors_freshness_and_evidence_provenance",
  "target": "docs_bank_public_mcp_development_playbook_tool_read_page",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "89,104",
  "weight": 1.0
}
```

### 76. Cache, errors, freshness, and evidence provenance → Tool services

```json
{
  "source": "docs_bank_public_mcp_development_playbook_cache_errors_freshness_and_evidence_provenance",
  "target": "docs_bank_public_mcp_development_playbook_tool_services",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "90,104",
  "weight": 1.0
}
```

### 77. Cache, errors, freshness, and evidence provenance → Tool service_details

```json
{
  "source": "docs_bank_public_mcp_development_playbook_cache_errors_freshness_and_evidence_provenance",
  "target": "docs_bank_public_mcp_development_playbook_tool_service_details",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "91,104",
  "weight": 1.0
}
```

### 78. Evidence-limited retry and stop rule → Core reuse without parallel implementation

```json
{
  "source": "docs_bank_public_mcp_development_playbook_evidence_limited_retry_and_stop",
  "target": "docs_bank_public_mcp_development_playbook_core_reuse_without_parallel_implementation",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "25-26,49,78",
  "weight": 1.0
}
```

### 79. Mission preflight, owner inputs, and ambiguity gate → Tool sitemap

```json
{
  "source": "docs_bank_public_mcp_development_playbook_mission_preflight_owner_inputs_ambiguity_gate",
  "target": "docs_bank_public_mcp_development_playbook_tool_sitemap",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "13,86",
  "weight": 1.0
}
```

### 80. Mission timer and checkpoint → Tool sitemap

```json
{
  "source": "docs_bank_public_mcp_development_playbook_mission_timer_checkpoint",
  "target": "docs_bank_public_mcp_development_playbook_tool_sitemap",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.75,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "47,86,160,164",
  "weight": 1.0
}
```

### 81. Evidence-limited retry and stop rule → Time, cost, and rework measurement

```json
{
  "source": "docs_bank_public_mcp_development_playbook_evidence_limited_retry_and_stop",
  "target": "docs_bank_public_mcp_development_playbook_time_cost_and_rework_measurement",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "49",
  "weight": 1.0
}
```

### 82. Evidence-limited retry and stop rule → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_evidence_limited_retry_and_stop",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "49,78,118,124-133,135",
  "weight": 1.0
}
```

### 83. Mission preflight, owner inputs, and ambiguity gate → Core reuse without parallel implementation

```json
{
  "source": "docs_bank_public_mcp_development_playbook_mission_preflight_owner_inputs_ambiguity_gate",
  "target": "docs_bank_public_mcp_development_playbook_core_reuse_without_parallel_implementation",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "11,13",
  "weight": 1.0
}
```

### 84. Mission timer and checkpoint → Live and regression content acceptance

```json
{
  "source": "docs_bank_public_mcp_development_playbook_mission_timer_checkpoint",
  "target": "docs_bank_public_mcp_development_playbook_live_and_regression_content_acceptance",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "47,49,118-120,160",
  "weight": 1.0
}
```

### 85. Pre-code graph, source, API, and capability lookup → Tool categories

```json
{
  "source": "docs_bank_public_mcp_development_playbook_precode_knowledge_and_capability_lookup",
  "target": "docs_bank_public_mcp_development_playbook_tool_categories",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "61,87",
  "weight": 1.0
}
```

### 86. Pre-code graph, source, API, and capability lookup → Tool services

```json
{
  "source": "docs_bank_public_mcp_development_playbook_precode_knowledge_and_capability_lookup",
  "target": "docs_bank_public_mcp_development_playbook_tool_services",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "61,90",
  "weight": 1.0
}
```

### 87. Pre-code graph, source, API, and capability lookup → Tool documents

```json
{
  "source": "docs_bank_public_mcp_development_playbook_precode_knowledge_and_capability_lookup",
  "target": "docs_bank_public_mcp_development_playbook_tool_documents",
  "relation": "conceptually_related_to",
  "confidence": "INFERRED",
  "confidence_score": 0.85,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "61,93",
  "weight": 1.0
}
```

## ابرپیوندها

### 1. Named 15-tool MCP contract

```json
{
  "id": "named_15_tool_contract",
  "label": "Named 15-tool MCP contract",
  "nodes": [
    "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "docs_bank_public_mcp_development_playbook_tool_categories",
    "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "docs_bank_public_mcp_development_playbook_tool_read_page",
    "docs_bank_public_mcp_development_playbook_tool_services",
    "docs_bank_public_mcp_development_playbook_tool_service_details",
    "docs_bank_public_mcp_development_playbook_tool_search",
    "docs_bank_public_mcp_development_playbook_tool_documents",
    "docs_bank_public_mcp_development_playbook_tool_read_document",
    "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "docs_bank_public_mcp_development_playbook_tool_contact",
    "docs_bank_public_mcp_development_playbook_tool_branches",
    "docs_bank_public_mcp_development_playbook_tool_news",
    "docs_bank_public_mcp_development_playbook_tool_rss",
    "docs_bank_public_mcp_development_playbook_tool_faq"
  ],
  "relation": "form",
  "confidence": "EXTRACTED",
  "confidence_score": 1.0,
  "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
  "source_location": "84-100"
}
```
