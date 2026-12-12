# Graphify MCP Documents Graph



## Graph Metadata

```json
{
  "graphify_version": "0.9.125",
  "hyperedges": [
    {
      "confidence": "EXTRACTED",
      "confidence_score": 1,
      "historical_source_location": "7,84,86,90-104",
      "id": "public_mcp_tool_surface",
      "label": "The 15 public read-only MCP tools",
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
      "source_evidence": [
        {
          "claim_status": "EXTRACTED",
          "proposition": "The approved Playbook names 15 public read-only MCP tools and lists the tool contract rows.",
          "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
          "source_location": "111-125"
        }
      ],
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "111-125"
    },
    {
      "confidence": "INFERRED",
      "confidence_score": 0.85,
      "id": "playbook_evidence_based_mission_delivery",
      "label": "چرخهٔ مستند از ورودی مرجع تا تحویل قابل بازتولید",
      "nodes": [
        "docs_bank_public_mcp_development_playbook_authoritative_inputs",
        "docs_bank_public_mcp_development_playbook_approved_source_identity",
        "docs_bank_public_mcp_development_playbook_wheel_provenance",
        "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
        "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
        "docs_bank_public_mcp_development_playbook_final_delivery_manifest"
      ],
      "relation": "form",
      "source_evidence": [
        {
          "claim_status": "INFERRED",
          "proposition": "The ordered evidence-based delivery cycle is synthesized from source-backed inputs, source identity, provenance, evidence-to-MCP flow, gate evidence, and final manifest.",
          "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
          "source_location": "11-19,23-31,76,134-142,213-219"
        }
      ],
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "11-19,23-31,76,134-142,213-219",
      "synthesis_rationale": "Synthesis across distinct Playbook sections; the source supports member concepts but does not state this exact cycle as one proposition."
    },
    {
      "confidence": "INFERRED",
      "confidence_score": 0.85,
      "id": "shahab_mcp_engineering_lessons_evidence_chain",
      "label": "زنجیره شواهد دریافت تا پذیرش",
      "nodes": [
        "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
        "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
        "docs_shahab_mcp_engineering_lessons_retrieval_quality",
        "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels"
      ],
      "relation": "form",
      "source_evidence": [
        {
          "claim_status": "INFERRED",
          "proposition": "The evidence chain from raw response provenance through framing and retrieval to acceptance is synthesized across separate lessons.",
          "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
          "source_location": "52-56,170-192,174-220"
        }
      ],
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "52-56,170-192,174-220",
      "synthesis_rationale": "Synthesis across response evidence, retrieval quality, and acceptance sections; the source does not state this exact chain as a single proposition."
    }
  ],
  "schema_version": 1
}
```

## Nodes (170)

