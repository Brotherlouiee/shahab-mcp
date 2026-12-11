# Graph Report - p4-g3-final-cluster  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 170 nodes · 195 edges · 20 communities (15 shown, 5 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.84)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 13
- Community 16
- Community 18
- Community 20
- Community 21
- Community 22
- Community 23
- Community 24

## God Nodes (most connected - your core abstractions)
1. `قرارداد ۱۵ ابزار اطلاعات عمومی` - 19 edges
2. `قرارداد ورودی، روش اجرا و پذیرش ۱۵ ابزار MCP — 15-tool contract table` - 17 edges
3. `معماری چهارلایهٔ Core، بانکداری مشترک، Profile و Adapter — four-layer architecture` - 9 edges
4. `نمایهٔ جست‌وجو جای API یا منبع اجرایی را نمی‌گیرد` - 9 edges
5. `ابزار خواندن سند (read_document) — read_document tool` - 6 edges
6. `گراف فقط نمایهٔ بازیابی است؛ اسناد مرجع حقیقت‌اند — graph as retrieval index` - 6 edges
7. `ابزار دسته‌ها (categories) — categories tool` - 5 edges
8. `سیاست خواندن عمومی جاری: GET پیش‌فرض؛ POST خواندنی فقط با مجوز دقیق SD-D02` - 5 edges
9. `Manifest گراف با نسخه، فرمان و hash ورودی/خروجی — graph manifest` - 5 edges
10. `کشف مستقیم منبع رسمی مشخص و مرتبط — direct official-source discovery` - 5 edges

## Surprising Connections (you probably didn't know these)
- `ابزار دسته‌ها (categories) — categories tool` --conceptually_related_to--> `هویت مستقل و پایدار دسته و عضویت چندگانه (C01) — category identity and multimembership`  [INFERRED]
  docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md → docs/SHAHAB_MCP_ENGINEERING_LESSONS.md
- `ابزار خواندن سند (read_document) — read_document tool` --conceptually_related_to--> `زنجیرهٔ سند نامزد تا سند تأییدشده و list→read (C04) — verified document chain`  [INFERRED]
  docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md → docs/SHAHAB_MCP_ENGINEERING_LESSONS.md
- `ابزار تماس (contact) — contact tool` --conceptually_related_to--> `استخراج تماس از متن برچسب‌دار یا tel با حفظ provenance — contact evidence`  [INFERRED]
  docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md → docs/SHAHAB_MCP_ENGINEERING_LESSONS.md
- `ابزار خواندن سند (read_document) — read_document tool` --conceptually_related_to--> `اعتبارسنجی MIME، امضای واقعی، حجم و خواندن سند — document MIME/signature/size`  [EXTRACTED]
  docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md → docs/SHAHAB_MCP_ENGINEERING_LESSONS.md
- `ابزار خواندن سند (read_document) — read_document tool` --references--> `کیفیت متن PDF، صفحات کم‌متن و OCR فارسی — PDF text quality and Persian OCR`  [EXTRACTED]
  docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md → docs/SHAHAB_MCP_ENGINEERING_LESSONS.md

