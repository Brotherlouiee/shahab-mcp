# اجرای تکمیلی PR15 — 2026-12-09

## مبنا و دامنه

- مخزن: `Brotherlouiee/shahab-mcp`
- PR: #15، باز و پیش‌نویس؛ شاخهٔ `evidence/task4-1-r4-status-scope-20261208`
- head زنده هنگام شروع: `b5a8ee27b0c84551d27d6d0d7d63055f94d5269f`
- `main` / ادغام PR14: `30161663d420aeb547db62fe3c92002369ef3caf`
- کار در worktree جدا از head PR انجام شد تا checkout محلی پیشین و تغییراتش دست‌نخورده بماند.

## P4-G1 — مبنا و وضعیت بستهٔ سوم: PARTIAL

PR14 در `main` ادغام شده و PR15 روی `main` باز است. ماتریس معیارهای ثابت ۲۶ ردیفی در crosswalk موجود است. وضعیت `ST-G4` همچنان باز است: این اجرا در نشست واجدشرایط تازه با state قابل‌نوشتن و فعال‌سازی واقعی اسکیل انجام نشد. `GOLD_PENDING` نیز حفظ می‌شود.

## P4-G2 — اسناد مصوب و crosswalk: PASS

چهار فایل مصوب در head واقعی PR15 با manifest تطبیق داده شدند:

| فایل | SHA-256 | نتیجه |
|---|---|---|
| `mcp core/docs/SHAHAB_MCP_ENGINEERING_LESSONS.md` | `50be67fa94713df28c3d56b671434dd1a73b7b5f80d70110101d3bbb41d9a089` | منطبق |
| `mcp core/docs/BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md` | `ed214c8e49ebc70182f27ca4ff8c0b1afafdbafc3d502c0b2b103fccf376aa86` | منطبق |
| `mcp core/docs/CONTROLLED_SOURCE_DISCOVERY_POLICY.md` | `38b68ce552e31beba4a1117ecef1a05e83be5e735432ec133b6c14f8ddb0041d` | منطبق |
| `.agents/skills/bank-mcp-builder/SKILL.md` | `15063668e0dbfeefef62f952f7bac24c18064ccd5a60cf3770eb715b4285b30d` | منطبق |

`acceptance-evidence-crosswalk.json` parses and contains 26 rows, matching `criteria_count: 26`; its manifest SHA-256 is `983bb73347d8c67261f37308dc7ef9dc2c244b608b499b3e6d857280b8659587`. Historical statuses are declared unchanged. No approved source file or historical matrix was edited.

## P4-G3 — Graphify: PARTIAL

Graphify `0.9.125` was read from `/workspace/.tools/graphify/bin/graphify`. Its installed Codex guide and extraction specification were read. Both approved parent documents were read completely (273 and 231 lines); the host-agent semantic extraction returned 20 nodes and 18 edges. The actual Graphify CLI was used for directed multigraph diagnostics and a retrieval query.

- Input SHA-256: engineering lessons `50be67fa94713df28c3d56b671434dd1a73b7b5f80d70110101d3bbb41d9a089`; Playbook `ed214c8e49ebc70182f27ca4ff8c0b1afafdbafc3d502c0b2b103fccf376aa86`.
- Build method: Graphify `build_from_json` / `cluster` / `to_json`, directed graph; diagnostic command `/workspace/.tools/graphify/bin/graphify diagnose multigraph --graph /tmp/pr15-graphify-run/graphify-out/.graphify_extract.json --json --directed`.
- Temporary graph: 20 nodes, 18 directed edges, 6 communities; SHA-256 `58c929f027ca8eeffdd6515baf285452b78c712cb98b5d9fa570ec71686a8109`.
- Diagnostic: 0 missing endpoints, 0 dangling endpoints, 0 self-loops, 0 duplicate directed edges. A read-only POST retrieval query traversed 14 nodes and returned SD-D02 and related knowledge with source sections.
- Comparison against the tracked graph: temporary extraction has no exact node-ID matches against the 87-node baseline. This identity-only count is not a semantic comparison and cannot establish either preservation or loss of concepts; baseline preservation remains unverified pending the limited semantic audit. The temporary graph is not promoted, and the tracked graph/manifest remain untouched.

