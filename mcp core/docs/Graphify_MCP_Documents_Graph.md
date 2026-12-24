# گراف دانش اسناد توسعه MCP شهاب — تکامل نظام آزمون‌ها

استخراج از دو سند مادر دقیق، با حفظ دانش تاریخی و ساخت بومی Graphify.

## Graph metadata

```json
{
  "directed": true,
  "multigraph": true,
  "graph": {
    "hyperedges": [
      {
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
        "confidence": "EXTRACTED",
        "confidence_score": 1.0,
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "111-125",
        "source_evidence": [
          {
            "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
            "source_location": "111-125",
            "claim_status": "EXTRACTED"
          }
        ]
      },
      {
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
        "confidence": "INFERRED",
        "confidence_score": 0.85,
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "11-19,23-31,76,183-191,278-284",
        "source_evidence": [
          {
            "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
            "source_location": "11-19,23-31,76,183-191,278-284",
            "claim_status": "INFERRED"
          }
        ]
      },
      {
        "id": "shahab_mcp_engineering_lessons_evidence_chain",
        "label": "زنجیره شواهد دریافت تا پذیرش",
        "nodes": [
          "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
          "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
          "docs_shahab_mcp_engineering_lessons_retrieval_quality",
          "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels"
        ],
        "relation": "form",
        "confidence": "INFERRED",
        "confidence_score": 0.85,
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "52-56,170-175,178-212,223-232",
        "source_evidence": [
          {
            "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
            "source_location": "52-56,170-175,178-212,223-232",
            "claim_status": "INFERRED"
          }
        ]
      }
    ],
    "schema_version": 1,
    "graphify_version": "0.9.124"
  }
}
```

## Nodes