## Hyperedges (group relationships)
- **The 15 public read-only MCP tools** — docs_bank_public_mcp_development_playbook_tool_sitemap, docs_bank_public_mcp_development_playbook_tool_categories, docs_bank_public_mcp_development_playbook_tool_list_pages, docs_bank_public_mcp_development_playbook_tool_read_page, docs_bank_public_mcp_development_playbook_tool_services, docs_bank_public_mcp_development_playbook_tool_service_details, docs_bank_public_mcp_development_playbook_tool_search, docs_bank_public_mcp_development_playbook_tool_documents, docs_bank_public_mcp_development_playbook_tool_read_document, docs_bank_public_mcp_development_playbook_tool_digital_systems, docs_bank_public_mcp_development_playbook_tool_contact, docs_bank_public_mcp_development_playbook_tool_branches, docs_bank_public_mcp_development_playbook_tool_news, docs_bank_public_mcp_development_playbook_tool_rss, docs_bank_public_mcp_development_playbook_tool_faq [EXTRACTED 1.00]
- **چرخهٔ مستند از ورودی مرجع تا تحویل قابل بازتولید** — docs_bank_public_mcp_development_playbook_authoritative_inputs, docs_bank_public_mcp_development_playbook_approved_source_identity, docs_bank_public_mcp_development_playbook_wheel_provenance, docs_bank_public_mcp_development_playbook_evidence_to_mcp_flow, docs_bank_public_mcp_development_playbook_gate_evidence_levels, docs_bank_public_mcp_development_playbook_final_delivery_manifest [INFERRED 0.85]
- **زنجیره شواهد دریافت تا پذیرش** — docs_shahab_mcp_engineering_lessons_raw_response_evidence_hash, docs_shahab_mcp_engineering_lessons_response_framing_size_schema, docs_shahab_mcp_engineering_lessons_retrieval_quality, docs_shahab_mcp_engineering_lessons_mcp_acceptance_evidence_levels [INFERRED 0.85]

## Communities (20 total, 5 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.11
Nodes (33): قرارداد ۱۵ ابزار اطلاعات عمومی, اثبات استفادهٔ واقعی از Core در مسیر ابزارها, قرارداد MCPResponse و وضعیت‌ها/تازگی پاسخ — response status and freshness contract, ابزار شعب (branches) — branches tool, ابزار دسته‌ها (categories) — categories tool, ابزار تماس (contact) — contact tool, قرارداد ورودی، روش اجرا و پذیرش ۱۵ ابزار MCP — 15-tool contract table, ابزار سامانه‌های دیجیتال (digital_systems) — digital_systems tool (+25 more)

### Community 1 - "Community 1"
Cohesion: 0.15
Nodes (11): ممنوعیت مطلق توسعه، نصب، استفاده و اجرای خزشگر — absolute crawler ban, تغییرمسیر کنترل‌شده با اعتبارسنجی میزبان، مقصد و TLS — controlled redirect, سیاست خواندن عمومی جاری: GET پیش‌فرض؛ POST خواندنی فقط با مجوز دقیق SD-D02, مرز دانش تاریخی احراز هویت و Write؛ بدون مجوز اجرایی جاری — historical auth/Write boundary, دانش تاریخی، شاهد جاری نرخ یا وضعیت نیست — history is not current evidence, جلوگیری از تکرار و نتیجه نامعلوم, ممنوعیت پیمایش خودکار یا بازگشتی پیوندها و گردآوری انبوه — no recursive link traversal, کشف خدمت و رجیستر مسیر پایدار (+3 more)

### Community 2 - "Community 2"
Cohesion: 0.17
Nodes (12): طرح و rubric آزمون ۲۰ سؤال، پنج معیار و امتیاز /200 — 20-question plan and rubric, محورهای پذیرش پروتکل، اتصال، کاربرد، صحت، پوشش، ایمنی و زمان — acceptance criteria axes, محیط مستقل، نصب Wheel و حفظ lock — independent installation and lock, ساخت تکرارپذیر و پذیرش Wheel نصب‌شده در پلتفرم واقعی — repeatable build and installed-Wheel tests, طبقه‌بندی PASS_LIVE تا NOT_RUN و تفکیک نقص منبع/Parser — test result classes, نسخه و SHA-256 Wheel و منع vendoring هسته — Wheel version/hash and no vendoring, تفکیک گیت‌های G1 تا G3, گیت‌های بسته، Wheel و اسکیل (+4 more)

### Community 3 - "Community 3"
Cohesion: 0.20
Nodes (9): رزرو و تسویهٔ اتمیک بودجهٔ مشترک, بافت محدود و منبع‌دار پیوند از DOM, چرخهٔ منبع رسمی تا assertion محتوایی MCP, جست‌وجوی فارسی، رتبه‌بندی، snippet و محدودهٔ بانک (C06) — Persian search scope and ranking, ریشهٔ محتوا، selector، fallback و warning (C07) — content root and selector fallback, تفکیک تعارض، مقدار مفقود، شکست استخراج، صفر و null — financial conflicts and missing values, معنای فیلدهای مالی: مبلغ، واحد، نرخ، مدت و قید — financial field semantics, استخراج محتوای عمومی: عنوان، متن، فهرست، جدول و لینک معتبر — generic public content extraction (+1 more)

