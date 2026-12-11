<div dir="rtl">

# گزارش نهایی اصلاح معنایی گراف P4-G3

## نتیجه

نواقص N01 تا N04 در همان PR15 اصلاح شدند. وضعیت P4-G3 اکنون **آمادهٔ بازبینی و پذیرش مالک** است؛ پذیرش مالک هنوز انجام نشده است. PR15 باز و پیش‌نویس باقی می‌ماند.

- HEAD آغاز اصلاح: `be8acfb3f41243d20a31c7b34da082080ad04089`
- هش گراف نهایی JSON: `42c514009eb5639837bcb3caf6f45fe0b29cfe8d713a017a6e22661bb7c53f7d`
- هش Markdown نهایی: `bb3b6bb8b4ee99e1eca7886367efff74846299c4742604dd1fb43e9fbabb884a`
- هش مانیفست گراف: `ded4eb6c4d21b189baf116a69361ba9b3b45dd0ceac37904d47121c39da4b6f6`
- اسناد مادر مصوب بدون تغییرند: Lessons=`50be67fa94713df28c3d56b671434dd1a73b7b5f80d70110101d3bbb41d9a089`؛ Playbook=`ed214c8e49ebc70182f27ca4ff8c0b1afafdbafc3d502c0b2b103fccf376aa86`.

## N01 — تعیین تکلیف ۱۰ رابطه

متن هر بند و گزارهٔ خود رابطه بررسی شد. هم‌موضوع بودن یا استخراج Graphify به‌تنهایی شاهد مستقیم محسوب نشد. شناسه‌ها، جهت source→target و نوع `conceptually_related_to` حفظ شده‌اند.

| # | رابطهٔ مبدأ → مقصد | شاهد منبع | نتیجه |
|---|---|---|---|
| 1 | `graph_identity_and_lifecycle` → `link_local_context` | Lessons 70–77؛ دو درس جدا هستند | `INFERRED` |
| 2 | `performance_measurement` → `incremental_capability_workflow` | Lessons 9–18 و 251–270؛ ارتباط مستقیم در متن بیان نشده | `INFERRED` |
| 3 | Playbook `tool_read_document` → Lessons `c04_document_candidate_and_verified_chain` | Playbook 119 فقط قرارداد خواندن سند را شرح می‌دهد | `INFERRED` |
| 4 | Lessons `c03_typed_registry_lifecycle` → `public_tool_registry_and_semantics` | Lessons 72 و 129: رجیستری نوع‌دار و شناسهٔ پایدار پس از restart | `EXTRACTED` |
| 5 | Lessons `cache_freshness_per_item` → Playbook `response_status_and_freshness_contract` | Lessons 165–167 و Playbook 129: تازگی در سطح منبع/قلم | `EXTRACTED` |
| 6 | Lessons `transport_error_taxonomy` → `rea_vs_html_parser` | Lessons 62–69؛ دو درس مجاور، بدون گزارهٔ رابطه | `INFERRED` |
| 7 | Lessons `authoritative_sources` → `incremental_capability_workflow` | Lessons 5–7 و 12؛ منبع رسمی مرجع است و گام اول گردش کار | `EXTRACTED` |
| 8 | Lessons `fixed_questions_and_scoring` → `historical_run_identity` | Lessons 193–196 و 222–230؛ هم‌موضوعی آزمون، نه رابطهٔ صریح | `INFERRED` |
| 9 | Playbook `tool_categories` → Lessons `c01_category_identity_multimembership` | Playbook 112 قرارداد دسته را می‌دهد، نه گزارهٔ صریح پیوند C01 | `INFERRED` |
| 10 | Playbook `tool_contact` → Lessons `contact_evidence` | Playbook 121 قرارداد ابزار تماس را شرح می‌دهد، نه رابطهٔ صریح مفهومی | `INFERRED` |

نتیجهٔ ماتریس، گراف، ممیزی و crosswalk یکسان است: **۳ رابطهٔ مستقیم و ۷ رابطهٔ استنباطی**. هیچ‌یک به‌صورت دسته‌جمعی ارتقا نیافت.

## N02 — اصلاح رابطهٔ تاریخی Write

رابطهٔ پیشین `historical_auth_write_boundary --implements--> idempotency_uncertain_outcomes` با `conceptually_related_to` استنباطی و همان جهت جایگزین شد. در Lessons §§5–6، خطوط 143–160، احراز هویت/نشست و جلوگیری از تکرار/نتیجهٔ نامعلوم دو فصل مستقل و هر دو تاریخی/خارج از دامنه‌اند؛ متن نمی‌گوید اولی دومی را پیاده‌سازی می‌کند. هر دو گره، قیود تاریخی، شاهد قبلی، signature و confidence پیشین در سابقه حفظ شده‌اند. این رابطه مجوز اجرای Write ایجاد نمی‌کند.

## N03 و N04 — برچسب شاهد و هش جاری

تطبیق دقیق شناسهٔ آیتم، منبع و locator به رکوردهای ممیزی معتبر انجام شد. برچسب قبلی هر شاهد در همان رکورد حفظ شد.

