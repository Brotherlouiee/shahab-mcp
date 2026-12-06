# بستهٔ اجرای G04 و اصلاحیهٔ R1

## هدف و مرز

این پوشه اجرای تکرارپذیر ۲۰ پرسش ثابت برای Tourism 0.2.8 را فراهم می‌کند: طرح نسخه‌دار، adapter و engine مستقل MCP/STDIO، runner، replay محدود از capture واقعی مالک، fixture مصنوعی، تست‌ها و راه‌انداز PowerShell. هسته، Profile و wheel بانک تغییر نکرده‌اند. هیچ درخواست زنده به بانک یا وب‌سایت در این اصلاحیه انجام نشده است.

قرارداد همان ورودی واقعی مالک است و دوباره استخراج یا بازسازی نشده: هش فایل `717ea30d29b39b5e004890e2cc43a7e3c465670f3216cd88ce9341f829a76d3e`، هش canonical `1dabd3304f46fa49a84a41fdd27cb1efcae13a23602f0450e8600f06a3f029fd`، Profile SHA `297d91fd02e937443f0c548dafcf4fb8a769d9399e699c674082b820e58767b9`. سؤال‌ها تغییری نکرده‌اند و SHA آنها `dbc6910d07ff29ff82168e755d424080ff9c5002ea030ea4afaaec468e9f7378` است.

## نتیجهٔ R1

طرح `tourism-g04-20q-v2` دارای ۴۲ فراخوانی ممکن، ۱۵ ابزار و ۲۰ سؤال است؛ سقف سخت ۴۹ است. هفت call قبلی با replay capture و انتخاب‌های دقیق‌تر بررسی شدند. آزمون کامل CLI در حالت synthetic-live dispatch کرد و از ۴۲ حالت ممکن، ۴۰ فراخوانی پاسخ گرفت؛ دو صفحهٔ دوم به‌علت نبود token همان اجرا به‌درستی `NOT_RUN` شدند. هیچ وابستگی مسدودی، درخواست بانکی یا درخواست مرجع در fixture رخ نداد. پاسخ‌ها synthetic هستند و نتیجه `NOT_A_BANK_RESULT`، نمره‌ها null و `GOLD_PENDING` است.

| گیت | وضعیت | توضیح |
|---|---|---|
| A | PASS محلی | schema و plan ثابت، نگاشت، ابزارها و بودجه آزموده شد. |
| B | PASS محلی | adapter و engine قابل استفادهٔ مستقل؛ آزمون plan کوچک دارد. |
| C | PASS محلی | CLI/STDIO مصنوعی: ۴۰ پاسخ، ۲ شاخهٔ شرطی `NOT_RUN`، ۱۵ ابزار، ۲۰ سؤال. |
| D | PASS محلی | selectorها، خطا، timeout، oversize و وضعیت‌های business بررسی شدند. |
| E | PASS محلی | evidence ZIP و manifest و CRC بررسی شدند. |
| F | PASS | CI شمارهٔ ۳۶ با SDK قفل‌شدهٔ ۲٫۳٫۰؛ Linux/Windows و PowerShell 5.1/7 سبز. |
| G | PASS محلی | مسیر CLI کامل با fixture؛ صفر درخواست بانک و مرجع. |
| H | OWNER_LIVE_PENDING | فقط مالک پس از تأیید تازه؛ تکرار اجرای بانک در این محیط انجام نمی‌شود. |

وضعیت R1 `IMPLEMENTATION_COMPLETE_OWNER_LIVE_PENDING` است. CI شمارهٔ ۳۶ و گیت‌های A تا G PASS هستند؛ ۵۰/۵۰ کنترل (۱۰۰٪) ثبت شده‌اند. تعداد PASS/50 و شاهد هر کنترل در `G04_R1_ACCEPTANCE.json` آمده؛ گزارش تفصیلی و جدول ۲۰ سؤال در `G04_R1_REPORT_FA.md` است. اجرای مالک و پذیرش معنایی انجام نشده‌اند.

## فایل‌های کلیدی

- `tourism_20q_plan.json`: plan نسخهٔ دوم؛ هش canonical در JSON پذیرش و گزارش ثبت شده است.
- `tourism-0.2.8-owner-contract.json` و `questions.json`: ورودی‌های پین‌شده و بدون تغییر.
- `g04_adapter.py`, `g04_workflow.py`, `g04_runner.py`: transport، resolver/engine، پیش‌بررسی و بسته‌بندی شواهد.
- `fixture_input_schemas.json`: schemaهای ۱۵ ابزار fixture بر اساس قرارداد واقعی.
- `replay-owner-capture.json`: استخراج کوچک و redacted از capture تاریخی به‌همراه هش منشأ.
- `test_g04.py`: ۱۶ آزمون مرتبط G04؛ پس از اصلاح انتظار شاخهٔ شرطی ۱۶/۱۶ گذشت.
- `artifacts/offline-fixture-evidence.zip`: خروجی مسیر کامل CLI/STDIO مصنوعی، manifest و trace؛ هیچ دادهٔ اجرای زنده نیست.
- `G04_R1_ACCEPTANCE.json`: وضعیت ۵۰ کنترل و گیت A تا H، بدون PASS برای شواهد ارائه‌نشده.
- `G04_R1_REPORT_FA.md`: مقایسهٔ baseline/replay/fixture، جدول ۲۰ پرسش و دستور مالک.
- `mission_ledger.jsonl`: خطاها، جست‌وجوی دانش فنی، علت، تغییر و نتیجهٔ آزمون.

