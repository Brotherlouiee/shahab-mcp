# تحویل G04 ـ runner استاندارد ۲۰ سؤال گردشگری

## محدوده و مبنا

این بسته runner ثابت G04 را برای گردشگری 0.2.8 فراهم می‌کند: فایل پرسش‌های Q01 تا Q20، برنامهٔ نسخه‌دار فراخوانی‌ها، Adapter عمومی MCP/STDIO، موتور گردش کار مستقل از سؤال و بانک، اجرای آفلاین با fixture واقعی MCP SDK، بستهٔ شواهد، تست‌ها و راه‌انداز PowerShell. هیچ تغییری در کد Core، Profile بانک، Wheel بانکی یا قرارداد واقعی انجام نمی‌شود. آزمون زنده از ابر اجرا نمی‌شود و پاسخ fixture هرگز پاسخ بانک معرفی نمی‌شود.

مبنای شاخه، `main` پس از ادغام PR8 است: `39101e29ca6768fc97b6f13c3d6f3cb27e4d0e26`. هش سند تسک: `48c84daa3ad7dc93bbfa49b0b9a52abc4618a16bec656356eed1579d74a01875`. قرارداد پیوست مالک عیناً استفاده شد، بدون capture یا بازسازی: SHA-256 فایل `717ea30d29b39b5e004890e2cc43a7e3c465670f3216cd88ce9341f829a76d3e`؛ SHA-256 قراردادی canonical `1dabd3304f46fa49a84a41fdd27cb1efcae13a23602f0450e8600f06a3f029fd`؛ ۱۵ ابزار، `owner_tools_list`، صفر فراخوانی capture و اعتبارسنجی `VALID` مقابل Profile گردشگری 0.2.8.

## نتیجهٔ گیت‌های ثابت

| گیت | وضعیت | شاهد/محدودیت |
|---|---|---|
| G04-A | PASS | ۲۰ متن و شناسهٔ ثابت؛ validator طرح، schema، DAG، ابزارها، نگاشت پرسش و سقف‌ها را کنترل می‌کند؛ آزمون طرح خراب رد می‌شود. |
| G04-B | PASS | `g04_adapter.py` و `g04_workflow.py` مستقل از runner/سؤال‌اند؛ تست یک plan تک‌فراخوانی با همان موتور و Adapter واقعی STDIO fixture را اجرا می‌کند. |
| G04-C | PASS | اجرای offline از SDK و STDIO واقعی؛ ۲۳ فراخوانی برنامه‌ریزی‌شده، ۱۵ نام ابزار، ۲۰ رکورد سؤال و ZIP قابل بررسی. تمام محتوا synthetic و بدون درخواست بانک/مرجع است. |
| G04-D | PASS | تست selector مفقود/مبهم، partial/not_found/not_supported، خطای SDK و raw error، deadline، سقف گروه و fail-closed کنترل egress. وضعیت معنایی PASS تولید نمی‌شود. |
| G04-E | PASS | `result.json`, `questions.json`, `plan.json`, `invocations.jsonl`, گزارش و manifest داخل ZIP؛ آزمون ZIP و SHA هر عضو، ارجاعات سؤال→فراخوانی و null بودن امتیازها را کنترل می‌کند. |
| G04-F | PENDING_CI | ۸ تست G04 در محیط توسعه گذشت؛ اجرای این محیط از MCP SDK 1.29.0 استفاده کرد، درحالی‌که lock نسخه 2.3.0 را pin می‌کند. CI شاخه باید نتیجهٔ واقعی Linux/Windows و PowerShell 5.1/7 را تعیین کند. تا سبزشدن CI این گیت PASS نیست. |
| G04-G | PASS | مسیر یکپارچهٔ synthetic با همان plan/Adapter/engine و اجرای کوچک مستقل؛ اجرای زنده بدون کنترل egress بیرونی پیش از فایل‌ها/فرایند متوقف می‌شود. هیچ بانک زنده فراخوانی نشده است. |
| G04-H | OWNER_LIVE_PENDING | باید فقط روی رایانهٔ مالک، پس از تأیید فایل approval و گواهی واقعی egress، یک بار اجرا شود. این محیط دسترسی/گواهی egress مالک را ندارد؛ هیچ اجرای زنده یا پاسخ واقعی ادعا نشده است. |

تا وقتی CI قفل‌شده تمام نشده، وضعیت بسته `IMPLEMENTATION_PENDING_CI` است. پس از PASS گیت‌های A تا G، پیاده‌سازی آمادهٔ یک اجرای مالک خواهد بود؛ H بدون اجرای مالک باز می‌ماند. امتیاز معنایی هر ۲۰ پرسش `null` و `GOLD_PENDING` است.

