# هارنس پذیرش MCP بانکی شهاب — راهنمای G03

این ابزار برای سنجش مستقل سه baseline طراحی شده است: سامان ۰٫۱٫۰، گردشگری PR3 با نسخهٔ ۰٫۱٫۰/Core ۰٫۲٫۴، و گردشگری Wheel ۰٫۲٫۸/Core ۰٫۲٫۳. Profileهای بانک مستقل می‌مانند. هیچ fixture به‌عنوان آزمون بانک واقعی معرفی نمی‌شود؛ خروجی موفق MCP نیز به‌تنهایی PASS معنایی نیست.

## وضعیت و مفهوم modeها

- `preflight`: بررسی Profile، runtime و artifact بدون شروع سرور یا شبکه؛ گزارش expected/observed در JSON می‌سازد.
- `offline`: اجرای fixture آفلاین یا replay محافظت‌شده‌ای که Profile صریحاً اجازه داده باشد. fixture فقط قرارداد/transport هارنس را می‌آزماید.
- `reference`: GET صریح به URLهای تأییدشده؛ فقط با تأیید روشن مالک، allowlist، کنترل redirect و بودجهٔ محدود.
- `live`: اجرای smoke پروفایل بانک؛ فقط در رایانهٔ مالک، پس از کنترل هویت artifact و اعمال محدودیت egress بیرونی.
- `replay`: بازتحلیل فایل‌های ذخیره‌شده با `reevaluate_capture.py`؛ بدون server و بدون شبکه.

نسخهٔ smoke همچنان رفتار قبلی و سقف ۱۵ فراخوانی را حفظ می‌کند. مسیر Full اکنون به‌صورت آفلاین و fixture-only قابل اجراست؛ برنامه ۲۲۵ سناریو را در ۱۵ دستهٔ حداکثر ۱۵تایی expand می‌کند. بر مبنای قراردادهای فعلی، ۲۴ سناریو قابل اجرای fixture، صفر مورد `NOT_APPLICABLE` و ۲۰۱ مورد به‌دلیل ورودی، operator یا وابستگی نامعلوم `BLOCKED` هستند. مورد مسدود با حدس یا فراخوانی ساختگی به اجرا تبدیل نمی‌شود. آزمون Full هیچ رفتار واقعی بانک را ثابت نمی‌کند و semantic برای همهٔ موارد `GOLD_PENDING` می‌ماند. اجرای live یا reference از این مسیر وجود ندارد.

## اجرای Full آفلاین

از PowerShell در ریشهٔ checkout، با Python قفل‌شدهٔ harness:

```powershell
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank fixture -Suite full -Mode offline -HarnessPythonPath 'E:\SHAHAB-MCP\acceptance-pr8\.mcp-acceptance-venv\Scripts\python.exe' -Output 'acceptance-full'
```

این فرمان ابتدا plan را از فایل‌های معیار، منابع و Profileهای hash-pin شده می‌سازد و بعد فقط batchهای قابل اجرا را به fixture STDIO محلی می‌فرستد. plan دستکاری‌شده یا source drift با خطا رد می‌شود. در `full-offline-fixture` فایل‌های `result.json`، `invocations.jsonl`، گزارش فارسی، checkpoint و `MANIFEST_SHA256.txt` نوشته می‌شوند. شمار planned/applicable/attempted/succeeded/failed/blocked/not_run و هر پاسخ بر اساس ردیف‌های واقعی ثبت می‌شود. برای اجرای مستقل دوباره، مسیر خروجی جدید بدهید؛ پوشهٔ خروجی غیرخالی overwrite نمی‌شود. اگر اجرا قطع شد، پس از حفظ پوشهٔ خروجی و plan اصلی همان فرمان را با `-Resume` تکرار کنید. شناسه‌های تکمیل‌شده دوباره اجرا نمی‌شوند و موردی که درست هنگام قطع اجرا شروع شده ولی نتیجه‌اش در checkpoint ثبت نشده، `INTERRUPTED_UNKNOWN` می‌شود و برای جلوگیری از اجرای تکراری retry نمی‌شود. دسته‌های مسدود تا زمان تعیین schema/argument/dependency واقعی، باز می‌مانند.

## پیش‌پرواز و اجرای fixture در Windows

از ریشهٔ checkout چارچوب، این فرمان‌ها را اجرا کنید. پیش‌پرواز چیزی نصب یا تغییر نمی‌دهد.

```powershell
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank tourism-0.2.8 -Mode preflight -BankProjectRoot 'E:\SHAHAB-MCP\MCP گردشگری' -Output 'acceptance-preflight'
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank fixture -Mode offline
```

