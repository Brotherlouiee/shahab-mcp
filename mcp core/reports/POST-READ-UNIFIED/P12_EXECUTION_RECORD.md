<div dir="rtl">

# رسید اجرای P12

**وضعیت:** `PARTIAL`؛ شواهد ممکن تکمیل شده‌اند، اما چند ردیف P12 همچنان GAP دارند و E03.3 طبق معیار تاریخی `P06_EVIDENCE_INSUFFICIENT` است. این رسید پذیرش کل requirement، خانواده‌ها یا L3 را ادعا نمی‌کند.  
**شاخه:** `mission/p12-session-cookie-form-browser`  
**پایه:** `b1fdf97ecab36aa0a106ba61d1b510ed1a27cf77`  
**رأس CI:** `4c16cef294917388cfdcfc0d113e545b2a3788c8`  
**معیار فعال R01:** `P12_Q07_A10_CRITERIA_v1.1.md` — SHA-256: `28d26726d4ed8b3e3a3736fb45b58ef82bfe0aea7ca2db35b66b3d64207320b0`. تصمیم مالک گزینهٔ A در commit `a8e2a959011fd8e5d08520329db62a01274bc749`، blob `9e714d4d2f0cff80a848c3a17c1c43adc3c29b5f` ثبت شده است.

## اجرای تازه

- اجرای نصب wheel کاندید و آزمون‌های P12 در Windows و Linux: [CI شمارهٔ ۸](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50667703311).
- Linux job `156344466262`: **۶۵/۶۵ PASS**. [لاگ](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50667703311/job/156344466262)
- Windows job `156344466472`: **۶۵/۶۵ PASS**. [لاگ](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50667703311/job/156344466472)
- هر دو lane wheel همین شاخه را ساختند و نصب کردند، import از `site-packages` را احراز کردند و آزمون‌های policy/HAR/legacy، cookie scope، فرم و binding، دو projection error case، observed-v1، grammar و اندازهٔ wire، TLS دقیق و XML را اجرا کردند. آزمون تازه شامل مرز موجود ۴۰۹۶ بایت و رد یک بایت بیش از آن است؛ سقف تازه‌ای تعریف نشده.
- آزمون observed-v1 از receipt/send ثبت‌شده به‌عنوان oracle استفاده کرد؛ CookieJar و header خروجی دقیق را سنجید. این fixture/loopback evidence است، نه مشاهدهٔ زندهٔ بانک.
- هیچ runtime، dependency، کد محصول، سیاست P08، PR22 یا ترافیک بانکی تغییر نکرد.

## Crosswalk محدود

