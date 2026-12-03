# گام سوم — گزارش مبنا C06/C08/C09

## مرجع و وضعیت اولیه

- مخزن: `Brotherlouiee/shahab-mcp`؛ شاخه مأموریت `mission/core-upgrade-c01-c09`؛ PR #4 باز، Draft و ادغام‌نشده.
- HEAD شاخه در GitHub: `f5aa81c7c0eaff121f237344e9b7ddfbb5be2dfd`؛ `main`: `7a0cefbf64c8efc424abf4c8c5c08c1c7fb84628`. مقایسه: ۱۱ commit جلو، صفر عقب.
- اسکیل `mcp core/.agents/skills/bank-mcp-builder/SKILL.md` نسخه ۸ از همان HEAD خوانده شد؛ SHA-256: `f5830367241114c989172e265d00ea987116b8d67fc232386f8db711860a2424`.
- PR #3، commit `9deeb027413c101370dd2460f5f7a26477cc1438` و `CORE_CHANGE_PROPOSALS.md` از همان commit خوانده شد؛ SHA-256 سند: `aba6eef06922b6ca0677a11562577e1dccff0da32c8cebefefc9834cdf148ad8`.
- گام ۱: گزارش ۵۵/۵۵ موفق، اما نصب lock کامل در Linux به `pywin32==312` بدون marker برخورد کرده است. گام ۲: ماتریس PASS، Wheel نامزد `0.2.5.dev2` با SHA-256 `61885eb469a701d30465e18d059e38a352f29c586025c5c959f082a59930c1ff`.
- Wheel پایدار ۰٫۲٫۴: SHA-256 واقعی `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`، مطابق مرجع.

## پیش‌فرض‌های قابل بازتولید

سه نقص C06/C08/C09 هنوز با اجرای مبنا بازتولید نشده‌اند؛ نتایج lookup، جست‌وجو، تازگی و resolver در ledger پس از اجرای محدود ثبت می‌شوند. کد، قرارداد ابزارها، Profile، رجیستری، Wheel پایدار و فایل‌های مهندسی پیش از آزمون baseline دست‌نخورده هستند.

## محیط و زمان

Python محلی: 3.12.16؛ سیستم‌عامل اجرایی Linux. فضای دیسک آزاد: حدود ۱۹ GiB. Timer wall شروع `2026-12-03T15:42:00.367017Z`؛ deadline اجرایی قراردادی `2026-12-03T17:12:00Z`؛ ۲۰ دقیقه برای آزمون نهایی و انتشار رزرو شد. اجرای Windows واقعی هنوز بررسی نشده است.
