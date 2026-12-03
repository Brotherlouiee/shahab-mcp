# گزارش اجرای آزمون

## نتایج

- مبنا: 55 موفق از 55.
- آزمون‌های افزوده گام دوم: 6 موفق؛ قواعد استخراج و هش raw، route/operation precedence، root ناموجود، کشف URL بی‌پسوند، رابطه سند خدمت، PDF/CSV و خطای فرمت، نام‌گذاری سامانه و عدم واکشی مقصد، زنجیره MCP SDK با شناسه‌های همان run.
- رگرسیون نهایی از Wheel نصب‌شده `0.2.5.dev2` در venv مستقل Python 3.12.16: 64 موفق، 0 ناموفق، 0 skipped، 6.64 ثانیه؛ `pip check` موفق. همهٔ وابستگی‌های قفل‌شده نصب شدند به‌جز `pywin32==312` که فقط برای Windows است. نسخه و مسیر import از همان venv بررسی شدند.
- `pip check`: موفق؛ نسخه نصب‌شده 0.2.5.dev2 و import از مسیر venv مستقل.
- 15 ابزار در آزمون MCP SDK فهرست شدند؛ زنجیره `services → service_details → documents → read_document` و `digital_systems` با payload معنایی واقعی روی MCPServer فراخوانی شدند. آزمون STDIO موجود نیز اجرا شد.
- آزمون‌های پاسخ متن فارسی/Unicode، persistence/restart و جداسازی بانک از Regression کامل گذشتند؛ داده مصنوعی به‌عنوان داده بانکی زنده تفسیر نشده است.

## محدوده اجرا

تنها fixtureهای مصنوعی و `httpx.MockTransport`؛ هیچ خزش، POST، ورود، درخواست بانک، تغییر Profile بانک واقعی یا اجرای تراکنش انجام نشد. ماتریس MIME: PDF/XLSX/CSV/TXT با انواع اعلام‌شده و octet-stream پذیرفته، هشت ناسازگاری MIME رد شدند. ماتریس redirect: شش مقصد ناامن رد شدند؛ redirect بدون Location و بیش از حد رد شد؛ مسیر نسبی و دامنهٔ اضافیِ دقیقاً allowlistشده موفق شدند. تمام آزمون‌ها فقط با fixture و MockTransport اجرا شدند.
