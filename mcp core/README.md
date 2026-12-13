# جعبه‌ابزار مشترک MCP شهاب — راهنمای نصب و توسعه

این مخزن توزیع و جعبه‌ابزار مشترک MCP شهاب (Shahab Shared MCP Toolkit) را نگه می‌دارد؛ مسیر تاریخی `mcp core/` و نام بستهٔ Python `shahab-mcp-core` شناسه‌های فنی‌اند. نامزد فنی `0.2.6` در PR19 با SHA-256 `e3f3ac79834c4f6287fa591267307699746a01f0da422a80437428817978dc00` دو ساخت مستقل و شش job نهایی CI موفق دارد، اما در کامیت بررسی‌شده هنوز در انتظار همگام‌سازی و پذیرش مالک است؛ ادغام و انتشار انجام نشده‌اند. تا آن زمان، هیچ مصرف‌کنندهٔ موجود خودکار مهاجرت نمی‌کند و مرجع نصب باید از مانیفست مصوب خودش انتخاب شود. `0.2.5` و `0.2.4` به‌عنوان artifactهای تاریخی و پین‌شده حفظ می‌شوند. وضعیت کامل و ترتیب مأموریت‌ها در `STATE.md` و روش ارتقا در سند نسخه‌بندی و مهاجرت ثبت شده است.

