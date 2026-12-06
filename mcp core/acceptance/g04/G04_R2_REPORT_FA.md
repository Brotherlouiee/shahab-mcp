# گزارش تشخیصی و اصلاحی G04-R2

## نتیجهٔ اجرا

این گزارش، بازپخش آفلاین capture مالک را با ارزیاب R2 و همان دادهٔ ثابت شرح می‌دهد. اجرای بانکی تازه، درخواست وب، OCR تازه، مدل زبانی، Goldسازی یا تغییر نرم‌افزار بانک انجام نشده است. پذیرش معنایی بانک همچنان `GOLD_PENDING` است؛ `answer` و `score` برای همهٔ ۲۰ سؤال تهی‌اند.

| شاخص | نتیجه |
|---|---:|
| SHA-256 آرشیو اصلی | `95a2f49aa1069def3fd93026db6024a1ab540e80c05db31a92822d9f5f848754` |
| رکوردهای تاریخی ارزیابی‌شده | 42 (۴۰ پاسخ‌دار و ۲ توقف شرطی در capture) |
| سؤال‌های ارزیابی‌شده | 20 |
| طرح تاریخی / طرح اصلاحی | ۴۲ فراخوانی در capture / ۴۴ فراخوانی ممکن در v3 |
| فراخوانی‌های v3 غیرشرطی / شرطی | ۴۲ / ۲ |
| ابزارهای v3 / گروه retrieval | ۱۵ / ۱۴ فراخوانی |
| یافتهٔ یکتا / occurrence | 29 / 32 |
| زمان replay+diagnosis | ۰٫۶۵۶۷ ثانیهٔ monotonic، Python 3.12 در محیط عامل |
| CRC بستهٔ خروجی | معتبر (`ZipFile.testzip() = null`) |
| نتیجهٔ معنایی | `GOLD_PENDING`؛ بدون امتیاز |

Capture تاریخی و طرح جدید مفهوماً یکی نیستند: فایل plan v2 و invocationهای واقعی همان‌طور که در ZIP بودند حفظ شدند؛ R2 آن‌ها را با قواعد/نگاشت‌های v3 تحلیل کرد و هیچ پاسخِ سه جست‌وجوی جدید را از جست‌وجوی مرکب قدیمی جعل نکرد. بازپخش زمان‌دار بالا از ورودی محلی بود و هیچ تماس شبکه‌ای نداشت.

## علت‌های ریشه‌ای در R1 و اصلاح R2

| علت | نمود در R1 یا تحلیل اولیه | اصلاح محدود R2 | نتیجهٔ بازپخش/آزمون |
|---|---|---|---|
| ارزیابی بر اساس نام فیلد به‌جای مقدار و context | کلیدهایی مثل `rate_terms` یا `field_status` می‌توانستند شاهد مثبت تلقی شوند؛ عددها و عنوان‌ها ممکن بود نقش اشتباه بگیرند. | استخراج leafهای قابل ردگیری، ruleهای محدود و سنجش مقدار/نوع؛ metadata از محتوای کسب‌وکار جدا شد. | null/empty/metadata، عدد و واحد، دورهٔ قرعه‌کشی و نام PDF در آزمون‌های منفی جدا شده‌اند. |
| نشت شاهد میان سؤال/محصول/ابزار | محتوا از هر call مربوط به سؤال می‌توانست نیاز محصولی خاص را ارضا کند. | `NEED_CALLS` دامنهٔ هر نیاز را به callهای مجاز محدود می‌کند؛ مقدار مبلغ/نرخ/مدت Q09 فقط از detail وام ارزی می‌آید. | Q09 مبلغ/نرخ/مدت `NOT_OBSERVED`؛ آزمون متن کاتالوگ با عدد را رد می‌کند. |
| خطای false negative تاریخی در وضعیت‌های شهر، ارز، برداشت و مفاهیم جست‌وجو | تشخیص بر پایهٔ alias/path بعضی شاهدهای موجود را نمی‌دید. | شاهدهای معنایی متصل به path/call/hash و وضعیت‌های مستقل هر نیاز تولید می‌شوند. | Q08 سقف تهران/شهرستان و واحد مشاهده شدند؛ Q17 ضامن/وثیقه متنی و ضمانت فقط reference است؛ Q03 ارز/اسکناس/حواله مشاهده شد؛ Q04 برداشت و مدت قرارداد اثبات نشد. |
| ابهام منبع در پاسخ‌های چندمنبعی | انتخاب اولین `sources[]` می‌توانست شاهد را به منبع دیگری نسبت دهد. | source صریح آیتم اولویت دارد؛ چندمنبعیِ مبهم `UNRESOLVED` می‌ماند؛ مقصد، منبع و هش پاسخ جدا هستند. | آزمون آیتم‌های دو منبع و محدودیت `source_bytes_available=false`؛ اصل HTML/PDF/XML در archive نیست. |
| خلط «پاسخ موفق» با پوشش/محتوای کامل | پاسخ `ok` خالی، `not_found` و query محدود می‌توانست به فقدان سراسری تعبیر شود. | تشخیص empty+ok، پوشش false، `not_found` و RSS صفر/valid XML با علت/قطعیت جدا. | علت upstream بدون بایت منبع/trace نسخه پین‌شده `UNKNOWN` یا `SUSPECTED` باقی می‌ماند. |
| خبر، تاریخ و pagination | تاریخ آینده/نامعتبر/متعارض یا query صرف می‌توانست نتیجهٔ جدید/کامل جلوه کند. | پردازش تاریخ و پنجرهٔ UTC، حذف تکرار، ثبت exclusion و توقف صفحهٔ دوم بدون token همان run. | آزمون مستقل تاریخ مرزی ۲۰۲۶-۱۱-۰۷ تا ۲۰۲۶-۱۲-۰۶؛ دو skip تاریخی نقص تلقی نشدند. |

