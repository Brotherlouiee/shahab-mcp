# P15 — GraphQL و batch

## نتیجه

**PARTIAL** — مسیرهای مشخص Host-approved آزموده شده‌اند، اما چهار شکاف دامنه‌ای هنوز کامل بسته نشده‌اند: تحویل patch به مصرف‌کننده، پوشش OData multipart/dependency/change-set، و شاهد peer مستقل. آزمون‌های موفق موجود فقط زیرمجموعهٔ فعلی را ثابت می‌کنند.

## اصلاح‌های انجام‌شده

| شکاف | اصلاح و شاهد |
|---|---|
| GraphQL schema و batch | اعتبارسنجی schema، operation، fragment و نوع متغیرها پیش از dispatch؛ آزمون batch دو عضوی با پاسخ جزئی/خطای عضو و correlation ترتیبی؛ batch دارای mutation یا متغیر نامعتبر پیش از dispatch رد می‌شود. |
| GraphQL incremental | آزمون multipart روی پاسخ HTTP جریانی؛ آزمون کنترل‌شده ثابت می‌کند بخش نخست پیش از دریافت قطعهٔ بعدی transport parse شده است. آزمون‌های terminal، خطا، gap، overlap و مسیر هم اجرا می‌شوند. |
| JSON-RPC notification-only | درخواست اعلان مجاز از Host تا پاسخ واقعی HTTP 204/205 بدون body و نتیجهٔ خالی مصرف‌کننده آزموده شد. پاسخ ساختگی 200/آرایه و اعلان تأییدنشده رد می‌شوند. |
| OData batch نسخه‌دار | مسیر JSON فقط با قرارداد و هدر OData-Version: 4.01 پذیرفته می‌شود؛ هدر مفقود/ناسازگار پیش از dispatch رد می‌شود. اعضای GET با correlation و partial error آزموده شدند. |

## مرزهای دقیق پشتیبانی

- GraphQL فقط از مسیر Host-approved JSON و queryهای خواندنی این آزمون‌ها پشتیبانی‌شده اعلام می‌شود. raw application/graphql، subscription و mutation در این نتیجه ادعا نمی‌شوند.
- GraphQL batch در این مسیر از ترتیب عضوها برای correlation استفاده می‌کند؛ fixture peer آزمون با پاسخ خطادار جزئی پوشش داده شد.
- بخش‌های multipart ورودی GraphQL زود parse می‌شوند، اما API جست‌وجو هنوز نتیجهٔ نهایی را پس از پایان پاسخ به مصرف‌کننده تحویل می‌دهد؛ تحویل event به event ادعا نمی‌شود.
- OData فقط JSON batch نسخهٔ 4.01 با اعضای GET پوشش داده شده است. OData multipart، dependency و atomicity/change-set ادعا نمی‌شوند.
- این شواهد peer خارجی بانکی یا ممیزی مستقل L3 نیستند؛ هیچ ترافیک بانکی زنده‌ای ارسال نشد.

## موارد هنوز باز

1. رابط جست‌وجو patchهای incremental را به مصرف‌کننده تحویل نمی‌دهد؛ تنها parse زودهنگام و نتیجهٔ نهایی را ثابت کرده‌ایم.
2. OData multipart و semantics مربوط به dependency و atomicity/change-set هنوز پیاده‌سازی و آزموده نشده‌اند.
3. fixtureهای HTTP محلی، peer مستقل یا interoperability واقعی را ثابت نمی‌کنند.
4. آزمون‌های منتخب جای پوشش کامل معیارهای رسمی و ممیزی L3 را نمی‌گیرند.

## معیارهای رسمی و وضعیت

| معیار | نتیجهٔ این اجرا | وضعیت |
|---|---|---|
| C02.1 | schema/operation/fragment/typed-variable validation در مسیر مجاز | PARTIAL |
| C02.3 | correlation ترتیبی، partial member error و رد mutation/ورودی نامعتبر پیش از dispatch | PARTIAL |
| C02.4 | multipart incremental parsing و کنترل terminal/error روی Host | PARTIAL |
| C03.2 | notification-only بدون پاسخ، با HTTP no-content واقعی | PARTIAL |
| C05.2 | OData JSON batch با version pin و اعضای GET | PARTIAL |

مقادیر hash معیارهای رسمی در رجیستر بدون تغییر باقی مانده‌اند. برچسب‌های بالا نتیجهٔ دامنهٔ آزموده‌شده‌اند، نه تغییر متن معیار یا denominator.

## اجرای wheel نصب‌شده

Workflow [51027822273](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/51027822273) روی commit آزموده‌شدهٔ 15a275ed44108cd5fb55b5d986ae6d0a3b03153b، wheel کاندید را روی Python 3.12 نصب کرد و هر ۱۴ آزمون هدفمند را در هر سیستم‌عامل گذراند.

| سیستم‌عامل | نتیجه | SHA-256 wheel | artifact ID | SHA-256 آرشیو artifact |
|---|---:|---|---:|---|
| Linux | 14/14 PASS | c275301c75c370848aab38c47da0d25ea10a36c72a02712f09b35e8e263b0e01 | 17533583921 | 17361c126ac70de8d89b67956ac9177df2940fe7de11573563b1b88b66892707 |
| Windows | 14/14 PASS | 698c0f47b1e9ab6ca454bbee1df8ac3343899e677f3f455f0eba2cab5b2a0e41 | 17534555389 | 5f28487ecabe7ae1b406202822443dc20b21bc07663203c7e28316509228ac99 |

این suite روی wheel نصب‌شده اجرا شد، نه import از checkout. آزمون‌ها از test_v2_protocol و test_r17_protocol_stream انتخاب شده‌اند؛ نتیجه به همان رفتارهای نام‌برده محدود است.

## مراجع

- [GraphQL Specification October 2021](https://spec.graphql.org/October2021/)
- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)
- [OASIS OData 4.01 Protocol](https://docs.oasis-open.org/odata/odata/v4.01/cs01/part1-protocol/odata-v4.01-cs01-part1-protocol.html) و [JSON Format](https://docs.oasis-open.org/odata/odata-json-format/v4.01/cs01/odata-json-format-v4.01-cs01.html)