## دستور اجرای مالک

فقط پس از بررسی و تأیید صریح plan جدید و ایجاد دو فایل واقعی `owner-approval.json` و `egress-attestation.json` برای run تازه از همین هش‌ها استفاده شود. مجوز run قبلی قابل استفاده مجدد نیست. گواهی application-only کنترل مستقل egress را ثابت نمی‌کند و گزارش این محدودیت را حفظ می‌کند. مسیرها و فرمان دقیق در گزارش فارسی ثبت شده است. خروجی اجرا در `E:\SHAHAB-MCPcceptance-runs\g04-owner-live-002\evidence.zip` خواهد بود و نباید روی ZIP synthetic نوشته شود.

## وضعیت اصلاحیهٔ G04-R2

R2 ارزیاب میدانیِ محدود و قطعی را در `g04_evaluator.py` از orchestration جدا می‌کند؛ ruleها و نیازهای ۲۰ پرسش در `g04_requirements.json` نسخه‌دار هستند. هر شاهد با JSON Pointer، شناسهٔ فراخوانی، هش پاسخ، متن خام، دامنهٔ منبع و وضعیت اتصال منبع نگهداری می‌شود. نگاشت نیاز به فراخوانی مجاز اعمال شده تا متن یک محصول یا ابزار برای نیاز محصول دیگر شاهد نشود. نرخ/مبلغ/مدت فاقد مقدار صریح، مرحلهٔ فاقد دستور اجرایی، لینک مقصد تأییدنشده و title فایل PDF به‌عنوان متن خوانده‌شده قبول نمی‌شوند. score و answer در همه مسیرها `null` و پذیرش معنایی `GOLD_PENDING` می‌ماند.

فایل `g04_diagnostics.py` هر رکورد را جداگانه طبقه‌بندی می‌کند، findingهای همسان را با occurrenceهایشان ادغام می‌کند، سطح قطعیت انتساب را مستقل از قطعیت مشاهده نگه می‌دارد و backlog مؤلفه‌ای می‌سازد. نبود بایت HTML/PDF/XML مانع انتساب قطعی به Core، تطبیق بانک یا منبع رسمی است. خروجی تازه شامل assessment، diagnosis، گزارش، manifest و ZIP است؛ replay با `g04_replay.py` روی capture محفوظ اجرا می‌شود و archive ورودی را تغییر نمی‌دهد.

طرح `tourism_20q_plan.json` در نسخهٔ v3 دارای ۴۴ فراخوانی ممکن، ۴۲ فراخوانی غیرشرطی و دو فراخوانی صفحهٔ دومِ شرطی است؛ ۱۵ ابزار، ۲۰ پرسش، گروه retrieval با ۱۴ فراخوانی، سقف سخت ۴۹ و حداکثر گروه ۱۵ حفظ شده است. این افزایش، مجوز اجرای بانکی تازه نیست. در اجرای مصنوعی کامل ۴۲ فراخوانی dispatch شدند و دو صفحهٔ دوم به علت نبود token همان اجرا `NOT_RUN` ماندند؛ هیچ درخواست بانکی یا وبی ارسال نشد.

بازپخش capture واقعی مالک با SHA-256 `95a2f49aa1069def3fd93026db6024a1ab540e80c05db31a92822d9f5f848754`، ۴۲ رکورد و ۲۰ سؤال را ارزیابی می‌کند. خروجی R2 در `artifacts/r2-owner-replay/` و اجرای مصنوعی در `artifacts/r2-synthetic-live/` قرار دارد. هیچ‌یک Gold یا پذیرش معنایی بانک نیست. خلاصهٔ یافته و وضعیت کنترل‌های ثابت در `G04_R2_REPORT_FA.md` و `G04_R2_ACCEPTANCE.json` ثبت شده‌اند.

### بازپخش و توسعهٔ قاعده

برای بازپخش آفلاین capture، فایل ZIP مالک را به مسیر ورودی محلی بدهید و مسیر خروجی جدیدی انتخاب کنید؛ مسیر خروجی باید هنوز وجود نداشته باشد:

```bash
python "mcp core/acceptance/g04/g04_replay.py" "/path/to/evidence.zip" --output "mcp core/acceptance/g04/artifacts/my-new-replay"
```