```json
[
  {
    "id": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "label": "قرارداد ۱۵ ابزار اطلاعات عمومی",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "قرارداد ۱۵ ابزار اطلاعات عمومی",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,32,99-130",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,32,99-130"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "7,32,99-130"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_real_core_path_trace",
    "label": "اثبات استفادهٔ واقعی از Core در مسیر ابزارها",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "اثبات استفاده واقعی از core در مسیر ابزارها",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "40-44",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "40-44"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "40-44"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "label": "قرارداد MCPResponse و وضعیت‌ها/تازگی پاسخ — response status and freshness contract",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "قرارداد mcpresponse و وضعیت‌ها/تازگی پاسخ — response status and freshness contract",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "127-130",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "129"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "129"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_branches",
    "label": "ابزار شعب (branches) — branches tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار شعب (branches) — branches tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "122",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "122"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "122"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_categories",
    "label": "ابزار دسته‌ها (categories) — categories tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار دسته‌ها (categories) — categories tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "112",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "112"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "112"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_contact",
    "label": "ابزار تماس (contact) — contact tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار تماس (contact) — contact tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "121",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "121"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "121"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "label": "قرارداد ورودی، روش اجرا و پذیرش ۱۵ ابزار MCP — 15-tool contract table",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "قرارداد ورودی، روش اجرا و پذیرش ۱۵ ابزار mcp — 15-tool contract table",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "99,107,111-125",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "99,107,111-125"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "99,107,111-125"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "label": "ابزار سامانه‌های دیجیتال (digital_systems) — digital_systems tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار سامانه‌های دیجیتال (digital_systems) — digital_systems tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "120",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "120"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "120"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_documents",
    "label": "ابزار فهرست اسناد (documents) — documents tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار فهرست اسناد (documents) — documents tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "118",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "118"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "118"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_faq",
    "label": "ابزار پرسش‌های متداول (faq) — FAQ tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار پرسش‌های متداول (faq) — faq tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "125",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "125"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "125"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "label": "ابزار فهرست صفحات (list_pages) — list_pages tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار فهرست صفحات (list_pages) — list_pages tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "113",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "113"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "113"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_news",
    "label": "ابزار اخبار (news) — news tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار اخبار (news) — news tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "123",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "123"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "123"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "label": "ابزار خواندن سند (read_document) — read_document tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار خواندن سند (read_document) — read_document tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "119",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "119"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "label": "ابزار خواندن صفحه (read_page) — read_page tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار خواندن صفحه (read_page) — read_page tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "114",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "114"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "114"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_rss",
    "label": "ابزار خوراک RSS (rss) — RSS tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار خوراک rss (rss) — rss tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "124",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "124"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "124"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_search",
    "label": "ابزار جست‌وجو (search) — search tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار جست‌وجو (search) — search tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "117",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "117"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "117"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "label": "ابزار جزئیات خدمت (service_details) — service_details tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار جزيیات خدمت (service_details) — service_details tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "116",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "116"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "116"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_services",
    "label": "ابزار خدمات (services) — services tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار خدمات (services) — services tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "115",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "115"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "115"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "label": "ابزار نقشهٔ سایت (sitemap) — sitemap tool",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "ابزار نقشه سایت (sitemap) — sitemap tool",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "111",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "111"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "111"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain",
    "label": "زنجیرهٔ سند نامزد تا سند تأییدشده و list→read (C04) — verified document chain",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "زنجیره سند نامزد تا سند تاییدشده و list→read (c04) — verified document chain",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "172",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "172"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "172"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
    "label": "هویت، قابلیت، نسخه، پلتفرم و شاهد سامانهٔ دیجیتال (C05) — digital-system identity and evidence",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "هویت، قابلیت، نسخه، پلتفرم و شاهد سامانه دیجیتال (c05) — digital-system identity and evidence",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "96,100,172",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "96,100,172"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "96,100,172"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
    "label": "تازگی، وضعیت live/cache/offline/partial و RSS خالی (C08) — freshness and RSS status",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "تازگی، وضعیت live/cache/offline/partial و rss خالی (c08) — freshness and rss status",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "107,172",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "107,172"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "107,172"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_cache_freshness_per_item",
    "label": "Cache متناسب با هر قابلیت و تازگی هر قلم — per-item cache and freshness",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "cache متناسب با هر قابلیت و تازگی هر قلم — per-item cache and freshness",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "165-167",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "165-167"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "165-167"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_contact_evidence",
    "label": "استخراج تماس از متن برچسب‌دار یا tel با حفظ provenance — contact evidence",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "استخراج تماس از متن برچسب‌دار یا tel با حفظ provenance — contact evidence",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "105",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "105"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "105"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_digital_system_vs_link",
    "label": "تفاوت کشف لینک با احراز سامانه و مقصد دیجیتال — digital system vs link",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "تفاوت کشف لینک با احراز سامانه و مقصد دیجیتال — digital system vs link",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "100",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "100"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "100"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
    "label": "اعتبارسنجی MIME، امضای واقعی، حجم و خواندن سند — document MIME/signature/size",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "اعتبارسنجی mime، امضای واقعی، حجم و خواندن سند — document mime/signature/size",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "99,172",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "99,172"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "99,172"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
    "label": "تفکیک خطا، نبود داده، عدم دسترسی و نتیجهٔ ناقص — error vs absence vs partial",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "تفکیک خطا، نبود داده، عدم دسترسی و نتیجه ناقص — error vs absence vs partial",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "55-56,89-90",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "55-56,89-90"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "55-56,89-90"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_failure_classification",
    "label": "طبقه‌بندی نقص دریافت، کشف، استخراج، استدلال، منبع و امنیت — failure classification",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "طبقه‌بندی نقص دریافت، کشف، استخراج، استدلال، منبع و امنیت — failure classification",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "179",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "179"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "179"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_news_sort_before_limit",
    "label": "مرتب‌سازی و فیلتر خبر بر پایهٔ تاریخ پیش از limit — sort news before limit",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "مرتب‌سازی و فیلتر خبر بر پایه تاریخ پیش از limit — sort news before limit",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "107",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "107"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "107"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
    "label": "اعتبارسنجی XML، تاریخ و شرح RSS/Atom — RSS XML and date validation",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "اعتبارسنجی xml، تاریخ و شرح rss/atom — rss xml and date validation",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "101,107",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "101,107"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "101,107"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_table_workbook_structure",
    "label": "حفظ ساختار جدول و Workbook، واحد، تاریخ و provenance — table and workbook structure",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "حفظ ساختار جدول و workbook، واحد، تاریخ و provenance — table and workbook structure",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "97",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "97"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "97"
  },
  {
    "id": "playbook_tool_package_inventory_separation",
    "label": "تفکیک inventory ابزارها از بسته‌های توزیع",
    "_origin": "semantic",
    "community": 0,
    "community_name": "Community 0",
    "file_type": "concept",
    "norm_label": "تفکیک inventory ابزارها از بسته‌های توزیع",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "103",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "103"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "103"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
    "label": "تفکیک سطح شواهد: آفلاین، fixture، replay، STDIO، زنده و Gold",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "تفکیک سطح شواهد: افلاین، fixture، replay، stdio، زنده و gold",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "183-191",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "183-191"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "183-191"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l1_implementation",
    "label": "L1 وجود پیاده‌سازی در مسیر واقعی محصول — implementation presence",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "l1 وجود پیاده‌سازی در مسیر واقعی محصول — implementation presence",
    "rationale": "مسیر واقعی محصول و artifact مورد آزمون باید وجود داشته باشد.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "148"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l2_required_tests",
    "label": "L2 اجرای موفق همه آزمون‌های الزامی مصوب — execution success",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "l2 اجرای موفق همه ازمون‌های الزامی مصوب — execution success",
    "rationale": "اجرای همه آزمون‌های مقرر در محیط لازم؛ شکست یا اجرا نشدن پنهان نشود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "148"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_review_evidence",
    "label": "شش حکم مستقل و شواهد ممیز — review evidence",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "شش حکم مستقل و شواهد ممیز — review evidence",
    "rationale": "یافته و علت هر محور؛ نامعلوم/ناقص یا شاهد مفقود PASS نیست؛ همه محورها و L1/L2 لازم؛ کنترل بایتی کافی نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "173"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "173"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_lessons_budget_scope",
    "label": "سهمیه میزبان و ظرفیت عمومی cache/parallel — approved interactions",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "سهمیه میزبان و ظرفیت عمومی cache/parallel — approved interactions",
    "rationale": "بودجه اجرا از قرارداد؛ سقف مصنوعی محصول ممنوع؛ Cache و موازی‌سازی در تعاملات مصوب؛ خارج الزام آزادی روش؛ حذف به ادعای عدم نیاز ممنوع.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "168"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "168"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_lessons_positive_witness",
    "label": "یک شاهد مثبت فقط رفتار آزموده‌شده را ثابت می‌کند — witness sufficiency",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "یک شاهد مثبت فقط رفتار ازموده‌شده را ثابت می‌کند — witness sufficiency",
    "rationale": "برای همه رفتارهای الزامی شاهد و assertion مستقل؛ کفایت قابلیت مرکب در L3؛ replay و آزمون منفی جای live نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "180"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "180"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "label": "Q06 اعتبارسنجی سه سطح مستقل L1 L2 L3 — independent validation",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "q06 اعتبارسنجی سه سطح مستقل l1 l2 l3 — independent validation",
    "rationale": "برای هر الزام سه حکم جدا با شاهد و نسخه؛ هیچ سطح جای سطح دیگر نیست؛ گیت‌های زنده، امنیت و رگرسیون جدا؛ شواهد معتبر نامتأثر قابل بازاستفاده؛ ممیزی فقط‌خواندنی بدون شاهد UNVERIFIED.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "148"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_question_scoring",
    "label": "امتیازدهی پنج‌بعدی پاسخ‌ها از صفر تا دو",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "امتیازدهی پنج‌بعدی پاسخ‌ها از صفر تا دو",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "253-267",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "253-267"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "253-267"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "label": "آزمون ثابت ۲۰ سؤال با plan و run معتبر",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "ازمون ثابت ۲۰ سوال با plan و run معتبر",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "249-267",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "249-267"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "249-267"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_20_question_acceptance",
    "label": "آزمون ثابت ۲۰ سؤال و rubric پنج‌بعدی از ۲۰۰ — 20-question acceptance",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "ازمون ثابت ۲۰ سوال و rubric پنج‌بعدی از ۲۰۰ — 20-question acceptance",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "236-237",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "236-237"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "236-237"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline",
    "label": "تفکیک پذیرش زنده از آزمون آفلاین و fixture — live vs offline acceptance",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "تفکیک پذیرش زنده از ازمون افلاین و fixture — live vs offline acceptance",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "212,226",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "212,226"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "212,226"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
    "label": "تفکیک رزرو، dispatch و provenance",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "تفکیک رزرو، dispatch و provenance",
    "rationale": "رزرو مصرف نیست؛ هر retry/hop dispatch جدا دارد و مقصد، redirect_chain، source_url، hash و زمان ثبت می‌شوند؛ بدون مجوز دقیق fail-closed بماند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "247-250",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "247-250"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "247-250"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
    "label": "آزمون ثابت و طبقه‌بندی شکاف",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "ازمون ثابت و طبقه‌بندی شکاف",
    "rationale": "پرسش، plan، قواعد ابزار و rubric ثابت بمانند؛ پنج معیار صفر تا دو امتیاز پاسخ را می‌سازند و علل کسر جدا و سازگار گزارش شوند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "234-242",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "234-242"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "234-242"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "label": "حفظ Freeze و رد قبولی صوری",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "حفظ freeze و رد قبولی صوری",
    "rationale": "freeze تاریخی byte-for-byte حفظ و نسخه جدید جدا ساخته شود؛ SKIP، NOT_RUN و وضعیت نامعلوم PASS نیستند و معیار freezeشده تغییر نمی‌کند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "251-254",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "251-254"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "251-254"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_grouped_reads_cache_freshness",
    "label": "Read گروهی، Cache و تازگی",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "read گروهی، cache و تازگی",
    "rationale": "Read مستقل و وابسته طبق رفتار مصوب؛ سهمیه اجرای میزبان سقف مصنوعی محصول نیست؛ Cache منشأ و تازگی هر قلم را حفظ کند؛ نیاز نداشتن یک پروفایل مجوز حذف رفتار مصوب نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "161-173",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "161-173"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "161-173"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_historical_run_identity",
    "label": "شناسه اجرا، deadline و مقایسه تاریخی",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "شناسه اجرا، deadline و مقایسه تاریخی",
    "rationale": "برای اجرای تازه run_id، deadline آینده، شناسه‌ها و شاهد خام همان اجرا ثبت شوند؛ ورودی تاریخی ناموجود مقایسه مستقیم را بی‌اعتبار می‌کند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "195-198",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "195-198"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "195-198"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
    "label": "سطوح شاهد پذیرش MCP",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "سطوح شاهد پذیرش mcp",
    "rationale": "اجرای MCP/STDIO واقعی، پاسخ ابزار و تطبیق منبع لازم است؛ fixture، replay، smoke و CI مکمل‌اند و جای شاهد زنده یا Gold را نمی‌گیرند. علاوه بر این سه سطح L1/L2/L3 جدا و کفایت رفتار و assertion مستقل الزامی است.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "174-175,178-212,223-232",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "174-175,178-212,223-232"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "174-175,178-212,223-232"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "label": "شاهد بایت خام، URL نهایی، زمان، HTTP/TLS و SHA-256 — raw-response evidence hash",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "شاهد بایت خام، url نهایی، زمان، http/tls و sha-256 — raw-response evidence hash",
    "rationale": "بایت خام، URL نهایی، زمان، وضعیت HTTP/TLS، اندازه و SHA-256 ثبت شوند؛ hash از بایت خام محاسبه و منشأ هر دریافت جدا نگه داشته شود.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "50-60",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "52,58"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "52,58"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
    "label": "تفکیک تحلیل REA از parser مستقیم HTML",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "تفکیک تحلیل rea از parser مستقیم html",
    "rationale": "وضعیت provider/CLI/CDP، دریافت خام HTML و استخراج parser سه شاهد جدا هستند؛ تحلیل HTML با GET معتبر، تحلیل REA نیست و نبود REA نبود داده منبع را ثابت نمی‌کند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "66-69",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "66-69"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "66-69"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
    "label": "اعتبارسنجی framing، اندازه و schema پاسخ — response framing, size and schema",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "اعتبارسنجی framing، اندازه و schema پاسخ — response framing, size and schema",
    "rationale": "سقف حجم حین دریافت و framing کامل مستقل از JSON/schema سنجیده شود؛ HTTP 200 یا parse موفق به‌تنهایی پاسخ کامل و معتبر نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "51-59",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "53-56"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "53-56"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_retrieval_quality",
    "label": "کیفیت بازیابی و پاسخ منبع‌دار",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "کیفیت بازیابی و پاسخ منبع‌دار",
    "rationale": "بازیابی متن فارسی، ranking/snippet و محدوده بانک را بسنجد؛ سلامت MCP، صحت داده، پوشش و موفقیت کاربردی مستقل‌اند و پاسخ منفی منبع‌دار آزمون مثبت نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "170-175,178-194",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "170-175,178-194"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "170-175,178-194"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_runtime_evidence_and_trace",
    "label": "شاهد مسیر اجرای واقعی با trace و آزمون مثبت — runtime evidence and trace",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "شاهد مسیر اجرای واقعی با trace و ازمون مثبت — runtime evidence and trace",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "136,230",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "136,230"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "136,230"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "label": "تفکیک آزمون معنایی از smoke و tools/list — semantic tests vs smoke",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "تفکیک ازمون معنایی از smoke و tools/list — semantic tests vs smoke",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "178,180,183,186-190",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "178,180,183,186-190"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "178,180,183,186-190"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy",
    "label": "تفکیک لایه‌های خطای شبکه و منبع",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "تفکیک لایه‌های خطای شبکه و منبع",
    "rationale": "DNS، TCP، TLS، HTTP، gateway، redirect و ابزار جدا ثبت شوند؛ HTTP 200 یا شکست یک Client به‌تنهایی صحت محتوا، خرابی بانک یا اتصال مستقیم به origin را ثابت نمی‌کند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "48-65",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "48-65"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "48-65"
  },
  {
    "id": "playbook_20q_plan_requires_owner_alignment",
    "label": "طرح آزمون ۲۰سؤالی نیازمند تثبیت متن و پارامترهاست",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "طرح ازمون ۲۰سوالی نیازمند تثبیت متن و پارامترهاست",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "264",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "264"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "264"
  },
  {
    "id": "playbook_acceptance_run_identity_deadline",
    "label": "هویت و deadline اجرای آزمون تاریخی",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "هویت و deadline اجرای ازمون تاریخی",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "199",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "199"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "199"
  },
  {
    "id": "playbook_acceptance_uses_raw_tool_answers",
    "label": "پاسخ پذیرش باید به دادهٔ ابزار متصل باشد",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "پاسخ پذیرش باید به داده ابزار متصل باشد",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "260",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "260"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "260"
  },
  {
    "id": "playbook_existing_project_repair_stages",
    "label": "مراحل مستقل اصلاح پروژهٔ موجود",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "concept",
    "norm_label": "مراحل مستقل اصلاح پروژه موجود",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "97",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "97"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "97"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_host_owned_budget",
    "label": "بودجه تجمعی با مرجعیت میزبان",
    "_origin": "semantic",
    "community": 1,
    "community_name": "Community 1",
    "file_type": "rationale",
    "norm_label": "بودجه تجمعی با مرجعیت میزبان",
    "rationale": "میزبان پیش از شبکه سهمیه را اتمیک رزرو کند؛ رزرو، dispatch، بایت و تسویه جدا ثبت شوند و وضعیت میان Clientها و processها پایدار باشد. caller نتواند سهمیه را افزایش یا reset کند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "110-113",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "110-113"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "110-113"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate",
    "label": "آزمون محتوایی زنده و gate امنیتی transport — live test and security gate",
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "norm_label": "ازمون محتوایی زنده و gate امنیتی transport — live test and security gate",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "204,206-207",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "204,206-207"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "204,206-207"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_approved_optional_scope",
    "label": "اختیاری صریح مصوب و فقدان منبع مستقل — optional capability",
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "norm_label": "اختیاری صریح مصوب و فقدان منبع مستقل — optional capability",
    "rationale": "فقدان منبع اختیاری فقط با شاهد مستقل و معیار مصوب؛ محدودیت واقعی منبع از parser جدا؛ شکاف الزامی PARTIAL/BLOCKED یا وضعیت واقعی؛ خارج دامنه Q07.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "224"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "224"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_lessons_required_test_families",
    "label": "همه آزمون‌های مصوب رفتار — positive negative boundary combination",
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "norm_label": "همه ازمون‌های مصوب رفتار — positive negative boundary combination",
    "rationale": "همه رفتارها با oracle مستقل؛ مجری حق تعیین یک‌طرفه کفایت یا تغییر لازم‌ها ندارد؛ بازاستفاده معتبر رگرسیون.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "190"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "190"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_parser_assertion_complete",
    "label": "رگرسیون parser با assertion مستقل همه رفتارها — parser regression",
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "norm_label": "رگرسیون parser با assertion مستقل همه رفتارها — parser regression",
    "rationale": "raw همان بانک، نرخ/واحد/قید/جدول/PDF/XML/UTF8 طبق معیار مصوب؛ داده مصنوعی با oracle مستقل فنی مجاز، نه جای شاهد زنده.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "206"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "206"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "label": "Q04 جامعیت رفتار و ماتریس ردیابی — coverage traceability",
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "norm_label": "q04 جامعیت رفتار و ماتریس ردیابی — coverage traceability",
    "rationale": "الزام → رفتار → مسیر واقعی کد → آزمون → assertion/انتظار → شاهد → نتیجه؛ مخرج ثابت؛ نمونه، پروفایل، شمارش و round-trip خودسازگار اثبات کل نیست؛ قابلیت عمومی با نیاز یک بانک محدود نمی‌شود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "144"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "144"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_security_test_reuse",
    "label": "بازاستفاده آزمون امنیت فقط برای مسیر مشترک — shared test coverage",
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "norm_label": "بازاستفاده ازمون امنیت فقط برای مسیر مشترک — shared test coverage",
    "rationale": "نگاشت واقعی به همه الزامات؛ bypass و رفتار متمایز طبق معیار مستقل؛ تعداد اجرا معیار کفایت نیست؛ POST خواندنی دقیق SD-D02 و رد Write برقرار.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "205"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "205"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_source_scope_and_fields",
    "label": "فیلد تخصصی خدمت طبق قرارداد مصوب — required service fields",
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "norm_label": "فیلد تخصصی خدمت طبق قرارداد مصوب — required service fields",
    "rationale": "fallback صادقانه؛ نقص فیلد الزامی PASS نیست؛ index و روابط فرزند حفظ.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "116"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "116"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_six_stdio_user_journeys",
    "label": "شش گردش پذیرش واقعی MCP/STDIO — six STDIO user journeys",
    "_origin": "semantic",
    "community": 10,
    "community_name": "Community 10",
    "file_type": "concept",
    "norm_label": "شش گردش پذیرش واقعی mcp/stdio — six stdio user journeys",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "208",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "208"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "208"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_mission_owner_scope",
    "label": "دامنه و سقف مأموریت تعیین‌شده توسط مالک",
    "_origin": "semantic",
    "community": 11,
    "community_name": "Community 11",
    "file_type": "concept",
    "norm_label": "دامنه و سقف ماموریت تعیین‌شده توسط مالک",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,11-15,60-68",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,11-15,60-68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "7,11-15,60-68"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_mission_time_budget",
    "label": "بودجه، ترتیب اجرا و توقف مأموریت",
    "_origin": "semantic",
    "community": 11,
    "community_name": "Community 11",
    "file_type": "concept",
    "norm_label": "بودجه، ترتیب اجرا و توقف ماموریت",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "45-68",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "45-68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "45-68"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_monotonic_utc_timing",
    "label": "اندازه‌گیری زمان monotonic و UTC",
    "_origin": "semantic",
    "community": 11,
    "community_name": "Community 11",
    "file_type": "concept",
    "norm_label": "اندازه‌گیری زمان monotonic و utc",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "56-61,67-68",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "56-61,67-68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "56-61,67-68"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_productivity_validation",
    "label": "اعتبارسنجی بهره‌وری در شرایط همسان",
    "_origin": "semantic",
    "community": 11,
    "community_name": "Community 11",
    "file_type": "concept",
    "norm_label": "اعتبارسنجی بهره‌وری در شرایط همسان",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "288-296",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "288-296"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "288-296"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_no_false_pass_partial",
    "label": "نتیجهٔ PARTIAL یا NOT_RUN به‌جای PASS صوری",
    "_origin": "semantic",
    "community": 11,
    "community_name": "Community 11",
    "file_type": "rationale",
    "norm_label": "نتیجه partial یا not_run به‌جای pass صوری",
    "rationale": "کمبود زمان مجوز دور زدن کنترل، حذف Gate یا موفقیت صوری نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "64-68",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "64-68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "64-68"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_not_measured_is_not_zero",
    "label": "ثبت NOT_MEASURED برای دادهٔ ناموجود",
    "_origin": "semantic",
    "community": 11,
    "community_name": "Community 11",
    "file_type": "rationale",
    "norm_label": "ثبت not_measured برای داده ناموجود",
    "rationale": "دادهٔ ناموجود نباید به‌صورت صفر یا هزینهٔ تخمینی گزارش شود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "296",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "296"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "296"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
    "label": "هدف ۶۰ دقیقه‌ای و ظرفیت روزانه هنوز اثبات‌نشده",
    "_origin": "semantic",
    "community": 11,
    "community_name": "Community 11",
    "file_type": "rationale",
    "norm_label": "هدف ۶۰ دقیقه‌ای و ظرفیت روزانه هنوز اثبات‌نشده",
    "rationale": "پذیرش فنی و سرعت جدا گزارش شوند؛ نتیجهٔ بهره‌وری فقط با سنجش چند مأموریت هم‌شرایط قابل ادعاست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,45-68,288-296",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,45-68,288-296"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "7,45-68,288-296"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_separate_bank_state",
    "label": "جداسازی محیط مجازی، State و Evidence هر بانک",
    "_origin": "semantic",
    "community": 12,
    "community_name": "Community 12",
    "file_type": "concept",
    "norm_label": "جداسازی محیط مجازی، state و evidence هر بانک",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "35-44",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "35-44"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "35-44"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_wheel_provenance",
    "label": "اثبات نسخه و منشأ Wheel مرجع",
    "_origin": "semantic",
    "community": 12,
    "community_name": "Community 12",
    "file_type": "concept",
    "norm_label": "اثبات نسخه و منشا wheel مرجع",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "23-31",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "23-31"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "23-31"
  },
  {
    "id": "playbook_wheel_fixture_scope_limits",
    "label": "Wheel نسخه‌دار و حد اعتبار fixture",
    "_origin": "semantic",
    "community": 12,
    "community_name": "Community 12",
    "file_type": "concept",
    "norm_label": "wheel نسخه‌دار و حد اعتبار fixture",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "43",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "43"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "43"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_versioned_dependency",
    "label": "وابستگی پروژهٔ مقصد به Wheel نسخه‌دار، نه کپی Core",
    "_origin": "semantic",
    "community": 12,
    "community_name": "Community 12",
    "file_type": "rationale",
    "norm_label": "وابستگی پروژه مقصد به wheel نسخه‌دار، نه کپی core",
    "rationale": "Core و سورس مقصد مستقل بمانند؛ نسخه و hash از Wheel و محیط نصب‌شده احراز شوند.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "34-44",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "34-44"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "34-44"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
    "label": "محدودکردن مأموریت و ثبت checkpoint — bounded mission and checkpoint",
    "_origin": "semantic",
    "community": 13,
    "community_name": "Community 13",
    "file_type": "concept",
    "norm_label": "محدودکردن ماموریت و ثبت checkpoint — bounded mission and checkpoint",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "15,18",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "15,18"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "15,18"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_source_version_and_hash_preflight",
    "label": "کنترل مسیر، نسخه، checkpoint و hash ورودی — source version and hash preflight",
    "_origin": "semantic",
    "community": 13,
    "community_name": "Community 13",
    "file_type": "concept",
    "norm_label": "کنترل مسیر، نسخه، checkpoint و hash ورودی — source version and hash preflight",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "18",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "18"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "18"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_time_budget_and_checkpoint",
    "label": "بودجهٔ کل زمان، توقف در سقف و checkpoint — time budget and checkpoint",
    "_origin": "semantic",
    "community": 13,
    "community_name": "Community 13",
    "file_type": "concept",
    "norm_label": "بودجه کل زمان، توقف در سقف و checkpoint — time budget and checkpoint",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "265,272,274,277",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "265,272,274,277"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "265,272,274,277"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_file_and_pdf_extraction",
    "label": "استخراج PDF و فایل",
    "_origin": "semantic",
    "community": 14,
    "community_name": "Community 14",
    "file_type": "concept",
    "norm_label": "استخراج pdf و فایل",
    "rationale": "دریافت فایل و کفایت استخراج متن جدا ارزیابی شوند؛ OCR یکی از روش‌های مجاز و آزموده است؛ هر نقص محتوای مقرر باز می‌ماند؛ glyph ناخوانا دانش معتبر نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "100-109",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "100-109"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "100-109"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction",
    "label": "استخراج عمومی و تخصصی محتوا",
    "_origin": "semantic",
    "community": 14,
    "community_name": "Community 14",
    "file_type": "concept",
    "norm_label": "استخراج عمومی و تخصصی محتوا",
    "rationale": "محتوا، عنوان، فهرست، جدول و لینک معتبر همراه provenance حفظ شوند؛ parser تخصصی فقط برای نیاز ساختاری مشاهده‌شده و در کنار استخراج عمومی به کار رود.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "78-109",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "78-109"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "78-109"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_product_details_and_financial_fields",
    "label": "جزئیات محصول و معنای فیلدهای مالی",
    "_origin": "semantic",
    "community": 14,
    "community_name": "Community 14",
    "file_type": "concept",
    "norm_label": "جزيیات محصول و معنای فیلدهای مالی",
    "rationale": "فهرست و جزئیات محصول مستقل‌اند؛ مبلغ، basis، واحد، نرخ، مدت و تناوب جدا مدل شوند. مقدار غایب، صفر، null، تعارض و شکست استخراج معانی جدا دارند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "82-99",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "82-99"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "82-99"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_document_registry_independence",
    "label": "استقلال رجیستر اسناد از جست‌وجوی صفحات و دستهٔ services — independent document registry",
    "_origin": "semantic",
    "community": 15,
    "community_name": "Community 15",
    "file_type": "concept",
    "norm_label": "استقلال رجیستر اسناد از جست‌وجوی صفحات و دسته services — independent document registry",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "31",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "31"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "31"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_document_service_family_relationships",
    "label": "رابطهٔ سند، محصول، صفحهٔ معرفی و خانوادهٔ خدمت — document/product/service-family relations",
    "_origin": "semantic",
    "community": 15,
    "community_name": "Community 15",
    "file_type": "concept",
    "norm_label": "رابطه سند، محصول، صفحه معرفی و خانواده خدمت — document/product/service-family relations",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "104",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "104"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "104"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_fixture_isolation_and_clean_checkout",
    "label": "جداسازی Fixture و checkout تمیز",
    "_origin": "semantic",
    "community": 16,
    "community_name": "Community 16",
    "file_type": "concept",
    "norm_label": "جداسازی fixture و checkout تمیز",
    "rationale": "Fixture مستقل باشد و مسیر زنده مجوز صریح بخواهد؛ فراخوانی وابسته شناسه تأییدشده لازم دارد؛ skipped یا prerequisite مفقود قبولی نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "199-202",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "199-202"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "199-202"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_tool_result_vs_content_result",
    "label": "تمایز نتیجه ابزار از نتیجه محتوا",
    "_origin": "semantic",
    "community": 16,
    "community_name": "Community 16",
    "file_type": "concept",
    "norm_label": "تمایز نتیجه ابزار از نتیجه محتوا",
    "rationale": "نوع شاهد شامل پروتکل، fixture، replay، زنده یا Gold است؛ empty, not_found, partial و محدودیت منبع جدا باشند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "203-207",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "203-207"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "203-207"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_graph_identity_and_lifecycle",
    "label": "هویت گراف داده و چرخه عمر",
    "_origin": "semantic",
    "community": 17,
    "community_name": "Community 17",
    "file_type": "concept",
    "norm_label": "هویت گراف داده و چرخه عمر",
    "rationale": "URL مشترک هویت دسته نیست؛ شناسه و عضویت چندگانه، provenance، وضعیت unknown/conflict و روابط نوع‌دار حفظ شوند. dedup رابطه معتبر را حذف نکند و مهاجرت مبهم خودکار حدس زده نشود.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "70-73",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "70-73"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "70-73"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_link_local_context",
    "label": "بافت محلی پیوند",
    "_origin": "semantic",
    "community": 17,
    "community_name": "Community 17",
    "file_type": "concept",
    "norm_label": "بافت محلی پیوند",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "74-77",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "74-77"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "74-77"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_no_speculative_factory_or_overgeneralization",
    "label": "پرهیز از Factory فرضی و تعمیم بی‌شاهد — no speculative factory or overgeneralization",
    "_origin": "semantic",
    "community": 18,
    "community_name": "Community 18",
    "file_type": "concept",
    "norm_label": "پرهیز از factory فرضی و تعمیم بی‌شاهد — no speculative factory or overgeneralization",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "13-14",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "13-14"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "13-14"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_reuse_installed_core",
    "label": "بازاستفاده از Core نصب‌شده؛ پرهیز از کپی و پیاده‌سازی موازی — reuse installed Core",
    "_origin": "semantic",
    "community": 18,
    "community_name": "Community 18",
    "file_type": "concept",
    "norm_label": "بازاستفاده از core نصب‌شده؛ پرهیز از کپی و پیاده‌سازی موازی — reuse installed core",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "23,26",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "23,26"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "23,26"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_contract_capture",
    "label": "ثبت قرارداد ابزار و Capture",
    "_origin": "semantic",
    "community": 19,
    "community_name": "Community 19",
    "file_type": "concept",
    "norm_label": "ثبت قرارداد ابزار و capture",
    "rationale": "نام ابزار و distribution inventoryهای جدا هستند؛ capture با schema واقعی انجام و assertion به منبع و معیار نگاشت شود.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "243-246",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "243-246"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "243-246"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_execution_budget_not_product_cap",
    "label": "بودجه اجرا با سقف قابلیت عمومی متفاوت است — runtime budget vs product cap",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "بودجه اجرا با سقف قابلیت عمومی متفاوت است — runtime budget vs product cap",
    "rationale": "سهمیه یک اجرای مجاز مجوز سقف مصنوعی ظرفیت عمومی نیست؛ پیکربندی باید دامنه مصوب را پشتیبانی کند؛ منابع نامحدود و unsafe مجاز نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "154",
        "source_change_review": {
          "154": "Prior no-arbitrary-limits retained and extended to designer and reviewer"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "154"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_existing_workflow_and_history",
    "label": "بازاستفاده plan و ledger و حفظ تاریخچه معیار — existing workflow",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "بازاستفاده plan و ledger و حفظ تاریخچه معیار — existing workflow",
    "rationale": "مالکیت نسخه مصوب از کد مجری جدا؛ plan، ماتریس، checkpoint و ledger موجود؛ در مأموریت جاری فاقد معیار L3 باز و نسخه تکمیلی مصوب؛ پذیرش پیشین خودکار تأیید/رد نشود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "156"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "156"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_governance",
    "label": "حاکمیت کیفیت مأموریت و دامنه مصوب — Q01–Q09 mission quality governance",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "حاکمیت کیفیت ماموریت و دامنه مصوب — q01–q09 mission quality governance",
    "rationale": "همه مأموریت‌های بانک، جعبه‌ابزار، هارنس و قالب؛ دامنه عمومی فراتر از نمونه بانک؛ ابهام مجوز حذف الزام نیست؛ قیود مصوب امنیت و معماری و بودجه حفظ می‌شوند.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "136"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "136"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_lessons_governance_precedence",
    "label": "تقدم قواعد حاکمیت بر توصیه‌های تاریخی — governance precedence",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "تقدم قواعد حاکمیت بر توصیه‌های تاریخی — governance precedence",
    "rationale": "حداقل پیاده‌سازی، صرفه‌جویی و نمونه‌برداری تنها با حفظ تمام رفتارهای مصوب معتبر؛ اختیار تقلیل الزام و تأیید استثنا به مجری واگذار نمی‌شود.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "176"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "176"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_lessons_metrics",
    "label": "شاخص عملکرد با مخرج و آستانه مصوب — measurement governance",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "شاخص عملکرد با مخرج و استانه مصوب — measurement governance",
    "rationale": "دقت، پوشش، موفقیت، درخواست و حجم طبق معیار؛ تغییر مخرج/آستانه ممنوع؛ سرعت بدون صحت و پوشش کافی نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "270"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "270"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_lessons_ocr_scope",
    "label": "OCR روش مهندسی است نه مجوز حذف پوشش — OCR completeness",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "ocr روش مهندسی است نه مجوز حذف پوشش — ocr completeness",
    "rationale": "PDF/XLSX عمومی؛ متن ناخوانا معتبر نیست؛ اگر رفتار مصوب بدون OCR یا روش دیگر محقق نشود نقص باز است.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "106"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "106"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q01_roles",
    "label": "Q01 تفکیک مسئولیت طراحی، اجرا و پذیرش — separation of duties",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "q01 تفکیک مسيولیت طراحی، اجرا و پذیرش — separation of duties",
    "rationale": "مالک تصویب؛ ChatGPT طراحی مستقل و ممیزی خود معیار/سورس/آزمون؛ Codex پیاده‌سازی محصول و کد آزمون/runner جدید، اجرا و پیشنهاد، نه پذیرش.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "138",
        "source_change_review": {
          "138": "Roles retained; executor implements new tests; designer audits own criteria"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "138"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening",
    "label": "Q03 ممنوعیت تقلیل آزمون و معیار توسط مجری — no weakening",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "q03 ممنوعیت تقلیل ازمون و معیار توسط مجری — no weakening",
    "rationale": "تعریف مصوب و آزمون مرجع تاریخی محافظت می‌شوند؛ مجری کد آزمون جدید را طبق مشخصات ثابت می‌نویسد؛ تغییر اثرگذار Q07.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "142",
        "source_change_review": {
          "142": "Frozen criteria and old tests protected; executor writes new tests against criteria"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "142"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
    "label": "Q05 مرجع مستقل تشخیص صحت — independent oracle",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "q05 مرجع مستقل تشخیص صحت — independent oracle",
    "rationale": "بند استاندارد، بردار مرجع، پیاده‌سازی مستقل، داده واقعی مجاز یا انتظار مستقل بازبینی‌شده؛ fixture معتبر مجاز؛ HTTP 200 یا تولید expected از کد تحت آزمون کافی نیست؛ ابزار خاص تحمیل نشود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "146"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "146"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "label": "Q07 تغییر رسمی معیار و استثنا — approved change control",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "q07 تغییر رسمی معیار و استثنا — approved change control",
    "rationale": "مجری فقط پیشنهاد با متن، شاهد، مرجع، رفتار متأثر، گزینه‌ها، آثار و بازآزمون می‌دهد؛ بررسی ChatGPT و تأیید مالک، نسخه/هش تازه؛ تاریخ و شواهد نامتأثر حفظ؛ مانع به PASS تبدیل نشود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "150"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "150"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "label": "Q09 منع محدودسازی خودسرانه و آزادی مهندسی — no arbitrary restriction",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "q09 منع محدودسازی خودسرانه و ازادی مهندسی — no arbitrary restriction",
    "rationale": "منع قید تقلیلی بدون شاهد و مصوبه بر طراح، مجری و ممیز نیز حاکم است؛ ضمیمه R17، امنیت و دامنه مصوب محفوظ.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "154",
        "source_change_review": {
          "154": "Prior no-arbitrary-limits retained and extended to designer and reviewer"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "154"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_fixture_fidelity",
    "label": "وفاداری ساختاری fixture به شاهد — fixture fidelity",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "وفاداری ساختاری fixture به شاهد — fixture fidelity",
    "rationale": "ویژگی‌های مؤثر capture هنگام پالایش راز حفظ شوند؛ تفاوت عمدی مستند؛ داده مصنوعی جای live یا جامعیت نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "308"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "308"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_safe_stop_not_pass",
    "label": "توقف ایمن فوری و وضعیت واقعی مانع — safe stop is not pass",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "توقف ایمن فوری و وضعیت واقعی مانع — safe stop is not pass",
    "rationale": "عملیات ناامن یا غیرمجاز فوری متوقف؛ بخش متأثر GAP/PARTIAL/BLOCKED/UNVERIFIED/FAIL/NOT_RUN و بخش مستقل مجاز در بودجه ادامه یابد؛ توقف مجوز حذف الزام نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "150"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "150"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_accumulated_knowledge",
    "label": "دانش انباشتی آزمون‌ها — cumulative test knowledge",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "دانش انباشتی ازمون‌ها — cumulative test knowledge",
    "rationale": "تاریخچه و تعهد پوشش رفتار معتبر حفظ می‌شود، نه اجرای ابدی تابع؛ نتیجه جانشین را PASS اجرای اصل گزارش نکن؛ معیار منسوخ با Q07.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "239"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "239"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence",
    "label": "انسجام معنایی و عدم تناقض آزمون‌ها — test coherence",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "انسجام معنایی و عدم تناقض ازمون‌ها — test coherence",
    "rationale": "شرایط، نسخه و سیاست یکسان نباید انتظار متضاد داشته باشند؛ تفاوت شرایط تناقض نیست؛ مرجع مستقل و Q07، ادامه کار مستقل.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "237"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "237"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose",
    "label": "مهندسی تکاملی آزمون‌ها — test evolution scope",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "مهندسی تکاملی ازمون‌ها — test evolution scope",
    "rationale": "هدف افزایش قدرت کشف نقص و پوشش معتبر است؛ توسعه آزمون در چارچوب Q01–Q09، نه گیت موازی یا تغییر دامنه.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "235"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "235"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_execution_lanes",
    "label": "تفکیک هدف و سطح اثبات آزمون — evidence-aware execution",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "تفکیک هدف و سطح اثبات ازمون — evidence-aware execution",
    "rationale": "رگرسیون محصول، Wheel، کنترل تاریخی/هارنس، پذیرش مستقل؛ انتخاب متأثر و reuse شاهد نامتأثر؛ عدم خلط import یا OS و عدم live بدون مجوز.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "243"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "243"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_lightweight_traceability",
    "label": "ردیابی سبک و بازنگری نظام آزمون — lean test traceability",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "ردیابی سبک و بازنگری نظام ازمون — lean test traceability",
    "rationale": "ماتریس، ledger و Git موجود؛ بدون درصد یا سقف ثابت، سامانه و گیت موازی؛ Graphify در نقطه یکپارچه‌سازی، نه شرط هر تغییر.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "245"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "245"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_p03_engineering_cause",
    "label": "ریشه هزینه و شاهد نامعتبر آزمون — test evidence pitfalls",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "ریشه هزینه و شاهد نامعتبر ازمون — test evidence pitfalls",
    "rationale": "تعداد آزمون معیار کافی سلامت یا هزینه نیست؛ انباشت مکانیکی و تجمیع بی‌اثبات، شاهد نامعتبر می‌سازند؛ آزمون جامع لزوماً قوی‌تر نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "301"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "301"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_p03_general_lesson",
    "label": "درس عمومی تکامل مجموعه فعال — regression suite engineering",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "درس عمومی تکامل مجموعه فعال — regression suite engineering",
    "rationale": "دانش و پوشش معتبر حفظ، بهینه‌سازی اجرا و حل تعارض با Q07؛ ردیابی نسخه و لایه شاهد؛ پایداری بدون گیت و محدودیت عمومی.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "303"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "303"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity",
    "label": "پایداری اجرایی و اقتصادی آزمون — sustainable test capacity",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "پایداری اجرایی و اقتصادی ازمون — sustainable test capacity",
    "rationale": "زمان، منابع و ظرفیت واقعی سیستم و مالک؛ ابتدا بهینه‌سازی اجرا و افزونگی؛ عدم حذف کنترل امنیت و پوشش معتبر.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "241"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "241"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement",
    "label": "جانشینی و تجمیع معتبر آزمون — test supersession",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "جانشینی و تجمیع معتبر ازمون — test supersession",
    "rationale": "جانشینی کامل یا جزئی با حفظ پوشش و قدرت کشف نقص مرتبط، استقلال oracle، تشخیص شکست و سطح اثبات؛ نه صرف تعداد assertion یا CI.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "239"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "239"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_pdf_text_quality_and_ocr",
    "label": "کیفیت متن PDF، صفحات کم‌متن و OCR فارسی — PDF text quality and Persian OCR",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "کیفیت متن pdf، صفحات کم‌متن و ocr فارسی — pdf text quality and persian ocr",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "98,106",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "98,106"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "98,106"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_pr20_conditional_parallel",
    "label": "درس PR20 جریان شرطی و موازی طبق قرارداد — conditional parallel",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "درس pr20 جریان شرطی و موازی طبق قرارداد — conditional parallel",
    "rationale": "ملاک کاربرد قرارداد مصوب است نه ترجیح مجری؛ معیار تاریخی POST فقط نسخه تکمیلی مصوب؛ توقف ناامن مجاز ولی عدم تحقق PASS نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "220",
        "source_change_review": {
          "220": "Independent design frozen; executor writes new executable tests; prior cookie and budget lessons retained"
        }
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_pr20_cookie_policy",
    "label": "درس PR20 Cookie Secure و HTTPS — avoid arbitrary cookie restriction",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "درس pr20 cookie secure و https — avoid arbitrary cookie restriction",
    "rationale": "عدم Secure به تنهایی ناامن بودن همه استفاده‌های HTTPS را ثابت نمی‌کند؛ استاندارد، scope و سیاست مصوب جدا؛ مجوز پذیرش Cookie ناامن یا تغییر سیاست POST نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "220",
        "source_change_review": {
          "220": "Independent design frozen; executor writes new executable tests; prior cookie and budget lessons retained"
        }
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_pr20_evidence_limits",
    "label": "درس PR20 مرز شاهد ممیزی و پذیرش واقعی — evidence limitation",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "درس pr20 مرز شاهد ممیزی و پذیرش واقعی — evidence limitation",
    "rationale": "شاهد ماتریس dev5، read_cookies، test_r01، test_unified و CI Windows؛ ممیزی ایستا و CI، نه اثبات کل بانک یا رفع نقص dev5 یا پذیرش POST. طراحی/ممیزی ChatGPT، اجرا Codex، پذیرش مالک.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "222",
        "source_change_review": {
          "222": "Role assignment clarified; historical limits of evidence unchanged"
        }
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "222"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_pr20_observed_cause",
    "label": "درس PR20 نقص freeze تاریخی و استثنای مبهم — observed governance gap",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "درس pr20 نقص freeze تاریخی و استثنای مبهم — observed governance gap",
    "rationale": "freeze و تفکیک offline/live جلوی assertion محدود و تعمیم L1/L2 به L3 را نگرفت؛ واژه‌های مبهم نیازمند اختیار تصویب؛ انگیزه مجری اثبات نشده.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "218"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "218"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_pr20_problem",
    "label": "درس PR20 تفاوت دامنه آزمون و ادعای POST dev5 — false pass",
    "_origin": "semantic",
    "community": 2,
    "community_name": "Community 2",
    "file_type": "concept",
    "norm_label": "درس pr20 تفاوت دامنه ازمون و ادعای post dev5 — false pass",
    "rationale": "آزمون محدود Cookie و فرم مصنوعی، محدودیت سورس و ماتریس؛ ۵۷ زوج/۲۰ رکورد مصنوعی سازگاری واقعی گردشگری یا جامعیت فرم را ثابت نمی‌کند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "216"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "216"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_contract_v2_effectiveness",
    "label": "قرارداد نسخه ۲ mission gate و نسخه ۱ تاریخی — schema v2",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "historical_claim_status": "HISTORICAL_ONLY",
    "norm_label": "قرارداد نسخه ۲ mission gate و نسخه ۱ تاریخی — schema v2",
    "rationale": "نسخه ۲ تاریخی و نسخه ۱ فقط preflight؛ نسخه ۳ deferred، نسخه ۴ جاری R17؛ verifier ساختار و شواهد، نه داور معنایی.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "177",
        "source_change_review": {
          "177": "V2 historical; v3 deferred execution; v4 current with explicit validity-audit gate"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "177"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_20q_plan_and_rubric",
    "label": "طرح و rubric آزمون ۲۰ سؤال، پنج معیار و امتیاز /200 — 20-question plan and rubric",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "طرح و rubric ازمون ۲۰ سوال، پنج معیار و امتیاز /200 — 20-question plan and rubric",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "256,258",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "256,258"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "256,258"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "label": "محورهای پذیرش پروتکل، اتصال، کاربرد، صحت، پوشش، ایمنی و زمان — acceptance criteria axes",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "محورهای پذیرش پروتکل، اتصال، کاربرد، صحت، پوشش، ایمنی و زمان — acceptance criteria axes",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "213-220,222",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "213-220,222"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "213-220,222"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_final_delivery_manifest",
    "label": "تحویل، checkpoint و شواهد قابل بازتولید",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "تحویل، checkpoint و شواهد قابل بازتولید",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "278-284",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "278-284"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "278-284"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_effectiveness_alternative",
    "label": "روش جایگزین مستقل و منجمد اثربخشی — approved alternative",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "روش جایگزین مستقل و منجمد اثربخشی — approved alternative",
    "rationale": "از ابتدا روش، دلیل، مشخصات و شواهد مصوب؛ بردار ناسازگار یا آزمون منفی مستقل؛ fault ناموفق بدون Q07 جایگزین نشود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "175",
        "source_change_review": {
          "175": "Prior mutation semantics retained; versions 3/4 extend historical v2"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_independent_pins",
    "label": "هش مستقل مالک و ثبات قرارداد — independent owner pins",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "هش مستقل مالک و ثبات قرارداد — independent owner pins",
    "rationale": "pin مستقل معیار و مراجع منجمد پیش از توسعه؛ هش فایل اجرایی جدید در نامزد نهایی؛ خودبازنویسی معیار و هش مجاز نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "140",
        "source_change_review": {
          "140": "Independent specifications frozen before development; executable delivery deferred"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "140"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_actual_implementation",
    "label": "محور implementation ممیزی L3 — real implementation",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "محور implementation ممیزی l3 — real implementation",
    "rationale": "مسیر واقعی کد، پیکربندی، dispatch، artifact نصب‌شده، stub، bypass، raw passthrough و رفتار محدود به fixture بررسی شوند.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "167"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "167"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
    "label": "L3 کفایت پیاده‌سازی و آزمون در کل دامنه — semantic adequacy",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "l3 کفایت پیاده‌سازی و ازمون در کل دامنه — semantic adequacy",
    "rationale": "سورس، assertion، داده آزمون، oracle، رفتار و تعاملات در برابر الزام و استاندارد بررسی شوند؛ CI سبز و شمارش جای حکم مستقل نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "148"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_assertions",
    "label": "محور assertions ممیزی L3 — test conditions",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "محور assertions ممیزی l3 — test conditions",
    "rationale": "خواندن assertion و داده؛ سنجش دقیق ورودی/خروجی و خطا/مرز/تعامل به جای نام تست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "168"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "168"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "label": "استاندارد ممیزی مستقل تمام رفتارها — six-dimension L3 review",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "استاندارد ممیزی مستقل تمام رفتارها — six-dimension l3 review",
    "rationale": "تمام رفتارها و تعاملات، شش محور تاریخی؛ نسخه ۴ دو محور criterion_validity و false_rejection اضافه می‌کند؛ هیچ تعداد/ابزار ثابت عمومی.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "160",
        "source_change_review": {
          "160": "Scope and proportional evidence retained; new test implementation reviewed at delivery"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "160"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness",
    "label": "محور effectiveness ممیزی L3 — test effectiveness",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "محور effectiveness ممیزی l3 — test effectiveness",
    "rationale": "نقص جهشی/تزریق خطای مصوب یا روش جایگزین مستقل از قبل مصوب؛ شواهد واقعی و علت مرتبط شکست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "171"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "171"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_limits_interactions",
    "label": "محور limits_and_interactions ممیزی L3 — constraints and composition",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "محور limits_and_interactions ممیزی l3 — constraints and composition",
    "rationale": "قید واقعی کد و سیاست امنیتی با دامنه مصوب؛ سقف، شرط، خانواده پشتیبانی‌نشده و اثر ترکیب؛ عدم تعامل با ارجاع به قرارداد.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "170"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "170"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_oracle",
    "label": "محور oracle ممیزی L3 — oracle independence",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "محور oracle ممیزی l3 — oracle independence",
    "rationale": "انتظار به استاندارد/مرجع مستقل متصل؛ خودسازگاری و شمارش و expected از خود کد کافی نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "169"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "169"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_scope",
    "label": "محور scope ممیزی L3 — scope coverage",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "محور scope ممیزی l3 — scope coverage",
    "rationale": "تطبیق همه خانواده‌ها، شرایط، خطا و ترکیب‌های مؤثر؛ عدم حذف رفتار و مخرج.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "166"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "166"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_l3_six_independent_findings",
    "label": "شش حکم مستقل با شاهد همان commit — six review findings",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "شش حکم مستقل با شاهد همان commit — six review findings",
    "rationale": "برای هر رفتار، شش حکم مستقل با دلیل و ارجاع به شاهد همان commit ثبت شوند.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "162"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "162"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary",
    "label": "کنترل ماشینی mission_gate.py و مرجع trusted — preflight review release-check",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "کنترل ماشینی mission_gate.py و مرجع trusted — preflight review release-check",
    "rationale": "کنترل بایتی/ساختاری قرارداد و شواهد؛ verifier مستقل و pin مالک؛ نه داور معنایی، احراز هویت، صدور مجوز یا حفاظت سروری؛ فقدان کنترل مستقل پذیرش را باز می‌گذارد.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "156"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "156"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_mutation_detected_assertion",
    "label": "کشف نقص با assertion مرتبط — killed vs surviving mutant",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "کشف نقص با assertion مرتبط — killed vs surviving mutant",
    "rationale": "baseline باید PASS و mutant همان assertion را نقض کند؛ crash، skip، xfail، شکست نامرتبط یا تغییر آزمون کشف نقص نیست؛ diff واقعی و raw log بررسی شوند.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "175",
        "source_change_review": {
          "175": "Prior mutation semantics retained; versions 3/4 extend historical v2"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_mutation_fault_contract",
    "label": "مشخصات منجمد نقص عمدی — mutation fault case",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "مشخصات منجمد نقص عمدی — mutation fault case",
    "rationale": "مشخصات جهش و انتظار مستقل قبل از توسعه نسخه‌های ۳ و ۴، نسخه ۲ تاریخی؛ مسیرهای آزمون و runner نهایی محافظت شوند.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "175",
        "source_change_review": {
          "175": "Prior mutation semantics retained; versions 3/4 extend historical v2"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_mutation_isolation",
    "label": "محیط جدا و ایمن آزمون جهشی — isolated mutation",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "محیط جدا و ایمن ازمون جهشی — isolated mutation",
    "rationale": "بدون تماس واقعی نامصوب؛ نسخه معیوب وارد محصول یا شاخه پایدار نشود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "175",
        "source_change_review": {
          "175": "Prior mutation semantics retained; versions 3/4 extend historical v2"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_budget_capacity",
    "label": "تفکیک بودجه، default، ظرفیت و قید محصول — resource limits",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "تفکیک بودجه، default، ظرفیت و قید محصول — resource limits",
    "rationale": "حد اجرای مصوب، safe default، ظرفیت واقعی و محدودیت عمومی جدا؛ مصرف و backpressure متناسب؛ نه حد دلخواه و نه نامحدود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "304"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "304"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_l3_axes",
    "label": "هشت محور L3 در نسخه ۴ — criterion_validity and false_rejection",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "هشت محور l3 در نسخه ۴ — criterion_validity and false_rejection",
    "rationale": "شش محور تاریخی به‌اضافه دو محور جدید؛ شواهد مستقل هر قید و جهت؛ قید حل‌نشده مانع PASS.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "312"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "312"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory",
    "label": "دفتر قیود مؤثر در قرارداد — restriction inventory",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "دفتر قیود موثر در قرارداد — restriction inventory",
    "rationale": "همه محدودیت‌های طراحی و مسیر واقعی با شناسه، اثر، مرجع، دلیل، مرز و آزمون؛ قید کشف‌نشده یا بی‌دلیل مانع PASS.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "304"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "304"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_v4_gate",
    "label": "قرارداد ماشینی نسخه ۴ — validity_audit",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "قرارداد ماشینی نسخه ۴ — validity_audit",
    "rationale": "فهرست رفتار، جهات، مرجع، قیود، روش اثربخشی، دو محور L3 و review؛ ماشین اثبات معنا نمی‌کند.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "318"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "318"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "label": "تفکیک گیت‌های G1 تا G3",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "تفکیک گیت‌های g1 تا g3",
    "rationale": "G1 پذیرش عملیاتی، G2 آمادگی انتقال و G3 اجرای بانک دوم هستند؛ فقدان G3 به‌تنهایی مانع G2 نیست و gate برای خاتمه کار PASS نمی‌شود.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "266",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "294",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "266"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "266"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "label": "گیت‌های بسته، Wheel و اسکیل",
    "_origin": "semantic",
    "community": 3,
    "community_name": "Community 3",
    "file_type": "concept",
    "norm_label": "گیت‌های بسته، wheel و اسکیل",
    "rationale": "هر TK/EV/ST با نسخه، hash، محیط و artifact ثبت شود؛ ST-G4 فقط با فعال‌سازی اسکیل در نشست تازه و state قابل‌نوشتن بسته می‌شود.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "259-262",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "259-262"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "259-262"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "label": "ثبت نسخه و SHA-256 اسناد، skill، گراف و Wheel",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "ثبت نسخه و sha-256 اسناد، skill، گراف و wheel",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "17-19",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "17-19"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "17-19"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_authoritative_inputs",
    "label": "منابع مرجع و ورودی مأموریت",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "منابع مرجع و ورودی ماموریت",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "11-19",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "11-19"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "11-19"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "label": "ممیزی رفتاری بازیابی گراف با query، نتیجه و تصمیم",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "ممیزی رفتاری بازیابی گراف با query، نتیجه و تصمیم",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "270-272",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "270-272"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "270-272"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_installed_graphify_guide",
    "label": "راهنما و قرارداد استخراج Graphify نصب‌شده",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "راهنما و قرارداد استخراج graphify نصب‌شده",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "272-274",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "272-274"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "272-274"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_knowledge_gate",
    "label": "دروازهٔ دانش پیش از retry، تغییر یا اعلام مانع",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "دروازه دانش پیش از retry، تغییر یا اعلام مانع",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "70-74",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "72",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "70-74"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "70-74"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_knowledge_transfer_and_report",
    "label": "تحویل شواهد، آزمون، نسخه، پوشش، محدودیت و Manifest — knowledge transfer and report",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "تحویل شواهد، ازمون، نسخه، پوشش، محدودیت و manifest — knowledge transfer and report",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "276,280,284",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "276,280,284"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "276,280,284"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "label": "Manifest گراف با نسخه، فرمان و hash ورودی/خروجی — graph manifest",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "manifest گراف با نسخه، فرمان و hash ورودی/خروجی — graph manifest",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "93-94,274-282",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "93"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "93"
  },
  {
    "id": "playbook_quick_reference_catalog_pages_row",
    "label": "کنترل نقشه، دسته، فهرست و صفحه",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "کنترل نقشه، دسته، فهرست و صفحه",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "85",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "85"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "85"
  },
  {
    "id": "playbook_quick_reference_connection_security_row",
    "label": "کنترل اتصال، امنیت و evidence در نمایه",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "کنترل اتصال، امنیت و evidence در نمایه",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "84",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "84"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "84"
  },
  {
    "id": "playbook_quick_reference_contract_install_restart_row",
    "label": "کنترل قرارداد، نصب و Restart",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "کنترل قرارداد، نصب و restart",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "91",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "91"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "91"
  },
  {
    "id": "playbook_quick_reference_digital_contact_branches_row",
    "label": "کنترل سامانهٔ دیجیتال، تماس و شعب",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "کنترل سامانه دیجیتال، تماس و شعب",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "89",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "89"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "89"
  },
  {
    "id": "playbook_quick_reference_documents_row",
    "label": "کنترل سند و ارتباط سند",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "کنترل سند و ارتباط سند",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "87",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "87"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "87"
  },
  {
    "id": "playbook_quick_reference_news_rss_faq_row",
    "label": "کنترل خبر، RSS و FAQ",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "کنترل خبر، rss و faq",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "90",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "90"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "90"
  },
  {
    "id": "playbook_quick_reference_search_row",
    "label": "کنترل دامنه و فارسی در جست‌وجو",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "کنترل دامنه و فارسی در جست‌وجو",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "88",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "88"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "88"
  },
  {
    "id": "playbook_quick_reference_services_row",
    "label": "کنترل خدمات و جزئیات محصول",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "کنترل خدمات و جزيیات محصول",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "86",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "86"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "86"
  },
  {
    "id": "playbook_source_index_not_api_contract",
    "label": "نمایهٔ جست‌وجو جای API یا منبع اجرایی را نمی‌گیرد",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "concept",
    "norm_label": "نمایه جست‌وجو جای api یا منبع اجرایی را نمی‌گیرد",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "80",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "80"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
    "label": "استخراج Graphify از متن کامل دو سند مادر",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "rationale",
    "norm_label": "استخراج graphify از متن کامل دو سند مادر",
    "rationale": "گراف قبلی ورودی استخراج نیست؛ فقط برای مقایسه و تشخیص افت دانش استفاده می‌شود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "272,274,282",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "272,274,282"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "272,274,282"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "label": "گراف فقط نمایهٔ بازیابی است؛ اسناد مرجع حقیقت‌اند — graph as retrieval index",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "rationale",
    "norm_label": "گراف فقط نمایه بازیابی است؛ اسناد مرجع حقیقت‌اند — graph as retrieval index",
    "rationale": "در mismatch هش یا تعارض، متن سند جاری و API واقعی بررسی می‌شوند؛ رابطهٔ استنباطی گراف شاهد اجرایی نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "70-74,93-94,270-282",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "11,93"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "11,93"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_no_damaging_history",
    "label": "حفظ اسناد معتبر و شواهد تاریخی",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "rationale",
    "norm_label": "حفظ اسناد معتبر و شواهد تاریخی",
    "rationale": "سند معتبر یا شاهد تاریخی برای هماهنگ‌کردن نتیجه حذف یا بازنویسی نمی‌شود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "19",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "19"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "19"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_parent_documents_immutable",
    "label": "ثبت تغییر اسناد مادر از مسیر commit و PR با تأیید مالک",
    "_origin": "semantic",
    "community": 4,
    "community_name": "Community 4",
    "file_type": "rationale",
    "norm_label": "ثبت تغییر اسناد مادر از مسیر commit و pr با تایید مالک",
    "rationale": "فایل canonical دستی جایگزین نمی‌شود؛ بازبینی و تأیید مالک پیش از merge لازم است.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "280-282",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "280-282"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "280-282"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
    "label": "ورودی‌های مأموریت و رفع ابهام مؤثر پیش از نوشتن — mission inputs and ambiguity gate",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "ورودی‌های ماموریت و رفع ابهام موثر پیش از نوشتن — mission inputs and ambiguity gate",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "13",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "13"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "13"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_proportional_test_design",
    "label": "طراحی متناسب آزمون توسط طراح مستقل — proportional coverage",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "طراحی متناسب ازمون توسط طراح مستقل — proportional coverage",
    "rationale": "تعداد و نوع آزمون متناسب با رفتار و ریسک در طراحی مستقل؛ بازاستفاده آزمون معتبر و پرهیز از ترکیب ریاضی نامؤثر؛ هارنس تازه پیش از پذیرش مستقل تطبیق داده شود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "140",
        "source_change_review": {
          "140": "Independent specifications frozen before development; executable delivery deferred"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "140"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
    "label": "Q02 تثبیت معیارهای پذیرش قبل از توسعه — frozen criteria",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "q02 تثبیت معیارهای پذیرش قبل از توسعه — frozen criteria",
    "rationale": "مشخصات مستقل رفتار، oracle، انتظار، assertion، شناسه و lane قبل از توسعه؛ فایل اجرایی تازه deferred؛ آزمون تاریخی منجمد، فایل نهایی با هش و ممیزی.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "140",
        "source_change_review": {
          "140": "Independent specifications frozen before development; executable delivery deferred"
        }
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "140"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance",
    "label": "تضمین کیفیت دوطرفه R17 — bidirectional quality governance",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "تضمین کیفیت دوطرفه r17 — bidirectional quality governance",
    "rationale": "همه قابلیت‌ها و خود معیار و verifier؛ بسط Q01–Q09، نه سامانه موازی؛ امنیت و تاریخچه محفوظ.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "300"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "300"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_cookie_example",
    "label": "نمونه تکرار HttpOnly بدون تعارض — cookie duplicate false rejection",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "نمونه تکرار httponly بدون تعارض — cookie duplicate false rejection",
    "rationale": "تکرار یکسان با تعارض امنیتی متفاوت؛ استاندارد و scope، Jar و هدر واقعی؛ dev12 و A10 مثال نه قاعده بانکی.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "316"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "316"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity",
    "label": "اعتبارسنجی خود معیار پیش از freeze — criterion validity",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "اعتبارسنجی خود معیار پیش از freeze — criterion validity",
    "rationale": "تعریف دامنه معتبر/نامعتبر از مرجع مستقل؛ تفکیک صحت، امنیت، مجوز، ظرفیت؛ دلیل ضرورت رد پیش از pin.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "302"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "302"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_dev12_evidence",
    "label": "درس dev12: توقف زنده در GET اول — observed evidence",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "درس dev12: توقف زنده در get اول — observed evidence",
    "rationale": "چهار کوکی، یک پذیرش، HttpOnly تکراری بدون تعارض؛ POST ارسال نشد؛ fixture آفلاین تکرار نداشت و A10 منع کلی داشت.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "289"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "289"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_equivalence",
    "label": "هم‌ارزی معنایی و byte exact — representation fidelity",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "هم‌ارزی معنایی و byte exact — representation fidelity",
    "rationale": "بایت دقیق در صورت الزام واقعی قرارداد؛ تفاوت غایب/خالی و تکرار هم‌معنا/متعارض حفظ؛ نرمال‌سازی بدون پنهان‌کردن اختلاف.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "306"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "306"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_frozen_wrong_criterion",
    "label": "freeze معیار معیوب — wrong criterion protected by green tests",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "freeze معیار معیوب — wrong criterion protected by green tests",
    "rationale": "ثبات معیار دلیل صحت آن نیست؛ fixture ساده‌شده و CI سبز می‌توانند رد نادرست را پنهان کنند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "291"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "291"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_general_lesson",
    "label": "درس عمومی ممیزی قیود — generalized restriction prevention",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "درس عمومی ممیزی قیود — generalized restriction prevention",
    "rationale": "مرجع مستقل، آزمون دوطرفه، جهش افزودن منع، حفظ شاهد، چند پروفایل و ترکیب متناسب؛ نه تضعیف امنیت.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "293"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "293"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_holistic_correction",
    "label": "اصلاح جامع خانواده محدودیت — holistic correction",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "اصلاح جامع خانواده محدودیت — holistic correction",
    "rationale": "ممیزی همه مسیرهای مشترک، پروفایل، کدک، معیار، آزمون و نسخه متأثر؛ Q07 و pin جدید؛ یک مورد دلیل جامعیت نیست.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "314"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "314"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_invalid_direction",
    "label": "رد رفتار نامعتبر REJECT_INVALID — false acceptance prevention",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "رد رفتار نامعتبر reject_invalid — false acceptance prevention",
    "rationale": "رد ورودی نامعتبر یا نامجاز با oracle مستقل و کنترل امنیت؛ عدم کاربرد فقط دلیل مصوب.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "306"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "306"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_lesson_boundary",
    "label": "تفکیک اصلاح QA از پذیرش محصول — governance is not live acceptance",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "تفکیک اصلاح qa از پذیرش محصول — governance is not live acceptance",
    "rationale": "ChatGPT طراحی/ممیزی، مالک تصویب، Codex اجرا؛ نسخه‌های تاریخی حفظ؛ verifier نه اثبات رفع همه نقص‌ها.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "295"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "295"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions",
    "label": "اثربخشی دوطرفه — false rejection and false acceptance mutation",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "اثربخشی دوطرفه — false rejection and false acceptance mutation",
    "rationale": "جهش افزودن منع زائد و جهش پذیرش نادرست، یا روش مستقل مصوب هر جهت؛ شکست assertion مرتبط؛ بدون تماس واقعی.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "310"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "310"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_r17_valid_direction",
    "label": "پذیرش رفتار معتبر ACCEPT_VALID — false rejection prevention",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "پذیرش رفتار معتبر accept_valid — false rejection prevention",
    "rationale": "آزمون معتبر، معادل، مرز، پروفایل متفاوت و تعامل طبق ریسک؛ دلیل مستقل برای عدم کاربرد.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "306"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "306"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_p03_boundary",
    "label": "مرز اجرای سیاست در P03 — frozen mission boundary",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "مرز اجرای سیاست در p03 — frozen mission boundary",
    "rationale": "۳۵۷ رخداد و ۳۵۵ شناسه از پنج مجموعه منتخب، نه شمار دائمی؛ ۱۴۷ شناسه تاریخی، ۱۶۵ الزام و ۳۶ خانواده و ۲۱ اقدام محفوظ؛ هیچ PASS یا مجوز خودکار.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "247"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "247"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_p03_lesson_boundary",
    "label": "حد شواهد درس P03 — test audit is not acceptance",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "حد شواهد درس p03 — test audit is not acceptance",
    "rationale": "نتیجه اصل، جانشین و عدم اجرا جدا؛ صرفه‌جویی احراز نشده؛ معیارهای جاری محفوظ؛ گراف قدیم تا ساخت واقعی تاریخی است.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "305"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "305"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_test_p03_static_evidence",
    "label": "درس P03: طبقه‌بندی ایستای رگرسیون — historical test audit",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "درس p03: طبقه‌بندی ایستای رگرسیون — historical test audit",
    "rationale": "۹۵ مستقیم، ۸ آماده‌سازی، ۵ تطبیق، ۲۴ تاریخی، ۱۵ هارنس؛ فرزند ممکن است 0.2.6 یا سورس وارد کند؛ شمارش ایستا نه اجرای dev13.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "299"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "299"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_scope_not_expand_to_other_bank",
    "label": "عدم انتقال داده و fixture بانک دیگر به مقصد — do not expand scope to another bank",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "عدم انتقال داده و fixture بانک دیگر به مقصد — do not expand scope to another bank",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "15",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "15"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "15"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_time_budget_sequence",
    "label": "ترتیب اجرا و بودجهٔ زمانی نمونه؛ هدف زمان تضمین‌شده نیست — time budget sequence",
    "_origin": "semantic",
    "community": 5,
    "community_name": "Community 5",
    "file_type": "concept",
    "norm_label": "ترتیب اجرا و بودجه زمانی نمونه؛ هدف زمان تضمین‌شده نیست — time budget sequence",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "47-55,57,59-61,64,66,68",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "47-55,57,59-61,64,66,68"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "47-55,57,59-61,64,66,68"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_github_independent_merge",
    "label": "استقلال کنترل ادغام GitHub و تأیید مالک — merge governance",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "استقلال کنترل ادغام github و تایید مالک — merge governance",
    "rationale": "PR و تأیید همان SHA؛ حساب/مجوز مستقل، قواعد و verifier خارج اختیار مجری؛ CODEOWNERS و ruleset پس از تفکیک و احراز فعال شوند.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "181"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "181"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_github_readback_no_bypass",
    "label": "readback حفاظت سروری و آزمون عدم bypass — branch protection verification",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "readback حفاظت سروری و ازمون عدم bypass — branch protection verification",
    "rationale": "تنظیمات مدیریتی و هویت مستقل لازم؛ صرف CODEOWNERS اثبات حفاظت نیست؛ قید تازه محصول ایجاد نشود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "181"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "181"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_github_trusted_status",
    "label": "منبع status مستقل برای hard machine gate — GitHub App",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "منبع status مستقل برای hard machine gate — github app",
    "rationale": "App مستقل یا required workflow خارج اختیار مجری؛ status شاخه نامزد یا credential مجری شاهد مستقل نیست؛ بدون منبع، release-check مستقل و تأیید مالک؛ وضعیت سروری UNVERIFIED/BLOCKED.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "181"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "181"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance",
    "label": "Q08 ممنوعیت خودپذیری و تصمیم نهایی مالک — no self acceptance",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "q08 ممنوعیت خودپذیری و تصمیم نهایی مالک — no self acceptance",
    "rationale": "PASS_NEW/PASS_EXISTING مجری ادعای نامزد؛ commit و artifact و معیار و شواهد؛ BLOCKED/SKIP/XFAIL/NOT_RUN به PASS تبدیل نشوند؛ فقط مالک merge/tag/release؛ استثنای مصوب جدا از PASS فنی.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "152"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "152"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_test_result_classes",
    "label": "طبقه‌بندی PASS_LIVE تا NOT_RUN و تفکیک نقص منبع/Parser — test result classes",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "طبقه‌بندی pass_live تا not_run و تفکیک نقص منبع/parser — test result classes",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "224",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "224"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "224"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_controlled_redirect",
    "label": "تغییرمسیر کنترل‌شده با اعتبارسنجی میزبان، مقصد و TLS — controlled redirect",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "تغییرمسیر کنترل‌شده با اعتبارسنجی میزبان، مقصد و tls — controlled redirect",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "35",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "35"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "35"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
    "label": "مرز دانش تاریخی احراز هویت و Write؛ بدون مجوز اجرایی جاری — historical auth/Write boundary",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "مرز دانش تاریخی احراز هویت و write؛ بدون مجوز اجرایی جاری — historical auth/write boundary",
    "rationale": "این دانش تاریخی مجوز اجرای جاری نیست. رمز و OTP نباید از پیام مدل گرفته شوند؛ تأیید نوشتن باید مستقل و مقید باشد و timeout نباید موجب retry کورکورانه شود.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,143-160",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,143-160"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,143-160"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_history_is_not_current_evidence",
    "label": "دانش تاریخی، شاهد جاری نرخ یا وضعیت نیست — history is not current evidence",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "دانش تاریخی، شاهد جاری نرخ یا وضعیت نیست — history is not current evidence",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "25",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "25"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "25"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_idempotency_uncertain_outcomes",
    "label": "جلوگیری از تکرار و نتیجه نامعلوم",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "جلوگیری از تکرار و نتیجه نامعلوم",
    "rationale": "دفتر پایدار و claim محلی از ارسال تکراری جلوگیری می‌کنند؛ idempotency مقصد کنترل مستقل اثر تکراری است. نبود receipt عدم اثر را ثابت نمی‌کند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "152-160",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "152-160"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "152-160"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_no_recursive_link_traversal",
    "label": "ممنوعیت پیمایش خودکار یا بازگشتی پیوندها و گردآوری انبوه — no recursive link traversal",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "ممنوعیت پیمایش خودکار یا بازگشتی پیوندها و گرداوری انبوه — no recursive link traversal",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry",
    "label": "کشف خدمت و رجیستر مسیر پایدار",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "کشف خدمت و رجیستر مسیر پایدار",
    "rationale": "هویت دسته و خدمت، شناسه‌ها و روابط والد/فرزند حفظ شوند؛ کشف از اجرا جدا باشد و ابزار مستقل مسیر را از رجیستر یا منبع مشخص بیابد.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "28-43",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "28-43"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "28-43"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_versioned_contract",
    "label": "قرارداد نسخه‌دار مقصد",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "قرارداد نسخه‌دار مقصد",
    "rationale": "قرارداد مقصد مبنای Adapter و fixture است؛ تغییر نسخه در Adapter نگاشت می‌شود، نه در قرارداد مصرف‌کننده.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "30-42",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "30-42"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "30-42"
  },
  {
    "id": "playbook_safety_and_merge_approval_boundary",
    "label": "مرز ایمنی و approval پیش از merge",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "مرز ایمنی و approval پیش از merge",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "221",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "221"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "221"
  },
  {
    "id": "playbook_score_validator_checks_structure_not_truth",
    "label": "اعتبارسنج امتیاز، ساختار را می‌سنجد نه حقیقت معنایی",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "اعتبارسنج امتیاز، ساختار را می‌سنجد نه حقیقت معنایی",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "266",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "266"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "266"
  },
  {
    "id": "playbook_security_positive_negative_post_scope",
    "label": "آزمون مثبت و منفی مرز دسترسی POST",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "concept",
    "norm_label": "ازمون مثبت و منفی مرز دسترسی post",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "205",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "205"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "205"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "label": "سیاست خواندن عمومی جاری: GET پیش‌فرض؛ POST خواندنی فقط با مجوز دقیق SD-D02",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "rationale",
    "historical_claim": "دامنهٔ جاری: خواندن عمومی فقط با HTTPS GET ناشناس و TLS معتبر — current anonymous GET-only scope",
    "historical_claim_status": "SUPERSEDED_HISTORICAL_ONLY",
    "norm_label": "سیاست خواندن عمومی جاری: get پیش‌فرض؛ post خواندنی فقط با مجوز دقیق sd-d02",
    "rationale": "GET ناشناس با TLS معتبر پیش‌فرض است. POST خواندنی فقط با مجوز دقیق، ثبت عملیات و اثبات بی‌اثری مجاز است؛ POST نوشتنی، login، تراکنش و خزش خارج دامنه‌اند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,44-47",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,44-47"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,44-47"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_no_write_login_transactions",
    "label": "ممنوعیت POST نوشتنی، login و تراکنش",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "rationale",
    "norm_label": "ممنوعیت post نوشتنی، login و تراکنش",
    "rationale": "مجوز POST خواندنی عام نیست و برای endpoint و عملیات مشخص باید احراز read-only بودن، مجوز، سهمیه و امنیت برقرار باشد.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,207",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,207"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "7,207"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
    "label": "ممنوعیت مطلق توسعه، نصب، استفاده و اجرای خزشگر — absolute crawler ban",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "rationale",
    "norm_label": "ممنوعیت مطلق توسعه، نصب، استفاده و اجرای خزشگر — absolute crawler ban",
    "rationale": "دریافت مستقیم منابع مشخص و redirect کنترل‌شده مجازند؛ خزش و دنبال‌کردن خودکار پیوندها مجاز نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,14,30,34,38,40-41",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5,14,30,34,38,40-41"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,14,30,34,38,40-41"
  },
  {
    "id": "docs_shared_readonly_post_sd_d02",
    "label": "POST خواندنی با مجوز دقیق SD-D02",
    "_origin": "semantic",
    "community": 6,
    "community_name": "Community 6",
    "file_type": "rationale",
    "norm_label": "post خواندنی با مجوز دقیق sd-d02",
    "rationale": "GET پیش‌فرض است؛ POST خواندنی در جعبه‌ابزار، ارزیاب و MCP فقط با مجوز endpoint، مقصد، روش، عملیات و ورودی دقیق، اثبات read-only و سهمیه ثبت‌شده مجاز است.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "44-47",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7,79,190,207",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "44-47"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "44-47"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_bank_adapter",
    "label": "Adapter برای استثناها و تفسیر اختصاصی بانک",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "adapter برای استثناها و تفسیر اختصاصی بانک",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_bank_profile",
    "label": "Profile بانک: هویت، منابع مجاز، routes، تنظیمات و selectors",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "profile بانک: هویت، منابع مجاز، routes، تنظیمات و selectors",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_banking_shared_layer",
    "label": "لایهٔ مشترک بانکداری: قرارداد ابزارها و مدل/منطق مشترک",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "لایه مشترک بانکداری: قرارداد ابزارها و مدل/منطق مشترک",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture",
    "label": "معماری runtime چهارلایه و جایگاه قرارداد ۱۵ ابزار — four-layer runtime architecture",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "معماری runtime چهارلایه و جایگاه قرارداد ۱۵ ابزار — four-layer runtime architecture",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_independent_installation_and_lock",
    "label": "محیط مستقل، نصب Wheel و حفظ lock — independent installation and lock",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "محیط مستقل، نصب wheel و حفظ lock — independent installation and lock",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "28,35-36",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "28,35-36"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "28,35-36"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_public_core",
    "label": "هستهٔ عمومی: HTTP، TLS، cache، provenance، registry، parser و runtime MCP",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "هسته عمومی: http، tls، cache، provenance، registry، parser و runtime mcp",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_repeatable_build_and_smoke",
    "label": "ساخت تکرارپذیر و پذیرش Wheel نصب‌شده در پلتفرم واقعی — repeatable build and installed-Wheel tests",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "ساخت تکرارپذیر و پذیرش wheel نصب‌شده در پلتفرم واقعی — repeatable build and installed-wheel tests",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "28,34-37",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "28,34-37"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "28,34-37"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
    "label": "نسخه و SHA-256 Wheel و منع vendoring هسته — Wheel version/hash and no vendoring",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "نسخه و sha-256 wheel و منع vendoring هسته — wheel version/hash and no vendoring",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "37",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "37"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "37"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_adapter_responsibilities",
    "label": "نگه‌داشتن استثناها و نگاشت اختصاصی بانک در Adapter — bank Adapter responsibilities",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "نگه‌داشتن استثناها و نگاشت اختصاصی بانک در adapter — bank adapter responsibilities",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24,122",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24,122"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24,122"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_bank_profile_responsibilities",
    "label": "متمرکزکردن هویت، origin، prefix، State و route در Profile — bank Profile responsibilities",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "متمرکزکردن هویت، origin، prefix، state و route در profile — bank profile responsibilities",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "118",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "118"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "118"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_bank_shared_layer_responsibilities",
    "label": "لایهٔ مشترک بانکداری به‌عنوان مرز معماری مستقل — shared banking layer boundary",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "لایه مشترک بانکداری به‌عنوان مرز معماری مستقل — shared banking layer boundary",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_core_public_responsibilities",
    "label": "مسئولیت‌های Core عمومی و مستقل از حوزه — public Core responsibilities",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "مسيولیت‌های core عمومی و مستقل از حوزه — public core responsibilities",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "label": "معماری چهارلایهٔ Core، بانکداری مشترک، Profile و Adapter — four-layer architecture",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "معماری چهارلایه core، بانکداری مشترک، profile و adapter — four-layer architecture",
    "rationale": "هسته عمومی، لایه مشترک بانکداری، Profile بانک و Adapter اختصاصی؛ منطق مشترک و منطق بانک‌ویژه در Adapter تکرار نشوند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "19-22",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "32",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "24"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
    "label": "تفکیک Transport، ثبت ابزار، قابلیت، parser و HTTP client — tool contract and transport separation",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "تفکیک transport، ثبت ابزار، قابلیت، parser و http client — tool contract and transport separation",
    "rationale": "Transport، ثبت ابزار، منطق قابلیت، کاتالوگ، Gateway، parser/schema و HTTP Client بر اساس مسئولیت جدا شوند؛ قرارداد عمومی و قرارداد بانکداری لایه‌های متفاوت‌اند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "114-138",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "121,125-128"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "121,125-128"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
    "label": "Wheel، RECORD و provenance نصب",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "wheel، record و provenance نصب",
    "rationale": "Wheel مرجع با SHA-256، version، metadata، RECORD و مسیر import تطبیق یابد؛ هارنس clean pip و همان artifact دقیق را استفاده کند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "255-258",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "255-258"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "255-258"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
    "label": "هویت Wheel و استقلال Runtime",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "هویت wheel و استقلال runtime",
    "rationale": "نسخه، metadata نصب‌شده، SHA-256، RECORD و مسیر import تطبیق یابند؛ اجرا از source/editable معادل Wheel مستقل نیست و پروژه تولیدشده باید جداسازی داده و Restart را بگذراند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "115,134-142",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "115,134-142"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "115,134-142"
  },
  {
    "id": "playbook_mission_branch_commit_controls",
    "label": "کنترل شاخه و مبنای commit مأموریت",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "concept",
    "norm_label": "کنترل شاخه و مبنای commit ماموریت",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "209",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "209"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "209"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "label": "تغییر Core به‌عنوان مأموریت مستقل با مجوز مالک",
    "_origin": "semantic",
    "community": 7,
    "community_name": "Community 7",
    "file_type": "rationale",
    "norm_label": "تغییر core به‌عنوان ماموریت مستقل با مجوز مالک",
    "rationale": "کمبود واقعی Core با شاهد ثبت شود و با کپی پنهانی جبران نشود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "39",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "38",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "39"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "39"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_historical_crawler_precedence",
    "label": "تقدم منع جاری خزشگر بر توصیهٔ تاریخی — current crawler ban precedence",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "تقدم منع جاری خزشگر بر توصیه تاریخی — current crawler ban precedence",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "5",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "5"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_public_get_tls_scope",
    "label": "۱۵ ابزار عمومی با HTTPS GET ناشناس و TLS معتبر — public GET/TLS scope",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "۱۵ ابزار عمومی با https get ناشناس و tls معتبر — public get/tls scope",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "7"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "7"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_authoritative_sources",
    "label": "مرجعیت اسناد، کد و گراف",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "مرجعیت اسناد، کد و گراف",
    "rationale": "گراف نمایه‌ای برای یافتن بخش است و جایگزین سند، کد یا قرارداد واقعی نیست؛ اسناد مشترک فقط با تطبیق خط‌به‌خط متولی دانش به‌روز می‌شوند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5-7,21-22",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "5-7,21-22"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5-7,21-22"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
    "label": "هویت مستقل و پایدار دسته و عضویت چندگانه (C01) — category identity and multimembership",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "هویت مستقل و پایدار دسته و عضویت چندگانه (c01) — category identity and multimembership",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict",
    "label": "طبقه‌بندی با provenance و وضعیت unknown/conflict (C02) — classification provenance and conflicts",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "طبقه‌بندی با provenance و وضعیت unknown/conflict (c02) — classification provenance and conflicts",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
    "label": "رابطهٔ نوع‌دار، منشأ شاهد و چرخهٔ عمر رجیستری (C03) — typed relations and registry lifecycle",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "رابطه نوع‌دار، منشا شاهد و چرخه عمر رجیستری (c03) — typed relations and registry lifecycle",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "72"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "label": "کشف مستقیم منبع رسمی مشخص و مرتبط — direct official-source discovery",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "کشف مستقیم منبع رسمی مشخص و مرتبط — direct official-source discovery",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "5",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "38,41"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "38,41"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_performance_measurement",
    "label": "اندازه‌گیری زمان و عملکرد",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "اندازه‌گیری زمان و عملکرد",
    "rationale": "زمان wall، فعال، انتظار، رفع خطا و زمان تست جدا ثبت شوند؛ اهداف سرعت تا benchmark هم‌شرایط اثبات نشده‌اند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "263-282",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "263-282"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "263-282"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
    "label": "رجیستری پایدار و اعتبار شناسه پس از Restart — persistent registry and restart",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "رجیستری پایدار و اعتبار شناسه پس از restart — persistent registry and restart",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "34,129",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "34,129"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "34,129"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
    "label": "تفکیک ابزار فهرست از جزئیات و بازیابی مستقل مسیر — public tool registry and semantics",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "تفکیک ابزار فهرست از جزيیات و بازیابی مستقل مسیر — public tool registry and semantics",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "85,93,129",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "85,93,129"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "85,93,129"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_service_category_identity_and_relations",
    "label": "تفکیک صفحهٔ دسته از محصول مستقل و حفظ رابطهٔ والد/فرزند — category identity and product relation",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "تفکیک صفحه دسته از محصول مستقل و حفظ رابطه والد/فرزند — category identity and product relation",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "30",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "30"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "30"
  },
  {
    "id": "playbook_delivery_estimate_needs_comparable_measurement",
    "label": "زمان و نرخ تحویل نیازمند اندازه‌گیری هم‌شرایط است",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "concept",
    "norm_label": "زمان و نرخ تحویل نیازمند اندازه‌گیری هم‌شرایط است",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "290",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "290"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "290"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler",
    "label": "قید الزام‌آور مالک: crawler ممنوع؛ کشف مستقیم منابع مشخص — mandatory owner no-crawler rule",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "rationale",
    "norm_label": "قید الزام‌اور مالک: crawler ممنوع؛ کشف مستقیم منابع مشخص — mandatory owner no-crawler rule",
    "rationale": "کشف خودکار یا بازگشتی پیوندها و گردآوری انبوه ممنوع است؛ این قید بر توصیهٔ تاریخی متعارض مقدم است.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "5",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "5"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
    "label": "چرخهٔ نیاز تا منبع، استخراج، ثبت ابزار و تطبیق پاسخ — incremental capability workflow",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "rationale",
    "norm_label": "چرخه نیاز تا منبع، استخراج، ثبت ابزار و تطبیق پاسخ — incremental capability workflow",
    "rationale": "هر بار یک قابلیت واقعی ساخته و بررسی شود؛ نیاز، منبع، درخواست/پاسخ، استخراج و ثبت MCP در یک گردش قابل تطبیق به هم متصل‌اند.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "9-18",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "12"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "12"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_knowledge_maintenance",
    "label": "قاعده نگهداری سند دانش",
    "_origin": "semantic",
    "community": 8,
    "community_name": "Community 8",
    "file_type": "rationale",
    "norm_label": "قاعده نگهداری سند دانش",
    "rationale": "فقط آموخته قابل استفاده ثبت شود؛ موارد هم‌معنا ادغام و شرح آزمایش و شواهد به اسناد دیگر منتقل شوند. پیشنهاد اثبات‌نشده آموخته قطعی نیست.",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "283-285",
        "claim_status": null
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "283-285"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "283-285"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_budget_atomicity",
    "label": "رزرو و تسویهٔ اتمیک بودجهٔ مشترک",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "رزرو و تسویه اتمیک بودجه مشترک",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "193-195",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "193-195"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "193-195"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_dom_link_context",
    "label": "بافت محدود و منبع‌دار پیوند از DOM",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "بافت محدود و منبع‌دار پیوند از dom",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "195",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "195"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "195"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
    "label": "چرخهٔ منبع رسمی تا assertion محتوایی MCP",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "چرخه منبع رسمی تا assertion محتوایی mcp",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "76",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "76"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "76"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking",
    "label": "جست‌وجوی فارسی، رتبه‌بندی، snippet و محدودهٔ بانک (C06) — Persian search scope and ranking",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "جست‌وجوی فارسی، رتبه‌بندی، snippet و محدوده بانک (c06) — persian search scope and ranking",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "108,172",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "108,172"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "108,172"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback",
    "label": "ریشهٔ محتوا، selector، fallback و warning (C07) — content root and selector fallback",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "ریشه محتوا، selector، fallback و warning (c07) — content root and selector fallback",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "103,172",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "103,172"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "103,172"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_financial_conflicts_and_missing_values",
    "label": "تفکیک تعارض، مقدار مفقود، شکست استخراج، صفر و null — financial conflicts and missing values",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "تفکیک تعارض، مقدار مفقود، شکست استخراج، صفر و null — financial conflicts and missing values",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "87,89-90",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "87,89-90"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "87,89-90"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_financial_field_semantics",
    "label": "معنای فیلدهای مالی: مبلغ، واحد، نرخ، مدت و قید — financial field semantics",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "معنای فیلدهای مالی: مبلغ، واحد، نرخ، مدت و قید — financial field semantics",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "83,88",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "83,88"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "83,88"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "label": "استخراج محتوای عمومی: عنوان، متن، فهرست، جدول و لینک معتبر — generic public content extraction",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "استخراج محتوای عمومی: عنوان، متن، فهرست، جدول و لینک معتبر — generic public content extraction",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "80",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "80"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "80"
  },
  {
    "id": "docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
    "label": "حفظ محتوای صفحهٔ index و پیوندهای فرزند — index content and child links",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "concept",
    "norm_label": "حفظ محتوای صفحه index و پیوندهای فرزند — index content and child links",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "81",
        "claim_status": "EXTRACTED"
      },
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "81"
      }
    ],
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "81"
  },
  {
    "id": "docs_bank_public_mcp_development_playbook_no_http_200_assumption",
    "label": "HTTP 200 به‌تنهایی اعتبار محتوا را ثابت نمی‌کند",
    "_origin": "semantic",
    "community": 9,
    "community_name": "Community 9",
    "file_type": "rationale",
    "norm_label": "http 200 به‌تنهایی اعتبار محتوا را ثابت نمی‌کند",
    "rationale": "صفحهٔ خطا با HTTP 200 باید رد شود.",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "76,81",
        "claim_status": null
      },
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "76,81"
      }
    ],
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "76,81"
  }
]
```

