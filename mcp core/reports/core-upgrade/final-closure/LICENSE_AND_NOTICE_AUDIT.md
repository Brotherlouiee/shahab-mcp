# ممیزی مجوز و NOTICE وابستگی‌ها

**نتیجه: انتشار رسمی مسدود است.** مخزن و metadata بستهٔ Core مجوز پروژه را اعلام نمی‌کنند و فایل `LICENSE`، `NOTICE` یا `COPYING` در مسیر Core یافت نشد. مجوز را حدس نزده‌ام؛ انتخاب مجوز پروژه و هر notice لازم تصمیم مالک است.

## دامنهٔ بررسی

- ۳۷ pin در `requirements.lock`: ۵ وابستگی مستقیم و ۳۲ انتقالی. روی Python 3.12/Linux، ۳۶ بسته نصب شدند؛ `pywin32==312` به‌علت marker ویندوزی نصب نشد.
- Wheel واقعی `pywin32==312` برای CPython 3.12/Windows x64 فقط دانلود و metadata/فهرست license-notice داخل آن بررسی شد؛ نصب Windows در CI انجام شده است. هش Wheel دانلودی در `artifacts/license_inventory.json` ثبت شده.
- پنج وابستگی مستقیم: `mcp`, `httpx`, `beautifulsoup4`, `pypdf`, `openpyxl`. Build backend نیز `setuptools==84.2.1` است و در inventory ثبت شده است.
- metadata مجوز هر بسته و مسیر فایل‌های License/NOTICE همراه توزیع در inventory ماشین‌خوان آمده است. این بررسی، تطبیق حقوقی متن کامل مجوز تمام بسته‌ها یا مشاورهٔ حقوقی نیست.
- Wheel Core وابستگی‌ها را درون خود vendor نمی‌کند و آن‌ها را به‌صورت dependencies اعلام می‌کند؛ انتشار Wheel پروژه همچنان باید با مجوز پروژه و noticeهای لازم هماهنگ شود.

## ارزیابی

| موضوع | نتیجه | اثر |
|---|---|---|
| مجوز خود پروژه/Core | نامشخص و اعلام‌نشده | مالک باید مجوز را تعیین کند؛ انتشار رسمی/باز‌توزیع مسدود |
| metadata و مسیرهای notice وابستگی‌ها | بررسی شد؛ جزئیات در inventory | پیش از انتشار، تطبیق الزامات notice با مجوز انتخابی لازم است |
| وابستگی Windows-only | Wheel دقیق بررسی شد؛ metadata `PSF` و چند license/notice داخلی دارد | بررسی noticeهای داخل Wheel هنگام انتشار Windows لازم است |
| حقوق کد و اسناد متعلق به ثالث | ممیزی منشأ/مجوز کامل حقوقی در این اجرا ممکن نشد | اگر کد/متن ثالث افزوده شود، بررسی موردی لازم است |
| فایل‌های مجوز در بسته | فایل مجوز Core موجود نیست | تا تصمیم مالک ساخته یا درج نمی‌شود |

| بسته | نسخه قفل‌شده | نوع | مجوز اعلام‌شده در metadata |
|---|---:|---|---|
| `annotated-types` | `0.8.0` | انتقالی | MIT |
| `anyio` | `4.16.0` | انتقالی | MIT |
| `attrs` | `26.1.0` | انتقالی | MIT |
| `beautifulsoup4` | `4.15.0` | مستقیم | MIT License |
| `certifi` | `2026.11.20` | انتقالی | MPL-2.0 |
| `cffi` | `2.1.1` | انتقالی | MIT-0 |
| `click` | `8.5.1` | انتقالی | BSD-3-Clause |
| `cryptography` | `50.0.2` | انتقالی | Apache-2.0 OR BSD-3-Clause |
| `et_xmlfile` | `2.0.0` | انتقالی | MIT |
| `h11` | `0.16.0` | انتقالی | MIT |
| `httpcore` | `1.0.9` | انتقالی | BSD-3-Clause |
| `httpcore2` | `2.16.2` | انتقالی | BSD-3-Clause |
| `httpx` | `0.29.0` | مستقیم | BSD-3-Clause |
| `httpx2` | `2.16.2` | انتقالی | BSD-3-Clause |
| `idna` | `3.20` | انتقالی | BSD-3-Clause |
| `jsonschema` | `4.26.0` | انتقالی | MIT |
| `jsonschema-specifications` | `2025.9.1` | انتقالی | MIT |
| `mcp` | `2.3.0` | مستقیم | MIT |
| `mcp-types` | `2.3.0` | انتقالی | MIT |
| `openpyxl` | `3.1.5` | مستقیم | MIT |
| `opentelemetry-api` | `1.45.2` | انتقالی | Apache-2.0 |
| `pycparser` | `3.12` | انتقالی | BSD-3-Clause |
| `pydantic` | `2.14.4` | انتقالی | MIT |
| `pydantic_core` | `2.50.5` | انتقالی | MIT |
| `PyJWT` | `2.15.1` | انتقالی | MIT |
| `pypdf` | `7.2.0` | مستقیم | BSD-3-Clause |
| `python-multipart` | `0.0.34` | انتقالی | Apache-2.0 |
| `pywin32` | `312` | انتقالی | NOT_INSTALLED_ON_LINUX |
| `referencing` | `0.37.0` | انتقالی | MIT |
| `rpds-py` | `2026.9.1` | انتقالی | MIT |
| `soupsieve` | `4.1.3` | انتقالی | MIT |
| `sse-starlette` | `3.7.1` | انتقالی | BSD-3-Clause |
| `starlette` | `1.10.0` | انتقالی | BSD-3-Clause |
| `truststore` | `0.10.5` | انتقالی | MIT |
| `typing-inspection` | `0.4.5` | انتقالی | MIT |
| `typing_extensions` | `4.16.0` | انتقالی | PSF-2.0 |
| `uvicorn` | `0.55.0` | انتقالی | BSD-3-Clause |

فهرست کامل فایل‌های notice/license، وضعیت نصب Linux و هش Wheel pywin32 در `artifacts/license_inventory.json` است. تا تصمیم مجوز پروژه، PR برای بازبینی Draft می‌ماند و Tag/Release ساخته نمی‌شود.


## تکمیل ممیزی در closure نهایی

در بستهٔ `license-and-20q/` بررسی سطح metadata با بررسی فایل‌های واقعی artifactهای قفل‌شده تکمیل شد. ۳۷ wheel دقیق نسخه‌های `requirements.lock` دریافت و SHA-256 آن‌ها ثبت شد؛ hash فایل‌های license داخل wheel در برابر `RECORD` کنترل شد. فایل‌های مجوز sdist دقیق `et_xmlfile` و `openpyxl` نیز برای جبران نبود متن مجوز در wheel بررسی شدند. Wheel دقیق Windows برای `pywin32==312` بررسی component به component شد (از جمله اعلان LGPL-2.1 برای adodbapi و noticeهای مجزا). Wheel build backend `setuptools==84.2.1` نیز از وابستگی‌های زمان اجرا تفکیک و فایل‌های قانونی داخل wheel ثبت شد.

این شواهد، منشأ حقوقی سورس Core یا مجوز پروژه را اثبات نمی‌کنند. وضعیت مجوز پروژه همچنان `BLOCKED — تصمیم مالک` است و تا آن زمان فایل `LICENSE` یا metadata نافذ اضافه نمی‌شود. شرح توزیع و تصمیم موردنیاز: `license-and-20q/PROJECT_LICENSE_DECISION.md` و `THIRD_PARTY_NOTICES.md`.
