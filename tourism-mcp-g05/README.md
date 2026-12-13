# گردشگری G05

در R01 راه‌اندازی مستقیم بدون مرجع سهمیه مسدود بود. در PR17-R02 مسیر آزمون آزمایشی از [راهنمای مشترک میزبان](../mcp%20core/scripts/HOST_AUTHORITY.md) می‌گذرد. میزبان موقت برای تولید نیست. اجرای زنده و پذیرش معنایی هنوز انجام نشده‌اند.

## نصب از ریشهٔ همان commit بازبینی‌شدهٔ PR16 روی Windows با Python 3.12

```powershell
$RepoRoot = (Get-Location).Path
$Bank = Join-Path $RepoRoot 'tourism-mcp-g05'
$BankPython = Join-Path $Bank '.venv\Scripts\python.exe'
py -3.12 -m venv "$Bank\.venv"
$CoreWheel = Join-Path $RepoRoot 'mcp core\dist\shahab_mcp_core-0.2.6-py3-none-any.whl'
$BankWheel = Join-Path $Bank 'dist\bank_tourism_mcp-0.1.2-py3-none-any.whl'
if ((Get-FileHash $CoreWheel).Hash -ne 'e3f3ac79834c4f6287fa591267307699746a01f0da422a80437428817978dc00' -or
    (Get-FileHash $BankWheel).Hash -ne '3e770716af0aa159251b6d1936c84859809bff50e5090e9c6367a13de0cb5b98') { throw 'Wheel mismatch' }
& $BankPython -m pip install -r "$Bank\requirements.lock"
if ($LASTEXITCODE) { throw 'lock' }
& $BankPython -m pip install --no-deps --no-index $CoreWheel $BankWheel
if ($LASTEXITCODE) { throw 'install' }
& $BankPython -m pip check
if ($LASTEXITCODE) { throw 'preflight' }
& $BankPython -I -B -c "import bank_project,shahab_mcp_core,importlib.metadata as m; print(bank_project.__file__,shahab_mcp_core.__file__); assert m.version('shahab-mcp-core')=='0.2.6' and m.version('bank-tourism-mcp')=='0.1.2'"
if ($LASTEXITCODE) { throw 'versions' }
```

## آزمون با میزبان مشترک

در مرحلهٔ سوم، پیش‌بررسی میزبان مشترک برای هستهٔ ۰٫۲٫۶ با خطای `preflight requires current Core` متوقف شد. تا رفع ناسازگاری و موفقیت پیش‌بررسی، اجرای زنده مجاز نیست. نسخهٔ طرح را برای دور زدن بررسی تغییر ندهید.

پس از نصب، از همان ریشه فقط [مسیر مشترک PowerShell](../mcp%20core/scripts/HOST_AUTHORITY.md) را دنبال کنید. برای هر اجرا فقط یک بار در همان راهنما Prepare.ps1 را اجرا کنید. پس از بررسی هویت، مالک باید طرح و سیاست نهایی را مستقل تأیید کند. برای خدمت‌ها و اسناد خارج از seed، پوشش مقصد و هش فهرست را در catalog_reads بررسی کنید. بدون مجوز دقیق یا در صورت تغییر فهرست، دریافت آن مقصد مسدود می‌شود. فقط پس از موفقیت preflight مصوب، capture مشترک را در همان پوشه اجرا کنید.

اجرای مستقیم `python -I -B -m bank_project` با پروفایل زنده و بدون میزبان صرفاً آزمون منفی است و باید با کد ۲ و `request_budget_authority_unavailable` متوقف شود.

## نگهداری خصوصی

در raw.json هر calls[].result.sources[].sha256 را با نام و هش فایل body در evidence/raw و observations فایل json متناظر تطبیق دهید. زمان cache از مشاهدهٔ اولیه است. خطا پیش از دریافت ممکن است بدنه نداشته باشد. trace قابل ارائهٔ runner همان calls است و مسیر داخلی مستقل ثبت نمی‌شود. state در پوشهٔ state همان اجرا می‌ماند. فایل جمع‌آوری‌شده را فقط در مسیر خصوصی تحویل دهید.

```powershell
$Files = @($Plan,$Policy,"$Run\config\bank_profile.json","$Run\raw.json","$Run\host.jsonl","$Run\preflight.json","$Run\identity.json")
$Files = @($Files | Where-Object { Test-Path -LiteralPath $_ })
if (Test-Path "$Run\evidence\raw") { $Files += "$Run\evidence\raw" }
Compress-Archive -LiteralPath $Files -DestinationPath "$Run\private-review.zip"
```

## آفلاین

از داخل پوشه بانک با Python نصب‌شده و دو مسیر خصوصی مطلق، دستورهای زیر را اجرا کنید. فایل ورودی هرگز در Git قرار نگیرد. فایل `offline.json` در ریشهٔ بسته، طرح تاریخی ۰٫۲٫۵ است. بازپخش ۰٫۲٫۶ با `tests/prepare_replay.py` و پروفایل `config/offline.json` انجام می‌شود. از بازپخش در اجرای زنده استفاده نکنید.

```powershell
& $BankPython -I -B tests/prepare_replay.py $PrivateArchive $NewLab
& $BankPython -I -B tests/installed.py $NewLab
& $BankPython -I -B tests/fixtures.py
& $BankPython -I -B tests/prepare_replay.py $PrivateArchive "$NewLab-rss038" --rss038
& $BankPython -I -B tests/installed.py "$NewLab-rss038"
```

## شاهد ارزیابی دستی مالک

آزمون ۲۰ سؤال در اختیار مالک است. برای هر پاسخ، شناسه سؤال و فراخوانی، ورودی، انتظار مستقل، نتیجه و دلیل داوری، مسیر trace و هش منبع را در برگه خصوصی نگه دارید. اگر فراخوانی از طریق کلاینت دستی است، متن کامل درخواست و پاسخ ساختاریافته، زمان و خطاهای کلاینت را جداگانه صادر کنید. recorder فقط بدنه‌های پذیرفته‌شده را ثبت می‌کند. پاسخ MCP یا داوری دستی را به آن نسبت ندهید. تا پیش از اجرای هارنس، وضعیت داوری خودکار NOT_RUN است.

برای بررسی بایت‌ها در همان مسیر خصوصی پس از اجرای مجاز و قبل از بایگانی، از این کنترل استفاده کنید.

```powershell
$Raw = Join-Path $Run 'evidence\raw'
$Bodies = @(Get-ChildItem -LiteralPath $Raw -Filter '*.body' -File -ErrorAction Stop)
if (!$Bodies.Count) { throw 'No recorded bodies' }
foreach ($Body in $Bodies) {
  $Meta = [IO.Path]::ChangeExtension($Body.FullName,'json')
  if ((Get-FileHash $Body.FullName -Algorithm SHA256).Hash -ne $Body.BaseName -or !(Test-Path -LiteralPath $Meta)) { throw $Body.Name }
  Get-Content -Raw -Encoding UTF8 $Meta | ConvertFrom-Json | Out-Null
}
```

این کنترل وجود و هش فایل را می‌سنجد. تطبیق URL، observed_at، operation و وضعیت پاسخ با observations و ثبت موارد بدون بدنه جداگانه لازم است. اگر raw.json تولید نشده، در فرمان بایگانی به جای آن مسیر خروجی کلاینت را بدهید و برگه داوری را اضافه کنید. بسته را در مخزن عمومی یا تبادل عمومی بارگذاری نکنید.