## Directed Relations

```json
[
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_frozen_wrong_criterion",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity",
    "relation": "addressed_by",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "293",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_frozen_wrong_criterion --addressed_by--> docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "293",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_p03_general_lesson",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence",
    "relation": "applies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "303",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_p03_general_lesson --applies--> docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "303",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_p03_general_lesson",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose",
    "relation": "applies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "303",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_p03_general_lesson --applies--> docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "303",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_p03_general_lesson",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity",
    "relation": "applies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "303",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_p03_general_lesson --applies--> docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "303",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness",
    "target": "docs_bank_public_mcp_development_playbook_quality_effectiveness_alternative",
    "relation": "can_use",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "175",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness --can_use--> docs_bank_public_mcp_development_playbook_quality_effectiveness_alternative",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness",
    "target": "docs_bank_public_mcp_development_playbook_quality_mutation_fault_contract",
    "relation": "can_use",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "175",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness --can_use--> docs_bank_public_mcp_development_playbook_quality_mutation_fault_contract",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_effectiveness_alternative",
    "target": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "relation": "change_requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "175",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_effectiveness_alternative --change_requires--> docs_bank_public_mcp_development_playbook_quality_q07_change_control",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_holistic_correction",
    "target": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "relation": "change_requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "314",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_holistic_correction --change_requires--> docs_bank_public_mcp_development_playbook_quality_q07_change_control"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "314",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_conditional_parallel",
    "target": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "relation": "change_requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "220",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_conditional_parallel --change_requires--> docs_bank_public_mcp_development_playbook_quality_q07_change_control",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_knowledge_gate",
    "target": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "relation": "checks",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "72-74",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_gate --checks--> docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "72-74",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_20q_plan_and_rubric",
    "target": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "213-220,222-232,249-250,256-258",
      "proposition": "docs_bank_public_mcp_development_playbook_20q_plan_and_rubric --conceptually_related_to--> docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "213-220,222-232,249-250,256-258",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_branches",
    "target": "docs_shahab_mcp_engineering_lessons_table_workbook_structure",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "122",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_branches --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_table_workbook_structure",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "122",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_categories",
    "target": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "208",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_categories --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_list_pages",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "208",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "target": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "120",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_digital_systems --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "120",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_documents",
    "target": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "208",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_documents --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_read_document",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "208",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "target": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "208",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_list_pages --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_read_page",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "208",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_news",
    "target": "docs_shahab_mcp_engineering_lessons_news_sort_before_limit",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "123",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_news --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_news_sort_before_limit",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "123",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "target": "docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_document --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "target": "docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "114",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_page --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "114",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_rss",
    "target": "docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "124",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_rss --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "124",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_search",
    "target": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "208",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_search --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_service_details",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "208",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_search",
    "target": "docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "117",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_search --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "117",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_services",
    "target": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "208",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_services --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_service_details",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "208",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "target": "docs_bank_public_mcp_development_playbook_tool_categories",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "208",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_sitemap --conceptually_related_to--> docs_bank_public_mcp_development_playbook_tool_categories",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "208",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict",
    "target": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "72",
      "proposition": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict",
    "target": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "72",
      "proposition": "docs_shahab_mcp_engineering_lessons_c02_classification_provenance_unknown_conflict --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "target": "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "50-60",
      "proposition": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "50-60",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_authoritative_sources",
    "target": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5-7,9-18",
      "proposition": "docs_shahab_mcp_engineering_lessons_authoritative_sources --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
      "prior_adjudication_status": "SOURCE_SUPPORTED_DIRECT_RELATION_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5-7,9-18",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
    "target": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "72,129",
      "proposition": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
      "prior_adjudication_status": "SOURCE_SUPPORTED_DIRECT_RELATION_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72,129",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_cache_freshness_per_item",
    "target": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "165-167",
      "proposition": "docs_shahab_mcp_engineering_lessons_cache_freshness_per_item --conceptually_related_to--> docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
      "prior_adjudication_status": "SOURCE_SUPPORTED_DIRECT_RELATION_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "165-167",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_bank_profile",
    "target": "docs_bank_public_mcp_development_playbook_bank_adapter",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32",
      "proposition": "docs_bank_public_mcp_development_playbook_bank_profile --conceptually_related_to--> docs_bank_public_mcp_development_playbook_bank_adapter",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_banking_shared_layer",
    "target": "docs_bank_public_mcp_development_playbook_bank_profile",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32",
      "proposition": "docs_bank_public_mcp_development_playbook_banking_shared_layer --conceptually_related_to--> docs_bank_public_mcp_development_playbook_bank_profile",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_budget_atomicity",
    "target": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "193-195",
      "proposition": "docs_bank_public_mcp_development_playbook_budget_atomicity --conceptually_related_to--> docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "193-195",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_dom_link_context",
    "target": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "195",
      "proposition": "docs_bank_public_mcp_development_playbook_dom_link_context --conceptually_related_to--> docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "195",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow",
    "target": "docs_bank_public_mcp_development_playbook_no_http_200_assumption",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "76",
      "proposition": "docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow --conceptually_related_to--> docs_bank_public_mcp_development_playbook_no_http_200_assumption",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "76",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "target": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "127-130",
      "proposition": "docs_bank_public_mcp_development_playbook_fifteen_public_tools --conceptually_related_to--> docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "127-130",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "183-191",
      "proposition": "docs_bank_public_mcp_development_playbook_gate_evidence_levels --conceptually_related_to--> docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "183-191",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "target": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "270-274",
      "proposition": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit --conceptually_related_to--> docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "270-274",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "target": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "270-272",
      "proposition": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit --conceptually_related_to--> docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "270-272",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_knowledge_gate",
    "target": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "70-74",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_gate --conceptually_related_to--> docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "70-74",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_mission_time_budget",
    "target": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "45-68",
      "proposition": "docs_bank_public_mcp_development_playbook_mission_time_budget --conceptually_related_to--> docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "45-68",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_public_core",
    "target": "docs_bank_public_mcp_development_playbook_banking_shared_layer",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32",
      "proposition": "docs_bank_public_mcp_development_playbook_public_core --conceptually_related_to--> docs_bank_public_mcp_development_playbook_banking_shared_layer",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_versioned_dependency",
    "target": "docs_bank_public_mcp_development_playbook_separate_bank_state",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "34-44",
      "proposition": "docs_bank_public_mcp_development_playbook_versioned_dependency --conceptually_related_to--> docs_bank_public_mcp_development_playbook_separate_bank_state",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "34-44",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_wheel_provenance",
    "target": "docs_bank_public_mcp_development_playbook_versioned_dependency",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "23-44",
      "proposition": "docs_bank_public_mcp_development_playbook_wheel_provenance --conceptually_related_to--> docs_bank_public_mcp_development_playbook_versioned_dependency",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "23-44",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "5-7",
      "proposition": "docs_shahab_mcp_engineering_lessons_direct_source_discovery --conceptually_related_to--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5-7",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_fixture_isolation_and_clean_checkout",
    "target": "docs_shahab_mcp_engineering_lessons_tool_result_vs_content_result",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "199-207",
      "proposition": "docs_shahab_mcp_engineering_lessons_fixture_isolation_and_clean_checkout --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_tool_result_vs_content_result",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "199-207",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "target": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "251-254",
      "proposition": "docs_shahab_mcp_engineering_lessons_freeze_integrity --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "251-254",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "target": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "259-265",
      "proposition": "docs_shahab_mcp_engineering_lessons_gate_distinctions --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "259-265",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction",
    "target": "docs_shahab_mcp_engineering_lessons_file_and_pdf_extraction",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "78-109",
      "proposition": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_file_and_pdf_extraction",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "78-109",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_grouped_reads_cache_freshness",
    "target": "docs_shahab_mcp_engineering_lessons_retrieval_quality",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "161-175,178-194",
      "proposition": "docs_shahab_mcp_engineering_lessons_grouped_reads_cache_freshness --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_retrieval_quality",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "161-175,178-194",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
    "target": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "174-175,178-212,223-242",
      "proposition": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "174-175,178-212,223-242",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "target": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "259-262",
      "proposition": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "259-262",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
    "target": "docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "114-142",
      "proposition": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "114-142",
    "weight": 1.0
  },
  {
    "source": "docs_shared_readonly_post_sd_d02",
    "target": "docs_bank_public_mcp_development_playbook_no_write_login_transactions",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "7",
      "proposition": "docs_shared_readonly_post_sd_d02 --conceptually_related_to--> docs_bank_public_mcp_development_playbook_no_write_login_transactions",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "7",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "target": "docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture",
    "relation": "constrains",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "38",
      "proposition": "docs_bank_public_mcp_development_playbook_core_change_authorization --constrains--> docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "38",
    "weight": 1.0
  },
  {
    "source": "playbook_20q_plan_requires_owner_alignment",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "relation": "constrains",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "264",
      "proposition": "playbook_20q_plan_requires_owner_alignment --constrains--> docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "264",
    "weight": 1.0
  },
  {
    "source": "playbook_acceptance_run_identity_deadline",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "relation": "constrains",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "199",
      "proposition": "playbook_acceptance_run_identity_deadline --constrains--> docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "199",
    "weight": 1.0
  },
  {
    "source": "playbook_mission_branch_commit_controls",
    "target": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "relation": "constrains",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "209",
      "proposition": "playbook_mission_branch_commit_controls --constrains--> docs_bank_public_mcp_development_playbook_core_change_authorization",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "209",
    "weight": 1.0
  },
  {
    "source": "playbook_safety_and_merge_approval_boundary",
    "target": "docs_bank_public_mcp_development_playbook_no_write_login_transactions",
    "relation": "constrains",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "221",
      "proposition": "playbook_safety_and_merge_approval_boundary --constrains--> docs_bank_public_mcp_development_playbook_no_write_login_transactions",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "221",
    "weight": 1.0
  },
  {
    "source": "playbook_security_positive_negative_post_scope",
    "target": "docs_bank_public_mcp_development_playbook_no_write_login_transactions",
    "relation": "constrains",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "205",
      "proposition": "playbook_security_positive_negative_post_scope --constrains--> docs_bank_public_mcp_development_playbook_no_write_login_transactions",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "205",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
    "target": "docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
    "relation": "corroborates",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "23-31,183-191",
      "proposition": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance --corroborates--> docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "23-31,183-191",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q01_roles",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "138",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q01_roles",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "138",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "140",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "140",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "142",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "142",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "144",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "144",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "146",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "146",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "148",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "150",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q07_change_control",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "150",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "152",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "152",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "154",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "154",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "300",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "300",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "235",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --defines--> docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "235",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_execution_lanes",
    "relation": "defines",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "243",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose --defines--> docs_bank_public_mcp_development_playbook_quality_test_execution_lanes"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "243",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_digital_system_vs_link",
    "target": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "84,100,148",
      "proposition": "docs_shahab_mcp_engineering_lessons_digital_system_vs_link --distinguishes--> docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "84,100,148",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "target": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "261,266",
      "proposition": "docs_shahab_mcp_engineering_lessons_gate_distinctions --distinguishes--> docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "261,266",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "target": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "259-262",
      "proposition": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates --distinguishes--> docs_shahab_mcp_engineering_lessons_gate_distinctions",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "259-262",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy",
    "target": "docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "62-69",
      "proposition": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy --distinguishes--> docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "62-69",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_budget_capacity",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "304",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory --distinguishes--> docs_bank_public_mcp_development_playbook_quality_r17_budget_capacity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "304",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
    "target": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "relation": "does_not_replace",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "212,223-232",
      "proposition": "docs_bank_public_mcp_development_playbook_gate_evidence_levels --does_not_replace--> docs_shahab_mcp_engineering_lessons_freeze_integrity",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "212,223-232",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary",
    "target": "docs_bank_public_mcp_development_playbook_quality_contract_v2_effectiveness",
    "relation": "enforces_structure_of",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "177",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary --enforces_structure_of--> docs_bank_public_mcp_development_playbook_quality_contract_v2_effectiveness",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "177",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_v4_gate",
    "relation": "enforces_structure_of",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "318",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary --enforces_structure_of--> docs_bank_public_mcp_development_playbook_quality_r17_v4_gate"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "318",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening",
    "target": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "relation": "exception_requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "142",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening --exception_requires--> docs_bank_public_mcp_development_playbook_quality_q07_change_control",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "142",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "target": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "relation": "exception_requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "154",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits --exception_requires--> docs_bank_public_mcp_development_playbook_quality_q07_change_control",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "154",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement",
    "relation": "governs",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "239",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels --governs--> docs_bank_public_mcp_development_playbook_quality_test_valid_replacement"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "239",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence",
    "relation": "governs",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "237",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q07_change_control --governs--> docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "237",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement",
    "relation": "governs",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "239",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q07_change_control --governs--> docs_bank_public_mcp_development_playbook_quality_test_valid_replacement"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "239",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_execution_lanes",
    "relation": "governs",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "243",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits --governs--> docs_bank_public_mcp_development_playbook_quality_test_execution_lanes"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "243",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_cookie_example",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_valid_direction",
    "relation": "illustrates",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "316",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_cookie_example --illustrates--> docs_bank_public_mcp_development_playbook_quality_r17_valid_direction"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "316",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_dev12_evidence",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_cookie_example",
    "relation": "illustrates",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "289",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_dev12_evidence --illustrates--> docs_bank_public_mcp_development_playbook_quality_r17_cookie_example"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "289",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
    "target": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "50-60,247-250",
      "proposition": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance --implements--> docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "50-60,247-250",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "19-21,114-138",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --implements--> docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "19-21,114-138",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction",
    "target": "docs_shahab_mcp_engineering_lessons_product_details_and_financial_fields",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "78-99",
      "proposition": "docs_shahab_mcp_engineering_lessons_general_and_specialized_extraction --implements--> docs_shahab_mcp_engineering_lessons_product_details_and_financial_fields",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "78-99",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_host_owned_budget",
    "target": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "110-113,247-250",
      "proposition": "docs_shahab_mcp_engineering_lessons_host_owned_budget --implements--> docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "110-113,247-250",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_knowledge_maintenance",
    "target": "docs_shahab_mcp_engineering_lessons_authoritative_sources",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5-7,283-285",
      "proposition": "docs_shahab_mcp_engineering_lessons_knowledge_maintenance --implements--> docs_shahab_mcp_engineering_lessons_authoritative_sources",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5-7,283-285",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_retrieval_quality",
    "target": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "174-175,178-212,223-232",
      "proposition": "docs_shahab_mcp_engineering_lessons_retrieval_quality --implements--> docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "174-175,178-212,223-232",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry",
    "target": "docs_shahab_mcp_engineering_lessons_versioned_contract",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "31-42",
      "proposition": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry --implements--> docs_shahab_mcp_engineering_lessons_versioned_contract",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "31-42",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy",
    "target": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "48-65",
      "proposition": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy --implements--> docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "48-65",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance",
    "target": "docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
    "relation": "implements",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "255-258",
      "proposition": "docs_shahab_mcp_engineering_lessons_wheel_record_install_provenance --implements--> docs_shahab_mcp_engineering_lessons_wheel_runtime_independence",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "255-258",
    "weight": 1.0
  },
  {
    "source": "playbook_source_index_not_api_contract",
    "target": "playbook_quick_reference_catalog_pages_row",
    "relation": "indexes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,85",
      "proposition": "playbook_source_index_not_api_contract --indexes--> playbook_quick_reference_catalog_pages_row",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,85",
    "weight": 1.0
  },
  {
    "source": "playbook_source_index_not_api_contract",
    "target": "playbook_quick_reference_connection_security_row",
    "relation": "indexes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,84",
      "proposition": "playbook_source_index_not_api_contract --indexes--> playbook_quick_reference_connection_security_row",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,84",
    "weight": 1.0
  },
  {
    "source": "playbook_source_index_not_api_contract",
    "target": "playbook_quick_reference_contract_install_restart_row",
    "relation": "indexes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,91",
      "proposition": "playbook_source_index_not_api_contract --indexes--> playbook_quick_reference_contract_install_restart_row",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,91",
    "weight": 1.0
  },
  {
    "source": "playbook_source_index_not_api_contract",
    "target": "playbook_quick_reference_digital_contact_branches_row",
    "relation": "indexes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,89",
      "proposition": "playbook_source_index_not_api_contract --indexes--> playbook_quick_reference_digital_contact_branches_row",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,89",
    "weight": 1.0
  },
  {
    "source": "playbook_source_index_not_api_contract",
    "target": "playbook_quick_reference_documents_row",
    "relation": "indexes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,87",
      "proposition": "playbook_source_index_not_api_contract --indexes--> playbook_quick_reference_documents_row",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,87",
    "weight": 1.0
  },
  {
    "source": "playbook_source_index_not_api_contract",
    "target": "playbook_quick_reference_news_rss_faq_row",
    "relation": "indexes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,90",
      "proposition": "playbook_source_index_not_api_contract --indexes--> playbook_quick_reference_news_rss_faq_row",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,90",
    "weight": 1.0
  },
  {
    "source": "playbook_source_index_not_api_contract",
    "target": "playbook_quick_reference_search_row",
    "relation": "indexes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,88",
      "proposition": "playbook_source_index_not_api_contract --indexes--> playbook_quick_reference_search_row",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,88",
    "weight": 1.0
  },
  {
    "source": "playbook_source_index_not_api_contract",
    "target": "playbook_quick_reference_services_row",
    "relation": "indexes",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80,86",
      "proposition": "playbook_source_index_not_api_contract --indexes--> playbook_quick_reference_services_row",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80,86",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_github_independent_merge",
    "target": "docs_bank_public_mcp_development_playbook_quality_github_trusted_status",
    "relation": "machine_gate_requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "181",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_github_independent_merge --machine_gate_requires--> docs_bank_public_mcp_development_playbook_quality_github_trusted_status",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "181",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_p03_engineering_cause",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement",
    "relation": "motivates",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "301",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_p03_engineering_cause --motivates--> docs_bank_public_mcp_development_playbook_quality_test_valid_replacement"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "301",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_p03_static_evidence",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_execution_lanes",
    "relation": "motivates",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "299",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_p03_static_evidence --motivates--> docs_bank_public_mcp_development_playbook_quality_test_execution_lanes"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "299",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "target": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "relation": "out_of_scope_requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "144",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability --out_of_scope_requires--> docs_bank_public_mcp_development_playbook_quality_q07_change_control",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "144",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q07_change_control",
    "target": "docs_bank_public_mcp_development_playbook_quality_safe_stop_not_pass",
    "relation": "preserves",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "150",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q07_change_control --preserves--> docs_bank_public_mcp_development_playbook_quality_safe_stop_not_pass",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "150",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_p03_boundary",
    "target": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
    "relation": "preserves",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "247",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_p03_boundary --preserves--> docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "247",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_accumulated_knowledge",
    "relation": "preserves",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "239",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement --preserves--> docs_bank_public_mcp_development_playbook_quality_test_accumulated_knowledge"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "239",
    "weight": 1.0
  },
  {
    "source": "playbook_tool_package_inventory_separation",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "preserves_distinct_inventory",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "103",
      "proposition": "playbook_tool_package_inventory_separation --preserves_distinct_inventory--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "103",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_general_lesson",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_lesson_boundary",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "295",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_general_lesson --qualified_by--> docs_bank_public_mcp_development_playbook_quality_r17_lesson_boundary"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "295",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_dom_link_context",
    "target": "docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "74-77",
      "proposition": "docs_bank_public_mcp_development_playbook_dom_link_context --qualifies--> docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "74-77",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "target": "playbook_source_index_not_api_contract",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "80",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index --qualifies--> playbook_source_index_not_api_contract",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "80",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_wheel_provenance",
    "target": "playbook_wheel_fixture_scope_limits",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "43",
      "proposition": "docs_bank_public_mcp_development_playbook_wheel_provenance --qualifies--> playbook_wheel_fixture_scope_limits",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "43",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
    "target": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "129",
      "proposition": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial --qualifies--> docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "129",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_gate_distinctions",
    "target": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "294",
      "proposition": "docs_shahab_mcp_engineering_lessons_gate_distinctions --qualifies--> docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "294",
    "weight": 1.0
  },
  {
    "source": "playbook_acceptance_uses_raw_tool_answers",
    "target": "docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "260",
      "proposition": "playbook_acceptance_uses_raw_tool_answers --qualifies--> docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "260",
    "weight": 1.0
  },
  {
    "source": "playbook_delivery_estimate_needs_comparable_measurement",
    "target": "docs_shahab_mcp_engineering_lessons_performance_measurement",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "290",
      "proposition": "playbook_delivery_estimate_needs_comparable_measurement --qualifies--> docs_shahab_mcp_engineering_lessons_performance_measurement",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "290",
    "weight": 1.0
  },
  {
    "source": "playbook_score_validator_checks_structure_not_truth",
    "target": "docs_bank_public_mcp_development_playbook_test_result_classes",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "266",
      "proposition": "playbook_score_validator_checks_structure_not_truth --qualifies--> docs_bank_public_mcp_development_playbook_test_result_classes",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "266",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "target": "docs_bank_public_mcp_development_playbook_public_core",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "39",
      "proposition": "docs_bank_public_mcp_development_playbook_core_change_authorization --rationale_for--> docs_bank_public_mcp_development_playbook_public_core",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "39",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "274-282",
      "proposition": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction --rationale_for--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "274-282",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler",
    "target": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "5",
      "proposition": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler --rationale_for--> docs_shahab_mcp_engineering_lessons_direct_source_discovery",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_no_damaging_history",
    "target": "docs_bank_public_mcp_development_playbook_authoritative_inputs",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "19",
      "proposition": "docs_bank_public_mcp_development_playbook_no_damaging_history --rationale_for--> docs_bank_public_mcp_development_playbook_authoritative_inputs",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "19",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_no_false_pass_partial",
    "target": "docs_bank_public_mcp_development_playbook_mission_time_budget",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "64-68",
      "proposition": "docs_bank_public_mcp_development_playbook_no_false_pass_partial --rationale_for--> docs_bank_public_mcp_development_playbook_mission_time_budget",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "64-68",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_not_measured_is_not_zero",
    "target": "docs_bank_public_mcp_development_playbook_productivity_validation",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "296",
      "proposition": "docs_bank_public_mcp_development_playbook_not_measured_is_not_zero --rationale_for--> docs_bank_public_mcp_development_playbook_productivity_validation",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "296",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_parent_documents_immutable",
    "target": "docs_bank_public_mcp_development_playbook_no_damaging_history",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "280-282",
      "proposition": "docs_bank_public_mcp_development_playbook_parent_documents_immutable --rationale_for--> docs_bank_public_mcp_development_playbook_no_damaging_history",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "280-282",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
    "target": "docs_bank_public_mcp_development_playbook_mission_owner_scope",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "7",
      "proposition": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven --rationale_for--> docs_bank_public_mcp_development_playbook_mission_owner_scope",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "7",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "target": "docs_shared_readonly_post_sd_d02",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5,44-47",
      "proposition": "docs_shahab_mcp_engineering_lessons_current_read_only_scope --rationale_for--> docs_shared_readonly_post_sd_d02",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,44-47",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry",
    "target": "docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
    "relation": "rationale_for",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "14,28-43",
      "proposition": "docs_shahab_mcp_engineering_lessons_service_discovery_and_registry --rationale_for--> docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "14,28-43",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_host_owned_budget",
    "target": "docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
    "relation": "records_dispatch_provenance",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "110-113,247-250",
      "proposition": "docs_shahab_mcp_engineering_lessons_host_owned_budget --records_dispatch_provenance--> docs_shahab_mcp_engineering_lessons_budget_dispatch_provenance",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "110-113,247-250",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "target": "docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
    "relation": "records_path_identity",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "34,38",
      "proposition": "docs_shahab_mcp_engineering_lessons_direct_source_discovery --records_path_identity--> docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "34,38",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "target": "docs_bank_public_mcp_development_playbook_test_result_classes",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "213-220,222-224",
      "proposition": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes --references--> docs_bank_public_mcp_development_playbook_test_result_classes",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "213-220,222-224",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture",
    "target": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32,99,106-107",
      "proposition": "docs_bank_public_mcp_development_playbook_four_layer_runtime_architecture --references--> docs_bank_public_mcp_development_playbook_tool_contract_table",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32,99,106-107",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_historical_crawler_precedence",
    "target": "docs_bank_public_mcp_development_playbook_public_get_tls_scope",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "5,7",
      "proposition": "docs_bank_public_mcp_development_playbook_historical_crawler_precedence --references--> docs_bank_public_mcp_development_playbook_public_get_tls_scope",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5,7",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_independent_installation_and_lock",
    "target": "docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "28,35,37",
      "proposition": "docs_bank_public_mcp_development_playbook_independent_installation_and_lock --references--> docs_bank_public_mcp_development_playbook_wheel_version_hash_and_no_vendoring",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "28,35,37",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "11,93",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index --references--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "11,93",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_knowledge_transfer_and_report",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "276,280-281",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_transfer_and_report --references--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "276,280-281",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate",
    "target": "docs_bank_public_mcp_development_playbook_six_stdio_user_journeys",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "204,206-208",
      "proposition": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate --references--> docs_bank_public_mcp_development_playbook_six_stdio_user_journeys",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "204,206-208",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler",
    "target": "docs_bank_public_mcp_development_playbook_historical_crawler_precedence",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "5",
      "proposition": "docs_bank_public_mcp_development_playbook_mandatory_owner_no_crawler --references--> docs_bank_public_mcp_development_playbook_historical_crawler_precedence",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "5",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
    "target": "docs_bank_public_mcp_development_playbook_time_budget_sequence",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "13,47-55,57,59-61,64,66,68",
      "proposition": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate --references--> docs_bank_public_mcp_development_playbook_time_budget_sequence",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "13,47-55,57,59-61,64,66,68",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_repeatable_build_and_smoke",
    "target": "docs_bank_public_mcp_development_playbook_independent_installation_and_lock",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "28,34-37",
      "proposition": "docs_bank_public_mcp_development_playbook_repeatable_build_and_smoke --references--> docs_bank_public_mcp_development_playbook_independent_installation_and_lock",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "28,34-37",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_scope_not_expand_to_other_bank",
    "target": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "13,15",
      "proposition": "docs_bank_public_mcp_development_playbook_scope_not_expand_to_other_bank --references--> docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "13,15",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "107,129",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_response_status_and_freshness_contract",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "107,129",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_branches",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "122",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_branches",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "122",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_categories",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "112",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_categories",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "112",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_contact",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "121",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_contact",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "121",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "120",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_digital_systems",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "120",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_documents",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "118",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_documents",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "118",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_faq",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "125",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_faq",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "125",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "113",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_list_pages",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "113",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_news",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "123",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_news",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "123",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_read_document",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "114",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_read_page",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "114",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_rss",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "124",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_rss",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "124",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_search",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "117",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_search",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "117",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "116",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_service_details",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "116",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_services",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "115",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_services",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "115",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contract_table",
    "target": "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "111",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contract_table --references--> docs_bank_public_mcp_development_playbook_tool_sitemap",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "111",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "target": "docs_shahab_mcp_engineering_lessons_pdf_text_quality_and_ocr",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_document --references--> docs_shahab_mcp_engineering_lessons_pdf_text_quality_and_ocr",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_20_question_acceptance",
    "target": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "178",
      "proposition": "docs_shahab_mcp_engineering_lessons_20_question_acceptance --references--> docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "178",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline",
    "target": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "178,212,226",
      "proposition": "docs_shahab_mcp_engineering_lessons_acceptance_live_vs_offline --references--> docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "178,212,226",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
    "target": "docs_shahab_mcp_engineering_lessons_service_category_identity_and_relations",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "30,72",
      "proposition": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership --references--> docs_shahab_mcp_engineering_lessons_service_category_identity_and_relations",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "30,72",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle",
    "target": "docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "72,129",
      "proposition": "docs_shahab_mcp_engineering_lessons_c03_typed_registry_lifecycle --references--> docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "72,129",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain",
    "target": "docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "99,172",
      "proposition": "docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain --references--> docs_shahab_mcp_engineering_lessons_document_mime_signature_and_size",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "99,172",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence",
    "target": "docs_shahab_mcp_engineering_lessons_digital_system_vs_link",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "96,100,172",
      "proposition": "docs_shahab_mcp_engineering_lessons_c05_digital_system_identity_evidence --references--> docs_shahab_mcp_engineering_lessons_digital_system_vs_link",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "96,100,172",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking",
    "target": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "108,172",
      "proposition": "docs_shahab_mcp_engineering_lessons_c06_persian_search_scope_ranking --references--> docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "108,172",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback",
    "target": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "103,172",
      "proposition": "docs_shahab_mcp_engineering_lessons_c07_content_root_selector_fallback --references--> docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "103,172",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
    "target": "docs_shahab_mcp_engineering_lessons_cache_freshness_per_item",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "165-167,172",
      "proposition": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss --references--> docs_shahab_mcp_engineering_lessons_cache_freshness_per_item",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "165-167,172",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
    "target": "docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "101,107,172",
      "proposition": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss --references--> docs_shahab_mcp_engineering_lessons_rss_xml_and_date_validation",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "101,107,172",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "target": "docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5",
      "proposition": "docs_shahab_mcp_engineering_lessons_current_read_only_scope --references--> docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "target": "docs_shahab_mcp_engineering_lessons_controlled_redirect",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5,35",
      "proposition": "docs_shahab_mcp_engineering_lessons_current_read_only_scope --references--> docs_shahab_mcp_engineering_lessons_controlled_redirect",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,35",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "target": "docs_shahab_mcp_engineering_lessons_no_recursive_link_traversal",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5",
      "proposition": "docs_shahab_mcp_engineering_lessons_current_read_only_scope --references--> docs_shahab_mcp_engineering_lessons_no_recursive_link_traversal",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "target": "docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "38,41",
      "proposition": "docs_shahab_mcp_engineering_lessons_direct_source_discovery --references--> docs_shahab_mcp_engineering_lessons_absolute_crawler_ban",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "38,41",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_document_service_family_relationships",
    "target": "docs_shahab_mcp_engineering_lessons_document_registry_independence",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "31,104",
      "proposition": "docs_shahab_mcp_engineering_lessons_document_service_family_relationships --references--> docs_shahab_mcp_engineering_lessons_document_registry_independence",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "31,104",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_failure_classification",
    "target": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "55-56,89-90,179",
      "proposition": "docs_shahab_mcp_engineering_lessons_failure_classification --references--> docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "55-56,89-90,179",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_financial_field_semantics",
    "target": "docs_shahab_mcp_engineering_lessons_financial_conflicts_and_missing_values",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "87-90",
      "proposition": "docs_shahab_mcp_engineering_lessons_financial_field_semantics --references--> docs_shahab_mcp_engineering_lessons_financial_conflicts_and_missing_values",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "87-90",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_shahab_mcp_engineering_lessons_adapter_responsibilities",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "24",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_shahab_mcp_engineering_lessons_adapter_responsibilities",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_shahab_mcp_engineering_lessons_bank_profile_responsibilities",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "24",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_shahab_mcp_engineering_lessons_bank_profile_responsibilities",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_shahab_mcp_engineering_lessons_bank_shared_layer_responsibilities",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "24",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_shahab_mcp_engineering_lessons_bank_shared_layer_responsibilities",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_shahab_mcp_engineering_lessons_core_public_responsibilities",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "24",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_shahab_mcp_engineering_lessons_core_public_responsibilities",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "24",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "target": "docs_shahab_mcp_engineering_lessons_financial_field_semantics",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "80,88",
      "proposition": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction --references--> docs_shahab_mcp_engineering_lessons_financial_field_semantics",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "80,88",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction",
    "target": "docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "80-81",
      "proposition": "docs_shahab_mcp_engineering_lessons_generic_public_content_extraction --references--> docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "80-81",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
    "target": "docs_shahab_mcp_engineering_lessons_current_read_only_scope",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5",
      "proposition": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary --references--> docs_shahab_mcp_engineering_lessons_current_read_only_scope",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_history_is_not_current_evidence",
    "target": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "5,25",
      "proposition": "docs_shahab_mcp_engineering_lessons_history_is_not_current_evidence --references--> docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "5,25",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
    "target": "docs_shahab_mcp_engineering_lessons_direct_source_discovery",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "12,41",
      "proposition": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow --references--> docs_shahab_mcp_engineering_lessons_direct_source_discovery",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "12,41",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_no_speculative_factory_or_overgeneralization",
    "target": "docs_shahab_mcp_engineering_lessons_reuse_installed_core",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "13-14,23,26",
      "proposition": "docs_shahab_mcp_engineering_lessons_no_speculative_factory_or_overgeneralization --references--> docs_shahab_mcp_engineering_lessons_reuse_installed_core",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "13-14,23,26",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
    "target": "docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "129",
      "proposition": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics --references--> docs_shahab_mcp_engineering_lessons_persistent_registry_and_restart",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "129",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_runtime_evidence_and_trace",
    "target": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "136,180,230",
      "proposition": "docs_shahab_mcp_engineering_lessons_runtime_evidence_and_trace --references--> docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "136,180,230",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_source_version_and_hash_preflight",
    "target": "docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "15,18",
      "proposition": "docs_shahab_mcp_engineering_lessons_source_version_and_hash_preflight --references--> docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "15,18",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_time_budget_and_checkpoint",
    "target": "docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "15,277",
      "proposition": "docs_shahab_mcp_engineering_lessons_time_budget_and_checkpoint --references--> docs_shahab_mcp_engineering_lessons_bounded_mission_and_checkpoint",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "15,277",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation",
    "target": "docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "121,127-129",
      "proposition": "docs_shahab_mcp_engineering_lessons_tool_contract_and_transport_separation --references--> docs_shahab_mcp_engineering_lessons_public_tool_registry_and_semantics",
      "prior_adjudication_status": "SOURCE_SUPPORTED_BASELINE_EDGE_DIRECTION_PRESERVED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "121,127-129",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "17-19",
      "proposition": "docs_bank_public_mcp_development_playbook_approved_source_identity --references--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "17-19",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_authoritative_inputs",
    "target": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "11-19",
      "proposition": "docs_bank_public_mcp_development_playbook_authoritative_inputs --references--> docs_bank_public_mcp_development_playbook_approved_source_identity",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "11-19",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_final_delivery_manifest",
    "target": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "278-284",
      "proposition": "docs_bank_public_mcp_development_playbook_final_delivery_manifest --references--> docs_bank_public_mcp_development_playbook_approved_source_identity",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "278-284",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction",
    "target": "docs_bank_public_mcp_development_playbook_installed_graphify_guide",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "272-274",
      "proposition": "docs_bank_public_mcp_development_playbook_graphify_full_source_extraction --references--> docs_bank_public_mcp_development_playbook_installed_graphify_guide",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "272-274",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_mission_time_budget",
    "target": "docs_bank_public_mcp_development_playbook_monotonic_utc_timing",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "56-68",
      "proposition": "docs_bank_public_mcp_development_playbook_mission_time_budget --references--> docs_bank_public_mcp_development_playbook_monotonic_utc_timing",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "56-68",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_productivity_validation",
    "target": "docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "288-296",
      "proposition": "docs_bank_public_mcp_development_playbook_productivity_validation --references--> docs_bank_public_mcp_development_playbook_sixty_minute_target_unproven",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "288-296",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_question_scoring",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "253-267",
      "proposition": "docs_bank_public_mcp_development_playbook_question_scoring --references--> docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "253-267",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_real_core_path_trace",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "40",
      "proposition": "docs_bank_public_mcp_development_playbook_real_core_path_trace --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "40",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_branches",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "122",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_branches --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "122",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_categories",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "112",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_categories --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "112",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contact",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "121",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contact --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "121",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_digital_systems",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "120",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_digital_systems --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "120",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_documents",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "118",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_documents --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "118",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_faq",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "125",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_faq --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "125",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_list_pages",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "113",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_list_pages --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "113",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_news",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "123",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_news --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "123",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_document --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_read_page",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "114",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_page --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "114",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_rss",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "124",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_rss --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "124",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_search",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "117",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_search --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "117",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "116",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_service_details --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "116",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_services",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "115",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_services --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "115",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_sitemap",
    "target": "docs_bank_public_mcp_development_playbook_fifteen_public_tools",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "111",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_sitemap --references--> docs_bank_public_mcp_development_playbook_fifteen_public_tools",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "111",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_bank_public_mcp_development_playbook_bank_adapter",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_bank_public_mcp_development_playbook_bank_adapter",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_bank_public_mcp_development_playbook_bank_profile",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_bank_public_mcp_development_playbook_bank_profile",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_bank_public_mcp_development_playbook_banking_shared_layer",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_bank_public_mcp_development_playbook_banking_shared_layer",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_four_layer_architecture",
    "target": "docs_bank_public_mcp_development_playbook_public_core",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "32",
      "proposition": "docs_shahab_mcp_engineering_lessons_four_layer_architecture --references--> docs_bank_public_mcp_development_playbook_public_core",
      "prior_adjudication_status": "SOURCE_SUPPORTED_EXACT_GRAPHIFY_DIRECTED_MATCH"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "32",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_lessons_governance_precedence",
    "target": "docs_bank_public_mcp_development_playbook_quality_governance",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "176",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_lessons_governance_precedence --references--> docs_bank_public_mcp_development_playbook_quality_governance",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "176",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_evidence_limits",
    "target": "docs_bank_public_mcp_development_playbook_quality_q01_roles",
    "relation": "references",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "222",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_evidence_limits --references--> docs_bank_public_mcp_development_playbook_quality_q01_roles",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "222",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_p03_lesson_boundary",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_p03_boundary",
    "relation": "reinforces",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "305",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_p03_lesson_boundary --reinforces--> docs_bank_public_mcp_development_playbook_quality_test_p03_boundary"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "305",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_contract_v2_effectiveness",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "177",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_contract_v2_effectiveness --requires--> docs_bank_public_mcp_development_playbook_quality_l3_effectiveness",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "177",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_github_independent_merge",
    "target": "docs_bank_public_mcp_development_playbook_quality_github_readback_no_bypass",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "181",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_github_independent_merge --requires--> docs_bank_public_mcp_development_playbook_quality_github_readback_no_bypass",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "181",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "160",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy --requires--> docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "160",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
    "target": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "148",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy --requires--> docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
    "target": "docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "148",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy --requires--> docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_l3_axes",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "312",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy --requires--> docs_bank_public_mcp_development_playbook_quality_r17_l3_axes"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "312",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_actual_implementation",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "167",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard --requires--> docs_bank_public_mcp_development_playbook_quality_l3_actual_implementation",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "167",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_assertions",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "168",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard --requires--> docs_bank_public_mcp_development_playbook_quality_l3_assertions",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "168",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "171",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard --requires--> docs_bank_public_mcp_development_playbook_quality_l3_effectiveness",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "171",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_limits_interactions",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "170",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard --requires--> docs_bank_public_mcp_development_playbook_quality_l3_limits_interactions",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "170",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_oracle",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "169",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard --requires--> docs_bank_public_mcp_development_playbook_quality_l3_oracle",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "169",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_review_evidence",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "173",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard --requires--> docs_bank_public_mcp_development_playbook_quality_l3_review_evidence",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "173",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_scope",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "166",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard --requires--> docs_bank_public_mcp_development_playbook_quality_l3_scope",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "166",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_six_independent_findings",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "162",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_audit_standard --requires--> docs_bank_public_mcp_development_playbook_quality_l3_six_independent_findings",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "162",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "310",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_effectiveness --requires--> docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "310",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_review_evidence",
    "target": "docs_bank_public_mcp_development_playbook_quality_l1_implementation",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "173",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_review_evidence --requires--> docs_bank_public_mcp_development_playbook_quality_l1_implementation",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "173",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_l3_review_evidence",
    "target": "docs_bank_public_mcp_development_playbook_quality_l2_required_tests",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "173",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_l3_review_evidence --requires--> docs_bank_public_mcp_development_playbook_quality_l2_required_tests",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "173",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary",
    "target": "docs_bank_public_mcp_development_playbook_quality_independent_pins",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "156",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary --requires--> docs_bank_public_mcp_development_playbook_quality_independent_pins",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "156",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_mutation_fault_contract",
    "target": "docs_bank_public_mcp_development_playbook_quality_mutation_detected_assertion",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "175",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_mutation_fault_contract --requires--> docs_bank_public_mcp_development_playbook_quality_mutation_detected_assertion",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_mutation_fault_contract",
    "target": "docs_bank_public_mcp_development_playbook_quality_mutation_isolation",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "175",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_mutation_fault_contract --requires--> docs_bank_public_mcp_development_playbook_quality_mutation_isolation",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "175",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
    "target": "docs_bank_public_mcp_development_playbook_quality_independent_pins",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "140",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria --requires--> docs_bank_public_mcp_development_playbook_quality_independent_pins",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "140",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
    "target": "docs_bank_public_mcp_development_playbook_quality_proportional_test_design",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "140",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria --requires--> docs_bank_public_mcp_development_playbook_quality_proportional_test_design",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "140",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
    "target": "docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "140",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria --requires--> docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "140",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "302",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria --requires--> docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "302",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_required_test_families",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "190",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability --requires--> docs_bank_public_mcp_development_playbook_quality_lessons_required_test_families",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "190",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "target": "docs_bank_public_mcp_development_playbook_quality_parser_assertion_complete",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "206",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability --requires--> docs_bank_public_mcp_development_playbook_quality_parser_assertion_complete",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "206",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "target": "docs_bank_public_mcp_development_playbook_quality_security_test_reuse",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "205",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability --requires--> docs_bank_public_mcp_development_playbook_quality_security_test_reuse",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "205",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "target": "docs_bank_public_mcp_development_playbook_quality_source_scope_and_fields",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "116",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability --requires--> docs_bank_public_mcp_development_playbook_quality_source_scope_and_fields",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "116",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_fixture_fidelity",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "308",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle --requires--> docs_bank_public_mcp_development_playbook_quality_r17_fixture_fidelity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "308",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "target": "docs_bank_public_mcp_development_playbook_quality_l1_implementation",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "148",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels --requires--> docs_bank_public_mcp_development_playbook_quality_l1_implementation",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "target": "docs_bank_public_mcp_development_playbook_quality_l2_required_tests",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "148",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels --requires--> docs_bank_public_mcp_development_playbook_quality_l2_required_tests",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "148",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels --requires--> docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_positive_witness",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "180",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels --requires--> docs_bank_public_mcp_development_playbook_quality_lessons_positive_witness",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "180",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance",
    "target": "docs_bank_public_mcp_development_playbook_quality_github_independent_merge",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "181",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance --requires--> docs_bank_public_mcp_development_playbook_quality_github_independent_merge",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "181",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance",
    "target": "docs_bank_public_mcp_development_playbook_quality_q01_roles",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "152",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance --requires--> docs_bank_public_mcp_development_playbook_quality_q01_roles",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "152",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "304",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits --requires--> docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "304",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "302",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance --requires--> docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "302",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_invalid_direction",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "306",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance --requires--> docs_bank_public_mcp_development_playbook_quality_r17_invalid_direction"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "306",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_valid_direction",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "306",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_bilateral_governance --requires--> docs_bank_public_mcp_development_playbook_quality_r17_valid_direction"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "306",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_general_lesson",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_holistic_correction",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "293",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_general_lesson --requires--> docs_bank_public_mcp_development_playbook_quality_r17_holistic_correction"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "293",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_general_lesson",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "293",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_general_lesson --requires--> docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "293",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_l3_axes",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "312",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_l3_axes --requires--> docs_bank_public_mcp_development_playbook_quality_r17_criterion_validity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "312",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_l3_axes",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "312",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_l3_axes --requires--> docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "312",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_v4_gate",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_l3_axes",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "318",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_v4_gate --requires--> docs_bank_public_mcp_development_playbook_quality_r17_l3_axes"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "318",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_v4_gate",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "318",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_v4_gate --requires--> docs_bank_public_mcp_development_playbook_quality_r17_restriction_inventory"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "318",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_valid_direction",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_equivalence",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "306",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_valid_direction --requires--> docs_bank_public_mcp_development_playbook_quality_r17_equivalence"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "306",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "237",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose --requires--> docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "237",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "241",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose --requires--> docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "241",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "239",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_evolution_purpose --requires--> docs_bank_public_mcp_development_playbook_quality_test_valid_replacement"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "239",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_cookie_policy",
    "target": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "220",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_cookie_policy --requires--> docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "target": "docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
    "relation": "requires_retrieval_audit",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "170-175,178-194",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index --requires_retrieval_audit--> docs_bank_public_mcp_development_playbook_graph_retrieval_audit",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "170-175,178-194",
    "weight": 1.0
  },
  {
    "source": "playbook_existing_project_repair_stages",
    "target": "docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
    "relation": "requires_stage_evidence",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "97",
      "proposition": "playbook_existing_project_repair_stages --requires_stage_evidence--> docs_bank_public_mcp_development_playbook_twenty_question_acceptance",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "97",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "237",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q05_independent_oracle --supports--> docs_bank_public_mcp_development_playbook_quality_test_behavior_coherence"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "237",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_dev12_evidence",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_frozen_wrong_criterion",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "291",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_dev12_evidence --supports--> docs_bank_public_mcp_development_playbook_quality_r17_frozen_wrong_criterion"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "291",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_execution_lanes",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "243",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_execution_lanes --supports--> docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "243",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_lightweight_traceability",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_accumulated_knowledge",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "245",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_lightweight_traceability --supports--> docs_bank_public_mcp_development_playbook_quality_test_accumulated_knowledge"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "245",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_lightweight_traceability",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "245",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_lightweight_traceability --supports--> docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "245",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_p03_static_evidence",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_p03_boundary",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "299",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_p03_static_evidence --supports--> docs_bank_public_mcp_development_playbook_quality_test_p03_boundary"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "299",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement",
    "target": "docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "241",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_test_valid_replacement --supports--> docs_bank_public_mcp_development_playbook_quality_test_sustainable_capacity"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "241",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_invalid_direction",
    "relation": "tests",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "310",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions --tests--> docs_bank_public_mcp_development_playbook_quality_r17_invalid_direction"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "310",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions",
    "target": "docs_bank_public_mcp_development_playbook_quality_r17_valid_direction",
    "relation": "tests",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "310",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_r17_mutation_both_directions --tests--> docs_bank_public_mcp_development_playbook_quality_r17_valid_direction"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "310",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_existing_workflow_and_history",
    "relation": "uses",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "156",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --uses--> docs_bank_public_mcp_development_playbook_quality_existing_workflow_and_history",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "156",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_governance",
    "target": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary",
    "relation": "uses",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "156",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_governance --uses--> docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary",
      "claim_status": "EXTRACTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "156",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_knowledge_gate",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "relation": "validates_with",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "72,93",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_gate --validates_with--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "72,93",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "target": "docs_bank_public_mcp_development_playbook_manifest_for_graph",
    "relation": "validates_with",
    "_origin": "semantic",
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "relation_evidence": {
      "claim_status": "EXTRACTED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "93",
      "proposition": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index --validates_with--> docs_bank_public_mcp_development_playbook_manifest_for_graph",
      "prior_adjudication_status": "SOURCE_SUPPORTED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "93",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_graph_identity_and_lifecycle",
    "target": "docs_shahab_mcp_engineering_lessons_link_local_context",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.75,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "70-77",
      "proposition": "docs_shahab_mcp_engineering_lessons_graph_identity_and_lifecycle --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_link_local_context",
      "prior_adjudication_status": "INFERRED_RELATION_RETAINED_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "70-77",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_performance_measurement",
    "target": "docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.75,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "9-18,263-282",
      "proposition": "docs_shahab_mcp_engineering_lessons_performance_measurement --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_incremental_capability_workflow",
      "prior_adjudication_status": "INFERRED_RELATION_RETAINED_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "9-18,263-282",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_observed_cause",
    "target": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "relation": "addressed_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "220",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_observed_cause --addressed_by--> docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_problem",
    "target": "docs_bank_public_mcp_development_playbook_quality_governance",
    "relation": "addressed_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "220",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_problem --addressed_by--> docs_bank_public_mcp_development_playbook_quality_governance",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_categories",
    "target": "docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "112",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_categories --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c01_category_identity_multimembership",
      "prior_adjudication_status": "INFERRED_RELATION_RETAINED_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "112",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_contact",
    "target": "docs_shahab_mcp_engineering_lessons_contact_evidence",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "121",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_contact --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_contact_evidence",
      "prior_adjudication_status": "INFERRED_RELATION_RETAINED_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "121",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_read_document",
    "target": "docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "119",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_read_document --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_c04_document_candidate_and_verified_chain",
      "prior_adjudication_status": "INFERRED_RELATION_RETAINED_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "119",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring",
    "target": "docs_shahab_mcp_engineering_lessons_historical_run_identity",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "195-198,234-242",
      "proposition": "docs_shahab_mcp_engineering_lessons_fixed_questions_and_scoring --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_historical_run_identity",
      "prior_adjudication_status": "INFERRED_RELATION_RETAINED_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "195-198,234-242",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary",
    "target": "docs_shahab_mcp_engineering_lessons_idempotency_uncertain_outcomes",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "143-160",
      "proposition": "docs_shahab_mcp_engineering_lessons_historical_auth_write_boundary --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_idempotency_uncertain_outcomes",
      "prior_adjudication_status": "INFERRED_RELATION_RETAINED_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "143-160",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy",
    "target": "docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "62-69",
      "proposition": "docs_shahab_mcp_engineering_lessons_transport_error_taxonomy --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_rea_vs_html_parser",
      "prior_adjudication_status": "INFERRED_RELATION_RETAINED_AFTER_TEXT_REVIEW"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "62-69",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_dom_link_context",
    "target": "docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
    "relation": "conceptually_related_to",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "74-77",
      "proposition": "docs_bank_public_mcp_development_playbook_dom_link_context --conceptually_related_to--> docs_shahab_mcp_engineering_lessons_index_page_content_and_child_links",
      "prior_adjudication_status": "INFERRED_RETAINED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "74-77",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial",
    "target": "docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "89,107",
      "proposition": "docs_shahab_mcp_engineering_lessons_error_vs_absence_vs_partial --distinguishes--> docs_shahab_mcp_engineering_lessons_c08_freshness_status_rss",
      "prior_adjudication_status": "INFERRED_RETAINED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "89,107",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "target": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "178,212,226",
      "proposition": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke --distinguishes--> docs_bank_public_mcp_development_playbook_live_test_and_security_gate",
      "prior_adjudication_status": "INFERRED_RETAINED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "178,212,226",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_gate_evidence_levels",
    "target": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "148",
      "proposition": "docs_bank_public_mcp_development_playbook_gate_evidence_levels --distinguishes--> docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "148",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "target": "docs_bank_public_mcp_development_playbook_quality_execution_budget_not_product_cap",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "154",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits --distinguishes--> docs_bank_public_mcp_development_playbook_quality_execution_budget_not_product_cap",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "154",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
    "target": "docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
    "relation": "distinguishes",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "220",
      "proposition": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels --distinguishes--> docs_bank_public_mcp_development_playbook_quality_q06_three_levels",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_mission_owner_scope",
    "target": "docs_bank_public_mcp_development_playbook_quality_governance",
    "relation": "governed_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "136",
      "proposition": "docs_bank_public_mcp_development_playbook_mission_owner_scope --governed_by--> docs_bank_public_mcp_development_playbook_quality_governance",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "136",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_problem",
    "target": "docs_shahab_mcp_engineering_lessons_pr20_observed_cause",
    "relation": "has_observed_cause",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "218",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_problem --has_observed_cause--> docs_shahab_mcp_engineering_lessons_pr20_observed_cause",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "218",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_problem",
    "target": "docs_shahab_mcp_engineering_lessons_pr20_conditional_parallel",
    "relation": "illustrated_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "220",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_problem --illustrated_by--> docs_shahab_mcp_engineering_lessons_pr20_conditional_parallel",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_problem",
    "target": "docs_shahab_mcp_engineering_lessons_pr20_cookie_policy",
    "relation": "illustrated_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "220",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_problem --illustrated_by--> docs_shahab_mcp_engineering_lessons_pr20_cookie_policy",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "220",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_approved_source_identity",
    "target": "docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
    "relation": "includes",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "17-19,93",
      "proposition": "docs_bank_public_mcp_development_playbook_approved_source_identity --includes--> docs_bank_public_mcp_development_playbook_knowledge_graph_is_retrieval_index",
      "prior_adjudication_status": "INFERRED_RETAINED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "17-19,93",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_core_change_authorization",
    "target": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "39",
      "proposition": "docs_bank_public_mcp_development_playbook_core_change_authorization --qualified_by--> docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "39",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate",
    "target": "docs_bank_public_mcp_development_playbook_quality_parser_assertion_complete",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "206",
      "proposition": "docs_bank_public_mcp_development_playbook_live_test_and_security_gate --qualified_by--> docs_bank_public_mcp_development_playbook_quality_parser_assertion_complete",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "206",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_six_stdio_user_journeys",
    "target": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "208",
      "proposition": "docs_bank_public_mcp_development_playbook_six_stdio_user_journeys --qualified_by--> docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "208",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_test_result_classes",
    "target": "docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "224",
      "proposition": "docs_bank_public_mcp_development_playbook_test_result_classes --qualified_by--> docs_bank_public_mcp_development_playbook_quality_q08_no_self_acceptance",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "224",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "target": "docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "142",
      "proposition": "docs_shahab_mcp_engineering_lessons_freeze_integrity --qualified_by--> docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "142",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_grouped_reads_cache_freshness",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_budget_scope",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "168",
      "proposition": "docs_shahab_mcp_engineering_lessons_grouped_reads_cache_freshness --qualified_by--> docs_bank_public_mcp_development_playbook_quality_lessons_budget_scope",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "168",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pdf_text_quality_and_ocr",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_ocr_scope",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "106",
      "proposition": "docs_shahab_mcp_engineering_lessons_pdf_text_quality_and_ocr --qualified_by--> docs_bank_public_mcp_development_playbook_quality_lessons_ocr_scope",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "106",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_pr20_problem",
    "target": "docs_shahab_mcp_engineering_lessons_pr20_evidence_limits",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "222",
      "proposition": "docs_shahab_mcp_engineering_lessons_pr20_problem --qualified_by--> docs_shahab_mcp_engineering_lessons_pr20_evidence_limits",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "222",
    "weight": 1.0
  },
  {
    "source": "playbook_safety_and_merge_approval_boundary",
    "target": "docs_bank_public_mcp_development_playbook_quality_github_independent_merge",
    "relation": "qualified_by",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "181",
      "proposition": "playbook_safety_and_merge_approval_boundary --qualified_by--> docs_bank_public_mcp_development_playbook_quality_github_independent_merge",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "181",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_freeze_integrity",
    "target": "docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "253-261",
      "proposition": "docs_shahab_mcp_engineering_lessons_freeze_integrity --qualifies--> docs_shahab_mcp_engineering_lessons_package_and_skill_gates",
      "prior_adjudication_status": "INFERRED_RETAINED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "253-261",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_metrics",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "270",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q03_no_test_weakening --qualifies--> docs_bank_public_mcp_development_playbook_quality_lessons_metrics",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "270",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability",
    "target": "docs_bank_public_mcp_development_playbook_quality_approved_optional_scope",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "224",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q04_behavior_traceability --qualifies--> docs_bank_public_mcp_development_playbook_quality_approved_optional_scope",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "224",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_budget_scope",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "168",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits --qualifies--> docs_bank_public_mcp_development_playbook_quality_lessons_budget_scope",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "168",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_ocr_scope",
    "relation": "qualifies",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "106",
      "proposition": "docs_bank_public_mcp_development_playbook_quality_q09_no_arbitrary_limits --qualifies--> docs_bank_public_mcp_development_playbook_quality_lessons_ocr_scope",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "106",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes",
    "target": "docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "219",
      "proposition": "docs_bank_public_mcp_development_playbook_acceptance_criteria_axes --requires--> docs_bank_public_mcp_development_playbook_quality_l3_adequacy",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "219",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_final_delivery_manifest",
    "target": "docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "156",
      "proposition": "docs_bank_public_mcp_development_playbook_final_delivery_manifest --requires--> docs_bank_public_mcp_development_playbook_quality_machine_gate_trust_boundary",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "156",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate",
    "target": "docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "13",
      "proposition": "docs_bank_public_mcp_development_playbook_mission_inputs_and_ambiguity_gate --requires--> docs_bank_public_mcp_development_playbook_quality_q02_frozen_criteria",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "13",
    "weight": 1.0
  },
  {
    "source": "docs_bank_public_mcp_development_playbook_tool_service_details",
    "target": "docs_bank_public_mcp_development_playbook_quality_source_scope_and_fields",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
      "source_location": "116",
      "proposition": "docs_bank_public_mcp_development_playbook_tool_service_details --requires--> docs_bank_public_mcp_development_playbook_quality_source_scope_and_fields",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "116",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_performance_measurement",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_metrics",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "270",
      "proposition": "docs_shahab_mcp_engineering_lessons_performance_measurement --requires--> docs_bank_public_mcp_development_playbook_quality_lessons_metrics",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "270",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke",
    "target": "docs_bank_public_mcp_development_playbook_quality_lessons_positive_witness",
    "relation": "requires",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "180",
      "proposition": "docs_shahab_mcp_engineering_lessons_tests_semantic_vs_smoke --requires--> docs_bank_public_mcp_development_playbook_quality_lessons_positive_witness",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "180",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
    "target": "docs_shahab_mcp_engineering_lessons_retrieval_quality",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "claim_status": "INFERRED",
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "52-56,170-175,178-194",
      "proposition": "docs_shahab_mcp_engineering_lessons_response_framing_size_schema --supports--> docs_shahab_mcp_engineering_lessons_retrieval_quality",
      "prior_adjudication_status": "INFERRED_RETAINED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "52-56,170-175,178-194",
    "weight": 1.0
  },
  {
    "source": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
    "target": "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
    "relation": "supports",
    "_origin": "semantic",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "relation_evidence": {
      "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
      "source_location": "52,180",
      "proposition": "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash --supports--> docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels",
      "claim_status": "INFERRED"
    },
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "52,180",
    "weight": 1.0
  }
]
```

