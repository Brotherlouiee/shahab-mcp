# استقرار ماندگار Core — پیگیری 35bcd

**زمان ثبت:** ۱۲ دسامبر ۲۰۲۶ UTC  
**مخزن/شاخه:** `Brotherlouiee/shahab-mcp` / `evidence/task4-1-r4-status-scope-20261208`  
**کامیت بررسی‌شده:** `35bcd6341744cbe2b492142b265a1406163f7381`  
**محیط:** `SHAHAB-MCP-DEVELOPMENT`، نشست محیط جاری؛ پیکربندی منتشرشده بازنگری ۵، شناسه نسخه `a2d9f859545cd7370ea3bc466ebe752984e86426c65c7cccbe994653e03f4ba0~cecfgver_6b1d19e9ec0c819887bc70c5b14964b8`؛ پیکربندی منبع جاری با نسخه منتشرشده یکسان است.

## نتیجهٔ قابل اثبات

در checkout جاری، pin شاخه و کامیت دقیق است. از مفسر پیش‌فرض عملیاتی پروژه یعنی `.venv-core/bin/python`، Wheel پایدار `0.2.5` با SHA-256 `4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391` نصب است؛ `direct_url.json` به Wheel مورد تأیید اشاره می‌کند، import از همان venv انجام می‌شود، RECORD شامل ۴۲ ورودی (۲۵ فایل hashدار) راستی‌آزمایی شد، ۳۶ نسخهٔ وابستگی Core با lock منطبق‌اند، `pip check` موفق است، SDK برابر `2.3.0` و httpx برابر `0.29.0` است. پیش‌آزمون موجود چهار تست STDIO/restart را با موفقیت گذراند. R4 شامل ۳۶ payload معتبر و مانیفست است (۳۷ فایل کل). dev13 و Wheel بازگشت 0.2.4 جداگانه حفظ شده‌اند. هیچ درخواست بانکی زنده یا EV acceptance تکراری اجرا نشد.

شواهد ماشین‌خوان در `/tmp/shahab-p4-deployment-preflight-35bcd.json` ذخیره شده‌اند؛ گزارش‌های پایدار وضعیت و خلاصهٔ سنجش در همین پوشه ثبت شده‌اند. این اجرای موجود کنترل نشست اصلی تازه پس از انتشار پیکربندی نیست.

## پیکربندی Cloud و مانع باقی‌مانده

وضعیت واقعی سرویس تأیید می‌کند محیط در حال اجرا و متصل است، `spec_revision=5`، نسخهٔ منتشرشده منبع `6b1d19e9…14964b8` و نسخهٔ latest-published همان مقدار است؛ متغیر runtime و binding راز آماده‌اند. draft با شناسهٔ `a2d9f859545cd7370ea3bc466ebe752984e86426c65c7cccbe994653e03f4ba0~cecfgdraft_f24c6006a73081988fa22c5f0bc409ed`، revision 1، مبتنی بر نسخهٔ منتشرشدهٔ فعلی است. اسکریپت نصب و دستورهای شروع در این draft به‌روز و read-back شدند. اما فهرست repositories در draft همچنان روی ref قدیمی `30161663d420aeb547db62fe3c92002369ef3caf` است؛ این ابزار فهرست کامل را جایگزین می‌کند و دو checkout حفظ‌شدهٔ `shahab-artifact-exchange` origin یکسان دارند. بنابراین آن فهرست را تغییر ندادیم. checkout اصلی در `/workspace/shahab-mcp` اکنون دقیقاً روی 35bcd است؛ اسکریپت setup و preflight محلی هم به شاخه و SHA دقیق pin شده‌اند.

بنابراین DEP-02 (پیکربندی منتشرشدهٔ جدید)، DEP-03 برای ref مخزن draft هنوز منطبق نیست و محتوای ref منتشرشده با API موجود قابل خواندن نبود؛ DEP-15 هم هنوز احراز نشده است. نسخهٔ پیکربندی تغییریافته ذخیره شده ولی منتشر نشده است؛ محیط فعلی بدون reload همچنان روی revision 5 است. پس از اصلاح Repository ref به `35bcd6341744cbe2b492142b265a1406163f7381` در تنظیمات محیط و انتشار، نشست اصلی تازه باید از مسیر عادی راه‌اندازی شود و کنترل‌های موجود اجرا شوند. مسیر UI: **Settings → Codex Cloud → Environments → SHAHAB-MCP-DEVELOPMENT → Repositories**؛ repository `Brotherlouiee/shahab-mcp` را روی شاخهٔ `evidence/task4-1-r4-status-scope-20261208` و commit دقیق بالا قرار دهید، draft را save و سپس Publish کنید. این گام از UI مالک لازم است؛ ابزار draft فقط ذخیره می‌کند.

## DEP-01 تا DEP-15

| شناسه | نتیجه | شاهد / محدودیت |
|---|---|---|
| DEP-01 | PASS | محیط هدف جاری `SHAHAB-MCP-DEVELOPMENT`، متصل و running. |
| DEP-02 | BLOCKED | latest published هنوز نسخهٔ `6b1d19e9…14964b8` است؛ پیکربندی اصلاح‌شده فقط draft است. |
| DEP-03 | PARTIAL | checkout اجراشده شاخه و SHA دقیق 35bcd؛ ref قابل مشاهده در draft هنوز 301616… است؛ فهرست ref منتشرشده از API موجود خوانده نمی‌شود. |
| DEP-04 | PASS | metadata `shahab-mcp-core==0.2.5`. |
| DEP-05 | PASS | import/runtime از venv Core همان `0.2.5`. |
| DEP-06 | PASS | Wheel SHA-256 مطابق manifest: `4cd098be…e8ed391`. |
| DEP-07 | PASS | `direct_url.json` hash و مسیر Wheel مصوب منطبق. |
| DEP-08 | PASS | نصب RECORD: ۴۲ ورودی، ۲۵ فایل hashدار، تمام موارد معتبر. |
| DEP-09 | PASS | lockها و `pip check` موجود موفق؛ ۳۶ نسخهٔ Core منطبق. |
| DEP-10 | PASS | MCP SDK `2.3.0`. |
| DEP-11 | PASS | import از `/workspace/SHAHAB-MCP-DEVELOPMENT/.venv-core/.../site-packages`. |
| DEP-12 | PASS | آزمون موجود STDIO/restart: چهار تست موفق. |
| DEP-13 | PASS | مجموعهٔ موجود قرارداد ۱۵ ابزار/STDIO موفق؛ آزمون EV منجمد دوباره اجرا نشد. |
| DEP-14 | PASS | dev13 فقط replay تاریخی و 0.2.4 rollback؛ hashهای مصوب در preflight معتبر. |
| DEP-15 | BLOCKED | publish و نشست اصلی تازه پس از publish هنوز انجام نشده؛ دوام در نشست تازه ادعا نمی‌شود. |

## خاتمه و وضعیت گیت‌ها

- **P4-G1: PARTIAL** تا اصلاح repository ref، انتشار و بررسی نشست اصلی تازه.
- **P4-G5: PARTIAL** به‌خاطر همین مانع دوام؛ EV01–EV08 همان ۸/۸ قبلی باقی می‌ماند و بازگشایی/تکرار نشد.
- استثنای مالک برای **ST-G4** بدون تغییر و غیرمسدودکننده باقی است.
- PR15 باز و draft؛ merge، tag و release انجام نشده‌اند.
- workflowهای Core، Package 3 و Acceptance روی همان SHA 35bcd پیش از این پیگیری سبز بودند: 48959540304، 48959540309 و 48959540328. در این پیگیری workflow یا EV rerun نشد.
