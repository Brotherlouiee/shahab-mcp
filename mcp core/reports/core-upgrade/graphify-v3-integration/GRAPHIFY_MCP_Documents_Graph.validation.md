# گزارش اعتبارسنجی گراف MCP — نسخهٔ اصلاح‌شده

- وضعیت ساختاری: **PASS**؛ 87 گره، 82 یال، 1 ابررابطه، 19 خوشه، بدون گره منزوی/یال تکراری/مقصد نامعتبر/خودحلقه. Graphify diagnose: PASS.
- کیفیت معنایی و بازیابی: **PASS با محدودیت منبع C09**؛ 28/28 پرس‌وجوی ثابت V2 حداقل یک خط منبع مورد انتظار را در پاسخ واقعی CLI بازیابی کردند؛ 8/9 زنجیرهٔ C01–C08 چندمرحله‌ای از مسیرهای جهت‌دار گذشتند؛ C09: 1/1 به‌عنوان عنوانی غایب از سندها ثبت شد. 7/8 آزمون منفی/تمایزی شواهد دقیق خود را بازیابی کردند؛ C09 با `PASS_NOT_IN_SOURCE` کنترل شد.
- انطباق روش تولید: **PARTIAL/BLOCKED برای استخراج headless**؛ Graphify CLI نسخهٔ 0.9.125 واقعی برای cluster-only، diagnose، query و path اجرا شد. اجرای ثبت‌شدهٔ `graphify extract ... --backend openai` با خطای واقعی نبود `OPENAI_API_KEY` متوقف شده است. در این اصلاح، از گراف Graphify V2 به‌عنوان baseline ممیزی استفاده شد؛ روابط و استنادات براساس دو سند اصلاح و با Graphify CLI اعتبارسنجی شدند. هیچ استخراج headless موفق یا fallback جدیدی ادعا نمی‌شود.

## ورودی‌ها

- `SHAHAB_MCP_ENGINEERING_LESSONS.md`: SHA-256 `0e4ce7652623684e28687f06eb44fa8ee96cba5fecad53e85fadf96fae442581`, 48170 بایت، 212 خط.
- `BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md`: SHA-256 `9c1ef86943c151e4135a3438acdbc96b2b5aad312fda06c589152b2407ef3968`, 43295 بایت، 182 خط.

## کنترل‌ها

- Parser استاندارد JSON و schema بومی Graphify: PASS؛ شناسه‌های یکتا و ارجاعات همهٔ گره‌ها، یال‌ها و hyperedge به دو سند مجاز: PASS.
- اعتبار معنایی ارجاع‌ها: 87 گره، 82 یال و 1 ابررابطه با بازبینی خط‌به‌خط و گزیدهٔ منبع: PASS.
- گراف Markdown از نظر محتوای parseشده دقیقاً برابر JSON کامل است: PASS.
- پوشش مستقل ۱۵ ابزار و عضویت همان ۱۵ گره در hyperedge: PASS.
- نگاشت معنایی یک‌به‌یک برای همهٔ یال‌ها؛ جهت روابط ثبت شده و روابط بین‌سندی استنباطی از استخراجی جدا هستند: PASS.
- منع مطلق crawler، GET ناشناس HTTPS/TLS معتبر و عدم ایجاد مجوز POST/ورود/Write در گراف: PASS.
- آزمون منفی/تمایزی: NEG-CRAWLER:PASS, NEG-POST-WRITE:PASS, NEG-HTTP200:PASS, NEG-CACHE:PASS, NEG-DIGITAL:PASS, NEG-C09:PASS_NOT_IN_SOURCE, NEG-TOOLS-LIST:PASS, NEG-ABSENCE:PASS.
- هش و اندازهٔ ورودی‌ها پیش و پس از اصلاح مطابق هش‌های مأموریت است. هیچ سند، اسکیل، سورس، Git، PR یا پروژهٔ بانک تغییر نکرد.

## Graphify

- نسخه: `graphify 0.9.125`
- مسیر اجرایی: `/home/agent/.local/bin/graphify`
- فرمان‌های اجراشده در ledger و raw outputهای Graphify CLI در `GRAPHIFY_EXECUTION_EVIDENCE.jsonl`؛ build/cluster خام در `GRAPHIFY_CLUSTER_OUTPUT.txt` و diagnose در `GRAPHIFY_DIAGNOSE.json`.
- گراف خروجی: 87 گره، 82 یال جهت‌دار، 1 hyperedge، 19 خوشه.
- محدودیت باقی‌مانده: سندها عنوان C09 را ندارند؛ راهنمای نصب/Wheel در گراف موجود است ولی به‌عنوان کنترل صریح C09 معرفی نشده است. استخراج headless به‌علت نبود اعتبارنامهٔ backend انجام نشد.
