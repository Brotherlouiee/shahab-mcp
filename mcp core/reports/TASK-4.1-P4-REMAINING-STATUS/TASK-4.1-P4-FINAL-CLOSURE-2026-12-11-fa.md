# گزارش خاتمهٔ فنی بستهٔ چهارم — تسک ۴.۱

> **اصلاحیهٔ مالک و ممیزی مستندی، ۱۲ دسامبر ۲۰۲۶:** گراف نهایی، بازیاب و نگاشت جاری S09 رسماً پذیرفته شدند؛ آزمون تاریخی و oracle ثابت محفوظ‌اند. ادعای نبود فیلد `claim_status_in_graph` در گزارش اولیه نادرست بود. ۱۴۷ شاهد با تطبیق یکتای رابطه، منبع و locator اصلاح شدند: ۱۴۶ مستقیم و ۱ استنباطی؛ وضعیت تاریخی نگهداری شده است. شش گیت تجمیعی EV-G1 تا EV-G6 جدا از ۲۶ ردیف قبلی ثبت شدند. مبنای حکم آفلاین آن‌ها قرارداد خروج runner منجمد و CI موفق a293273 است، نه دانلود مستقل گزارش خام هر گیت. P4-G3 بسته است؛ ST-G4 و پذیرش نهایی بسته، ادغام و انتشار باز هستند. متن زیر گزارش تاریخی تحویل قبلی است و در موارد یادشده با ماتریس جاری و این اصلاحیه جایگزین می‌شود.

**وضعیت:** `READY_FOR_OWNER_REVIEW_WITH_OPEN_GATES`، نه پذیرش کامل بسته. PR15 باز و draft است. اجرا در 2026-12-11 ساعت 20:19:29 UTC شروع شد و مهلت ۶۰ دقیقه‌ای 21:19:29 UTC است. ادغام، Tag، انتشار محصول، پذیرش رسمی گراف یا Gold انجام نشده است.

## حکم گیت‌ها

| گیت | وضعیت جاری | شاهد/باقی‌مانده |
|---|---|---|
| P4-G1 | PARTIAL | preflight ساختاری skill موفق؛ ST-G4 به‌دلیل نبود state قابل‌نوشتن Codex باز است. |
| P4-G2 | PASS | دو سند مادر با manifest مصوب byte-identical و بدون تغییر هستند. |
| P4-G3 | READY_FOR_OWNER_REVIEW | گراف، حفظ baseline و بازیاب از نظر فنی شاهد دارند؛ پذیرش معنایی نهایی و نگاشت S09 نزد مالک باز است. |
| P4-G4 | PARTIAL | نامزد revision 13 همگام و validator موفق است؛ فعال‌سازی واقعی ST-G4 مسدود است. |
| P4-G5 | PARTIAL | crosswalk جاری ۲۶ ردیف دارد؛ CI مربوط به HEAD نهایی همگام‌سازی روی Linux/Windows و PowerShell 5.1/7 موفق است؛ ST-G4 همچنان باز است. |
| P4-G6 | PASS فنی نامزد | Wheel `0.2.5`، SHA-256 `4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391`. `0.2.5.dev13` فقط replay تاریخی و `0.2.4` فقط rollback است. نامزد 0.2.5 منتشرنشده است. |
| P4-G7 | NOT_EVALUATED | پذیرش مالک و مجوز جداگانهٔ merge/Tag/release لازم است؛ PR draft حفظ می‌شود. |

## گراف و بازیابی

هش‌های جاری منطبق با مراجع مأموریت‌اند:

- Engineering Lessons: `50be67fa94713df28c3d56b671434dd1a73b7b5f80d70110101d3bbb41d9a089`
- Playbook: `ed214c8e49ebc70182f27ca4ff8c0b1afafdbafc3d502c0b2b103fccf376aa86`
- گراف JSON / MD / manifest: `42c514009eb5639837bcb3caf6f45fe0b29cfe8d713a017a6e22661bb7c53f7d` / `bb3b6bb8b4ee99e1eca7886367efff74846299c4742604dd1fb43e9fbabb884a` / `ded4eb6c4d21b189baf116a69361ba9b3b45dd0ceac37904d47121c39da4b6f6`
- `lookup_knowledge.py`: `7c7e4964e11ff59239daafb832a9d1b077ff24481b6910d97106e89e05e88bfd`
- بازیابی نهایی: raw `d53bf17a6df1600beca56d531fe9336cda47f608812589e52ab6af0401ce91c9`؛ score `bc667f16e8cdfaf4a67be6a1120360432286d278982405c399abdfed50c76f1b`؛ oracle `57deaa816636f4559ce447e9e45c16ef49f6afe799b603ef6a80956fa6f07604`.

