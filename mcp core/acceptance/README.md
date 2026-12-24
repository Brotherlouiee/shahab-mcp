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


## دروازه حاکمیت کیفیت مأموریت Q01–Q09

`mission_gate.py` کنترل ساختاری جدید در همین هارنس است؛ runner، ابزار runtime یا داور معنایی جدید نیست. برای مأموریت عمومی یا بانک، پس از تصویب مستقل مشخصات معیار و آزمون، مسیر فایل قرارداد را در commit نامزد و SHA-256 تأییدشده آن را در checkpoint ثبت کن. **مرجع واقعی هش باید خارج از اختیار شاخه مجری و نزد مالک/بازبین مستقل باشد**؛ واردکردن هش محاسبه‌شده توسط مجری به جای هش مصوب، تمام ضمانت را از بین می‌برد. نام reviewer یا owner_ref در JSON احراز هویت نیست. verifier باید از checkout ثابت و مستقل مورد اعتماد اجرا شود، نه سورس نامزد. فایل‌ها از Git object همان SHA کامل خوانده می‌شوند، نه working tree.

### قرارداد مصوب (نمونه ساختاری، نه مأموریت یا تأیید واقعی)

ریشه JSON: `schema_version: 3` برای مأموریت جدید (نسخه ۲ قراردادهای تاریخی با همان کنترل‌های قبلی؛ نسخه ۱ فقط برای بررسی تاریخی preflight، بدون پذیرش جدید)، `mission_id`، `revision`، `approval_ref`، `frozen_files` (نگاشت مسیر فایل‌های معیار، oracle، داده/انتظار مستقل و هر آزمون اجرایی یا تنظیم مرجع که قبلاً تثبیت شده به SHA-256)، `runner_files` (فهرست مسیرهای تحویل runner/config مؤثر؛ در نسخه ۳ لازم نیست فایل اجرایی جدید در preflight موجود یا منجمد باشد، در نسخه ۲ همه این مسیرها در frozen_files الزامی‌اند)، `artifact_ids` (شناسه artifactهای مقرر؛ برای مأموریت بدون artifact می‌تواند خالی باشد)، `requirements` و `tests`. تمام اقلام اثرگذار را در طراحی مستقل تعیین کن؛ ابزار نمی‌تواند وابستگی‌های اعلام‌نشده یا کفایت علمی oracle را استنباط کند.

- هر requirement: `id, applicability, description, reason, behaviors`. مقدار REQUIRED با reason=null و رفتارهای غیرخالی؛ NOT_APPLICABLE با دلیل صریح تصویب‌شده و behaviors=[].
- هر behavior: `id, description, tests, effectiveness` (شناسه آزمون‌های الزامی). شناسه رفتار در کل قرارداد یکتا است. effectiveness شامل `method, rationale, specification, cases` است. در حالت `FAULT_CASES`، specification=null و cases شامل ردیف‌های `id,description,lane,tests,changed_paths,specification` است؛ هر specification مسیر فایل منجمد در frozen_files و حاوی نقص مشخص، آزمون و انتظار شکست assertion است. changed_paths تنها مسیرهای پیاده‌سازی مجاز برای جهش؛ معیار، oracle و runner منجمد دست‌نخورده می‌مانند. در حالت `INDEPENDENT_ALTERNATIVE`، cases=[] و specification مسیر منجمدی است که روش جایگزین، شواهد مورد انتظار و شرط موفقیت دقیق را تعریف می‌کند. rationale دلیل انتخاب مستقل از قبل مصوب است. مجری نمی‌تواند پس از شکست جهش این روش را عوض کند.
- هر test: `id, file, assertion, expected, oracle_files, lanes, required_subtests`. در نسخه ۳، `file` مسیر تحویل آزمون اجرایی آینده است؛ وجود یا هش کد آزمون جدید در preflight الزامی نیست. همه oracleها و هر آزمون اجرایی تاریخیِ مصوب در frozen_files باشند؛ assertion و expected و inventory از قرارداد مستقل آمده باشند. نسخه ۲ همچنان مسیر فایل آزمون را در frozen_files الزامی می‌داند. Codex کد آزمون و runner جدید را مطابق همین مشخصات می‌نویسد و اجرا می‌کند؛ مجاز به تغییر مشخصات مصوب نیست. lanes شناسه محیط/مسیر اجرای مصوب است و required_subtests نگاشت هر lane به شناسه زیرآزمون‌های الزامی (فهرست خالی وقتی زیرآزمون مقرر نشده). نام‌ها و تعداد laneها، رفتارها و آزمون‌ها از مأموریت می‌آیند، نه سقف ثابت ابزار. oracle باینری مجاز است. در آزمون‌هایی که مرجع مستقل به مقایسه بایتی دقیق یا نمایش canonical مستقل تبدیل می‌شود، `comparisons` اختیاری و فقط بر مبنای طراحی مصوب است: نگاشت lane به ردیف‌های `{id,expected_file}`، که expected_file باید در oracle_files همان test و frozen_files باشد. در اجرای baseline، test_row دارای `comparisons` با ردیف‌های `{id,actual:{path,sha256}}` برای تمام مقایسه‌های مصوب باشد. verifier خودش bytes مورد انتظار در Git object را با bytes مشاهده‌شده در evidence-root مقایسه می‌کند؛ اختلاف حتی با status=PASS، شکست همان آزمون است. خروجی خالیِ معتبر نیز در این مقایسه مجاز است. نوع representation و نحوه capture مستقل باید پیش از freeze تعیین شود؛ ساخت actual از oracle یا مجری بدون اجرای واقعی ممنوع است. آزمون‌های بدون مقایسه مستقیم همچنان به oracle و assertion مستقل و ممیزی نیاز دارند.

