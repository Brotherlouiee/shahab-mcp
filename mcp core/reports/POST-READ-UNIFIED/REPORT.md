# dev6 · PARTIAL · PENDING_INDEPENDENT_REVIEW

See PROGRESS.md for v3 results. All text below describes historical runs. No v3 acceptance claim.

# SHAHAB POST READ UNIFIED · PARTIAL · PENDING_OWNER_LIVE

کد آزموده‌شده در Draft PR20 برابر `7c58de5b871dabb18ad78dd48bbc2cb9f8c8051a` است. مبنا `6049610a75f0a25f1de26aba26a8300e61dd5cfc` است. گزارش و بستهٔ استخراج‌شده از همین کد بعد از آن ثبت می‌شوند. برای SHA ثبت گزارش از `git log -1 --format=%H -- "mcp core/reports/POST-READ-UNIFIED/REPORT.md"` در ریشه استفاده کنید. فهرست کامل تغییرات، hashها، شمارش و لینک هر job در [evidence.json](evidence.json) است. [ماتریس](COVERAGE_MATRIX.md) و [نسخهٔ ماشینی](COVERAGE_MATRIX.json) جزئیات هر ردیف را می‌دهند. PASS ردیف به زیرمجموعهٔ صریح شاهد و ستون residual محدود است. خانهٔ خالی شاهد یعنی قابلیت اثبات نشده است.

## پذیرش

|شرط|نتیجه و محدوده|
|---|---|
|U01|PARTIAL · ۱۵۳ ردیف. برای بخشی از دامنه هنوز مسیر اجرایی یا آزمون مستقل وجود ندارد.|
|U02|PASS محلی · test_wire با TLS روی loopback، HTTP/1.0، 1.1، 2 و 3 و رد نسخهٔ ناسازگار. proxy، mTLS و مدیریت کامل اتصال باز هستند.|
|U03|PARTIAL · ۳۶ ورودی از SDK، بردار مرجع برای زیرمجموعه، قالب‌های رکورد محدود و پوشش ناکامل malformed.|
|U04|PARTIAL · ۱۱ حالت test_protocol و gRPC محلی. Flight، AMF، Hessian، Burlap، APQ و WSDL کامل پیاده نشده‌اند.|
|U05|PARTIAL · ترتیب و تکرار، submitter، ۲۰۷ زوج، بیش از ۶۴ KiB، ۵۵ binding. مقایسهٔ مستقل Chromium به علت مشکل اجرای مرورگر تأیید نشد.|
|U06|PARTIAL · توالی، مقصد مصوب، چرخش و حذف، ۲۴ cookie. شاخه و اجرای موازی عمومی، partition و provider واقعی بازند.|
|U07|PARTIAL · جدول، خطای محتوایی، استخراج و حذف تکرار، ۲۶ صفحه. resume عمومی، keyset و streaming تدریجی تکمیل نشده‌اند.|
|U08|PARTIAL · سقف ورودی و خروجی خام و بازشده، رزرو، مقصد، انقضا و منع نشت در fixture. cancellation، trailers و backpressure کامل نیست.|
|U09|PARTIAL · ۲۶۴ زوج از ۲۶۴ زوج فقط در سه محور ۳۶×۴×۳ با ۱۴۴ اجرا. test_compound بخشی از ترکیب‌های حساس را پوشش می‌دهد.|
|U10|PARTIAL · دو GET و POST مصنوعی با ۵۷ زوج و ۵۶ نام، دو SearchBtn و ۲۰ ردیف. مقادیر حذف‌شده و ارتباط مراحل نیازمند شاهد محلی مالک است.|
|U11|PARTIAL · manifest محدود framing با digest. پشتیبانی عمومی از افزونهٔ transport و protocol اثبات نشده است.|
|U12|PARTIAL · انتخاب از registry و کنترل schema، preflight و بررسی مجوز و marker. آزمون همهٔ عملیات و گردش کامل ویندوز مالک باقی است.|
|U13|PARTIAL · رگرسیون محلی و شناسه‌ها در evidence. علت شکست گذرای قدیمی ویندوز تعیین نشد. ابزار diagnostic نام خطا و محل را محدود می‌کند.|
|U14|PARTIAL · دو ساخت یکسان، RECORD، نصب ایزوله و pip check. بستهٔ استخراج‌شده روی لینوکس preflight شد. اجرای PowerShell روی دستگاه مالک بررسی نشده است.|
|U15|PARTIAL · مالکیت لایه‌ها حفظ شد. همهٔ وابستگی‌های اختیاری و هزینهٔ نگهداشت نیازمند بازبینی نهایی هستند.|