## وضعیت ۲۰ سؤال

وضعیت زیر فقط میزان مشاهده‌پذیری شاهد در capture است، نه پاسخ بانکی تأییدشده. عبارت `NOT_OBSERVED` فقط دربارهٔ دادهٔ همین capture صدق می‌کند.

| پرسش | وضعیت شواهد | وضعیت تک‌تک نیازها |
|---|---|---|
| Q01 | PARTIAL_EVIDENCE | account_type=OBSERVED_TEXT، product_family=OBSERVED_TEXT، catalog_coverage=NOT_OBSERVED، fx_account=OBSERVED_TEXT |
| Q02 | PARTIAL_EVIDENCE | opening_conditions=CONFLICTING، structured_opening_amount=PARTIAL، required_documents=OBSERVED_TEXT، ordinary_form=OBSERVED_TEXT، form_read_quality=OBSERVED_TEXT، audience=OBSERVED_TEXT |
| Q03 | PARTIAL_EVIDENCE | currency_type=OBSERVED_TEXT، fx_conditions=OBSERVED_TEXT، fx_documents=NOT_OBSERVED، fx_form=OBSERVED_TEXT، cash_or_remittance=OBSERVED_TEXT |
| Q04 | PARTIAL_EVIDENCE | rate_or_reference=PARTIAL، deposit_period=PARTIAL، withdrawal=NOT_OBSERVED، cancellation=NOT_OBSERVED، deposit_type=OBSERVED_TEXT |
| Q05 | EVIDENCE_COLLECTED | loan_type=OBSERVED_TEXT، loan_family=OBSERVED_TEXT، natural_or_legal_audience=OBSERVED_TEXT |
| Q06 | EVIDENCE_COLLECTED | marriage_amount_year=OBSERVED_TEXT، marriage_fee=OBSERVED_TEXT، marriage_repayment=OBSERVED_TEXT، marriage_guarantee=OBSERVED_TEXT، marriage_conditions=OBSERVED_TEXT |
| Q07 | EVIDENCE_COLLECTED | working_capital_conditions=OBSERVED_TEXT، working_capital_documents=OBSERVED_TEXT، working_capital_rate=OBSERVED_REFERENCE_ONLY، working_capital_period=OBSERVED_TEXT |
| Q08 | PARTIAL_EVIDENCE | repair_amount_unit=OBSERVED_TEXT، structured_amount_field=PARTIAL، tehran_cap=OBSERVED_TEXT، county_cap=OBSERVED_TEXT، repair_documents=OBSERVED_TEXT، repair_repayment=OBSERVED_TEXT |
| Q09 | PARTIAL_EVIDENCE | fx_loan_type=OBSERVED_TEXT، fx_loan_currency=OBSERVED_TEXT، fx_loan_audience=OBSERVED_TEXT، fx_loan_conditions=OBSERVED_TEXT، fx_loan_amount=NOT_OBSERVED، fx_loan_rate=NOT_OBSERVED، fx_loan_term=NOT_OBSERVED |
| Q10 | PARTIAL_EVIDENCE | matrix_3x6=PARTIAL |
| Q11 | EVIDENCE_COLLECTED | digital_systems=OBSERVED_TEXT، system_links=OBSERVED_REFERENCE_ONLY، official_attribution=OBSERVED_TEXT، destination_review=OBSERVED_TEXT |
| Q12 | PARTIAL_EVIDENCE | download_method=NOT_OBSERVED، activation_method=OBSERVED_TEXT، platform_version=NOT_OBSERVED، operational_capabilities=OBSERVED_TEXT |
| Q13 | PARTIAL_EVIDENCE | cheque_registration=OBSERVED_TEXT، cheque_confirmation=OBSERVED_TEXT، cheque_management=OBSERVED_TEXT، cheque_form_quality=QUALITY_SUSPECT، usable_guide=NOT_OBSERVED |
| Q14 | EVIDENCE_COLLECTED | phone_number=OBSERVED_TEXT، contact_channel=OBSERVED_TEXT، address_or_fax=OBSERVED_TEXT، image_contact_limit=OBSERVED_TEXT |
| Q15 | PARTIAL_EVIDENCE | tehran_branch_names=UNSUPPORTED، tehran_branch_addresses=UNSUPPORTED، tehran_branch_phones=UNSUPPORTED، branch_support_status=UNSUPPORTED |
| Q16 | PARTIAL_EVIDENCE | documents_by_product=OBSERVED_TEXT، document_links=OBSERVED_REFERENCE_ONLY، document_read_status=OBSERVED_TEXT، document_quality=QUALITY_SUSPECT |
| Q17 | EVIDENCE_COLLECTED | guarantee=OBSERVED_REFERENCE_ONLY، guarantor=OBSERVED_TEXT، collateral=OBSERVED_TEXT، search_scope=OBSERVED_STRUCTURED |
| Q18 | PARTIAL_EVIDENCE | five_unique_news=OBSERVED_TEXT، valid_news_dates=OBSERVED_TEXT، news_urls=OBSERVED_REFERENCE_ONLY، site_coverage_limit=PARTIAL |
| Q19 | PARTIAL_EVIDENCE | news_in_30_day_window=OBSERVED_TEXT، news_topic=OBSERVED_TEXT، news_date=OBSERVED_TEXT، news_url=OBSERVED_TEXT، news_coverage=PARTIAL |
| Q20 | PARTIAL_EVIDENCE | account_opening_stage=NOT_OBSERVED، digital_activation_stage=NOT_OBSERVED، repair_loan_stage=NOT_OBSERVED، stage_dependencies=NOT_OBSERVED |