نمونه داده و تست‌های تخلف در `test_mission_gate.py` صرفاً fixture مصنوعی کنترل خود ابزار هستند؛ آن‌ها قرارداد POST یا پذیرش بانک نیستند. پیش از توسعه، معیارهای واقعی و مرجع تصویب را آماده کن.

### سنجش واقعی اثربخشی

برای هر fault case مصوب، بازبین یا runner مستقل، همان آزمون اجرایی (در نسخه ۳ فایل‌های ثبت‌شده در نامزد نهایی، در نسخه ۲ آزمون منجمد) را ابتدا روی commit صحیح و سپس روی commit معیوب موقت در workspace جدا اجرا کند. commit معیوب در شاخه پایدار/محصول ادغام نمی‌شود. برای بررسی Git object باید در checkout قابل دسترسی verifier باشد؛ کار محلی/موقت کافی است. مسیرهای تغییر دقیقاً از قرارداد مصوب خوانده می‌شوند. هیچ بانک واقعی برای جهش بدون مجوز فراخوانی نشود. از runner موجود استفاده کن؛ این ابزار عمداً کد نامزد یا mutant را اجرا نمی‌کند. مقدار diff_sha256 هش خروجی بایتی فرمان زیر است (همان Git و تنظیمات در محیط مستقل):

```text
git --no-replace-objects --literal-pathspecs diff --no-ext-diff --no-textconv --no-renames --binary --full-index <candidate_sha> <mutant_sha> --
```

خروجی Git را به صورت بایتی هش کن (PowerShell متنی ممکن است encoding/newline را تغییر دهد). هر ردیف اجرای جهش در `faults` شامل `id,mutant_commit,diff_sha256,return_code,raw_log,test_rows` است. برای هر test مصوبِ آن نقص، اجرای baseline باید PASS/OK، اجرای mutant باید FAIL مربوط به assertion و exit code غیرصفر باشد؛ ERROR/crash، SKIP، XFAIL، حذف subtest یا زنده‌ماندن mutant، کشف نقص نیست. raw_log و نتیجه ساختاریافته از اجرای مستقل واقعی گرفته شوند. ارزیاب علاوه بر تطبیق diff با specification، باید علت واقعی شکست را از لاگ و assertion احراز کند؛ صرف برچسب FAIL دلیل معنایی نیست. هیچ امتیاز ثابت عمومی mutation تعیین نشده است؛ همه fault caseهای مستقلِ مصوب باید احراز شوند. روش مستقل جایگزین نیز شواهد hash-pinned و بررسی مشخصات مصوب می‌خواهد. آزمون‌های اختصاصی خود verifier شامل اجرای واقعی Python با نقص عمدی و آزمون ضعیفِ موفق روی هر دو نسخه هستند؛ نمونه‌ها ادعای جامعیت POST نیستند.

