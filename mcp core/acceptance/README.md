# هارنس پذیرش MCP بانکی شهاب — راهنمای G03

این ابزار برای سنجش مستقل سه baseline طراحی شده است: سامان ۰٫۱٫۰، گردشگری PR3 با نسخهٔ ۰٫۱٫۰/Core ۰٫۲٫۴، و گردشگری Wheel ۰٫۲٫۸/Core ۰٫۲٫۳. Profileهای بانک مستقل می‌مانند. هیچ fixture به‌عنوان آزمون بانک واقعی معرفی نمی‌شود؛ خروجی موفق MCP نیز به‌تنهایی PASS معنایی نیست.

## وضعیت و مفهوم modeها

- `preflight`: بررسی Profile، runtime و artifact بدون شروع سرور یا شبکه؛ گزارش expected/observed در JSON می‌سازد.
- `offline`: اجرای fixture آفلاین یا replay محافظت‌شده‌ای که Profile صریحاً اجازه داده باشد. fixture فقط قرارداد/transport هارنس را می‌آزماید.
- `reference`: GET صریح به URLهای تأییدشده؛ فقط با تأیید روشن مالک، allowlist، کنترل redirect و بودجهٔ محدود.
- `live`: اجرای smoke پروفایل بانک؛ فقط در رایانهٔ مالک، پس از کنترل هویت artifact و اعمال محدودیت egress بیرونی.
- `replay`: بازتحلیل فایل‌های ذخیره‌شده با `reevaluate_capture.py`؛ بدون server و بدون شبکه.

نسخهٔ smoke رفتار قبلی و سقف ۱۵ فراخوانی را حفظ می‌کند. ماتریس R4، ۴۵ قرارداد ابزار/نسخه و ۲۲۵ ردیف پنج‌کلاسه را از منبع‌های hash-pinned می‌سازد. در قراردادهای در دسترس، ۱۰۸ ردیف `READY` و ۴۲ ردیف با استناد به schema واقعاً `NOT_APPLICABLE` هستند. ۷۵ ردیف گردشگری ۰٫۲٫۸ به‌دلیل نبود دقیق قراردادهای Core ۰٫۲٫۳، `BLOCKED_CONTRACT` می‌مانند؛ قرارداد Core ۰٫۲٫۴ به آن نسخه قرض داده نمی‌شود. Full آفلاین از plan مشترک، schema validation و MCP/STDIO fixture استفاده می‌کند و پنج کلاس را اجرا می‌کند: ورودی معتبر/نامعتبر، پاسخ تهی، دو صفحه، و وابستگی مبتنی بر شناسهٔ استخراج‌شده از همان run و همان baseline. اجرای fixture دربارهٔ رفتار بانک ادعایی نمی‌سازد؛ ارزیابی معنایی همچنان `GOLD_PENDING` است. مسیر Full زنده اکنون در هارنس و PowerShell پیاده‌سازی شده و پیش از راه‌اندازی سرور، طرح، قرارداد واردشده، artifact، مجوز مالک، سقف فراخوانی، مهلت و تأیید کنترل خروجی را fail-closed بررسی می‌کند. این مسیر در ابر اجرا نشده و برای استفادهٔ مالک به قرارداد دقیق `tools/list` و فایل مجوز متصل به هش طرح نیاز دارد؛ نتیجهٔ زنده نیز تا تأیید Gold مستقل `GOLD_PENDING` می‌ماند.

## اجرای Full آفلاین

از PowerShell در ریشهٔ checkout، با Python قفل‌شدهٔ harness:

```powershell
& '.\mcp core\acceptance\Run-BankMcpAcceptance.ps1' -Bank fixture -Suite full -Mode offline -HarnessPythonPath 'E:\SHAHAB-MCP\acceptance-pr8\.mcp-acceptance-venv\Scripts\python.exe' -Output 'acceptance-full'
```

این فرمان ابتدا plan، schema و profileهای hash-pinned را کنترل می‌کند و بعد فقط موارد `READY` را به fixture STDIO محلی می‌فرستد. plan دستکاری‌شده یا source drift پیش از اجرا رد می‌شود. شمارش اجرا برای این ماتریس: ۲۲۵ برنامه‌ریزی‌شده، ۱۰۸ آماده، ۱۲۸ فراخوانی MCP، ۱۰۸ سناریوی fixture موفق، ۰ شکست، ۷۵ مسدود و ۴۲ نامرتبط. هر batch حداکثر ۱۵ فراخوانی دارد؛ retry صفر است. خروجی شامل `result.json`، `invocations.jsonl`، گزارش فارسی، checkpoint و `MANIFEST_SHA256.txt` است. برای اجرای مستقل دوباره مسیر خروجی جدید بدهید. Resume با checkpoint معتبر از تکرار سناریوی تمام‌شده جلوگیری می‌کند؛ سناریوی شروع‌شده با نتیجهٔ نامعلوم `INTERRUPTED_UNKNOWN` می‌شود و retry نمی‌شود. fixture و این شمارها هیچ پذیرش واقعی بانک نیستند.