## معماری و هزینه

|مالک|مسیر و استفادهٔ مجدد|دلیل و هزینهٔ افزوده|
|---|---|---|
|Host|scripts/test_host_authority.py و authorization.py|تخصیص مجوز و رسید موجود برای چند مرحله و سقف‌های مستقل. بدون سرویس تازه.|
|SourceClient|source.py، read_wire و read_cookies|مسیر عادی حفظ شده. curl_cffi برای انتخاب نسخه و QUIC، grpcio برای RPC و کتابخانه‌های فشرده‌سازی برای wire. Hypercorn و aioquic سرور مرجع محلی هستند.|
|Adapter|read_flow، read_plan، read_fields و read_result|گسترش قرارداد v3 با v4 برای فیلدهای تکراری، حالت، صفحه و projection با parserهای فعلی.|
|Codec|read_codec و read_payload، read_binary، read_frames و read_protocol|توصیف دقیق schema و بسته‌بندی با کتابخانه‌های موجود به جای ساخت stack. قفل اختیاری جداگانه با ۴۰ pin شامل وابستگی‌های گذرا و آزمون. [نسخه و مجوز](optional-licenses.json) از metadata بسته‌ها، نصب از index پایتون. این فهرست ممیزی حقوقی یا تضمین زنجیرهٔ تأمین نیست.|
|Launcher|scripts/run_post_candidate.py و post_owner.py|همان ۱۵ ابزار و کانال Host. ساخت و بازرسی آفلاین جدا از ارسال. بدون تغییر انتخاب پایدار، بانک، Agent، RAG و runner بیست‌سؤالی.|

نسخهٔ dev3 در دو آزمون XML-RPC شکست خورد. متن پیش از تفسیر پروتکل به آرایه تبدیل شده بود. dev3 را نصب نکنید. dev4 این ترتیب را اصلاح کرد. زمان و شواهد مراحل در [PROGRESS.md](PROGRESS.md) است.

## بستهٔ ویندوز مالک

[owner-dev4.zip](owner-dev4.zip) شامل ورودی‌های تطبیق manifest، Wheel، قفل‌ها، runner، fixture و چهار مجموعهٔ DRAFT است. بازتولید از پوشهٔ mcp core با `python -I scripts/package_post_owner.py owner-dev4.zip` به فایل جدید. مسیر قبلی dev2 را دست نزنید. Windows x64، Python 3.12 و دسترسی نصب بسته‌های قفل‌شده لازم است. در پوشهٔ حاوی ZIP و در یک نشست PowerShell اجرا کنید. در صورت وجود مسیر مقصد یا محیط قبلی dev4 توقف کنید. این فرمان‌ها برای اجرا توسط مالک هستند.

