# گزارش اجرای REA-F02 — تثبیت تحلیل مرورگر

**وضعیت کلی: PARTIAL** — فراخوانی واقعی MCP در Codex اثبات شد و سناریوی Launch روی Chrome در سه اجرای پی‌درپی کامل شد. معیارهای CDP پایدار و سناریوی Connect هنوز اثبات نشده‌اند.

## دامنه و نتیجه

تمام اجراهای زندهٔ این مرحله فقط روی fixture مصنوعی `http://127.0.0.1:5187/` انجام شدند؛ هیچ وب‌سایت بانکی یا پروژه بانکی استفاده نشد. fixture شامل HTML و DOM، فایل مستقل `app.js`، دکمه، GET به `/api/state`، پاسخ JSON، تغییر DOM به `fixture:1` و خطای کنترل‌شدهٔ JavaScript است.

فراخوانی `capture_browser_scenario` از خود Codex MCP، نه اجرای دستی STDIO، سه بار پیاپی با نتیجه کامل PASS شد. هر اجرا Chromium را با پروفایل متعلق به REA راه‌اندازی و پس از پایان فرایند متعلق به خودش را پاک کرد. در هر سه اجرا مراحل بازکردن صفحه، کلیک و انتظار برای وضعیت DOM کامل شدند؛ سه تراکنش شبکه‌ای (document، script و fetch) ثبت شدند و همگی پاسخ 2xx از همان origin محلی داشتند. دسترس‌پذیری خروجی در اجرای اول شامل `fixture:1` بود.

## ماتریس قابلیت‌ها

| قابلیت | مسیر | وضعیت | شاهد/توضیح |
|---|---|---|---|
| `validate-browser-scenario` | CLI | PASS | فایل سناریو معتبر؛ `valid=true`, دو action، بدون secret. `.rea-f02/raw/validate-launch-cli.txt` |
| `capture-browser-scenario`، Launch | Codex MCP | PASS، سه اجرای متوالی | Evidence اصلی: `ev_a0ee42b85b36cb8321d3d9b7974f5c770ef9736bd9ea21ae0d973e644b9f2de0`; اجراهای بعدی: `ev_e6be8ab756e3d7c9f60bf7b100a366bbda9f8363e3fd51e13e839bea1622a417`, `ev_28b9f10af7f3884be22fd075b4f960265defcad8c1879b55dab813ffef7a8186`. Evidenceهای خلاصه: `ev_e6037569a2def732aa2139a076f01c4f1871b729871869e2c681b836718f5a85`, `ev_6eda17f53e4c34623f6f056b7bc618e6b941c9c1482676bd32c0fbcca82e887e`, `ev_47cce7dc970dbc3e12e4838d24a0e1ed80d4ab72a1c903e6038ead65d2a6fa93`. |
| `compare_web_captures` | Codex MCP؛ نام نصب‌شده برای مقایسه سناریو | PASS؛ مقایسه انجام شد و اختلاف گزارش شد | `ev_4195ee4416f1f7e76443755739f0199b10ffb1f1cc3ad0efd4db8a11295ddbe3`. سه مرحله هم‌تراز شدند؛ تفاوت‌ها در eventهای مراحل کلیک و انتظار ثبت شد. این نتیجه به‌درستی `changed` است و نباید معادل برابری کامل اجراها تلقی شود. |
| `list_browser_targets` | Codex MCP، endpoint `http://127.0.0.1:9331` | FAIL در اتصال | پاسخ واقعی `provider_unavailable`, `endpoint_unreachable`. در زمان آزمون CDP listener روی 9331/9332 موجود نبود. |
| `capture_browser_scenario`، Connect | CLI و Codex MCP | BLOCKED | target و endpoint زنده در دسترس نبودند؛ Connect بدون target اجرا نشد. |
| `inspect_web_page`, `analyze_web_bundle`, `observe_web_session`, `discover_webmcp_tools`, `capture_web_screenshot` | CLI و Codex MCP | NOT_TESTED برای این مرحله | به endpoint و target زنده نیاز دارند؛ در نبود CDP پایدار، فراخوانی آن‌ها شواهد معتبر تولید نمی‌کرد. آزمون موفق تحلیل ایستای JavaScript مرحله F01/F01B عمداً تکرار نشد. |
| `validate-browser-scenario` از MCP | Codex MCP | NOT_APPLICABLE | در قرارداد ابزارهای MCP نصب‌شده این عملیات عرضه نشده؛ از CLI استفاده شد. |

## خطاها و ریشه‌یابی محدود به شواهد

