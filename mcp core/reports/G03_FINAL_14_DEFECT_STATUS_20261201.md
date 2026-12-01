# وضعیت نهایی ۱۴ نقص گردشگری و هسته مشترک — ۲۰۲۶-۱۲-۰۱

## جمع‌بندی

- **۱۳ نقص اصلاح و با آزمون/شاهد بسته شدند.**
- **۱ مورد (شعب) به‌عنوان محدودیت مجاز مستند شد و قابلیت آن عمداً فعال نشد.** صفحه رسمی موجود فرم جست‌وجوی POST دارد؛ اجرای POST، دورزدن کنترل یا حدس‌زدن endpoint انجام نشده است. در اجرای نهایی GET پیکربندی‌شده نیز timeout رخ داد.
- «تعیین تکلیف» این محدودیت به معنی ساخت قابلیت شعب نیست. بنابراین پاسخ دقیق به «چند نقص اصلاح شد؟» برابر **۱۳ از ۱۴** است.

## رجیستر

| # | وضعیت | شاهد اجرا و آزمون | محدودیت/یادداشت |
|---|---|---|---|
| 1 | بسته — اصلاح و آزمون شد | `src/tourism_mcp/tourism_adapter.py`; `tests/test_g03_tourism_adapter.py`؛ آزمون آنلاین MCP wheel 0.2.7 سه مورد ازدواج، سرمایه در گردش و تعمیر مسکن را با پاسخ ساختاریافته زنده خواند: `reports/g03_installed_wheel_027_targeted_online.json`. | فقط اطلاعات منتشرشده گزارش شد؛ فیلدهای غایب `not_observed` ماندند. جزئیات تسهیلات ارزی از HTML نامعتبر استنباط نشد.
| 2 | بسته — اصلاح و آزمون شد | `bank_profile.json`, `service_catalog.py`, `tourism_adapter.py`, `server.py`; آزمون‌های خانواده سپرده و ارتباط فرم در `tests/test_g03_tourism_adapter.py` و `tests/test_g03_tourism_profile.py`; فهرست زنده ۱۵ رکورد شامل حساب/سپرده و تسهیلات در اجرای آنلاین wheel 0.2.6. دو فرم حساب در `g03_installed_wheel_026_online_acceptance.json` به خانواده‌های accounts و deposits متصل‌اند، بدون نسبت‌دادن به محصول مشخص. | ارتباط فرم بر پایه عنوان سند رسمی است؛ فرم به‌تنهایی شرایط یا وجود محصول بانکی را اثبات نمی‌کند.
| 3 | بسته — اصلاح و آزمون شد | مسیر صفحهٔ تماس ثابت و مشاهده‌شده در `src/tourism_mcp/data/bank_profile.json`; آزمون‌های Core `test_14_contact_numbers_extract_from_text_and_tel_links` و Tourism `test_saved_contact_pages_extract_only_labeled_channels`; MCP SDK/STDIO زنده، نسخه نصب‌شده 0.2.7 و شماره‌های 021-23952395 و 02123950 در `reports/g03_installed_wheel_027_contact_online.json`. | ارقام در کد ثابت نشده‌اند؛ از متن قابل‌مشاهدهٔ صفحه استخراج و با source evidence برگردانده می‌شوند.
| 4 | بسته — اصلاح و آزمون شد | `src/tourism_mcp/digital_catalog.py`, `server.py`, `bank_profile.json`; آزمون‌های `test_digital_catalog_extracts_named_systems_from_saved_official_pages` و `test_digital_system_tool_filters_names_and_platforms`; ابزار زنده wheel 0.2.6 در `g03_installed_wheel_026_online_acceptance.json`. | انتساب رسمی از صفحهٔ بانک ثبت شده؛ مقصدها، ورود و کارکرد اپلیکیشن‌ها عمداً runtime-verified معرفی نشده‌اند.
| 5 | بسته — اصلاح و آزمون شد | جست‌وجوی Tourism بر رجیستری و محتوای خوانده‌شده؛ `server.py::tb_search`; آزمون `test_read_document_content_is_searchable_with_source_evidence`; MCP آنلاین wheel 0.2.7 با query یونیکد سالم، ۲ نتیجه برای «سپرده» یافت: `g03_installed_wheel_027_targeted_online.json`. | جست‌وجو محدود به دادهٔ ثبت‌شده/خوانده‌شده است؛ جست‌وجوی زنده و کامل کل سایت ادعا نمی‌شود.
| 6 | محدودیت مستند — قابلیت اجرا نشده | `src/tourism_mcp/server.py::tb_branches`; `tests/test_g03_tourism_profile.py::test_live_capture_branch_widget_is_reported_unsupported_without_post`; شاهد HTML شعب در `reports/raw/public/branches.html`; اجرای wheel 0.2.6 وضعیت blocked/timeout ثبت کرد. | شواهد صفحهٔ رسمی، فرم POST را نشان می‌دهد. POST ممنوع است و route جایگزین GET مجاز در شواهد موجود نیست. این تنها مورد از ۱۴ است که قابلیت آن بسته نشده است.
| 7 | بسته — ابزارهای موجود حفظ/آزموده شدند | اجرای MCP wheel 0.2.6 همهٔ ۱۵ ابزار را ثبت و فراخوانی کرد: `g03_installed_wheel_026_online_acceptance.json`; آزمون‌های فیلتر، صفحه‌بندی، اسناد، RSS، FAQ، خبر و محدودیت خزیدن در `test_g03_tourism_profile.py`. | برای نشست سرد، sitemap/navigation/search خودکار توسعه داده نشد؛ پیمایش بازگشتی ممنوع است. RSS معتبر فعلاً آیتمی برنگرداند. PDF با glyph نامعتبر با وضعیت جزئی و withholding گزارش شد.
| 8 | بسته — زیرساخت مشترک بازاستفاده شد | `mcp core/src/shahab_mcp_core/parsers.py`, `content.py`; ۳۳ آزمون Core از جمله ارقام/شماره/تماس و اعتبارسنجی HTML؛ Tourism مستقیماً `parse_contact_channels`, `parse_public_date`, `searchable_text` را وارد می‌کند. | دادهٔ غیرقابل‌استخراج از تصویر به OCR نسبت داده نشد.
| 9 | بسته — اصلاح و آزمون شد | `mcp core/src/shahab_mcp_core/catalog.py`; `tests/test_core.py::test_06_registry_survives_restart_and_isolates_bank` و آزمون‌های adapter E2E؛ رگرسیون کامل Core: ۳۳/۳۳. | پایداری شناسه در محدودهٔ رجیستری/پروفایل ذخیره‌شده آزموده شده، نه سامانهٔ بانکی واقعی.
| 10 | بسته — اصلاح و آزمون شد | `mcp core/src/shahab_mcp_core/content.py`; آزمون‌های `test_contact_tool_returns_phone_text_and_tel_with_provenance`, `test_digital_links_are_not_reported_as_verified_systems`; فیلترها و نتیجه‌های نامعتبر صریحاً آزموده شدند؛ Core: ۳۳/۳۳. | تأیید عملی مقصد دیجیتال خارج از این قابلیت عمومی است.
| 11 | بسته — اصلاح و آزمون شد | `mcp core/src/shahab_mcp_core/catalog.py::_search`; آزمون جست‌وجوی محتوای خوانده‌شده در `test_adapter_e2e.py` و نتیجهٔ آنلاین دوگانهٔ سپرده در wheel 0.2.7. | پوشش محدود به رکوردهای رجیسترشده و محتوای خوانده‌شده است.
| 12 | بسته — اصلاح و آزمون شد | `mcp core/src/shahab_mcp_core/content.py::_news`; `test_news_only_returns_articles_and_applies_dates`, آزمون تاریخ میلادی/جلالی؛ اجرای wheel 0.2.6 ابزار خبر را زنده اجرا کرد. | خبر بدون تاریخ معتبر برای فیلتر بازه‌ای به‌عنوان match موفق گزارش نمی‌شود.
| 13 | بسته — اصلاح و آزمون شد | `mcp core/src/shahab_mcp_core/source.py`, `adapter_base.py`; `test_evidence_keeps_same_body_origins_and_replays_each`, آزمون cache/registry هم‌زمانی و content type؛ Core: ۳۳/۳۳. | اجرای زنده شواهد به GETهای ناشناس و عمومی محدود است.
| 14 | بسته — اصلاح و آزمون شد | `mcp core/src/shahab_mcp_core/server.py`, `adapter.py`, `contracts.py`; `test_neutral_contract_is_injected_without_changing_bank_contract` و `test_generated_project_is_independent_and_runs_stdio`; Core: ۳۳/۳۳. | این جداسازی، مجوز استفاده یا یکپارچه‌سازی در پروژه اصلی شهاب نیست.