- گره‌ها: ۶۱/۶۱ بررسی و `EXTRACTED`؛ مورد بررسی‌نشده: صفر.
- روابط: ۱۵۸/۱۵۸ بررسی؛ ۱۴۹ `EXTRACTED` و ۹ `INFERRED`؛ مورد بررسی‌نشده: صفر.
- هش جاری گراف در فیلد سطح بالا و `hashes.current_graph_sha256` اکنون هر دو با بایت‌های واقعی گراف برابرند. هش‌های قدیمی با نقش تاریخی جدا حفظ شده‌اند.
- validator: `PASS`؛ ۱۷۰ گره، ۲۰۰ رابطه، ۳ ابررابطه، ۳٬۹۳۲ locator معتبر؛ همهٔ ۸۷ شناسه، ۸۲ رابطهٔ جهت‌دار و ابررابطهٔ baseline حفظ شده‌اند.
- تشخیص Graphify multigraph: ۲۰۰ رابطهٔ خام، ۱۹۵ زوج جهت‌دار، ۵ گروه رابطهٔ موازی. projection از نوع `DiGraph` پنج رابطهٔ هم‌مبدأ/هم‌مقصد را collapse می‌کند؛ فایل JSON هر ۲۰۰ رابطه را نگه می‌دارد.

اعتبارسنج در بار نخست فقط به‌علت هش قدیمی ورودی ممیزی ۴۲ رابطهٔ candidate-only شکست خورد. پس از حفظ هش قدیمی به‌عنوان تاریخچه و هم‌ترازی فیلد جاری با گراف نهایی، اجرای نهایی validator با `PASS` تمام شد. جزئیات دو تلاش در execution ledger است.

## مسیر lookup مصوب و S09

`mcp core/scripts/lookup_knowledge.py` بدون تغییر اجرا شد. هر ۱۲ پرسش هدفمند روی گراف نهایی `VERIFIED_FILES_LOOKUP` برگرداند. این ابزار فقط نمایه و locator نامزد را می‌دهد؛ متن منبع جداگانه بررسی شده است.

برای S09 یک پرسش منجمد با Graphify CLI موجود، seed استاندارد و عمق ۱ اجرا شد. بازیابی نهایی Lessons 89–90، Lessons 107 و Playbook 129 را برگرداند. متن خطوط جاری، تفاوت نبود داده از شکست استخراج، تفاوت feed خالی از parser معیوب و قرارداد `not_found`/`partial`/`error` و تازگی را تأیید می‌کند. خط تاریخی 87 و oracle منجمد تغییر نکرده‌اند؛ این تطبیق جای تصویب مالک را نمی‌گیرد.

هفت پرسش استاندارد Graphify پیشین با هش واقعی گراف قبلی به‌عنوان شاهد تاریخی باقی مانده‌اند؛ به‌جای معرفی آن‌ها به‌عنوان اجرای تازه، فقط S09 متأثر روی گراف نهایی بازاجرا شد. suiteهای نامتأثر و ابزار بازیاب تغییر نکردند.

## ماتریس گیت و تحویل

- **P4-G3:** آمادهٔ بازبینی مالک؛ پذیرش مالک باز است.
- **P4-G5:** `PARTIAL`؛ شواهد فعال `ST-G4` و پذیرش معنایی مستقل بانک واقعی (`GOLD_PENDING`) باقی‌اند. `GOLD_PENDING` به‌تنهایی مانع پذیرش Toolkit نیست و ضعف آزمایشی helper بازیابی گیت فعال نیست.
- گیت‌های دیگر طبق وضعیت مصوب حفظ شده‌اند. هیچ‌یک به‌واسطهٔ این اصلاح بسته یا بازطبقه‌بندی نشده‌اند.
- ادغام، Tag، انتشار، اعلام Gold و تماس زنده انجام نشد.
- بستهٔ واحد در [Shahab Artifact](https://github.com/Brotherlouiee/shahab-artifact-exchange/releases/download/shahab-artifact/TASK-4.1-P4-G3-SCOPE-CLOSURE/214a3d53-a36c-5aef-bccb-4821ed008985/TASK-4.1-P4-G3-FINAL-SEMANTIC-CORRECTION.zip) بارگذاری و واقعاً دریافت شد: ۵۳۸٬۰۴۲ بایت، SHA-256 `ed5a7b15a85c5c8e286b5901fe944a8256c5174942ddf5cb938f35721f29306f`، Asset ID `866491918`، delivery `214a3d53-a36c-5aef-bccb-4821ed008985`؛ `hold=true` و تأیید دریافت مالک در انتظار است. رسید و readback در `artifact-delivery-receipt.json` و `graph-audit/artifact-download-verification-final-correction.json` ثبت شده‌اند. بستهٔ قبلی حفظ شده است.

مدارک تفصیلی در `graph-audit/semantic-correction-evidence.json`، `lookup-knowledge-final-correction.json`، `s09-final-graphify-retrieval.json` و خروجی‌های validator/diagnose موجودند.

</div>