### اجرای مستقل

از ریشه checkout **مورد اعتماد** (مسیرها و هش‌ها را از مرجع مصوب بگیر):

```powershell
python -I -B "mcp core/acceptance/mission_gate.py" preflight --repo "<candidate checkout>" --commit "<40 hex commit>" --contract "<relative approved contract>" --contract-sha256 "<independently approved SHA-256>"
```

این فرمان بدون اجرای کد نامزد، ثبت فایل مرجع، هش، شناسه‌ها، ردیابی و مخرج را می‌سنجد. نسخه ۳ با `test_implementation=DEFERRED_TO_EXECUTION_AND_REVIEW` عمداً وجود فایل‌های اجرایی جدید را مطالبه نمی‌کند؛ پیش‌شرط شروع توسعه تثبیت معیار و دریافت pin مصوب است، نه تکمیل کدنویسی آزمون توسط ممیز. `CONTRACT_INTEGRITY_OK` صرفاً صحت قرارداد است؛ `NOT_ASSESSED` یعنی هنوز هیچ سطحی قبول نشده. بعد از ادغام مصوب این ابزار، workflow موجود Bank MCP acceptance harness روی main نیز حالت dispatch با candidate_sha، contract_path و contract_sha256 را دارد؛ اجرای آن صرفاً preflight است.

برای review، بازبین از شواهد واقعی runner موجود، بدون تفسیر یا حذف نتایج، envelope اجرایی مستقل بسازد: `identity` شامل mission_id/contract_sha256/candidate_commit؛ `artifacts` نگاشت artifact_id به مرجع `{path,sha256}` در evidence-root؛ `runs` با ردیف‌های `id,return_code,raw_log,test_rows` و `faults` با ردیف‌های اجرای جهش مقرر (فهرست خالی فقط اگر هیچ fault case مصوب وجود ندارد). در نسخه ۳، envelope فیلد اجباری `test_implementation` نیز دارد: نگاشت مسیر نسبی تمام فایل‌های اجرایی آزمون و runner/config مؤثر، شامل همه `tests[].file` و `runner_files` و وابستگی‌های اجرایی کشف‌شده در توسعه، به SHA-256 بایت‌های Git همان commit. verifier وجود فایل regular و هش هر مسیر و پوشش همه مسیرهای اعلام‌شده را کنترل می‌کند. تمام این فایل‌ها و معیارهای منجمد در fault case دست‌نخورده می‌مانند. بازبین باید کامل بودن وابستگی‌ها و اجرای همین فایل‌ها را احراز کند؛ صرف نگاشت خود مجری اثبات اجرای واقعی نیست. raw_log همان مرجع path/sha256 به لاگ خام غیرخالی است؛ هر test_row شامل `id,status,started,subtests` و هر subtest شامل id/status است. از inventory و نتایج واقعی هارنس موجود استفاده کن؛ این verifier آزمون تازه‌ای اجرا نمی‌کند و نسبت دادن دستی PASS به آزمون اجرا‌نشده ممنوع است. اجرای لازم در محیط ناموجود، آزمون حذف‌شده، skip، xfail، failure، exit code غیرصفر یا زیرآزمون مفقود، PASS نمی‌شود. برای آزمون‌های تکمیلی می‌توان ردیف اضافی در همان lane گزارش کرد؛ آن‌ها جایگزین شناسه‌های الزام نیستند و شکست آن‌ها پنهان نمی‌شود. `test_outcomes` نتیجه مشاهده‌شده هر test/lane، زیرآزمون‌ها، مقایسه‌های مستقیم و outcome مستقل را حفظ می‌کند؛ `suite_gates` وضعیت کل lane و exit code را جدا نشان می‌دهد. شکست آزمون تکمیلی یا exit code غیرصفر مانع پذیرش کل است، اما PASS واقعی سایر ردیف‌ها به FAIL تبدیل نمی‌شود. آزمون اجرا نشده/skip و وضعیت اثبات‌نشده به ترتیب NOT_RUN و UNVERIFIED هستند، نه ادعای شکست assertion.