**وضعیت ۱۴ دسامبر ۲۰۲۶:** PR19 روی کامیت `875aedaeec02b684060831a58700caf8a5cdd175` نامزد فنی جعبه‌ابزار مشترک `0.2.6` را ثبت می‌کند. هر شش job در CI نهایی Windows و Ubuntu موفق‌اند؛ سازگاری با `0.2.5`، ۱۵ ابزار STDIO، رگرسیون C01 تا C04، replay آفلاین سه PDF و Package 2/3 در گزارش شواهد آمده‌اند. وضعیت هنوز `PENDING_TECHNICAL_VALIDATION` است؛ این گزارش جای پذیرش نهایی مالک، آزمون زندهٔ بانک یا انتشار را نمی‌گیرد. جزئیات در [مانیفست Wheel](reports/G05-CORE-026-STABILIZATION/wheel-0.2.6-manifest.json)، [شواهد تثبیت](reports/G05-CORE-026-STABILIZATION/evidence.json) و [PR19](https://github.com/Brotherlouiee/shahab-mcp/pull/19) است.

## مرجع توسعه

- `docs/SHAHAB_MCP_ENGINEERING_LESSONS.md`: قواعد مهندسی مشترک.
- `docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md`: فرایند و معیارهای پذیرش.
- `docs/SHARED_MCP_TOOLKIT_0_2_6_VERSION_AND_MIGRATION.md`: هویت نامزد ۰٫۲٫۶، سیاست نسخه‌بندی و مسیر ارتقای انتخابی بانک‌ها.
- `docs/SHARED_MCP_TOOLKIT_ROADMAP.md`: ترتیب مأموریت‌های PR19، گردشگری، آزمون ۲۰ سؤال، رابط امن و OCR.
- `../.agents/skills/bank-mcp-builder/SKILL.md`: تنها نسخه اسکیل در ریشه مخزن برای کشف استاندارد Codex؛ داخل پوشهٔ فنی `mcp core/` کپی نمی‌شود.
- گراف نهایی JSON/MD و `Graphify_MCP_Documents_Graph.manifest.json` در `docs/` قرار دارند. هش هر دو سند و هر دو خروجی تطبیق داده شده است؛ منشأ استخراج طبق گزارش همراه گراف است و اجرای CLI مستقلاً تکرار نشده است. هنگام عدم تطابق هش، از متن مرجع استفاده شود.

برای کشف پروژه‌ای اسکیل، ریشه مخزن را به‌عنوان workspace باز کنید؛ Codex مسیر استاندارد `.agents/skills/` را از ریشه می‌خواند. پیش‌پرواز `scripts/validate_skill_discovery.py` مسیر، revision ۱۴ و هش canonical `db1a4121cd154b63557c152aa911a35206554d1c6d96ceeacdc60d74533c9047`، یکتایی و دانش R4 را کنترل می‌کند؛ validator و مانیفست پروژه باید همین مقدار را پس از اعمال فایل اسکیل ثبت کنند. این کنترل ساختاری با مشاهده فعال‌سازی واقعی اسکیل توسط عامل یکسان نیست؛ وضعیت فنی ST-G4 برابر `NOT_EVALUATED` است و محدودیت احراز activation را مالک به‌عنوان استثنای مستند پذیرفته است. این استثنا خرابی اسکیل را ثابت نمی‌کند: افزونه از نوع skill است و MCP Server اختصاصی ندارد. SHA-256 اسکیل در manifest پروژه ثبت می‌شود. گراف پذیرفته‌شده ۱۷۰ گره، ۲۰۰ رابطه و ۳ ابررابطه دارد؛ بازیابی پذیرفته‌شده Q45/46، A39/40، N52/52 است و بازگشایی آن خارج دامنه است. جدول §۴ راهنما نقطه شروع یادگیری هدفمند، قالب `template/mission_checkpoint.json` برای ادامه مأموریت، و `template/acceptance_20q_plan.json` و `template/acceptance_20q_scores_example.json` برای برنامه و ارزیابی آزمون‌اند. طرح نمونه نیازمند تطبیق و تصویب است؛ دستور اجرای ابزارها در §§۳،۸،۹ راهنما. همه خروجی‌های مأموریت در مقصد بانک ذخیره می‌شوند.

## نصب Wheel نامزد ۰٫۲٫۶ در Windows PowerShell

نمونه زیر فقط برای آزمون نامزد PR19 است؛ پیش از پذیرش مالک و ادغام PR19، آن را به‌عنوان نسخهٔ فعال پروژه‌های جدید تلقی نکنید. در ریشه پوشهٔ تاریخی `mcp core/` با Python سازگار با metadata، محیط مستقل بسازید و lock دقیق نامزد را به‌کار ببرید:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-0.2.6.lock
python .\scripts\verify_wheel.py
.\.venv\Scripts\python.exe -m pip install --no-deps .\dist\shahab_mcp_core-0.2.6-py3-none-any.whl
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "from importlib.metadata import version; import shahab_mcp_core; print(version('shahab-mcp-core')); print(shahab_mcp_core.__file__)"
Get-FileHash -Algorithm SHA256 .\dist\shahab_mcp_core-0.2.6-py3-none-any.whl
```

Wheel نامزد `0.2.6` در PR19، نه نسخه منتشرشده: `dist/shahab_mcp_core-0.2.6-py3-none-any.whl`، ۶۱٬۷۰۲ بایت، SHA-256 `e3f3ac79834c4f6287fa591267307699746a01f0da422a80437428817978dc00`؛ مانیفست `reports/G05-CORE-026-STABILIZATION/wheel-0.2.6-manifest.json` و lock `requirements-0.2.6.lock` با SHA-256 `b8f3ec9803a244e29698049b90a88b81fe13cd25062710c7e2734380350c42c0`. گزارش آزمون و سازگاری در `reports/G05-CORE-026-STABILIZATION/evidence.json` است. شش job نهایی Core، Package 3 و Acceptance روی Windows و Ubuntu موفق‌اند. 0.2.5 با SHA-256 `4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391` تاریخی و برای محیط‌های پین‌شده حفظ است؛ `0.2.4` با SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db` rollback تاریخی است. هیچ Wheel بانک، Profile، Adapter، state یا محیط نصب‌شده با این نامزد مهاجرت نمی‌کند. نسخه، metadata، lock، هش و مسیر import را در هر محیط مستقل بررسی کنید؛ جزئیات در سند نسخه‌بندی و مهاجرت آمده است. نسخه در `pyproject.toml` هویت ساخت است؛ پذیرش از Wheel دقیق و نصب‌شده انجام شود. برای توسعه، `pip install -e .` فقط در محیط مستقل توسعه مجاز است.

## ایجاد بانک جدید

```powershell
.\.venv\Scripts\python.exe .\scripts\new_bank.py --name "نام بانک" --id bank_id --domain bank.example.ir --output E:\SHAHAB-MCP\bank_id-mcp
```

قالب در زمان تولید، dependency دقیق نسخهٔ جاری جعبه‌ابزار مشترک را از `pyproject.toml` می‌گیرد و route خالی دارد؛ در نتیجه هنوز MCP پذیرفته‌شده بانک نیست. در مقصد محیط مستقل بسازید، همان Wheel مرجع را نصب کنید و فقط Profile/Adapter مقصد را تکمیل کنید. از کپی سورس جعبه‌ابزار مشترک یا سرور بانک قبلی خودداری کنید. فایل Profile متعلق به پروژه بانک و خارج از site-packages است؛ آن را با `--profile` و مسیر مطلق به ماژول نصب‌شده بدهید. متغیر `SHAHAB_BANK_PROFILE` یا مسیر `config/bank_profile.json` در پوشه جاری نیز پشتیبانی می‌شود. نصب مستقل قالب و مسیر صریح Profile با اجرای واقعی SDK/STDIO در محیط تشخیصی آزموده شده است؛ نصب قفل‌شدهٔ نسخهٔ پایدار و اتصال پایهٔ زندهٔ دو بانک احراز شده‌اند؛ پذیرش کامل زندهٔ هر بانک و آزمون ۲۰ سؤال مستقل و هنوز احرازنشده‌اند. از ابزارهای عمومی موجود و آزمون ثابت ۲۰ سؤال طبق راهنما استفاده کنید. قالب نسخهٔ جعبه‌ابزار مشترک را خودکار از مرجع ساخت می‌گیرد؛ ارتقا فقط با انتشار نسخه جدید و آزمون مجاز است.

برای اجرای Wheel اختصاصی نصب‌شده بانک از هر پوشه‌ای، مسیر مطلق Profile را به مفسر محیط مستقل بانک بدهید؛ نمونه:

```powershell
& "$bank\.venv\Scripts\python.exe" -I -m bank_project --profile "$bank\config\bank_profile.json"
```

ساخت Wheel فقط در محیط دارای ابزار ساخت استاندارد (`setuptools>=68` و در صورت نیاز `wheel`) انجام می‌شود؛ این‌ها وابستگی زمان ساخت‌اند، نه وابستگی runtime جدید. اسکریپت `scripts/build_core_wheel.py` ساخت استاندارد را انجام می‌دهد و جایگزینی بایتی Wheel نسخه منتشرشده را رد می‌کند. نسخه قبلی پس از تأیید جایگزین، خارج از `dist/` فعال آرشیو شود.

## آزمون‌های قابل اجرا

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe .\scripts\run_synthetic_acceptance.py
.\.venv\Scripts\python.exe .\scripts\verify_generated_project.py --output .\reports\generated_project_acceptance.json
.\.venv\Scripts\python.exe .\scripts\validate_isolation.py
```

اعتبارسنجی ساخت و نسخه با `scripts/verify_wheel.py` انجام می‌شود. اعتبارسنجی نصب قالب، به‌طور پیش‌فرض محیط مستقل تازه با lock می‌سازد. برای محیط مستقل آماده و قابل‌حذف از `--bank-python` استفاده کنید؛ برای آزمون زنده یک یا چند `--live-profile` رسمیِ مجاز اضافه کنید. نبود آزمون زنده حکم `PASS_OFFLINE_ONLY` دارد؛ اختلاف lock، شکست `pip check` یا انسداد شبکه، پذیرش کامل نیست. گزینه `--diagnostic-mixed-dependencies` فقط تشخیصی است و هرگز PASS کامل نمی‌دهد.

پذیرش زنده فقط با Profile بانک مقصد، URL رسمی مشخص و runner عمومی `scripts/run_profile_acceptance.py`؛ در پایان هر مرحله آزمون ۲۰ سؤال مصوب و trace واقعی ۱۵ ابزار. replay آفلاین جای آزمون زنده نیست. گزارش‌های قدیمی را بازنویسی نکنید. برای تولید manifest پروژه پس از تغییر مجاز، `scripts/create_project_manifest.py` را اجرا کنید. برای evidence جدید از `scripts/create_evidence_manifest.py` استفاده کنید.

## امنیت و قرارداد

HTTPS GET ناشناس با TLS معتبر، allowlist دقیق و کنترل هر redirect مجاز است. POST فقط برای عملیات خواندنی مشخص، پس از اثبات بی‌اثری بر وضعیت، مجوز صریح همان مأموریت و کنترل سهمیه طبق SD-D02 قابل بررسی است؛ این بند مجوز عام نیست. crawler، POST نوشتنی، فرم، login و عملیات بانکی ممنوع‌اند. این مأموریت هیچ درخواست زنده به بانک ارسال نمی‌کند. لینک خارجی ارجاع است و خودکار باز نمی‌شود. stdout برای STDIO است، لاگ روی stderr. وضعیت‌ها: `ok`, `partial`, `not_found`, `not_supported`, `blocked`, `error`؛ تازگی `live`, `cached`, `offline`. Cache پیش‌شرط صحت نیست؛ provenance و hash شاهد حفظ شود.

## ساختار و تاریخچه

گراف `Graphify_MCP_Documents_Graph` فقط از دو سند Playbook و Engineering Lessons استخراج می‌شود. همگام‌سازی نسخهٔ ۰٫۲٫۶ به آن دو سند منبع اضافه نمی‌کند؛ بنابراین گراف و مانیفست هش آن بدون بازسازی حفظ می‌شوند. این گراف نمایهٔ این دو سند است و سند نسخه‌بندی جدید را دربرنمی‌گیرد.

`src/` سورس بستهٔ مشترک، `dist/` artifactهای نسخه‌دار و تاریخی (مرجع هر نسخه فقط مانیفست همان نسخه است)، `template/` قالب خالی، `scripts/` ابزار عمومی، `tests/` رگرسیون، `docs/` دانش اجرایی، `reports/` گزارش و دفاتر تاریخی و `evidence/` شواهد جدید. نسخه‌های قدیمی Wheel، گراف‌های قبلی، منابع تاریخی، گزارش‌های خام، اسکریپت‌های مخصوص مأموریت‌های گذشته و فایل‌های جایگزین‌شده در بسته پشتیبان خارجی `CORE_ORIGINAL_HISTORY_20261201.zip` محفوظ‌اند. محیط مجازی و cache در بسته فعال نیستند. از آرشیو به‌عنوان دستور اجرایی استفاده نکنید.