- اجرای CLI برای سناریوی Launch پیش‌تر با `provider_timeout` در مرحله launch و مهلت پیش‌فرض ۲۰٬۰۰۰ میلی‌ثانیه تمام شد. همان سناریو از Codex MCP در سه اجرا موفق شد. بنابراین این شاهد، شکست کلی REA را ثابت نمی‌کند؛ اختلاف مسیر اجرا میان CLI و MCP هنوز ریشه‌یابی نشده است.
- Chrome و Edge که مستقیماً با پروفایل‌های آزمایشی مستقل و CDP loopback اجرا شدند پایدار نماندند. لاگ‌ها خروج غیرعادی GPU با `exit_code=-1073741790` و سپس خطای fatal «GPU process isn't usable» را نشان می‌دهند. اجرای مجدد Edge با `--disable-gpu` نیز پایدار نشد. لاگ Chrome نیز GPU failure مشابه را ثبت کرده است.
- در مقابل، Launch متعلق به REA از داخل Codex با همان Chrome نصب‌شده، نسخه `158.0.8127.107`، سه بار موفق بود. بنابراین نقص خود REA یا ناسازگاری عمومی Chrome اثبات نشده است. تفاوت تنظیمات راه‌اندازی/محیط میان اجرای دستی و provider محتمل است، اما علت قطعی از شواهد فعلی مشخص نیست.
- در دو فراخوانی نامعتبر بین آزمون‌ها، ورودی action/capture با قرارداد schema سازگار نبود؛ سرور آن‌ها را پیش از راه‌اندازی مرورگر رد کرد. قرارداد واقعی از بسته نصب‌شده بررسی و ورودی اصلاح شد؛ دو اجرای پس از اصلاح موفق شدند. فراخوانی‌های ردشده به‌عنوان آزمون مرورگر شمرده نشده‌اند.

## نسخه‌ها و پیکربندی

- REA: `7.0.0` در `E:\SHAHAB-MCP\REA\node_modules\rea-agents`
- Node همراه REA: `v22.23.5`
- Chrome: `158.0.8127.107`, `C:\Program Files\Google\Chrome\Application\chrome.exe`
- Edge: `158.0.4370.45`, `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`
- وجود گزینه `noDefaults: true` در بسته نصب‌شده در `dist/browser/PlaywrightScenarioBrowser.js` بررسی شد.
- تنظیمات موفق F01/F01B برای Node و `TEMP/TMP` دست‌نخورده ماندند.
- تغییر دائمی سیستم، تضعیف sandbox یا گواهی، Administrator، نصب دوباره یا تغییر سورس REA انجام نشد.

## نتیجه نسبت به معیارهای پذیرش

| معیار | نتیجه |
|---|---|
| اجرای واقعی ابزار MCP در Codex | PASS؛ سه Evidence سناریو از فراخوانی MCP |
| اجرای واقعی کلیک و تغییر DOM | PASS؛ مقدار fixture به `fixture:1` تغییر کرد |
| ثبت GET و پاسخ API محلی | PASS؛ fetch محلی و 2xx در سه اجرای سناریو ثبت شد |
| سه capture متوالی و پاک‌سازی Launch | PASS؛ provider در هر اجرا process خود را خاتمه داد |
| مقایسه دو capture | PASS؛ مقایسه انجام شد و اختلاف eventها را گزارش کرد |
| CDP endpoint پایدار و فهرست target | FAIL/BLOCKED؛ endpoint آزمایشی زنده نبود |
| سناریوی Connect | BLOCKED؛ target زنده موجود نبود |
| تحلیل passive از صفحه از طریق CDP | NOT_TESTED؛ وابسته به CDP پایدار |
| مقایسهٔ کامل CLI و Codex MCP برای همه ابزارها | INCOMPLETE |

## فایل‌های آزمایش

Fixture و سرور مستقل در همین پوشه‌اند: `site/index.html`, `site/app.js`, `server.mjs`, `scenario-launch.json`. لاگ‌های اجرای مستقیم مرورگر، خروجی validate، و نمایهٔ شناسه‌های Evidence در `raw/` نگهداری شده‌اند. Evidence کامل MCP در مخزن شواهد REA با شناسه‌های ثبت‌شده در `raw/mcp-evidence-index.json` باقی مانده است؛ آن JSON نمایه است، نه export بایت‌به‌بایت Evidence. خروجی timeout اجرای CLI در transcript فرمان ثبت شد اما به فایل خام محلی redirect نشده بود. پوشه‌های `profile-*` خروجی‌های پروفایل آزمایشی هستند و پاک نشده‌اند. مانیفست هش در `REA_F02_MANIFEST.csv` قرار دارد.

**محدودیت اصلی باقی‌مانده:** برای بستن F02 باید CDP loopback پایدار از یکی از مرورگرهای نصب‌شده فراهم شود، سپس همان endpoint و target در CLI و ابزارهای MCP passive/Connect استفاده و نتیجه خام ثبت شود. ریشه‌یابی GPU فعلاً محدود به پیام‌های لاگ است؛ علت پایین‌دستی (درایور، محیط/سیاست میزبان، یا تنظیم launch) ثابت نشده است.

## زمان

زمان سپری‌شدهٔ مأموریت در checkpoint ثبت گزارش: حدود ۲۸ دقیقه و ۵۰ ثانیه از سقف ۳۰ دقیقه. این عدد زمان دیواری مأموریت است و شامل انتظار ابزارها می‌شود؛ زمان فعال خالص به‌صورت جداگانه اندازه‌گیری نشده است.
