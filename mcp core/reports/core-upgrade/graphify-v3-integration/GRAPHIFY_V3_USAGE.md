# راهنمای استفاده از گراف دانش MCP شهاب V3

این گراف نمایه‌ای برای پیدا کردن بخش مرتبط در دو سند مرجع است؛ پاسخ نهایی را از متن همان سند بردارید. گراف جایگزین سند، شاهد تازه یا تأیید قابلیت بانک نیست.

## یافتن موضوع

از گره‌های گراف JSON/Markdown برای یافتن شناسه، عنوان، فایل منبع و شماره خط استفاده کنید. در محیطی که Graphify CLI نسخهٔ ۰٫۹٫۱۲۵ نصب است، پرس‌وجوی هدفمند را اجرا کنید:

```sh
uv tool run --from 'graphifyy==0.9.125' graphify query "جست‌وجوی فارسی درباره قابلیت موردنظر" --graph "mcp core/docs/Graphify_MCP_Documents_Graph.json" --depth 2
```

از خروجی، `source_file` و `loc` را بردارید و متن را در `mcp core/docs/SHAHAB_MCP_ENGINEERING_LESSONS.md` یا `mcp core/docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md` بخوانید. در صورت اختلاف، متن سند مرجع است.

## پیمایش روابط جهت‌دار

شناسهٔ واقعی گره آغاز و مقصد را از `Graphify_MCP_Documents_Graph.json` بگیرید؛ سپس ابزار همراه را اجرا کنید:

```sh
python "mcp core/docs/semantic_map_traversal.py" --graph "mcp core/docs/Graphify_MCP_Documents_Graph.json" --map "mcp core/docs/SEMANTIC_RELATION_MAP.json" --start <شناسه-آغاز> --goal <شناسه-مقصد>
```

جهت مسیر از مبدأ به مقصد است. فقط رابطهٔ مفهومی `related_to` طبق طرح رابطه متقارن است؛ روابط جهت‌دار دیگر را برعکس نکنید. `null` همراه کد خروج ۴ یعنی مسیر/شناسه پیدا نشده است؛ آن را به معنی نبود واقعیت در منبع تعبیر نکنید.

## محدودیت‌ها

عنوان صریح C09 در هیچ‌یک از دو سند مرجع وجود ندارد. مسیرهای عمومی مرتبط با آن، شاهدی برای وجود کنترل C09 نیستند. فرایند استخراج headless در بسته به علت نبود کلید API کامل نشده است؛ وضعیت روش تولید `PARTIAL/BLOCKED` باقی می‌ماند.
