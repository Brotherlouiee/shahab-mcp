# G05-POST-READ-P01-R01 · 0.2.7.dev2

[P01](../REPORT.md) · [PR20 Draft](https://github.com/Brotherlouiee/shahab-mcp/pull/20) · [شاهد](evidence.json) · [manifest](../wheel-0.2.7.dev2-manifest.json)

وضعیت هنگام ثبت گزارش PARTIAL تا تأیید [CI همان HEAD](https://github.com/Brotherlouiee/shahab-mcp/pull/20/checks). شروع محلی 11:49 UTC و ثبت شواهد 2026-12-14T12:00:59+00:00. شناسه نهایی با git rev-parse HEAD و نتیجه CI با checks همان commit قابل تطبیق است. PREFLIGHT_PASS آفلاین. اجرای واقعی و تأیید مالک انجام نشده‌اند.

| AC | پیش از اصلاح | شاهد مثبت و منفی پس از اصلاح |
|---|---|---|
|01|GAP توالی ثابت|PASS test_combinations و test_form_only_and_html_table، رد چرخه، ترتیب و مقصد در test_bad_contract_before_dispatch و test_scope_and_race|
|02|GAP یک مقدار|PASS M06 و test_xml_source_and_exact_public_query، test_no_post و test_actual_binding_expiry_optional_and_budget برای ابهام، نبود، انقضا، schema و query|
|03|GAP یک Cookie|PASS test_isolated_banks_and_sessions و test_cleanup_and_charging، رد domain/path/expiry و چرخش محدود|
|04|PASS_EXISTING کدک، GAP اتصال|PASS چهار خانواده و SOAP در test_combinations، test_read_codec و test_read_stdio برای bytes و MIME، رد جعل Header، charset و دستکاری بدنه|
|05|GAP projection و ادامه|PASS M01/M06/M11/M16 و test_link_and_fault، test_outcomes_and_progress برای Fault، تکرار، نبود پیشرفت، بازتاب راز، سقف و نتیجه خالی|
|06|PASS_EXISTING رزرو، GAP دامنه جدید|PASS test_scope_and_race، test_exact_grant_atomicity_and_parent، test_cleanup_and_charging، اسکن فایل و خروجی در test_offline_cli|
|07|GAP launcher|PASS test_r01_launcher روی Wheel و رد آلودگی، هش، مجوز و profile نامعتبر. test_live_historical_denied_before_process هر دو dev را رد کرد|
|08|GAP ترکیبی|PASS جدول زیر، ۳۵ ارسال مصنوعی، ۱۶ فرایند SDK مستقل|
|09|GAP شاهد HEAD|محلی ۱۴۷/۱۴۷ رگرسیون نامزد شامل Host، ۳۸/۳۸ آزمون نامزد و یک CLI تکمیلی. قرارداد ۱۵ ابزار مطابق شاهد. CI مرجع نهایی Windows/Linux|
|10|GAP هویت جدید|PASS دو ساخت یکسان، RECORD، pip check و منشأ نصب ایزوله. هش dev1 و 0.2.6 و lockها و Wheel بانکی 0.1.2 مطابق P01. هیچ تغییر بانکی یا پیش‌فرض|

## پوشش زوجی STDIO

single مستقل، consecutive دو POST با binding، form یک GET و چند کوکی، multi دو GET، چند binding و چرخش کوکی. صفحه‌بندی برای JSON، HTML و XML در multi است. متن تک‌نتیجه‌ای است. شماره M ترتیب آرایه matrix در شاهد است.

|کدک|حالت|پاسخ|ارسال|رکورد|شاهد|
|---|---|---|---:|---:|---|
| json | multi | application/json | 4 | 2 | PASS M01 |
| json | form | text/html | 2 | 1 | PASS M02 |
| json | consecutive | application/xml | 2 | 1 | PASS M03 |
| json | single | text/plain | 1 | 1 | PASS M04 |
| form | single | application/json | 1 | 1 | PASS M05 |
| form | multi | text/html | 4 | 2 | PASS M06 |
| form | form | application/xml | 2 | 1 | PASS M07 |
| form | consecutive | text/plain | 2 | 1 | PASS M08 |
| multipart | consecutive | application/json | 2 | 1 | PASS M09 |
| multipart | single | text/html | 1 | 1 | PASS M10 |
| multipart | multi | application/xml | 4 | 2 | PASS M11 |
| multipart | form | text/plain | 2 | 1 | PASS M12 |
| xml | form | application/json | 2 | 1 | PASS M13 |
| xml | consecutive | text/html | 2 | 1 | PASS M14 |
| xml | single | application/xml | 1 | 1 | PASS M15 |
| xml | multi | text/plain | 3 | 1 | PASS M16 |

## اجرا از ریشه مخزن

در محیط اختصاصی .candidate با Python 3.12 و Wheel نصب‌شده مطابق lock و setuptools 84.2.1، هش‌های زیر به ترتیب Wheel، manifest و lock هستند.

```powershell
& .\.candidate\Scripts\python.exe -I -B '.\mcp core\scripts\run_post_candidate.py' preflight --version 0.2.7.dev2 --wheel 025b5c7d687f854f0ac35c80a7cfc22368124c1ac508d8a7a8bf58d4458e318c --manifest 83635df44ed2e83d0e5ad9d67370ee294457b09c6d415b9388e01576fdf7c9cb --lock 091665714b8fe2b45a134330584f7c1930a939b3f278f4864892576261d4ea23
& .\.candidate\Scripts\python.exe -I -B '.\mcp core\scripts\run_post_candidate.py' live --version 0.2.7.dev2 --wheel 025b5c7d687f854f0ac35c80a7cfc22368124c1ac508d8a7a8bf58d4458e318c --manifest 83635df44ed2e83d0e5ad9d67370ee294457b09c6d415b9388e01576fdf7c9cb --lock 091665714b8fe2b45a134330584f7c1930a939b3f278f4864892576261d4ea23 --bundle '<APPROVED_DIRECTORY>' --approval-sha256 '<OWNER_SUPPLIED_SHA256>'
```

برای بررسی بدون اجرا، live را به ready تغییر دهید. پوشه مصوب شامل bank.json، plan.json، policy.json نسخه ۳ و approval.json است. طرح شامل authorization_ref متناظر با approval_ref و read_only_ref مطابق evidence قاعده است. bank_sha256 به فایل runner نمونه، launcher_sha256 به test_host_authority.py و policy به هش plan و profile و Core مقید است. قالب approval دقیقاً مطابق approved در runner شامل status=APPROVED، purpose=candidate-public-read، artifact مطابق شاهد، authorization_ref، policy_sha256 و runner_sha256 است. هش تأییدیه باید مستقل از مالک برسد. هر پوشه اجرای واقعی یک‌بار مصرف است. فقط fixture مصنوعی در این مأموریت اجرا شد.

## دامنه

read_plan و read_result قرارداد بسته، کنترل‌های فرم، projection و ادامه را پیاده می‌کنند. read_flow، source، adapter_base و Host هویت، محدودیت و تسویه را متصل می‌کنند. runner، fixture، تست‌ها و pin آزمایشی CI مخصوص نامزدند. مسیر رسمی ۲۰ سؤال، v1/v2، اسکیل و نسخه‌های قبلی بدون تغییر باقی ماندند.

نشست host-only و Secure است. SameSite مرورگر شبیه‌سازی نمی‌شود. charset مصوب UTF-8 است. query فقط تطبیق مقدار عمومی از پیش مصوب دارد. لینک فقط نشانگر ادامه در مقصد ثابت است. cursor داخل flow می‌ماند و نمونه branches توکن خارجی را نمی‌پذیرد. سقف با partial مشخص می‌شود. طبقه‌بندی فیلد عمومی و تأیید read-only بر عهده مالک است. JS و CAPTCHA و upload پشتیبانی نمی‌شوند. تصمیم درباره قرارداد واقعی، بسته‌های بعدی شامل GraphQL/RPC، متن مستقل، batch، streaming و قالب‌های دودویی و پذیرش نهایی با مالک است.