The extraction is a concrete Graphify run and retrieval check, but its limited coverage and unverified baseline preservation leave G3 open. It does not claim semantic completeness or acceptance of the graph.

## وضعیت باقی‌مانده

| گیت | وضعیت | شاهد/مانع |
|---|---|---|
| P4-G1 | PARTIAL | PR14 merged and PR15 open; ST-G4 lacks fresh writable-session invocation |
| P4-G2 | PASS | Four hashes and 26-row crosswalk match the owner-approved manifest |
| P4-G3 | PARTIAL | Graphify ran and retrieval worked, but baseline node preservation failed; output retained only in `/tmp` |
| P4-G4 | BLOCKED | No accepted current graph and no behavioral activation evidence for ST-G4 |
| P4-G5 | PARTIAL | Frozen historical evidence preserved; required fresh Linux/Windows and PowerShell 5.1/7 acceptance not executed |
| P4-G6 | BLOCKED | Stable `0.2.5` source freeze, repeatable builds, manifest, and installed-wheel acceptance not performed |
| P4-G7 | NOT_EVALUATED | Owner decision required for merge, Tag, and publication |

No tests or bank requests were run. No stable Wheel, PR merge, Tag, Release, or public artifact was created. Overall status is `PARTIAL`; the package is not complete.

## چه کنیم؟

G3 needs a richer extraction that preserves and traces the baseline knowledge before it can replace the tracked graph. G4–G6 remain open for the listed acceptance evidence. `ST-G4` needs a fresh writable Codex session. Keep PR15 draft until technical gates are accepted; merge, Tag, and publication remain with the owner.

## الحاقیهٔ ادامهٔ ۹ دسامبر — Wheel پایدار و مصرف‌کننده‌ها

این الحاقیه وضعیت بخش آماده‌سازی Wheel در متن بالا را به‌روز می‌کند؛ متن قبلی snapshot پیش‌پرواز است. نسخهٔ `0.2.5` از سورس تثبیت‌شده در commit `c930c8d300b480203c3aa798ba95912b59d69bae` ساخته شد. دو ساخت مستقل با `SOURCE_DATE_EPOCH=0` بایت‌به‌بایت برابرند: `shahab_mcp_core-0.2.5-py3-none-any.whl`، 56,180 بایت، SHA-256 `4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391`. جزئیات محیط و فرمان‌ها در `wheel-0.2.5-manifest.json` ثبت شده است.

`verify_wheel.py` بررسی metadata، ۱۶ فایل source، RECORD و import نصب‌شده را PASS کرد. نصب در venv تازه از lock و Wheel دقیق انجام شد؛ `pip check` و hash مبدأ نصب PASS شدند. آزمون پایدار مستقل، هر ۱۵ ابزار را روی MCP STDIO واقعی فهرست و به هرکدام ورودی schema-invalid داد: هر ۱۵ مورد رد شدند و ناظر مستقل HTTP هیچ dispatch ثبت نکرد. آزمون‌های تولیدکننده (۶)، STDIO مقصد (۱) و ساخت/اجرای دو پروژهٔ مستقل از قالب با ۱۵ ابزار هرکدام PASS شدند.

مهاجرت مصرف‌کننده‌ها و تفکیک freeze تاریخی در `wheel-consumer-inventory.json` فهرست شده است. مصرف‌کننده‌های فعال به candidate پایدار وصل‌اند؛ runner و تست frozen Package 2 و Freezeهای اصلی dev13 دست‌نخورده‌اند، و Wheel بازگشت `0.2.4` نیز hash قبلی خود را حفظ کرده است. Workflowهای ویندوز/PowerShell اکنون به Wheel پایدار اشاره می‌کنند؛ اجرای آن‌ها در محیط Linux حاضر انجام‌پذیر نیست و باید از CI مشاهده شود.

