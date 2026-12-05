# درس‌آموخته‌های فنی C05: شبکه، پراکسی و اجرای MCP

تاریخ ثبت: ۱۴۰۵/۰۹/۱۳ (۲۰۲۶-۱۲-۰۴)
دامنه: ادامهٔ C05 بانک گردشگری در محیط پژوهشی مستقل
وضعیت نهایی این بخش: ارتباط زنده از مسیر پراکسی مجاز حساب برقرار شد؛ پذیرش کامل C05 انجام نشد.

## ۱. خلاصهٔ اجرایی

در این مأموریت چند خطای متفاوت رخ داد که نباید همگی به «خرابی بانک» یا «خرابی MCP» نسبت داده شوند. علت اصلی `network_unavailable` در اجرای محدودشده این بود که DNS کار می‌کرد، اما دسترسی سوکت خروجی پیش از TCP/TLS با `WinError 10013` رد می‌شد و فرایند sandbox تنظیم پراکسی حساب واقعی را نمی‌دید. وقتی همان GETهای عمومی با اجرای مجاز در context حساب و پراکسی ثبت‌شدهٔ آن حساب اجرا شدند، هر دو پاسخ HTTP 200 گرفتند. TLS روشن ماند و هیچ تغییر دائمی در پراکسی، Firewall، ACL یا تنظیمات پروژه اعمال نشد.

T08 از قبل خطای 10013، تفاوت context حساب، بررسی `whoami`/HKCU/WinHTTP و wrapper پراکسی موفق برای Android CLI را ثبت کرده بود. **یافتهٔ تازه** این مأموریت، اثبات همان الگو در مسیر Python MCP SDK/STDIO و `httpx` بود. جزئیات bootstrap مبتنی بر Wheel محلی، مسیر import پروژهٔ `src` و نام فیلدهای Python در SDK نیز برای جلوگیری از تکرار خطاهای harness باید به راهنمای اجرایی افزوده شوند.

## ۲. کدام دانش قبلاً مستند بود و کدام باید افزوده شود؟

| موضوع | وضعیت در اسناد پیشین | نتیجهٔ این مأموریت | اقدام پیشنهادی |
|---|---|---|---|
| `WinError 10013` پیش از HTTP | از قبل در REA-AUDIT T08 ثبت شده؛ علت دقیق sandbox در برابر firewall نامعلوم اعلام شده بود | برای هر دو URL، DNS موفق و TCP با 10013 رد شد؛ TLS اصلاً آغاز نشد | اصل تشخیص تکرار نشود؛ نتیجهٔ تطبیق C05 به T08 افزوده شود |
| پراکسی کاربر در برابر محیط Codex | T08 wrapper موفق Android CLI و بررسی HKCU/WinHTTP را ثبت کرده بود؛ تعمیم آن به MCP بانکی اثبات نشده بود | پراکسی process-level در اجرای مجاز به Python MCP منتقل شد و GETهای بانکی موفق شدند | **یافتهٔ تازه:** روش را به اجرای MCP/STDIO تعمیم دهید، با شرط مجوز و عدم تغییر دائمی |
| تفکیک خطای Client از خطای مقصد | از قبل در درس‌آموخته‌های Core آمده بود | پاسخ MCP و GET مستقل در همان sandbox هر دو پیش از HTTP شکست خوردند؛ اجرای پراکسی‌دار 200 گرفت | اصل موجود کافی است؛ نمونهٔ شواهد C05 اضافه شود |
| بازیابی SDK و Wheel آفلاین | دستور عمومی استفاده از Python مطلق و پرهیز از نصب کورکورانه وجود داشت؛ روش overlay دقیق C05 ثبت نشده بود | venv موجود با MCP 2.3.0 بازیابی شد و Wheel دقیق Core بدون اینترنت در پوشهٔ vendor آزمایش قرار گرفت | **روش اجرایی تازه:** بازیابی محیط موجود و نصب آفلاین در target ایزوله را ثبت کنید |
| اجرای پروژهٔ `src`-layout | روش مشخص اجرای این checkout در runbook ثبت نشده بود | `-m bank_project` بدون افزودن `project\src` در `PYTHONPATH` شکست خورد | **روش اجرایی تازه:** CWD، `PYTHONPATH`، Profile و Python اجراکننده را با هم ثبت کنید |
| فیلدهای Python در MCP SDK | راهنمای موجود نمونهٔ این اختلاف alias را نداشت | `inputSchema` و `isError` در کد Python معتبر نبودند؛ مدل SDK فیلدهای `input_schema` و `is_error` دارد | **نکتهٔ تازهٔ harness:** از نام فیلد Python مدل استفاده کنید، نه alias JSON |
| UTF-8 فارسی در مرز PowerShell و Python | Core از قبل آزمون UTF-8 در مرزها را الزام می‌کرد و هشدار می‌داد Unicode escaping به‌تنهایی اثبات کافی نیست | یک query فارسی به `?` تبدیل شد؛ query دیگر به‌صورت Unicode escape در Python ساخته شد، اما پاسخ cache‌شده بود | اصل مستند کافی است؛ نمونهٔ خرابی و محدودیت نتیجه را اضافه کنید |
| خطای regex هنگام جست‌وجوی اسناد | راهکار اختصاصی در راهنمای بانک وجود ندارد | جست‌وجوی کمکی با `re.error: nothing to repeat` متوقف شد؛ جست‌وجوی literal بعدی T08 را پیدا کرد | **یادداشت ابزار پژوهش:** برای واژه‌های ثابت، جست‌وجوی literal را ترجیح دهید |
| کدگذاری خروجی کنسول Python | راهنمای Core آزمون encoding را پوشش می‌دهد، اما این نشانه در runbook REA برجسته نیست | چاپ مسیر فارسی به `UnicodeEncodeError` با codec `cp1256` رسید | **یادداشت اجرایی تازه:** خروجی را UTF-8 یا ASCII-safe کنید؛ مسیرهای Unicode را از PowerShell مستقیم پاس دهید |