### Community 4 - "Community 4"
Cohesion: 0.29
Nodes (4): دامنه و سقف مأموریت تعیین‌شده توسط مالک, بودجه، ترتیب اجرا و توقف مأموریت, اندازه‌گیری زمان monotonic و UTC, اعتبارسنجی بهره‌وری در شرایط همسان

### Community 5 - "Community 5"
Cohesion: 0.21
Nodes (11): Adapter برای استثناها و تفسیر اختصاصی بانک, Profile بانک: هویت، منابع مجاز، routes، تنظیمات و selectors, لایهٔ مشترک بانکداری: قرارداد ابزارها و مدل/منطق مشترک, معماری runtime چهارلایه و جایگاه قرارداد ۱۵ ابزار — four-layer runtime architecture, هستهٔ عمومی: HTTP، TLS، cache، provenance، registry، parser و runtime MCP, نگه‌داشتن استثناها و نگاشت اختصاصی بانک در Adapter — bank Adapter responsibilities, متمرکزکردن هویت، origin، prefix، State و route در Profile — bank Profile responsibilities, لایهٔ مشترک بانکداری به‌عنوان مرز معماری مستقل — shared banking layer boundary (+3 more)

### Community 6 - "Community 6"
Cohesion: 0.11
Nodes (17): تفکیک سطح شواهد: آفلاین، fixture، replay، STDIO، زنده و Gold, امتیازدهی پنج‌بعدی پاسخ‌ها از صفر تا دو, آزمون ثابت ۲۰ سؤال با plan و run معتبر, تفکیک رزرو، dispatch و provenance, آزمون ثابت و طبقه‌بندی شکاف, حفظ Freeze و رد قبولی صوری, Read گروهی، Cache و تازگی, شناسه اجرا، deadline و مقایسه تاریخی (+9 more)

### Community 7 - "Community 7"
Cohesion: 0.29
Nodes (7): آزمون محتوایی زنده و gate امنیتی transport — live test and security gate, شش گردش پذیرش واقعی MCP/STDIO — six STDIO user journeys, آزمون ثابت ۲۰ سؤال و rubric پنج‌بعدی از ۲۰۰ — 20-question acceptance, تفکیک پذیرش زنده از آزمون آفلاین و fixture — live vs offline acceptance, شاهد مسیر اجرای واقعی با trace و آزمون مثبت — runtime evidence and trace, تفکیک آزمون معنایی از smoke و tools/list — semantic tests vs smoke, پاسخ پذیرش باید به دادهٔ ابزار متصل باشد

### Community 8 - "Community 8"
Cohesion: 0.14
Nodes (14): تقدم منع جاری خزشگر بر توصیهٔ تاریخی — current crawler ban precedence, قید الزام‌آور مالک: crawler ممنوع؛ کشف مستقیم منابع مشخص — mandatory owner no-crawler rule, ۱۵ ابزار عمومی با HTTPS GET ناشناس و TLS معتبر — public GET/TLS scope, مرجعیت اسناد، کد و گراف, هویت مستقل و پایدار دسته و عضویت چندگانه (C01) — category identity and multimembership, طبقه‌بندی با provenance و وضعیت unknown/conflict (C02) — classification provenance and conflicts, رابطهٔ نوع‌دار، منشأ شاهد و چرخهٔ عمر رجیستری (C03) — typed relations and registry lifecycle, کشف مستقیم منبع رسمی مشخص و مرتبط — direct official-source discovery (+6 more)

