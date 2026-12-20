<div dir="rtl">

# اتصال خصوصی شهاب به اجرای مشترک چندبانکی

در پروفایل اختصاصی Shahab Launcher، فرایند فرزند STDIO باید همان اجرای مشترک باشد. پیش از اتصال، دسترسی تونل را به کاربر و میزبان مجاز محدود کنید. اجرای مشترک هویت کاربر راه دور را احراز نمی‌کند. اگر این جداسازی برقرار نیست، اتصال زنده مجاز نیست.

از پوشهٔ «mcp core» در PowerShell و محیط ایزولهٔ تأییدشدهٔ dev15، ابتدا کشف بدون شبکه را اجرا کنید. در تنظیمات تونل مسیر مطلق همان مفسر و اسکریپت را با همین آرگومان‌ها قرار دهید.

```powershell
& $pythonDev15 -I -B .\scripts\unified_local_runtime.py --discovery-only
```

پاسخ مورد انتظار برای `list_routes` شامل `shahab-unified-local`، حالت `DISCOVERY_ONLY`، پانزده قرارداد و فهرست خالی عملیات است. اگر ابزار ناشناخته بود، فرمان فرزند را تطبیق دهید.

برای خواندن، فقط با مسیر مطلق و هش مستقلاً تأییدشدهٔ مانیفست مختلط، حالت کشف را جایگزین کنید.

```powershell
& $pythonDev15 -I -B .\scripts\unified_local_runtime.py --manifest $approvedManifest --manifest-sha256 $approvedSha256
```

ورودی باید قرارداد `local-mixed-public-read` نسخهٔ ۱، پین کد و بسته، انقضا، بودجهٔ تجمعی و بسته‌های مستقل تأییدشده را داشته باشد. سیاست ایستادهٔ قبلی یا برنامهٔ تاریخی پرسش‌ها مجوز این اجرا نیست. مرجع قرارداد [اجرای مشترک](../reports/MULTIBANK-AGENT-RUNTIME/UNIFIED-RUNTIME.md) و [نشست خواندن](../reports/MULTIBANK-AGENT-RUNTIME/GET-SESSION.md) است.

ایجنت از فهرست واقعی مسیرها انتخاب می‌کند. نشست خواندن با `open_get` و `call_get` در همان زمینه ادامه می‌یابد. پیش از تغییر بانک یا `call_post`، تسویه با `close_get` الزامی است. عملیات دقیق یک‌بارمصرف تابع کاتالوگ است. پس از خطا، اعتبار مجوز مصرف‌شده را بازنگردانید. رسید و شاهد رسمی هر پاسخ جداگانه بررسی شوند.

## سابقهٔ آزمایش‌های قبلی

متن زیر برای حفظ شواهد تاریخی است و دستور استقرار جاری محسوب نمی‌شود.

#### ثبت بازیابی دانش و تغییر (PR27)

- مرجع: `2e36a7d16acbb074d4ce3ce6e03c93491e81c5ae`، مبنای لانچر پذیرفته‌شدهٔ DEV15، Wheel `ed8612f5e757b1143384c16283fc8ddb7bd0ff20c619c502bd9253d649be0f35`. شاخه `feat/authorized-live-read-host`، مجوز مالک: اصلاح همان PR بدون تغییر تاریخچه، ابزار/پروفایل/لانچر اصلی و بدون بانک سوم.
- بازیابی: دستور AGENTS و دروازهٔ دانش اسکیل bank-mcp-builder، README مرجع REA، قراردادهای GET-SESSION.md و UNIFIED-RUNTIME.md از پایه خوانده شد. تطبیق: ورودی pilot دارای claim تک‌بانکی، cache مجوز و catalog_reads خالی بود؛ launcher's spent، Host.catalog_allowed و MissionCatalog.claim بالفعل کنترل‌های لازم دارند. تغییر فقط لایهٔ ABRI/ARSP است. خطاهای تاریخی اتصال/timeout هم‌علت با مصرف نشست احراز نشده‌اند. شواهد: test_mission_public_get، test_mission_unified، test_mission_catalog_integration و آزمون جدید test_mission_abri_standing_policy. ابزار محلی گراف/زمان‌سنج رسمی در دسترس کامل نبود؛ NOT_RUN/NOT_MEASURED.
- محیط اجرای ابری SDK 1.29 به‌جای نسخهٔ قفل‌شدهٔ 2.3.0 داشت؛ مسیر import واقعی و فایل lock بررسی شدند. طبق قرارداد verifier، نصب یا آزمون با نسخهٔ نامرتبط جایگزین پذیرفته نیست. بعد از قطع transport محیط محلی، مسیر مجاز GitHub connector و CI موجود بر همان lock و Wheel پین‌شده انتخاب شد. هیچ درخواست بانکی در توسعه ارسال نشده است. وضعیت CI و استقرار مستقل از این commit ثبت خواهد شد.


شاهد CI کامیت `8f5b6c5e2d2b3f92ad668c146ef7f6a559807d56`: [اجرای 50526266452](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50526266452)، ۴۲/۴۲ آزمون روی هر دو سیستم عامل؛ پنج آزمون جدید شامل سقف تجمعی، عدم تغییر معنی سیاست V1، دو نشست تازه و عدم refund پس از restart، شکست آماده‌سازی و POST دقیق با تسویهٔ قبلی GET. هیچ بانک واقعی فراخوانی نشد.

سابقهٔ تکمیلی در [اجرای ۵۰۵۲۶۸۲۶۳۶۷](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50526826367) و [نسخهٔ پیشین سند](https://github.com/Brotherlouiee/shahab-mcp/blob/c2bfd2e13ea4335dc77bc5de45413070a911ca97/mcp%20core/docs/AUTHORIZED_LIVE_READ_HOST.md) محفوظ است.

</div>