```json
[
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 5,
    "community_name": "Community 5",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture",
    "label": "معماری runtime چهارلایه و جایگاه قرارداد ۱۵ ابزار — four-layer runtime architecture",
    "norm_label": "معماری runtime چهارلایه و جایگاه قرارداد ۱۵ ابزار — four-layer runtime architecture",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "معماری runtime چهارلایه و جایگاه قرارداد ۱۵ ابزار — four-layer runtime architecture",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "label": "قرارداد MCPResponse و وضعیت‌ها/تازگی پاسخ — response status and freshness contract",
    "norm_label": "قرارداد mcpresponse و وضعیت‌ها/تازگی پاسخ — response status and freshness contract",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "وضعیت‌های پاسخ و تازگی: live، cached و offline",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L127-L130"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "129",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_branches",
    "label": "ابزار شعب (branches) — branches tool",
    "norm_label": "ابزار شعب (branches) — branches tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "ابزار branches",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L122"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "122",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_categories",
    "label": "ابزار دسته‌ها (categories) — categories tool",
    "norm_label": "ابزار دسته‌ها (categories) — categories tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L107",
        "label": "ابزار categories",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L112"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "112",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_contact",
    "label": "ابزار تماس (contact) — contact tool",
    "norm_label": "ابزار تماس (contact) — contact tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "ابزار contact",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L121"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "121",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "label": "قرارداد ورودی، روش اجرا و پذیرش ۱۵ ابزار MCP — 15-tool contract table",
    "norm_label": "قرارداد ورودی، روش اجرا و پذیرش ۱۵ ابزار mcp — 15-tool contract table",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "قرارداد ورودی، روش اجرا و پذیرش ۱۵ ابزار MCP — 15-tool contract table",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "99,107,111-125",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "99,107,111-125",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "label": "ابزار سامانه‌های دیجیتال (digital_systems) — digital_systems tool",
    "norm_label": "ابزار سامانه‌های دیجیتال (digital_systems) — digital_systems tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L115",
        "label": "ابزار digital_systems",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L120"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "120",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_documents",
    "label": "ابزار فهرست اسناد (documents) — documents tool",
    "norm_label": "ابزار فهرست اسناد (documents) — documents tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L113",
        "label": "ابزار documents",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L118"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "118",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_faq",
    "label": "ابزار پرسش‌های متداول (faq) — FAQ tool",
    "norm_label": "ابزار پرسش‌های متداول (faq) — faq tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "ابزار faq",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L125"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "125",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "label": "ابزار فهرست صفحات (list_pages) — list_pages tool",
    "norm_label": "ابزار فهرست صفحات (list_pages) — list_pages tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L108",
        "label": "ابزار list_pages",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L113"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "113",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_news",
    "label": "ابزار اخبار (news) — news tool",
    "norm_label": "ابزار اخبار (news) — news tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "ابزار news",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L123"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "123",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "label": "ابزار خواندن سند (read_document) — read_document tool",
    "norm_label": "ابزار خواندن سند (read_document) — read_document tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L114",
        "label": "ابزار read_document",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L119"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "label": "ابزار خواندن صفحه (read_page) — read_page tool",
    "norm_label": "ابزار خواندن صفحه (read_page) — read_page tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L109",
        "label": "ابزار read_page",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L114"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "114",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_rss",
    "label": "ابزار خوراک RSS (rss) — RSS tool",
    "norm_label": "ابزار خوراک rss (rss) — rss tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "ابزار rss",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L124"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "124",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_search",
    "label": "ابزار جست‌وجو (search) — search tool",
    "norm_label": "ابزار جست‌وجو (search) — search tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L112",
        "label": "ابزار search",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L117"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "117",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "label": "ابزار جزئیات خدمت (service_details) — service_details tool",
    "norm_label": "ابزار جزيیات خدمت (service_details) — service_details tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L111",
        "label": "ابزار service_details",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L116"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "116",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_tool_services",
    "label": "ابزار خدمات (services) — services tool",
    "norm_label": "ابزار خدمات (services) — services tool",
    "source_evidence": [
      {
        "file_type": "concept",
        "historical_source_location": "L110",
        "label": "ابزار services",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L115"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "115",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "historical_source_location": "L106",
    "id": "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "label": "ابزار نقشهٔ سایت (sitemap) — sitemap tool",
    "norm_label": "ابزار نقشه سایت (sitemap) — sitemap tool",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "file_type": "concept",
        "historical_source_location": "L106",
        "label": "ابزار sitemap",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "111",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "111",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain",
    "label": "زنجیرهٔ سند نامزد تا سند تأییدشده و list→read (C04) — verified document chain",
    "norm_label": "زنجیره سند نامزد تا سند تاییدشده و list→read (c04) — verified document chain",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "زنجیرهٔ سند نامزد تا سند تأییدشده و list→read (C04) — verified document chain",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "172",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "172",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
    "label": "هویت، قابلیت، نسخه، پلتفرم و شاهد سامانهٔ دیجیتال (C05) — digital-system identity and evidence",
    "norm_label": "هویت، قابلیت، نسخه، پلتفرم و شاهد سامانه دیجیتال (c05) — digital-system identity and evidence",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "هویت، قابلیت، نسخه، پلتفرم و شاهد سامانهٔ دیجیتال (C05) — digital-system identity and evidence",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "96,100,172",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "96,100,172",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
    "label": "تازگی، وضعیت live/cache/offline/partial و RSS خالی (C08) — freshness and RSS status",
    "norm_label": "تازگی، وضعیت live/cache/offline/partial و rss خالی (c08) — freshness and rss status",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تازگی، وضعیت live/cache/offline/partial و RSS خالی (C08) — freshness and RSS status",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "107,172",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "107,172",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_cache_freshness_per_item",
    "label": "Cache متناسب با هر قابلیت و تازگی هر قلم — per-item cache and freshness",
    "norm_label": "cache متناسب با هر قابلیت و تازگی هر قلم — per-item cache and freshness",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "Cache متناسب با هر قابلیت و تازگی هر قلم — per-item cache and freshness",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "165-167",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "165-167",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_contact_evidence",
    "label": "استخراج تماس از متن برچسب‌دار یا tel با حفظ provenance — contact evidence",
    "norm_label": "استخراج تماس از متن برچسب‌دار یا tel با حفظ provenance — contact evidence",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "استخراج تماس از متن برچسب‌دار یا tel با حفظ provenance — contact evidence",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "105",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "105",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_digital_system_vs_link",
    "label": "تفاوت کشف لینک با احراز سامانه و مقصد دیجیتال — digital system vs link",
    "norm_label": "تفاوت کشف لینک با احراز سامانه و مقصد دیجیتال — digital system vs link",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تفاوت کشف لینک با احراز سامانه و مقصد دیجیتال — digital system vs link",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "100",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "100",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
    "label": "اعتبارسنجی MIME، امضای واقعی، حجم و خواندن سند — document MIME/signature/size",
    "norm_label": "اعتبارسنجی mime، امضای واقعی، حجم و خواندن سند — document mime/signature/size",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "اعتبارسنجی MIME، امضای واقعی، حجم و خواندن سند — document MIME/signature/size",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "99,172",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "99,172",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_news_sort_before_limit",
    "label": "مرتب‌سازی و فیلتر خبر بر پایهٔ تاریخ پیش از limit — sort news before limit",
    "norm_label": "مرتب‌سازی و فیلتر خبر بر پایه تاریخ پیش از limit — sort news before limit",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "مرتب‌سازی و فیلتر خبر بر پایهٔ تاریخ پیش از limit — sort news before limit",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "107",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "107",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_pdf_text_quality_and_ocr",
    "label": "کیفیت متن PDF، صفحات کم‌متن و OCR فارسی — PDF text quality and Persian OCR",
    "norm_label": "کیفیت متن pdf، صفحات کم‌متن و ocr فارسی — pdf text quality and persian ocr",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کیفیت متن PDF، صفحات کم‌متن و OCR فارسی — PDF text quality and Persian OCR",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "98,106",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "98,106",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
    "label": "اعتبارسنجی XML، تاریخ و شرح RSS/Atom — RSS XML and date validation",
    "norm_label": "اعتبارسنجی xml، تاریخ و شرح rss/atom — rss xml and date validation",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "اعتبارسنجی XML، تاریخ و شرح RSS/Atom — RSS XML and date validation",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "101,107",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "101,107",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_table_workbook_structure",
    "label": "حفظ ساختار جدول و Workbook، واحد، تاریخ و provenance — table and workbook structure",
    "norm_label": "حفظ ساختار جدول و workbook، واحد، تاریخ و provenance — table and workbook structure",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "حفظ ساختار جدول و Workbook، واحد، تاریخ و provenance — table and workbook structure",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "97",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "97",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "historical_claim": "دامنهٔ جاری: خواندن عمومی فقط با HTTPS GET ناشناس و TLS معتبر — current anonymous GET-only scope",
    "id": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "label": "سیاست خواندن عمومی جاری: GET پیش‌فرض؛ POST خواندنی فقط با مجوز دقیق SD-D02",
    "norm_label": "سیاست خواندن عمومی جاری: get پیش‌فرض؛ post خواندنی فقط با مجوز دقیق sd-d02",
    "rationale": "GET ناشناس با TLS معتبر پیش‌فرض است. POST خواندنی فقط با مجوز دقیق، ثبت عملیات و اثبات بی‌اثری مجاز است؛ POST نوشتنی، login، تراکنش و خزش خارج دامنه‌اند.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "سیاست خواندن عمومی و محدودیت دامنه",
        "rationale": "GET ناشناس با TLS معتبر پیش‌فرض است. POST خواندنی فقط با مجوز دقیق، ثبت عملیات و اثبات بی‌اثری مجاز است؛ POST نوشتنی، login، تراکنش و خزش خارج دامنه‌اند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,44-47"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,44-47",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
    "label": "ممنوعیت مطلق توسعه، نصب، استفاده و اجرای خزشگر — absolute crawler ban",
    "norm_label": "ممنوعیت مطلق توسعه، نصب، استفاده و اجرای خزشگر — absolute crawler ban",
    "rationale": "دریافت مستقیم منابع مشخص و redirect کنترل‌شده مجازند؛ خزش و دنبال‌کردن خودکار پیوندها مجاز نیست.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "ممنوعیت خزش و پیمایش خودکار",
        "rationale": "دریافت مستقیم منابع مشخص و redirect کنترل‌شده مجازند؛ خزش و دنبال‌کردن خودکار پیوندها مجاز نیست.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,14,30,34,38,40-41"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,14,30,34,38,40-41",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_controlled_redirect",
    "label": "تغییرمسیر کنترل‌شده با اعتبارسنجی میزبان، مقصد و TLS — controlled redirect",
    "norm_label": "تغییرمسیر کنترل‌شده با اعتبارسنجی میزبان، مقصد و tls — controlled redirect",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تغییرمسیر کنترل‌شده با اعتبارسنجی میزبان، مقصد و TLS — controlled redirect",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "35",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "35",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
    "label": "مرز دانش تاریخی احراز هویت و Write؛ بدون مجوز اجرایی جاری — historical auth/Write boundary",
    "norm_label": "مرز دانش تاریخی احراز هویت و write؛ بدون مجوز اجرایی جاری — historical auth/write boundary",
    "rationale": "این دانش تاریخی مجوز اجرای جاری نیست. رمز و OTP نباید از پیام مدل گرفته شوند؛ تأیید نوشتن باید مستقل و مقید باشد و timeout نباید موجب retry کورکورانه شود.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "دانش تاریخی احراز هویت و عملیات نوشتنی",
        "rationale": "این دانش تاریخی مجوز اجرای جاری نیست. رمز و OTP نباید از پیام مدل گرفته شوند؛ تأیید نوشتن باید مستقل و مقید باشد و timeout نباید موجب retry کورکورانه شود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,143-160"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,143-160",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_history_is_not_current_evidence",
    "label": "دانش تاریخی، شاهد جاری نرخ یا وضعیت نیست — history is not current evidence",
    "norm_label": "دانش تاریخی، شاهد جاری نرخ یا وضعیت نیست — history is not current evidence",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "دانش تاریخی، شاهد جاری نرخ یا وضعیت نیست — history is not current evidence",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "25",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "25",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_idempotency_uncertain_outcomes",
    "label": "جلوگیری از تکرار و نتیجه نامعلوم",
    "norm_label": "جلوگیری از تکرار و نتیجه نامعلوم",
    "rationale": "دفتر پایدار و claim محلی از ارسال تکراری جلوگیری می‌کنند؛ idempotency مقصد کنترل مستقل اثر تکراری است. نبود receipt عدم اثر را ثابت نمی‌کند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "جلوگیری از تکرار و نتیجه نامعلوم",
        "rationale": "دفتر پایدار و claim محلی از ارسال تکراری جلوگیری می‌کنند؛ idempotency مقصد کنترل مستقل اثر تکراری است. نبود receipt عدم اثر را ثابت نمی‌کند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 6، خطوط 152–160"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 6، خطوط 152–160",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_no_recursive_link_traversal",
    "label": "ممنوعیت پیمایش خودکار یا بازگشتی پیوندها و گردآوری انبوه — no recursive link traversal",
    "norm_label": "ممنوعیت پیمایش خودکار یا بازگشتی پیوندها و گرداوری انبوه — no recursive link traversal",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "ممنوعیت پیمایش خودکار یا بازگشتی پیوندها و گردآوری انبوه — no recursive link traversal",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry",
    "label": "کشف خدمت و رجیستر مسیر پایدار",
    "norm_label": "کشف خدمت و رجیستر مسیر پایدار",
    "rationale": "هویت دسته و خدمت، شناسه‌ها و روابط والد/فرزند حفظ شوند؛ کشف از اجرا جدا باشد و ابزار مستقل مسیر را از رجیستر یا منبع مشخص بیابد.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "کشف خدمت و رجیستر مسیر پایدار",
        "rationale": "هویت دسته و خدمت، شناسه‌ها و روابط والد/فرزند حفظ شوند؛ کشف از اجرا جدا باشد و ابزار مستقل مسیر را از رجیستر یا منبع مشخص بیابد.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 1، خطوط 28–43"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 1، خطوط 28–43",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_versioned_contract",
    "label": "قرارداد نسخه‌دار مقصد",
    "norm_label": "قرارداد نسخه‌دار مقصد",
    "rationale": "قرارداد مقصد مبنای Adapter و fixture است؛ تغییر نسخه در Adapter نگاشت می‌شود، نه در قرارداد مصرف‌کننده.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "قرارداد نسخه‌دار مقصد",
        "rationale": "قرارداد مقصد مبنای Adapter و fixture است؛ تغییر نسخه در Adapter نگاشت می‌شود، نه در قرارداد مصرف‌کننده.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 1، خطوط 30–42"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 1، خطوط 30–42",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 1,
    "community_name": "Community 1",
    "contributor": null,
    "file_type": "rationale",
    "id": "docs_shared_readonly_post_sd_d02",
    "label": "POST خواندنی با مجوز دقیق SD-D02",
    "norm_label": "post خواندنی با مجوز دقیق sd-d02",
    "rationale": "GET پیش‌فرض است؛ POST خواندنی در جعبه‌ابزار، ارزیاب و MCP فقط با مجوز endpoint، مقصد، روش، عملیات و ورودی دقیق، اثبات read-only و سهمیه ثبت‌شده مجاز است.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "POST خواندنی با مجوز دقیق SD-D02",
        "rationale": "GET پیش‌فرض است؛ POST خواندنی در جعبه‌ابزار، ارزیاب و MCP فقط با مجوز endpoint، مقصد، روش، عملیات و ورودی دقیق، اثبات read-only و سهمیه ثبت‌شده مجاز است.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR10، خطوط 44–47"
      },
      {
        "file_type": "concept",
        "label": "POST خواندنی با مجوز اختصاصی SD-D02",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L7, L79, L141, L158"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR10، خطوط 44–47",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 10,
    "community_name": "Community 10",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "label": "گراف فقط نمایهٔ بازیابی است؛ اسناد مرجع حقیقت‌اند — graph as retrieval index",
    "norm_label": "گراف فقط نمایه بازیابی است؛ اسناد مرجع حقیقت‌اند — graph as retrieval index",
    "rationale": "در mismatch هش یا تعارض، متن سند جاری و API واقعی بررسی می‌شوند؛ رابطهٔ استنباطی گراف شاهد اجرایی نیست.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "گراف نمایه است و اسناد جاری مرجع‌اند",
        "rationale": "در mismatch هش یا تعارض، متن سند جاری و API واقعی بررسی می‌شوند؛ رابطهٔ استنباطی گراف شاهد اجرایی نیست.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L70-L74, L93-L94, L205-L217"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "11,93",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 10,
    "community_name": "Community 10",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_knowledge_transfer_and_report",
    "label": "تحویل شواهد، آزمون، نسخه، پوشش، محدودیت و Manifest — knowledge transfer and report",
    "norm_label": "تحویل شواهد، ازمون، نسخه، پوشش، محدودیت و manifest — knowledge transfer and report",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تحویل شواهد، آزمون، نسخه، پوشش، محدودیت و Manifest — knowledge transfer and report",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "211,215,219",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "211,215,219",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 10,
    "community_name": "Community 10",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "label": "Manifest گراف با نسخه، فرمان و hash ورودی/خروجی — graph manifest",
    "norm_label": "manifest گراف با نسخه، فرمان و hash ورودی/خروجی — graph manifest",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "Manifest گراف با نسخه، فرمان، هش ورودی‌ها و خروجی‌ها",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L93-L94, L209-L217"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "93",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 11,
    "community_name": "Community 11",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
    "label": "ورودی‌های مأموریت و رفع ابهام مؤثر پیش از نوشتن — mission inputs and ambiguity gate",
    "norm_label": "ورودی‌های ماموریت و رفع ابهام موثر پیش از نوشتن — mission inputs and ambiguity gate",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "ورودی‌های مأموریت و رفع ابهام مؤثر پیش از نوشتن — mission inputs and ambiguity gate",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "13",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "13",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 11,
    "community_name": "Community 11",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_scope_not_expand_to_other_bank",
    "label": "عدم انتقال داده و fixture بانک دیگر به مقصد — do not expand scope to another bank",
    "norm_label": "عدم انتقال داده و fixture بانک دیگر به مقصد — do not expand scope to another bank",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "عدم انتقال داده و fixture بانک دیگر به مقصد — do not expand scope to another bank",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "15",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "15",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 11,
    "community_name": "Community 11",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_time_budget_sequence",
    "label": "ترتیب اجرا و بودجهٔ زمانی نمونه؛ هدف زمان تضمین‌شده نیست — time budget sequence",
    "norm_label": "ترتیب اجرا و بودجه زمانی نمونه؛ هدف زمان تضمین‌شده نیست — time budget sequence",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "ترتیب اجرا و بودجهٔ زمانی نمونه؛ هدف زمان تضمین‌شده نیست — time budget sequence",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "47-55,57,59-61,64,66,68",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "47-55,57,59-61,64,66,68",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 13,
    "community_name": "Community 13",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
    "label": "محدودکردن مأموریت و ثبت checkpoint — bounded mission and checkpoint",
    "norm_label": "محدودکردن ماموریت و ثبت checkpoint — bounded mission and checkpoint",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "محدودکردن مأموریت و ثبت checkpoint — bounded mission and checkpoint",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "15,18",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "15,18",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 13,
    "community_name": "Community 13",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_source_version_and_hash_preflight",
    "label": "کنترل مسیر، نسخه، checkpoint و hash ورودی — source version and hash preflight",
    "norm_label": "کنترل مسیر، نسخه، checkpoint و hash ورودی — source version and hash preflight",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل مسیر، نسخه، checkpoint و hash ورودی — source version and hash preflight",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "18",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "18",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 13,
    "community_name": "Community 13",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_time_budget_and_checkpoint",
    "label": "بودجهٔ کل زمان، توقف در سقف و checkpoint — time budget and checkpoint",
    "norm_label": "بودجه کل زمان، توقف در سقف و checkpoint — time budget and checkpoint",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "بودجهٔ کل زمان، توقف در سقف و checkpoint — time budget and checkpoint",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "253,260,262,265",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "253,260,262,265",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_20q_plan_and_rubric",
    "label": "طرح و rubric آزمون ۲۰ سؤال، پنج معیار و امتیاز /200 — 20-question plan and rubric",
    "norm_label": "طرح و rubric ازمون ۲۰ سوال، پنج معیار و امتیاز /200 — 20-question plan and rubric",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "طرح و rubric آزمون ۲۰ سؤال، پنج معیار و امتیاز /200 — 20-question plan and rubric",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "191,193",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "191,193",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "label": "محورهای پذیرش پروتکل، اتصال، کاربرد، صحت، پوشش، ایمنی و زمان — acceptance criteria axes",
    "norm_label": "محورهای پذیرش پروتکل، اتصال، کاربرد، صحت، پوشش، ایمنی و زمان — acceptance criteria axes",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "محورهای پذیرش پروتکل، اتصال، کاربرد، صحت، پوشش، ایمنی و زمان — acceptance criteria axes",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "164-171,173",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "164-171,173",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_test_result_classes",
    "label": "طبقه‌بندی PASS_LIVE تا NOT_RUN و تفکیک نقص منبع/Parser — test result classes",
    "norm_label": "طبقه‌بندی pass_live تا not_run و تفکیک نقص منبع/parser — test result classes",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "طبقه‌بندی PASS_LIVE تا NOT_RUN و تفکیک نقص منبع/Parser — test result classes",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "175",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 7,
    "community_name": "Community 7",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate",
    "label": "آزمون محتوایی زنده و gate امنیتی transport — live test and security gate",
    "norm_label": "ازمون محتوایی زنده و gate امنیتی transport — live test and security gate",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "آزمون محتوایی زنده و gate امنیتی transport — live test and security gate",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "155,157-158",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "155,157-158",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 7,
    "community_name": "Community 7",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_six_stdio_user_journeys",
    "label": "شش گردش پذیرش واقعی MCP/STDIO — six STDIO user journeys",
    "norm_label": "شش گردش پذیرش واقعی mcp/stdio — six stdio user journeys",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "شش گردش پذیرش واقعی MCP/STDIO — six STDIO user journeys",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "159",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "159",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 16,
    "community_name": "Community 16",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_document_registry_independence",
    "label": "استقلال رجیستر اسناد از جست‌وجوی صفحات و دستهٔ services — independent document registry",
    "norm_label": "استقلال رجیستر اسناد از جست‌وجوی صفحات و دسته services — independent document registry",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "استقلال رجیستر اسناد از جست‌وجوی صفحات و دستهٔ services — independent document registry",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "31",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "31",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 16,
    "community_name": "Community 16",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_document_service_family_relationships",
    "label": "رابطهٔ سند، محصول، صفحهٔ معرفی و خانوادهٔ خدمت — document/product/service-family relations",
    "norm_label": "رابطه سند، محصول، صفحه معرفی و خانواده خدمت — document/product/service-family relations",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "رابطهٔ سند، محصول، صفحهٔ معرفی و خانوادهٔ خدمت — document/product/service-family relations",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "104",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "104",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
    "label": "تفکیک خطا، نبود داده، عدم دسترسی و نتیجهٔ ناقص — error vs absence vs partial",
    "norm_label": "تفکیک خطا، نبود داده، عدم دسترسی و نتیجه ناقص — error vs absence vs partial",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تفکیک خطا، نبود داده، عدم دسترسی و نتیجهٔ ناقص — error vs absence vs partial",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "55-56,89-90",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "55-56,89-90",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 0,
    "community_name": "Community 0",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_failure_classification",
    "label": "طبقه‌بندی نقص دریافت، کشف، استخراج، استدلال، منبع و امنیت — failure classification",
    "norm_label": "طبقه‌بندی نقص دریافت، کشف، استخراج، استدلال، منبع و امنیت — failure classification",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "طبقه‌بندی نقص دریافت، کشف، استخراج، استدلال، منبع و امنیت — failure classification",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "177",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "177",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 18,
    "community_name": "Community 18",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_no_speculative_factory_or_overgeneralization",
    "label": "پرهیز از Factory فرضی و تعمیم بی‌شاهد — no speculative factory or overgeneralization",
    "norm_label": "پرهیز از factory فرضی و تعمیم بی‌شاهد — no speculative factory or overgeneralization",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "پرهیز از Factory فرضی و تعمیم بی‌شاهد — no speculative factory or overgeneralization",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "13-14",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "13-14",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 18,
    "community_name": "Community 18",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_reuse_installed_core",
    "label": "بازاستفاده از Core نصب‌شده؛ پرهیز از کپی و پیاده‌سازی موازی — reuse installed Core",
    "norm_label": "بازاستفاده از core نصب‌شده؛ پرهیز از کپی و پیاده‌سازی موازی — reuse installed core",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "بازاستفاده از Core نصب‌شده؛ پرهیز از کپی و پیاده‌سازی موازی — reuse installed Core",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "23,26",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "23,26",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
    "label": "تفکیک رزرو، dispatch و provenance",
    "norm_label": "تفکیک رزرو، dispatch و provenance",
    "rationale": "رزرو مصرف نیست؛ هر retry/hop dispatch جدا دارد و مقصد، redirect_chain، source_url، hash و زمان ثبت می‌شوند؛ بدون مجوز دقیق fail-closed بماند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "تفکیک رزرو، dispatch و provenance",
        "rationale": "رزرو مصرف نیست؛ هر retry/hop dispatch جدا دارد و مقصد، redirect_chain، source_url، hash و زمان ثبت می‌شوند؛ بدون مجوز دقیق fail-closed بماند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR11، خطوط 235–238"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR11، خطوط 235–238",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "label": "شاهد بایت خام، URL نهایی، زمان، HTTP/TLS و SHA-256 — raw-response evidence hash",
    "norm_label": "شاهد بایت خام، url نهایی، زمان، http/tls و sha-256 — raw-response evidence hash",
    "rationale": "بایت خام، URL نهایی، زمان، وضعیت HTTP/TLS، اندازه و SHA-256 ثبت شوند؛ hash از بایت خام محاسبه و منشأ هر دریافت جدا نگه داشته شود.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "شاهد خام و منشأ دریافت",
        "rationale": "بایت خام، URL نهایی، زمان، وضعیت HTTP/TLS، اندازه و SHA-256 ثبت شوند؛ hash از بایت خام محاسبه و منشأ هر دریافت جدا نگه داشته شود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 2، خطوط 50–60"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "52,58",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
    "label": "تفکیک تحلیل REA از parser مستقیم HTML",
    "norm_label": "تفکیک تحلیل rea از parser مستقیم html",
    "rationale": "وضعیت provider/CLI/CDP، دریافت خام HTML و استخراج parser سه شاهد جدا هستند؛ تحلیل HTML با GET معتبر، تحلیل REA نیست و نبود REA نبود داده منبع را ثابت نمی‌کند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "تفکیک تحلیل REA از parser مستقیم HTML",
        "rationale": "وضعیت provider/CLI/CDP، دریافت خام HTML و استخراج parser سه شاهد جدا هستند؛ تحلیل HTML با GET معتبر، تحلیل REA نیست و نبود REA نبود داده منبع را ثابت نمی‌کند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR2، خطوط 66–69"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR2، خطوط 66–69",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
    "label": "اعتبارسنجی framing، اندازه و schema پاسخ — response framing, size and schema",
    "norm_label": "اعتبارسنجی framing، اندازه و schema پاسخ — response framing, size and schema",
    "rationale": "سقف حجم حین دریافت و framing کامل مستقل از JSON/schema سنجیده شود؛ HTTP 200 یا parse موفق به‌تنهایی پاسخ کامل و معتبر نیست.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "کامل‌بودن و اعتبار پاسخ",
        "rationale": "سقف حجم حین دریافت و framing کامل مستقل از JSON/schema سنجیده شود؛ HTTP 200 یا parse موفق به‌تنهایی پاسخ کامل و معتبر نیست.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 2، خطوط 51–59"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "53-56",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy",
    "label": "تفکیک لایه‌های خطای شبکه و منبع",
    "norm_label": "تفکیک لایه‌های خطای شبکه و منبع",
    "rationale": "DNS، TCP، TLS، HTTP، gateway، redirect و ابزار جدا ثبت شوند؛ HTTP 200 یا شکست یک Client به‌تنهایی صحت محتوا، خرابی بانک یا اتصال مستقیم به origin را ثابت نمی‌کند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "تفکیک لایه‌های خطای شبکه و منبع",
        "rationale": "DNS، TCP، TLS، HTTP، gateway، redirect و ابزار جدا ثبت شوند؛ HTTP 200 یا شکست یک Client به‌تنهایی صحت محتوا، خرابی بانک یا اتصال مستقیم به origin را ثابت نمی‌کند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 2 و درس PR7/PR11، خطوط 48–65"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 2 و درس PR7/PR11، خطوط 48–65",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "rationale",
    "id": "docs_shahab_mcp_engineering_lessons_host_owned_budget",
    "label": "بودجه تجمعی با مرجعیت میزبان",
    "norm_label": "بودجه تجمعی با مرجعیت میزبان",
    "rationale": "میزبان پیش از شبکه سهمیه را اتمیک رزرو کند؛ رزرو، dispatch، بایت و تسویه جدا ثبت شوند و وضعیت میان Clientها و processها پایدار باشد. caller نتواند سهمیه را افزایش یا reset کند.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "بودجه تجمعی با مرجعیت میزبان",
        "rationale": "میزبان پیش از شبکه سهمیه را اتمیک رزرو کند؛ رزرو، dispatch، بایت و تسویه جدا ثبت شوند و وضعیت میان Clientها و processها پایدار باشد. caller نتواند سهمیه را افزایش یا reset کند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس TK05/PR12، خطوط 110–113"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس TK05/PR12، خطوط 110–113",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
    "label": "هویت مستقل و پایدار دسته و عضویت چندگانه (C01) — category identity and multimembership",
    "norm_label": "هویت مستقل و پایدار دسته و عضویت چندگانه (c01) — category identity and multimembership",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "هویت مستقل و پایدار دسته و عضویت چندگانه (C01) — category identity and multimembership",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict",
    "label": "طبقه‌بندی با provenance و وضعیت unknown/conflict (C02) — classification provenance and conflicts",
    "norm_label": "طبقه‌بندی با provenance و وضعیت unknown/conflict (c02) — classification provenance and conflicts",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "طبقه‌بندی با provenance و وضعیت unknown/conflict (C02) — classification provenance and conflicts",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
    "label": "رابطهٔ نوع‌دار، منشأ شاهد و چرخهٔ عمر رجیستری (C03) — typed relations and registry lifecycle",
    "norm_label": "رابطه نوع‌دار، منشا شاهد و چرخه عمر رجیستری (c03) — typed relations and registry lifecycle",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "رابطهٔ نوع‌دار، منشأ شاهد و چرخهٔ عمر رجیستری (C03) — typed relations and registry lifecycle",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "historical_source_location": "بخش 9، خطوط 251–253",
    "id": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "label": "تفکیک گیت‌های G1 تا G3",
    "norm_label": "تفکیک گیت‌های g1 تا g3",
    "rationale": "G1 پذیرش عملیاتی، G2 آمادگی انتقال و G3 اجرای بانک دوم هستند؛ فقدان G3 به‌تنهایی مانع G2 نیست و gate برای خاتمه کار PASS نمی‌شود.",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "file_type": "concept",
        "historical_source_location": "بخش 9، خطوط 251–253",
        "label": "تفکیک گیت‌های G1 تا G3",
        "rationale": "G1 پذیرش عملیاتی، G2 آمادگی انتقال و G3 اجرای بانک دوم هستند؛ فقدان G3 به‌تنهایی مانع G2 نیست و gate برای خاتمه کار PASS نمی‌شود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "254",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      },
      {
        "claim_status": "EXTRACTED",
        "label": "دروازه‌های G1، G2 و G3 مستقل‌اند",
        "proposition": "پذیرش عملیاتی، آمادگی انتقال بسته و آزمون توسعهٔ بانک جدید مستقل‌اند؛ موفقیت یک آزمون یا بانک جایگزین دیگری نیست.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "229"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "254",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "label": "گیت‌های بسته، Wheel و اسکیل",
    "norm_label": "گیت‌های بسته، wheel و اسکیل",
    "rationale": "هر TK/EV/ST با نسخه، hash، محیط و artifact ثبت شود؛ ST-G4 فقط با فعال‌سازی اسکیل در نشست تازه و state قابل‌نوشتن بسته می‌شود.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "گیت‌های بسته، Wheel و اسکیل",
        "rationale": "هر TK/EV/ST با نسخه، hash، محیط و artifact ثبت شود؛ ST-G4 فقط با فعال‌سازی اسکیل در نشست تازه و state قابل‌نوشتن بسته می‌شود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR12–PR14، خطوط 247–250"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR12–PR14، خطوط 247–250",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
    "label": "رجیستری پایدار و اعتبار شناسه پس از Restart — persistent registry and restart",
    "norm_label": "رجیستری پایدار و اعتبار شناسه پس از restart — persistent registry and restart",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "رجیستری پایدار و اعتبار شناسه پس از Restart — persistent registry and restart",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "34,129",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "34,129",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
    "label": "تفکیک ابزار فهرست از جزئیات و بازیابی مستقل مسیر — public tool registry and semantics",
    "norm_label": "تفکیک ابزار فهرست از جزيیات و بازیابی مستقل مسیر — public tool registry and semantics",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تفکیک ابزار فهرست از جزئیات و بازیابی مستقل مسیر — public tool registry and semantics",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "85,93,129",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "85,93,129",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_service_category_identity_and_relations",
    "label": "تفکیک صفحهٔ دسته از محصول مستقل و حفظ رابطهٔ والد/فرزند — category identity and product relation",
    "norm_label": "تفکیک صفحه دسته از محصول مستقل و حفظ رابطه والد/فرزند — category identity and product relation",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تفکیک صفحهٔ دسته از محصول مستقل و حفظ رابطهٔ والد/فرزند — category identity and product relation",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "30",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "30",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
    "label": "تفکیک Transport، ثبت ابزار، قابلیت، parser و HTTP client — tool contract and transport separation",
    "norm_label": "تفکیک transport، ثبت ابزار، قابلیت، parser و http client — tool contract and transport separation",
    "rationale": "Transport، ثبت ابزار، منطق قابلیت، کاتالوگ، Gateway، parser/schema و HTTP Client بر اساس مسئولیت جدا شوند؛ قرارداد عمومی و قرارداد بانکداری لایه‌های متفاوت‌اند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "مرزبندی Adapter و قرارداد MCP",
        "rationale": "Transport، ثبت ابزار، منطق قابلیت، کاتالوگ، Gateway، parser/schema و HTTP Client بر اساس مسئولیت جدا شوند؛ قرارداد عمومی و قرارداد بانکداری لایه‌های متفاوت‌اند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 4، خطوط 114–138"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "121,125-128",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
    "label": "Wheel، RECORD و provenance نصب",
    "norm_label": "wheel، record و provenance نصب",
    "rationale": "Wheel مرجع با SHA-256، version، metadata، RECORD و مسیر import تطبیق یابد؛ هارنس clean pip و همان artifact دقیق را استفاده کند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "Wheel، RECORD و provenance نصب",
        "rationale": "Wheel مرجع با SHA-256، version، metadata، RECORD و مسیر import تطبیق یابد؛ هارنس clean pip و همان artifact دقیق را استفاده کند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR14، خطوط 243–246"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR14، خطوط 243–246",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
    "label": "هویت Wheel و استقلال Runtime",
    "norm_label": "هویت wheel و استقلال runtime",
    "rationale": "نسخه، metadata نصب‌شده، SHA-256، RECORD و مسیر import تطبیق یابند؛ اجرا از source/editable معادل Wheel مستقل نیست و پروژه تولیدشده باید جداسازی داده و Restart را بگذراند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "هویت Wheel و استقلال Runtime",
        "rationale": "نسخه، metadata نصب‌شده، SHA-256، RECORD و مسیر import تطبیق یابند؛ اجرا از source/editable معادل Wheel مستقل نیست و پروژه تولیدشده باید جداسازی داده و Restart را بگذراند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 4، خطوط 115، 134–142"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 4، خطوط 115، 134–142",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 21,
    "community_name": "Community 21",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_file_and_pdf_extraction",
    "label": "استخراج PDF و فایل",
    "norm_label": "استخراج pdf و فایل",
    "rationale": "دریافت فایل و کفایت استخراج متن جدا ارزیابی شود؛ OCR پیش‌فرض نیست و باید مجاز و آزموده باشد؛ متن ناخوانا نباید به دانش قابل اعتماد تبدیل شود.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "استخراج PDF و فایل",
        "rationale": "دریافت فایل و کفایت استخراج متن جدا ارزیابی شود؛ OCR پیش‌فرض نیست و باید مجاز و آزموده باشد؛ متن ناخوانا نباید به دانش قابل اعتماد تبدیل شود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 3، خطوط 100–109"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 3، خطوط 100–109",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 21,
    "community_name": "Community 21",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction",
    "label": "استخراج عمومی و تخصصی محتوا",
    "norm_label": "استخراج عمومی و تخصصی محتوا",
    "rationale": "محتوا، عنوان، فهرست، جدول و لینک معتبر همراه provenance حفظ شوند؛ parser تخصصی فقط برای نیاز ساختاری مشاهده‌شده و در کنار استخراج عمومی به کار رود.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "استخراج عمومی و تخصصی محتوا",
        "rationale": "محتوا، عنوان، فهرست، جدول و لینک معتبر همراه provenance حفظ شوند؛ parser تخصصی فقط برای نیاز ساختاری مشاهده‌شده و در کنار استخراج عمومی به کار رود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 3، خطوط 78–109"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 3، خطوط 78–109",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 21,
    "community_name": "Community 21",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_product_details_and_financial_fields",
    "label": "جزئیات محصول و معنای فیلدهای مالی",
    "norm_label": "جزيیات محصول و معنای فیلدهای مالی",
    "rationale": "فهرست و جزئیات محصول مستقل‌اند؛ مبلغ، basis، واحد، نرخ، مدت و تناوب جدا مدل شوند. مقدار غایب، صفر، null، تعارض و شکست استخراج معانی جدا دارند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "جزئیات محصول و معنای فیلدهای مالی",
        "rationale": "فهرست و جزئیات محصول مستقل‌اند؛ مبلغ، basis، واحد، نرخ، مدت و تناوب جدا مدل شوند. مقدار غایب، صفر، null، تعارض و شکست استخراج معانی جدا دارند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 3، خطوط 82–99"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 3، خطوط 82–99",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 22,
    "community_name": "Community 22",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_fixture_isolation_and_clean_checkout",
    "label": "جداسازی Fixture و checkout تمیز",
    "norm_label": "جداسازی fixture و checkout تمیز",
    "rationale": "Fixture مستقل باشد و مسیر زنده مجوز صریح بخواهد؛ فراخوانی وابسته شناسه تأییدشده لازم دارد؛ skipped یا prerequisite مفقود قبولی نیست.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "جداسازی Fixture و checkout تمیز",
        "rationale": "Fixture مستقل باشد و مسیر زنده مجوز صریح بخواهد؛ فراخوانی وابسته شناسه تأییدشده لازم دارد؛ skipped یا prerequisite مفقود قبولی نیست.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR9، خطوط 197–200"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR9، خطوط 197–200",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 22,
    "community_name": "Community 22",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_tool_result_vs_content_result",
    "label": "تمایز نتیجه ابزار از نتیجه محتوا",
    "norm_label": "تمایز نتیجه ابزار از نتیجه محتوا",
    "rationale": "نوع شاهد شامل پروتکل، fixture، replay، زنده یا Gold است؛ empty, not_found, partial و محدودیت منبع جدا باشند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "تمایز نتیجه ابزار از نتیجه محتوا",
        "rationale": "نوع شاهد شامل پروتکل، fixture، replay، زنده یا Gold است؛ empty, not_found, partial و محدودیت منبع جدا باشند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR8/PR9، خطوط 201–205"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR8/PR9، خطوط 201–205",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 23,
    "community_name": "Community 23",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_graph_identity_and_lifecycle",
    "label": "هویت گراف داده و چرخه عمر",
    "norm_label": "هویت گراف داده و چرخه عمر",
    "rationale": "URL مشترک هویت دسته نیست؛ شناسه و عضویت چندگانه، provenance، وضعیت unknown/conflict و روابط نوع‌دار حفظ شوند. dedup رابطه معتبر را حذف نکند و مهاجرت مبهم خودکار حدس زده نشود.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "هویت گراف داده و چرخه عمر",
        "rationale": "URL مشترک هویت دسته نیست؛ شناسه و عضویت چندگانه، provenance، وضعیت unknown/conflict و روابط نوع‌دار حفظ شوند. dedup رابطه معتبر را حذف نکند و مهاجرت مبهم خودکار حدس زده نشود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "هویت، گراف داده و چرخه عمر، خطوط 70–73"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "هویت، گراف داده و چرخه عمر، خطوط 70–73",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 23,
    "community_name": "Community 23",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_link_local_context",
    "label": "بافت محلی پیوند",
    "norm_label": "بافت محلی پیوند",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "بافت محلی پیوند",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس TK08/PR12، خطوط 74–77"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس TK08/PR12، خطوط 74–77",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 24,
    "community_name": "Community 24",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_contract_capture",
    "label": "ثبت قرارداد ابزار و Capture",
    "norm_label": "ثبت قرارداد ابزار و capture",
    "rationale": "نام ابزار و distribution inventoryهای جدا هستند؛ capture با schema واقعی انجام و assertion به منبع و معیار نگاشت شود.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "ثبت قرارداد ابزار و Capture",
        "rationale": "نام ابزار و distribution inventoryهای جدا هستند؛ capture با schema واقعی انجام و assertion به منبع و معیار نگاشت شود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR1/PR4/PR5/PR8، خطوط 231–234"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR1/PR4/PR5/PR8، خطوط 231–234",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 3,
    "community_name": "Community 3",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking",
    "label": "جست‌وجوی فارسی، رتبه‌بندی، snippet و محدودهٔ بانک (C06) — Persian search scope and ranking",
    "norm_label": "جست‌وجوی فارسی، رتبه‌بندی، snippet و محدوده بانک (c06) — persian search scope and ranking",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "جست‌وجوی فارسی، رتبه‌بندی، snippet و محدودهٔ بانک (C06) — Persian search scope and ranking",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "108,172",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "108,172",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 3,
    "community_name": "Community 3",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback",
    "label": "ریشهٔ محتوا، selector، fallback و warning (C07) — content root and selector fallback",
    "norm_label": "ریشه محتوا، selector، fallback و warning (c07) — content root and selector fallback",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "ریشهٔ محتوا، selector، fallback و warning (C07) — content root and selector fallback",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "103,172",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "103,172",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 3,
    "community_name": "Community 3",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_financial_conflicts_and_missing_values",
    "label": "تفکیک تعارض، مقدار مفقود، شکست استخراج، صفر و null — financial conflicts and missing values",
    "norm_label": "تفکیک تعارض، مقدار مفقود، شکست استخراج، صفر و null — financial conflicts and missing values",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تفکیک تعارض، مقدار مفقود، شکست استخراج، صفر و null — financial conflicts and missing values",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "87,89-90",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "87,89-90",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 3,
    "community_name": "Community 3",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_financial_field_semantics",
    "label": "معنای فیلدهای مالی: مبلغ، واحد، نرخ، مدت و قید — financial field semantics",
    "norm_label": "معنای فیلدهای مالی: مبلغ، واحد، نرخ، مدت و قید — financial field semantics",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "معنای فیلدهای مالی: مبلغ، واحد، نرخ، مدت و قید — financial field semantics",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "83,88",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "83,88",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 3,
    "community_name": "Community 3",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "label": "استخراج محتوای عمومی: عنوان، متن، فهرست، جدول و لینک معتبر — generic public content extraction",
    "norm_label": "استخراج محتوای عمومی: عنوان، متن، فهرست، جدول و لینک معتبر — generic public content extraction",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "استخراج محتوای عمومی: عنوان، متن، فهرست، جدول و لینک معتبر — generic public content extraction",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "80",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "80",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 3,
    "community_name": "Community 3",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
    "label": "حفظ محتوای صفحهٔ index و پیوندهای فرزند — index content and child links",
    "norm_label": "حفظ محتوای صفحه index و پیوندهای فرزند — index content and child links",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "حفظ محتوای صفحهٔ index و پیوندهای فرزند — index content and child links",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "81",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "81",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 5,
    "community_name": "Community 5",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_adapter_responsibilities",
    "label": "نگه‌داشتن استثناها و نگاشت اختصاصی بانک در Adapter — bank Adapter responsibilities",
    "norm_label": "نگه‌داشتن استثناها و نگاشت اختصاصی بانک در adapter — bank adapter responsibilities",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "نگه‌داشتن استثناها و نگاشت اختصاصی بانک در Adapter — bank Adapter responsibilities",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24,122",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24,122",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 5,
    "community_name": "Community 5",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_bank_profile_responsibilities",
    "label": "متمرکزکردن هویت، origin، prefix، State و route در Profile — bank Profile responsibilities",
    "norm_label": "متمرکزکردن هویت، origin، prefix، state و route در profile — bank profile responsibilities",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "متمرکزکردن هویت، origin، prefix، State و route در Profile — bank Profile responsibilities",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "118",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "118",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 5,
    "community_name": "Community 5",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_bank_shared_layer_responsibilities",
    "label": "لایهٔ مشترک بانکداری به‌عنوان مرز معماری مستقل — shared banking layer boundary",
    "norm_label": "لایه مشترک بانکداری به‌عنوان مرز معماری مستقل — shared banking layer boundary",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "لایهٔ مشترک بانکداری به‌عنوان مرز معماری مستقل — shared banking layer boundary",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 5,
    "community_name": "Community 5",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_core_public_responsibilities",
    "label": "مسئولیت‌های Core عمومی و مستقل از حوزه — public Core responsibilities",
    "norm_label": "مسيولیت‌های core عمومی و مستقل از حوزه — public core responsibilities",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "مسئولیت‌های Core عمومی و مستقل از حوزه — public Core responsibilities",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 5,
    "community_name": "Community 5",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "label": "معماری چهارلایهٔ Core، بانکداری مشترک، Profile و Adapter — four-layer architecture",
    "norm_label": "معماری چهارلایه core، بانکداری مشترک، profile و adapter — four-layer architecture",
    "rationale": "هسته عمومی، لایه مشترک بانکداری، Profile بانک و Adapter اختصاصی؛ منطق مشترک و منطق بانک‌ویژه در Adapter تکرار نشوند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "چهار مرز معماری",
        "rationale": "هسته عمومی، لایه مشترک بانکداری، Profile بانک و Adapter اختصاصی؛ منطق مشترک و منطق بانک‌ویژه در Adapter تکرار نشوند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "اصول اجرایی، خطوط 19–22"
      },
      {
        "file_type": "concept",
        "label": "معماری چهارلایهٔ Core و بانک",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L32"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
    "label": "آزمون ثابت و طبقه‌بندی شکاف",
    "norm_label": "ازمون ثابت و طبقه‌بندی شکاف",
    "rationale": "پرسش، plan، قواعد ابزار و rubric ثابت بمانند؛ پنج معیار صفر تا دو امتیاز پاسخ را می‌سازند و علل کسر جدا و سازگار گزارش شوند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "آزمون ثابت و طبقه‌بندی شکاف",
        "rationale": "پرسش، plan، قواعد ابزار و rubric ثابت بمانند؛ پنج معیار صفر تا دو امتیاز پاسخ را می‌سازند و علل کسر جدا و سازگار گزارش شوند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 8، خطوط 222–230"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 8، خطوط 222–230",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "label": "حفظ Freeze و رد قبولی صوری",
    "norm_label": "حفظ freeze و رد قبولی صوری",
    "rationale": "freeze تاریخی byte-for-byte حفظ و نسخه جدید جدا ساخته شود؛ SKIP، NOT_RUN و وضعیت نامعلوم PASS نیستند و معیار freezeشده تغییر نمی‌کند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "حفظ Freeze و رد قبولی صوری",
        "rationale": "freeze تاریخی byte-for-byte حفظ و نسخه جدید جدا ساخته شود؛ SKIP، NOT_RUN و وضعیت نامعلوم PASS نیستند و معیار freezeشده تغییر نمی‌کند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR13، خطوط 239–242"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR13، خطوط 239–242",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_grouped_reads_cache_freshness",
    "label": "Read گروهی، Cache و تازگی",
    "norm_label": "read گروهی، cache و تازگی",
    "rationale": "Readهای مستقل با سقف هم‌زمانی و گام‌های وابسته به ترتیب اجرا شوند؛ cache زمان مشاهده و منشأ را حفظ کند و برای وضعیت جاری مالی معتبر تلقی نشود.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "Read گروهی، Cache و تازگی",
        "rationale": "Readهای مستقل با سقف هم‌زمانی و گام‌های وابسته به ترتیب اجرا شوند؛ cache زمان مشاهده و منشأ را حفظ کند و برای وضعیت جاری مالی معتبر تلقی نشود.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 7، خطوط 161–173"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 7، خطوط 161–173",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_historical_run_identity",
    "label": "شناسه اجرا، deadline و مقایسه تاریخی",
    "norm_label": "شناسه اجرا، deadline و مقایسه تاریخی",
    "rationale": "برای اجرای تازه run_id، deadline آینده، شناسه‌ها و شاهد خام همان اجرا ثبت شوند؛ ورودی تاریخی ناموجود مقایسه مستقیم را بی‌اعتبار می‌کند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "شناسه اجرا، deadline و مقایسه تاریخی",
        "rationale": "برای اجرای تازه run_id، deadline آینده، شناسه‌ها و شاهد خام همان اجرا ثبت شوند؛ ورودی تاریخی ناموجود مقایسه مستقیم را بی‌اعتبار می‌کند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "درس PR3، خطوط 193–196"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR3، خطوط 193–196",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
    "label": "سطوح شاهد پذیرش MCP",
    "norm_label": "سطوح شاهد پذیرش mcp",
    "rationale": "اجرای MCP/STDIO واقعی، پاسخ ابزار و تطبیق منبع لازم است؛ fixture، replay، smoke و CI مکمل‌اند و جای شاهد زنده یا Gold را نمی‌گیرند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "سطوح شاهد پذیرش MCP",
        "rationale": "اجرای MCP/STDIO واقعی، پاسخ ابزار و تطبیق منبع لازم است؛ fixture، replay، smoke و CI مکمل‌اند و جای شاهد زنده یا Gold را نمی‌گیرند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 8، خطوط 174–220"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 8، خطوط 174–220",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 6,
    "community_name": "Community 6",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_retrieval_quality",
    "label": "کیفیت بازیابی و پاسخ منبع‌دار",
    "norm_label": "کیفیت بازیابی و پاسخ منبع‌دار",
    "rationale": "بازیابی متن فارسی، ranking/snippet و محدوده بانک را بسنجد؛ سلامت MCP، صحت داده، پوشش و موفقیت کاربردی مستقل‌اند و پاسخ منفی منبع‌دار آزمون مثبت نیست.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "کیفیت بازیابی و پاسخ منبع‌دار",
        "rationale": "بازیابی متن فارسی، ranking/snippet و محدوده بانک را بسنجد؛ سلامت MCP، صحت داده، پوشش و موفقیت کاربردی مستقل‌اند و پاسخ منفی منبع‌دار آزمون مثبت نیست.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش‌های 7–8، خطوط 170–192"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش‌های 7–8، خطوط 170–192",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 7,
    "community_name": "Community 7",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_20_question_acceptance",
    "label": "آزمون ثابت ۲۰ سؤال و rubric پنج‌بعدی از ۲۰۰ — 20-question acceptance",
    "norm_label": "ازمون ثابت ۲۰ سوال و rubric پنج‌بعدی از ۲۰۰ — 20-question acceptance",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "آزمون ثابت ۲۰ سؤال و rubric پنج‌بعدی از ۲۰۰ — 20-question acceptance",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "224-225",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "224-225",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 7,
    "community_name": "Community 7",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline",
    "label": "تفکیک پذیرش زنده از آزمون آفلاین و fixture — live vs offline acceptance",
    "norm_label": "تفکیک پذیرش زنده از ازمون افلاین و fixture — live vs offline acceptance",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تفکیک پذیرش زنده از آزمون آفلاین و fixture — live vs offline acceptance",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "210,214",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "210,214",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 7,
    "community_name": "Community 7",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_runtime_evidence_and_trace",
    "label": "شاهد مسیر اجرای واقعی با trace و آزمون مثبت — runtime evidence and trace",
    "norm_label": "شاهد مسیر اجرای واقعی با trace و ازمون مثبت — runtime evidence and trace",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "شاهد مسیر اجرای واقعی با trace و آزمون مثبت — runtime evidence and trace",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "136,218",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "136,218",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 7,
    "community_name": "Community 7",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "label": "تفکیک آزمون معنایی از smoke و tools/list — semantic tests vs smoke",
    "norm_label": "تفکیک ازمون معنایی از smoke و tools/list — semantic tests vs smoke",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تفکیک آزمون معنایی از smoke و tools/list — semantic tests vs smoke",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "176,178,181,184-188",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "176,178,181,184-188",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_historical_crawler_precedence",
    "label": "تقدم منع جاری خزشگر بر توصیهٔ تاریخی — current crawler ban precedence",
    "norm_label": "تقدم منع جاری خزشگر بر توصیه تاریخی — current crawler ban precedence",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تقدم منع جاری خزشگر بر توصیهٔ تاریخی — current crawler ban precedence",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "5",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler",
    "label": "قید الزام‌آور مالک: crawler ممنوع؛ کشف مستقیم منابع مشخص — mandatory owner no-crawler rule",
    "norm_label": "قید الزام‌اور مالک: crawler ممنوع؛ کشف مستقیم منابع مشخص — mandatory owner no-crawler rule",
    "rationale": "کشف خودکار یا بازگشتی پیوندها و گردآوری انبوه ممنوع است؛ این قید بر توصیهٔ تاریخی متعارض مقدم است.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "قید الزام‌آور مالک: ممنوعیت خزشگر",
        "rationale": "کشف خودکار یا بازگشتی پیوندها و گردآوری انبوه ممنوع است؛ این قید بر توصیهٔ تاریخی متعارض مقدم است.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L5"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_public_get_tls_scope",
    "label": "۱۵ ابزار عمومی با HTTPS GET ناشناس و TLS معتبر — public GET/TLS scope",
    "norm_label": "۱۵ ابزار عمومی با https get ناشناس و tls معتبر — public get/tls scope",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "۱۵ ابزار عمومی با HTTPS GET ناشناس و TLS معتبر — public GET/TLS scope",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "7",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_authoritative_sources",
    "label": "مرجعیت اسناد، کد و گراف",
    "norm_label": "مرجعیت اسناد، کد و گراف",
    "rationale": "گراف نمایه‌ای برای یافتن بخش است و جایگزین سند، کد یا قرارداد واقعی نیست؛ اسناد مشترک فقط با تطبیق خط‌به‌خط متولی دانش به‌روز می‌شوند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "مرجعیت اسناد، کد و گراف",
        "rationale": "گراف نمایه‌ای برای یافتن بخش است و جایگزین سند، کد یا قرارداد واقعی نیست؛ اسناد مشترک فقط با تطبیق خط‌به‌خط متولی دانش به‌روز می‌شوند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "مقدمه و اصول اجرایی، خطوط 5–7، 21–22"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "مقدمه و اصول اجرایی، خطوط 5–7، 21–22",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "label": "کشف مستقیم منبع رسمی مشخص و مرتبط — direct official-source discovery",
    "norm_label": "کشف مستقیم منبع رسمی مشخص و مرتبط — direct official-source discovery",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "کشف هدفمند منابع رسمی",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L5"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "38,41",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
    "label": "چرخهٔ نیاز تا منبع، استخراج، ثبت ابزار و تطبیق پاسخ — incremental capability workflow",
    "norm_label": "چرخه نیاز تا منبع، استخراج، ثبت ابزار و تطبیق پاسخ — incremental capability workflow",
    "rationale": "هر بار یک قابلیت واقعی ساخته و بررسی شود؛ نیاز، منبع، درخواست/پاسخ، استخراج و ثبت MCP در یک گردش قابل تطبیق به هم متصل‌اند.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "تحویل افزایشی قابلیت واقعی",
        "rationale": "هر بار یک قابلیت واقعی ساخته و بررسی شود؛ نیاز، منبع، درخواست/پاسخ، استخراج و ثبت MCP در یک گردش قابل تطبیق به هم متصل‌اند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "اصول اجرایی، خطوط 9–18"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "12",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_shahab_mcp_engineering_lessons_performance_measurement",
    "label": "اندازه‌گیری زمان و عملکرد",
    "norm_label": "اندازه‌گیری زمان و عملکرد",
    "rationale": "زمان wall، فعال، انتظار، رفع خطا و زمان تست جدا ثبت شوند؛ اهداف سرعت تا benchmark هم‌شرایط اثبات نشده‌اند.",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "اندازه‌گیری زمان و عملکرد",
        "rationale": "زمان wall، فعال، انتظار، رفع خطا و زمان تست جدا ثبت شوند؛ اهداف سرعت تا benchmark هم‌شرایط اثبات نشده‌اند.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 9، خطوط 251–270"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 9، خطوط 251–270",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 8,
    "community_name": "Community 8",
    "contributor": null,
    "file_type": "rationale",
    "id": "docs_shahab_mcp_engineering_lessons_knowledge_maintenance",
    "label": "قاعده نگهداری سند دانش",
    "norm_label": "قاعده نگهداری سند دانش",
    "rationale": "فقط آموخته قابل استفاده ثبت شود؛ موارد هم‌معنا ادغام و شرح آزمایش و شواهد به اسناد دیگر منتقل شوند. پیشنهاد اثبات‌نشده آموخته قطعی نیست.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "قاعده نگهداری سند دانش",
        "rationale": "فقط آموخته قابل استفاده ثبت شود؛ موارد هم‌معنا ادغام و شرح آزمایش و شواهد به اسناد دیگر منتقل شوند. پیشنهاد اثبات‌نشده آموخته قطعی نیست.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "قاعده نگهداری سند، خطوط 271–273"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "قاعده نگهداری سند، خطوط 271–273",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_independent_installation_and_lock",
    "label": "محیط مستقل، نصب Wheel و حفظ lock — independent installation and lock",
    "norm_label": "محیط مستقل، نصب wheel و حفظ lock — independent installation and lock",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "محیط مستقل، نصب Wheel و حفظ lock — independent installation and lock",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "28,35-36",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "28,35-36",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_repeatable_build_and_smoke",
    "label": "ساخت تکرارپذیر و پذیرش Wheel نصب‌شده در پلتفرم واقعی — repeatable build and installed-Wheel tests",
    "norm_label": "ساخت تکرارپذیر و پذیرش wheel نصب‌شده در پلتفرم واقعی — repeatable build and installed-wheel tests",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "ساخت تکرارپذیر و پذیرش Wheel نصب‌شده در پلتفرم واقعی — repeatable build and installed-Wheel tests",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "28,34-37",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "28,34-37",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "author": null,
    "captured_at": null,
    "community": 2,
    "community_name": "Community 2",
    "contributor": null,
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
    "label": "نسخه و SHA-256 Wheel و منع vendoring هسته — Wheel version/hash and no vendoring",
    "norm_label": "نسخه و sha-256 wheel و منع vendoring هسته — wheel version/hash and no vendoring",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "نسخه و SHA-256 Wheel و منع vendoring هسته — Wheel version/hash and no vendoring",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "37",
        "claim_status_before_correction": "SOURCE_ANCHORED_NEEDS_SEMANTIC_REVIEW",
        "semantic_review_status": "SOURCE_ANCHORED_CLAIM_RECONCILED_TO_MATCHED_GRAPH_ITEM_AUDIT"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "37",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "label": "قرارداد ۱۵ ابزار اطلاعات عمومی",
    "norm_label": "قرارداد ۱۵ ابزار اطلاعات عمومی",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "قرارداد ۱۵ ابزار اطلاعات عمومی",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L7, L32, L99-L130"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L7, L32, L99-L130"
  },
  {
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_real_core_path_trace",
    "label": "اثبات استفادهٔ واقعی از Core در مسیر ابزارها",
    "norm_label": "اثبات استفاده واقعی از core در مسیر ابزارها",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "اثبات استفادهٔ واقعی از Core در مسیر ابزارها",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L40-L44"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L40-L44"
  },
  {
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_no_write_login_transactions",
    "label": "ممنوعیت POST نوشتنی، login و تراکنش",
    "norm_label": "ممنوعیت post نوشتنی، login و تراکنش",
    "rationale": "مجوز POST خواندنی عام نیست و برای endpoint و عملیات مشخص باید احراز read-only بودن، مجوز، سهمیه و امنیت برقرار باشد.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "ممنوعیت POST نوشتنی، login و تراکنش",
        "rationale": "مجوز POST خواندنی عام نیست و برای endpoint و عملیات مشخص باید احراز read-only بودن، مجوز، سهمیه و امنیت برقرار باشد.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L7, L158"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L7, L158"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "label": "ثبت نسخه و SHA-256 اسناد، skill، گراف و Wheel",
    "norm_label": "ثبت نسخه و sha-256 اسناد، skill، گراف و wheel",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "ثبت نسخه و SHA-256 اسناد، skill، گراف و Wheel",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L17-L19"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L17-L19"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_authoritative_inputs",
    "label": "منابع مرجع و ورودی مأموریت",
    "norm_label": "منابع مرجع و ورودی ماموریت",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "منابع مرجع و ورودی مأموریت",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L11-L19"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L11-L19"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_final_delivery_manifest",
    "label": "تحویل، checkpoint و شواهد قابل بازتولید",
    "norm_label": "تحویل، checkpoint و شواهد قابل بازتولید",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "تحویل، checkpoint و شواهد قابل بازتولید",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L213-L219"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L213-L219"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "label": "ممیزی رفتاری بازیابی گراف با query، نتیجه و تصمیم",
    "norm_label": "ممیزی رفتاری بازیابی گراف با query، نتیجه و تصمیم",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "ممیزی رفتاری بازیابی گراف با query، نتیجه و تصمیم",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L205-L207"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L205-L207"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_installed_graphify_guide",
    "label": "راهنما و قرارداد استخراج Graphify نصب‌شده",
    "norm_label": "راهنما و قرارداد استخراج graphify نصب‌شده",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "راهنما و قرارداد استخراج Graphify نصب‌شده",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L207-L209"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L207-L209"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_knowledge_gate",
    "label": "دروازهٔ دانش پیش از retry، تغییر یا اعلام مانع",
    "norm_label": "دروازه دانش پیش از retry، تغییر یا اعلام مانع",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "دروازهٔ دانش پیش از retry، تغییر یا اعلام مانع",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L70-L74"
      },
      {
        "claim_status": "EXTRACTED",
        "label": "دروازهٔ دانش پیش از retry یا تغییر محیط",
        "proposition": "پیش از retry، تغییر کد/محیط، نصب یا اعلام نبود منبع، پرسش را با متن مرجع و شواهد در ledger بسنج.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "72"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L70-L74"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
    "label": "استخراج Graphify از متن کامل دو سند مادر",
    "norm_label": "استخراج graphify از متن کامل دو سند مادر",
    "rationale": "گراف قبلی ورودی استخراج نیست؛ فقط برای مقایسه و تشخیص افت دانش استفاده می‌شود.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "استخراج Graphify از متن کامل دو سند مادر",
        "rationale": "گراف قبلی ورودی استخراج نیست؛ فقط برای مقایسه و تشخیص افت دانش استفاده می‌شود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L207, L209, L217"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L207, L209, L217"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_no_damaging_history",
    "label": "حفظ اسناد معتبر و شواهد تاریخی",
    "norm_label": "حفظ اسناد معتبر و شواهد تاریخی",
    "rationale": "سند معتبر یا شاهد تاریخی برای هماهنگ‌کردن نتیجه حذف یا بازنویسی نمی‌شود.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "حفظ اسناد معتبر و شواهد تاریخی",
        "rationale": "سند معتبر یا شاهد تاریخی برای هماهنگ‌کردن نتیجه حذف یا بازنویسی نمی‌شود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L19"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L19"
  },
  {
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_parent_documents_immutable",
    "label": "ثبت تغییر اسناد مادر از مسیر commit و PR با تأیید مالک",
    "norm_label": "ثبت تغییر اسناد مادر از مسیر commit و pr با تایید مالک",
    "rationale": "فایل canonical دستی جایگزین نمی‌شود؛ بازبینی و تأیید مالک پیش از merge لازم است.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "ثبت تغییر اسناد مادر از مسیر commit و PR با تأیید مالک",
        "rationale": "فایل canonical دستی جایگزین نمی‌شود؛ بازبینی و تأیید مالک پیش از merge لازم است.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L215-L217"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L215-L217"
  },
  {
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
    "label": "تفکیک سطح شواهد: آفلاین، fixture، replay، STDIO، زنده و Gold",
    "norm_label": "تفکیک سطح شواهد: افلاین، fixture، replay، stdio، زنده و gold",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "تفکیک سطح شواهد: آفلاین، fixture، replay، STDIO، زنده و Gold",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L134-L142"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L134-L142"
  },
  {
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_question_scoring",
    "label": "امتیازدهی پنج‌بعدی پاسخ‌ها از صفر تا دو",
    "norm_label": "امتیازدهی پنج‌بعدی پاسخ‌ها از صفر تا دو",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "امتیازدهی پنج‌بعدی پاسخ‌ها از صفر تا دو",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L188-L202"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L188-L202"
  },
  {
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "label": "آزمون ثابت ۲۰ سؤال با plan و run معتبر",
    "norm_label": "ازمون ثابت ۲۰ سوال با plan و run معتبر",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "آزمون ثابت ۲۰ سؤال با plan و run معتبر",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L184-L202"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L184-L202"
  },
  {
    "_origin": "semantic",
    "community": 20,
    "community_name": "Community 20",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_separate_bank_state",
    "label": "جداسازی محیط مجازی، State و Evidence هر بانک",
    "norm_label": "جداسازی محیط مجازی، state و evidence هر بانک",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "جداسازی محیط مجازی، State و Evidence هر بانک",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L35-L44"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L35-L44"
  },
  {
    "_origin": "semantic",
    "community": 20,
    "community_name": "Community 20",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_wheel_provenance",
    "label": "اثبات نسخه و منشأ Wheel مرجع",
    "norm_label": "اثبات نسخه و منشا wheel مرجع",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "اثبات نسخه و منشأ Wheel مرجع",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L23-L31"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L23-L31"
  },
  {
    "_origin": "semantic",
    "community": 20,
    "community_name": "Community 20",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_versioned_dependency",
    "label": "وابستگی پروژهٔ مقصد به Wheel نسخه‌دار، نه کپی Core",
    "norm_label": "وابستگی پروژه مقصد به wheel نسخه‌دار، نه کپی core",
    "rationale": "Core و سورس مقصد مستقل بمانند؛ نسخه و hash از Wheel و محیط نصب‌شده احراز شوند.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "وابستگی پروژهٔ مقصد به Wheel نسخه‌دار، نه کپی Core",
        "rationale": "Core و سورس مقصد مستقل بمانند؛ نسخه و hash از Wheel و محیط نصب‌شده احراز شوند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L34-L44"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L34-L44"
  },
  {
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_budget_atomicity",
    "label": "رزرو و تسویهٔ اتمیک بودجهٔ مشترک",
    "norm_label": "رزرو و تسویه اتمیک بودجه مشترک",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "رزرو و تسویهٔ اتمیک بودجهٔ مشترک",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L144-L146"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L144-L146"
  },
  {
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_dom_link_context",
    "label": "بافت محدود و منبع‌دار پیوند از DOM",
    "norm_label": "بافت محدود و منبع‌دار پیوند از dom",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "بافت محدود و منبع‌دار پیوند از DOM",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L146"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L146"
  },
  {
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
    "label": "چرخهٔ منبع رسمی تا assertion محتوایی MCP",
    "norm_label": "چرخه منبع رسمی تا assertion محتوایی mcp",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "چرخهٔ منبع رسمی تا assertion محتوایی MCP",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L76"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L76"
  },
  {
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_no_http_200_assumption",
    "label": "HTTP 200 به‌تنهایی اعتبار محتوا را ثابت نمی‌کند",
    "norm_label": "http 200 به‌تنهایی اعتبار محتوا را ثابت نمی‌کند",
    "rationale": "صفحهٔ خطا با HTTP 200 باید رد شود.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "HTTP 200 به‌تنهایی اعتبار محتوا را ثابت نمی‌کند",
        "rationale": "صفحهٔ خطا با HTTP 200 باید رد شود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L76, L81"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L76, L81"
  },
  {
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_mission_owner_scope",
    "label": "دامنه و سقف مأموریت تعیین‌شده توسط مالک",
    "norm_label": "دامنه و سقف ماموریت تعیین‌شده توسط مالک",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "دامنه و سقف مأموریت تعیین‌شده توسط مالک",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L7, L11-L15, L60-L68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L7, L11-L15, L60-L68"
  },
  {
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_mission_time_budget",
    "label": "بودجه، ترتیب اجرا و توقف مأموریت",
    "norm_label": "بودجه، ترتیب اجرا و توقف ماموریت",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "بودجه، ترتیب اجرا و توقف مأموریت",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L45-L68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L45-L68"
  },
  {
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_monotonic_utc_timing",
    "label": "اندازه‌گیری زمان monotonic و UTC",
    "norm_label": "اندازه‌گیری زمان monotonic و utc",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "اندازه‌گیری زمان monotonic و UTC",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L56-L61, L67-L68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L56-L61, L67-L68"
  },
  {
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_productivity_validation",
    "label": "اعتبارسنجی بهره‌وری در شرایط همسان",
    "norm_label": "اعتبارسنجی بهره‌وری در شرایط همسان",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "اعتبارسنجی بهره‌وری در شرایط همسان",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L223-L231"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L223-L231"
  },
  {
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_no_false_pass_partial",
    "label": "نتیجهٔ PARTIAL یا NOT_RUN به‌جای PASS صوری",
    "norm_label": "نتیجه partial یا not_run به‌جای pass صوری",
    "rationale": "کمبود زمان مجوز دور زدن کنترل، حذف Gate یا موفقیت صوری نیست.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "نتیجهٔ PARTIAL یا NOT_RUN به‌جای PASS صوری",
        "rationale": "کمبود زمان مجوز دور زدن کنترل، حذف Gate یا موفقیت صوری نیست.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L64-L68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L64-L68"
  },
  {
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_not_measured_is_not_zero",
    "label": "ثبت NOT_MEASURED برای دادهٔ ناموجود",
    "norm_label": "ثبت not_measured برای داده ناموجود",
    "rationale": "دادهٔ ناموجود نباید به‌صورت صفر یا هزینهٔ تخمینی گزارش شود.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "ثبت NOT_MEASURED برای دادهٔ ناموجود",
        "rationale": "دادهٔ ناموجود نباید به‌صورت صفر یا هزینهٔ تخمینی گزارش شود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L231"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L231"
  },
  {
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
    "label": "هدف ۶۰ دقیقه‌ای و ظرفیت روزانه هنوز اثبات‌نشده",
    "norm_label": "هدف ۶۰ دقیقه‌ای و ظرفیت روزانه هنوز اثبات‌نشده",
    "rationale": "پذیرش فنی و سرعت جدا گزارش شوند؛ نتیجهٔ بهره‌وری فقط با سنجش چند مأموریت هم‌شرایط قابل ادعاست.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "هدف ۶۰ دقیقه‌ای و ظرفیت روزانه هنوز اثبات‌نشده",
        "rationale": "پذیرش فنی و سرعت جدا گزارش شوند؛ نتیجهٔ بهره‌وری فقط با سنجش چند مأموریت هم‌شرایط قابل ادعاست.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L7, L45-L68, L223-L231"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L7, L45-L68, L223-L231"
  },
  {
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_bank_adapter",
    "label": "Adapter برای استثناها و تفسیر اختصاصی بانک",
    "norm_label": "adapter برای استثناها و تفسیر اختصاصی بانک",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "Adapter برای استثناها و تفسیر اختصاصی بانک",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32"
  },
  {
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_bank_profile",
    "label": "Profile بانک: هویت، منابع مجاز، routes، تنظیمات و selectors",
    "norm_label": "profile بانک: هویت، منابع مجاز، routes، تنظیمات و selectors",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "Profile بانک: هویت، منابع مجاز، routes، تنظیمات و selectors",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32"
  },
  {
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_banking_shared_layer",
    "label": "لایهٔ مشترک بانکداری: قرارداد ابزارها و مدل/منطق مشترک",
    "norm_label": "لایه مشترک بانکداری: قرارداد ابزارها و مدل/منطق مشترک",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "لایهٔ مشترک بانکداری: قرارداد ابزارها و مدل/منطق مشترک",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32"
  },
  {
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "id": "docs_bank_public_mcp_development_playbook_public_core",
    "label": "هستهٔ عمومی: HTTP، TLS، cache، provenance، registry، parser و runtime MCP",
    "norm_label": "هسته عمومی: http، tls، cache، provenance، registry، parser و runtime mcp",
    "source_evidence": [
      {
        "file_type": "concept",
        "label": "هستهٔ عمومی: HTTP، TLS، cache، provenance، registry، parser و runtime MCP",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32"
  },
  {
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "rationale",
    "id": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "label": "تغییر Core به‌عنوان مأموریت مستقل با مجوز مالک",
    "norm_label": "تغییر core به‌عنوان ماموریت مستقل با مجوز مالک",
    "rationale": "کمبود واقعی Core با شاهد ثبت شود و با کپی پنهانی جبران نشود.",
    "source_evidence": [
      {
        "file_type": "rationale",
        "label": "تغییر Core به‌عنوان مأموریت مستقل با مجوز مالک",
        "rationale": "کمبود واقعی Core با شاهد ثبت شود و با کپی پنهانی جبران نشود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "L39"
      },
      {
        "claim_status": "EXTRACTED",
        "label": "تغییر Core فقط با مجوز و مأموریت مستقل",
        "proposition": "اگر کمبود قابلیت نیازمند توسعهٔ Core باشد، مأموریت مستقل با مجوز مالک لازم است؛ کپی پنهانی جایگزین نیست.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "38"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L39"
  },
  {
    "_origin": "semantic",
    "community": 20,
    "community_name": "Community 20",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_wheel_fixture_scope_limits",
    "label": "Wheel نسخه‌دار و حد اعتبار fixture",
    "norm_label": "wheel نسخه‌دار و حد اعتبار fixture",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "Wheel نسخه‌دار و حد اعتبار fixture",
        "proposition": "پروژهٔ مقصد به Wheel نسخه‌دار وابسته است؛ fixture نصب و جداسازی را نشان می‌دهد، نه نتیجهٔ بانک واقعی یا صحت معنایی.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "43"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "43",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_source_index_not_api_contract",
    "label": "نمایهٔ جست‌وجو جای API یا منبع اجرایی را نمی‌گیرد",
    "norm_label": "نمایهٔ جست‌وجو جای api یا منبع اجرایی را نمی‌گیرد",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "نمایهٔ جست‌وجو جای API یا منبع اجرایی را نمی‌گیرد",
        "proposition": "جدول تنها نمایه است؛ قرارداد واقعی، سورس یا بستهٔ نصب‌شده و آزمون باید بررسی شود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "80"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_quick_reference_connection_security_row",
    "label": "کنترل اتصال، امنیت و evidence در نمایه",
    "norm_label": "کنترل اتصال، امنیت و evidence در نمایه",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل اتصال، امنیت و evidence در نمایه",
        "proposition": "HTTP 200 اعتبار محتوا را ثابت نمی‌کند؛ hash بایت خام، TLS، redirect و عدم نشت State بررسی می‌شوند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "84"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "84",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_quick_reference_catalog_pages_row",
    "label": "کنترل نقشه، دسته، فهرست و صفحه",
    "norm_label": "کنترل نقشه، دسته، فهرست و صفحه",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل نقشه، دسته، فهرست و صفحه",
        "proposition": "پیمایش پیوندها ممنوع است؛ هویت و روابط جدا هستند و صفحهٔ index باید محتوای خود را حفظ کند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "85"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "85",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_quick_reference_services_row",
    "label": "کنترل خدمات و جزئیات محصول",
    "norm_label": "کنترل خدمات و جزئیات محصول",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل خدمات و جزئیات محصول",
        "proposition": "selector اختصاصی در Profile می‌ماند؛ کارت خدمت با محصول اشتباه نمی‌شود و فیلد مالی باید شاهد داشته باشد.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "86"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "86",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_quick_reference_documents_row",
    "label": "کنترل سند و ارتباط سند",
    "norm_label": "کنترل سند و ارتباط سند",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل سند و ارتباط سند",
        "proposition": "MIME/امضا و کیفیت glyph بررسی می‌شود؛ خانوادهٔ سند با محصول یکی نیست و شناسه از فهرست می‌آید.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "87"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "87",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_quick_reference_search_row",
    "label": "کنترل دامنه و فارسی در جست‌وجو",
    "norm_label": "کنترل دامنه و فارسی در جست‌وجو",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل دامنه و فارسی در جست‌وجو",
        "proposition": "جست‌وجو فقط در محدودهٔ رجیستر است و متن خوانده‌شده باید سالم و قابل جست‌وجو باشد.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "88"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "88",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_quick_reference_digital_contact_branches_row",
    "label": "کنترل سامانهٔ دیجیتال، تماس و شعب",
    "norm_label": "کنترل سامانهٔ دیجیتال، تماس و شعب",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل سامانهٔ دیجیتال، تماس و شعب",
        "proposition": "شمارهٔ متن و tel، لینک و سامانهٔ تأییدشده، GET پیش‌فرض و مرز مجوز دقیق SD-D02 باید تفکیک شوند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "89"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "89",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_quick_reference_news_rss_faq_row",
    "label": "کنترل خبر، RSS و FAQ",
    "norm_label": "کنترل خبر، rss و faq",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل خبر، RSS و FAQ",
        "proposition": "خبر پیش از limit مرتب می‌شود؛ تاریخ و XML معتبر و متن FAQ سالم بررسی می‌شوند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "90"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "90",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_quick_reference_contract_install_restart_row",
    "label": "کنترل قرارداد، نصب و Restart",
    "norm_label": "کنترل قرارداد، نصب و restart",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل قرارداد، نصب و Restart",
        "proposition": "۱۵ ابزار، version/hash، Profile بیرونی، no-copy و trace مسیر واقعی بررسی می‌شوند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "91"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "91",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_existing_project_repair_stages",
    "label": "مراحل مستقل اصلاح پروژهٔ موجود",
    "norm_label": "مراحل مستقل اصلاح پروژهٔ موجود",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "مراحل مستقل اصلاح پروژهٔ موجود",
        "proposition": "یکپارچه‌سازی، رفع نقص، بازیابی هدفمند، محدودیت منبع و پذیرش نهایی مراحل جدا هستند؛ آزمون ثابت در هر مرحله اجرا می‌شود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "97"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "97",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_tool_package_inventory_separation",
    "label": "تفکیک inventory ابزارها از بسته‌های توزیع",
    "norm_label": "تفکیک inventory ابزارها از بسته‌های توزیع",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "تفکیک inventory ابزارها از بسته‌های توزیع",
        "proposition": "فهرست نام ابزارها و نام بسته‌های توزیع داده‌های مستقل‌اند و capture باید هر ۱۵ نام/schema را با قرارداد تطبیق دهد.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "103"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "103",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_acceptance_run_identity_deadline",
    "label": "هویت و deadline اجرای آزمون تاریخی",
    "norm_label": "هویت و deadline اجرای آزمون تاریخی",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "هویت و deadline اجرای آزمون تاریخی",
        "proposition": "متن و IDهای تاریخی حفظ شوند؛ deadline هر run هنگام شروع معتبر باشد و روابط خروجی فقط به همان run ارجاع دهند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "150"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "150",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_security_positive_negative_post_scope",
    "label": "آزمون مثبت و منفی مرز دسترسی POST",
    "norm_label": "آزمون مثبت و منفی مرز دسترسی post",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "آزمون مثبت و منفی مرز دسترسی POST",
        "proposition": "POST خواندنی فقط برای endpoint و عملیات دارای مجوز دقیق SD-D02 آزموده شود؛ endpoint غیرمجاز، ورودی نامعتبر و redirect خارج scope آزمون منفی‌اند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "156"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "156",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_mission_branch_commit_controls",
    "label": "کنترل شاخه و مبنای commit مأموریت",
    "norm_label": "کنترل شاخه و مبنای commit مأموریت",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "کنترل شاخه و مبنای commit مأموریت",
        "proposition": "رگرسیون نهایی باید خروجی خام و exit code را ثبت کند؛ commit فقط در شاخهٔ مأموریت با کنترل clean state و مبنا مجاز است.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "160"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "160",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_safety_and_merge_approval_boundary",
    "label": "مرز ایمنی و approval پیش از merge",
    "norm_label": "مرز ایمنی و approval پیش از merge",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "مرز ایمنی و approval پیش از merge",
        "proposition": "ورود، Write بانکی، bypass و اپ خصوصی ممنوع‌اند؛ تغییرات مخزن نیازمند شاخهٔ مأموریت و بازبینی/تأیید پیش از merge هستند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "172"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "172",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_acceptance_uses_raw_tool_answers",
    "label": "پاسخ پذیرش باید به دادهٔ ابزار متصل باشد",
    "norm_label": "پاسخ پذیرش باید به دادهٔ ابزار متصل باشد",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "پاسخ پذیرش باید به دادهٔ ابزار متصل باشد",
        "proposition": "پاسخ‌ها از دادهٔ ابزار و raw trace می‌آیند؛ اجرای توضیحی عملیات بانکی نیست و مجوز قاعده‌ای مجوز endpoint خاص محسوب نمی‌شود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "195"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "195",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_20q_plan_requires_owner_alignment",
    "label": "طرح آزمون ۲۰سؤالی نیازمند تثبیت متن و پارامترهاست",
    "norm_label": "طرح آزمون ۲۰سؤالی نیازمند تثبیت متن و پارامترهاست",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "طرح آزمون ۲۰سؤالی نیازمند تثبیت متن و پارامترهاست",
        "proposition": "قالب نمونه DRAFT است؛ متن، ترتیب، نگاشت فراخوانی‌ها و پارامترها باید با مالک تثبیت شوند و ID بانک دیگر منتقل نشود.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "199"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "199",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_score_validator_checks_structure_not_truth",
    "label": "اعتبارسنج امتیاز، ساختار را می‌سنجد نه حقیقت معنایی",
    "norm_label": "اعتبارسنج امتیاز، ساختار را می‌سنجد نه حقیقت معنایی",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "اعتبارسنج امتیاز، ساختار را می‌سنجد نه حقیقت معنایی",
        "proposition": "validator ساختار، hash، معیارها و انتساب کسر امتیاز را می‌سنجد؛ ارزیاب باید شاهد واقعی هر ادعا را کنترل کند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "201"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "201",
    "source_url": null
  },
  {
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "file_type": "concept",
    "id": "playbook_delivery_estimate_needs_comparable_measurement",
    "label": "زمان و نرخ تحویل نیازمند اندازه‌گیری هم‌شرایط است",
    "norm_label": "زمان و نرخ تحویل نیازمند اندازه‌گیری هم‌شرایط است",
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "label": "زمان و نرخ تحویل نیازمند اندازه‌گیری هم‌شرایط است",
        "proposition": "تخمین و هدف روزانه اثبات‌شده نیستند؛ شبکه، retry و خطا در زمان دیواری‌اند و gateway مستقیم بودن مبدأ را ثابت نمی‌کند.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "225"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "225",
    "source_url": null
  }
]
```