برای تولید مستقیم ماتریس قرارداد/پوشش و plan اجرایی Full آفلاین در ریشهٔ مخزن:

```powershell
python -B '.\mcp core\acceptance\scenario_matrix.py' --output '.\mcp core\acceptance\CONTRACT_SCENARIO_MATRIX.json'
python -B '.\mcp core\acceptance\full_suite.py' plan --output '.\acceptance-full\full-plan.json'
python -B '.\mcp core\acceptance\full_suite.py' run --plan '.\acceptance-full\full-plan.json' --output '.\acceptance-full\run' --mode offline --fixture-only
```

این نسخه فرمان Full زنده ندارد. اجرای واقعی بانک فقط پس از تکمیل runner زندهٔ plan-driven، گیت تأیید مالک، hash و سقف بودجه، در محیط مالک قابل عرضه خواهد بود؛ تا آن زمان فقط smoke زندهٔ موجود با سقف ۱۵ و approval قبلی قابل استفاده است.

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

برای اصلاحیه، CI باید روی HEAD نهایی دوباره اجرا شود. آزمون‌های Python شامل Full E2E در سه baseline با ۲۴ فراخوانی fixture، کنترل Gold مصنوعی، و تطبیق شمارنده‌های replay هستند. در Windows، workflow آزمون مسیر واقعی فارسی/منفی mojibake، identity نصب و مسیر installed-wheel مصنوعی را هم در Windows PowerShell 5.1 و PowerShell 7 اجرا می‌کند. هیچ درخواست زندهٔ بانک یا reference در ابر مجاز یا اجرا نشده است؛ نتیجهٔ نهایی باید از run تازهٔ PR همین بسته خوانده شود.


### وضعیت R5

- ثبت قرارداد دقیق فقط با `initialize` و `tools/list` انجام می‌شود؛ هیچ `tools/call` در capture قرارداد انجام نمی‌شود. واردسازی آفلاین هش قرارداد، هویت Profile/artifact، فهرست دقیق ۱۵ ابزار و JSON Schema را دوباره اعتبارسنجی می‌کند.
- در ابر، قرارداد واقعی مالک برای Tourism 0.2.8/Core 0.2.3 موجود نیست؛ fixture جای آن را نمی‌گیرد و ۷۵ سناریو همچنان `BLOCKED_CONTRACT` هستند.
- Full زنده از همان plan و executor سناریو استفاده می‌کند و پیش از شروع سرور، فایل تأیید مالک و بودجهٔ دقیق را می‌سنجد. اجرای واقعی و درخواست شبکه در این محیط انجام نشده است.
- فرمان مالک برای ثبت قرارداد: `Run-BankMcpAcceptance.ps1 -Bank tourism-0.2.8 -Mode contract -BankProjectRoot <مسیر پروژه> -OwnerEgressBlocked YES -Output <مسیر خروجی>` پس از اعمال کنترل خروجی شبکه در میزبان. سپس `-Mode contract-validate -OwnerContractPath <فایل JSON>` و اجرای Full با `-Suite full -Mode offline -OwnerContractPath <فایل JSON>` انجام می‌شود.
- فرمان Full زنده فقط در محیط مالک، با فایل approval متصل به SHA طرح، Profile دقیق، artifactهای hash-pinned و egress allowlist بیرونی مجاز است؛ دستورات و قالب approval در `HARNESS_FINAL_REPORT.md` ثبت شده‌اند.

فرمان Full زنده در محیط مالک: `Run-BankMcpAcceptance.ps1 -Bank tourism-0.2.8 -Suite full -Mode live -Baseline tourism_0_2_8 -LiveAcknowledgement YES -OwnerEgressControlled YES -BankProjectRoot <مسیر پروژه> -FullApprovalFile <فایل approval> -OwnerContractPath <فایل JSON قرارداد> -Output <مسیر اجرا>`. مقدار `-Bank` نام فایل Profile را انتخاب می‌کند؛ `-Baseline` شناسهٔ نسخه در طرح را تعیین می‌کند.


## ارزیابی بستهٔ دوم مأموریت ۴٫۱

ارزیابی بستهٔ دوم روی commit مبنای پذیرفته‌شدهٔ PR12 و بدون تغییر در Core، بانک‌ها، قفل وابستگی یا مجموعهٔ مرجع انجام می‌شود. انتظارهای EV01 تا EV08 پیش از اجرای این بسته در `PACKAGE2_EVALUATION_FREEZE.json` ثابت شده‌اند؛ runner در آغاز، hash آن فایل، گزارش نهایی بستهٔ اول، Wheel پایدار `0.2.5.dev13`، قفل Core و مانیفست پروژه را تطبیق می‌دهد. تغییر این مرجع برای «سبز کردن» ارزیابی مجاز نیست.