بازبین مستقل L1 و L3 را برای هر رفتار در JSON جدا ثبت کند: `identity, execution_sha256, reviewer_ref, behaviors`؛ در نسخه ۳ `test_implementation` اجباری و دقیقاً برابر نگاشت کنترل‌شده execution باشد. بازبین سورس و تنظیمات مؤثر، پوشش و صحت assertionها، اوراکل و شواهد اجرای واقعی را بررسی و pin مستقل این review را تعیین کند؛ با تغییر نامزد/آزمون، اجرای و ممیزی متأثر و pin جدید لازم است. این نگاشت صرفاً هویت فایل را کنترل می‌کند، نه اثبات خودکار کیفیت یا اصالت داوری. هر ردیف `id,L1,L3,implementation_refs,assessment_refs,rationale,checks,effectiveness_evidence`. checks شامل دقیقاً شش محور `scope,implementation,assertions,oracle,limits_and_interactions,effectiveness` است؛ هر محور `status,rationale,criterion,source_refs,evidence_refs` دارد. criterion دقیقاً `{requirement,behavior,axis,contract_sha256}` است. برای ادعای L3=PASS همه شش محور باید PASS باشند؛ هر محور PASS باید source_refs مرتبط و evidence_refs شامل لاگ خام تمام laneهای مرتبطِ همان رفتار داشته باشد. scope باید قرارداد مصوب، implementation مسیرهای پیاده‌سازی، assertions فایل‌های آزمون، oracle تمام فایل‌های oracle، limits_and_interactions مسیر پیاده‌سازی و قرارداد، و effectiveness فایل‌های آزمون و شواهد روش اثربخشی مصوب را پوشش دهد. در rationale نتیجه مشاهده‌شده، انتظار مستقل، استدلال و بند دقیق مرجع ثبت شود؛ صرف متن یا مسیر کلی شاهد صحت معنا نیست. assessment_refs علاوه بر تست و oracle، مشخصات frozen روش جایگزین یا نقص‌های مصوب را پوشش دهد. effectiveness_evidence فهرست مراجع path/sha256 به شواهد مستقل در evidence-root است؛ برای روش جایگزین و حکم PASS نباید خالی باشد. locator برای متن `{path,start_line,end_line}` و برای فایل باینری یا شاهد بایتی `{path,sha256}` است. L3 باید فایل آزمون و oracle تمام تست‌های آن رفتار را با شاهد و دلیل بازبینی کند. فایل‌های مستقل execution و review باید به SHA همان commit و قرارداد متصل و هش آن‌ها مستقلاً تأیید شود. کنترل فایل و locator به‌تنهایی صحت معنایی داوری را ثابت نمی‌کند.

```powershell
python -I -B "mcp core/acceptance/mission_gate.py" review --repo "<candidate checkout>" --commit "<commit>" --contract "<relative approved contract>" --contract-sha256 "<owner pin>" --execution "<independent execution JSON>" --execution-sha256 "<independent execution pin>" --review "<independent review JSON>" --review-sha256 "<independent review pin>" --evidence-root "<independent evidence directory>"
```

