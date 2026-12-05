# ممیزی مجوز و NOTICE وابستگی‌ها

**وضعیت جاری: تصمیم مجوز مالک اعمال شد.** اعلان اختصاصی و metadata `LicenseRef-Shahab-Proprietary` اضافه شده و Wheel نامزد `.dev6` اعتبارسنجی شده است. این مجوز فقط استفادهٔ داخلی/تجاری محصول شهاب را مجاز می‌کند و مجوز عمومی نمی‌دهد. وضعیت بدون فایل مجوز در بندهای بعد، تاریخچهٔ ممیزی اولیه است؛ گزارش تکمیلی در انتهای این سند وضعیت را به‌روز می‌کند.

## دامنهٔ بررسی

- ۳۷ pin در `requirements.lock`: ۵ وابستگی مستقیم و ۳۲ انتقالی. روی Python 3.12/Linux، ۳۶ بسته نصب شدند؛ `pywin32==312` به‌علت marker ویندوزی نصب نشد.
- Wheel واقعی `pywin32==312` برای CPython 3.12/Windows x64 فقط دانلود و metadata/فهرست license-notice داخل آن بررسی شد؛ نصب Windows در CI انجام شده است. هش Wheel دانلودی در `artifacts/license_inventory.json` ثبت شده.
- پنج وابستگی مستقیم: `mcp`, `httpx`, `beautifulsoup4`, `pypdf`, `openpyxl`. Build backend نیز `setuptools==84.2.1` است و در inventory ثبت شده است.
- metadata مجوز هر بسته و مسیر فایل‌های License/NOTICE همراه توزیع در inventory ماشین‌خوان آمده است. این بررسی، تطبیق حقوقی متن کامل مجوز تمام بسته‌ها یا مشاورهٔ حقوقی نیست.
- Wheel Core وابستگی‌ها را vendor نمی‌کند و آن‌ها را به‌صورت dependencies اعلام می‌کند؛ نامزد `.dev6` LicenseRef اختصاصی و فایل LICENSE دارد. بستهٔ شامل dependencyها باید noticeهای همان artifactها را رعایت کند.

## ارزیابی

| موضوع | نتیجه | اثر |
|---|---|---|
| مجوز خود پروژه/Core | تصمیم مالک اعمال شده: اختصاصی، استفاده داخلی/تجاری در محصول شهاب مجاز | اعلان و metadata در `.dev6` ثبت؛ مجوز متن‌باز/عمومی وجود ندارد |
| metadata و مسیرهای notice وابستگی‌ها | بررسی شد؛ جزئیات در inventory | برای هر بسته‌بندی که dependencyها را همراه دارد، noticeهای خود dependencyها رعایت شوند؛ این موضوع مانع توسعه/آزمون/ادغام/بسته‌بندی داخلی نیست |
| وابستگی Windows-only | Wheel دقیق بررسی شد؛ metadata `PSF` و چند license/notice داخلی دارد | بررسی noticeهای داخل Wheel هنگام انتشار Windows لازم است |
| حقوق کد و اسناد متعلق به ثالث | ممیزی منشأ/مجوز کامل حقوقی در این اجرا ممکن نشد | اگر کد/متن ثالث افزوده شود، بررسی موردی لازم است |
| فایل‌های مجوز در بسته | `mcp core/LICENSE` و LicenseRef در Wheel `.dev6` موجود است | انتشار عمومی/متن‌باز مجاز اعلام نشده؛ استفادهٔ داخلی/تجاری محصول شهاب مجاز است |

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

فهرست تاریخی در `artifacts/license_inventory.json` است؛ ممیزی تکمیلی hashهای artifact دقیق را در `license-and-20q/THIRD_PARTY_LICENSE_AUDIT.json` دارد. PR4 هنوز Draft است به‌دلیل سایر موارد باز، نه نبود مجوز اختصاصی.


## تکمیل ممیزی در closure نهایی

در بستهٔ `license-and-20q/` بررسی سطح metadata با بررسی فایل‌های واقعی artifactهای قفل‌شده تکمیل شد. ۳۷ wheel دقیق نسخه‌های `requirements.lock` دریافت و SHA-256 آن‌ها ثبت شد؛ hash فایل‌های license داخل wheel در برابر `RECORD` کنترل شد. فایل‌های مجوز sdist دقیق `et_xmlfile` و `openpyxl` نیز برای جبران نبود متن مجوز در wheel بررسی شدند. Wheel دقیق Windows برای `pywin32==312` بررسی component به component شد (از جمله اعلان LGPL-2.1 برای adodbapi و noticeهای مجزا). Wheel build backend `setuptools==84.2.1` نیز از وابستگی‌های زمان اجرا تفکیک و فایل‌های قانونی داخل wheel ثبت شد.

پس از گزارش اولیه، مالک صریحاً تصمیم گرفت Core اختصاصی بماند، استفادهٔ داخلی و تجاری در محصول شهاب مجاز باشد و مجوز عمومی صادر نشود. اعلان `mcp core/LICENSE` و metadata `LicenseRef-Shahab-Proprietary` ثبت شد؛ Wheel نامزد `.dev6` با hash و verifier PASS ساخته شد. این اعلان منشأ حقوقی کدهای تاریخی را مستقل از اظهار مالک اثبات نمی‌کند و جایگزین review حقوقی نیست. مجوزهای ثالث و noticeهای توزیع همچنان الزامی‌اند. جزئیات: `license-and-20q/PROJECT_LICENSE_DECISION.md` و `THIRD_PARTY_NOTICES.md`.