## ۳. شواهد و علت فنی network_unavailable

### ۳.۱ تشخیص در context محدودشده

1. `whoami` برابر `[LOCAL_IDENTITY_REDACTED]\[LOCAL_IDENTITY_REDACTED]` بود. مقدار `USERPROFILE` به پوشهٔ کاربر واقعی اشاره می‌کرد، اما به‌تنهایی اثبات نمی‌کرد HKCU متعلق به context واقعی حساب است.
2. متغیرهای `HTTP_PROXY`، `HTTPS_PROXY` و `ALL_PROXY` وجود نداشتند.
3. `netsh winhttp show proxy` حالت اتصال مستقیم و بدون پراکسی را گزارش کرد؛ HKCU همان context نیز `ProxyEnable=0` و فاقد `ProxyServer` و `AutoConfigURL` بود.
4. DNS برای `www.tourismbank.ir` موفق شد و IP مشاهده‌شده `185.31.126.93` بود.
5. اتصال TCP مستقیم به پورت 443 با `PermissionError / WinError 10013` رد شد. چون TCP برقرار نشد، TLS handshake انجام نشد؛ بنابراین این مشاهده خطای گواهی TLS نیست.
6. HTTPX با `verify=True`، `trust_env=True`، timeout محدود و بدون پراکسی نیز برای همان دو GET با همان WinError شکست خورد.
7. در Core، `httpx.ConnectError` به `SourceError("network_unavailable")` تبدیل می‌شود. در نتیجه، کد عمومی MCP علت پایین‌دستی را پنهان می‌کند و لازم است لاگ تشخیصی محیطی جدا بماند.

این شواهد محل دقیق منع را تا «مجوز سوکت/محیط اجرا، پیش از TCP» تعیین می‌کنند. بین sandbox، firewall یا مؤلفهٔ دیگری که `10013` را اعمال کرده، تمایز قطعی به‌دست نیامد؛ نباید یکی از آن‌ها را قطعی اعلام کرد.

### ۳.۲ تطبیق و اجرای راهکار موفق T08

T08 در فایل `REA-AUDIT/REA_ANDROID_INSTALLATION_LESSONS_AND_RUNBOOK.md` (بخش T08، حدود خطوط 224–231 و 345–355) موارد زیر را ثبت کرده بود:

- هویت process، پراکسی HKCU و WinHTTP را بدون چاپ credential مقایسه کن.
- sandbox ممکن است پراکسی کاربر واقعی را نبیند.
- راهکار موفق Android CLI، خواندن پراکسی HKCU و قراردادن `HTTP_PROXY`/`HTTPS_PROXY` فقط در محیط child process بود؛ اجرا با مجوز بالاتر فقط همان عملیات را پوشش می‌داد.
- ACL، firewall یا TLS را برای عبور از محدودیت تغییر نده.

در این مأموریت همان روش، بدون نوشتن فایل wrapper یا تغییر تنظیم دائمی، برای فرایند Python/MCP اعمال شد:

1. اجرای یک‌باره در context مجاز حساب واقعی درخواست شد؛ دامنهٔ فرمان فقط همان URLهای عمومی و HTTPS GET بود.
2. در PowerShell، مقادیر پراکسی از HKCU همان حساب خوانده شد. اگر تنظیم per-scheme بود، پراکسی `https` و سپس `http` انتخاب شد؛ credential چاپ نشد.
3. پراکسی فقط در environment همان process و childهایش به `HTTP_PROXY` و `HTTPS_PROXY` داده شد. هیچ `setx`، Registry write، WinHTTP change یا فایل دائمی انجام نشد.
4. HTTPX با `verify=True` و `follow_redirects=False` اجرا شد.
5. `GET https://www.tourismbank.ir/fa/general_content/45609.html` پاسخ 200 و 69,266 بایت داد؛ زمان گزارش‌شده 4,438 ms بود.
6. `GET https://www.tourismbank.ir/fa/page/50904.html` پاسخ 200 و 72,755 بایت داد؛ زمان گزارش‌شده 2,969 ms بود.
7. پس از اثبات دسترسی، همان پراکسی process-level به کلاینت MCP SDK/STDIO رسید. خود Core دو GET ثبت کرد و هر دو HTTP 200 شدند؛ ابزار `tb_digital_systems` پاسخ `status=partial`، `freshness=live`، صفر سامانهٔ شناسایی‌شده و پیوندهای خارجیِ تأییدنشده برگرداند.

**تعبیر درست:** پراکسی مجاز context حساب و محدودیت خروجی sandbox توضیح می‌دهند چرا اجرای محدودشده شکست خورد و اجرای مجاز موفق شد. شواهد نشان نمی‌دهند بانک درخواست را رد کرده باشد. پاسخ 200 نیز به‌تنهایی صحت طبقه‌بندی سامانه‌ها را ثابت نمی‌کند.

## ۴. بازیابی محیط و راه‌اندازی واقعی STDIO بدون نصب اینترنتی

این بخش مربوط به ادامهٔ قبلی C05 است؛ در مأموریت شبکه هیچ نصب یا دریافت مجدد انجام نشد.

1. محیط مجازی موجود در آرشیو گردشگری بررسی شد: Python 3.12.10، `include-system-site-packages=false`، MCP SDK نسخهٔ 2.3.0، Core نصب‌شدهٔ 0.2.3.
2. Core نصب‌شده با نسخهٔ مأموریت سازگار نبود؛ به‌جای دست‌کاری venv آرشیوی، Wheel محلی `shahab_mcp_core-0.2.5.dev6-py3-none-any.whl` با SHA-256 زیر در پوشهٔ مجاز `runtime\vendor-core-0.2.5.dev6` به‌صورت آفلاین و بدون وابستگی حل‌کننده قرار گرفت:

   `22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3`

3. importها تأیید کردند Python از venv ایزوله می‌آید، `mcp` نسخهٔ 2.3.0 از site-packages همان venv بارگذاری می‌شود و `shahab_mcp_core` از Wheel دقیق موجود در پوشهٔ vendor می‌آید.
4. خطای `No module named bank_project` از layout پروژه ناشی شد: `pyproject.toml` بسته‌ها را از `src` پیدا می‌کند. CWD به پوشهٔ `project` تنظیم شد و `project\src` به `PYTHONPATH` افزوده شد؛ Profile با مسیر صریح به process داده شد.
5. در اولین تلاش، `python -` به Python سراسری رفت و `mcp` را نیافت. راهنمای T11 استفاده از مسیر مطلق Python محیط پروژه را تجویز می‌کند؛ کلاینت و child STDIO بعدی با `...\.venv\Scripts\python.exe` اجرا شدند.
6. نشست واقعی MCP initialize شد، `tools/list` تعداد 15 ابزار را داد و `tb_digital_systems({})` واقعاً فراخوانی شد. این تأیید اجرای MCP/STDIO است؛ پاسخ اول به‌علت sandbox هنوز `network_unavailable` بود.

## ۵. خطاهای harness و اصلاح دقیق آن‌ها

### ۵.۱ نام فیلدهای SDK با aliasهای JSON یکی نیست

در SDK نصب‌شده، مدل Python `Tool` فیلد `input_schema` دارد که alias JSON آن `inputSchema` است. مدل `CallToolResult` فیلد `is_error` دارد که alias JSON آن `isError` است. دسترسی مستقیم به `inputSchema` و سپس `isError` در Python باعث `AttributeError` شد.

**رفع:** قبل از فراخوانی، مدل واقعی بررسی شد:

```python
from mcp.types import Tool, CallToolResult
print(Tool.model_fields.keys())
print(CallToolResult.model_fields.keys())
```

