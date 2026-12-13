# گردشگری G05

وضعیت فعلی PARTIAL است. اجرای زنده مجاز نشده است. در این نسخه runner عمومی مرجع سهمیهٔ اتمیک را به سرور تزریق نمی‌کند و شرط اجرای صفحهٔ دوم را ندارد. پیش از احراز این موارد و تأیید مالک طرح را اجرا نکنید. اسکریپت آماده‌سازی فقط DRAFT می‌نویسد.

## نصب از ریشهٔ شاخهٔ PR 16 روی Windows با Python 3.12

```powershell
$RepoRoot = (Get-Location).Path
$Bank = Join-Path $RepoRoot 'tourism-mcp-g05'
$BankPython = Join-Path $Bank '.venv\Scripts\python.exe'
py -3.12 -m venv "$Bank\.venv"
$Run = & "$Bank\Prepare.ps1"
$Plan = Get-Content -Raw -Encoding UTF8 "$Run\draft.json" | ConvertFrom-Json
& $BankPython -m pip install -r "$Bank\requirements.lock"
if ($LASTEXITCODE) { throw 'lock' }
& $BankPython -m pip install --no-deps --no-index $Plan.core_wheel.path "$Bank\dist\bank_tourism_mcp-0.1.0-py3-none-any.whl"
if ($LASTEXITCODE) { throw 'install' }
& $BankPython -m pip check
if ($LASTEXITCODE) { throw 'preflight' }
& $BankPython -I -B -c "import bank_project,shahab_mcp_core,importlib.metadata as m; print(bank_project.__file__,shahab_mcp_core.__file__); assert m.version('shahab-mcp-core')=='0.2.5' and m.version('bank-tourism-mcp')=='0.1.0'"
if ($LASTEXITCODE) { throw 'versions' }
$ApprovedLivePlan = Join-Path $Run 'approved.json'
$UniqueRawOutput = Join-Path $Run 'raw.json'
```

برای هر اجرا مسیر جدید از Prepare.ps1 بگیرید. approved.json نسخهٔ تصویب‌شدهٔ همان draft با APPROVED و approval_ref واقعی است. تغییر مسیر اجرا نیازمند تطبیق دوباره است. فرمان زیر فقط پس از رفع موانع گزارش و تصویب است. سقف ۶۰۰ ثانیه و فقط خواندن عمومی مجاز است. این فرمان روی Windows در ابر اجرا نشده است.

```powershell
& $BankPython -B (Join-Path $RepoRoot 'mcp core\scripts\run_20q_acceptance.py') --plan $ApprovedLivePlan --output $UniqueRawOutput
```

## نگهداری خصوصی

در raw.json هر calls[].result.sources[].sha256 را با نام و هش فایل body در evidence/raw و observations فایل json متناظر تطبیق دهید. زمان cache از مشاهدهٔ اولیه است. خطا پیش از دریافت ممکن است بدنه نداشته باشد. trace قابل ارائهٔ runner همان calls است و مسیر داخلی مستقل ثبت نمی‌شود. state در پوشهٔ state همان اجرا می‌ماند. فایل جمع‌آوری‌شده را فقط در مسیر خصوصی تحویل دهید.

```powershell
$Files = @($ApprovedLivePlan,$UniqueRawOutput,$Plan.profile_path)
if (Test-Path "$Run\evidence\raw") { $Files += "$Run\evidence\raw" }
Compress-Archive -LiteralPath $Files -DestinationPath "$Run\private-review.zip"
```

## آفلاین

از داخل پوشه بانک با Python نصب‌شده و دو مسیر خصوصی مطلق، دستورهای زیر را اجرا کنید. فایل ورودی هرگز در Git قرار نگیرد. در offline.json مسیرهای تاریخی اجرای ابری ثبت شده‌اند. برای تکرار روی میزبان دیگر، در یک نسخه خصوصی مسیرهای project_root، profile_path، python و core_wheel.path را متناسب با میزبان و آزمایشگاه خالی تنظیم کنید. از بازپخش در اجرای زنده استفاده نکنید.

```powershell
& $BankPython -I -B tests/prepare_replay.py $PrivateArchive $NewLab
& $BankPython -I -B tests/installed.py $NewLab
& $BankPython -I -B tests/fixtures.py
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
