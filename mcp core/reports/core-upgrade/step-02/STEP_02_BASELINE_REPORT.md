# گزارش مبنای گام دوم

- مخزن/شاخه: `Brotherlouiee/shahab-mcp`, `mission/core-upgrade-c01-c09`؛ PR #4 باز، Draft، مقصد `main`.
- HEAD گام قبل: `9091881e491f6a3625c5f18242978035f646b734`؛ درخت با سر شاخه GitHub پیش از کار برابر بود. مبنای `main`: `7a0cefbf64c8efc424abf4c8c5c08c1c7fb84628`.
- گزارش ممیزی PR3 از همان commit خواسته‌شده خوانده شد: `9deeb027413c101370dd2460f5f7a26477cc1438`; مسیر `Gardeshgari-MCP/reports/independent-remediation/CORE_CHANGE_PROPOSALS.md`; blob `a200bee9c59149f05cbd5d831b1c6935e4380be6`.
- رگرسیون مبنا: 55/55 آزمون موفق.
- Wheel پایدار v0.2.4: SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`.
- بازتولید نقص: محتوای header/footer و navigation وارد `read_page`/`service_details` شد؛ سند مسیر CMS بی‌پسوند پیدا نشد؛ `documents(service_id)` برابر `not_supported` بود؛ سامانه‌های دیجیتال همیشه خالی برمی‌گشتند.
- گزارش گام اول ماتریس پذیرش مستقل ندارد؛ این کاستی در سند گام دوم ثبت شد و برای گام قبل ماتریس جعلی ساخته نشد.
- محیط: Linux، Python 3.12.16؛ آزمایش فقط با fixture و `httpx.MockTransport` انجام شد؛ هیچ درخواست زنده به بانک ارسال نشد.