سپس از `tool.input_schema`، `result.is_error`، `result.structured_content` و `result.content` استفاده شد. یکی از فراخوانی‌های جست‌وجو قبل از اصلاح parser واقعاً انجام شده بود، اما خروجی آن به‌علت خطای accessor ثبت کامل نشد؛ تکرار همان query فقط برای ثبت پاسخ اصلاح‌شده انجام شد. این خطای harness است، نه شکست سرور MCP.

### ۵.۲ Unicode در PowerShell → stdin پایتون

در یک here-string که به `python -` pipe شد، متن فارسی query به `?` تبدیل شد. پاسخ آن فراخوانی برای ارزیابی جست‌وجوی فارسی معتبر نیست.

**رفع محدود برای آزمون:** query با escapeهای Unicode در کد ASCII پایتون ساخته شد (`\u0686\u06a9 ...`) و بایت‌های code point با `encode("unicode_escape")` ثبت شدند. query صحیح `چک صیادی` بود. بااین‌حال پاسخ MCP `not_found` و `freshness=cached` بود؛ پس این آزمایش نه استخراج زندهٔ آن عبارت را اثبات می‌کند و نه نبود خدمت در بانک را.

درس Core پیشاپیش آزمون UTF-8 در مرز PowerShell/CLI/STDIO/SDK را الزام می‌کرد و هشدار می‌داد Unicode escaping به‌تنهایی سلامت کل زنجیره را ثابت نمی‌کند. مورد تازه، روش تشخیص فساد ورودی و ثبت code point برای همین harness است.

### ۵.۳ مسیر Unicode و کدگذاری خروجی کنسول

یک subprocess پایتون که مسیر دارای نام فارسی را در source literal گرفته بود با `FileNotFoundError` روبه‌رو شد؛ تلاش دیگری هنگام چاپ `sys.executable` به `UnicodeEncodeError` در codec `cp1256` رسید.

**رفع به‌کاررفته:** مسیرهای فارسی با PowerShell و `-LiteralPath` خوانده شدند؛ اجرای Python با مسیر executable استخراج‌شده در PowerShell انجام شد، نه بازسازی مسیر Unicode داخل source پایتون. برای خروجی Python مقدار process-local `PYTHONIOENCODING=utf-8` گذاشته شد یا خروجی‌ها به ASCII-safe/`ensure_ascii=True` تبدیل شدند. این فقط برای گزارش/انتقال مسیر بود؛ encoding خطای شبکه را رفع نمی‌کند.

### ۵.۴ جست‌وجوی T08 با regex نامعتبر

یک فرمان پژوهشی هنگام compile کردن عبارت regex با `re.error: nothing to repeat at position 55` متوقف شد. الگوی نهاییِ کامپایل‌شده در transcript خام موجود نبود؛ بنابراین منشأ دقیق نویسهٔ نامعتبر را قطعی نمی‌دانیم.

**رفع:** برای واژه‌های ثابت، به‌جای regex از literal substring search با مقایسهٔ case-insensitive استفاده شد؛ T08 و شواهد `10013` سپس پیدا شدند. این خطای ابزار پژوهش است، نه REA، بانک یا MCP. اگر در اسکریپت‌های ممیزی تکرار می‌شود، الگوی regex و نسخهٔ compile‌شده را قبل از اجرای جست‌وجوی گسترده ثبت کنید.

## ۶. نتیجهٔ C05 پس از بازگشت شبکه و شکاف‌های باقی‌مانده

- ابزار `tb_digital_systems` در دو اجرای جدا، دادهٔ منبع را زنده و با HTTP 200 خواند؛ پاسخ نهایی `partial` بود، چون `systems=0` و لینک‌ها با هویت `unverified_as_digital_system` ارائه شدند.
- `platform=mobile` به `not_supported` رسید؛ Profile قاعدهٔ طبقه‌بندی سامانهٔ دیجیتال ندارد. این محدودیت Profile است، نه مانع شبکه.
- `tb_services` و `tb_service_details` برای شناسهٔ تولیدشده در همان اجرا موفق و live بودند؛ با نبود سامانهٔ شناسایی‌شده، رابطهٔ خدمت/سامانه جعل نشد.
- جست‌وجوی «چک صیادی» و query منفی فقط نتیجهٔ `not_found` از محتوای cache‌شده دادند؛ این‌ها اثبات نبود محتوا در سایت زنده نیستند.
- GET محدود به پیوند رسمی هم‌میزبان `/s/mfal1N` پاسخ 302 داد؛ تغییرمسیر دنبال نشد و هویت مقصد بازماند.
- درخواست‌های HTTP دیده‌شده در لاگ Core، GET به صفحات رسمی بودند و login/POST مشاهده نشد؛ capture سراسری egress وجود نداشت، پس L09 به‌طور کامل اثبات نشده است.
- جمع‌بندی ماتریس در زمان ثبت: L01، L06 و L10 پاس؛ L02، L04، L05، L07، L08 و L09 ناقص/محدود؛ L03 به‌طور مستند پشتیبانی‌نشده؛ آزمون شکست‌خورده‌ای ثبت نشد. C05 همچنان PARTIAL است.

