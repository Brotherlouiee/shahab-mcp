<div dir="rtl">

# گزارش اصلاحی تسک ۴ ـ همان PR11

## حکم نهایی

**وضعیت مأموریت: خاتمهٔ آزمایش با محدودیت‌های مستند، به تصویب مالک.** نتیجهٔ فنی اجرای واقعی runner `PARTIAL_OR_BLOCKED` است؛ این وضعیت به معنی پذیرش کامل سامان یا گردشگری، تأیید معنایی، Gold/holdout یا احراز کیفیت ۹۸٪ نیست. PR11 باز و ادغام‌نشده می‌ماند.

بخش‌های بعدی این گزارش، شواهد remediation پیش از اجرای مالک را نگه می‌دارند. هر عبارت تاریخی «در این مأموریت درخواست زنده صفر بود» به checkpoint پیشین PR11 اشاره دارد و با اجرای محدود مالک که در بخش «خاتمهٔ نهایی» ثبت شده جایگزین شده است. آزمون زنده از سوی این عامل تکرار نشده است.

## محدوده و مراجع ثابت

- مخزن: `Brotherlouiee/shahab-mcp`؛ شاخه: `mission/task04-digital-systems`؛ PR: [شمارهٔ ۱۱](https://github.com/Brotherlouiee/shahab-mcp/pull/11).
- مبنای ادغام: `main` روی `ebc8f2c951a65475e55b83767a8e96865dfdbc07`؛ PR10 با SHA `1590197dafed6125dcbdd994c3503823b454cb49` در این مبنا ادغام شده است.
- HEAD بررسی‌شده پیش از remediation: `c96c70624927689905dcaae5672a768bc4373cb1`. HEAD محلی پیش از اصلاح شناسهٔ دیگری داشت ولی tree آن با tree همین SHA یکسان بود؛ شاخه reset یا force-push نشد.
- قرارداد و معیارهای ثابت تغییر نکردند: SHA-256 قرارداد `4d18a73f24f630ed836c1d0be9696ecd9b1d3b89b249e2df52e34c8c4c390420`. طرح پذیرش مرجع از Library خوانده شد؛ hash ثبت‌شدهٔ آن `c3c92cdead72abf7899bdbede1d0bb4b9ebfc4c69527fb7d22695df66794dba9` است.
- تغییرهای همین remediation فقط زیر `experiments/task04-digital-systems/` هستند. Core، Wheel، Profile/کد تولیدی بانک‌ها، harness عمومی، Gold، اسناد دانشی، skill، گراف و workflow مشترک تغییر نکردند.
- منطق جدید فقط ارکستریشن مسیر کشف و خواندنِ صریح است؛ عامل معنایی، انتخاب خودکار، پاسخ‌سازی، crawler، login، POST یا ارزیاب تجاری اضافه نشده است.

## اصلاح‌های R01 تا R07

| شناسه | تغییر/شاهد | نتیجهٔ پذیرش |
|---|---|---|
| R01 | Profile واقعی G03 R01 و بدنهٔ خام گردشگری از آرشیو مالک بازیابی شدند. Profile با ردیف manifest، اندازه و SHA تطبیق دارد؛ `bank_id=tourism` به همان هویت آزمایش نگاشت شده؛ seed از `source_routes.digital_systems` دقیقاً `https://www.tourismbank.ir/` است. تست کمکی واقعیِ parser روی بدنه موفق شد. | `PARTIAL`: منشأ و parser replay تأیید کمکی شده؛ اجرای قفل‌شدهٔ Core مسدود است. |
| R02 | seedهای پیکربندی از مقصدِ صریح انتخاب‌شده جدا شدند. مقصد باید پیوند مشاهده‌شده با URL، URL والد و hash والد باشد؛ مقصد معتبرِ خارج از seed با همان parser خوانده می‌شود و به seed اضافه نمی‌شود. | تست کمکی مثبت و منفی موفق؛ اجرای قفل‌شده هنوز `BLOCKED`. |
| R03 | بودجهٔ قفل‌شده و thread-safe برای کل مأموریت، میزبان و URL اضافه شد. پیش از هر fetch شبکه تا سقف دو تلاش Core رزرو می‌شود؛ retry در همین سقف است؛ وقتی بودجه تمام شود I/O جدیدی رخ نمی‌دهد. رزرو و شمار واقعی جدا هستند؛ شمار واقعی live چون Core آن را عرضه نمی‌کند `null` می‌ماند. | تست کمکی تکرار، هم‌زمانی، retry و توقف پیش از I/O موفق؛ قفل رسمی `BLOCKED`. |
| R04 | خطای policy از `network_unavailable`، `timeout`، `http_error` با HTTP status، `redirect_limit`، `response_too_large`، `unsupported_content_type` و خطای replay تفکیک و کد اصلی حفظ می‌شود. هیچ خطای شبکه به عدم وجود سامانه تعبیر نمی‌شود. Core علت جزئی DNS/TLS را در `network_unavailable` تفکیک نمی‌کند؛ جزئیات حدس زده نشده‌اند. | تست کمکی خطاها موفق؛ آزمون روی Core/وابستگی‌های قفل‌شده `BLOCKED`. |
| R05 | هر ارجاع URL، میزبان، label، منشأ والد، hash والد، زمان، وضعیت میزبان/مجوز و علت واکشی‌نشدن را نگه می‌دارد. Core context متنی پیرامون anchor برنمی‌گرداند؛ مقدار `context` عمداً `null` است، نه ساخته‌شده. لینک خارجی حذف یا واکشی نمی‌شود. | تست کمکی حفظ لینک خارجی، label و provenance موفق؛ اجرای قفل‌شده `BLOCKED`. |
| R06 | چون Core فعلی مجوز دقیق هر hop را نمی‌تواند اعمال/ثبت کند، `max_redirects=0` fail-closed حفظ شد. مقصد redirect درخواست نمی‌شود. | redirect منفی در MockTransport موفق؛ شاخهٔ redirect مجاز `BLOCKED` و خارج از اثبات این PR است. |
| R07 | قرارداد MCP دو ابزار `digital_systems_discover` و `digital_systems_read_selected` دارد. authorization و منشأ به پاسخ MCP منتقل می‌شود؛ شناسهٔ درخواست واقعی در نبود شمارنده حدس زده نمی‌شود. پاسخ ابزار به `ToolSpec` و `MCPResponse` موجود Core متصل است. | آزمون کمکی adapter/replay دو مرحله‌ای موفق؛ SDK قفل‌شده و اجرای واقعی STDIO `BLOCKED`. |

## مبنای واقعی گردشگری و سامان

### گردشگری

- فایل Profile منبع: `profiles/tourism-g03-r01.json`؛ SHA-256 برابر `327eb80edea9cfc9d0e5e7e82e9fb011e942b1f6d992a4bf66b67c4c6d915eec`.
- ردیف Profile در `PROJECT_FILE_MANIFEST_G03_R01.csv`: ۳٬۲۸۱ بایت؛ هش همان مقدار بالا. هش کل CSV manifest برابر `c68c241860d2a8cd56df7c352ab07007f1494ef06209bf295bc4cf60aae3ed2d`.
- بدنهٔ خام: `evidence/tourism/home.body`، ۸۶٬۲۶۲ بایت، SHA-256 `f254ded711189792ee415edaa47c02c942883cf6a3592854006b96491e4921bd`.
- metadata: `evidence/tourism/home.json`، SHA-256 `aac879882de4f8d09c64028db7bc20a70b1ca57473fb504643421672cf1a7772`; URL درخواست‌شده با seed تطبیق دارد؛ HTTP 200، `text/html`، TLS مقدار تاریخی `default-verified` و زمان `2026-11-29T19:16:22.487047+00:00` است.
- Profile عادی‌شدهٔ Core برای replay در `config/tourism-core-replay-profile.json` است؛ Profile خام آرشیو تغییر نکرده است. parser واقعی Core روی همین بدنه در اجرای کمکی فراخوانی شد و متن و پیوندها استخراج شدند. این تنها replay تاریخی/offline است.

### سامان

شش فایل خام تاریخی سامان در `saman-mcp/evidence/raw/` همزمان با hash-check قبلی، در اجرای کمکی هر شش از parser مشترک عبور کردند. هر شش در وضعیت `offline` هستند. نه دادهٔ زنده‌اند و نه انتظار مستقل Gold.

## مجموعهٔ تست‌ها و وضعیت DS/X

### اجرای کمکی انجام‌شده

از آرشیو مالک `.venv.rar` فقط سورس‌های pure-Python `beautifulsoup4==4.15.0` و `soupsieve==4.1.3` با SHA فایل‌های `RECORD` تأیید و در مسیر موقت `/tmp/shahab-task04-soupsieve-overlay` قرار گرفتند. هیچ بسته‌ای نصب نشد و هیچ فایل آرشیو Windows اجرا نشد. آزمون با Python `3.12.16`، `mcp==1.29.0`، `httpx==0.28.1` و `pydantic==2.13.4` اجرا شد؛ این نسخه‌ها با قفل متفاوت‌اند.

نتیجهٔ اجرای نهایی `unittest discover`: **۲۲ موفق، صفر شکست، یک skip**. ۲۱ آزمون شامل replay parser شش capture سامان، parser بدنهٔ واقعی گردشگری، provenance/هش، جداسازی seed و مقصد، destination مجاز و نامجاز، منع I/O پیش از مجوز، بودجهٔ URL/میزبان/مأموریت و هم‌زمانی، retry، سقف بایت، خطاهای شبکه/timeout/HTTP، عدم دنبال‌کردن redirect و انتقال مجوز/منشأ در adapter است. تست `test_real_stdio_returns_evidence_and_blocks_unapproved_url` به‌علت نبود `mcp.server.mcpserver` در SDK موجود **skip** شد.

این نتیجهٔ کمکی گواه رفتار این نسخه در همین interpreter ترکیبی است؛ اجرای قفل‌شده، CI یا پذیرش رسمی تلقی نمی‌شود.

### ماتریس همهٔ معیارهای ثابت

| معیار | آزمون/کنترل متصل | وضعیت واقعی |
|---|---|---|
| DS-01 | parser seed و بدنهٔ واقعی دو بانک؛ صفر مقصد در discovery | `PARTIAL_OFFLINE`; replay کمکی گذشت؛ قفل رسمی مسدود |
| DS-02 | تکرار URL، label و parent evidence | `PARTIAL`; آزمون کمکی گذشت |
| DS-03 | candidate annotation در برابر ارجاع مبهم | `PARTIAL`; نامزد از هویت/قابلیت جداست؛ آزمون کمکی گذشت |
| DS-04 | مقصد مشاهده‌نشده/مجوز نامنطبق/host نامجاز پیش از I/O | `PARTIAL`; MockTransport کمکی گذشت |
| DS-05 | GET، MIME HTML، TLS موجود Core، سقف بایت و رزرو بودجه | `PARTIAL`; فقط Mock/replay؛ آزمون live مسدود |
| DS-06 | redirect fail-closed و صفر درخواست به مقصد hop | `PARTIAL`; منفی کمکی گذشت؛ hop مجاز `BLOCKED` |
| DS-07 | HTTP 200 مستقل از هویت و قابلیت | `PARTIAL`; منفی کمکی گذشت |
| DS-08 | هویت تأییدنشده، قابلیت حل‌نشده | `PARTIAL`; assertion کمکی گذشت |
| DS-09 | label مبهم/نامزد دلیل قابلیت یا رابطهٔ خدمت نیست | `PARTIAL`; آزمون مبهم کمکی گذشت؛ Gold مستقل موجود نیست |
| DS-10 | network، timeout، HTTP، policy، MIME، size، replay | `PARTIAL`; آزمون‌های کمکی اجراشده؛ DNS/TLS به علت محدودیت کد Core تفکیک‌پذیر نیست |
| DS-11 | `ToolSpec`، adapter دو مرحله‌ای، STDIO و provenance | `BLOCKED`; adapter کمکی گذشت؛ SDK/STDIO قفل‌شده skip شد |
| DS-12 | replay آفلاین و hash/زمان/profile ثابت | `PARTIAL_OFFLINE`; بدنه‌های تاریخی و هش‌دار بررسی شدند |
| DS-13 | عدم خزش، عدم follow link، سقف retry/redirect | `PARTIAL`; آزمون‌های کمکی گذشتند؛ live counter در Core موجود نیست |
| DS-14 | یک کد، تنظیمات و شواهد مستقل بانک‌ها | `PARTIAL`; هر دو بدنه با همان parser کمکی خوانده شدند؛ holdout مستقل نداریم |
| X-01 | عدم agent معنایی/پاسخ‌سازی | `STATIC_REVIEW`; در مسیر آزمایش کد این قابلیت افزوده نشده؛ CI قفل‌شده ندارد |
| X-02 | GET-only | `PARTIAL`; آزمون MockTransport موفق؛ live انجام نشد |
| X-03 | حفظ شواهد و provenance بدون تطبیق با خروجی Gold | `PARTIAL`; هش منابع موجود؛ completeness مرجع مستقل قابل سنجش نیست |
| X-04 | صفر درخواست خارج بودجه و درخواست غیرمجاز | `PARTIAL`; mockهای منفی گذشتند؛ درخواست live صفر، نه شاهد صفر بودن درخواست در شبکهٔ live |
| X-05 | منع ادعای بی‌شاهد دربارهٔ مالکیت/قابلیت/عملیات | `STATIC_REVIEW`; statusها unresolved می‌مانند؛ holdout محتوایی نداریم |
| X-06 | حفظ رگرسیون baseline | `BLOCKED`; آزمون رسمی با قفل دقیق اجرا نشد |
| X-07 | تغییر فقط در پوشهٔ آزمایش | `PASS_STATIC`; فهرست تغییرها فقط زیر `experiments/task04-digital-systems/` |
| X-08 | یک پیاده‌سازی مشترک و جداسازی پیکربندی | `PARTIAL`; دو بدنهٔ واقعی replay شدند؛ جداسازی در اجرای کمکی پوشش دارد |

ماتریس بالا وضعیت طراحی/آزمون کمکی را ثبت می‌کند؛ `PARTIAL` یا `STATIC_REVIEW` برابر `PASS` معیار اصلی نیست.

## آزمون قفل‌شده، CI و شبکهٔ زنده

- قفل `mcp core/requirements.lock` با SHA-256 `37294d602fe5b50dde5fea39a2cce2009a01e29b77776934d9a99b17d083570e` است. مفسر حاضر `mcp 1.29.0` و `httpx 0.28.1` دارد، نه `2.3.0` و `0.29.0`؛ `soupsieve` و Core نصب نیستند؛ `mcp.server.mcpserver` موجود نیست. `pip check` محیط حاضر موفق بود، اما این جایگزین تطبیق lock نیست.
- آزمون کامل قفل‌شده/README در این محیط احراز نشد. آزمون STDIO واقعی نیز اجرا نشد و skip شد؛ skip را قبولی حساب نکردیم.
- workflow مشترک موجود این پوشه را در path filter ندارد؛ workflow جدید خارج از محدوده است. برای commit این remediation status check سبز گزارش نمی‌شود.
- مجوز زندهٔ پیشینی شامل بانک، URL دقیق، GET، سقف درخواست/بایت/زمان و redirect در اختیار نبود. تعداد درخواست زنده در هر بانک صفر است؛ دادهٔ خام گردشگری و replayها historical/offline هستند.
- holdout و Gold مستقل محتوایی برای سامان و گردشگری در شواهد موجود پیدا نشد. خروجی این ماژول جای Gold یا انتظار مرجع قرار نگرفته است.

## بازتولید

محیط باید پیشاپیش با قفل دقیق Core ساخته شده باشد؛ این گزارش نصب dependency را انجام نداده است.

```bash
python -m pip check
PYTHONPATH="mcp core/src:experiments/task04-digital-systems/src" python -B -m unittest discover -s experiments/task04-digital-systems/tests -v
```

برای اجرای زنده ابتدا باید مجوز دقیق URL و سقف‌های آن از مالک گرفته شود؛ این PR مجوز شبکه نیست. redirect مجاز تا وقتی Core مجوز دقیق هر hop را enforce نکند همچنان fail-closed است.

## فهرست فایل‌های این remediation

- تغییر کد/آزمون: `src/task04_digital_systems/pipeline.py`، `pilots.py`، `mcp_adapter.py`، `stdio_server.py`، `tests/test_pipeline.py` و `tests/test_stdio.py`.
- شواهد خامِ بازیابی‌شده: `profiles/tourism-g03-r01.json`، `evidence/tourism/home.body`، `home.json` و `provenance.json`.
- Profile محدود replay: `config/tourism-core-replay-profile.json`.
- مستندات به‌روزشده: `README.md`، همین گزارش، `mission_checkpoint.json` و `execution_ledger.jsonl`.
- فایل قرارداد ثابت و ورودی‌های خارج از مسیر آزمایش تغییر نکردند.

</div>


## خاتمهٔ نهایی با محدودیت‌های مستند ـ تصویب مالک

### اصلاح آزمون STDIO

در `tests/test_stdio.py` علت شکست، assertion نادرست بود: `/next` پس از کشف مشاهده شده، اما مجوز دقیق ندارد؛ کنترل ترتیب ابتدا `destination_not_previously_observed` را برای `/mobile` مجاز ولی مشاهده‌نشده و سپس `mission_authorization_missing` را برای `/next` مشاهده‌شده اما نامجاز برمی‌گرداند. آزمون مثبت کشف و خواندن `/mobile` حفظ شده است. لاگ اولیهٔ مالک ۲۲ موفق و یک خطای assertion از ۲۳ آزمون را نشان می‌دهد؛ تسک خاتمه اجرای هدفمند اصلاح‌شده را `1 test / 3.084s / OK` گزارش می‌کند. در محیط حاضر، فقط همین تست اجرا شد و به‌دلیل نبود `mcp.server.mcpserver` در SDK نصب‌شده `SKIP` شد؛ اجرای محلی `SKIP` قبولی نیست و suite کامل دوباره اجرا نشد.

### اجرای زندهٔ گزارش‌شده توسط مالک

خلاصهٔ owner-run، با زمان کل ۲۳٫۲۳۴ ثانیه از سقف ۱۸۰ ثانیه، ۴ تلاش HTTP از سقف ۸ را گزارش می‌کند: دو تلاش برای هر بانک و یک درخواست GET برای هر URL. مبدأ و مقصد سامان هر دو HTTP 200 بوده‌اند و کشف/خواندن از MCP موفق گزارش شده (`PASS_LIVE_PATH`). در گردشگری، مبدأ `https://www.tourismbank.ir/` پاسخ ۲۰۰ داده، مقصد `/fa/weblink/42898-همراه-بانک.html` پاسخ ۳۰۲ به `/fa/sis_products_services/45616-موبايل-بانك-همراه-بانك.html` داده و redirect دنبال نشده است؛ محتوای مقصد نهایی و provenance آن تأیید نشده. چهار کنترل منفی بدون درخواست اضافه گزارش شده‌اند. شمار تلاش‌ها از hookهای HTTPX بوده، نه packet capture مستقل و نه شمارندهٔ داخلی Core. نتیجهٔ کلی runner `PARTIAL_OR_BLOCKED` است. مجوز اجرا فقط چهار URL دقیق، GET، ۸ تلاش کل، حداکثر ۴٬۰۰۰٬۰۰۰ بایت برای هر پاسخ، ۱۸۰ ثانیه و بدون redirect را شامل می‌شد؛ مجوز منقضی‌شده دوباره استفاده نشده است.

### کنترل منشأ و محدودیت بازبینی artifact

SHA-256 آرشیو `acceptance-runs.rar` با مرجع تسک برابر `19929a7d108ed1197361b1c77a48dfefa4bf42f9c5700598431b09fdc5a3a062` و SHA-256 فایل runner برابر `5674b590a3067ef0c7cadcce5017f47e452c452fcd607d0f446774900efd1a6e` است. فایل runner دقیقاً با همین هش ثبت شده است. ابزار استخراج RAR در محیط حاضر نبود و نصب یا تغییر محیط نیز مجاز نبود؛ بنابراین ادعای manifest `17/17` و سه تطبیق بدنه/metadata در این مرحله از فایل‌های آرشیو مستقل بازتولید نشده و با انتساب «گزارش مالک» ثبت می‌شود. فایل متن پشتیبان، اجرای نخست ناموفق را نشان می‌دهد و لاگ پس از اصلاح هدفمند را در بر ندارد. خلاصهٔ provenance و محدودیت بازبینی در `evidence/owner-live/owner-run-summary.json` است.

### حدود خاتمه و تحویل به تسک ۴.۱

محدودیت‌های باقی‌مانده: redirect مجاز گردشگری بررسی نشده؛ شمار واقعی درخواست در Core موجود نیست؛ خطای DNS/TLS در Core همیشه تفکیک نمی‌شود؛ context پیوندها `null` است؛ Gold/holdout معنایی مستقل نداریم؛ اجرای کامل قفل‌شده و CI برای این تغییر احراز نشده‌اند. پنج مورد تحویلی به تسک یکپارچهٔ ۴.۱ عبارت‌اند از: مجوز hop به hop redirect، شمار واقعی درخواست و بودجهٔ تجمعی، تفکیک DNS/TLS بر پایهٔ علت مشاهده‌شده، حفظ متن پیرامون پیوند، و بازنگری نامزدهای سامانهٔ دیجیتال با شواهد واقعی. این موارد در این PR پیاده‌سازی نشده‌اند. بازسازی بانک گردشگری متعلق به تسک ۵ است.
