# سابقهٔ اصلاح دامنهٔ وضعیت R4 — تسک ۴.۱ بستهٔ چهارم

این پوشه در مخزن `shahab-mcp` مرجع تغییرات و شواهد اصلاحیهٔ R4 را نگه می‌دارد. بستهٔ کامل ZIP نیز همین‌جا ثبت شده است؛ مخزن `shahab-artifact-exchange` فقط آینهٔ دانلود مستقیم همان بسته است.

## مبنای اصلاح

- مخزن: `Brotherlouiee/shahab-mcp`
- کامیت مبنا: `30161663d420aeb547db62fe3c92002369ef3caf`
- مانیفست canonical: `mcp core/docs/rea-audit/MANIFEST.json`
- مقدار `published_file_count`: ۳۷
- تعداد رکوردها و مسیرهای یکتای payload تأییدشده: ۳۶
- قرارداد معنایی فیلد شمارش در README و validator موجود مستند نیست؛ نتیجهٔ شمارش R4 و وضعیت کلی شواهد `PARTIAL` است.
- کنترل هش و اندازهٔ هر ۳۶ payload موفق است و جداگانه با `payload_validation_status: PASS` ثبت شده است.

## محتوای ثبت‌شده

دو JSON اصلاح‌شدهٔ R4، اصلاحیهٔ JSON و فارسی، changelog، مانیفست محلی فایل‌ها و بستهٔ کامل شواهد در این پوشه ثبت شده‌اند. ZIP شامل تحویل مرحلهٔ اول و نسخه‌های قبلی اصلاحیه‌های بستهٔ چهارم در مسیرهای تاریخی خود است. وضعیت‌های تک‌تک ۳۶ کنترل payload و شواهد خام حفظ شده‌اند.

مانیفست canonical، سورس، گراف و فایل‌های تاریخی داخل مخزن اصلی تغییر نکرده‌اند. هیچ آزمون پروژه، validator یا CI در این اصلاح اجرا نشده است.

## بستهٔ کامل و تمامیت

نسخهٔ ثبت‌شده در مخزن: `TASK-4.1-P4-STAGE1-R4-STATUS-SCOPE-PUBLIC.zip`.

نسخهٔ دانلود مستقیم از مخزن ارتیفکت: [دانلود بسته](https://github.com/Brotherlouiee/shahab-artifact-exchange/releases/download/shahab-artifact/TASK-4.1-P4-STAGE1-R4-STATUS-SCOPE/3ec45596-72fd-528c-8de4-138228f84447/TASK-4.1-P4-STAGE1-R4-STATUS-SCOPE-PUBLIC.zip).

حجم: ۶۶۶٬۱۳۴ بایت؛ SHA-256: `b7ca9bf029f27a0f2cb3d568814de3b04668b70957baf6006ccf210388b6b180`؛ Asset ID: `852062344`؛ Release ID: `474261297`.

فایل `REPOSITORY-CHANGE-MANIFEST.json` اندازه و SHA-256 همهٔ فایل‌های این پوشه به‌جز خود مانیفست را ثبت می‌کند.

## وضعیت پذیرش

این سابقه فقط اصلاح وضعیت R4 و تحویل شواهد مرحلهٔ اول را ثبت می‌کند. کل مرحله همچنان `PARTIAL` است؛ `ST-G4`، `GOLD_PENDING`، ناسازگاری هش Graphify، artifactهای CI با پاسخ ۴۰۳ و نبود شاهد per-tool برای dev13 بدون تغییر باقی می‌مانند. این PR پذیرش مرحلهٔ اول یا بستهٔ چهارم نیست.