| مورد | شاهد و نتیجه | باقی‌مانده و حد اعتبار |
|---|---|---|
| R01 | `PASS_WITHIN_SCOPE` برای تصمیم محدود مالک: آزمون نصب‌شده ورودی تکراری bare `HttpOnly`، یک کوکی مؤثر در jar و header خروجی را تطبیق می‌دهد؛ آزمون‌های جداگانه شکل خراب/تعارض، legacy و scope را حفظ می‌کنند. معیار v1.1 و هش آن در رجیستر pin شد. | فقط همین زیررفتار؛ کل R01 و E03.1/E03.2/U06 بسته نیستند. |
| R02 | `PASS_WITHIN_SCOPE`: grammar و اندازهٔ wire آزموده شد، از جمله مرز جاری ۴۰۹۶ بایت و رد یک بایت اضافه؛ slot و TLS peer دقیق نیز در آزمون‌های موجود بررسی شدند. | ماتریس کامل نام/اندازه و همهٔ تعامل‌های Host/slot بسته نیست. |
| R03 | `PASS_WITHIN_SCOPE`: quoted/empty/long، boundary جاری و عدم echo مقدار malformed در مجموعهٔ اجراشده حضور دارند. | چرخهٔ عمر کامل و پوشش جامع redaction/بودجه ثابت نشده است. |
| R04 | `PASS_WITHIN_SCOPE`: Pathهای نمونه و تطبیق scope/درخواست اجرا شدند. | canonicalization تمام شکل‌های نامعتبر، مرزهای همسایه و ترکیب کامل مسیرهای P12 اثبات نشده است. |
| R05 | `PASS_WITHIN_SCOPE`: token/body دقیق، طول و lifetime binding با آزمون نصب‌شده اجرا شدند. | همهٔ محل‌ها و schemaهای واقعاً مصرف‌شده با oracle کامل تثبیت نشده‌اند. |
| R06 | `PASS_WITHIN_SCOPE`: BOM، declaration، چند encoding و رد DTD/XInclude در مسیرهای آزموده‌شده PASS شدند. | تمام مسیرهای decode مصرف‌شده و differential جامع ادعا نمی‌شوند. |
| R07 | `GAP`: کنترل‌های static/fixture، disabled/associated/submitter و normalization آزموده شدند. | مرجع مستقل مرورگر و differential واقعی در محیط فعلی در دسترس نبود؛ ادعای browser semantics نداریم. |
| R08 | `PASS_WITHIN_SCOPE`: آزمون‌های موجود توسعهٔ جدول رابطهٔ فرم و پذیرش جدول بزرگ‌ترِ تأییدشده PASS شدند. | سیاست یا سقف تازه‌ای ایجاد نشد؛ این شاهد P08 را بازطراحی یا همهٔ هزینهٔ تجمعی را اثبات نمی‌کند. |
| R09 | `PASS_WITHIN_SCOPE` برای رفتارهای legacy و extension موجود در آزمون‌های اجراشده؛ رفتار legacy دست‌نخورده ماند. | ماتریس کامل extension/partition/legacy خارج از بردارهای آزموده‌شده باز است. |
| R10 | `PASS_WITHIN_SCOPE`: توالی observed-v1، receive/state/send و عدم ورود slotهای ignore/خارج از allowlist به header بازتولید شد. | ضرورت مستقل هر کوکی نگه‌داشته‌شده هنوز اثبات نشده است. |
| R11 | `PASS_WITHIN_SCOPE`: raw/HAR presence، present-empty و malformed redaction اجرا شدند. | هم‌ارزی کامل absent/missing، partial-only و همهٔ نمایش‌های HAR با مرجع مستقل کامل نشده است. |
| R12 | `GAP`: دو projection error case موجود در هر دو OS PASS شدند، اما challenge/error مسیر P12 احراز نشد. | Host-pinned diagnostics به manifest ثابت `wheel-0.2.7.dev13-manifest.json` نیاز دارد که در پایه موجود نیست؛ challenge/error واقعی بانک بررسی نشد و هیچ پاسخ خطایی موفقیت فرض نشد. |

هر PASS بالا فقط به شاهد/بردار نام‌برده محدود است و status کلی R01–R12 را به قبولی requirement ارتقا نمی‌دهد.

## E03.3 و آمادگی ادغام

در موجودی ابزار مرورگر، فقط یک browser instance متصل و contextهای آن قابل مشاهده بود؛ دو top-level browser context مستقلِ قابل اجرا همراه با مرجع مستقل oracle فراهم نبود. بنابراین E03.3 با معیار تاریخی SHA-256 `7a9405bec62c3a4f94e0549e5907bb7f1ef0bd2caeecc3418282acfe96dfff95` در `P06_EVIDENCE_INSUFFICIENT` باقی می‌ماند. runtime یا وابستگی تازه‌ای اضافه نشد.

**PR32 همچنان draft و ادغام‌نشده است.** موارد مانع آمادگی ادغام عبارت‌اند از نبود oracle مستقل مرورگر برای R07/E03.3، و نبود شاهد قابل‌بازتولید challenge/error در R12؛ diagnostics قدیمی نیز به manifest ثابتِ موجود در پایه نیاز دارد. این موارد از شکاف‌های شواهد معیارهای موجودند، نه گیت‌های تازه. تفاوت A10 مانع نیست و معیار فعال R01 اکنون با تصمیم مالک همسو و pin شده است. P13 آغاز نشده، چون PR32 هنوز ادغام نشده است.

</div>