`OWNER_SEMANTIC_REVIEW_REQUIRED` (exit code 2) فقط یعنی همه کنترل‌های ساختاری/اجرایی لازم و ادعاهای ممیز کامل‌اند؛ L3_claim=PASS یک ادعا و L3=UNVERIFIED است، acceptance=NOT_ACCEPTED و semantic_truth_verified_by_machine=false. در صورت نقض مستقیم oracle/اثربخشی یا نقص واقعی، وضعیت NOT_ACCEPTABLE یا REJECTED و خروجی غیرصفر است. برای کنترل پیش از انتشار/ادغام، مالک پس از بررسی، JSON تصمیم مستقل شامل identity، execution_sha256، independent_review_sha256، decision=APPROVED و owner_ref و `semantic_review:{decision:"CONFIRMED_ALL_CLAIMS",review_sha256,behavior_ids,axes}` را تصویب کند. review_sha256 همان pin مستقل گزارش است؛ behavior_ids تمام رفتارهای REQUIRED و axes تمام شش محورند. تصویب کلی بدون این تأیید صریح یا تأیید ناقص رد می‌شود. این یک تأیید نهایی در همان فرایند مالک است، نه سامانه جدید یا الزام به تغییر حساب. فقط پس از تطبیق تصمیم مصوب، L3=PASS با semantic_adjudication=OWNER_DECISION_PIN_VERIFIED گزارش می‌شود؛ معنای آن حکم تأییدشده مالک است نه اثبات معنایی ماشین. همان فرمان با mode=`release-check` و دو گزینه `--decision "<owner decision JSON>" --decision-sha256 "<independent owner decision pin>"`، تطابق تصمیم با شواهد و سه سطح را کنترل می‌کند؛ `OWNER_DECISION_PIN_VERIFIED` اثبات تطابق بایتی تصمیم مصوب است، نه احراز هویت رمزنگاری‌شده یا اجرای خودکار merge.

### فعال‌سازی حفاظت بومی GitHub (پس از bootstrap، با اختیار مالک)

فایل `.github/CODEOWNERS` مالک پروژه @Brotherlouiee را برای بازبینی PRها تعیین می‌کند؛ به‌تنهایی مانع merge نیست. این مخزن تحت حساب شخصی مالک است. چون PR21 با هویت مالک ایجاد شده، فعال‌سازی زودهنگام الزام code-owner review می‌تواند آن را مسدود کند؛ GitHub اجازه تأیید PR خود را نمی‌دهد. ترتیب کار:

1. مالک ابتدا PR21 و CI آخرین SHA را بازبینی کند و فقط با تأیید صریح خودش bootstrap را ادغام کند. این استثنای bootstrap به معنی قبول مأموریت POST یا مجوز bypass دائمی نیست.
2. قبل از فعال‌سازی، مجری با هویت/credential مستقل و فاقد admin، مدیریت ruleset، اعتبار مالک و دسترسی به pinهای خصوصی/اعتبار صدور status مستقل عمل کند؛ مالک مرجع trusted verifier و مجوزها را نگه دارد. اگر همان حساب مالک در اختیار مجری باشد، استقلال قابل اثبات نیست؛ این شرط باز است.
3. در Settings → Rules → Rulesets مخزن، قواعد موجود را بررسی و حفظ کن. روی main، یک branch ruleset فعال بدون bypass مجری تعریف کن: Require a pull request before merging، حداقل یک approving review، Require review from Code Owners، Dismiss stale pull request approvals when new commits are pushed و Require approval of the most recent reviewable push؛ Block force pushes و Restrict deletions. هیچ قاعده محدودکننده نام شاخه، زبان، فایل، اندازه یا الگوریتم اضافه نکن. اگر merge owner-authored در آینده لازم است، مسیر نویسنده/بازبین مستقل مجاز طبق تصمیم مالک تعیین شود؛ قواعد برای رفع انسداد بی‌دلیل خاموش نشوند.
4. بررسی‌های CI لازم را فقط متناسب با تغییر و به شکل checkهایی که واقعاً روی PR مربوط اجرا می‌شوند الزام کن؛ workflowهای path-filtered ممکن است برای تغییر نامرتبط اصلاً status ندهند. بررسی status مستقلِ پذیرش باید از GitHub App خارج از اختیار مجری و با expected source همان App، یا workflow الزام‌آور سازمانی مستقل در صورت دسترسی واقعی صادر شود. یک job روی شاخه نامزد با نام مشابه یا GitHub Actions app مشترک به تنهایی مرجع مستقل نیست. در این PR منبع مستقل صدور status جدید نصب نشده؛ تا احراز آن، مالک release-check را از checkout trusted با pinهای مستقل اجرا و نتیجه را برای همان SHA بازبینی کند، سپس خودش PR را تأیید کند. preflight دستی main جای release-check نیست. این مسیر human gate است، نه اثبات hard machine gate سروری.
5. بعد از فعال‌سازی، مالک readback تنظیمات واقعی (هدف main، enforcement فعال، review و code-owner و stale approval، bypass و منبع status) را ثبت کند. با هویت مجری و PR آزمایشی غیرمحصولی، بدون تغییر main، عدم امکان ادغام بدون review، عدم امکان تأیید به‌جای مالک، عدم امکان دورزدن کنترل با status غیرمعتبر و ابطال approval بعد از تغییر SHA را در GitHub احراز کند؛ هیچ merge یا force push مخربی برای تست انجام نشود. اگر آزمون سروری ممکن نشد، نتیجه BLOCKED/UNVERIFIED باقی بماند. تست‌های Python جای شاهد واقعی قواعد سروری نیستند.