```powershell
if ((Get-FileHash .\owner-dev4.zip -Algorithm SHA256).Hash -ne '92078f849a5d4a82004e5c7cda707b2302bc3ac616838582127932342adf5aa9') { throw 'kit hash mismatch' }
$dir = 'E:\SHAHAB-MCP\POST-KIT-dev4'; if (Test-Path $dir) { throw 'directory exists' }; Expand-Archive -LiteralPath .\owner-dev4.zip -DestinationPath $dir
$owner = Join-Path $dir 'mcp core\reports\POST-READ-UNIFIED\owner'; $run = Join-Path $owner 'Owner.ps1'
& $run install
& $run preflight
& $run draft -Source "$owner\tourism" -OutDir "$dir\review"
& $run draft -Source "$owner\generic" -OutDir "$dir\generic-review"
& $run draft -Source "$owner\graphql" -OutDir "$dir\graphql-review"
& $run draft -Source "$owner\rpc" -OutDir "$dir\rpc-review"
& $run inspect -Source (Read-Host 'Local HAR path')
```

inspect فقط شمارش ساختاری می‌دهد. HAR و اسرار روی دستگاه مالک بمانند. مالک باید منشأ GET، پارامترهای query، چرخهٔ cookie و token، دو مقدار submit، فیلترها، selector، ستون‌های عمومی و مرجع نتیجه را مستقل بررسی کند. مقدار ساختگی یا پنهان‌شده مجوز ارسال نیست. در پوشهٔ review فایل‌های bank، plan و policy را بازبینی کنید. زمان انقضا، سقف‌ها، شناسهٔ یکتای اجرا، دامنه‌ها و گام‌ها باید دقیق باشند. approval_ref مشترک در plan و policy برابر authorization_ref باشد. read_only_ref باید با evidence خواندن مصوب منطبق باشد. فقط پس از رفع همهٔ ابهامات unresolved را خالی کنید. وضعیت‌ها هنوز DRAFT بمانند.

```powershell
& $run stage -Source "$dir\review" -OutDir "$dir\sealed"
$sealed = "$dir\sealed"
```

مالک پس از بررسی مستقل plan در sealed آن را APPROVED کند. خروجی فرمان بعد را در plan_sha256 در policy بگذارد و تنها در صورت تصویب policy وضعیت آن را APPROVED کند.

```powershell
(Get-FileHash "$sealed\plan.json" -Algorithm SHA256).Hash.ToLowerInvariant()
& $run check -Source $sealed
(Get-FileHash "$sealed\policy.json" -Algorithm SHA256).Hash.ToLowerInvariant()
```

پس از check موفق و مجوز جداگانه، مالک hash آخر را در policy_sha256 فایل approval ثبت کرده و فقط در صورت تأیید نهایی approval را APPROVED کند. فایل‌ها UTF-8 بدون BOM باشند. هر تغییر bytes نیازمند بازبینی مجدد است. digest تصویب‌شده را از مرجع مستقل تطبیق دهید.

```powershell
(Get-FileHash "$sealed\approval.json" -Algorithm SHA256).Hash.ToLowerInvariant()
$pin = Read-Host 'Independently reviewed lowercase SHA256'
& $run ready -Source $sealed -Approval $pin
```

فقط پس از READY_FOR_APPROVED_LIVE با اجازهٔ مستقل مالک، فرمان زیر یک بار ارسال واقعی انجام می‌دهد. marker محلی dispatch.started را حذف نکنید. محافظت آن محدود به همان پوشه است. خطا نیز مجوز تکرار نیست.

```powershell
& $run live -Source $sealed -Approval $pin -SendOnce | Tee-Object -FilePath "$dir\owner-result.json"
Get-FileHash "$dir\owner-result.json" -Algorithm SHA256
```

نتیجهٔ PENDING_OWNER_REVIEW را محلی حفظ کنید. برای LIVE_PASS باید تعداد، نمونهٔ چند شعبه و فیلترها با مرجع همان جست‌وجو، projection، همهٔ صفحات، receipt هر درخواست، عدم نشت و عدم ارسال اضافی تطبیق یابد. پاسخ ورود، خطا، HTTP 200 به‌تنهایی و not_found نادرست پذیرفته نیستند. تغییر یا عدم دسترسی مقصد BLOCKED_EXTERNAL و نقص قابل بازتولید محصول FAIL_TECHNICAL_LIVE است. هیچ ارسال واقعی در این مأموریت انجام نشد.

