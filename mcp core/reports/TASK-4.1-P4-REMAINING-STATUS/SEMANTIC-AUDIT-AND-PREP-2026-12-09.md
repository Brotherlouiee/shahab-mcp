# ممیزی معنایی محدود و پیش‌پرواز ST-G4/Wheel — 2026-12-09

## مبنا

- PR15 در آغاز این بخش: `69ed5c1b6cc9c9da8b5a94293154985a85473fa9`؛ باز و draft.
- اصلاح گزارش/ماتریس پیش از ممیزی معنایی در `c29e1895fae80bbbeaf32562d4f1d6d84150c41f` ثبت شد.
- منبع Graphify: `mcp core/docs/Graphify_MCP_Documents_Graph.json`؛ SHA-256 `6bd87a1c710302250070eb5b78be0b3bfbab52c08129d6109f556e85af7da6ee`. گراف tracked و manifest آن تغییر داده نشدند.
- ممیزی retrieval روی خروجی موقت ۲۰ گره/۱۸ یال Graphify انجام شد، با `/workspace/.tools/graphify/bin/graphify query ... --depth 2 --budget 500`. خروجی موقت مرجع پایدار نیست.

## نتایج هفت پرس‌وجوی محدود

| موضوع | نتیجهٔ Graphify | مقابله با سند مرجع |
|---|---|---|
| POST خواندنی در برابر نوشتنی | نتیجه داد: گره SD-D02 و provenance | `SHAHAB_MCP_ENGINEERING_LESSONS.md` §1، lines 44–46؛ مجوز مقصد/endpoint/روش/عملیات/ورودی دقیق و منع Write درست است. |
| سهمیه و بودجهٔ تجمعی | پرس‌وجوی انگلیسی match نداشت؛ query فارسی گره «بودجه تجمعی با مرجعیت میزبان» را یافت، اما traversal تا ۱۴ گره گسترده شد | Engineering Lessons §3، lines 110–112 و Playbook خط 7. پوشش موضوعی هست، precision برای این query پایین است. |
| بافت محلی پیوند و provenance | query انگلیسی provenance کلی آورد؛ query فارسی گره «بافت محلی پیوند» را در §2، lines 70–76 یافت، همراه با ۱۴ گرهٔ دیگر | منبع بافت محلی را دارد؛ retrieval فارسی مرتبط است ولی نتیجه پرنویز است. |
| خطا و دانش پیش از retry | پرس‌وجوی انگلیسی match نداشت؛ query فارسی گره «بازیابی دانش پیش از توسعه» در Playbook §4، lines 70–98 را یافت، اما traversal تا ۱۶ گره گسترده شد | قاعده درست بازیابی شد؛ precision پایین است و رابطهٔ دقیق «پیش از retry» از این پاسخ به‌تنهایی تأیید نمی‌شود. |
| انتخاب/نصب Wheel | نتیجه داد: انتخاب Wheel، metadata/RECORD و Freeze | Playbook §2، lines 21–44 و Engineering Lessons §8، lines 243–250؛ مسیر کلی درست است. |
| Freeze و رد PASS صوری | پرس‌وجوی انگلیسی match نداشت؛ query فارسی گره «حفظ Freeze و رد قبولی صوری» را یافت، اما traversal تا ۱۶ گره گسترده شد | Engineering Lessons §8، lines 239–242 صریح است؛ پاسخ مرتبط اما پرنویز بود. |
| استخراج فنی در برابر پذیرش معنایی/Gold | query انگلیسی گره‌های مرتبط یافت ولی در بودجهٔ ۵۰۰ توکن بریده شد؛ query فارسی مرتبط در depth 1 نیز ۱۳ گره برگرداند و از بودجهٔ ۱۰۰۰ توکن گذشت | Engineering Lessons §8، lines 201–230 و Playbook §7–8؛ تمایز موضوعی بازیابی شد، اما پاسخ بیش‌ازحد گسترده و ناقص است. |

برای سه پرس‌وجوی انگلیسی که match نداشتند، پس از مقابله با منبع و مشاهدهٔ فارسی‌بودن node labelها، یک query فارسی محدود انجام شد. گره‌های مرتبط پیدا شدند؛ بنابراین miss اولیه به‌تنهایی نبود مفهوم را ثابت نمی‌کرد. در مقابل، queryهای فارسی traversal پرنویز داشتند و سناریوی Gold از سقف خروجی گذشت. علت قطعی برای precision پایین تعیین نشده؛ نقص سند یا اسکیل نتیجه‌گیری نمی‌شود. گراف tracked همچنان stale نسبت به ورودی Playbook است. hash manifest فعلی هنوز ورودی قدیمی Playbook `9c1ef869...` را ثبت می‌کند؛ متن مصوب جاری `ed214c8e...` است.

