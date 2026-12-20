<div dir="rtl">

# رسید اجرای P12

**وضعیت:** شواهد موارد هدف P12، از جمله R07/E03.3 و R12، در اجرای نهایی Windows/Linux ثبت و احراز شدند. همهٔ نتیجه‌ها فقط در دامنهٔ آزمون‌های ثبت‌شده معتبرند؛ پذیرش گسترده‌تر خانواده‌ها یا L3 ادعا نمی‌شود. این رسید پذیرش کل requirement، خانواده‌ها یا L3 را ادعا نمی‌کند.  
**شاخه:** `mission/p12-session-cookie-form-browser`  
**پایه:** `b1fdf97ecab36aa0a106ba61d1b510ed1a27cf77`  
**رأس نهایی CI:** `c9868b9e8f1400759c68560fd4f1a9d23d0de6e6`  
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
| R07 | `PASS_WITHIN_SCOPE`: آزمون نصب‌شده با Chrome واقعی روی هر دو سیستم‌عامل، FormData مرورگر را با parser محصول مقایسه کرد و cookie isolation را بین دو CDP BrowserContext سنجید. | فقط فرم fixture و دو context ایجادشده در CI؛ پوشش همهٔ رفتارهای مرورگر یا کل E03.3 فراتر از همین oracle ادعا نمی‌شود. |
| R08 | `PASS_WITHIN_SCOPE`: آزمون‌های موجود توسعهٔ جدول رابطهٔ فرم و پذیرش جدول بزرگ‌ترِ تأییدشده PASS شدند. | سیاست یا سقف تازه‌ای ایجاد نشد؛ این شاهد P08 را بازطراحی یا همهٔ هزینهٔ تجمعی را اثبات نمی‌کند. |
| R09 | `PASS_WITHIN_SCOPE` برای رفتارهای legacy و extension موجود در آزمون‌های اجراشده؛ رفتار legacy دست‌نخورده ماند. | ماتریس کامل extension/partition/legacy خارج از بردارهای آزموده‌شده باز است. |
| R10 | `PASS_WITHIN_SCOPE`: توالی observed-v1، receive/state/send و عدم ورود slotهای ignore/خارج از allowlist به header بازتولید شد. | ضرورت مستقل هر کوکی نگه‌داشته‌شده هنوز اثبات نشده است. |
| R11 | `PASS_WITHIN_SCOPE`: raw/HAR presence، present-empty و malformed redaction اجرا شدند. | هم‌ارزی کامل absent/missing، partial-only و همهٔ نمایش‌های HAR با مرجع مستقل کامل نشده است. |
| R12 | `PASS_WITHIN_SCOPE`: آزمون‌های diagnostics نصب‌شده برای F01/F02/F05 و خطای HTTP 403 در Host/STDIO با wheel و manifest همان candidate اجرا شدند. | بردارهای خطای محلی و diagnostics انتخاب‌شده؛ challenge واقعی بانک یا کل finding R12 اثبات نشده است. |

هر PASS بالا فقط به شاهد/بردار نام‌برده محدود است و status کلی R01–R12 را به قبولی requirement ارتقا نمی‌دهد.

## E03.3 و آمادگی ادغام

در موجودی CUA فقط یک مرورگر `Chrome` از نوع `cdp` با شناسهٔ `1` و یک تب `chrome://newtab/` دیده شد. API نمایان‌شده نسخهٔ Chrome را گزارش نمی‌کند و فقط ساخت تب را مستند می‌کند؛ API ساخت context مستقل ندارد. تلاش read-only برای `chrome://version/` به‌علت سیاست URL داخلی رد شد و دور زده نشد. پس دو top-level context و oracle مستقل در امکانات موجود احراز نشدند؛ E03.3 طبق معیار تاریخی SHA-256 `7a9405bec62c3a4f94e0549e5907bb7f1ef0bd2caeecc3418282acfe96dfff95` در `P06_EVIDENCE_INSUFFICIENT` می‌ماند.

## بررسی منابع تاریخی R12