هویت نصب ۰٫۲٫۸ به نام توزیع، نسخه و SHA ثبت‌شده در `direct_url.json` تطبیق داده می‌شود. ترتیب JSON اهمیت ندارد. این بررسی اثبات نمی‌کند همهٔ فایل‌های نصب‌شده با Wheel یکی هستند؛ برای اثبات کامل، manifest نصب‌شده و Wheel Core لازم است. قفل فعلی مالک Core ۰٫۲٫۳ را ندارد و نباید قفل کامل معرفی شود.

اگر PowerShell اجرای فایل را به‌علت Policy مسدود کرد، فقط برای Process فعلی و با سیاست سازمانی سازگار می‌توان از این فرمان استفاده کرد:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -Force
```

تغییر دائمی policy، دورزدن policy سازمانی و نصب خودکار بانک انجام نمی‌شود. اگر سازمان Policy را تحمیل کرده باشد، باید مسئول محلی آن را اصلاح کند.

## بازتحلیل capture ذخیره‌شده

خروجی capture را بدون تغییر ورودی، server و شبکه بازتحلیل کنید:

```powershell
python -B '.\mcp core\acceptance\reevaluate_capture.py' --capture 'PATH_TO_CAPTURE\result.json' --invocations 'PATH_TO_CAPTURE\invocations.jsonl' --report 'PATH_TO_CAPTURE\report.md' --manifest 'PATH_TO_CAPTURE\MANIFEST_SHA256.txt' --evidence-zip 'PATH_TO_CAPTURE\evidence.zip' --plan '.\mcp core\acceptance\TOOL_ACCEPTANCE_PLAN.json' --output 'acceptance-runs\replay.json'
```

ارزیاب schema قدیمی capture را می‌خواند، محورهای transport، status، evidence و معنا/پوشش را جدا می‌کند، hashهای manifest/ZIP و پیوند invocation-response را کنترل می‌کند. نبود Gold نتیجهٔ معنایی را `GOLD_PENDING` نگه می‌دارد. فایل capture اصلی بازنویسی نمی‌شود.

## جمع‌آوری مرجع رسمی

برنامه در `REFERENCE_COLLECTION_PLAN.json` URLهای دقیق تاریخی گردشگری، تعداد واقعی درخواست، حد سه درخواست در batch با احتساب redirect، سقف ۱ MiB، timeout دوازده ثانیه و صفر retry را ثبت می‌کند. جمع‌آوری اجرا نشده و پیش از شبکه، مالک باید فهرست دقیق URL و سقف را تأیید کند. یک PDF تاریخی با اندازهٔ ۲٫۳۶ MiB تحت سقف معمول نیست و از برنامهٔ استاندارد خارج شده است؛ افزایش سقف نیازمند تأیید جداست. هیچ URL دقیق سامان در شواهد مأموریت نبود، پس URL یا endpointی حدس زده نشده است.

Gold تنها پس از ثبت منبع رسمی، hash بدنه، زمان/منطقهٔ زمانی، گزیدهٔ قابل‌پیدا کردن، scope، روش استخراج و تأیید مالک یا بازبین مستقل ساخته می‌شود. snapshot از خود MCP یا assertion گزارش قدیمی Gold محسوب نمی‌شود. پاسخ خام در محیط مالک بماند؛ به PR یا Git اضافه نشود.

## زنجیرهٔ snapshot تا بازپخش Gold

ماژول `gold_pipeline.py` به `collect_reference.py` متصل است. ابتدا تنها پس از تأیید جداگانهٔ URLها و بودجه، Collector مالک خروجی خود را می‌سازد. تبدیل خروجی ذخیره‌شده به bundle هیچ شبکه‌ای ندارد و hash/TLS/host/redirect/time/size را دوباره کنترل می‌کند:

```powershell
python -B '.\mcp core\acceptance\gold_pipeline.py' import-collection --baseline tourism_0_2_8 --collection 'E:\SHAHAB-MCP\acceptance-pr8\acceptance-runs\reference\BATCH_DIRECTORY' --output-bundle 'E:\SHAHAB-MCP\acceptance-pr8\owner-gold\tourism-0.2.8\snapshot'
python -B '.\mcp core\acceptance\gold_pipeline.py' coverage --baseline tourism_0_2_8 --workspace 'E:\SHAHAB-MCP\acceptance-pr8\owner-gold\tourism-0.2.8\workspace'
```

برای هر نامزد، مالک باید یک JSON draft شامل `baseline_id`، `criterion_id`، `tool`، `scope`، `source_kind=independent_snapshot`، `snapshot_id`، گزیدهٔ دقیق `quote`، `operator` و `expected` بسازد؛ معیار باید واقعاً در plan و `gold_required` باشد. سپس دستورهای `candidate`، `review` با واردکردن دستی SHA کامل، `freeze` و `replay` به‌ترتیب اجرا می‌شوند. ثبت reviewer هویت رمزنگاری‌شده را اثبات نمی‌کند؛ تأیید باید واقعاً توسط مالک/بازبین انجام شود. خروجی fixture فقط در مسیر workspace موقت مجاز است و هرگز به `gold/saman.json` یا `gold/tourism.json` وارد نمی‌شود.

اجرای نمونهٔ کامل فقط برای اثبات خود pipeline و با دادهٔ مصنوعی:

```powershell
python -B '.\mcp core\acceptance\gold_pipeline.py' demo --baseline saman --workspace 'E:\SHAHAB-MCP\acceptance-pr8\gold-pipeline-demo'
```

نمونهٔ بالا `NOT_A_BANK_RESULT` می‌دهد، Gold واقعی را تغییر نمی‌دهد و به‌هیچ‌وجه برای PASS بانک قابل استفاده نیست. Gold مورد تأیید در سه baseline همچنان صفر است؛ snapshot رسمی جاری و بازبینی انسانی بیرون از ابر لازم است.

## سه baseline مستقل

| نام | artifact | وضعیت اجرای G03 |
|---|---|---|
| سامان `0.1.0` | `main` | بدون capture یا بستهٔ مالک؛ اجرا `NOT_RUN` |
| گردشگری `0.1.0` | PR3 `59768dd94d186ee09b270f7a95525f74644cd3f8` با Core `0.2.4` | اجرا `NOT_RUN`؛ از ۰٫۲٫۸ جداست |
| گردشگری `0.2.8` | Wheel hashدار با Core `0.2.3` | capture مالک بازتحلیل شد؛ ۱۵ پاسخ پروتکلی، اما پذیرش معنایی/Gold ناقص |

آخرین بستهٔ G03 `.venv.rar`، Wheel Core و manifest همهٔ فایل‌های نصب‌شده را نداشت. archive `.venv.rar` که در رجیستر قبلی آمده مربوط به ورودی G02 است و در G03 به‌عنوان artifact موجود فرض نمی‌شود. جزئیات و SHAها در `BANK_BASELINE_REGISTER.json` و `G03_OWNER_ARTIFACT_AUDIT.json` آمده است.

## فایل‌های کلیدی

- `TOOL_ACCEPTANCE_PLAN.json`: ۴۵ ردیف ابزار/نسخه و ۶۳۳ معیار قابل ردیابی، نسخه `G03-1.0.0`.
- `G03_PILOT_REEVALUATION.json`: بازتحلیل آفلاین capture مالک و وضعیت هر ابزار.
- `G03_OWNER_ARTIFACT_AUDIT.json`: تطبیق src/build/dist/lock/manifest و مجموعهٔ فایل‌های دریافت‌شده.
- `G03_SOURCE_SNAPSHOT_AUDIT.json`: اعتبار بدنه‌های تاریخی و محدودیت report R01.
- `GOLD_CANDIDATE_REGISTER.json` و `GOLD_DATASET_REGISTER.json`: نامزدهای تاریخی در برابر Gold تأییدشده؛ Gold تأییدشده فعلاً صفر است.
- `REFERENCE_COLLECTION_PLAN.json`: بودجه و URLهای مرجع، بدون اجرای شبکه.
- `OPEN_ISSUES_REGISTER.json`: اقدام‌های باز و مالک هر تصمیم.
- `HARNESS_FINAL_REPORT.md`: گزارش تفصیلی G03.

## آزمون و حدود نتیجه

برای اصلاحیه، CI باید روی HEAD نهایی دوباره اجرا شود. آزمون‌های Python شامل Full E2E در سه baseline با ۲۴ فراخوانی fixture، کنترل Gold مصنوعی، و تطبیق شمارنده‌های replay هستند. در Windows، workflow آزمون مسیر واقعی فارسی/منفی mojibake، identity نصب و مسیر installed-wheel مصنوعی را هم در Windows PowerShell 5.1 و PowerShell 7 اجرا می‌کند. هیچ درخواست زندهٔ بانک یا reference در ابر مجاز یا اجرا نشده است؛ نتیجهٔ نهایی باید از run تازهٔ PR8 خوانده شود.
