# گزارش ادغام و اعتبارسنجی گراف دانش V3

## نتیجه

- **ثبت نسخهٔ آزمایشی V3: PASS**؛ کنترل‌های ورودی، ساختار، استنادات و بازیابی این بسته موفق‌اند.
- **روش تولید: PARTIAL/BLOCKED**؛ استخراج headless انجام نشده است. گزارش اجرای بسته نبود `OPENAI_API_KEY` را ثبت می‌کند؛ هیچ استخراج خودکار موفقی ادعا نمی‌شود.
- **محدودیت منبع: C09 PARTIAL_NOT_IN_SOURCE**؛ متن‌های مادر کنترل C09 را صریحاً نام نمی‌برند.
- هیچ سند مادر، اسکیل، سورس هسته، Wheel، Profile، پرسش‌نامه، فایل بانک، شاخهٔ `main` یا پروژهٔ گردشگری تغییر نکرده است. گراف فعال در همان مسیر موجود `mcp core/docs/` جایگزین شده؛ مسیر موازی نساختیم.

## شاخه و ورودی‌ها

- مخزن: `Brotherlouiee/shahab-mcp`؛ شاخهٔ PR شمارهٔ ۴: `mission/core-upgrade-c01-c09`؛ PR باز و Draft است.
- HEAD آغاز و والد انتشار: `94f896b3daa0aed869f2c9f0ce9308c761dfe78a`؛ `main` در کنترل آغاز: `7a0cefbf64c8efc424abf4c8c5c08c1c7fb84628`.
- `mcp core/docs/SHAHAB_MCP_ENGINEERING_LESSONS.md`: SHA-256 `0e4ce7652623684e28687f06eb44fa8ee96cba5fecad53e85fadf96fae442581`؛ 48,170 بایت، 212 خط؛ Git blob `3d4b7cc856c3c9f265758725c3ac7b7f7b6368d6`.
- `mcp core/docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md`: SHA-256 `9c1ef86943c151e4135a3438acdbc96b2b5aad312fda06c589152b2407ef3968`؛ 43,295 بایت، 182 خط؛ Git blob `90f337bd58e41879174c104262979382ade0ea6a`.
- هر دو ورودی در HEAD آغاز، بسته و مانیفست با هش/اندازه/تعداد خطوط منطبق بودند. منبع و هش‌ها پیش و پس از انتشار دوباره کنترل می‌شوند.
- مانیفست بسته برای `baseline_graph` ثبت می‌کند `95456b47b58f6be4660198ba6f2c93ecbacc4481bb9733a5271945bb0f0c5fb6`. گراف فعال پیش از این ادغام در همان مسیر، طبق مانیفست شاخه SHA-256 `ab421797cd166c5dc8d1f26e1b554e14789f780cac6ee6585b3fa1f61973e210` داشت؛ این دو برابر نیستند. بنابراین `GRAPH_REMEDIATION_DIFF.md` را به‌عنوان تطبیق اثبات‌شدهٔ گراف قبلی مخزن معرفی نمی‌کنیم؛ گراف V3 به‌طور مستقل در برابر اسناد مادر و شواهد خودش ارزیابی شده است.

## بسته و کنترل‌های فنی

