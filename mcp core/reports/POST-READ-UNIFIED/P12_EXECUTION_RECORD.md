<div dir="rtl">

# رسید اجرای P12

**شاخه:** `mission/p12-session-cookie-form-browser`  
**پایهٔ واقعی:** `b1fdf97ecab36aa0a106ba61d1b510ed1a27cf77` (رأس PR22 پس از ادغام PR30)  
**حالت کاری:** PR مستقل و draft؛ بدون ترافیک بانکی زنده. این رسید تا تکمیل CI فقط منشأ و دامنه را ثبت می‌کند.

## یافته‌های مبنا

رجیستر در پایه با blob `4683f660bf43a242ba237d542e2d765b878a9926` است و وضعیت خود را `SECOND_PASS_REGISTER_NOT_ACCEPTANCE` اعلام می‌کند. R01–R12 همگی `OPEN_PENDING_DETAILED_REVIEW` هستند؛ entrypoint یا آزمون مرتبط به‌تنهایی بستن requirement نیست. مقادیر residual جاری:

| finding | شاهد موجود و محدودهٔ این اجرا | وضعیت |
|---|---|---|
| R01 | آزمون‌های cookie policy و fixture موجود؛ تکرار عین `HttpOnly` با تعارض A10 نیازمند Q07/Q02 است. | `BLOCKED` برای همین رفتار؛ باقی بررسی ادامه دارد. |
| R02 | grammar نام wire، slotهای approved و peer loopback؛ پوشش کامل ترکیب نام/اندازه و Host باز است. | `GAP` |
| R03 | quoted/empty و marker lifecycle در مسیر جاری؛ redaction/lifecycle/budget coverage کامل احراز نشده. | `GAP` |
| R04 | Path resolve و wire comparison موجود؛ cross-feature canonicalization کامل احراز نشده. | `GAP` |
| R05 | token version/binding tests موجود؛ byte/character و schemaهای دیگر بازند. | `GAP` |
| R06 | آزمون‌های XML declaration/BOM و رد DTD موجود؛ همهٔ charset pathهای محصول پوشش داده نشده‌اند. | `GAP` |
| R07 | static successful controls و submitter/disabled scope آزموده می‌شوند؛ differential کامل مرورگر/DOM تأمین نشده. | `GAP` |
| R08 | آزمون‌های boundary موجود؛ هیچ سقف جدیدی تعریف نمی‌شود و منابع P08 دست‌نخورده می‌مانند. | `GAP` |
| R09 | legacy/extension tests موجود؛ differential کامل extension/partition ناتمام است. | `GAP` |
| R10 | `observed-v1` و I01/I02 با peer loopback قابل بازپخش‌اند؛ ضرورت هر cookie نگه‌داشته‌شده هنوز اثبات نشده. | `GAP` |
| R11 | HAR ordered params موجود؛ partial-only/missing/empty oracle کامل باز است. | `GAP` |
| R12 | error/diagnostics tests موجود؛ challenge/errorهای واقعی و decoded-paths پوشش کامل ندارند. | `GAP` |

## اجرای هدفمند

Workflow ساخته شده در همین شاخه wheel را روی Python 3.12 نصب می‌کند و تنها مجموعهٔ cookie/form/XML/observed-v1 و probeهای مرتبط را در Windows و Linux اجرا می‌کند. نتیجه و لینک raw jobها پس از پایان اجرا به همین رسید و فیلد P12 رجیستر اصلی افزوده خواهند شد. این سند نتیجهٔ آزمون محسوب نمی‌شود.

</div>
