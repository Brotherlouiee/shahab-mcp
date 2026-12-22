# P15 — GraphQL و batch

## نتیجه

**PARTIAL** — مسیرهای موجود و آزمون‌های قابل‌بازاستفاده در wheel نصب‌شده بررسی شدند. این اجرا پذیرش C02.1، C02.3، C02.4، C03.2 یا C05.2 را ارتقا نمی‌دهد. هیچ تغییر محصول، معیار، نسخهٔ قرارداد یا denominator انجام نشده است.

## دامنهٔ مصوب

بر اساس Q26 و work clusters رجیستر:

- **GraphQL — C02.1/C02.3/C02.4:** انتخاب operation و داده‌های متغیر، batch و correlation، و incremental/defer/stream.
- **JSON-RPC 2 — C03.2:** notification-only بدون پاسخ، با حفظ روش‌های مجاز و correlation درخواست‌های دارای شناسه.
- **OData batch — C05.2:** نسخه و فرمت‌های مجاز، correlation اعضا، effect، هزینه و رفتار خطا.

دامنهٔ GraphQL به graphql، jsonrpc-batch و odata-batch در p07.work_clusters محدود است. HTTP multipart عمومی به‌تنهایی شاهد پشتیبانی OData نیست؛ JSON-RPC هم جای oracle مخصوص GraphQL batch را نمی‌گیرد.

## Crosswalk و حدود فعلی

| ردیف | شواهد موجود | شکاف باقی‌مانده |
|---|---|---|
| C02.1 GraphQL AST | کد، operation و persisted query را به سند مصوب مقید می‌کند؛ ۱۲ آزمون موجود در دو OS اجرا شد. | قرارداد و oracle نسخه‌دار برای raw media/typed variables/fragments در variantهای واقعاً مجاز احراز نشده؛ معیار اصلی همچنان UNCHANGED_NOT_PASS. |
| C02.3 GraphQL batch | لیست درخواست‌ها و پاسخ‌های هم‌اندازه، پاسخ ناقص و خطاهای عضو در آزمون‌های موجود دیده می‌شوند. | peer/SDK مستقلِ GraphQL batch، correlation و رد batch ترکیبیِ دارای write با شاهد مستقل نداریم. ترتیب JSON-RPC یا تست واحد محصول جایگزین این شاهد نیست. |
| C02.4 incremental GraphQL | path-v2، defer/stream، ترتیب جابه‌جا، خطا، gap/overlap/path و multipart روی Host در آزمون‌های موجود پوشش دارند. | peer/schema مستقل و شاهد end-to-end برای اولین patch پیش از EOF، cancel و terminal/error در دامنهٔ GraphQL ثبت نشده است. شاهد محدود P09 فقط رفتار مشخص transport را پوشش می‌دهد. |
| C03.2 JSON-RPC 2 | mixed request/notification، correlation شناسه‌های رشته‌ای/عددی و dispatch واحد آزمون شده‌اند. | ورودی notification-only هم‌اکنون رد می‌شود؛ مسیر پاسخ تهیِ مجاز با HTTP 204/205 و خروجی خالی به‌طور end-to-end پیاده‌سازی/اثبات نشده است. شناسهٔ null را مجاز فرض نکن. |
| C05.2 OData batch | قالب JSON با اعضای GET و correlation/خطا؛ آزمون موجود HTTP multipart اعضای دقیق و اثر مجاز را جداگانه می‌آزماید. | نسخه/فرمت OData در قرارداد محصول، oracle مستقل JSON و multipart، هزینهٔ هر عضو و semantics dependency/change-set/partial-error به‌طور کامل pin و ثابت نشده‌اند. |

## اجرای wheel نصب‌شده

Workflow 51018684969 روی commit آزموده‌شدهٔ 3d62aeecf602b8a21a8d83b00d479b984b98c720، ۱۲ آزمون موجود و هدفمند را روی هر wheel نصب‌شده اجرا کرد:

| سیستم‌عامل | نتیجه | SHA-256 wheel | artifact | SHA-256 آرشیو artifact |
|---|---:|---|---:|---|
| Linux / Python 3.12 | 12/12 PASS | e3ec7ae271c2d9d020714f5972a9cef7b07fdaaff947a4a2c09dcb7ce296b5a4 | 17529858112 | eedda0dcff89758e54898afa8eb2c36cea892399115bc6668edfa8770c5773f2 |
| Windows / Python 3.12 | 12/12 PASS | 46485c1f76ff5ffec03d635100e87748367702f95527a1c48791454467489a3c | 17530486627 | 2cf7aecc41d598308bcda1620548a2cf8952d792598aed85e5d3fcd58a7f55d8 |

آزمون‌ها از test_v2_protocol و test_r17_protocol_stream انتخاب شدند. این suite فقط behaviorهای نام‌برده را احراز می‌کند؛ ۱۲/۱۲ به معنی بسته‌شدن ردیف‌های معیار یا کل پروتکل‌ها نیست. تغییر محصول یا آزمون محصول انجام نشد و هیچ ترافیک بانکی زنده‌ای ارسال نشد.

## مراجع و محدودیت ادعا

- [GraphQL Specification October 2021](https://spec.graphql.org/October2021/)
- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)
- [OASIS OData 4.01 Protocol](https://docs.oasis-open.org/odata/odata/v4.01/cs01/part1-protocol/odata-v4.01-cs01-part1-protocol.html) و [JSON Format](https://docs.oasis-open.org/odata/odata-json-format/v4.01/cs01/odata-json-format-v4.01-cs01.html)

این مراجع برای تعیین semantics پایه‌اند؛ به‌خودی‌خود نسخهٔ موردپشتیبانی محصول، oracle مستقل برای اجرای آن، یا قبولی معیار را ثابت نمی‌کنند. هیچ dependency یا نسخهٔ پروتکل تازه‌ای به محصول تحمیل نشده است.

## نتیجهٔ عملی

P15 در مرز شواهد فعلی PARTIAL است. برای رفع C03.2 یک اصلاح محدود در مسیر notification-only و آزمون no-content لازم است؛ C02.1/C02.3/C02.4 و C05.2 برای بسته‌شدن کامل خود به schema/peer یا trace مستقلِ نسخه‌دار و scope محصولِ قابل‌انتساب نیاز دارند. معیارها و hashهای رسمی و denominator دست‌نخورده‌اند.