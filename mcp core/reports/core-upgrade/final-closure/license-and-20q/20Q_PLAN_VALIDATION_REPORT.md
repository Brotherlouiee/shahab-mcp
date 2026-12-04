# گزارش کنترل آفلاین طرح آزمون ۲۰سؤالی

**وضعیت: OFFLINE_STRUCTURE_VALID**. این گزارش فقط ساختار plan را با fixture مصنوعی بررسی می‌کند؛ هیچ سرور MCP بانک، Profile، اتصال شبکه یا امتیاز پذیرشی اجرا نشده است.

- SHA-256 طرح: `63b010f64cfb232f53aeb9616b006eee00731b30212b04a8e3156f4bc16b83f2`
- سؤال: 20، توزیع: `{"accounts_deposits": 4, "loans": 6, "digital": 3, "contact_branches": 2, "docs_search": 2, "news": 2, "combined": 1}`
- فراخوانی یکتا: 42 از سقف ۲۰۰؛ ابزارهای پوشش‌داده‌شده: 15/۱۵.
- ارجاع‌های `$ref`: 24؛ تاریخ‌های نسبی: 6.
- runner: accepted synthetic schema; no capture invoked.
- نمونهٔ ساختگی فقط IDهای `SYNTH_*` را مصرف کرد؛ امتیازدهی مصنوعی اجرا نشد.

## نتایج کنترل

- PASS — 20 ordered questions
- PASS — family distribution exact
- PASS — 42 unique calls / within 200
- PASS — all 15 runner tools covered
- PASS — question coverage complete
- PASS — 600 second budget
- PASS — all refs target earlier keys and resolve with synthetic fixture
- PASS — relative date offsets valid
- PASS — no hard-coded bank IDs in arguments
- PASS — local paths intentionally unresolved until approval
- PASS — draft remains unapproved
- PASS — runner synthetic schema validation
- PASS — score arithmetic contract 20x5x0..2 = 200
- PASS — 37 lock packages and expected direct/transitive
- PASS — license artifact hashes consistent

## محدودیت‌های اعتبارسنجی

- synthetic output shape validates reference syntax/resolution, not actual bank responses
- first-item refs may be absent in real results; runner will record skipped dependent calls; human scoring must treat them as incomplete
- Profile snapshot lacks branches/rss route configuration; tool coverage does not establish source availability
- Core runner requires owner approval and valid absolute project/profile/python paths before capture

امتیاز واقعی `NOT_MEASURED` و اجرای زنده `NOT_RUN` است. اجرای نهایی فقط بعد از تصویب مالک و تعیین مسیرهای محلی مجاز خواهد بود.
