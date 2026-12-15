# آزمون محلی شعب گردشگری با هستهٔ dev10

بستهٔ جاری [branches-dev10-d.zip](../branches-dev10-d.zip) را در پوشه‌ای تازه و قابل نوشتن با مسیر کوتاه استخراج کنید. PowerShell را در پوشهٔ حاوی Branches.ps1 باز کنید. برای نصب اولیه، Python 3.12 با دستور py و دسترسی به مخزن بسته‌های پایتون لازم است. نسخهٔ ویندوز باید اجازهٔ اجرای اسکریپت مورد اعتماد را داشته باشد.

```powershell
.\Branches.ps1
```

۱. فایل HAR محلی مربوط به جست‌وجوی عمومی شعب را انتخاب کنید. فایل اصلی، پاسخ خام، کوکی‌ها، توکن‌ها و پوشهٔ اجرا را به اشتراک نگذارید. برنامه فرم ثبت‌شدهٔ ۵۷ زوجی، فیلترهای استان ۸ و شهر ۱۱۱۰ و دو مقدار مستقل SearchBtn را بررسی می‌کند. اختلاف میان چند جست‌وجوی منطبق یا نبود بدنهٔ درخواست می‌تواند تطبیق را متوقف کند.

۲. OFFLINE_ONLY حاصل تمرین مصنوعی SDK است. HISTORICAL HAR ONLY نتیجهٔ استخراج جدول از پاسخ قبلی مرورگر است. BODY_UNAVAILABLE یعنی پاسخ در HAR ذخیره نشده است. TABLE_REJECTED یعنی جدول ثبت‌شده با پروفایل تطبیق نداشت. هیچ‌یک اثبات دسترسی زنده نیست.

۳. نشانی پیشنهادی اولین GET را با صفحهٔ فرم واقعی مقایسه کنید. فقط در صورت درست بودن Enter بزنید. در غیر این صورت نشانی دقیق همان صفحهٔ عمومی را وارد کنید. پیشنهاد از نشانی POST گرفته می‌شود و مشاهدهٔ قطعی GET اولیه نیست.

۴. پس از ۱۶ آزمون آفلاین، پیش‌نویس و مقصدها نمایش داده می‌شوند. تنها در صورت احراز خواندنی بودن جست‌وجوی عمومی و تأیید دامنه، عبارت APPROVE و کد همان اجرا را مطابق پیام وارد کنید. پس از بررسی هش‌ها و آمادگی، فقط با وارد کردن SEND ONCE اجازهٔ ارسال بدهید. مجوز برای همان بسته و اجراست. پروندهٔ تأیید و رسیدها محلی هستند.

۵. نتیجه در Results در زیرپوشهٔ همان اجرا و فایل branches.json ذخیره می‌شود. items شامل ردیف‌هاست. technical و complete و receipts را بررسی کنید. تنها یک صفحه از جست‌وجوی مشخص درخواست می‌شود. کامل بودن پاسخ آن صفحه به معنی دریافت همهٔ شعب نیست. در صورت توقف، stage و code را بررسی کنید. در صورت ایجاد dispatch.started از آن مجوز دوباره استفاده نکنید.

برای بررسی بدون ارسال زنده، مسیر فایل محلی را در فرمان زیر قرار دهید.

```powershell
.\Branches.ps1 -Offline -Har 'C:\Data\branches.har'
```

## Evidence and limits

Earlier dev10-b ZIP SHA-256: `0469bbd01fa6e8cdb5247bab6cb4861ff5ceee83597df719b73c761a6cdd616e`. Two builds matched. The original dev10 wheel is unchanged. The branch launcher is separate from the previous owner ZIP. Installation checks the file index before environment setup. The existing launcher verifies installed contents, lock and manifest. The owner reviews a proposed scope and explicitly authorizes the run interactively. Only a synthetic fixture.invalid approval was exercised for readiness by the developer.

Earlier dev10-b Linux PowerShell 7.4.19 evidence used a freshly extracted ZIP, a new Python environment and a synthetic HAR with Persian submit labels. The [installation log](install-linux.txt) contains the offline result. A separate interactive run reached owner review after 16 preflight cases. Consent was declined, leaving [no dispatch marker](declined.json). A one-byte policy change [blocked before installation](mismatch.txt). [Five earlier targeted tests](tests.txt) include exact row comparison, malformed and ambiguous inputs, scope tampering, pin, marker, edited draft and rejected consent. The first standalone rehearsal had an [import error](initial-import-error.txt), fixed by reusing the candidate fixture path.

No actual Windows file picker or bank endpoint was used by Codex. CI validates Core, candidate, acceptance harness, and Package 3 on the repair commit; it does not exercise the Windows file picker or contact the bank. The original HAR did not establish whether the site requires cookies. This profile grants no cookie slots, does not reuse captured session values and expects fresh HTML controls and a fresh 128-character token. An unexpected cookie, redirect, changed form, different token shape or changed table can still block the lookup. A numeric cache buster is generated at approval preparation. The initial GET and the need for the cache buster remain hypotheses. This kit is for owner testing. PENDING_INDEPENDENT_REVIEW and PENDING_OWNER_LIVE.

## Updated HAR, category, and SDK fixes

Use [branches-dev10-d.zip](../branches-dev10-d.zip), SHA-256 `bfbdc7c1cb309d283f498092b9704b63c4af88d3ffcfbb8abe13355341e082b2`. Earlier dev10 A/B/C bundles remain unchanged. The owner template and prepared search now set `sisSearchParams[agn_category2]` to the observed `ALL` value. HAR matching requires that category, and deliberately rejects the obsolete `100930` assumption.

When both HAR `postData.params` and `postData.text` are present, comparison decodes form representation layers and preserves ordered duplicate pairs. The raw `text` form remains the request value source. A semantic match succeeds when params values are percent encoded and text values are decoded. Conflicting city or other fields stop with HAR_CONFLICT. A missing matching submission or a different category stops with HAR_NO_UNIQUE_MATCH.

The offline peer now checks the POST against the independent frozen form vector with only category ALL and known fixture values applied. It accepts the prepared configuration rather than requiring the old 100930 fixture body. The six focused tests and complete 183 test candidate run passed. Extracted PowerShell 7.4 installed the dev10 wheel and completed offline SDK rehearsal and HAR projection with 57 pairs and 20 six field records. The full suite began before the last template-only value update. The focused run was repeated after that edit. The one page is still a narrow sample. Live data retrieval has not been run by Codex.

Six focused tests cover the three repairs; their raw logs are under [fix evidence](fix-har-category-sdk/). The full 183-test candidate suite ran before the final policy template edit. The six focused tests were repeated after the edit. Core, candidate, acceptance harness, and Package 3 checks all passed on repair commit `443a2fd4f55ddfec2cf25158a7a2be57f103a851`.