### مقایسهٔ baseline

شمارش قبلیِ صفر شناسهٔ یکسان حفظ شد، اما در اصلاح قبلی تصریح شد که این فقط سنجهٔ هویت است و ممیزی معنایی نیست. ممیزی محدود بالا در queryهای فارسی گره‌های POST، بودجه، provenance، بازیابی دانش، Wheel، Freeze و Gold را پیدا کرد. precision پایین و truncate شدن بعضی پاسخ‌ها مانع پذیرش بازیابی است. به‌علت تفاوت hash ورودی baseline و نبود trace معنایی برای هر گرهٔ قدیمی، این کار حفظ/حذف کامل دانش ۸۷ گره baseline را ثابت نمی‌کند. نتیجهٔ baseline: `PARTIAL / NOT FULLY EVALUATED`؛ جایگزینی گراف ممنوع/انجام‌نشده.

## ST-G4 — پیش‌پرواز: BLOCKED

معیار فقط فراخوانی واقعی اسکیل نهایی در نشست تازهٔ Codex با state قابل‌نوشتن است. گزارش تاریخی مانع `BLOCKED_CODEX_RUNTIME_STATE_DB_READONLY` است. این اجرای shell/worktree راهی برای آغاز/مشاهدهٔ نشست واجدشرایط تازه ندارد؛ بنابراین invocation انجام نشد و lint/validator فایل به‌جای آن استفاده نشد. این مشاهده خرابی اسکیل را ثابت نمی‌کند. اقدام لازم: اجرای اسکیل نهایی توسط میزبان در نشست تازه و writable و ثبت query، منبع/بخش بازیابی‌شده و تصمیم واقعی.

## آماده‌سازی آزمون Wheel — بدون build/install/test

- نسخهٔ سورس در `mcp core/pyproject.toml`: `0.2.5.dev13`. نامزد پایدار `0.2.5` در checkout نیست.
- Wheel dev13: `mcp core/dist/shahab_mcp_core-0.2.5.dev13-py3-none-any.whl`، 56,263 بایت، SHA-256 `c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9`.
- Wheel بازگشت `0.2.4`: `mcp core/dist/shahab_mcp_core-0.2.4-py3-none-any.whl`، 31,304 بایت، SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`.
- مصرف‌کنندگان فعال dev13 شامل `mcp core/scripts/new_bank.py`, `mcp core/template/acceptance_20q_plan.json`, `mcp core/acceptance/package2_runner.py`, سه workflow پذیرش و تست‌های `test_generator.py`, `test_package3_template_reuse.py`, `test_task041_selected_destination_stdio.py`. Freezeهای PACKAGE2 و ارجاع‌های تاریخی/rollback به 0.2.4 باید مستقل حفظ شوند؛ bulk replace انجام نشود.
- فرمان‌های آمادهٔ Linux پس از تثبیت source `0.2.5` و manifest: `python -B -m unittest discover -s 'mcp core/tests' -v`; پذیرش: `python -B -m unittest discover -s 'mcp core/acceptance' -p 'test_*.py' -v`; package2: `python -B 'mcp core/acceptance/package2_runner.py' --output <tempdir>`. این اجرا نشده‌اند.
- محیط حاضر Linux x86_64/Python 3.12.14 است؛ `pwsh` و `powershell` پیدا نشدند. Windows، PowerShell 5.1 و 7 در این محیط `NOT_EVALUATED` هستند.
- هیچ نسخه‌ای عوض، Wheel ساخته/نصب، تستی اجرا، یا Wheel 0.2.4 downgrade نشد. شروع پذیرش Wheel منتظر گراف پذیرفته‌شده و freeze منبع `0.2.5` است.

## وضعیت پس از این اجرا

- `P4-G3`: `PARTIAL`؛ ممیزی محدود نشان داد retrieval برای بعضی موضوع‌ها کار می‌کند و برای برخی موضوع‌های الزامی گره بازیابی نمی‌کند؛ semantic coverage و baseline کامل ارزیابی نشد.
- `P4-G4 / ST-G4`: `BLOCKED`; نشست واقعی واجدشرایط در دسترس نبود.
- `P4-G6`: `BLOCKED` برای پذیرش Wheel؛ پیش‌پرواز مصرف‌کننده/فرمان آماده شد، ولی source freeze و گراف پذیرفته‌شده هنوز نیست.
- کل بسته `PARTIAL` است و PR باید draft بماند. Merge، Tag و انتشار به تأیید مالک نیاز دارند.