گراف ۱۷۰ گره، ۲۰۰ رابطهٔ جهت‌دار و ۳ ابررابطه دارد و baseline تاریخی ۸۷/۸۲/۱ را نگه می‌دارد. ممیزی فنی ۳۷۳/۳۷۳ اقلام گراف و ۲۶۳/۲۶۳ گزارهٔ منبع را تعیین‌تکلیف کرده؛ ۸۲/۸۲ رابطهٔ تاریخی با منابع جاری تطبیق دارد. پذیرش معنایی مالک از این ممیزی فنی جداست. ممیزی جاری دیگر فیلد `claim_status_in_graph` ندارد (۰ رخداد)؛ عدد تاریخی ۱۴۷ فقط در گزارش تاریخی می‌ماند و هیچ برچسبی کورکورانه تغییر یا منبع/گرافی ویرایش نشد. نمایهٔ DiGraph تعداد ۱۹۵ زوج را نشان می‌دهد چون پنج گروه رابطهٔ موازی هم‌مبدأ/هم‌مقصد را projection ادغام می‌کند؛ JSON هر ۲۰۰ رابطه را نگه می‌دارد.

اجرای مستقل ۴۶ پرسش CLI روی بازیاب مصوب: Q=45/46، A=39/40، N=52/52؛ ۴۶/۴۶ با exit code صفر و `VERIFIED_FILES_LOOKUP`؛ در قیاس با اجرای عملیاتی قبلی رگرسیون موردی صفر. تنها مورد باقی‌مانده `HIST-C08-fa` است (Playbook خط ۱۲۹ در خروجی نیامد) و بهینه‌سازی آتی محسوب می‌شود؛ اجرای الگوریتم یا بهینه‌سازی بیشتر انجام نشد. locatorهای جاری S09 در Lessons خطوط ۸۹/۱۰۷ و Playbook خط ۱۲۹ هستند؛ oracle تاریخی خط ۸۷ دست‌نخورده است. تصمیم مالک دربارهٔ پذیرش این نگاشت pending است.

## همگام‌سازی skill و Wheel

Canonical skill در `.agents/skills/bank-mcp-builder/SKILL.md` باقی ماند؛ revision و frontmatter همان ۱۳ است؛ SHA-256 نهایی `b611d5d4a4b24ae99945ecb120ce894f0819803f897fdeafd2d752ac4a88dc94` است. فقط سه خلأ مرجع همگام شد: مسیر یکتا نسبت به ریشهٔ checkout، انتخاب Wheelهای 0.2.5/dev13/0.2.4 با manifest و hash دقیق، و اجرای بازیاب از پوشهٔ `mcp core/` با `python -B ... --limit 5` و تفسیر status/fallback/source. قواعد امنیت، KG، توقف، retry، live permission، معیارهای منجمد، plan DRAFT و جدایی Gold حفظ شدند.

Wheel `0.2.5`، dev13 و rollback 0.2.4 در بایت موجود با هش مورد انتظار تطبیق دارند. `pyproject.toml` فقط `src/shahab_mcp_core*` و `data/*.json` را بسته‌بندی می‌کند؛ منبع Wheel، lockها و مصرف‌کنندگان ذکرشده تغییر نکردند. پس ساخت/نصب Wheel یا اجرای کامل replay دوباره لازم نبود. وضعیت CI روی HEAD آزموده‌شدهٔ `8081c9c`: Core run `48871769521`، Package 3 `48871769483`، acceptance harness `48871769425` روی همین head، همگی success؛ Windows PowerShell 5.1/7 و replay بستهٔ دوم نیز در run پذیرش کنترل شدند. ST-G6 current-head CI بسته است.

## آزمون‌های اجرای closure

