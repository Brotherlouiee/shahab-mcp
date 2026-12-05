# کنترل نسخه R4
مبنا R3، 25 فایل. آرشیو جدید RAR شامل ZIP داخلی و manifest بیرونی است. SHA256 ZIP داخلی `4f569920538b388c4aa801978178c8b31edddf8227932525e8a691d6af9a84bf`؛ CRC سالم و هر 57 ردیف manifest از نظر اندازه و SHA256 با ZIP تطبیق دارد. فایل manifest در ZIP داخلی نیست اما در RAR موجود است؛ ایراد قبلی رفع شد.
- گزارش و ENVIRONMENT بخش اولیه BLOCKED را حفظ کرده‌اند؛ وضعیت جاری PARTIAL از continuation و matrix خوانده شود.
- 10 call در matrix (1 اولیه + 9 ادامه) و TEST_RESULTS؛ ledger آخر 9 را total نامیده است. شمار HTTP در TEST_RESULTS=5 و matrix=8؛ بدون trace کامل قابل تطبیق قطعی نیست. 6 جفت body/metadata در ZIP وجود دارد؛ تعداد فایل یکتا معادل تعداد درخواست نیست.
- ledger در مرز prepackage و continuation دو JSON object بدون newline دارد؛ منبع دست‌نخورده حفظ شده است.
- 3 PASS، 6 PARTIAL و 1 NOT_SUPPORTED_EVIDENCED؛ L09 capture کامل ندارد.
- شواهد خلاصه و manifest حفظ شده‌اند؛ runtime، venv، raw HTML و executable به بسته دانش منتقل نشده‌اند. metadata منتخب بدون header/cookie ذخیره شده است.
- فرمان‌های جدید نمونه بازسازی‌شده‌اند، در این محیط Windows اجرا نشده‌اند. هیچ تغییر GitHub یا سیستم کاربر انجام نشده است.
- T08/T11 اصلاح در محل، T16–T18 افزوده، رجیسترها و معیارها همگام شدند.
