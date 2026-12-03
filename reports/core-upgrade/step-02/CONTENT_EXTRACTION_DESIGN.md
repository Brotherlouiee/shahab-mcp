# طراحی استخراج محتوای پروفایل (C07)

Profile افزایشی `content_extraction` دارد: `default`, `by_route`, `by_operation`. اولویت root selector به‌ترتیب default، route، operation و سپس override محدود مبدل است؛ remove selectors افزایشی‌اند و selectorهای پایهٔ `script/style/noscript/template` همیشه حذف می‌شوند. override مبدل تنها root و فهرست حذف را می‌پذیرد.

Profile قدیمی بدون این فیلد از رفتار پیشین `parse_html` استفاده می‌کند. مسیرهای مشترک fetch از parser مسیر جدید عبور می‌کنند و `read_page` و `service_details` قواعد route/operation را مصرف می‌کنند. نبود root منتخب با پاسخ `partial`، متن خالی و هشدار همراه است؛ fallback به کل صفحه انجام نمی‌شود. selector حذف نامعتبر در parser باعث skip یک‌جای حذف‌های اختیاری همراه هشدار می‌شود.

ساختار title، متن، heading، link، table، list، key-value و JSON-LD حفظ می‌شود. هش و بایت خام در EvidenceRecorder تغییر نمی‌کند؛ رکورد خروجی rule ID، selectorها، هش منبع و زمان مشاهده را دارد. آزمون‌ها اولویت route/operation، root موجود/ناموجود، نویز قالب، جدول/فهرست/JSON-LD و تطابق هش بدنه خام را پوشش می‌دهند.