نمونه‌های مهم: Q08 متن سقف‌های مشروط ۴۰ میلیارد ریال تهران و ۲۰ میلیارد ریال شهرستان و ۱۴۰ میلیون ریال در مترمربع را دارد، اما فیلد `maximum_amount` ساخت‌یافته تهی است؛ Q09 عدد مبلغ/نرخ/مدت ساخته نمی‌شود؛ Q17 هجده نتیجهٔ `search_guarantee` عمدتاً عنوان/ارجاع فایل‌اند و به‌عنوان متن قرارداد خوانده‌شده قبول نشده‌اند؛ جست‌وجوهای ضامن و وثیقه هر کدام یک نتیجه دارند و دامنهٔ جست‌وجو محدود است؛ Q20 سه دستور اجرایی/وابستگی مرحله‌ای را در capture اثبات نمی‌کند.

## تشخیص و انتساب

| نوع شمارش | تعداد | تفسیر |
|---|---:|---|
| یافتهٔ یکتا | 29 | پس از ادغام findingهای هم‌هویت |
| وقوع (occurrence) | 32 | اتصال findingها به callهای capture |
| مشاهدهٔ مستقیم تأییدشده | 13 | شمار انتساب‌های قطعیت، نه تعداد finding مستقل |
| انتساب محتمل | 22 | hypothesisهای نیازمند کد/منبع بیشتر |
| انتساب نامشخص | 15 | علت قطعی از دادهٔ موجود قابل استنتاج نیست |