موتور ZIP را استخراج نمی‌کند؛ نام اعضا و مانیفست را دقیق می‌سنجد، CRC، هش پاسخ خام/ساخت‌یافته و تطابق JSONL با result را کنترل می‌کند و در ورودی خراب fail-closed می‌شود. برای افزودن rule، نیاز تازه را در `NEEDS` و نگاشت `NEED_CALLS` تعریف کنید، شرط قطعی و توضیح‌پذیر را در `_explicit_need_status` یا `_need_status` پیاده کنید، سپس یک آزمون مثبت و یک ضدنمونهٔ منفی با شاهد ثابت اضافه کنید. انتظار آزمون باید مستقل و صریح باشد؛ اجرای تابع و بررسی صرف وجود کلید، oracle مستقل محسوب نمی‌شود. آزمون‌های R2: `python -B -m unittest "mcp core/acceptance.test_g04_r2" -v`؛ اجرای کل مجموعه: `python -B -m unittest discover -s "mcp core/acceptance" -p "test_*.py" -v`.

### فرمان‌های مالک برای اجرای تازه

اجرای زیر فقط بعد از تأیید صریح plan v3، تهیهٔ مجوز تازهٔ همان run و بازبینی هش commit انجام شود. placeholderهای commit، run، approval و egress باید پیش از اجرا با مقادیر واقعی پر شوند؛ فایل approval در این PR ساخته نشده است. خروجی در پوشهٔ تازه ذخیره می‌شود و مسیر run قبلی دست‌نخورده می‌ماند.

```powershell
git fetch origin mission/acceptance-20q-g04; git checkout --detach <final-commit-sha>
```

```powershell
$run='g04-owner-live-r2-'+[guid]::NewGuid().ToString('N'); & 'e:\shahab-mcp\gardeshgari-mcp\.venv\scripts\python.exe' 'e:\shahab-mcp\acceptance-pr9\mcp core\acceptance\g04\g04_runner.py' --plan 'e:\shahab-mcp\acceptance-pr9\mcp core\acceptance\g04\tourism_20q_plan.json' --questions 'e:\shahab-mcp\acceptance-pr9\mcp core\acceptance\g04\questions.json' --profile 'e:\shahab-mcp\acceptance-pr9\mcp core\acceptance\profiles\tourism-0.2.8.json' --contract 'e:\shahab-mcp\acceptance-pr9\mcp core\acceptance\g04\tourism-0.2.8-owner-contract.json' --mode live --output "e:\shahab-mcp\acceptance-runs\$run" --run-id $run --bank-project-root 'e:\shahab-mcp\gardeshgari-mcp' --bank-python 'e:\shahab-mcp\gardeshgari-mcp\.venv\scripts\python.exe' --approval-file 'e:\shahab-mcp\acceptance-runs\owner-approval-r2.json' --egress-attestation 'e:\shahab-mcp\acceptance-runs\egress-attestation-r2.json' --owner-egress-controlled NO
```

`external_egress_control_confirmed=false` باید در مجوز واقعی بماند مگر کنترل مستقل شبکه واقعاً برقرار و اثبات شده باشد. Core ممکن است برای برخی خطاهای HTTP retry داخلی کند؛ `max_retries=0` فقط retry هارنس را محدود می‌کند و تعداد درخواست HTTP از شمار MCP قابل استنتاج نیست. اگر پیش‌بررسی/مجوز رد شد، همان run را خودکار تکرار نکنید؛ ابتدا مالک باید مشکل را بررسی و مجوز تازه صادر کند.

# بازپخش تشخیصی G04-R3

اسکریپت `g04_r3_replay.py` دو قالب تاریخی archive گردشگری و سامان را آفلاین می‌خواند، CRC و manifest را کنترل می‌کند، رکوردها را به شناسهٔ طرح نرمال می‌کند و صرفاً وضعیت‌های مستقیم اجرا و مشاهده‌های عمومیِ شاهددار را projection می‌کند. اجرا:

```text
python "mcp core/acceptance/g04/g04_r3_replay.py" --tourism "evidence(7).zip" --saman "evidence(6).zip" --out actual.json
python verify_r3.py --captures <owner-capture-directory> --actual actual.json --output score.json
```

خروجی این اسکریپت Gold یا ارزیابی کامل معنایی نیست. در وضعیت فعلی facts معنایی ۳۰گانهٔ گردشگری و ۱۲گانهٔ سامان تولید نمی‌شوند و ارزیابی مستقل شکست می‌خورد؛ مسیر live، ارزیاب کامل ۲۰ پرسش و M01–M31 نیز هنوز به این ورودی مشترک وصل/احراز نشده‌اند. وضعیت این محدودیت‌ها در `G04_R3_ACCEPTANCE.json` و `G04_R3_REPORT_FA.md` ثبت شده است.
