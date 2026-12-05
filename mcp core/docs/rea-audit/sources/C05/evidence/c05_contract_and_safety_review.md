# C05 قرارداد و ایمنی — بازبینی ایستا

PR4 HEAD d8cb89b1009617800aa2886fa545370b8a12aad1؛ قرارداد digital_systems پارامترهای platform، query و service_id اختیاری دارد؛ prefix tb نام tb_digital_systems می‌سازد.

PR4 content.py::_digital_systems فقط routeهای Profile را می‌خواند، referenceها را ثبت می‌کند و destination_fetched=false می‌گذارد؛ مقصد fetch نمی‌شود. Blob SHA-1: c80c8ca2b862969ac21d959be028c471ad3db872.

PR4 source.py: httpx verify=True و follow_redirects=False؛ فقط GET؛ HTTPS و hostname دقیق allowlist؛ هر redirect دستی اعتبارسنجی؛ timeout 12s، connect 5s، حداکثر 4 redirect و پاسخ 4,000,000 bytes؛ یک retry 502/503/504. Blob SHA-1: 1d7e58d0096e4999e164687923c9ac17f2154091.

PR3 Profile دو route digital_systems روی www.tourismbank.ir دارد و rule صریح banking.digital_system_rules در فایل دریافت‌شده دیده نمی‌شود. نتیجه runtime از این مشاهده استنتاج نمی‌شود.