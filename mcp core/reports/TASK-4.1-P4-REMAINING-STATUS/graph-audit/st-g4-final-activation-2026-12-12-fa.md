# گزارش آزمون نهایی فعال‌سازی ST-G4

**نتیجهٔ گیت: `BLOCKED`؛ شواهد محلی اسکیل، بازیاب و STDIO مصنوعی موفق‌اند، اما فعال‌سازی خود پلاگین در نشست آزمون احراز نشد.** طبق معیار مالک، این نتایج جزئی معادل PASS برای ST-G4 نیستند.

## هویت و مبنا

- مأموریت: `TASK-4.1-P4-ST-G4-FINAL-ACTIVATION`.
- مخزن/PR/شاخه: `Brotherlouiee/shahab-mcp`, PR15، `evidence/task4-1-r4-status-scope-20261208`؛ PR در آغاز آزمون `OPEN/draft` بود.
- HEAD مرجع در شروع: `2eb1bd99d2e731d277640c7d4e10fb483642f269` (با GitHub تأیید شد).
- نشست Codex CLI تازه: نسخه `0.172.0-alpha.2`، شناسه `01a26717-cf28-7190-be40-92a7c5d619cd`. پردازه نشست ephemeral را ساخت؛ اتصال مدل/پلاگین به `chatgpt.com/backend-api/ps/mcp` با خطای proxy `HTTP CONNECT 403` برقرار نشد.
- پلاگین در فهرست ابزارها و MCP serverهای این نشست حاضر نبود؛ `codex mcp list` پاسخ `No MCP servers configured yet` داد. URL مالک در Chromium نیز با `ERR_TUNNEL_CONNECTION_FAILED` باز نشد. در نتیجه فراخوانی صریح پلاگین و مشاهدهٔ نسخهٔ سرویس ممکن نشد. نسخهٔ `0.1.1` فقط مشخصهٔ اعلام‌شدهٔ مالک است، نه نسخه‌ای که در این نشست احراز شده باشد.

## اسکیل مرجع

مسیر canonical در commit مبنا: `.agents/skills/bank-mcp-builder/SKILL.md`؛ بازنگری ۱۳؛ SHA-256 `b611d5d4a4b24ae99945ecb120ce894f0819803f897fdeafd2d752ac4a88dc94`. `validate_skill_discovery.py` روی checkout مرجع `PASS` داد و یک کپی canonical را یافت. این فقط تطابق فایل و manifest را ثابت می‌کند؛ بارگذاری اسکیل توسط پلاگین/مدل در نشست ناموفق احراز نشده است.

## بازیابی و مطالعهٔ منابع

فرمان دقیق از پوشهٔ `mcp core` با Python موجود و بدون نصب وابستگی اجرا شد:

```text
python -B scripts/lookup_knowledge.py "wheel provenance and retrieval preflight" --limit 5
```

کد خروج `0`، Python `3.12.14`، وضعیت `VERIFIED_FILES_LOOKUP`؛ پنج نتیجه به دو سند مادر ارجاع دادند. خروجی خام همراه گزارش است. پس از بازیابی، متن واقعی این بخش‌ها خوانده شد:

- `SHAHAB_MCP_ENGINEERING_LESSONS.md`، درس PR14، خطوط 243–246: Wheel فقط از مرجع پذیرفته‌شده انتخاب شود؛ بایت‌های آرشیو، نسخه/metadata، `RECORD` و مسیر import تطبیق داده شوند؛ نصب موفق به‌تنهایی provenance را ثابت نمی‌کند. برای replay بستهٔ دوم، همان Wheel و lock در مسیر تمیز pip حفظ شود؛ کد/lock/validator برای سبزشدن دستکاری نشود.
- `BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md`، خطوط 25–28 و 34–38: نام، نسخه، هش، metadata، `RECORD` و import واقعی باید با manifest برابر باشند؛ از Wheel و dependency دقیق استفاده شود؛ `pip check` و مسیر نصب کنترل شوند؛ در محیط سالم نصب/ساخت Core تکرار نشود و فایل‌های Core در مأموریت بانک ثابت تغییر نکنند.
- همان راهنما، خطوط 43، 72–76 و 93: fixture و پروژهٔ مصنوعی شاهد قرارداد/جداسازی است، نه پذیرش بانک واقعی؛ متن منبع بر گراف مقدم است و query موفق باید با منبع مقابله شود؛ بازیاب فقط‌خواندنی است.

## هویت Wheel و آزمون رفتاری واقعی

مانیفست مصوب `wheel-0.2.5-manifest.json` نسخهٔ نامزد پایدار `0.2.5`، توزیع `shahab-mcp-core`، اندازهٔ `56,180` بایت و SHA-256 `4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391` را اعلام می‌کند؛ هش فایل Wheel روی دیسک با مانیفست برابر است.

محیط موجود و سالم مورد استفاده: Python `3.12.14`، `shahab-mcp-core==0.2.5.dev13`، `mcp==2.3.0`. آزمون تعیین‌شده Wheel نصب‌شدهٔ `0.2.5.dev13` را به‌صورت صریح با SHA-256 `c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9` pin کرد؛ بنابراین این اجرا آزمون Wheel نامزد پایدار `0.2.5` نبود و آن دو نسخه با هم خلط نشده‌اند.

فرمان آزمون، دقیقاً یک‌بار اجرا شد:

```text
python -B tests/test_skill_workflow.py WorkflowTests.test_real_stdio_capture_with_persian_replay -v
```

نتیجه: کد خروج `0`; `Ran 1 test`; `OK` (`3.117s`). منبع آزمون از `mcp.Client` و `StdioServerParameters` استفاده می‌کند، Wheel را با نسخهٔ نصب‌شده انتخاب و SHA آن را در plan pin می‌کند و ۱۵ ابزار را از فرایند Core روی STDIO فراخوانی می‌کند. fixtureهای فارسی در حالت `offline` استفاده شدند؛ آزمون assert می‌کند ۱۵ ابزار ثبت شده، نتیجهٔ replay و freshness آفلاین درست است و پاسخ فارسی بازیابی می‌شود. هیچ بانک یا endpoint واقعی فراخوانی نشد. خروجی خام unittest همراه گزارش است.

## تعیین وضعیت

| گیت | وضعیت بر اساس آزمون این مأموریت |
|---|---|
| `P4-G1` | `PARTIAL`؛ validator، lookup و آزمون مصنوعی موفق؛ فعال‌سازی/فراخوانی پلاگین احراز نشد. |
| `P4-G4` / `ST-G4` | `BLOCKED`؛ نسخه/هش فایل محلی PASS است، اما فعال‌سازی پلاگین و بارگذاری واقعی اسکیل در نشست تازه شاهد ندارد. |
| `P4-G5` | `PARTIAL`; آزمون STDIO آفلاین موفق است؛ شاهد اجرای واقعی پلاگین هنوز لازم است. |

هیچ اسکیل، سند مادر، گراف، بازیاب، Core، Wheel یا معیار منجمدی تغییر نکرده است. PR15 باید باز و draft بماند؛ merge، Tag و انتشار انجام نشده‌اند. SHA کامیت حاوی این گزارش پس از push در توضیحات PR ثبت می‌شود.