## ۷. مواردی که باید به اسناد مرجع افزوده شوند

1. در REA-AUDIT T08، پس از راهکار Android CLI، یک زیربخش «انتقال الگوی پراکسی به Python MCP/STDIO» اضافه شود: context sandbox و واقعی را جدا تشخیص بده، پراکسی موجود حساب را فقط به child process مجاز بده، TLS را روشن نگه دار، GETهای محدود را اول مستقل و سپس از MCP اجرا کن، و موقت‌بودن تنظیم را ثبت کن. قید شود T08 قبلاً الگوی عمومی را داشته؛ این مأموریت فقط انتقال کاربرد آن به MCP بانکی را اثبات کرده است.
2. در runbook توسعه MCP، اجرای checkout با layout `src` مستند شود: مسیر مطلق Python، `CWD=project`، `PYTHONPATH=vendor;project\src`، Profile صریح و فرمان `-m bank_project`.
3. در راهنمای ساخت تست MCP با Python SDK، تفاوت فیلدهای Python snake_case با aliasهای JSON اضافه شود و مدل `Tool`/`CallToolResult` منبع مرجع باشد.
4. در بخش محیط آفلاین، روش استفادهٔ آزمایشی از venv موجود، تأیید `include-system-site-packages=false`، تطبیق نسخهٔ SDK/Core و قرار دادن Wheel دقیق در target مجزای workspace بدون دست‌کاری venv مرجع اضافه شود.
5. در پروتکل آزمون ورودی فارسی، فساد `?` در PowerShell pipe را به‌عنوان علامت خطای انتقال ثبت کنید؛ Unicode escape صرفاً ابزار تشخیص است و پاسخ cache‌شده شاهد جست‌وجوی زنده محسوب نمی‌شود.
6. نتیجهٔ شبکه و نسخهٔ فعلی Core نباید در اسناد به‌عنوان «مشکل بانک حل شد» ثبت شود. عبارت دقیق: «اجرای sandbox بدون پراکسی با WinError 10013 پیش از TCP رد شد؛ اجرای مجاز با پراکسی process-local دو GET رسمی را با TLS معتبر به HTTP 200 رساند؛ مؤلفهٔ اعمال‌کنندهٔ socket denial دقیقاً مشخص نشد.»

## ۸. منابع شواهد

- `E:\SHAHAB-MCP\REA-AUDIT-updated-2026-12-04-r3.zip`، `REA-AUDIT/REA_ANDROID_INSTALLATION_LESSONS_AND_RUNBOOK.md`، بخش T08 و بخش تفاوت Chrome/Windows/Codex.
- `E:\SHAHAB-MCP\پروژه های قدیمی\mcp core\docs\SHAHAB_MCP_ENGINEERING_LESSONS.md`، خطای لایه‌های DNS/TCP/TLS، محدودیت GET-only و UTF-8.
- `E:\SHAHAB-MCP\پروژه های قدیمی\mcp core\docs\BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md`، قرارداد اجرای MCP عمومی و پذیرش HTTPS/TLS.
- `evidence/network_recovery_and_live_matrix.json`، مقایسهٔ دو context، GETهای موفق، نتایج ماتریس و محدودیت capture.
- `evidence/first_mcp_call.json`، نخستین پاسخ `network_unavailable` پیش از بازیابی پراکسی.
- `C05_TEST_RESULTS.json` و `execution_ledger.jsonl`، وضعیت‌ها و توالی اجرای C05.
- Core نصب‌شده از Wheel: `runtime\vendor-core-0.2.5.dev6\shahab_mcp_core\source.py`؛ در `SourceClient.fetch`، `ConnectError` به `network_unavailable` نگاشت می‌شود.

هیچ‌یک از proxy URLها یا credentialها در این سند ذخیره نشده‌اند. این سند پیشنهاد/ثبت دانش برای به‌روزرسانی اسناد مرجع است و به‌تنهایی جایگزین ممیزی یا موفقیت کامل C05 نیست.
