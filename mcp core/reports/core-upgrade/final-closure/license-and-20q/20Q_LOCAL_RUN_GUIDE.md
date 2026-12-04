# راهنمای اجرای محلی آزمون ۲۰سؤالی

**اجرا در این مأموریت انجام نشده است.** این راهنما برای پس از تصویب مالک است؛ plan فعلی را تا تکمیل تصمیم‌ها APPROVED نکنید.

## پیش‌نیازهای تصمیم و مسیرها

1. مالک باید متن ۲۰ سؤال، ترتیب، rubric، همهٔ پارامترها، هدف ۲۰۰/۲۰۰ و hash فایل plan را صریحاً تصویب کند؛ تصمیم را در `OWNER_DECISIONS.md` ثبت کنید و نسخه را ثابت کنید.
2. در نسخهٔ مصوب، مسیرهای مطلق `project_root`، `profile_path` و `python` را برای پروژهٔ گردشگری محلی قرار دهید. مسیر `core_wheel` نیز در صورت نیاز باید نام دقیق `shahab_mcp_core-0.2.4-py3-none-any.whl` و SHA-256 مرجع مورد استفاده را مشخص کند. مقادیر فعلی null هستند و قابل اجرا نیستند.
3. قبل از اجرا، Profile باید با `tool_prefix=tb` و `mode=live` منطبق باشد. route غایب به‌عنوان محدودیت ثبت می‌شود. هیچ credential، ارسال POST، ورود حساب یا عملیات مالی لازم/مجاز نیست.
4. خروجی باید یک مسیر تازه داخل پوشهٔ `acceptance` پروژهٔ گردشگری و بیرون از پوشهٔ Core باشد؛ runner خروجی موجود را overwrite نمی‌کند.

## اجرای capture پس از تصویب

در PowerShell، پس از انتخاب مسیرهای معتبر در فایل plan و داخل پروژهٔ گردشگری:

```powershell
$project = 'E:\SHAHAB-MCP\MCP گردشگری'
$plan = Join-Path $project 'acceptance\TOURISM_20Q_PLAN_APPROVED.json'
$run = Join-Path $project ('acceptance\runs\20q-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.json')
python -B 'E:\SHAHAB-MCP\mcp core\scripts\run_20q_acceptance.py' --plan $plan --output $run
```

Runner ابتدا نسخه و مسیر import هسته/پروژه، SHA Wheel و همسانی فایل‌های Core نصب‌شده با Wheel مرجع را کنترل می‌کند؛ سپس MCP SDK را روی STDIO راه می‌اندازد، ۱۵ ابزار را می‌شمارد و callها را به ترتیب طرح اجرا می‌کند. deadline طرح حداکثر ۶۰۰ ثانیه برای هدف مأموریت است. این آزمون ابزارمحور فقط GET/خواندن منابع عمومی را هدف می‌گیرد.

## ارزیابی پس از capture

ارزیاب انسانی برای هر Q پاسخ، evidence_keys واقعی و پنج عدد ۰..۲ را طبق `20Q_SCORING_RUBRIC.json` وارد می‌کند. هر کسر باید در `losses` با یک علت و یک dimension آشتی داده شود؛ برای `source_limitation` شاهد مشخص همان run الزامی است. سپس فایل امتیاز را به runner بدهید:

```powershell
python -B 'E:\SHAHAB-MCP\mcp core\scripts\run_20q_acceptance.py' --validate-scores 'E:\SHAHAB-MCP\MCP گردشگری\acceptance\runs\20q-SCORE.json' --raw 'E:\SHAHAB-MCP\MCP گردشگری\acceptance\runs\20q-RUN.json'
```

خروجی validator فقط `STRUCTURE_VALID_NOT_SEMANTIC_ACCEPTANCE` است. معنای پاسخ‌ها، صحت منبع، پذیرش ۲۰۰/۲۰۰ و هر استثنا را انسان/مالک تصویب می‌کند. فایل plan و raw را پس از تصویب/اجرا تغییر ندهید؛ هر اصلاح به نسخه و hash تازه نیاز دارد.
