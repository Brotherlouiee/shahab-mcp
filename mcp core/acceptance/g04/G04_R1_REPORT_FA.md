# گزارش اصلاحیهٔ G04-R1

## جمع‌بندی اجرا

این اصلاحیه روی همان شاخه و PR9 آماده شده است؛ PR باز و ادغام‌نشده می‌ماند. نسخهٔ طرح `tourism-g04-20q-v2` دارای ۴۲ فراخوانی ممکن است (سقف مجوز همین plan برابر ۴۲، سقف سخت plan برابر ۴۹ و هر گروه حداکثر ۱۵). اجرای کامل مصنوعی از CLI در حالت `synthetic-live`، با MCP SDK/STDIO واقعی و همان آرگومان‌های طرح live، ۴۰ فراخوانی را dispatch و پاسخ گرفت؛ دو فراخوانی صفحهٔ دوم چون token در همان اجرا وجود نداشتند `NOT_RUN` شدند. هر ۱۵ ابزار و ۲۰ سؤال در خروجی حاضرند. این اجرا پاسخ بانک نیست: `NOT_A_BANK_RESULT`، امتیازها null و `GOLD_PENDING`.

## مقایسه با خط مبنا و شواهد

| شاخص | اجرای قبلی مالک | بازپخش capture تاریخی | اجرای مصنوعی R1 |
|---|---:|---:|---:|
| سؤال | ۲۰ | ۲۰ در طرح ثابت | ۲۰ |
| فراخوانی برنامه‌ریزی‌شده | ۲۳ | ۲۳ تاریخی/طرح قبلی | ۴۲ شاخهٔ ممکن |
| فراخوانی پاسخ‌گرفته/dispatch | ۱۶ | ۱۶ شاهد ثبت‌شده در archive | ۴۰ پاسخ از ۴۰ dispatch |
| وابستگی مسدود | ۷ | ۷ مورد تاریخی بازبینی‌شده | ۰ |
| ابزارهای پوشش‌داده‌شده | ۱۲ attempted از ۱۵ ثبت‌شده | ۱۲ attempted تاریخی | ۱۵ advertised و ۱۵ attempted |
| امتیاز معنایی | null | تولید نمی‌شود | null؛ `GOLD_PENDING` |

Capture archive اصلی با SHA-256 برابر `be872e2a5df96f8379e68b55955768f2ba8df546bb9d4349b5b411e2462b6a5a` و manifest/CRC معتبر بود. نسخهٔ redacted/minimal replay در `replay-owner-capture.json` نگهداری شده و هش archive و منشأ هر رکورد را ثبت می‌کند؛ بازپخش آن هیچ درخواست شبکه‌ای نمی‌فرستد. fixture با برچسب synthetic نگهداری می‌شود و به‌عنوان شاهد محتوای بانک محسوب نمی‌شود.

| هش/شناسه | مقدار |
|---|---|
| هش خام plan | `cd246ced3662d5cfc031114512cf3b066343be9f2bd03beacc5fdd151f4eb6e6` |
| هش canonical plan | `1bcbacf48074a542514d007880eee15a0315c9a6e978f2d34c2e188231a76ed0` |
| هش questions | `dbc6910d07ff29ff82168e755d424080ff9c5002ea030ea4afaaec468e9f7378` |
| هش فایل contract | `717ea30d29b39b5e004890e2cc43a7e3c465670f3216cd88ce9341f829a76d3e` |
| هش canonical contract | `1dabd3304f46fa49a84a41fdd27cb1efcae13a23602f0450e8600f06a3f029fd` |
| هش replay extract | `2d55730ef787d36c9b49640457d73e57a737741443c24e9ea9a1571021b83d0e` |
| run مصنوعی | `20261206T070800Z-g04-r1-final2` |

## وضعیت ۲۰ سؤال در اجرای مصنوعی

