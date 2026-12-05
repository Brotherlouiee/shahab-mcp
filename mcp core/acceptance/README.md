# هارنس مستقل پذیرش MCP بانک‌ها

این هارنس در `mcp core/acceptance/` قرار دارد و به سورس زمان اجرای هسته، Wheelهای موجود، Profileهای سامان/گردشگری یا اسکیل دست نمی‌زند. قرارداد ارتباط، MCP SDK و STDIO واقعی است؛ داده‌های آزمون مصنوعی فقط برای آزمودن خود هارنس‌اند.

## اجرا

از ریشه مخزن در PowerShell:

```powershell
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank saman -Mode offline
```

این فرمان در اجرای نخست محیط مستقل هارنس را از `requirements.lock` آماده می‌کند و در صورت نبود محیط بانک، محیط جداگانه بانک سامان را با قفل خود بانک نصب می‌کند. حالت آفلاین سامان فقط از captureهای هش‌سنجی‌شده `saman-mcp/evidence/raw` استفاده می‌کند و در نبود آن‌ها fail-closed است.

```powershell
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank saman -Mode live -LiveAcknowledgement YES
```

حالت زنده به تأیید صریح بالا نیاز دارد و فقط Profile/منابع بانک را به کار می‌گیرد. هارنس حداکثر ۱۵ فراخوانی MCP، timeout هر ابزار و سقف اندازه خروجی دارد، اما **کنترل egress کل فرایند MCP در سطح سیستم‌عامل را اعمال نمی‌کند** و تعداد GET داخلی هر ابزار را نیز نمی‌شمارد. پیش از پذیرش زنده باید سیاست خروجی مجاز میزبان/شبکه مالک، فقط HTTPS/TLS و مقصدهای رسمی را محدود کند؛ نتیجه هارنس به‌تنهایی این کنترل سراسری را اثبات نمی‌کند.

منبع کد گردشگری هنوز در `main` نیست. Profile آن به PR3 با commit `59768dd94d186ee09b270f7a95525f74644cd3f8` و Wheel تاریخی با SHA-256 `be0429b5917a10f303b80036114368e7deb0662f238bdf49f8dd6e043095608f` اشاره می‌کند. پس از دریافت آن commit در یک worktree جداگانه، از ریشه مخزن:

```powershell
git fetch origin pull/3/head:refs/remotes/origin/pr-3
git worktree add --detach '..\shahab-mcp-tourism-g01' 59768dd94d186ee09b270f7a95525f74644cd3f8
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank tourism -BankProjectRoot '..\shahab-mcp-tourism-g01\Gardeshgari-MCP' -Mode live -LiveAcknowledgement YES
```

فرمان آفلاین گردشگری فعلاً اجرا را رد می‌کند؛ برای این checkout سازوکار replay آفلاین fail-closed در دسترس نیست. پس از ساخت و اعتبارسنجی چنین replayای، باید Profile صریحاً به guard آفلاین معتبر مجهز شود. این هارنس هیچ درخواست زنده بانکی را در CI یا محیط ابری اجرا نمی‌کند.

برای مشاهده مستقل محتوای مرجع، حداکثر سه URL صریح در هر نوبت مجاز است:

```powershell
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank saman -Mode reference -ReferenceUrl 'https://www.sb24.com/'
```

جمع‌آورنده فقط GET می‌فرستد، TLS استاندارد را اعتبارسنجی می‌کند، DNS غیرعمومی، scheme/host خارج allowlist و queryهای حساس را رد می‌کند، هر redirect را دوباره بررسی می‌کند، سقف ۱ مگابایت/URL و timeout ۱۲ ثانیه دارد و retry/crawl ندارد. خروجی بدنه در پوشه محلی اجرای یکتا می‌ماند؛ آن را به GitHub منتقل نکن. مرجع مستقل به‌تنهایی صحت استخراج MCP را ثابت نمی‌کند.

## ارزیابی و شواهد

```powershell
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank fixture -Mode offline
python -B -m unittest discover -s 'mcp core/acceptance' -p 'test_*.py' -v
```