مجموعهٔ کامل core: `unittest discover -s 'mcp core/tests'` تعداد ۱۱۷ تست را اجرا کرد؛ ۱۱۴ PASS و ۳ شکست در `test_skill_discovery.py`. علت مشترک این است که validator و انتظارهای آزمون هنوز `بازنگری ۱۱`/هش همان revision را الزام می‌کنند، درحالی‌که فایل canonical موجود روی همین شاخه «پیش‌نویس بازنگری ۱۳» است. مقایسه با owner-approved manifest نشان داد canonical فایل از قبل revision ۱۳ با هش `15063668e0dbfeefef62f952f7bac24c18064ccd5a60cf3770eb715b4285b30d` بوده، اما validator و ردیف manifest هسته revision/hash قبلی را pin کرده بودند. validator، انتظارهای پیش‌پرواز، README و ردیف manifest هسته به canonical موجود همسو شدند؛ خود فایل canonical تغییر نکرد. اجرای نهایی مجموعهٔ core: ۱۱۷/۱۱۷ PASS.

آزمون آفلاین acceptance با ۱۴۵ مورد اجراشده، ۱۴۳ PASS و دو تست شرطی (dev13 و stable wheel) SKIP شد؛ آزمون stable wheel جداگانه با env فعال PASS شده است. این آزمون fixture-only بود؛ ادعای پذیرش زندهٔ بانک یا نتیجهٔ GOLD ایجاد نمی‌کند. هیچ درخواست بانک زنده‌ای ارسال نشد.

پس از این اجرا، `P4-G6` از BLOCKED به `PARTIAL` تغییر می‌کند: candidate، repeatability، نصب، runtime و مهاجرت Linux شواهد PASS دارند؛ مشاهدهٔ Windows/PowerShell و پذیرش کامل وابسته به گیت‌های بالادستی همچنان بازند. `P4-G3`, `ST-G4` و `GOLD_PENDING` نیز باز می‌مانند. کل PR پیش‌نویس باقی می‌ماند؛ merge، Tag و انتشار انجام نشده‌اند.


## الحاقیهٔ CI و تکمیل گیت Wheel — ۹ دسامبر

روی head `d31cb00280562b5cd1b5b4cbc678d809b42ec3f0`، همهٔ workflowهای PR سبز شدند: هستهٔ Linux/Windows (`48361303747`)، قالب و آزمون‌های PowerShell 5.1/7 (`48361303725`) و harness پذیرش Linux/Windows (`48361303733`). Wheel پایدار 0.2.5 روی هر دو سیستم نصب و از STDIO واقعی آزموده شد؛ تست offline harness و Package 2 frozen نیز روی هر دو سیستم PASS شدند. Package 2 از snapshot ثابت `b3f8748ec6092dcc8e8bbf3ac64055263e1d1e6b` اجرا شد تا runner/Freeze تاریخی و Wheel dev13 خود را بدون تغییر حفظ کند؛ نتیجهٔ هر پلتفرم ۱۴۴/۱۴۴ تست acceptance و ۲۸/۲۸ تست Core است. هیچ درخواست بانک/مرجع ارسال نشد. اجرای نخست روی checkout 0.2.5 پیش از تست‌ها به‌علت الزام تاریخی `candidate_project_version_mismatch` متوقف شد؛ پس از ردیابی نسخهٔ runner و Freeze، مسیر CI به snapshot تاریخی مجزا منتقل شد و اجرای دوم سبز شد؛ Freeze، runner و Wheel تاریخی تغییر نکردند.

بنابراین `P4-G6=PASS`. سه شکست اولیهٔ skill-discovery نیز با همسوسازی validator و manifest پروژه با hash/revision سیزدهٔ canonical مصوب رفع شدند؛ خود فایل canonical تغییری نکرد. کل Core در Linux و Windows اکنون PASS است.

## تمرکز ادامهٔ مأموریت: گراف دانش — هنوز باز

الزام مالک: پیش از هر نتیجه‌گیری، حفظ تمام دانش معتبر baseline یعنی ۸۷ گره، ۸۲ رابطهٔ جهت‌دار و یک رابطهٔ چندگرهی باید ثابت شود؛ همهٔ دانش جدید از هر دو سند مادر مصوب استخراج و با دانش پیشین و خود منابع مقابله شود؛ retrieval quality آزموده و سپس گراف نهایی و manifest معتبر تولید شوند. هیچ سند مادر مصوب تغییر نکرده است. گراف tracked، baseline و manifest فعلی دست‌نخورده‌اند؛ Graphify موقت/اکتشافی ترویج نشده است. تطبیق صفر ID گره معیار حفظ معنایی نیست. گزارش ممیزی محدود فقط شاهد تشخیصی است و انجام شروط نهایی را ادعا نمی‌کند.

