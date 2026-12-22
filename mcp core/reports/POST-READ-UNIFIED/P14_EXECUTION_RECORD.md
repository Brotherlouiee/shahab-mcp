# P14 — AMF، Hessian، Burlap و مسیرهای legacy

## نتیجه

**PARTIAL** — بررسی مستقل AMF و مسیر مصرف legacy تکمیل شد و آزمون موجود برای اجرای wheel نصب‌شده در ویندوز و لینوکس به CI سپرده شد. محدودیت‌های رسمی C07.2 و C07.3 حفظ شدند؛ هیچ قبولی کلی برای C07 اعلام نشده است.

## مبنا و دامنه

- شاخهٔ پایه: `mission/post-r17-valid-domain-implementation`
- commit مبنا: `e14894695287eee0e7415c739b8611f0c76f73f9` (پس از ادغام PR34).
- شاخهٔ مستقل: `mission/p14-amf-hessian-burlap-legacy`; PR مستقل به همان شاخهٔ پایه. PR22 و شاخهٔ پایه در این مأموریت تغییر نمی‌کنند.
- دامنه به پیاده‌سازی `read_legacy.py` و consumer آن در `read_payload.py` / جریان read محدود است.
- از lockهای موجود استفاده می‌شود؛ dependency، runtime یا مسیر زندهٔ بانک اضافه نشده است.

## Crosswalk مسیرهای موجود

| مسیر | پیاده‌سازی و consumer | قرارداد حاضر | oracle و آزمون موجود | نتیجه/حد |
|---|---|---|---|---|
| AMF0 | `read_legacy.py`; از مسیر `read_payload.pack/unpack` و جریان read | AMF version 0، MIME `application/x-amf` | `LegacyVectors.java` و `legacy.hex`; `Legacy.test_independent`, `denials`, `no_class_lookup`, `reject_invalid`, `wire`, `LegacySDK.test_stdio` | فقط بردارها و موارد آزموده‌شده؛ نه سازگاری جامع AMF |
| AMF3 | همان | AMF version 3، MIME `application/x-amf` | همان fixtureها و suite موجود | فقط بردارها و موارد آزموده‌شده؛ نه سازگاری جامع AMF |
| Hessian | همان | فقط Hessian 1 در محصول؛ `ParserV1`, MIME `application/x-hessian`. Hessian 2 در مرجع جاوا/fixture هست اما پیاده‌سازی محصول آن را اعلام یا dispatch نمی‌کند | بردارهای call/reply/fault برای Hessian1 و Hessian2 در منبع مرجع/fixture؛ suite موجود برای نسخهٔ پشتیبانی‌شده | Hessian 2 خارج از قرارداد فعلی محصول؛ C07.2 عیناً `STATIC_SCOPE_GAP` |
| Burlap | همان | Burlap v1، `text/xml`; parser/encoder داده‌محور | بردارهای call/reply/fault و suite موجود | fixture محدود، بدون peer مستقلِ مجاز و دامنهٔ کامل نوع/خطا؛ C07.3 عیناً `EVIDENCE_AND_SCOPE_OPEN` |
| legacy consumer | اتصال از `read_payload.pack/unpack` به `read_plan`; آزمون stdio موجود | مصرف محدود به formatهایی که dispatcher واقعاً معرفی می‌کند | `LegacySDK.test_stdio` و آزمون wire/peer محلی | شواهد اتصال مصرف‌کننده، نه تأیید کل خانواده‌ها |

## ردیابی مرجع و محدودیت