## Directed Relations (200)

```json
[
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "acceptance",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_categories --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_list_pages",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "159",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_categories",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "159",
    "target": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "acceptance",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_list_pages --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_read_page",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "159",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "159",
    "target": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "acceptance",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_search --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_service_details",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "159",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_search",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "159",
    "target": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "acceptance",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_services --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_service_details",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "159",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_services",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "159",
    "target": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "acceptance",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_sitemap --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_categories",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "159",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "159",
    "target": "docs_bank_public_mcp_development_playbook_tool_categories",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics --references--> docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "129",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "129",
    "target": "docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation --references--> docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "121,127-129",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "121,127-129",
    "target": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_bank_profile --conceptually_related_to--> docs_bank_public_mcp_development_playbook_bank_adapter",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L32",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_bank_profile",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32",
    "target": "docs_bank_public_mcp_development_playbook_bank_adapter",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_banking_shared_layer --conceptually_related_to--> docs_bank_public_mcp_development_playbook_bank_profile",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L32",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_banking_shared_layer",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32",
    "target": "docs_bank_public_mcp_development_playbook_bank_profile",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_public_core --conceptually_related_to--> docs_bank_public_mcp_development_playbook_banking_shared_layer",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L32",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_public_core",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32",
    "target": "docs_bank_public_mcp_development_playbook_banking_shared_layer",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_versioned_dependency --conceptually_related_to--> docs_bank_public_mcp_development_playbook_separate_bank_state",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L34-L44",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_versioned_dependency",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L34-L44",
    "target": "docs_bank_public_mcp_development_playbook_separate_bank_state",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_wheel_provenance --conceptually_related_to--> docs_bank_public_mcp_development_playbook_versioned_dependency",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L23-L44",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_wheel_provenance",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L23-L44",
    "target": "docs_bank_public_mcp_development_playbook_versioned_dependency",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 4، خطوط 114–142",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 4، خطوط 114–142",
    "target": "docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance --implements--> docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "درس PR14، خطوط 243–246",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR14، خطوط 243–246",
    "target": "docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture --references--> docs_bank_public_mcp_development_playbook_tool_contract_table",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32,99,106-107",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32,99,106-107",
    "target": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_independent_installation_and_lock --references--> docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "28,35,37",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_independent_installation_and_lock",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "28,35,37",
    "target": "docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_real_core_path_trace --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L40",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_real_core_path_trace",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L40",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_repeatable_build_and_smoke --references--> docs_bank_public_mcp_development_playbook_independent_installation_and_lock",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "28,34-37",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_repeatable_build_and_smoke",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "28,34-37",
    "target": "docs_bank_public_mcp_development_playbook_independent_installation_and_lock",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_bank_public_mcp_development_playbook_bank_adapter",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L32",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32",
    "target": "docs_bank_public_mcp_development_playbook_bank_adapter",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_bank_public_mcp_development_playbook_bank_profile",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L32",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32",
    "target": "docs_bank_public_mcp_development_playbook_bank_profile",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_bank_public_mcp_development_playbook_banking_shared_layer",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L32",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32",
    "target": "docs_bank_public_mcp_development_playbook_banking_shared_layer",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_bank_public_mcp_development_playbook_public_core",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L32",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L32",
    "target": "docs_bank_public_mcp_development_playbook_public_core",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "architecture-wheel",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_no_speculative_factory_or_overgeneralization --references--> docs_shahab_mcp_engineering_lessons_reuse_installed_core",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "13-14,23,26",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_no_speculative_factory_or_overgeneralization",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "13-14,23,26",
    "target": "docs_shahab_mcp_engineering_lessons_reuse_installed_core",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "budget",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_budget_atomicity --conceptually_related_to--> docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L144-L146",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_budget_atomicity",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L144-L146",
    "target": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "budget",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_mission_time_budget --conceptually_related_to--> docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L45-L68",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_mission_time_budget",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L45-L68",
    "target": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "budget",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_host_owned_budget --implements--> docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "درس TK05 و PR11، خطوط 110–113، 235–238",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_host_owned_budget",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس TK05 و PR11، خطوط 110–113، 235–238",
    "target": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "budget",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_no_false_pass_partial --rationale_for--> docs_bank_public_mcp_development_playbook_mission_time_budget",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L64-L68",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_no_false_pass_partial",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L64-L68",
    "target": "docs_bank_public_mcp_development_playbook_mission_time_budget",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "budget",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_mission_time_budget --references--> docs_bank_public_mcp_development_playbook_monotonic_utc_timing",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L56-L68",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_mission_time_budget",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L56-L68",
    "target": "docs_bank_public_mcp_development_playbook_monotonic_utc_timing",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "budget",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_time_budget_and_checkpoint --references--> docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "15,265",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_time_budget_and_checkpoint",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "15,265",
    "target": "docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_dom_link_context --conceptually_related_to--> docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L146",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_dom_link_context",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L146",
    "target": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_fifteen_public_tools --conceptually_related_to--> docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L127-L130",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L127-L130",
    "target": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_documents --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_read_document",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "159",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_documents",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "159",
    "target": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_document --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "target": "docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_page --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "114",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "114",
    "target": "docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "72",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72",
    "target": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "72",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72",
    "target": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_file_and_pdf_extraction",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 3، خطوط 78–109",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 3، خطوط 78–109",
    "target": "docs_shahab_mcp_engineering_lessons_file_and_pdf_extraction",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction --implements--> docs_shahab_mcp_engineering_lessons_product_details_and_financial_fields",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 3، خطوط 78–99",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 3، خطوط 78–99",
    "target": "docs_shahab_mcp_engineering_lessons_product_details_and_financial_fields",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_parent_documents_immutable --rationale_for--> docs_bank_public_mcp_development_playbook_no_damaging_history",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L215-L217",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_parent_documents_immutable",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L215-L217",
    "target": "docs_bank_public_mcp_development_playbook_no_damaging_history",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "107,129",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "107,129",
    "target": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_documents",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "118",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "118",
    "target": "docs_bank_public_mcp_development_playbook_tool_documents",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_read_document",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "target": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "historical_source_location": "L113",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L113",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_documents --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L118",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_documents",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L118",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_document --references--> docs_shahab_mcp_engineering_lessons_pdf_text_quality_and_ocr",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "target": "docs_shahab_mcp_engineering_lessons_pdf_text_quality_and_ocr",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "historical_source_location": "L114",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L114",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_document --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L119",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L119",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle --references--> docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "72,129",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72,129",
    "target": "docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain --references--> docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "99,172",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "99,172",
    "target": "docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence --references--> docs_shahab_mcp_engineering_lessons_digital_system_vs_link",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "96,100,172",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "96,100,172",
    "target": "docs_shahab_mcp_engineering_lessons_digital_system_vs_link",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback --references--> docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "103,172",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "103,172",
    "target": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss --references--> docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "101,107,172",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "101,107,172",
    "target": "docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_document_service_family_relationships --references--> docs_shahab_mcp_engineering_lessons_document_registry_independence",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "31,104",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_document_service_family_relationships",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "31,104",
    "target": "docs_shahab_mcp_engineering_lessons_document_registry_independence",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_financial_field_semantics --references--> docs_shahab_mcp_engineering_lessons_financial_conflicts_and_missing_values",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "87-90",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_financial_field_semantics",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "87-90",
    "target": "docs_shahab_mcp_engineering_lessons_financial_conflicts_and_missing_values",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction --references--> docs_shahab_mcp_engineering_lessons_financial_field_semantics",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "80,88",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "80,88",
    "target": "docs_shahab_mcp_engineering_lessons_financial_field_semantics",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction --references--> docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "80-81",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "80-81",
    "target": "docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "freshness",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss --references--> docs_shahab_mcp_engineering_lessons_cache_freshness_per_item",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "165-167,172",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "165-167,172",
    "target": "docs_shahab_mcp_engineering_lessons_cache_freshness_per_item",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow --conceptually_related_to--> docs_bank_public_mcp_development_playbook_no_http_200_assumption",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L76",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L76",
    "target": "docs_bank_public_mcp_development_playbook_no_http_200_assumption",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit --conceptually_related_to--> docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L205-L207",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L205-L207",
    "target": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit --conceptually_related_to--> docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L205-L209",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L205-L209",
    "target": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_gate --conceptually_related_to--> docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L70-L74",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_knowledge_gate",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L70-L74",
    "target": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_grouped_reads_cache_freshness --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_retrieval_quality",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 7–8، خطوط 161–192",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_grouped_reads_cache_freshness",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 7–8، خطوط 161–192",
    "target": "docs_shahab_mcp_engineering_lessons_retrieval_quality",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_retrieval_quality --implements--> docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 8، خطوط 174–220",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_retrieval_quality",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 8، خطوط 174–220",
    "target": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction --rationale_for--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L209-L217",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L209-L217",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_approved_source_identity --references--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L17-L19",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L17-L19",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_final_delivery_manifest --references--> docs_bank_public_mcp_development_playbook_approved_source_identity",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L213-L219",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_final_delivery_manifest",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L213-L219",
    "target": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction --references--> docs_bank_public_mcp_development_playbook_installed_graphify_guide",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L207-L209",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L207-L209",
    "target": "docs_bank_public_mcp_development_playbook_installed_graphify_guide",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index --references--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "11,93",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "11,93",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "graph-retrieval",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_transfer_and_report --references--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "211,215-216",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_knowledge_transfer_and_report",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "211,215-216",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "network",
    "relation": "conceptually_related_to",
    "relation_evidence": [
      {
        "confidence": "EXTRACTED",
        "confidence_score": 1.0,
        "context": "network",
        "relation": "conceptually_related_to",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "بخش 2، خطوط 50–60",
        "weight": 1.0
      }
    ],
    "source": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "52-56",
    "target": "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "network",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance --implements--> docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 2 و درس PR11، خطوط 50–60، 235–238",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 2 و درس PR11، خطوط 50–60، 235–238",
    "target": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "network",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy --implements--> docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 2 و درس PR7/PR11، خطوط 48–65",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 2 و درس PR7/PR11، خطوط 48–65",
    "target": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "network",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_current_read_only_scope --references--> docs_shahab_mcp_engineering_lessons_controlled_redirect",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5,35",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,35",
    "target": "docs_shahab_mcp_engineering_lessons_controlled_redirect",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "network",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_failure_classification --references--> docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "55-56,89-90,177",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_failure_classification",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "55-56,89-90,177",
    "target": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "performance",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_not_measured_is_not_zero --rationale_for--> docs_bank_public_mcp_development_playbook_productivity_validation",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L231",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_not_measured_is_not_zero",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L231",
    "target": "docs_bank_public_mcp_development_playbook_productivity_validation",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "performance",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_productivity_validation --references--> docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L223-L231",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_productivity_validation",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L223-L231",
    "target": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_search --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "117",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_search",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "117",
    "target": "docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_direct_source_discovery --conceptually_related_to--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L5-L7",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L5-L7",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shared_readonly_post_sd_d02 --conceptually_related_to--> docs_bank_public_mcp_development_playbook_no_write_login_transactions",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L7",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shared_readonly_post_sd_d02",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L7",
    "target": "docs_bank_public_mcp_development_playbook_no_write_login_transactions",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --implements--> docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "اصول اجرایی و بخش 4، خطوط 19–21، 114–138",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "اصول اجرایی و بخش 4، خطوط 19–21، 114–138",
    "target": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "policy",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_idempotency_uncertain_outcomes",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 5–6، خطوط 143–160",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "previous_relation": "implements",
      "previous_confidence": "EXTRACTED",
      "previous_confidence_score": 1.0,
      "semantic_review": "N02: Lessons §§5–6 (lines 143–160) present authentication/session and write/idempotency as separate historical, out-of-scope chapters. The former does not implement the latter; retain a directional inferred conceptual association only, without turning historical material into authorization."
    },
    "source": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 5–6، خطوط 143–160",
    "target": "docs_shahab_mcp_engineering_lessons_idempotency_uncertain_outcomes",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_knowledge_maintenance --implements--> docs_shahab_mcp_engineering_lessons_authoritative_sources",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "مقدمه و قاعده نگهداری، خطوط 5–7، 271–273",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_knowledge_maintenance",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "مقدمه و قاعده نگهداری، خطوط 5–7، 271–273",
    "target": "docs_shahab_mcp_engineering_lessons_authoritative_sources",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "implements",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry --implements--> docs_shahab_mcp_engineering_lessons_versioned_contract",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 1، خطوط 31–42",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 1، خطوط 31–42",
    "target": "docs_shahab_mcp_engineering_lessons_versioned_contract",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_core_change_authorization --rationale_for--> docs_bank_public_mcp_development_playbook_public_core",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L39",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L39",
    "target": "docs_bank_public_mcp_development_playbook_public_core",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler --rationale_for--> docs_shahab_mcp_engineering_lessons_direct_source_discovery",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L5",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L5",
    "target": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_no_damaging_history --rationale_for--> docs_bank_public_mcp_development_playbook_authoritative_inputs",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L19",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_no_damaging_history",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L19",
    "target": "docs_bank_public_mcp_development_playbook_authoritative_inputs",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven --rationale_for--> docs_bank_public_mcp_development_playbook_mission_owner_scope",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L7",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L7",
    "target": "docs_bank_public_mcp_development_playbook_mission_owner_scope",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_current_read_only_scope --rationale_for--> docs_shared_readonly_post_sd_d02",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5,44-47",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,44-47",
    "target": "docs_shared_readonly_post_sd_d02",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "rationale_for",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry --rationale_for--> docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "14,28-43",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "14,28-43",
    "target": "docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_authoritative_inputs --references--> docs_bank_public_mcp_development_playbook_approved_source_identity",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L11-L19",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_authoritative_inputs",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L11-L19",
    "target": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_historical_crawler_precedence --references--> docs_bank_public_mcp_development_playbook_public_get_tls_scope",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "5,7",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_historical_crawler_precedence",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5,7",
    "target": "docs_bank_public_mcp_development_playbook_public_get_tls_scope",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler --references--> docs_bank_public_mcp_development_playbook_historical_crawler_precedence",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "5",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5",
    "target": "docs_bank_public_mcp_development_playbook_historical_crawler_precedence",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership --references--> docs_shahab_mcp_engineering_lessons_service_category_identity_and_relations",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "30,72",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "30,72",
    "target": "docs_shahab_mcp_engineering_lessons_service_category_identity_and_relations",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking --references--> docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "108,172",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "108,172",
    "target": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_current_read_only_scope --references--> docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5",
    "target": "docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_current_read_only_scope --references--> docs_shahab_mcp_engineering_lessons_no_recursive_link_traversal",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5",
    "target": "docs_shahab_mcp_engineering_lessons_no_recursive_link_traversal",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_direct_source_discovery --references--> docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "38,41",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "38,41",
    "target": "docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_shahab_mcp_engineering_lessons_adapter_responsibilities",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "24",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "target": "docs_shahab_mcp_engineering_lessons_adapter_responsibilities",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_shahab_mcp_engineering_lessons_bank_profile_responsibilities",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "24",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "target": "docs_shahab_mcp_engineering_lessons_bank_profile_responsibilities",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_shahab_mcp_engineering_lessons_bank_shared_layer_responsibilities",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "24",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "target": "docs_shahab_mcp_engineering_lessons_bank_shared_layer_responsibilities",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_shahab_mcp_engineering_lessons_core_public_responsibilities",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "24",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "target": "docs_shahab_mcp_engineering_lessons_core_public_responsibilities",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary --references--> docs_shahab_mcp_engineering_lessons_current_read_only_scope",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5",
    "target": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_history_is_not_current_evidence --references--> docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5,25",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_history_is_not_current_evidence",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,25",
    "target": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow --references--> docs_shahab_mcp_engineering_lessons_direct_source_discovery",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "12,41",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "12,41",
    "target": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_source_version_and_hash_preflight --references--> docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "15,18",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_source_version_and_hash_preflight",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "15,18",
    "target": "docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_20q_plan_and_rubric --conceptually_related_to--> docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "164-171,173-185,191-193",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_20q_plan_and_rubric",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "164-171,173-185,191-193",
    "target": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_gate_evidence_levels --conceptually_related_to--> docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L134-L142",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L134-L142",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_fixture_isolation_and_clean_checkout --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_tool_result_vs_content_result",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "درس PR8/PR9، خطوط 197–205",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_fixture_isolation_and_clean_checkout",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR8/PR9، خطوط 197–205",
    "target": "docs_shahab_mcp_engineering_lessons_tool_result_vs_content_result",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_freeze_integrity --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "درس PR13 و بخش 8، خطوط 239–242",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR13 و بخش 8، خطوط 239–242",
    "target": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_gate_distinctions --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 9 و PR12–PR14، خطوط 247–253",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 9 و PR12–PR14، خطوط 247–253",
    "target": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "بخش 8، خطوط 174–230",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "بخش 8، خطوط 174–230",
    "target": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "درس PR12–PR14، خطوط 247–250",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR12–PR14، خطوط 247–250",
    "target": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes --references--> docs_bank_public_mcp_development_playbook_test_result_classes",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "164-171,173-175",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "164-171,173-175",
    "target": "docs_bank_public_mcp_development_playbook_test_result_classes",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate --references--> docs_bank_public_mcp_development_playbook_six_stdio_user_journeys",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "155,157-159",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "155,157-159",
    "target": "docs_bank_public_mcp_development_playbook_six_stdio_user_journeys",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate --references--> docs_bank_public_mcp_development_playbook_time_budget_sequence",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "13,47-55,57,59-61,64,66,68",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "13,47-55,57,59-61,64,66,68",
    "target": "docs_bank_public_mcp_development_playbook_time_budget_sequence",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_question_scoring --references--> docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L188-L202",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_question_scoring",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L188-L202",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_scope_not_expand_to_other_bank --references--> docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "13,15",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_scope_not_expand_to_other_bank",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "13,15",
    "target": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_20_question_acceptance --references--> docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "176",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_20_question_acceptance",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "176",
    "target": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline --references--> docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "176,210,214",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "176,210,214",
    "target": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "testing",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_runtime_evidence_and_trace --references--> docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "136,178,218",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_shahab_mcp_engineering_lessons_runtime_evidence_and_trace",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "136,178,218",
    "target": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_branches --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_table_workbook_structure",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "122",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_branches",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "122",
    "target": "docs_shahab_mcp_engineering_lessons_table_workbook_structure",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_digital_systems --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "120",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "120",
    "target": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_news --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_news_sort_before_limit",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "123",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_news",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "123",
    "target": "docs_shahab_mcp_engineering_lessons_news_sort_before_limit",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_rss --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "124",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_rss",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "124",
    "target": "docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_branches --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L122",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_branches",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L122",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "historical_source_location": "L107",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L107",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_categories --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L112",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_categories",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L112",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contact --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L121",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contact",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L121",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_sitemap",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "111",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "111",
    "target": "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_categories",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "112",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "112",
    "target": "docs_bank_public_mcp_development_playbook_tool_categories",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_list_pages",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "113",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "113",
    "target": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_read_page",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "114",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "114",
    "target": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_services",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "115",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "115",
    "target": "docs_bank_public_mcp_development_playbook_tool_services",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_service_details",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "116",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "116",
    "target": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_search",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "117",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "117",
    "target": "docs_bank_public_mcp_development_playbook_tool_search",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_digital_systems",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "120",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "120",
    "target": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_contact",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "121",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "121",
    "target": "docs_bank_public_mcp_development_playbook_tool_contact",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_branches",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "122",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "122",
    "target": "docs_bank_public_mcp_development_playbook_tool_branches",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_news",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "123",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "123",
    "target": "docs_bank_public_mcp_development_playbook_tool_news",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_rss",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "124",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "124",
    "target": "docs_bank_public_mcp_development_playbook_tool_rss",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_faq",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "125",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "125",
    "target": "docs_bank_public_mcp_development_playbook_tool_faq",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "historical_source_location": "L115",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L115",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_digital_systems --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L120",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L120",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_faq --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L125",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_faq",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L125",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "historical_source_location": "L108",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L108",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_list_pages --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L113",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L113",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_news --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L123",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_news",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L123",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "historical_source_location": "L109",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L109",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_page --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L114",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L114",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_rss --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L124",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_rss",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L124",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "historical_source_location": "L112",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L112",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_search --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L117",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_search",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L117",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "historical_source_location": "L111",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L111",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_service_details --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L116",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L116",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "historical_source_location": "L110",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L110",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_services --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L115",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_services",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L115",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "tool-contract",
    "historical_source_location": "L106",
    "relation": "references",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "L106",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_sitemap --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "L111",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "L111",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.75,
    "context": "graph-retrieval",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_shahab_mcp_engineering_lessons_graph_identity_and_lifecycle --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_link_local_context",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "خطوط 70–77",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Only separate C01–C03 lifecycle and TK08 parser lessons occur in lines 70–77; no sentence asserts this cross-lesson relation."
    },
    "source": "docs_shahab_mcp_engineering_lessons_graph_identity_and_lifecycle",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "خطوط 70–77",
    "target": "docs_shahab_mcp_engineering_lessons_link_local_context",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.75,
    "context": "policy",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_shahab_mcp_engineering_lessons_performance_measurement --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "اصول اجرایی و بخش 9، خطوط 9–18، 251–270",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Lines 9–18 describe incremental capability work and lines 251–270 describe measurement; co-presence does not state a direct relation between them."
    },
    "source": "docs_shahab_mcp_engineering_lessons_performance_measurement",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "اصول اجرایی و بخش 9، خطوط 9–18، 251–270",
    "target": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_bank_public_mcp_development_playbook_dom_link_context --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "INFERRED_RETAINED",
        "rationale": "This relation is a cross-section synthesis; the cited passages support the two endpoint concepts, while the relationship itself is an inference. It remains explicitly INFERRED with this rationale and is not represented as a source quotation.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "TK08/PR12, lines 74-77",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "TK08/PR12, lines 74-77",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review_status": "SOURCE_BACKED_ITEM_LEVEL_SEMANTIC_REVIEW_COMPLETED"
    },
    "source": "docs_bank_public_mcp_development_playbook_dom_link_context",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "TK08/PR12, lines 74-77",
    "target": "docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_document --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Playbook line 119 specifies document reading and format evidence; it does not assert the C04 candidate-to-verified chain."
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "target": "docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "72,129",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Lessons lines 72 and 129 explicitly connect typed registry lifecycle, persistent public-tool registry, and stable IDs across restart."
    },
    "source": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72,129",
    "target": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "content",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_cache_freshness_per_item --conceptually_related_to--> docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "165-167",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Lessons lines 165–167 and Playbook line 129 both expressly define freshness at source/item level."
    },
    "source": "docs_shahab_mcp_engineering_lessons_cache_freshness_per_item",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "165-167",
    "target": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "network",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "درس PR7/PR11 و PR2، خطوط 62–69",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Lessons lines 62–69 place network-error taxonomy and REA-versus-parser distinction in adjacent but separate lessons; no explicit relation is asserted."
    },
    "source": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR7/PR11 و PR2، خطوط 62–69",
    "target": "docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "policy",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "docs_shahab_mcp_engineering_lessons_authoritative_sources --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "مقدمه و اصول اجرایی، خطوط 5–7، 9–18",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Lessons lines 5–7 identify official sources as authoritative, and line 12 explicitly starts the incremental workflow at the official source."
    },
    "source": "docs_shahab_mcp_engineering_lessons_authoritative_sources",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "مقدمه و اصول اجرایی، خطوط 5–7، 9–18",
    "target": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "testing",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_historical_run_identity",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "درس PR3 و بخش 8، خطوط 193–196، 222–230",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Lines 193–196 describe historical run identity and lines 222–230 describe the fixed rubric; their shared test context does not assert the relation."
    },
    "source": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "درس PR3 و بخش 8، خطوط 193–196، 222–230",
    "target": "docs_shahab_mcp_engineering_lessons_historical_run_identity",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "tool-contract",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_categories --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "112",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Playbook line 112 names category-tool behavior; it does not explicitly assert the C01 identity/multimembership lesson."
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_categories",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "112",
    "target": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "tool-contract",
    "relation": "conceptually_related_to",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contact --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_contact_evidence",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "121",
      "claim_status_before_correction": "RELATION_REQUIRES_SEMANTIC_REVIEW",
      "semantic_review": "N01 source-text adjudication: Playbook line 121 specifies contact-tool behavior; the separate Lessons evidence-extraction concept is not related by an explicit proposition there."
    },
    "source": "docs_bank_public_mcp_development_playbook_tool_contact",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "121",
    "target": "docs_shahab_mcp_engineering_lessons_contact_evidence",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "indexes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The source explicitly identifies the table as a search index and lists this row.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80,84",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,84"
    },
    "source": "playbook_source_index_not_api_contract",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,84",
    "target": "playbook_quick_reference_connection_security_row",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "indexes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The source explicitly identifies the table as a search index and lists this row.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80,85",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,85"
    },
    "source": "playbook_source_index_not_api_contract",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,85",
    "target": "playbook_quick_reference_catalog_pages_row",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "indexes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The source explicitly identifies the table as a search index and lists this row.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80,86",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,86"
    },
    "source": "playbook_source_index_not_api_contract",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,86",
    "target": "playbook_quick_reference_services_row",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "indexes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The source explicitly identifies the table as a search index and lists this row.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80,87",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,87"
    },
    "source": "playbook_source_index_not_api_contract",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,87",
    "target": "playbook_quick_reference_documents_row",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "indexes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The source explicitly identifies the table as a search index and lists this row.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80,88",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,88"
    },
    "source": "playbook_source_index_not_api_contract",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,88",
    "target": "playbook_quick_reference_search_row",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "indexes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The source explicitly identifies the table as a search index and lists this row.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80,89",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,89"
    },
    "source": "playbook_source_index_not_api_contract",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,89",
    "target": "playbook_quick_reference_digital_contact_branches_row",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "indexes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The source explicitly identifies the table as a search index and lists this row.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80,90",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,90"
    },
    "source": "playbook_source_index_not_api_contract",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,90",
    "target": "playbook_quick_reference_news_rss_faq_row",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "indexes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The source explicitly identifies the table as a search index and lists this row.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80,91",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,91"
    },
    "source": "playbook_source_index_not_api_contract",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,91",
    "target": "playbook_quick_reference_contract_install_restart_row",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "constrains",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Core change is a separately authorized mission under the fixed-core architecture.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "38",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "38"
    },
    "source": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "38",
    "target": "docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "A versioned Wheel is required; synthetic fixtures prove package/install boundaries, not bank correctness.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "43",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "43"
    },
    "source": "docs_bank_public_mcp_development_playbook_wheel_provenance",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "43",
    "target": "playbook_wheel_fixture_scope_limits",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The quick-reference index is not an API contract; direct source and installed package evidence govern.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "80",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80"
    },
    "source": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80",
    "target": "playbook_source_index_not_api_contract",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "requires_stage_evidence",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Each independent repair stage is checked with the fixed acceptance suite before progression.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "97",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "97"
    },
    "source": "playbook_existing_project_repair_stages",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "97",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "preserves_distinct_inventory",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The expected tool names remain separate from package distribution names.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "103",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "103"
    },
    "source": "playbook_tool_package_inventory_separation",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "103",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "constrains",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Historical test identity and a valid run deadline are preserved.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "150",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "150"
    },
    "source": "playbook_acceptance_run_identity_deadline",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "150",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "constrains",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Authorized read-only POST tests remain within the explicit endpoint operation; unauthorized or write scopes are rejected.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "156",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "156"
    },
    "source": "playbook_security_positive_negative_post_scope",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "156",
    "target": "docs_bank_public_mcp_development_playbook_no_write_login_transactions",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "constrains",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "A commit is limited to the authorized mission branch and clean baseline.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "160",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "160"
    },
    "source": "playbook_mission_branch_commit_controls",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "160",
    "target": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "constrains",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The delivery safety boundary prohibits bank writes, login and bypass; merge requires review/approval.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "172",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "172"
    },
    "source": "playbook_safety_and_merge_approval_boundary",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "172",
    "target": "docs_bank_public_mcp_development_playbook_no_write_login_transactions",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Acceptance answers must derive from tool data and raw trace; explanatory scenarios are not real operations.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "195",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "195"
    },
    "source": "playbook_acceptance_uses_raw_tool_answers",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "195",
    "target": "docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "constrains",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The exact acceptance plan text and parameters are aligned with the owner before running.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "199",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "199"
    },
    "source": "playbook_20q_plan_requires_owner_alignment",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "199",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Structural validation does not establish semantic truth; the evaluator checks source evidence.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "201",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "201"
    },
    "source": "playbook_score_validator_checks_structure_not_truth",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "201",
    "target": "docs_bank_public_mcp_development_playbook_test_result_classes",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Delivery time goals require comparable measurement with network and retry wall time included.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "225",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "225"
    },
    "source": "playbook_delivery_estimate_needs_comparable_measurement",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "225",
    "target": "docs_shahab_mcp_engineering_lessons_performance_measurement",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-index-or-constraint",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Operational acceptance, transferable package readiness and a new-bank exercise are independent gates.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "229",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "229"
    },
    "source": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "229",
    "target": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "relation": "validates_with",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The graph index must be checked against its manifest hashes before use.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "93",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "93"
    },
    "source": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "93",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "relation": "requires_retrieval_audit",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "A successful retrieval query is not proof of correct retrieval; compare it to source text.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "170-192",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "170-192"
    },
    "source": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "170-192",
    "target": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "relation": "checks",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The knowledge gate records the question, source passage, evidence match, and action before retry or change.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "72-74",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "72-74"
    },
    "source": "docs_bank_public_mcp_development_playbook_knowledge_gate",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "72-74",
    "target": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "relation": "validates_with",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The knowledge gate rejects graph conclusions when the manifest input hashes do not match.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "72,93",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "72,93"
    },
    "source": "docs_bank_public_mcp_development_playbook_knowledge_gate",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "72,93",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "relation": "records_dispatch_provenance",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The host owns the cumulative budget and each dispatch is attributed with provenance.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "110-113,235-238",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "110-113,235-238"
    },
    "source": "docs_shahab_mcp_engineering_lessons_host_owned_budget",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "110-113,235-238",
    "target": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Links remain local to the source page and retain the index page content and child-link context.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "74-77",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "74-77"
    },
    "source": "docs_bank_public_mcp_development_playbook_dom_link_context",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "74-77",
    "target": "docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "historical_source_location": "247-250",
    "relation": "distinguishes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "historical_source_location": "247-250",
      "proposition": "Package, Wheel, and skill controls remain distinct from G1-G3 evidence gates.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "249,254",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "249,254"
    },
    "source": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "249,254",
    "target": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "relation": "does_not_replace",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Fixture, replay, STDIO, live, and Gold evidence levels do not remove Freeze integrity checks.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "210-220",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "210-220"
    },
    "source": "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "210-220",
    "target": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-retrieval-control",
    "relation": "corroborates",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Wheel installation record and version/hash provenance are corroborated across approved sources.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "23-31,134-142",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "23-31,134-142"
    },
    "source": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "23-31,134-142",
    "target": "docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-semantics",
    "relation": "distinguishes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Network/transport failure is distinguished from the REA versus direct-HTML parsing path.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "62-69",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "62-69"
    },
    "source": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "62-69",
    "target": "docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "cross-section-synthesis",
    "relation": "supports",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "Response framing and integrity evidence feed source-aware retrieval quality checks.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "INFERRED_RETAINED",
        "rationale": "This relation is a cross-section synthesis; the cited passages support the two endpoint concepts, while the relationship itself is an inference. It remains explicitly INFERRED with this rationale and is not represented as a source quotation.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "52-56,170-192",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "52-56,170-192"
    },
    "source": "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "52-56,170-192",
    "target": "docs_shahab_mcp_engineering_lessons_retrieval_quality",
    "weight": 0.85
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-semantics",
    "relation": "distinguishes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "A link is not a verified digital system; identity requires its own evidence.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "84,100,148",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "84,100,148"
    },
    "source": "docs_shahab_mcp_engineering_lessons_digital_system_vs_link",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "84,100,148",
    "target": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "cross-section-synthesis",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "Freeze integrity and package/Wheel/skill gates are separate controls; one does not substitute for the other.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "INFERRED_RETAINED",
        "rationale": "This relation is a cross-section synthesis; the cited passages support the two endpoint concepts, while the relationship itself is an inference. It remains explicitly INFERRED with this rationale and is not represented as a source quotation.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "241-249",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "241-249"
    },
    "source": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "241-249",
    "target": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "weight": 0.85
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-semantics",
    "relation": "distinguishes",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Package/Wheel/skill controls remain distinct from G1-G3 evidence gates.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "247-250",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "247-250"
    },
    "source": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "247-250",
    "target": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "cross-section-synthesis",
    "relation": "includes",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "The approved source-identity manifest records the graph hash; the graph is only a retrieval index and approved source documents govern.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "INFERRED_RETAINED",
        "rationale": "This relation is a cross-section synthesis; the cited passages support the two endpoint concepts, while the relationship itself is an inference. It remains explicitly INFERRED with this rationale and is not represented as a source quotation.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "17-19,93",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "17-19,93"
    },
    "source": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "17-19,93",
    "target": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "weight": 0.85
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-semantics",
    "relation": "records_path_identity",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "Starting at a known category and persisting the official registry path connects direct source discovery to stable identity.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "34,38",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "34,38"
    },
    "source": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "34,38",
    "target": "docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
    "weight": 1.0
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "cross-source-evidence-retrieval",
    "relation": "distinguishes",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "Smoke and offline checks are distinct from live MCP/STDIO acceptance with a content assertion.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "INFERRED_RETAINED",
        "rationale": "This relation is a cross-section synthesis; the cited passages support the two endpoint concepts, while the relationship itself is an inference. It remains explicitly INFERRED with this rationale and is not represented as a source quotation.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "176,210,214",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "176,210,214"
    },
    "source": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "176,210,214",
    "target": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate",
    "weight": 0.85
  },
  {
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "context": "cross-source-evidence-retrieval",
    "relation": "distinguishes",
    "relation_evidence": {
      "claim_status": "INFERRED",
      "proposition": "A genuine absence is distinct from extraction failure and from empty RSS/parser failures.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "INFERRED_RETAINED",
        "rationale": "This relation is a cross-section synthesis; the cited passages support the two endpoint concepts, while the relationship itself is an inference. It remains explicitly INFERRED with this rationale and is not represented as a source quotation.",
        "reviewed_source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "reviewed_source_location": "89,107",
        "status": "REVIEWED"
      },
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "89,107"
    },
    "source": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "89,107",
    "target": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
    "weight": 0.85
  },
  {
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "context": "source-explicit-semantics",
    "relation": "qualifies",
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "proposition": "The response status contract distinguishes not_found from blocked/error and identifies freshness.",
      "semantic_review": {
        "direction": "source_to_target",
        "disposition": "SOURCE_SUPPORTED",
        "rationale": "The cited approved source passage states the relation proposition and its direction; relation type matches the constraint/qualification/index/semantic distinction described in the passage.",
        "reviewed_source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "reviewed_source_location": "129",
        "status": "REVIEWED"
      },
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "129"
    },
    "source": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "129",
    "target": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "weight": 1.0
  }
]
```