مراجع رسمی: [GitHub Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)، [Branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches). امکان سازمانی required workflows به حساب/پلن بستگی دارد؛ وجود آن در این مخزن شخصی فرض نشود.

### حدود کنترل

CI همین هارنس آزمون‌های verifier را روی Linux و Windows اجرا می‌کند، شامل اجرای واقعی یک fixture صحیح و mutant آن. این CI جای اجرای review برای مأموریت واقعی نیست. این PR فایل CODEOWNERS و مسیر اجرای مستقل را آماده می‌کند؛ Ruleset، branch protection، جداسازی credential و منبع status مستقل در تنظیمات سرور هنوز اعمال/احراز نشده‌اند. تا وقتی گیت از ref مورد اعتماد با pin مستقل فراخوانی نشود، مجریِ دارای اختیار تغییر workflow یا ارائه pin خودساخته می‌تواند آن را دور بزند. تغییر مورد تأیید معیار به نسخه و pin جدید نیاز دارد؛ پرونده تاریخی حفظ شود. در شرایط فعلی مالک محدودیت حفاظت سروری را مانع ادامه این پروژه قرار نداده است؛ فعال‌سازی آن شرط جدید اجرای مأموریت نیست. اگر شخصی همه pinها، evidenceها و تصمیم مالک را جعل کند، هیچ تضمین احراز هویت یا صحت معنایی از این verifier به دست نمی‌آید. ابزار نه محدودیت جدید runtime اعمال می‌کند، نه تصمیم امنیتی مصوب را تغییر می‌دهد، نه مأموریت dev5 را پذیرفته اعلام می‌کند.

### قرارداد نسخه ۴ (R17): صحت معیار و جلوگیری از رد نادرست

برای مأموریت جدید یا اصلاح مؤثر دامنه/معیار، نسخه ۴ با گزینه `--require-validity-audit` در هر سه مرحله preflight/review/release-check اجباری است. API و قراردادهای تاریخی نسخه ۱–۳ برای بازتولید دقیق حفظ شده‌اند؛ خروجی آنها `HISTORICAL_NO_V4_VALIDITY_AUDIT` است و بدون این گزینه به معنای اجرای قواعد تاریخی است، نه پذیرش جدید R17. نسخه ۴ بقیه قرارداد، آزمون‌ها، اجرای واقعی، pin مستقل، fault isolation، شواهد و تصمیم مالک نسخه ۳ را حفظ می‌کند. قرارداد فعال ناقص/متعارض (از جمله A10 مأموریت POST) با Q07، نسخه و pin تازه اصلاح شود؛ تغییر schema یا pin خودسرانه مجاز نیست.

