# گزارش پذیرش closeout آنلاین MCP عمومی سامان

**مأموریت:** SHAHAB — SAMAN PUBLIC MCP: ONE-PASS CLOSEOUT  
**تاریخ اجرا:** ۲۹ نوامبر ۲۰۲۶  
**مرجع:** `E:\SHAHAB-MCP\saman-mcp`  
**دامنه:** فقط Public Read Only روی HTTPS عمومی بانک سامان؛ بدون ورود، فرم، Write، داده خصوصی، عملیات بانکی، Git یا بانک دوم. TLS با `httpx verify=True` فعال ماند.

## نتیجه

G1 و G2 در دامنه محدود این closeout پذیرفته شدند؛ G3 برابر `NOT_RUN` است. شاهد اصلی، گردش MCP/STDIO واقعی با SDK و پاسخ‌های HTTPS زنده است. این نتیجه اجرای مستقل مدل زبانی یا تعامل از رابط GUI کاربر نهایی را اثبات نمی‌کند. پاسخ‌های اولیه UAT در `USER_ACCEPTANCE_TEST.json/.md` بازنویسی نشدند.

## یافته‌ها و پذیرش

| مورد | علت ریشه‌ای و محل | اصلاح | آزمون پیش از/پس از اصلاح | وضعیت و محدودیت |
|---|---|---|---|---|
| F01 — شعب | `sb_branches` قبلاً فقط `.DGItem/.DGAlt` و `.FormField` را می‌خواند؛ جدول عمومی موجود در صفحه شهرستان پوشش داده نمی‌شد. کد فعلی: `src/saman_mcp/server.py:1355–1437` | fallback محدود به جدول ساختاریافته با تطبیق سرستون کد، شهر، نام شعبه و نشانی؛ فقط وقتی جدول دارای این ستون‌هاست. شهر از سلول مقصد می‌آید، نه حدس. جدول دیده‌شده با صفر سطر parseشده `partial` می‌شود؛ پس از استخراج موفق، فیلتر بی‌نتیجه `not_found` معتبر است. | live MCP اصلی: کدهای 9101، 9103 و 9104 با شهر/نشانی رسمی؛ raw body: `evidence/raw/70df4b85c249db8fd1b6e90dfc08f0edbe5e0d46d5c5afc0a334aa8486280297.body`. پس از اصلاح edge، `reports/saman_closeout_branch_edge.json` پاسخ زنده مثبت/منفی را جدا ثبت کرد. | **PASS**. شهر ناموجود با source زنده `not_found` شد. آخرین ریزاصلاح پس از regression کامل آمد؛ آزمون W04 و گردش زنده شعب روی همین نسخه اجرا شدند. |
| F02 — اسناد | پروفایل فقط home/loans را برای کشف سند می‌خواند و `sb_search` رجیستر `DOCUMENTS` را جست‌وجو نمی‌کرد. کد فعلی: `src/saman_mcp/data/bank_profile.json:26`، `src/saman_mcp/server.py:1070–1080` و `1094–1167` | route رسمی `/circular-letters` در profile؛ فهرست سرد بدون category؛ projection اسناد ثبت‌شده به `sb_search(content_type=document)`؛ هیچ crawler یا تغییر PDF parser انجام نشد. | پیشین: UAT Q18 هیچ document entry نداشت. پسین: cold state سه سند با ID واقعی؛ جست‌وجوی online با عبارت منطبق «کارت» سه نتیجه با شناسه‌های همان رجیستر؛ ID اول به `sb_read_document` داده شد و PDF چهارصفحه‌ای با native text خوانده شد. traceها در `saman_closeout_live_stdio.json` و `saman_closeout_followup.json`. | **PASS در دامنه منبع جاری.** جست‌وجوی نخستین گردش با واژه «بخشنامه» صفر نتیجه داد، چون در عنوان اسناد نبود؛ این assertion به‌عنوان موفقیت شمرده نشد. آزمون تکمیلی با واژه عنوان واقعی سه نتیجه داد. منبع، اسناد کارت بود، نه ادعای پوشش تمام بخشنامه‌های بانک. |
| F03 — سپرده | profile تنها `/deposit` را ثبت می‌کرد؛ جزئیات `official_index` کارت فرزند را منتشر نمی‌کرد. کد فعلی: `src/saman_mcp/data/bank_profile.json:12`، `src/saman_mcp/server.py:992–1020` | ثبت رسمی `/deposit/short-term` و `/deposit/long-term` در خانواده deposits؛ استخراج یک‌سطحی کارت‌ها با parser موجود؛ ثبت `service_id` و route فرزند برای اجرای مرحله بعد. | پیشین: Q03/Q04 دارای index با `sections=[]` و بدون فرزند بودند. پسین: online `sb_services(deposits)` هر دو index را برگرداند؛ جزئیات آن‌ها به‌ترتیب ۳ و ۴ کارت داشت؛ فرزند `investment-account` برای کوتاه‌مدت و بلندمدت با شناسه پاسخ قبلی خوانده شد. صفحات فرزند زنده 200 و status=`partial` با محتوای واقعی بودند. | **PASS برای کشف index→فرزند→محتوای صفحه.** نرخ، مدارک یا معنی مالی اضافه استنباط نشد؛ هرجا در صفحه عمومی ساختاریافته نبود باید `not_observed` باقی بماند. |
| A01 — Q09 | فیلدهای موجود باید در پاسخ حفظ شوند، بدون بازنویسی parser. | تغییری در parser ندادیم. | گردش آنلاین Q09 روی صفحه تسهیلات ماشین‌آلات: financing ratio برابر ۸۰٪؛ بازپرداخت ماهانه حداکثر ۳ سال؛ rate و maximum_amount برابر null. شاهد زنده در `saman_closeout_followup.json`. | **PASS با محدودیت منبع:** null به معنی «در این صفحه مشاهده نشد» است، نه اثبات نبود در کل بانک. |
| A02 — Q15 | عبارت مرکب «اینترنت بانک همراه بانک» دو نام رسمی را به هم چسبانده بود؛ matcher substring مورد انتظار را نداشت. | دستور MCP به نام‌های رسمی جداگانه و query مستقل تغییر کرد؛ matcher جدید معنایی ساخته نشد. | درخواست زنده جداگانه برای «موبایلت» و «نت‌بانک»؛ هر کدام ۲ رکورد برگشت. | **PASS برای queryهای مستقل نام رسمی.** مقصد ورود/اپلیکیشن باز نشد؛ صحت اجرایی سرویس ثالث آزموده نشد. |
| A03 — Q19 | فراخوانی دوم RSS به `feed_id` نیاز دارد؛ این وابستگی عملیاتی روشن نبود. | دستور MCP به discovery بدون ID و سپس read با ID برگشتی تکمیل شد؛ parser تغییر نکرد. | discovery زنده یک feed را برگرداند؛ call دوم با همان `feed_id`، XML معتبر و ۹ آیتم داد. | **PASS.** اجرای مستقل agent اثبات نشده؛ آزمون، گردش واقعی SDK MCP/STDIO است. |

