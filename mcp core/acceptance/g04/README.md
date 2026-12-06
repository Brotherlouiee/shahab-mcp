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
