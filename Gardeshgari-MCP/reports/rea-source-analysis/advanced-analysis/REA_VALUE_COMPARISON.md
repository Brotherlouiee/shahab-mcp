# مقایسهٔ عملی REA و تحلیل مستقیم

| پرسش | HTML/کد مستقیم | REA در این مرحله | نتیجه |
|---|---|---|---|
| زوج FAQ | استخراج ۱۰ زوج در هر صفحه از `.sis-title.collapse-title` و `.sis-abstract` | تحلیل ایستای JS پیش از parse متوقف شد | HTML برای دادهٔ محتوا بهتر بود |
| مرز محصول | `article.sis-view-template2` محتوای سه نمونه و تفاوت selector را نشان داد | هیچ فیلد جدید محصول استخراج نشد | ارزش افزودهٔ محتوایی برای REA اثبات نشد |
| سند | GET واقعی، MIME، طول، magic، SHA و parse چهار صفحه با pypdf | منبع این شاهد REA نبود | GET و parser فایل برای این پرسش کافی بود |
| مسیرهای شاخه | اسکن HTML و inline JS مسیرهای CMS و فرم‌های POST را آشکار کرد | static-analysis evidence partial و صفر parse | رفتار فعال API ثابت نشد |
| اجرای مرورگر | Chrome replay با پراکسی loopbackِ بدون upstream؛ ۴ probe بیرونی رد شدند؛ FAQ کلیک‌شده تغییر DOM نشان نداد | REA static analysis همچنان قبل از parse متوقف شد | replay محلی کنترل‌شده است؛ رفتار زنده/ارزش REA برای آن نامشخص |

REA 7.0.0 نصب و فراخوانی شد، اما در تحلیل ایستای این فایل‌ها به علت دسترسی Windows به `[LOCAL_USER_PATH_REDACTED]` شکست خورد. نتیجهٔ ثبت‌شده partial است و نباید به‌عنوان موفقیت تحلیل کد یا ارزش افزودهٔ محصولی گزارش شود.