در CI، ابتدا وابستگی‌های دقیق `requirements.lock` نصب و بررسی می‌شوند؛ سپس Wheel پذیرفته‌شدهٔ `shahab-mcp-core 0.2.5.dev13` با `--no-deps` نصب می‌شود و هویت import، metadata نصب و SHA-256 مبدأ Wheel کنترل می‌گردد. آزمون قرارداد جدید از همین نصب واقعی MCP/STDIO بالا می‌آید، ۱۵ ابزار ثبت‌شده و schema ورودی هر ابزار را می‌خواند، برای هر ابزار یک ورودی نامعتبر می‌فرستد و با observer مستقل HTTP ثابت می‌کند که رد ورودی نامعتبر هیچ درخواست شبکه‌ای ایجاد نکرده است. سرور و مقصد فقط مصنوعی‌اند.

`package2_runner.py` آزمون‌های پذیرش و ماژول‌های منتخب Core را اجرا و نتیجهٔ مجزای هشت محور EV، گیت‌ها، شناسهٔ آزمون‌ها، hash لاگ‌ها، هویت محیط و شمارنده‌های درخواست را تولید می‌کند. artifact CI شامل `package2-result.json`، خلاصهٔ Markdown و لاگ خام هر دو suite است؛ ساختار گزارش با `PACKAGE2_RESULT.schema.json` اعتبارسنجی می‌شود. CI روی Linux و Windows اجرا می‌شود و job ویندوز علاوه بر این، PowerShell 5.1 و 7 را در گام‌های جداگانه می‌سنجد. وضعیت هر سیستم‌عامل باید جداگانه موفق باشد.

این بسته فقط اعتبارسنجی فنی آفلاین و بازپخش را پوشش می‌دهد. تعداد درخواست واقعی بانک و مرجع صفر است؛ هیچ آزمون زنده‌ای اجرا نمی‌شود. fixture یا موفقیت پروتکل به‌تنهایی شاهد صحت محتوای بانک نیست و پذیرش معنایی هر دو بانک همچنان `GOLD_PENDING` می‌ماند. نتیجهٔ نهایی فقط از artifact همان اجرای CI روی commit نهایی خوانده می‌شود؛ آزمون محلی با نسخهٔ SDK متفاوت جایگزین آن نیست.

در اصلاحیهٔ PR13، runner نتیجه را با شناسهٔ کامل آزمون و نام suite ثبت می‌کند. inventory هر suite پیش از اجرا ساخته می‌شود و تعداد برنامه‌ریزی‌شده، شروع‌شده، تکمیل‌شده و شمار هر وضعیت با ردیف‌های JSON تطبیق می‌یابد. فقط `PASS` یا `OK` صریح پذیرفته است؛ skip، نتیجهٔ مفقود یا نامعلوم، expected/unexpected failure، subtest ناموفق، شناسهٔ تکراری، اختلاف inventory یا لاگ خام خالی نتیجه را مردود می‌کند. اجرای suite پذیرش همچنان در subprocess مستقل انجام می‌شود و خروجی stdout/stderr خام همراه hash در artifact می‌ماند. وضعیت گزارش JSON، خلاصهٔ CI و exit code از یک تابع واحد محاسبه می‌شود. خط مبنا باید ۱۳۵ آزمون پذیرش و ۲۸ آزمون Core را با inventory hash دقیق حفظ کند؛ ۹ آزمون اصلاحی به مجموعهٔ پذیرش افزوده شده‌اند.

فایل تاریخی `PACKAGE2_EVALUATION_FREEZE.json` به‌هیچ‌وجه تغییر نمی‌کند و Git blob SHA-1 آن `7376e8410fd5a317452a692dc4bff534e61e44a5` است. به‌دلیل جداکننده‌های جاافتاده، نسخهٔ تاریخی از ابتدا JSON استاندارد معتبری نبوده است؛ نسخهٔ نحوی معتبر `PACKAGE2_EVALUATION_FREEZE_V2.json` فقط با درج هفت ویرگول ساخته شده است. runner در زمان اجرا صرفاً V2 را با SHA-256 ثابت `6e2429eab58f452491469fa449e7ffd7f5474f9ae4551b523e40511dc41bb3ac` تطبیق می‌دهد و با `json.loads` مستقیم می‌خواند؛ هر drift، JSON خراب یا نسخهٔ ناسازگار پیش از آزمون‌های وابسته fail-closed می‌شود. برابری معنایی نسخه‌ها و هش تاریخی در رگرسیون آزموده می‌شود.