## Hyperedges

```json
[
  {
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
    "confidence": "EXTRACTED",
    "confidence_score": 1.0,
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "111-125",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "111-125",
        "claim_status": "EXTRACTED"
      }
    ]
  },
  {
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
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
    "source_location": "11-19,23-31,76,183-191,278-284",
    "source_evidence": [
      {
        "source_file": "docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md",
        "source_location": "11-19,23-31,76,183-191,278-284",
        "claim_status": "INFERRED"
      }
    ]
  },
  {
    "id": "shahab_mcp_engineering_lessons_evidence_chain",
    "label": "زنجیره شواهد دریافت تا پذیرش",
    "nodes": [
      "docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash",
      "docs_shahab_mcp_engineering_lessons_response_framing_size_schema",
      "docs_shahab_mcp_engineering_lessons_retrieval_quality",
      "docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels"
    ],
    "relation": "form",
    "confidence": "INFERRED",
    "confidence_score": 0.85,
    "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
    "source_location": "52-56,170-175,178-212,223-232",
    "source_evidence": [
      {
        "source_file": "docs/SHAHAB_MCP_ENGINEERING_LESSONS.md",
        "source_location": "52-56,170-175,178-212,223-232",
        "claim_status": "INFERRED"
      }
    ]
  }
]
```