- `mcp core/tests_candidate/reference/LegacyVectors.java`، blob Git: `50371d9781e2eb76a0f96080f6d3482729610d29`. منبع از Caucho Hessian/Burlap و Flex AMF API استفاده می‌کند و بردارهای call/reply/fault را تولید می‌کند.
- `mcp core/tests_candidate/reference/legacy.hex`، blob Git: `92292a6d27bd301c50957931840fdac068b3601c`. شامل بایت‌های مستقلِ ثبت‌شده برای AMF0/3، Hessian1/2 و Burlap.
- سورس مرجع و fixture در مخزن موجودند و آزمون موجود مقایسهٔ بایتی با fixture را انجام می‌دهد؛ اما نسخه/هش JARهای مولد و رسید بازتولید fixture در lock یا ledger موجود نیست. بنابراین این شواهد برای برش برداری موجود قابل استفاده‌اند، ولی برای بستن کامل دامنهٔ C07.2/3 کافی نیستند.
- lock فعلی `requirements-post-legacy.lock` با blob `4d01f41cb49e55b017ad3bd17769ba3862e062d2` نسخه‌های وابستگی پیاده‌سازی Python را pin می‌کند؛ مرجع جاوا را pin نمی‌کند.

## اجرا و شواهد

workflow اختصاصی P14 روی wheel نصب‌شده و Python 3.12، آزمون موجود `test_post_v3_legacy` را در هر دو سیستم‌عامل اجرا کرد:

| runner | نتیجهٔ suite | SHA-256 wheel | artifact |
|---|---:|---|---:|
| Linux (Python 3.12.16) | 6/6 PASS | `13e68aeea437f26a9f1bce0e6045fa8538468999a35f9be299e5df60d6e89d6f` | `17523393817` |
| Windows (Python 3.12.10) | 6/6 PASS | `5f4136afa12dfb57228ea6a65f745b303458eebd492e1e913eac849b5050b01b` | `17524224895` |

- اجرای نهایی: workflow run `51006001541` روی commit آزموده‌شدهٔ `90a85beb870243875728fbc1e61adf5cb358a518`.
- digest آرشیو artifact لینوکس: `sha256:de512ce0fb76b7e6dc35c64dcf892b45780775f5bd3fc1e92a380e05778610ff`.
- digest آرشیو artifact ویندوز: `sha256:93e8b7fcdb0ea00e244ae564fde4fba89f7f343cc81a8076d6c9ab959ed2dc38`.
- برای مصرف harness stdio، workflow یک receipt موقتِ test-only از wheel همان run ساخت؛ receipt در مخزن commit نمی‌شود و هیچ تأیید مالک یا اختیار اجرای بانک ایجاد نمی‌کند.
- شکست‌های اولیه فقط ناشی از آماده‌سازی receipt موقت در workflow بود؛ ورودی را اصلاح کردیم و اجرای نهایی بالا سبز شد. سورس codec و تست‌های محصول تغییر نکردند.
- suite شامل fixture byte equality، decode reply/fault، denials، invalid inputs، parser safety، wire و stdio است. آزمون یا معیار تازه‌ای اضافه نشده است.

## واگذاری GAP

- **C07.2 / Hessian — `STATIC_SCOPE_GAP`:** برای هر ادعای وسیع‌تر از Hessian1 محصول، نسخهٔ مورد تأیید و دامنهٔ قابل‌آزمون (از جمله نسخه/variant و پوشش object/reference/fault/safety مرتبط) به‌علاوهٔ مرجع مستقلِ نسخه‌دار لازم است. Hessian2 فعلاً در محصول پشتیبانی‌شده نیست.
- **C07.3 / Burlap — `EVIDENCE_AND_SCOPE_OPEN`:** مرجع مستقلِ نسخه‌دار و مجاز یا peer قابل انتساب، همراه با دامنهٔ روشن و شواهد کامل‌ترِ قرارداد واقعیِ نوع/خطا/namespace لازم است.
- نبود این شواهد، AMF و legacy consumer را متوقف نمی‌کند و معیار/denominator موجود را تغییر نمی‌دهد.

## تغییرات P14

- فقط این گزارش، ثبت `p14` در رجیستر جاری، و workflow هدفمند P14 اضافه می‌شود.
- هیچ تغییری در سورس codec، dependency lock، تست‌های موجود، ردیف‌های معیار C07، denominator یا شاخهٔ پایه ایجاد نشده است.
