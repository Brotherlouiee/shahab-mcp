# گزارش رگرسیون کامل

- فرمان: `/tmp/shahab-step04-venv/bin/python -B -m pytest -q "mcp core/tests"`
- نتیجه نهایی: ۷۳ passed، صفر failed، صفر skipped، ۱۶ زیرآزمون؛ زمان suite برابر ۷٫۵۸ ثانیه. خروجی در `artifacts/full_test_output.txt`. یک تلاش مقدماتی با مفسر بیرون venv اجرا شد و به‌علت نبود pytest/ناهماهنگی origin نصب شکست خورد؛ آزمون با همان venv نصب‌شده اصلاح و یک‌بار کامل اجرا شد، نتیجه نهایی فوق است.
- نصب lock در Python 3.12.16/Linux و `pip check`: موفق؛ `pywin32==312` به‌علت marker ویندوز روی Linux نصب نمی‌شود.
- Wheel ساخته‌شده نصب و با metadata/runtime/path/RECORD بررسی شد.
- پروژه آزمایشی از قالب تولید شد، مستقل نصب شد و Wheel ساخت؛ وضعیت پذیرش `PASS_OFFLINE_ONLY`. دو شروع سرور مستقل و ابزارهای MCP با شناسه‌های همان run، restart، فارسی و جداسازی وضعیت بررسی شدند.
- آزمون افزوده `test_step04_all_tools_stdio.py`: همه ۱۵ ابزار با SDK/STDIO در دو راه‌اندازی واقعی و ۱۶ فراخوانی در هر راه‌اندازی؛ داده‌ها مصنوعی/replay هستند، نه زنده.
- قرارداد ۱۵ ابزار در `artifacts/tool_contract_comparison.json`: نام‌ها و input schema بدون تغییر؛ فیلد پاسخ `responded_at` افزایشی؛ freshness مقدار `mixed` را می‌پذیرد.
- کنترل منفی امنیتی آزمون‌های موجود و assertions transport اجرا شدند؛ هیچ درخواست بانکی واقعی، POST یا crawl انجام نشد.
- آزمون ۲۰ سؤال گردشگری، تست زنده بانک و سازگاری کامل read-only پروژه‌های قدیمی اجرا نشدند.

- آخرین CI در زمان گزارش اولیه هنوز اجرا نشده بود؛ پس از آن، Windows run روی HEAD `eee51ce0b723dfb4cd960d06d159167f345c85e2` به شناسهٔ `47295043141` رسید و موفق شد؛ آزمون کامل Linux نیز در checkout تمیز دوباره اجرا شد: ۷۳ passed، ۱۶ زیرآزمون، صفر شکست/رد، ۸٫۳۱ ثانیه.

## Windows runner — اجرا و رفع نقص

- GitHub Actions run اول (commit `acdd5949249436684974aec20aa9a3c790b0b6b6`) نصب lock، نصب Wheel و verifier را موفق گذراند؛ suite ویندوز ۶۹ موفق و ۲ ناموفق داشت.
- شکست اول: `test_relation_witness_updates_from_registry_instances_are_not_lost_in_process` — دو شاهد به‌علت اتکای refresh رجیستری به `mtime_ns` از دست می‌رفتند. اصلاح: پیش از هر عملیات، payload پایدار با state حافظه مقایسه می‌شود؛ آزمون deterministic timestamp collision افزوده شد.
- شکست دوم: `test_real_stdio_capture_with_persian_replay` — alias کوتاه/بلند مسیر venv در Windows باعث رد منشأ import می‌شد. اصلاح: کنترل ancestor با `os.path.samefile` و آزمون مسیر مثبت/منفی افزوده شد.
- اجرای نهایی با venv مستقل: Python 3.12.10، نصب lock، `pip check`، نصب Wheel، verifier و suite کامل موفق؛ ۷۳ passed، صفر failed/skipped و ۱۶ زیرآزمون. زمان suite: ۱۷٫۹۷ ثانیه. شاهد خام ساختاریافته: `artifacts/windows_regression_result.json`; [run](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/47167830601).


## تکمیل نهایی روی HEAD پس از ثبت اولیهٔ گزارش

- Linux Python 3.12.16، exact lock، candidate wheel، `pip check`، `verify_wheel.py` و suite کامل: PASS؛ ۷۳ passed، ۰ failed/skipped، ۱۶ زیرآزمون؛ ۸٫۳۱ ثانیه. شواهد این closure در `../final-closure/artifacts/` است.
- Windows Actions run `47295043141` برای HEAD `eee51ce0b723dfb4cd960d06d159167f345c85e2`: تمام گام‌ها success؛ از log: ۷۳ passed، ۱۶ زیرآزمون، صفر شکست/skip؛ ۱۳٫۹۶ ثانیه.
- اختلاف HEAD نسبت به نسخهٔ کد آزموده‌شده فقط در گراف/Manifest و مستندات بود؛ این closure نیز فقط گزارش‌ها را تغییر می‌دهد و کد/بسته را تغییر نمی‌دهد.