در نخستین CI، Linux موفق شد و Windows همهٔ ۶۷ آزمون Python را با SDK قفل‌شده گذراند؛ smoke PowerShell 5.1 در آخرین چاپ خلاصه به‌علت encoding پیش‌فرض cp1252 شکست خورد، هرچند فایل‌های run ساخته شده بودند. طبق T17 خروجی کوتاه CLI به JSON ASCII-safe تغییر کرد و تست مسیر فارسی اکنون stdout را ASCII-only کنترل می‌کند. اجرای مجدد CI روی commit اصلاحی هنوز pending است.

## پیاده‌سازی و خروجی آفلاین

- `questions.json`: متن دقیق و ثابت بیست پرسش؛ نمره‌ها null و بررسی انسانی در انتظار است.
- `tourism_20q_plan.json`: ۲۳ call برای پوشش ۱۵ ابزار، پنج گروه، وابستگی‌های selector و سقف ثابت G04؛ هش قرارداد به فایل واقعی مالک متصل است.
- `g04_adapter.py`: مدیریت نشست MCP SDK/STDIO، initialize، tools/list، اعتبارسنجی inventory/schema، زمان، خطا و پاسخ خام.
- `g04_workflow.py`: اجرای plan تزریق‌پذیر و مستقل از بانک، resolver قطعی selector فارسی، کنترل schema، زمان و بودجه.
- `g04_runner.py`: preflight، اتصال Adapter/engine، گزارش بی‌طرف، JSON/JSONL/manifest و ZIP؛ semantic score تولید نمی‌کند.
- `test_g04.py`: هشت آزمون regression/integration برای گیت‌های A تا G.
- `Run-G04-20Q.ps1`: اجرای واحد PowerShell؛ live فقط با ورودی‌های صریح مالک و egress تأییدشده.
- `mission_ledger.jsonl`: خطاهای مرحلهٔ توسعه، جست‌وجوی دانش فنی، علت، اقدام و شاهد اعتبارسنجی.
- `artifacts/offline-fixture-evidence.zip`: بستهٔ synthetic حاصل اجرای واقعی مسیر SDK/STDIO، شامل JSON/JSONL/گزارش/manifest؛ شواهد بانک نیست.

محدودیت آزمون توسعه: interpreter این محیط `mcp==1.29.0` داشت؛ نسخهٔ `mcp==2.3.0` در فایل lock است. بنابراین اجرای محلی ۸ تست نشانگر سلامت کد در SDK موجود است، نه جایگزین CI قفل‌شده. آزمون زندهٔ گردشگری، آزمون مالک، آزمون شبکه و Gold در این محیط اجرا نشده‌اند.

## اجرای مالک پس از آماده‌شدن شاخه

یک‌بار فایل approval و egress attestation واقعی و منطبق با هش plan، پرسش‌ها، Profile، contract، دامنه‌های مجاز و بودجه را در مسیرهای محلی مالک آماده کنید. فایل‌های نمونه یا ساختگی معتبر نیستند. مسیر Python باید همان محیط دارای Wheel گردشگری 0.2.8، Core 0.2.3 و MCP SDK 2.3.0 باشد. سپس از PowerShell 5.1 در checkout این شاخه:

```powershell
& 'E:\SHAHAB-MCP\mcp core\acceptance\g04\Run-G04-20Q.ps1' -Mode live -BankProjectRoot 'E:\SHAHAB-MCP\MCP گردشگری' -BankPython 'E:\SHAHAB-MCP\MCP گردشگری\.venv\Scripts\python.exe' -ApprovalFile 'E:\SHAHAB-MCP\acceptance-20q-g04\owner-approval.json' -EgressAttestation 'E:\SHAHAB-MCP\acceptance-20q-g04\egress-attestation.json' -OwnerEgressControlled YES -Output 'E:\SHAHAB-MCP\acceptance-runs\g04-owner-live-001' -OpenOutput
```

فایل‌های تأیید در این بسته ساخته نشده‌اند و باید گواهی واقعی مالک را بازتاب دهند؛ در نبود آن‌ها اجرا باید متوقف شود. ZIP در `E:\SHAHAB-MCP\acceptance-runs\g04-owner-live-001\evidence.zip` ساخته و باز می‌شود. اجرای مالک یک‌باره است؛ در صورت شکست شبکه/محیط، خروجی و خطا حفظ شود و خودکار تکرار نشود.
