# رگرسیون نهایی و وضعیت بسته

## اجرای Linux روی checkout تمیز

- مخزن از شاخهٔ `mission/core-upgrade-c01-c09` و HEAD `eee51ce0b723dfb4cd960d06d159167f345c85e2` دریافت شد.
- Python `3.12.16`, Linux x86_64؛ venv مستقل؛ ۳۷ pin قفل‌شده نصب؛ marker باعث حذف `pywin32==312` در Linux شد.
- Wheel پایدار `0.2.4` و نامزد `0.2.5.dev5` بررسی شدند؛ نامزد نصب، نسخه و import origin از site-packages کنترل شد؛ `pip check` و verifier هر دو موفق.
- `python -B -m pytest -q tests`: **۷۳ passed، ۰ failed، ۰ skipped، ۱۶ subtests**.
- شواهد محلی پالایش‌شده: `artifacts/linux_environment.txt`, `linux_wheel_verification.json`, `linux_full_suite.txt`.

## اجرای واقعی Windows در GitHub Actions

- Workflow run `47295043141` برای HEAD `eee51ce0b723dfb4cd960d06d159167f345c85e2`، Windows Server 2025، Python 3.12.10.
- نصب قفل، `pip check`، نصب candidate wheel، import origin، wheel verifier و full regression همگی success.
- از لاگ runner: **۷۳ passed، ۱۶ زیرآزمون، ۰ شکست/skip، ۱۳٫۹۶ ثانیه**. اجرای قبلی همین suite روی Windows نیز همین ۷۳+۱۶ را گزارش کرده بود.

## شمار آزمون‌ها و شکست‌های تاریخی

آخرین full suite در هر دو محیط ۷۳ موفق، صفر ناموفق و صفر ردشده داشت. زیرآزمون‌ها جداگانه ۱۶ موفق بودند. دو شکست اولیهٔ Windows در گزارش `step-04/artifacts/windows_regression_result.json` حفظ شده‌اند: ابتدا رقابت refresh رجیستری و سپس اجرای runner با interpreter غیرایزوله. هر دو علت اصلاح شدند؛ هیچ assertion حذف یا تضعیف نشد.

نسخهٔ پایدار Core `0.2.4` با SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db` دست‌نخورده است. آخرین تغییرات از commit کد نامزد صرفاً مستندات/Manifest بودند؛ آزمون نهایی Windows روی همان HEAD فعلی انجام شده است.

آزمون زندهٔ بانک، Windows محلی مالک، و آزمون پذیرش ۲۰سؤالی بانک در این مأموریت اجرا نشدند. آزمون گردشگری فقط آفلاین و روی کپی موقت انجام شد.