Profileها باید دقیقاً ۱۵ ابزار داشته باشند. آرگومان هر فراخوانی با schema دریافتی از `tools/list` سنجیده می‌شود؛ شناسه‌های وابسته فقط از خروجی همان اجرا resolve می‌شوند. هر ابزار مستقل ثبت می‌شود و خطای یک ابزار آزمون بقیه را متوقف نمی‌کند. ارزیاب از assertionهای exact/schema/coverage/uniqueness/freshness پشتیبانی می‌کند. تطبیق مالی خودکار محافظه‌کار است؛ تبدیل ریال/تومان یا ابهام به PASS تبدیل نمی‌شود.

رکورد Gold باید معیار، مقدار مورد انتظار و مسیر آن، URL/گزیده منبع، زمان مشاهده، SHA-256 snapshot، سطح تأیید، روش استخراج و دامنه پوشش داشته باشد. داده‌های تاریخی فعلی به Gold مستقل ارتقا داده نشده‌اند؛ بنابراین هر دو بانک `GOLD_PENDING` هستند و هیچ درصد/نمره پذیرش مصنوعی تولید نمی‌شود. نتیجه موفق transport با معنای `TRANSPORT_OK_OFFLINE` ثبت می‌شود و معادل قبولی زنده یا معنایی نیست.

هر اجرا در مسیر یکتا زیر `acceptance-runs/` گزارش فارسی، JSON، ledger فراخوانی‌های پالایش‌شده، SHA-256 manifest و ZIP شواهد می‌سازد. خروجی زنده ممکن است متن عمومی بانک داشته باشد و خودکار commit/push نمی‌شود. گزارش ارسالی این PR فقط fixtureهای ساختگی و وضعیت‌های محدودیت را دارد.

برای گردشگری، Profile ورودی بدون تغییر بایت‌به‌بایت در پوشه همان اجرا قرار می‌گیرد تا `state/` و `evidence/` نسبی Core از checkout پروژه جدا بمانند. این دایرکتوری‌های state/evidence در ZIP اجرا وارد نمی‌شوند؛ Profile کپی‌شده و هش آن در manifest/گزارش می‌آید.

## مبنای نسخه و محدودیت‌ها

- سامان: منبع `main` در مبنای G01 برابر `d7ad683cb29246ac12710976fcdc8b460cef7bab`، بسته `shahab-saman-public-mcp==0.1.0`، قفل وابستگی با SHA-256 `6bb5c192377f8dff703b699951322d4f2c2d15339bbfc4bb37d271a0b85ccc72`، Profile رسمی در مانیفست پروژه.
- گردشگری: منبع و artifact در PR3، Profile هش `7e38a7e438154de10e264ce401fe45368cb52e6c52a5e3ea810ad42813439464`، قفل وابستگی با SHA-256 `3b3896dd6ad03625a5b4d7eb393fee86ce54a897df3ceb5ab7166626ca6e39fa`، Wheel Core پایدار `0.2.4` با SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`.
- سؤال‌نامه دقیق و مصوب ۲۰ سؤالی برای هر دو مبنا در این checkout احراز نشده است؛ طرح draft/تاریخی جایگزین آن نمی‌شود.
- امتیازهای وزنی ۱۰/۱۵/۳۵/۲۰/۱۰/۱۰ صرفاً پیشنهاد سند مأموریت بودند و در این PR به‌عنوان معیار مصوب اجرا نشده‌اند.
- CI Linux/Windows فقط هارنس، fixture و PowerShell launcher را می‌آزماید؛ آزمون بانک زنده/مالک نیست.

## کدهای خروج

- `0`: فهرست ابزارها، runtime مورد انتظار و فراخوانی‌های تعریف‌شده بدون شکست چارچوب.
- `1`: خطای transport، assertion، artifact/runtime یا ابزار.
- `3`: حالت اجرا نیازمند تأیید صریح یا انتخاب collector جداگانه است.
- `4`: Profile، dependency یا artifact برای اجرا آماده نیست.
