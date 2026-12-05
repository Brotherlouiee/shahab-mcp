# پالایش انتشار عمومی PR2

در بازبینی پیش از انتشار، مسیر کوتاه محلی ویندوز حاوی شناسه کاربری دستگاه در شش فایل گزارش/شاهد جایگزین شد:

- `advanced-analysis/JAVASCRIPT_ANALYSIS.json`
- `advanced-analysis/UNRESOLVED_ITEMS.md`
- `advanced-analysis/ADVANCED_REA_ANALYSIS.md`
- `advanced-analysis/REA_VALUE_COMPARISON.md`
- `advanced-analysis/execution_ledger.jsonl`
- `advanced-analysis/EVIDENCE_INDEX.json`

مقدار جایگزین `[LOCAL_USER_PATH_REDACTED]` است. علت ثبت‌شده، کد Win32 5، شناسه شاهد، تعداد فایل‌های فهرست‌شده/تحلیل‌شده و نتیجه partial بدون تغییر مانده‌اند. هش شاهد خام خارجی در Evidence Index حفظ شده؛ خود شاهد خام خارج از PR2 است و منتشر نشده است. این پالایش، مسیر میزبان را حذف می‌کند و ادعای اجرای موفق یا شکست را تغییر نمی‌دهد.