## اعتبار شواهد

کد Wheel از 8ff23cd ثابت ماند. در آن اجرا Windows در test_pairs و دو آزمون Host شکست خورد. خطای close_flow بعد از خرابی کانال رخ داد و دریافت لاگ اصلی ممکن نشد. در 835306b ثبت وضعیت زمان و IPC و تکرار محدود عملیات فایل برای winerrorهای ۵، ۳۲ و ۳۳ اضافه شد. علت قطعی رقابت روی فایل ثابت نشده است. ارسال پیام، dispatch و بودجه تکرار یا افزایش نیافت. در 2fc7290 سازگاری امضای قبلی publish برای test_corrupt برگشت. هیچ نتیجه‌ای از اجراهای میانی به کد نهایی نسبت داده نشده است.

- برای بازبینی مستقل، فیلدهای ucand4d و ureg4d در evidence فهرست آزمون‌های اجراشده را از خروجی unittest می‌دهند. ustdio4d مربوط به آزمون SDK و kcheck4d مربوط به ZIP استخراج‌شده است. دو اجرای مشابه را با هم جمع نکنید.
- در هر دو محیط نصب، معیار هویت verify_wheel.py --candidate، بررسی RECORD و مسیر import است. دستورهای CI در job نامزد در .github/workflows/core-step04-windows.yml ثبت شده‌اند. preflight مسیر v3 را می‌سنجد. آزمون‌های v4 در tests_candidate و کنترل‌های owner جدا هستند.
- آزمون property با seed برابر ۶۰۴۹۶۱۰ و حداکثر ۶۴ مثال انجام شد. ۱۲۸ ورودی خراب به JSON با پیشوند UTF-8 نامعتبر محدود بودند. این شاهد fuzz جامع باینری نیست.
- محدودیت‌های مفهومی در WebSocket، WebTransport و GET EventSource از نقص پیاده‌سازی جدا هستند. برای AMF، Hessian و Burlap انتخاب کتابخانهٔ نگهداری‌شده و بردارهای معتبر سازگار با هر دو سیستم‌عامل باز است. تأیید مرورگر برای دو ردیف فرم نیز باز است. اجرای proxy، mTLS، احراز هویت یا bypass روی مقصد واقعی انجام نشده است.

## جمع‌بندی عددی

محلی روی Python 3.12 لینوکس، ۸۰ از ۸۰ آزمون اختصاصی و ۱۴۷ از ۱۴۷ رگرسیون موفق شد. از ۱۵۳ ردیف، ۳۷ PASS_NEW و ۲ PASS_EXISTING در محدودهٔ شاهد، ۱۰۶ GAP، ۵ BLOCKED و ۳ خارج از معنای POST هستند. موفقیت آزمون‌ها وضعیت PARTIAL را تغییر نمی‌دهد.

[اجرای ویندوز روی 2fc7290](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/49341269961/job/151836896492) خطای PermissionError را هنگام بازکردن response.json در close_flow ثبت کرد. شمارهٔ تبادل ۶، زمان باقی‌مانده ۵۹٫۸۹ ثانیه و رزرو باز صفر بود. در 7c58de5 خواندن فایل نیز به همان کنترل محدود فایل اضافه شد. آزمون test_denied_mailbox_open_does_not_repeat_dispatch با خطای موقت در هر دو سمت، ثبت فقط یک ارسال را بررسی می‌کند. منشأ خطای سیستم‌عامل یا ارتباط آن با شکست قدیمی فرم هنوز اثبات نشده است.

هر ۸ بررسی CI در Windows و Linux روی [کد 7c58de5](https://github.com/Brotherlouiee/shahab-mcp/commit/7c58de5b871dabb18ad78dd48bbc2cb9f8c8051a/checks) موفق شد. نتیجه و پیوند هر اجرا در evidence ثبت است. کامیت‌های بعدی صرفاً گزارش هستند و اجرای CI جداگانه ندارند.
