# گزارش اجرای آزمون — گام ۰۳

## محیط نامزد

- سیستم‌عامل: Linux x86_64؛ Python `3.12.16`؛ نصب در venv تمیز با پین‌های `requirements.lock`.
- نسخه نصب‌شده: `shahab-mcp-core 0.2.5.dev3`؛ مسیر import از `/tmp/shahab-step03-clean-venv/lib/python3.12/site-packages/shahab_mcp_core/__init__.py`.
- `pip check`: موفق، بدون وابستگی شکسته. تطبیق نسخه‌های lock در پذیرش پروژهٔ تولیدشده: صفر مغایرت.
- آزمون کامل Wheel نصب‌شده: **۷۰ موفق، ۰ ناموفق، ۰ skip**؛ زمان نهایی ثبت‌شده ۶٫۶۶۵ ثانیه. لاگ کامل و JSON خلاصه در `artifacts/full_test_output.txt` و `artifacts/final_test_result.json`.
- Wheel نامزد: `0.2.5.dev3`، ۴۲٬۱۹۵ بایت، SHA-256 `0e9665820db3cad208818485f2c29484911897dbd80f57db334ef4aeda4b5afa`.
- Wheel پایدار: `0.2.4`، ۳۱٬۳۰۴ بایت، SHA-256 مورد انتظار و واقعی برابر `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`.

## آزمون پروژهٔ بانکی مصنوعی

`verify_generated_project.py` در کپی اجرایی مسیر دارای فاصله و با قفل دقیق اجرا شد. پروژه در venv جدا نصب شد؛ `pip check` و مسیرهای import مستقل موفق بودند. MCP SDK/STDIO دقیقاً ۱۵ ابزار را ثبت کرد. سه فراخوانی زنجیره‌ای خدمات، جزئیات و جست‌وجوی فارسی موفق بود؛ Restart شناسه و دادهٔ ثبت‌شده را بازیابی کرد؛ جداسازی وضعیت تأیید شد. ابزارهای بدون Profile و منبع واقعی `not_supported` باقی ماندند. نتیجه `PASS_OFFLINE_ONLY` است؛ این دادهٔ مصنوعی بازیابی بانک واقعی نیست. شواهد کامل در `artifacts/generated_project_acceptance.json` است.

آزمون جداگانه، ساخت Wheel با مسیر ورودی و خروجی نسبیِ دارای فاصله و import با `python -I` را گذراند؛ شواهد در `artifacts/path_compatibility_probe.json`.

## آزمون‌های هدفمند جدید

شش آزمون C06/C08: نرمال‌سازیِ جست‌وجو بدون بازنویسی متن parser، رتبه‌بندی و provenance، عدم fetch، عدم جست‌وجوی بدنهٔ سند صرفاً کشف‌شده، cache hit/TTL/time، timestamp نامعتبر و آینده، aggregate مختلط، خطای یک منبع در کنار موفقیت دیگری، RSS خالی و بدون پیکربندی. همه در همان ۷۰ آزمون کامل اجرا شدند.

## محدودیت اجرایی

محیط Windows واقعی در دسترس نبود؛ بنابراین نصب pywin32 و اجرای SDK روی Windows اجرا نشدند. هیچ درخواست زنده به بانک ارسال نشد؛ این گام fixture/MockTransport و replay را به‌کار برد.