این سه شمار certainty تعداد نسبت‌های مؤلفه‌ای هستند و نباید با ۲۹ finding جمع زده شوند. مؤلفهٔ اصلی findingها: `{"UNKNOWN": 16, "G04": 12, "POLICY": 1}`. در ۱۶ مورد علت/مالک اصلی `UNKNOWN` است. این انتخاب صحیح‌تر از نسبت‌دادن بی‌دلیل نقص به بانک، Core، هارنس یا منبع رسمی است.

| شناسه | نوع مسئله | مؤلفهٔ اصلی | قطعیت مشاهده | شرح |
|---|---|---|---|---|
| `G04F-018A03AD03DC` | DESIGN_LIMITATION | UNKNOWN | CONFIRMED_OBSERVATION | پاسخ search_guarantee پوشش سراسری را تأیید نمی‌کند. |
| `G04F-0AB3792D34DE` | EVIDENCE_GAP | UNKNOWN | CONFIRMED_OBSERVATION | فراخوانی rss_items صفر آیتم و xml_feed_validated=true گزارش کرده است؛ علت feed/parser/endpoint نامشخص است. |
| `G04F-12C7E73821B0` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q03 شاهد نیاز fx_conditions را ندیده بود. |
| `G04F-13A02BB4529F` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q08 شاهد نیاز county_cap را ندیده بود. |
| `G04F-3B6FCC6717CD` | DESIGN_LIMITATION | UNKNOWN | CONFIRMED_OBSERVATION | پاسخ search_mobile_banking پوشش سراسری را تأیید نمی‌کند. |
| `G04F-3E7D3A9D3401` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q11 شاهد نیاز digital_systems را ندیده بود. |
| `G04F-447581A82666` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q17 شاهد نیاز guarantee را ندیده بود. |
| `G04F-48832DEFDBFB` | DESIGN_LIMITATION | UNKNOWN | CONFIRMED_OBSERVATION | پاسخ search_recent_products پوشش سراسری را تأیید نمی‌کند. |
| `G04F-490FDE6BA14D` | EVIDENCE_GAP | UNKNOWN | CONFIRMED_OBSERVATION | فراخوانی search_recent_products نتیجهٔ منطبق نداشت؛ علت بازیابی/دامنه/منبع نامشخص است. |
| `G04F-4A536AF786F3` | DESIGN_LIMITATION | UNKNOWN | CONFIRMED_OBSERVATION | پاسخ search_collateral پوشش سراسری را تأیید نمی‌کند. |
| `G04F-4AFE09662AE0` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q05 شاهد نیاز loan_type را ندیده بود. |
| `G04F-50E4A2AC533D` | DESIGN_LIMITATION | UNKNOWN | CONFIRMED_OBSERVATION | پاسخ search_cheque پوشش سراسری را تأیید نمی‌کند. |
| `G04F-5A0E270EEF33` | EVIDENCE_GAP | UNKNOWN | CONFIRMED_OBSERVATION | فراخوانی search_cheque نتیجهٔ منطبق نداشت؛ علت بازیابی/دامنه/منبع نامشخص است. |
| `G04F-6299B4A17C3A` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q09 شاهد نیاز fx_loan_type را ندیده بود. |
| `G04F-80C467614CF1` | DESIGN_LIMITATION | UNKNOWN | CONFIRMED_OBSERVATION | پاسخ search_fx_deposit پوشش سراسری را تأیید نمی‌کند. |
| `G04F-841193DFAF14` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q17 شاهد نیاز guarantor را ندیده بود. |
| `G04F-90CC8A66DA7B` | DESIGN_LIMITATION | UNKNOWN | CONFIRMED_OBSERVATION | پاسخ search_fx_loan پوشش سراسری را تأیید نمی‌کند. |
| `G04F-A4E509E35D3C` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q03 شاهد نیاز cash_or_remittance را ندیده بود. |
| `G04F-AAF6CAE3B52B` | DATA_QUALITY | UNKNOWN | CONFIRMED_OBSERVATION | فراخوانی read_account_form متن دارای نشانگر کیفیت مشکوک است. |
| `G04F-C2769130DB74` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q08 شاهد نیاز repair_amount_unit را ندیده بود. |
| `G04F-C63DEA19CDF5` | POLICY_LIMITATION | POLICY | CONFIRMED_OBSERVATION | فراخوانی tehran_branches پشتیبانی‌نشده گزارش شده؛ فقدان داده نتیجه نمی‌شود. |
| `G04F-CA74069EEC04` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q03 شاهد نیاز currency_type را ندیده بود. |
| `G04F-CC2E82F0884A` | DATA_QUALITY | UNKNOWN | CONFIRMED_OBSERVATION | فراخوانی read_fx_account_form متن دارای نشانگر کیفیت مشکوک است. |
| `G04F-D015A8710C05` | EVIDENCE_GAP | UNKNOWN | CONFIRMED_OBSERVATION | فراخوانی faq_cheque_sayad نتیجهٔ منطبق نداشت؛ علت بازیابی/دامنه/منبع نامشخص است. |
| `G04F-D9A9954EFD9A` | EVIDENCE_GAP | UNKNOWN | CONFIRMED_OBSERVATION | فراخوانی faq_mobile_banking نتیجهٔ منطبق نداشت؛ علت بازیابی/دامنه/منبع نامشخص است. |
| `G04F-DEAA3923CE16` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q17 شاهد نیاز collateral را ندیده بود. |
| `G04F-E1B5D919BBBC` | DESIGN_LIMITATION | UNKNOWN | CONFIRMED_OBSERVATION | پاسخ search_guarantor پوشش سراسری را تأیید نمی‌کند. |
| `G04F-F0C22E70CB13` | EVALUATION_GAP | G04 | CONFIRMED_OBSERVATION | ارزیاب R1 برای Q08 شاهد نیاز tehran_cap را ندیده بود. |
| `G04F-F79083CCD870` | DATA_QUALITY | UNKNOWN | CONFIRMED_OBSERVATION | فراخوانی read_cheque_form متن دارای نشانگر کیفیت مشکوک است. |

