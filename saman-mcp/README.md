# MCP عمومیِ فقط‌خواندنی بانک سامان

این بسته سرور MCP برای اطلاعات عمومی وب‌سایت بانک سامان (`www.sb24.com`) است. سرور از MCP SDK روی STDIO و HTTPS با بررسی TLS استفاده می‌کند. دامنه اجرایی فقط دریافت هدفمند اطلاعات عمومی با درخواست Anonymous HTTPS GET است؛ ورود، ارسال فرم، نوشتن داده، عملیات مالی و بانکداری خصوصی خارج از دامنه‌اند. مقصد Short Link تأییدنشده دریافت نمی‌شود.

## راه‌اندازی و آزمون

Python 3.11 یا جدیدتر لازم است. در Windows:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe tests\run_profile_acceptance.py --profile tests\profiles\saman_v4_replay.json --output reports\v4_profile_acceptance.json
```

برای اجرای STDIO، مسیر مطلق پروژه را به‌عنوان `command` و `cwd` در MCP host تنظیم کن. `SAMAN_MCP_OFFLINE=1` آزمون را به replay آفلاین محدود می‌کند. برای ثبت پاسخ عمومی خام، `SAMAN_MCP_CAPTURE=1` وجود دارد؛ فعال‌سازی آن در محیط عملیاتی می‌تواند پاسخ‌های متغیر و داده اضافی ذخیره کند.

۱۵ ابزار ثبت می‌شوند: `sb_sitemap`، `sb_categories`، `sb_list_pages`، `sb_read_page`، `sb_services`، `sb_service_details`، `sb_search`، `sb_documents`، `sb_read_document`، `sb_digital_systems`، `sb_contact`، `sb_branches`، `sb_news`، `sb_rss` و `sb_faq`.

## گزارش پذیرش

`reports/SAMAN_CLOSEOUT_ACCEPTANCE.md` و فایل JSON هم‌نام، وضعیت و محدودیت‌های closeout را ثبت می‌کنند. گزارش‌های `saman_closeout_live_stdio.json` و `saman_closeout_followup.json` شواهد گردش آنلاین MCP/STDIO هستند؛ regression ثبت‌شده ۵۵ آزمون را پیش از آخرین ریزاصلاح اجرا کرده و پس از آن آزمون‌های متاثر جداگانه گذرانده شده‌اند. آزمون‌های محلی را با دستور بالا اجرا کن؛ اسناد پذیرش، اجرای مستقل مدل یا GUI را اثبات نمی‌کنند.

## شواهد و مرجع مشترک

`evidence/raw/` حاوی پاسخ‌های عمومی ثبت‌شده از دامنه رسمی بانک با فراداده و هش است و برای replay و آزمون‌های parser لازم است. مقدارهای موقت ضدجعل درخواست و دو فیلد ایمیل فردی از نسخه عمومی شواهد پالایش شده‌اند؛ جزئیات و اثر بر هش در `evidence/README.md` است. این پالایش، مقدارهای محتوایی استفاده‌شده در آزمون‌ها را تغییر نمی‌دهد.

هسته مشترک و مرجع واحد دانش، اسکیل و گراف در `../mcp core/` قرار دارد. از افزودن کپی آن‌ها یا تغییر هسته در چارچوب این پروژه خودداری شود. برای پروژه سامان هیچ نسخهٔ جداگانه‌ای از Playbook یا Engineering Lessons نگهداری نمی‌شود.
