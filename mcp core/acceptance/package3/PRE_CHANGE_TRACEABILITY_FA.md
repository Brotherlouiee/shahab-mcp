# ماتریس ردیابی پیش از تغییر — بستهٔ سوم

مبنا: `main` در `5ce4b13f8b5ffd70823cf1e8aa2c32c4149ac9e5`؛ PR13 ادغام‌شده؛ سقف مصوب مالک: ۹۰ دقیقه.

معیارهای بستهٔ اول/دوم ثابت‌اند؛ freeze V2 با SHA-256 `6e2429eab58f452491469fa449e7ffd7f5474f9ae4551b523e40511dc41bb3ac` و گزارش v2 بستهٔ اول با SHA-256 `9826171b90f4e688a24bf8b045aeb1e46469d67163fef243e047a47a821c8f7c`. Wheel نامزد `0.2.5.dev13` با SHA-256 `c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9` و SDK `2.3.0` است. این ماتریس پیش از هر تغییر کد/سند ساخته شد.

| شناسه | الزام ثابت | رفتار/شکاف موجود | مالک فایل | آزمون یا شاهد لازم |
|---|---|---|---|---|
| A01 | مرز معماری: Wheel مشترک، لایه بانکداری، Profile و Adapter؛ بدون کپی Core | Generator اکنون template ثابت و dependency را از نسخه pyproject می‌سازد؛ artifact/hash و وابستگی قابل بازتولید ثبت نمی‌شوند. | mcp core/scripts/new_bank.py؛ template/bank_project/* | آزمون هش/metadata artifact و dependency دقیق؛ بازرسی wheel/import. |
| A02 | پیش‌فرض امن، Profile بیرونی مستقل از cwd، نبود route/grant/POST و پاسخ محدودیت صادقانه | Profile خام امن و بدون route است؛ launcher مسیر صریح دارد. انتخاب artifact و metadata اجرایی وجود ندارد. | template/bank_project/config/bank_profile.json؛ __main__.py؛ mission_checkpoint.json | دو پروژه تولیدی؛ مسیر فارسی/فاصله‌دار و cwd متفاوت؛ آزمون not_supported. |
| A03 | Plan باید با candidate و runner همسو، DRAFT و بدون مجوز اجرای زنده بماند | Plan نمونه status=DRAFT است، اما mode=live و core_version=0.2.4 دارد؛ core_wheel صریح/هش‌دار ندارد. | mcp core/template/acceptance_20q_plan.json؛ scripts/run_20q_acceptance.py | اعتبارسنجی محلی طرح مصنوعی؛ آزمون runner که DRAFT را پیش از اجرا رد کند. |
| A04 | اسکیل واحد: شواهد/دانش/تابع مشترک/reuse پیش از کد؛ حداقل تغییر و مثبت/منفی؛ KG هنگام خطا | Revision 10 حفظ مسیر GitHub-first، Live-first مأموریت بانک مجاز، deadline/checkpoint و KG؛ الزام ساختارمند trace reuse برای هر قابلیت ناقص است. |  .agents/skills/bank-mcp-builder/SKILL.md | validator یکتایی/LF/hash/references؛ behavior-level invocation در Codex fresh runtime ممکن است این محیط نداشته باشد. |
| A05 | سیاست منبع SD-D01/02/03: پیوند به‌عنوان سرنخ؛ POST فقط مجاز و اثبات‌شده؛ بدون crawler | سیاست و راهنمای فعال خوانده شد؛ اجرای موجود bank tasks، GET-only. مأموریت حاضر هیچ live-bank authorization ندارد. | mcp core/docs/CONTROLLED_SOURCE_DISCOVERY_POLICY.md؛ BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md | یک اصلاح حداقلی در بند راهنمای فعال فقط اگر تعارض متن به‌طور مستقیم باقی بماند؛ آزمون رفتار policy در fixture. |
| A06 | استفاده مجدد واقعی در ۱۵ ابزار × دو پروژه، استقلال، restart، Unicode | Core exposes exact 15 ToolSpecs and shared AdapterBase/CatalogMixin/ContentMixin; current generator test calls only services on one generated project. | mcp core/src/shahab_mcp_core/{server,adapter,contracts}.py؛ tests/test_generator.py | آزمون integration جدید خارج از package2 acceptance inventory؛ trace per tool and assertions. |
| A07 | عدم موازی‌سازی transport/parser/registry؛ controls for wrong hash, invalid profile, cross-bank grant, missing evidence | Generator currently validates IDs/domain/destination and empty routes, but does not bind source wheel. Existing Core has Profile loader and authorization controls. | mcp core/scripts/new_bank.py؛ mcp core/tests/test_task041_* | Negative controls reuse existing validators; inspect no Core source is copied into build wheel. |
| A08 | پذیرش ثابت بسته ۲ و freeze/Gold/inventory unchanged | Freeze V2, package2 runner and historical outputs exist; package2 workflow tests exact wheel and SDK on Linux/Windows. | mcp core/acceptance/PACKAGE2_EVALUATION_FREEZE_V2.json؛ package2_runner.py؛ acceptance-harness.yml | Run unchanged package2 suite; new package3 checks under mcp core/tests and separate workflow. |
| A09 | PR فارسی، وضعیت واقعی هر gate، limits; no bank/live/Gold/merge | New branch clean from main after merged PR13; no changes yet. | new PR body; package3 mission checkpoint | CI and local evidence; ST-G4 requires fresh Codex runtime and must be NOT_EVALUATED if unavailable. |

## گیت‌های پذیرش منجمد

- `ST-G1`: تطبیق معیارهای معماری، مرجع بستهٔ اول و SD-D01/02/03؛ فقط اصلاح ضروری و موضعی.
- `ST-G2`: دو پروژهٔ مصنوعی مستقل، Wheel نصب‌شده با همان dev13، ۱۵ فراخوانی MCP/STDIO برای هر پروژه، Unicode، cwd جدا، restart و جداسازی.
- `ST-G3`: trace/assertion مسیر reuse برای هر ۱۵ ابزار و کنترل منفی؛ بدون تغییر Core یا کد موازی.
- `ST-G4`: skill واحد، revision/hash/manifest/validator؛ اجرای رفتاری skill فقط در نشست تازه Codex و با شاهد runtime.
- `ST-G5`: اجرای package2 ثابت روی همان freeze؛ هیچ تغییر در harness/freeze/Gold/inventory.
- `ST-G6`: Linux/Windows و PowerShell موجود، CI روی HEAD نهایی؛ skip یا نبود شاهد PASS نیست.

## وضعیت اولیه

تمام گیت‌ها `NOT_RUN` هستند. هیچ بانک واقعی، منبع زنده، Gold، یا تغییر کد انجام نشده است. موارد خارج از اختیار runtime (از جمله فراخوانی skill در نشست تازه Codex) با `NOT_EVALUATED/BLOCKED` گزارش می‌شوند.