- ZIP: 15 ورودی، 1,850,753 بایت بازشده، 200,275 بایت فشرده؛ آزمون ZIP و مسیرهای استخراج امن موفق بود. هر 14 فایل تحت پوشش مانیفست و هش/اندازهٔ آن‌ها با مانیفست تطبیق داشت.
- JSON معتبر است و JSON در Markdown دقیقاً به همان شیء parse می‌شود. ساختار: 87 گره یکتا، 82 یال جهت‌دار، 1 hyperedge با 15 عضو، 19 خوشه، صفر گرهٔ منزوی، مقصد نامعتبر، یال تکراری یا خودحلقه.
- نگاشت معنایی و `RELATION_AUDIT`: 82 از 82 رابطه در شناسه، مبدأ، مقصد، نوع بومی، رابطهٔ معنایی، جهت و وضعیت ادعا تطبیق داشتند؛ 77 `EXTRACTED` و 5 `INFERRED`. همهٔ 241 ارجاع خطی/گزیدهٔ کنترل‌شده با خطوط واقعی دو سند تطبیق داشتند؛ اختلافی پیدا نشد.
- Graphify CLI واقعی نسخهٔ `0.9.125` نصب/اجرا شد. `diagnose multigraph`: خروج کد 0، 87 گره و 82 یال، بدون مورد ساختاری. هر 28 پرس‌وجوی ثابت دوباره اجرا شد؛ 28/28 کد خروج صفر داشت و دست‌کم یک منبع/خط مورد انتظار را در خروجی بازیابی کرد.
- ابزار پیمایش واقعی برای هر 9 مسیر ثبت‌شده اجرا شد: مسیر جهت‌دار و شواهد آن در هر 9 مورد معتبر بود؛ C01–C08 دارای شاهد منبع‌اند و C09 همچنان محدود به منبع است. شناسهٔ ناموجود و جفت گرهٔ بدون مسیر هر دو `null` و کد خروج 4 دادند. در کنترل 82 رابطهٔ معکوس، هیچ رابطهٔ جهت‌دار نامتقارنی برعکس پیموده نشد؛ دو برگشت مشاهده‌شده فقط برای `related_to` متقارن و مجاز طبق schema بود.
- هشت آزمون منفی/تمایزی جداگانه بررسی شدند: منع crawler، POST/Write، HTTP 200 در برابر پذیرش معنایی، تازگی cache، نام سامانه در برابر قابلیت اثبات‌شده، نبود صریح C09، `tools/list` در برابر محتوای واقعی، و تفاوت نبود نتیجه با خطا/بازیابی ناکافی. هفت مورد به شاهد متن وصل شدند؛ C09 به‌درستی `PASS_NOT_IN_SOURCE`/محدودیت منبع ماند. هیچ‌کدام را صرف برچسب `RETRIEVED_FOR_REVIEW` موفق اعلام نکردیم.
- غربال امنیتی فایل‌های قابل انتشار: هیچ الگوی توکن/کلید/رمز یافت نشد؛ دادهٔ بانکی خام یا اطلاعات شخصی غیرعمومی شناسایی نشد. مسیرهای تاریخی `/home/agent` فقط نام عمومی حساب اجرایی‌اند، نه نام کاربری مالک. در شواهد اجرای تازه، مسیر موقت به شکل نسبی ذخیره شده است. ابزار Graphify یا وابستگی‌های اجرایی آن در مخزن کپی نمی‌شوند؛ بسته فقط گراف مشتق از اسناد مرجع و اسکریپت همراه را دارد. مجوز مستقلی برای اسکریپت داخل بسته ارائه نشده؛ انتشار در همان مخزن عمومی با مجوز مالک برای این مأموریت انجام می‌شود.

## فایل‌های ثبت‌شده

شش فایل فعال کنار هم در `mcp core/docs/`:

- `Graphify_MCP_Documents_Graph.json`
- `Graphify_MCP_Documents_Graph.md`
- `Graphify_MCP_Documents_Graph.manifest.json`
- `SEMANTIC_RELATION_MAP.json`
- `RELATION_SCHEMA.md`
- `semantic_map_traversal.py`

مسیر دقیق فایل‌های شواهد، گزارش و راهنما:

- `mcp core/reports/core-upgrade/graphify-v3-integration/C01_C09_COVERAGE_MATRIX.json`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_CLUSTER_OUTPUT.txt`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_DIAGNOSE.json`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_EXECUTION_EVIDENCE.jsonl`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_MCP_Documents_Graph.validation.md`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPH_REMEDIATION_DIFF.md`
- `mcp core/reports/core-upgrade/graphify-v3-integration/MULTIHOP_TEST_RESULTS.json`
- `mcp core/reports/core-upgrade/graphify-v3-integration/RELATION_AUDIT.json`
- `mcp core/reports/core-upgrade/graphify-v3-integration/RETRIEVAL_TEST_RESULTS.json`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_CLI_REPLAY.json`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_DIAGNOSE_RERUN.json`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_V3_REVALIDATION.json`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_V3_USAGE.md`
- `mcp core/reports/core-upgrade/graphify-v3-integration/GRAPHIFY_V3_INTEGRATION_REPORT.md`
- `mcp core/reports/core-upgrade/graphify-v3-integration/DELIVERY_MANIFEST.json`

فهرست پروژه در `mcp core/PROJECT_FILE_MANIFEST.csv` به‌روزرسانی شده و طبق قرارداد، خودش را هش نمی‌کند. مانیفست تحویل نیز فایل خودش را هش نمی‌کند.

## زمان‌بندی و CI

- نصب واقعی CLI: 15.0 ثانیه؛ بازاجرای 28 پرس‌وجو: 4.84 ثانیه؛ diagnose: زیر 1 ثانیه؛ آزمون‌های پیمایش/استنادات: حدود 2 ثانیه؛ استخراج ZIP و کنترل ورودی: زیر 1 ثانیه.
- CI ویندوز `Core Step 04 Windows validation` برای کامیت انتشار `e96b6b3c933598c4953c6fb0469dd6a0b2235f12` با run شمارهٔ `47337795976` و run number `25` با وضعیت `success` پایان یافت. PR شمارهٔ ۴ همچنان باز و Draft است. هیچ آزمون زندهٔ بانک یا پذیرش ۲۰سؤالی اجرا نشده است.
- شناسهٔ Commit انتشار و HEAD پایانی پس از ایجاد شیء commit توسط GitHub قابل اعلام است؛ SHA کامیت حاوی این گزارش داخل همان گزارش درج نمی‌شود تا ارجاع دوری ایجاد نشود. PR شمارهٔ ۴ باید باز و Draft بماند.