## اجرای نهایی

- Tourism wheel نسخهٔ `0.2.7` ساخته و در `.venv` مستقل نصب شد؛ `pip check` خروجی `No broken requirements found` داد.
- SHA-256 wheel: `108ac0df7fa54e752591084795fc45db0f168f7dfd8c077bbaf8a22a73f55ae4`.
- Tourism regression: **۳۷/۳۷**، log خام `reports/tourism_regression_20261201_027.txt`.
- Core regression: **۳۳/۳۳** در اجرای همین نشست؛ کد Core در این ادامه تغییر نکرد.
- MCP SDK/STDIO، TLS verify فعال، بدون ورود و Write: ثبت ۱۵ ابزار، ۳ جزئیات زندهٔ تسهیلات، جست‌وجوی زندهٔ محدود، تماس زنده و فهرست حساب/سپرده؛ شواهد در `reports/g03_installed_wheel_026_online_acceptance.json`, `g03_installed_wheel_027_targeted_online.json`, `g03_installed_wheel_027_contact_online.json`.
- دادهٔ زندهٔ آنلاین با snapshot/آزمون مصنوعی یکسان تلقی نشده است. صفحات مرورشده فقط URLهای پیکربندی‌شده یا از قبل مشاهده‌شده‌اند؛ crawler، پیمایش بازگشتی، login، POST و عملیات بانکی انجام نشده است.

## باقی‌مانده‌های مجاز/عملیاتی

1. شعب: GET هدفمند در اجرای نهایی timeout شد؛ POST-only بودن فرم طبق شاهد ذخیره‌شده برقرار است، پس ابزار همچنان unsupported/blocked می‌ماند.
2. PDFهای فرم: متن native دارای glyphهای رمزگشایی‌نشده بود و به‌درستی به کاربر/نمایه داده نشد؛ OCR اضافه یا اجرا نشد.
3. RSS رسمی: GET پاسخ 200 و XML معتبر دارد، اما در این نمونه آیتم قابل‌نمایش مشاهده نشد.
4. صفحهٔ تماس شامل تصویر نیز هست؛ خود تصویر hash شد، ولی شماره از تصویر OCR نشد. شماره‌های مورد انتظار از متن صفحهٔ تماس رسمی استخراج شدند.
5. sitemap و navigation کامل نیستند؛ برای رعایت منع crawler، پوشش کامل سایت ادعا نمی‌شود.
