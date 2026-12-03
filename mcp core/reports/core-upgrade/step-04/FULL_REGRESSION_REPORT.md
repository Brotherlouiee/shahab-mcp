# گزارش رگرسیون کامل

- فرمان: `/tmp/shahab-step04-venv/bin/python -B -m pytest -q "mcp core/tests"`
- نتیجه نهایی: ۷۱ passed، صفر failed، صفر skipped، ۱۶ زیرآزمون؛ زمان suite برابر ۷٫۴۹ ثانیه. خروجی در `artifacts/full_test_output.txt`. یک تلاش مقدماتی با مفسر بیرون venv اجرا شد و به‌علت نبود pytest/ناهماهنگی origin نصب شکست خورد؛ آزمون با همان venv نصب‌شده اصلاح و یک‌بار کامل اجرا شد، نتیجه نهایی فوق است.
- نصب lock در Python 3.12.16/Linux و `pip check`: موفق؛ `pywin32==312` به‌علت marker ویندوز روی Linux نصب نمی‌شود.
- Wheel ساخته‌شده نصب و با metadata/runtime/path/RECORD بررسی شد.
- پروژه آزمایشی از قالب تولید شد، مستقل نصب شد و Wheel ساخت؛ وضعیت پذیرش `PASS_OFFLINE_ONLY`. دو شروع سرور مستقل و ابزارهای MCP با شناسه‌های همان run، restart، فارسی و جداسازی وضعیت بررسی شدند.
- آزمون افزوده `test_step04_all_tools_stdio.py`: همه ۱۵ ابزار با SDK/STDIO در دو راه‌اندازی واقعی و ۱۶ فراخوانی در هر راه‌اندازی؛ داده‌ها مصنوعی/replay هستند، نه زنده.
- قرارداد ۱۵ ابزار در `artifacts/tool_contract_comparison.json`: نام‌ها و input schema بدون تغییر؛ فیلد پاسخ `responded_at` افزایشی؛ freshness مقدار `mixed` را می‌پذیرد.
- کنترل منفی امنیتی آزمون‌های موجود و assertions transport اجرا شدند؛ هیچ درخواست بانکی واقعی، POST یا crawl انجام نشد.
- Windows واقعی، پذیرش ۲۰ سؤال گردشگری، تست زنده و سازگاری کامل با پروژه‌های قدیمی بانک اجرا نشدند.

- GitHub Actions برای commit نهایی workflow run برنگرداند؛ CI سبز ادعا نمی‌شود.
