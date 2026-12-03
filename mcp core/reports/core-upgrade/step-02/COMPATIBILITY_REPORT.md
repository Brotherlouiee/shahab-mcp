# گزارش سازگاری

- 15 قرارداد ابزار موجود، schema و envelope پاسخ تغییر نکرده‌اند؛ آزمون فهرست SDK همچنان دقیقاً 15 ابزار را می‌بیند.
- Profileهای قدیمی بدون `content_extraction` و `banking.document_discovery_rules` / `digital_system_rules` معتبرند. Registry v1/v2 و هویت bank-scoped بدون تغییر طرح پایگاه داده استفاده می‌شوند.
- روابط مورد استفاده همان شناسه‌های C03 هستند: `service_has_document` و `service_uses_system`.
- Wheel مرجع v0.2.4 دست‌نخورده، SHA-256 برابر مرجع.
- نامزد `0.2.5.dev2` در Wheel مستقل ساخته و در محیط مجازی جدا نصب شد. همه وابستگی‌های قفل‌شده به‌جز `pywin32==312` دقیقاً نصب شدند؛ مورد استثنا Windows-only است. `pip check`: `No broken requirements found`؛ نسخه و مسیر import از venv نامزد کنترل شدند.
- آزمون acceptance در venv نامزد، پس از نصب wheel نامزد، تمام 62 آزمون را گذراند؛ قرارداد اجرای اسکریپت کاملاً جدا با اجرای زنده STDIO برای بانک انجام نشد.
- تغییر محدود در آزمون workflow، پوشه artifacts گام دوم را برای کشف Wheel نامزد اضافه می‌کند؛ Wheel پایدار همچنان تنها wheel در `dist/` باقی مانده است.