## مقایسهٔ R1 و R2 روی دادهٔ ثابت

در گزارش تاریخی R1، 5 سؤال `EVIDENCE_COLLECTED` و 15 سؤال `PARTIAL_EVIDENCE` ثبت شده بود. R2 پس از تفکیک و محدودسازی نیازها، 6 سؤال را دارای نیازهای مشاهده‌شده و 14 سؤال را ناقص نگه می‌دارد. این عددها score کیفیت پاسخ نیستند؛ `OBSERVED_REFERENCE_ONLY` نیز محتوای مقصد را تأیید نمی‌کند. ارزیاب R2 بعضی false positiveهای R1 را حذف و برخی false negativeهای مستند را قابل ردیابی کرده است؛ تنها اصل منبع/اجرای مالک می‌تواند صحت محتوای منتشرشده یا علت upstream را قطعی کند.

## تفکیک لایهٔ مسئول و موارد حل‌نشده

| لایه | نتیجهٔ فعلی |
|---|---|
| G04 | خطای نگاشت و ارزیابی R1 با test oracleهای محدود بازتولید شد؛ اصلاح‌های R2 در همین مسیر ثبت شده‌اند. |
| Core | PDF/RSS یا رفتار شبکه فقط با پاسخ MCP علت‌سنجی قطعی نمی‌شود؛ wheel/trace/بایت اصلی لازم است. |
| Bank MCP | نشت scope/کفایت extractor تا تطبیق کد wheel نسخهٔ دقیق و بازتولید قابل انتساب قطعی نیست. |
| Source | صحت صفحه، completeness و وضعیت RSS بدون HTML/PDF/XML اصلی مستقل تأیید نشده است. |
| Policy | محدودیت شعب `not_supported` به‌عنوان محدودیت ثبت می‌شود، نه خطای SDK. |
| Environment | timeout به‌تنهایی VPN/DNS/TLS را ثابت نمی‌کند؛ هیچ علت محیطی قطعی اعلام نشده است. |
| Unknown | ۱۶ finding این سطح را حفظ می‌کنند؛ شاهد بعدی در backlog diagnosis درج شده است. |

