<div dir="rtl">

# رسید نهایی اجرای P12

**وضعیت مأموریت:** `PARTIAL` — شواهد اجرایی آمادهٔ بازبینی مستقل؛ پذیرش یا بستن requirement ادعا نمی‌شود.  
**شاخه:** `mission/p12-session-cookie-form-browser`  
**پایه:** `b1fdf97ecab36aa0a106ba61d1b510ed1a27cf77`، همان HEAD بررسی‌شدهٔ PR22 پس از ادغام PR30.  
**رأس آزمون‌ها:** `94cb2e526756453b8b0060ed2b0ac53842323084`.  
**اجرا:** [CI شمارهٔ ۶](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50646150903)، رویداد push روی همین رأس.

## کارهای انجام‌شده

- Wheel کاندید از همین شاخه ساخته و نصب شد؛ import هر دو lane از `site-packages` احراز شد. وابستگی‌های lockشدهٔ موجود به‌کار رفتند.
- **Linux:** job `156277119940` — ۶۳ آزمون، PASS؛ لاگ خام [Linux](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50646150903/job/156277119940).
- **Windows:** job `156277119619` — ۶۳ آزمون، PASS؛ لاگ خام [Windows](https://github.com/Brotherlouiee/shahab-mcp/actions/runs/50646150903/job/156277119619).
- مجموعه شامل cookie policy/HAR/legacy، cookie scope، فرم و binding، نام و grammar و Path، loopback TLS با تطبیق دقیق بایت header، XML declaration/BOM و رد DTD/XInclude و oracle تازهٔ replay برای `observed-v1` بود.
- آزمون جدید `test_p12_observed_session_oracle.ObservedV1.test_receive_state_and_exact_next_request_cookies` از فایل owner-provided همان مرحله، receiveها و sendهای مورد انتظار را خواند؛ cookie jar باقی‌مانده و header دقیق nonce/lookup را مقایسه کرد؛ slotهای ignore و یک مقدار هم‌میزبانِ خارج از allowlist را از خروجی حذف‌شده احراز کرد. این fixture/loopback evidence است، نه ترافیک بانکی.
- **تغییر محصول:** هیچ فایل runtime یا وابستگی تغییر نکرد؛ اصلاح لازم در کد نسبت به رفتارهای مجاز این اجرا از شواهد آزمون حاصل نشد. افزوده‌ها فقط workflow هدفمند، آزمون oracle و اسناد P12 هستند.

## Crosswalk محدود P12

| شناسه | مسیر / آزمون قابل بازتولید | نتیجهٔ این اجرا و مرز ادعا |
|---|---|---|
| R01 | `read_cookies.py`; آزمون‌های `equal_known_attributes`، `conflicts_and_malformed_are_denied` و oracle observed-v1 | `BLOCKED` فقط برای پذیرش تکرار عین `HttpOnly`: frozen A10 با رفتار فعلی تعارض دارد و Q07/A10 هنوز pin اصلاح‌شده ندارد. هیچ نتیجه‌ای برای کل R01 یا E03.1/E03.2/U06 ثبت نمی‌شود. |
| R02 | grammar wire و peer TLS دقیق | `GAP`: مسیر موجود نام wire را از slot جدا می‌کند؛ ماتریس کامل نام/اندازه و اتصال Host احراز نشده. |
| R03 | quote/empty، lifecycle حذف و آزمون عدم echo مقدار خام | `GAP`: این زیرحالت‌ها شاهد دارند؛ چرخهٔ عمر کامل، redaction و مرزهای بودجه هنوز پوشش جامع ندارند. |
| R04 | Pathهای missing/exact و تطبیق header jar | `GAP`: موارد آزموده‌شده pass؛ canonicalization و ترکیب کامل cross-feature باز است. |
| R05 | آزمون binding/token فرم و طول دقیق body | `GAP`: byte/character semantics و همهٔ schema/placementهای موردنیاز باز است. |
| R06 | آزمون XML encoding declaration، BOM، DTD و XInclude در چند encoding | `GAP`: این شاخه‌ها pass؛ تمام مسیرهای decode محصول و differential آن‌ها ثابت نشده‌اند. |
| R07 | کنترل‌های HTML استاندارد، disabled/associated/submitter و normalization آزموده‌شده | `GAP`: آزمون‌های موجود static/fixture هستند؛ differential مرجع مرورگر پوشش ندارد. |
| R08 | `test_explicit_relationship_budget_boundaries` و `test_host_accepts_larger_approved_relationship_table` | `PASS_WITHIN_SCOPE` برای گسترش و آماده‌سازی فرم تحت کنترل موجود؛ هیچ سقف یا سیاست P08 جدیدی ساخته نشد. سقف‌های سراسری و کار تجمعی خارج از این ادعا می‌مانند. |
| R09 | legacy policy و attributeهای شناخته‌شده/ناشناخته در parser | `GAP`: رفتارهای آزموده‌شده pass؛ ماتریس کامل extension/partition/legacy باز است. |
| R10 | آزمون دقیق `observed-v1` و header خروجی مرحله‌ای | `PASS_WITHIN_SCOPE` برای receive/state/send ثبت‌شده و عدم ورود slotهای ignore/خارج از allowlist به خروجی. ضرورت مستقل هر cookie نگه‌داشته‌شده هنوز اثبات نشده؛ کل R10 بسته نیست. |
| R11 | HAR raw/ordered params، present-empty و عدم افشای raw malformed | `GAP`: partial-only، missing و empty در همهٔ نمایش‌ها با oracle مستقل کامل نشده. |
| R12 | خروجی‌های خطای/diagnostic وابسته به Host | `GAP`: suite موجودی که این حالات را اجرا می‌کند به manifest ثابت `wheel-0.2.7.dev13` نیاز دارد و آن فایل در پایه نیست؛ در این lane اجرا نشد. challenge/errorهای واقعی و decoded pathها شاهد ندارند. |

## معیار و تصمیم باز

- رجیستر پایه `SECOND_PASS_R17_REGISTER.json` با blob `4683f660bf43a242ba237d542e2d765b878a9926` وضعیت خود را `SECOND_PASS_REGISTER_NOT_ACCEPTANCE` ثبت می‌کند. R01–R12 در آن `OPEN_PENDING_DETAILED_REVIEW` هستند؛ آزمون محدود، status خانواده را به‌تنهایی نمی‌بندد.
- در پایه، برای A10 هیچ اصلاح canonical و مستقلاً pin‌شده‌ای پیدا نشد. متن Q07 در PR21 draft است و به‌عنوان معیار مصوب استفاده نشده. P03 فقط روش/جایگزینی identity آزمون را تصویب کرده و تعارض رفتار را حل نمی‌کند.
- دلتا کمینهٔ R01 در [P12_Q07_A10_DELTA_v1.0.md](P12_Q07_A10_DELTA_v1.0.md) دو گزینه را ثبت می‌کند: پذیرش تکرار یکسان bare flags یا رد هر تکرار. تا بازبینی مستقل و تثبیت Q02، همین رفتار `BLOCKED` است.
- E03.3 در رجیستر با هش تاریخی `7a9405bec62c3a4f94e0549e5907bb7f1ef0bd2caeecc3418282acfe96dfff95` هنوز `P06_EVIDENCE_INSUFFICIENT` است. پرونده می‌گوید CookieJar هم‌میزبان، دو browser top-level context را ثابت نمی‌کند. آزمون فعلی عمداً ادعای browser semantics ندارد. تصمیم محدود لازم برای بستن این مانع: **آیا مرجع مستقل مرورگر و دو context واقعی برای اثبات E03.3 فراهم می‌شود، یا E03.3 با معیار تاریخی فعلی باز می‌ماند تا چنین شاهدی مجاز شود؟** معیار تاریخی تغییر داده نشده است.

## وضعیت رجیستر و PR

فیلد `p12` به رجیستر اصلی افزوده شده و همهٔ statusها، شاهدها، محدودیت‌ها و عدم promotion را نگه می‌دارد. PR مستقل P12 روی پایهٔ واقعی PR22 به‌صورت draft ساخته شده؛ ادغام، release، ترافیک بانکی و شروع P13 انجام نشده است. شرط پذیرش مستقل L3/مالک برقرار نشده؛ PR برای بررسی مستقل آماده است، اما برای پذیرش یا merge نهایی آماده اعلام نمی‌شود.

</div>
