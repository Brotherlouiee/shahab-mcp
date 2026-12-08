# سابقهٔ اصلاح دامنهٔ وضعیت R4 — تسک ۴.۱ بستهٔ چهارم

این پوشه نسخهٔ قابل بازبینی در مخزن `shahab-mcp` از اصلاحیهٔ وضعیت شمارش R4 را نگه می‌دارد. Release Asset صرفاً مسیر دریافت بستهٔ کامل و تاریخچهٔ قبلی است؛ مرجع تغییرات این اصلاح در همین PR و این پوشه ثبت می‌شود.

## مبنای اصلاح

- مخزن: `Brotherlouiee/shahab-mcp`
- کامیت مبنا: `30161663d420aeb547db62fe3c92002369ef3caf`
- مانیفست canonical: `mcp core/docs/rea-audit/MANIFEST.json`
- مقدار `published_file_count`: ۳۷
- تعداد رکوردها و مسیرهای یکتای payload تأییدشده: ۳۶
- قرارداد معنایی فیلد شمارش در README و validator موجود مستند نیست؛ نتیجهٔ شمارش R4 و وضعیت کلی شواهد `PARTIAL` است.
- کنترل هش و اندازهٔ هر ۳۶ payload موفق است و جداگانه با `payload_validation_status: PASS` ثبت شده است.

## محتوای این PR

دو JSON R4 با وضعیت سطح‌بالای `PARTIAL` و وضعیت جداگانهٔ اعتبارسنجی payload، اصلاحیهٔ JSON/Markdown، changelog و مانیفست این تغییر در این پوشه ثبت شده‌اند. وضعیت‌های تک‌تک ۳۶ کنترل payload و سوابق تاریخی تغییر نکرده‌اند. مانیفست canonical، raw evidence، سورس و گراف تغییر نکرده‌اند. هیچ آزمون پروژه، validator یا CI در این اصلاح اجرا نشده است.

## بستهٔ کامل و تمامیت

بستهٔ کامل عمومی در [GitHub Release Asset](https://github.com/Brotherlouiee/shahab-artifact-exchange/releases/download/shahab-artifact/TASK-4.1-P4-STAGE1-R4-STATUS-SCOPE/3ec45596-72fd-528c-8de4-138228f84447/TASK-4.1-P4-STAGE1-R4-STATUS-SCOPE-PUBLIC.zip) نگهداری می‌شود. اندازهٔ ثبت‌شده ۶۶۶٬۱۳۴ بایت و SHA-256 آن `b7ca9bf029f27a0f2cb3d568814de3b04668b70957baf6006ccf210388b6b180` است؛ Asset ID `852062344` و Release ID `474261297`.

فایل `REPOSITORY-CHANGE-MANIFEST.json` هش و اندازهٔ فایل‌های متنی ثبت‌شده در این پوشه را می‌دهد و خودش را از فهرست هش‌ها مستثنا می‌کند.

## وضعیت پذیرش

این سابقه فقط اصلاح وضعیت R4 را ثبت می‌کند. کل مرحله همچنان `PARTIAL` است؛ `ST-G4`، `GOLD_PENDING`، ناسازگاری هش Graphify، artifactهای CI با پاسخ ۴۰۳ و نبود شاهد per-tool برای dev13 بدون تغییر باقی می‌مانند. این PR نباید به‌عنوان پذیرش مرحلهٔ اول یا بستهٔ چهارم تعبیر شود.