`P4-G3=PARTIAL`, `P4-G4=BLOCKED`; گراف تا تکمیل استخراج، تطبیق مفهومی/رابطه‌ای، retrieval و manifest نهایی پذیرفته نمی‌شود. `ST-G4` نیز مستقل و باز است. پس از بسته‌شدن آزمون‌های Wheel، تمرکز ادامه روی همین شروط گراف است. PR15 پیش‌نویس می‌ماند؛ ادغام، Tag و انتشار انجام نشده‌اند.

## الحاقیهٔ تکمیل گراف و آزمون retrieval — ۹ دسامبر

دو سند مادر مصوب، هر دو با ۱۰۰٪ پوشش خطی، استخراج و در گراف candidate ادغام شدند؛ اصل فقط ادغام هم‌معنای دقیق رعایت شد. baseline شامل ۸۷ شناسه، ۸۲ رابطهٔ جهت‌دار و یک hyperedge کامل حفظ شده است. گراف candidate و manifest آن در همین شاخه ثبت شده‌اند؛ این تحویل پذیرش نهایی نیست و برای ممیزی مستقل مالک آماده است. ماتریس حفظ دانش، crosswalk، تطبیق منبع و گزارش تفصیلی در `GRAPH-SEMANTIC-AUDIT-AND-RETRIEVAL-2026-12-09.md` آمده‌اند.

آزمون ثابت ۲۸ پرس‌وجوی قبلی با Graphify CLI 0.9.125، بودجهٔ ۱۸۰۰ و depth=1 روی baseline و candidate تکرار شد: هر دو ۲۸/۲۸ منبع مورد انتظار را داشتند؛ موارد بیش‌ازبودجه از ۱۳ به ۱۶ و میانگین گره‌ها از ۱۹٫۶۴ به ۲۷٫۷۵ افزایش یافت. ۸ سناریوی focused جدید با seed/context در همان بودجه ۸/۸ پاس شدند. stress query پیش‌فرض ۲۲ گره (۲ مورد از ۲۲ هدف) و عبور از بودجه داشت؛ همان هدف با seed/context چهار گره و ۴/۴ هدف داشت. علت مشاهده‌شده، چند seed حاصل از query عمومی و پیمایش BFS روی اجتماع همسایگی آن‌هاست؛ renderer پاسخ کامل را در حالت عبور از بودجه نگه می‌دارد. افزایش بودجه درمان نیست.

بنابراین `P4-G3=PARTIAL/OPEN`: دقت retrieval برای query پیش‌فرض هنوز کافی نیست و بررسی/ممیزی مستقل مالک انجام‌نشده است. تا آن زمان مأموریت گراف کامل نیست. PR15 draft باقی می‌ماند؛ ادغام، Tag و انتشار انجام نشده‌اند.

## تحویل دانلودی Shahab Artifact

بستهٔ گراف و شواهد ممیزی در مخزن Artifact ثبت و با فرمان `shahab-artifact verify` تأیید شد. [دانلود مستقیم بسته](https://github.com/Brotherlouiee/shahab-artifact-exchange/releases/download/shahab-artifact/TASK-4.1-P4-GRAPH-AUDIT-2026-12-09/74067722-2692-55c9-bf30-331fbdfb06da/TASK-4.1-P4-GRAPH-AUDIT-2026-12-09.zip)؛ ۱۳۷٬۹۵۲ بایت؛ SHA-256 `2e8d1a7a5d5e549e97cce342a860e1df9fa71292918aa9d85ed3abb08b099ab8`. Asset در hold است و تا تأیید دریافت مالک acknowledge نشده است. رسید و زمان انقضا در `artifact-delivery-receipt.json` ثبت شده‌اند.