- `validate_skill_discovery.py`: PASS؛ revision 13، مسیر یکتا، hash/LF، ۳۶ payload در R4 و Project File Manifest.
- `test_package3_invariants.py`: ۲/۲ PASS؛ freeze تاریخی و rollback 0.2.4 حفظ شده‌اند.
- `test_skill_workflow.py`: ۱۰/۱۰ PASS با Python 3.12.14 و MCP SDK 2.3.0 از virtualenv پذیرش موجود. اجرای نخست با Python پیش‌فرض Codex ۸ مورد موفق و ۲ مورد خطای import داشت چون SDK محیط Codex `mcp.Client` ندارد؛ همان مجموعه با محیط پروژه اجرا و کامل PASS شد، بدون نصب dependency.
- smoke مسیر عملیاتی lookup: PASS، خروجی و هش‌ها در `graph-audit/skill-knowledge-smoke.json`.
- preflight PowerShell محلی اجرا نشد؛ `pwsh` در executor موجود نیست. شواهد Windows PowerShell 5.1 و PowerShell 7 در runهای CI بالاست؛ آزمون CI روی HEAD همگام‌شده هنوز لازم است.

## ST-G4 و مرز معماری

CLI موجود `codex-cli 0.172.0-alpha.2` است، اما `$HOME/.codex` در executor قابل‌نوشتن نیست. فقط `codex --version` اجرا شد؛ نشست تازه یا فعال‌سازی skill رخ نداد. بنابراین ST-G4 با علت `BLOCKED_CODEX_RUNTIME_STATE_DB_READONLY` باز می‌ماند؛ validator، CLI lookup و CI جای شاهد runtime نیستند. هیچ دسترسی یا DB تغییر داده نشد.

برای مرز معماری، سند read-only `Brotherlouiee/shahab-demo/docs/SHAHAB_PHASE_2_DEVELOPMENT_BLUEPRINT.md` از commit `40f6871c68bf146fa6d41093121dd8a3a92e20bd` خوانده شد (blob `9681c2bf6c3149317c3788516748084cfb6eac7c`, SHA-256 `0709c84fe9e47e1d9218c6d0f93a82c89a62d6b234565e9b0ca2d4158759f266`). مرز Core/Adviser و اصل قرارداد API نسخه‌دار طبق A07 حفظ شد؛ هیچ فایلی در shahab-demo تغییر نکرد.

## ماتریس و تحویل

`integrated-acceptance-crosswalk-current.json` ۲۶ ردیف منجمد را با تاریخچه، محدودیت‌ها، مسیر/hash منبع، اثر PR15، شواهد بازاستفاده‌شده، نیاز به بازاجرا و مسئول اقدام ثبت می‌کند. شمار ۲۶ = ۸ معیار TK + ۸ معیار EV + ۶ گیت ST + ۴ گیت تجمیعی Package 1؛ گیت تجمیعی دوباره به‌عنوان معیار مستقل شمرده نشده است. رکورد اصلی تاریخی تغییر نکرده است. `GOLD_PENDING` جدا باقی می‌ماند. شواهد hash/path در `closure-evidence-index.json` و نتایج آزمون در `closure-validation-results.json` فهرست شده‌اند.

**بستهٔ بازبینی Shahab Artifact:** ZIP از همین head پس از کنترل محتوا ساخته و با mission `TASK-4.1-P4-FINAL-CLOSURE` تحویل می‌شود؛ receipt دانلود و کنترل هش/اندازه در PR15 و بیرون از ZIP ثبت می‌شود تا ZIP به خودش ارجاع ندهد.

## اقدام‌های باقی‌مانده نزد مالک

1. پذیرش معنایی رسمی گراف و manifest؛ تعیین تکلیف نگاشت S09.
2. تبدیل skill به plugin در صورت تصمیم مالک و اجرای ST-G4 واقعی در نشست تازهٔ مجاز با state قابل‌نوشتن و hash دقیق بالا.
3. تصمیم اینکه بسته با ST-G4 باز پذیرفته شود یا پس از تکمیل آن.
4. پذیرش نهایی و مجوز جداگانه برای merge، Tag یا انتشار محصول.

**PR:** https://github.com/Brotherlouiee/shahab-mcp/pull/15 — همان PR15، OPEN/draft.