**افزونه قرارداد:** در root فیلد `validity_audit` یک object با کلیدهای دقیق شناسه همه رفتارهای REQUIRED اضافه می‌شود. هر value دارای `basis_files, directions, restrictions` است. basis_files فهرست غیرخالی مراجع مستقل منجمد شامل تعریف دامنه و معیار معتبر/نامعتبر و در صورت کاربرد شواهد ساختاری واقعی پالایش‌شده است؛ ارجاع به رفتار DUT به تنهایی کافی نیست. directions دقیقاً دو کلید ACCEPT_VALID و REJECT_INVALID دارد. هر جهت دارای `applicability, reason, tests, fault_ids, alternative_specification` است. REQUIRED به reason=null، آزمون‌های نگاشت‌شده به همان رفتار و دقیقاً یکی از دو روش fault_ids غیرخالی یا alternative_specification منجمد نیاز دارد. fault_ids فقط به جهش‌های همان رفتار و همان آزمون‌های جهت ارجاع می‌دهد؛ یک fault واحد به دو جهت نسبت داده نشود. جهت فاقد کاربرد با NOT_APPLICABLE، دلیل مصوب مستقل، tests=[]، fault_ids=[] و alternative_specification=null ثبت شود. انتخاب روش، محیط، تعداد و ریسک آزمون از معیار می‌آید، نه عدد ثابت verifier. اگر جهش مشترک چند رفتار یا روش جایگزین مناسب‌تر است، طراحی مستقل با دلیل و ردیابی صحیح آن را تعیین می‌کند؛ مجری حق تغییر روش بعد از شکست ندارد.

restrictions آرایه همه قیود مؤثر در رفتار است؛ هر ردیف `id, description, scope, category, rationale, authority_files, valid_tests, invalid_tests` دارد. category و scope شرح غیرخالی نوع و دامنه قیدند (استاندارد، امنیت، معماری، منابع یا محدوده مصوب مالک، بسته به مرجع واقعی؛ نه enum مصنوعی). authority_files مراجع منجمد و غیرخالی، rationale دلیل ضرورت/کمترین دامنه کافی و test lists زیرمجموعه جهت مربوط هستند. برای جهت کاربردپذیر، آزمون مرز/اثر قید لازم است؛ جهت مصوب غیرکاربردی می‌تواند لیست خالی داشته باشد. خالی بودن restrictions ادعای نبود قید است و نیاز به ممیزی واقعی سورس دارد. تغییر قید/اثر یا کشف قید ثبت‌نشده در پذیرش با Q07 تعیین تکلیف می‌شود.

**افزونه ممیزی:** review هر رفتار علاوه بر شش محور موجود، criterion_validity و false_rejection را با همان قالب و شواهد واقعی دارد. فیلد `validity_review` شامل `directions, restrictions, unlisted_restrictions` است. directions دقیقاً دو کلید جهت با `status,rationale,source_refs,evidence_refs`؛ restrictions آرایه تمام شناسه قیود همان رفتار با فیلدهای مذکور و id؛ unlisted_restrictions فهرست شرح قیود کشف‌شده و حل‌نشده. L3=PASS فقط با هر دو جهت و همه قیود دارای PASS، هیچ قید حل‌نشده، مراجع قرارداد/سورس/authority/oracle/آزمون و raw log تمام laneهای مربوط، لاگ جهش‌های همان جهت یا شواهد مستقل روش جایگزین ممکن است. در جهت NOT_APPLICABLE، PASS حکم کفایت دلیل عدم کاربرد است نه اجرای آزمون. بررسی source_refs شامل مدارک واقعی و دقیق هر قید و نه صرف متن خوداظهاری است. assessment_refs همه basis/authority/alternative paths را پوشش دهد. تصمیم مالک باید هر هشت محور را پوشش دهد. verifier فقط ساختار، pin و شواهد ثبت‌شده را کنترل می‌کند؛ کشف کامل قیود در سورس، صحت ضرورت و اعتبار واقعی ورودی را استنباط نمی‌کند. درستی مفهومی همچنان حکم مستقل و تأیید مالک است.

**اجرای الزامی R17:** به فرمان‌های قبلی هر سه مرحله گزینه `--require-validity-audit` را اضافه کن. خروجی preflight نسخه ۴ `DECLARED_NOT_SEMANTICALLY_VERIFIED` و پس از بررسی ساختار review `INDEPENDENT_REVIEW_STRUCTURE_VERIFIED_NOT_SEMANTIC_PROOF` است؛ هیچ‌کدام پذیرش خودکار، مجوز live یا اثبات رفع همه محدودیت‌های محصول نیست. نمونه آزمون واقعی جهش false rejection و false acceptance در test_mission_gate.py صرفاً fixture کنترل خود verifier است.
