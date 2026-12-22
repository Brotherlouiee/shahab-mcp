# P15 — GraphQL و batch

## نتیجه

**PASS_WITHIN_SCOPE** — شکاف‌های مأموریت P15 در مسیرهای مصوب بسته شدند. پنج ردیف رسمی مرتبط در همین دامنه شواهد اجرایی دارند. این نتیجه پذیرش کل برنامه یا ممیزی مستقل L3 را اعلام نمی‌کند.

## اصلاح‌های تکمیل‌شده

| شکاف | پیاده‌سازی و شاهد |
|---|---|
| تحویل GraphQL incremental | مصرف‌کننده از طریق مسیر Host مجاز، رخدادهای initial و patch را پیش از EOF دریافت می‌کند. رخداد complete فقط بعد از پایان معتبر جریان منتشر می‌شود؛ خطای transport، cancellation، مسیر نامعتبر یا terminal ناقص به complete منتهی نمی‌شود. |
| OData 4.01 multipart | درخواست‌های read-only GET با Content-ID یکتا و boundary معتبر پردازش می‌شوند. پاسخ‌ها بدون وابستگی به ترتیب با Content-ID هم‌بسته می‌شوند؛ پاسخ عضو ناموفق نتیجهٔ partial می‌دهد. هدر OData-Version و نوع پاسخ بررسی می‌شوند. change set تو‌در‌تو که خارج از پروفایل امن GET است، پیش از dispatch رد می‌شود. |
| مرجع مستقل | مرجع GraphQL مستقل و نسخه‌ثابت graphql-js 16.11.0 با lockfile در workflow نصب و اجرا شد. fixtureهای OData 4.01 بر مبنای مرجع OASIS بررسی شدند. این منابع test-only هستند و وارد runtime محصول نشده‌اند. |
| wheel نصب‌شده | wheel نهایی روی Python 3.12 در Windows و Linux ساخته و نصب شد؛ آزمون‌ها از import نصب‌شده اجرا شدند. هر دو سیستم‌عامل 16/16 آزمون هدفمند را گذراندند. |

## مرز دامنه

- GraphQL فقط برای مسیرهای query و batch تأییدشدهٔ Host در این مأموریت ادعا می‌شود.
- OData multipart به batch مستقل GET محدود است. change set و عملیات تغییردهنده رد می‌شوند؛ پشتیبانی عمومی از تراکنش، atomicity یا dependency ادعا نمی‌شود.
- آزمون‌ها از fixtureها و مرجع مستقل استفاده می‌کنند؛ ترافیک بانکی زنده ارسال نشده است.
- وضعیت PASS_WITHIN_SCOPE برای P15 است و به معنای پذیرش کلی رجیستر یا تکمیل ممیزی L3 نیست.

## معیارهای رسمی مرتبط

| معیار | نتیجه |
|---|---|
| C02.1 | PASS_WITHIN_SCOPE — اعتبارسنجی GraphQL و بررسی با مرجع مستقل نسخه‌ثابت |
| C02.3 | PASS_WITHIN_SCOPE — correlation دسته‌ای، خطای جزئی عضو و رد ورودی خارج از مسیر مجاز |
| C02.4 | PASS_WITHIN_SCOPE — تحویل incremental به مصرف‌کننده و جلوگیری از اعلام موفقیت برای جریان ناقص |
| C03.2 | PASS_WITHIN_SCOPE — اعلان مجاز با پاسخ واقعی no-content و بدون پاسخ ساختگی |
| C05.2 | PASS_WITHIN_SCOPE — OData 4.01 multipart GET، Content-ID، ترتیب پاسخ، خطا و رد change set خارج از پروفایل |

هش‌ها و denominator رسمی تغییری نکرده‌اند. ارجاعات ردیف‌ها و شواهد در رجیستر حفظ شده‌اند.

## شواهد اجرای نهایی

Workflow: [POST P15 GraphQL and batch evidence #82](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/51101084146)  
Commit آزموده‌شده: `a17465fc7368a2a50bd4232636be0a9ad341bb3a`  
Python: 3.12؛ نتیجه: 16/16 آزمون PASS در هر سیستم‌عامل، به‌علاوهٔ اجرای موفق مرجع مستقل GraphQL.

| سیستم‌عامل | SHA-256 wheel | artifact ID | SHA-256 آرشیو artifact |
|---|---|---:|---|
| Linux | `7adb73d3f1c69c860a173ba60596cf73f3812dad2bd8b43c97f30250539cdd05` | 17564866721 | `2654d6cd7d0198528e5c01c33001b99c25e56beead3b423b31b623603a3360c2` |
| Windows | `e0f4022795edd06037ae2bc65648785da6db425f90a68ad4218b5d95d99ffcd4` | 17564617158 | `7fea0d95c61be78d12238c8668f004b7ef717e2ce18abdf298c792884fc62bac` |

آزمون‌های نصب‌شده از `test_v2_protocol` و `test_r17_protocol_stream` اجرا شدند. workflow برای هر دو سیستم‌عامل manifest و wheel را در artifactهای فوق منتشر کرد.

## مراجع

- [GraphQL Specification October 2021](https://spec.graphql.org/October2021/)
- [graphql-js 16.11.0](https://www.npmjs.com/package/graphql/v/16.11.0) — مرجع مستقل test-only
- [OASIS OData 4.01 Protocol](https://docs.oasis-open.org/odata/odata/v4.01/odata-v4.01-part1-protocol.html)
- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)