| شناسه | سؤال ثابت | وضعیت هارنس | فیلدهای ثبت‌شده | توضیح |
|---|---|---|---:|---|
| Q01 | انواع حساب‌ها و سپرده‌های بانک گردشگری چیست؟ | PARTIAL_EVIDENCE | 191 | one or more requested fields were not observed in linked source data |
| Q02 | شرایط، مدارک و فرم‌های مورد نیاز افتتاح حساب چیست؟ | PARTIAL_EVIDENCE | 49 | one or more requested fields were not observed in linked source data |
| Q03 | شرایط، مدارک و فرم‌های افتتاح سپرده ارزی چیست؟ | PARTIAL_EVIDENCE | 159 | one or more requested fields were not observed in linked source data |
| Q04 | نرخ سود، مدت و شرایط برداشت سپرده‌های کوتاه‌مدت و بلندمدت چیست؟ | PARTIAL_EVIDENCE | 144 | one or more requested fields were not observed in linked source data |
| Q05 | تسهیلات قابل ارائه به اشخاص حقیقی و حقوقی چگونه دسته‌بندی می‌شوند؟ | PARTIAL_EVIDENCE | 160 | one or more requested fields were not observed in linked source data |
| Q06 | مبلغ، شرایط، کارمزد، مدت بازپرداخت و تضامین وام ازدواج چیست؟ | PARTIAL_EVIDENCE | 116 | one or more requested fields were not observed in linked source data |
| Q07 | شرایط، مدارک، نرخ و مدت تسهیلات سرمایه در گردش شرکت‌ها چیست؟ | PARTIAL_EVIDENCE | 116 | one or more requested fields were not observed in linked source data |
| Q08 | مبلغ، مدارک و دوره بازپرداخت تسهیلات جعاله تعمیر مسکن در تهران و شهرستان‌ها چیست؟ | PARTIAL_EVIDENCE | 116 | one or more requested fields were not observed in linked source data |
| Q09 | بانک چه تسهیلات ارزی ارائه می‌دهد و شرایط آن چیست؟ | PARTIAL_EVIDENCE | 129 | one or more requested fields were not observed in linked source data |
| Q10 | تسهیلات ازدواج، جعاله تعمیر مسکن و سرمایه در گردش از نظر مخاطب، هدف، مبلغ، هزینه، مدارک و بازپرداخت چه تفاوتی دارند؟ | PARTIAL_EVIDENCE | 136 | one or more requested fields were not observed in linked source data |
| Q11 | خدمات دیجیتال و غیرحضوری بانک همراه با لینک رسمی کدام‌اند؟ | PARTIAL_EVIDENCE | 16 | one or more requested fields were not observed in linked source data |
| Q12 | روش دانلود و فعال‌سازی همراه‌بانک، نسخه‌های موجود و قابلیت‌های آن چیست؟ | PARTIAL_EVIDENCE | 14 | one or more requested fields were not observed in linked source data |
| Q13 | روش ثبت، تأیید و مدیریت چک صیادی چیست؟ | PARTIAL_EVIDENCE | 43 | one or more requested fields were not observed in linked source data |
| Q14 | شماره تماس، مسیرهای پاسخ‌گویی و سایر راه‌های ارتباط با بانک چیست؟ | PARTIAL_EVIDENCE | 6 | one or more requested fields were not observed in linked source data |
| Q15 | شعب بانک در تهران همراه با نام، نشانی و شماره تماس کدام‌اند؟ | PARTIAL_EVIDENCE | 12 | source reported not_found/not_supported; this is not a harness failure |
| Q16 | فرم‌ها و مدارک رسمی افتتاح حساب و تسهیلات همراه با لینک معتبر کدام‌اند؟ | PARTIAL_EVIDENCE | 42 | one or more requested fields were not observed in linked source data |
| Q17 | جست‌وجوی اطلاعات مربوط به ضمانت، ضامن و وثیقه چه شواهدی ارائه می‌دهد؟ | PARTIAL_EVIDENCE | 45 | one or more requested fields were not observed in linked source data |
| Q18 | پنج خبر آخر بانک همراه با تاریخ، عنوان و لینک رسمی چیست؟ | EVIDENCE_COLLECTED | 94 | required field checklist has source-backed observations; semantic review remains pending |
| Q19 | اخبار ۳۰ روز گذشته مربوط به تسهیلات، حساب‌ها و خدمات دیجیتال کدام‌اند؟ | PARTIAL_EVIDENCE | 73 | one or more requested fields were not observed in linked source data |
| Q20 | یک مشتری جدید برای افتتاح حساب، فعال‌سازی خدمات دیجیتال و دریافت تسهیلات تعمیر مسکن چه مراحلی باید طی کند؟ | PARTIAL_EVIDENCE | 222 | one or more requested fields were not observed in linked source data |
وضعیت `EVIDENCE_COLLECTED` صرفاً دربارهٔ شواهد منبع‌دارِ fixture است و محتوای synthetic را واقعی نمی‌کند. پاسخ نهایی و نمرهٔ هر سؤال همچنان تهی است. `G04_R1_ACCEPTANCE.json` وضعیت هر یک از ۵۰ کنترل را با شاهد و فرمول امتیازدهی ثبت می‌کند؛ کنترل‌های لازم که شواهد CI یا اجرای مالک ندارند PASS نشده‌اند.

## آزمون‌ها و CI

آزمون هدفمند G04 پس از اصلاح انتظار فراخوانی شرطی: **۱۶/۱۶ PASS**؛ regression کامل مجموعهٔ پذیرش در checkout تمیز PR9 نیز **۷۵/۷۵ PASS** بود. محیط محلی MCP SDK 1.29.0 است. اجرای CLI کامل synthetic: **۴۰ پاسخ، ۲ `NOT_RUN` شرطی، ۱۵/۱۵ ابزار، ۲۰ سؤال**؛ صفر درخواست بانک و صفر درخواست مرجع. ZIP با `unzip -t` سالم است و manifest آن قابل تطبیق است. محیط محلی MCP SDK `1.29.0` داشت؛ GitHub Actions شمارهٔ ۳۶ روی commit `f52b2e693f400d0b511177d1aa9c4ebeac42319e` با SDK قفل‌شدهٔ `2.3.0` روی Linux و Windows سبز شد. همهٔ آزمون‌های Python موفق شدند؛ Windows آزمون‌های PowerShell 5.1 و 7، مسیر فارسی و اجرای کامل synthetic-live را نیز گذراند.