### Community 9 - "Community 9"
Cohesion: 0.22
Nodes (9): کنترل نقشه، دسته، فهرست و صفحه, کنترل اتصال، امنیت و evidence در نمایه, کنترل قرارداد، نصب و Restart, کنترل سامانهٔ دیجیتال، تماس و شعب, کنترل سند و ارتباط سند, کنترل خبر، RSS و FAQ, کنترل دامنه و فارسی در جست‌وجو, کنترل خدمات و جزئیات محصول (+1 more)

### Community 10 - "Community 10"
Cohesion: 0.23
Nodes (9): ثبت نسخه و SHA-256 اسناد، skill، گراف و Wheel, منابع مرجع و ورودی مأموریت, تحویل، checkpoint و شواهد قابل بازتولید, ممیزی رفتاری بازیابی گراف با query، نتیجه و تصمیم, راهنما و قرارداد استخراج Graphify نصب‌شده, دروازهٔ دانش پیش از retry، تغییر یا اعلام مانع, گراف فقط نمایهٔ بازیابی است؛ اسناد مرجع حقیقت‌اند — graph as retrieval index, تحویل شواهد، آزمون، نسخه، پوشش، محدودیت و Manifest — knowledge transfer and report (+1 more)

### Community 11 - "Community 11"
Cohesion: 0.67
Nodes (3): ورودی‌های مأموریت و رفع ابهام مؤثر پیش از نوشتن — mission inputs and ambiguity gate, عدم انتقال داده و fixture بانک دیگر به مقصد — do not expand scope to another bank, ترتیب اجرا و بودجهٔ زمانی نمونه؛ هدف زمان تضمین‌شده نیست — time budget sequence

### Community 13 - "Community 13"
Cohesion: 0.67
Nodes (3): محدودکردن مأموریت و ثبت checkpoint — bounded mission and checkpoint, کنترل مسیر، نسخه، checkpoint و hash ورودی — source version and hash preflight, بودجهٔ کل زمان، توقف در سقف و checkpoint — time budget and checkpoint

### Community 20 - "Community 20"
Cohesion: 0.50
Nodes (3): جداسازی محیط مجازی، State و Evidence هر بانک, اثبات نسخه و منشأ Wheel مرجع, Wheel نسخه‌دار و حد اعتبار fixture

### Community 21 - "Community 21"
Cohesion: 0.67
Nodes (3): استخراج PDF و فایل, استخراج عمومی و تخصصی محتوا, جزئیات محصول و معنای فیلدهای مالی

## Knowledge Gaps
- **68 isolated node(s):** `استخراج تماس از متن برچسب‌دار یا tel با حفظ provenance — contact evidence`, `مرتب‌سازی و فیلتر خبر بر پایهٔ تاریخ پیش از limit — sort news before limit`, `کیفیت متن PDF، صفحات کم‌متن و OCR فارسی — PDF text quality and Persian OCR`, `حفظ ساختار جدول و Workbook، واحد، تاریخ و provenance — table and workbook structure`, `تغییرمسیر کنترل‌شده با اعتبارسنجی میزبان، مقصد و TLS — controlled redirect` (+63 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 74 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `گراف فقط نمایهٔ بازیابی است؛ اسناد مرجع حقیقت‌اند — graph as retrieval index` connect `Community 10` to `Community 9`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **What connects `استخراج تماس از متن برچسب‌دار یا tel با حفظ provenance — contact evidence`, `مرتب‌سازی و فیلتر خبر بر پایهٔ تاریخ پیش از limit — sort news before limit`, `کیفیت متن PDF، صفحات کم‌متن و OCR فارسی — PDF text quality and Persian OCR` to the rest of the system?**
  _68 weakly-connected nodes found - possible missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.10606060606060606 - nodes in this community are weakly interconnected._
- **Why does `معماری runtime چهارلایه و جایگاه قرارداد ۱۵ ابزار — four-layer runtime architecture` connect `Community 5` to `Community 0`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Should `Community 6` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._
- **Should `Community 8` be split into smaller, more focused modules?**
  _Cohesion score 0.14285714285714285 - nodes in this community are weakly interconnected._