## Hyperedges (3)

```json
[
  {
    "confidence": "EXTRACTED",
    "confidence_score": 1,
    "historical_source_location": "7,84,86,90-104",
    "id": "public_mcp_tool_surface",
    "label": "The 15 public read-only MCP tools",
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
    "source_evidence": [
      {
        "claim_status": "EXTRACTED",
        "proposition": "The approved Playbook names 15 public read-only MCP tools and lists the tool contract rows.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "111-125"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "111-125"
  },
  {
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "id": "playbook_evidence_based_mission_delivery",
    "label": "چرخهٔ مستند از ورودی مرجع تا تحویل قابل بازتولید",
    "nodes": [
      "docs_bank_public_mcp_development_playbook_authoritative_inputs",
      "docs_bank_public_mcp_development_playbook_approved_source_identity",
      "docs_bank_public_mcp_development_playbook_wheel_provenance",
      "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
      "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
      "docs_bank_public_mcp_development_playbook_final_delivery_manifest"
    ],
    "relation": "form",
    "source_evidence": [
      {
        "claim_status": "INFERRED",
        "proposition": "The ordered evidence-based delivery cycle is synthesized from source-backed inputs, source identity, provenance, evidence-to-MCP flow, gate evidence, and final manifest.",
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "11-19,23-31,76,134-142,213-219"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "11-19,23-31,76,134-142,213-219",
    "synthesis_rationale": "Synthesis across distinct Playbook sections; the source supports member concepts but does not state this exact cycle as one proposition."
  },
  {
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "id": "shahab_mcp_engineering_lessons_evidence_chain",
    "label": "زنجیره شواهد دریافت تا پذیرش",
    "nodes": [
      "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
      "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
      "docs_shahab_mcp_engineering_lessons_retrieval_quality",
      "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels"
    ],
    "relation": "form",
    "source_evidence": [
      {
        "claim_status": "INFERRED",
        "proposition": "The evidence chain from raw response provenance through framing and retrieval to acceptance is synthesized across separate lessons.",
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "52-56,170-192,174-220"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "52-56,170-192,174-220",
    "synthesis_rationale": "Synthesis across response evidence, retrieval quality, and acceptance sections; the source does not state this exact chain as a single proposition."
  }
]
```