## شاهد آنلاین و زمان

- `reports/saman_closeout_live_stdio.json`: ۱۵ ابزار ثبت‌شده، ۱۳ فراخوانی در گردش اصلی، ۶۰٫۳۷۵ ثانیه؛ سه شعبه، فهرست و خواندن PDF، indexهای سپرده و فرزندها، queryهای دیجیتال و RSS را ثبت می‌کند. بعضی جزئیات از cache همان process بودند؛ source kind هر پاسخ حفظ شده است.
- `reports/saman_closeout_followup.json`: گردش MCP/STDIO هدفمند، ۲۱٫۲۳۴ ثانیه؛ سه نتیجه جست‌وجوی سند با عبارت منطبق و Q09 زنده. اجرای مدل مستقل ادعا نشده است.
- TLS: تنظیم کلاینت `verify=True` باقی ماند؛ پاسخ‌های منبع جاری HTTP 200 ثبت شدند؛ هیچ login/Write انجام نشد.
- رگرسیون کامل پیش از آخرین ریزاصلاح edge case F01: `reports/saman_closeout_regression_output.txt`، **۵۵ آزمون موفق در ۲۱۲٫۴۵۷ ثانیه**؛ wall فرایند ۲۱۷٫۱۴۴ ثانیه. سه suite متاثر پس از اصلاحات F01–F03 هم ۳/۳ موفق شدند؛ پس از ریزاصلاح edge، W04 و گردش زنده شعب هر دو موفق شدند. suite کامل دوم به‌علت سقف ۴۵ دقیقه‌ای تکرار نشد. assertionهای قدیمیِ تعداد ثابت و انتظار خالی بودن اسناد به assertion محتوایی تبدیل شدند.
- زمان نویسندگی فعال جدا از انتظار شبکه و تست instrument نشده است؛ ادعای سرعت/صرفه‌جویی یا benchmark مقایسه‌ای نداریم.

## G1–G3 و اقلام باقی‌مانده

- **G1: PASS (فقط دامنه پذیرش closeout):** F01–F03 با پاسخ آنلاین رفع یا به محدوده داده واقعی محدود شدند؛ A01–A03 با روش استفاده عملی پوشش داده شدند.
- **G2: PASS:** closeout مستقل، trace، raw، runnerها، regression، prompt و Playbook به reports منتقل/تطبیق شدند؛ manifest تازه تولید شد؛ وابستگی به G3 ندارد.
- **G3: NOT_RUN:** بانک دوم طبق دستور اجرا نشد.
- محدودیت محصول: نتیجه، جامعیت کل سایت، صحت همه ۱۵ ابزار برای هر query، انتشار عمومی MCP، اجرای LLM مستقل، تجربه GUI مشتری، احراز هویت بانکی، قابلیت‌های خصوصی، readiness production یا مجوز عملیات بانکی را اثبات نمی‌کند. مقصد کارت/سند عمومی نیز فقط نمونه‌های کشف‌شده را پوشش می‌دهد.
- هیچ کار در Git انجام نشد. اسناد مرجع در `references` و فایل‌های اولیه UAT تغییر نکردند.

## بازتولید

از ریشه پروژه با venv و شبکه مجاز:

```powershell
$env:SAMAN_MCP_CAPTURE='1'
python tests/run_saman_closeout_live_stdio.py
python tests/run_saman_closeout_followup.py
python -m unittest discover -s tests -v
```

گزارش ساختاریافته machine-readable: `reports/SAMAN_CLOSEOUT_ACCEPTANCE.json`؛ فهرست hash تازه: `PROJECT_FILE_MANIFEST.csv`.