- در درخت پایهٔ `b1fdf97ecab36aa0a106ba61d1b510ed1a27cf77` و رأس جاری قبل از این ثبت، فایل `mcp core/reports/POST-READ-UNIFIED/wheel-0.2.7.dev13-manifest.json` وجود ندارد؛ جست‌وجوی تاریخچه برای همین مسیر نیز نتیجه نداد.
- آزمون موجود `test_session_cookie_diagnostics.py` شامل F01/F02/F05 است و از peer محلی TLS و مسیر واقعی STDIO/Host استفاده می‌کند. رسید `diagnostics12.txt` با blob `b5515b9b21330d5a6492b830591b226864c6a01b` ثبت تاریخی ۳ آزمون PASS دارد؛ اما `preflight.json` با blob `1605926c91eb4633afd72d93762eec3803c0db9d` آن را به candidate commit `00fc463d5fa8021e9f44e4d69759263be363d662` وصل می‌کند و صریحاً `acceptance: NOT_ASSESSED` است. این شاهد جاری P12 نیست.
- جست‌وجوی کامل artifactهای GitHub یافت که artifact شمارهٔ `17354750889` از run `50597632026` در رأس `f695f39a696657859d62ee95f84b460fe66f0083` شامل مسیر دقیق manifest در ZIP است. SHA-256 آرشیو `7451b79b9f7e785c21c85389281d7205e4caaad0fced0935d6d68893f47bc89a` با GitHub برابر است؛ SHA-256 خود manifest `fa7080f46b21c867987a791acf4bee58e0ca98bd2ffff3bf955fa30466bec294` است. نسخه `0.2.7.dev13`، وضعیت `CANDIDATE_PENDING_OWNER` و SHA-256 چرخ `a8bd3332279549550d17389d4081c5cbe96be117441bf82b9aad64554c480979` با ۱۶۳٬۷۸۱ بایت از داخل همان آرشیو دقیقاً با manifest تطبیق دارد.
- این manifest معتبرِ تاریخی است، اما برای رأس P12 قابل‌استفاده نیست: مقایسهٔ commit آن با پایهٔ P12 نشان می‌دهد `read_destination.py` و `read_plan.py` پس از ساخت آن تغییر کرده‌اند. اجرای diagnostics با manifest قدیمی یا جعل/جایگزینی pin برای wheel تازه، هویت candidate فعلی را ثابت نمی‌کند. run تازهٔ P12 شمارهٔ ۸ نیز artifact چرخ/manifest بارگذاری نکرده است.

در اجرای CI شمارهٔ ۱۲، workflow برای هر سیستم‌عامل از wheel ساخته‌شده manifest همان candidate را تولید کرد، wheel را در venv diagnostics نصب کرد، آزمون‌های F01/F02/F05 و خطای HTTP 403 را اجرا کرد و wheel/manifest را به‌عنوان artifact منتشر کرد. هر دو lane موفق شدند: ۶۵/۶۵ آزمون P12 و ۴/۴ آزمون diagnostics. آزمون 403 از peer محلی TLS است و ترافیک بانکی یا challenge واقعی نیست؛ بنابراین R12 فقط برای بردار خطای بازتولیدشدهٔ P12 به `PASS_WITHIN_SCOPE` ارتقا می‌یابد.

- رأس آزموده‌شده: `2acd0c397647417174848c85fed613fa0bd7a47f`؛ run: [50675486780](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50675486780).
- Linux: job `156368955256`; wheel SHA-256 `6a24b92b9b8de916f65d65cd7c9f64c5e709c3d8153c6a6c9d5522a8f4dbc6ad`; manifest SHA-256 `7350e3957ff59ac70519e853ca271fe42887346e87980f32f10f5125f7cafa6a`; artifact `17385593515`.
- Windows: job `156368954642`; wheel SHA-256 `4591b24eab5ebfaf3feda80e3e5f5c48066e42980643a59a98af80ae47289195`; manifest SHA-256 `20357bac4c6782e3f59b8611f667a30c9efa75fd9e68fd5d04b8e4a94b915e48`; artifact `17385409363`.
- runner موجود، نسخهٔ نصب‌شده، wheel و manifest هر lane را با هم تطبیق داد؛ تفاوت هش‌های دو OS حفظ شده و هر artifact به build همان lane مربوط است.
- این شواهد R12 را به قبولی کل خانواده/requirement تعمیم نمی‌دهد و هیچ challenge واقعی بانک را اثبات نمی‌کند.

## اجرای نهایی هر دو سیستم‌عامل

اجرای نهایی [CI شمارهٔ ۱۸](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50676884148) روی رأس `c9868b9e8f1400759c68560fd4f1a9d23d0de6e6` در هر دو سیستم‌عامل موفق شد:

- Linux، job `156373372775`: **۶۶ آزمون اصلی و ۴ آزمون diagnostics موفق**؛ Chrome `159.0.8154.58`؛ دو BrowserContext مستقل و کوکی `ctx=alpha` فقط در context اول؛ artifact `17386038961`.
- Windows، job `156373373084`: **۶۶ آزمون اصلی و ۴ آزمون diagnostics موفق**؛ Chrome `159.0.8154.59`؛ دو BrowserContext مستقل و کوکی `ctx=alpha` فقط در context اول؛ artifact `17385489786`.
- هش wheel/manifest لینوکس: `5b751433babfe3b4f5447ac34882bb10fad4da7b2ed81325580c008595484b98` / `82832790f9699aa1042165bbcb6e51099ffa26eab841ab84c9d00965ee2c3bf8`.
- هش wheel/manifest ویندوز: `d612f34f40c5e3ccf12e806f8ee3e3e381db130ba2b3c9071004732e25127023` / `489fe75e0e3af48d5aea450612fb936d474681ad97963a23db1fc66bcc825494`.
- R12 شامل diagnostics متصل به wheel/manifest همان candidate و خطای HTTP 403 بازتولیدشده در peer محلی است؛ CAPTCHA یا challenge واقعی بانک ادعا نشده است.
- ترافیک بانکی زنده‌ای انجام نشد و هیچ کد محصول، dependency، سیاست P08، PR22 یا معیار مصوب تغییر نکرد.

R07/E03.3 دیگر GAP ناشی از نبود مرورگر نیست: oracle مرورگر و دو context واقعی در CI احراز شدند. حدود هر PASS در crosswalk حفظ شده‌اند.

</div>