### موارد باز

- پذیرش معنایی و هرگونه Gold همچنان `GOLD_PENDING` است؛ این مأموریت دادهٔ مرجع مستقل تولید نکرد.
- اصل بایت HTML/PDF/XML در capture نیست؛ انتساب قطعی Source/Core/Bank MCP برای موارد نیازمند آن مسدود است.
- ارزیابی دقیق برخی قواعد و پاسخ‌های تجاری به بازبینی مستقل مالک و تطبیق با اصل منبع نیاز دارد؛ finding محتمل، علت قطعی تلقی نشده است.
- اجرای واقعی plan v3 نیازمند تأیید تازهٔ مالک و مجوز run-bound برای ۴۴ فراخوانی است؛ plan v2 مجوز یا دادهٔ plan v3 نمی‌شود.
- CI واقعی GitHub روی commit پیاده‌سازی `84c1c7cef645ece235ac831834eef87653860cb1` در workflow شمارهٔ ۳۸ موفق شد: jobهای Linux و Windows، وابستگی قفل‌شدهٔ MCP SDK ۲٫۳٫۰ و گام‌های PowerShell 5.1 و 7 در Windows همگی موفق‌اند. کنترل R2-45 و گیت F بر همین شاهد به `PASS` به‌روزرسانی شدند. workflow شمارهٔ ۴۰ روی commit مستندسازی قبلی `11bdc5a7c134a02b3445e1e532ba4fc7ea2dd304` نیز در Linux و Windows موفق شد. اصلاح timestamp و ثبت این شاهد فقط مستندات را تغییر می‌دهد و CI مستقل خود را دارد. این نتیجه، پذیرش معنایی بانک یا Gold نیست.

## خروجی مصنوعی و آزمون‌ها

fixture کامل v3 با ۴۴ حالت برنامه‌ریزی‌شده، ۴۲ dispatch مصنوعی، دو توقف شرطی، ۱۵ ابزار و ۲۰ پرسش انجام شد. خروجی `NOT_A_BANK_RESULT`، پذیرش `GOLD_PENDING`، scoreهای تهی، درخواست HTTP بانک/مرجع صفر و ZIP/manifest قابل اعتبارسنجی دارد. فایل‌ها در `artifacts/r2-synthetic-live/` هستند. بستهٔ بازپخش واقعیِ جدا در `artifacts/r2-owner-replay/` است؛ archive ورودی مالک در خروجی بازنویسی نشده است.

رگرسیون کامل پوشهٔ acceptance پس از تغییرات R2: **۸۸/۸۸ موفق** (`python -B -m unittest discover -s "mcp core/acceptance" -p "test_*.py" -v`). R2 هدفمند: **۱۲/۱۲ موفق**. CI قفل‌شدهٔ GitHub روی commit پیاده‌سازی `84c1c7cef645ece235ac831834eef87653860cb1` (workflow #38) و commit مستندسازی قبلی `11bdc5a7c134a02b3445e1e532ba4fc7ea2dd304` (workflow #40) موفق است؛ Linux و Windows سبز شدند. اصلاح timestamp حاضر فقط مستندات را تغییر می‌دهد و CI خودش را اجرا خواهد کرد.

## فرمان مالک پس از تأیید تازه

دو فرمان PowerShell، مسیر checkout مستقل، مفسر venv مالک، اجرای حداکثر یک run با شناسهٔ تازه، مسیر خروجی جدید و شرط مجوز در `README.md` همین پوشه آمده‌اند. مقدارهای placeholder باید پیش از اجرا با commit و فایل‌های approval/egress واقعیِ همان run جایگزین شوند. مجوز واقعی در repository ساخته نشده است؛ `external_egress_control_confirmed=false` حفظ شود مگر کنترل مستقل شبکه واقعاً اثبات شده باشد. مسیر capture قدیمی بازنویسی نشود.