## گیت‌های ثابت G04

| گیت | وضعیت فعلی | شاهد/محدودیت |
|---|---|---|
| A | PASS محلی | طرح ثابت، schema، DAG، ابزارها، سؤال‌ها و بودجه |
| B | PASS محلی | engine/adapter مستقل و اجرای plan کوچک |
| C | PASS محلی | ۴۰ فراخوانی synthetic از CLI؛ دو صفحهٔ اختیاری بدون token، `NOT_RUN` |
| D | PASS محلی | تست‌های خطا، selector، deadline، oversize و وضعیت‌های کسب‌وکار |
| E | PASS محلی | ZIP، manifest، CRC، trace و null بودن نمره |
| F | PASS | CI شمارهٔ ۳۶؛ Linux/Windows با SDK ۲٫۳٫۰ و PowerShell 5.1/7 موفق |
| G | PASS محلی | مسیر کامل CLI و STDIO مصنوعی، بدون تماس بانک |
| H | OWNER_LIVE_PENDING | تنها پس از تأیید تازهٔ مالک؛ این محیط مجوز یا egress مالک را ندارد |

## محدودیت‌ها و اجرای مالک

۱. اجرای قبلی مالک با طرح قدیمی انجام شده و مجوزش به هش plan جدید منتقل نمی‌شود. گیت H قبلی، با توجه به نقص طرح و استثنای شبکه، PASS نامشروط نیست.

۲. هر تماس زنده ممنوع بود و انجام نشده است. پس از تأیید صریح plan جدید توسط مالک، حداکثر یک اجرا در پوشهٔ تازهٔ `E:\SHAHAB-MCP\acceptance-runs\g04-owner-live-002` انجام شود؛ retry خودکار ندارد. استثنای application-only باید برای همین run/plan تازه ایجاد شود؛ `external_egress_control_confirmed=false` ثبت خواهد شد و کنترل مستقل egress ادعا نمی‌شود.

۳. محدودیت‌های واقعی/محتوایی، از جمله نبود Gold، قابل‌خواندن‌نبودن احتمالی سند، unsupported بودن ابزار شعب، نبود token صفحهٔ بعد، و هر پاسخ not_found/partial، نباید شکست هارنس یا پذیرش معنایی تلقی یا پنهان شوند. تکرار آزمون live فقط یک‌بار به‌دست مالک مجاز است.

۴. CI شمارهٔ ۳۶ سبز است و ۵۰ کنترل از ۵۰ (۱۰۰٪) PASS هستند؛ معیار ۹۸٪ و گیت‌های A تا G پاس شدند. وضعیت پیاده‌سازی `IMPLEMENTATION_COMPLETE_OWNER_LIVE_PENDING` است. فقط اجرای واحد مالک در H و پذیرش معنایی `GOLD_PENDING` باقی است. `GOLD_PENDING` باقی می‌ماند و گیت H بدون run مالک تکمیل نمی‌شود.

## دستور مالک (پس از تأیید plan و ساخت فایل‌های مجوز واقعی)

مبنای checkout مالک: `E:\SHAHAB-MCP\acceptance-pr9`؛ پروژهٔ بانک: `E:\SHAHAB-MCP\gardeshgari-mcp`؛ Python بانک: `E:\SHAHAB-MCP\gardeshgari-mcp\.venv\Scripts\python.exe`. ابتدا checkout را به commit این PR به‌روزرسانی و هش plan را با مقدار این گزارش تطبیق دهید. فایل‌های مجوز و استثنای egress را فقط مالک و برای همین `run_id` ایجاد/تأیید کند؛ فایل نمونه‌ای در مخزن موجود نیست.

```powershell
& 'E:\SHAHAB-MCP\acceptance-pr9\mcp core\acceptance\g04\Run-G04-20Q.ps1' -Mode live -RunId 'g04-owner-live-002-OWNER-APPROVED' -BankProjectRoot 'E:\SHAHAB-MCP\gardeshgari-mcp' -BankPython 'E:\SHAHAB-MCP\gardeshgari-mcp\.venv\Scripts\python.exe' -ApprovalFile 'E:\SHAHAB-MCP\acceptance-pr9\owner-approval.json' -EgressAttestation 'E:\SHAHAB-MCP\acceptance-pr9\egress-attestation.json' -OwnerEgressControlled NO -Output 'E:\SHAHAB-MCP\acceptance-runs\g04-owner-live-002' -HarnessPythonPath 'E:\SHAHAB-MCP\acceptance-pr9\.venv\Scripts\python.exe' -OpenOutput
```

فایل ZIP اجرای مصنوعی: `mcp core/acceptance/g04/artifacts/offline-fixture-evidence.zip`. آن را با خروجی owner-live جایگزین نکنید؛ evidence مالک باید جدا و بدون overwrite حفظ شود.
