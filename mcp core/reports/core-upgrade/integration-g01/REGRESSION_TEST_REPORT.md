# گزارش آزمون‌های رگرسیون و بسته

## محیط

- Linux x86_64؛ Python 3.12.16.
- محیط مجازی مستقل: `/tmp/shahab-g01-venv` (مسیر فقط ثبت محیطی است؛ به checkout متصل نیست).
- وابستگی‌ها از `mcp core/requirements.lock` نصب شدند، بدون تغییر نسخه‌ها. نصب موفق بود؛ `pywin32` به دلیل marker ویندوز روی Linux رد شد.
- Wheel dev7 به‌صورت `--no-deps` نصب شد؛ import مستقل از پروژه در مسیر `site-packages` ثبت شد.

## نتایج واقعی

| کنترل | فرمان | نتیجه | زمان فرمان |
|---|---|---|---:|
| وابستگی‌ها | `python -m pip install --retries 0 --timeout 20 -r requirements.lock` | PASS؛ نسخه‌های قفل‌شده نصب شدند | 24.4s |
| Wheel dev7 | `python -m pip install --no-deps dist/shahab_mcp_core-0.2.5.dev7-py3-none-any.whl` | PASS؛ 0.2.5.dev7 | 0.52s |
| سازگاری وابستگی | `python -m pip check` | PASS؛ No broken requirements | 0.35s |
| مسیر/نسخه import | `python -I -c …` | PASS؛ metadata/runtime برابر و import از venv | 0.11s |
| Wheel verifier | `python -B scripts/verify_wheel.py` | PASS؛ ۱۵ فایل سورس، metadata، RECORD و نصب ایزوله | 3.34s |
| preflight اسکیل/R4 | `python -B scripts/validate_skill_discovery.py` | PASS؛ v10، یکتا، hash صحیح و ۳۶ payload | 0.07s |
| آزمون‌های G3 | `python -B -m unittest discover -s tests -p test_skill_discovery.py -v` | PASS؛ ۵ آزمون | 0.40s |
| مجموعه کامل نهایی | `python -B scripts/c05_regression_runner.py` | PASS؛ ۸۳ آزمون، ۰ failure/error/skip؛ ۳۰ زیرآزمون بدون شکست | ۱۳٫۸۲s درون runner؛ ۱۸٫۱s کل فرمان |

مجموعهٔ کامل در محیط مجازی پس از نصب Wheel و lock اجرا شد؛ آزمون‌های MCP SDK/STDIO، ۱۵ ابزار و سناریوهای synthetic از مجموعهٔ قبلی PR6 حفظ شدند. هیچ بانک زنده فراخوانی نشد. اجرای ویندوز بعد از تغییر G3 انجام نشد؛ گزارش CI تاریخی PR6 روی Windows Server 2025/Python 3.12.10، ۷۸ تست و ۳۰ زیرآزمون را PASS ثبت کرده است، اما آن run شامل ۵ آزمون تازهٔ G3 نیست.

## بازآزمون Windows پس از انتشار اولیه

GitHub Actions run `47505817204` روی commit `95414e56a420b78ef4585784bd6156f24ba361b5` نصب lock، `pip check`، نصب و verifier Wheel را با موفقیت گذراند؛ اجرای کامل pytest برابر **۸۱ موفق، ۲ ناموفق و ۳۰ زیرآزمون موفق** بود. هر دو شکست در آزمون‌های جدید G3 با `skill_hash_mismatch` رخ دادند. شکست دوم پیش از رسیدن به assertion مسیر شخصی، در همان کنترل هش متوقف شد؛ بنابراین شواهد، نقص regex مسیر را نشان نمی‌دهد.

علت محتمل با اطمینان بالا، تبدیل LF/CRLF در checkout ویندوز است: هش اسکیل روی بایت خام سنجیده می‌شود، اما `.gitattributes` برای فایل canonical قاعدهٔ پایان‌خط نداشت. لاگ بایت واقعی فایل checkout را ثبت نکرده؛ بنابراین انتساب قطعی به autocrlf انجام نمی‌شود. اصلاح محدود: قاعدهٔ `eol=lf` برای همان Skill و آزمون صریح وجود قاعده. پس از اصلاح، پیش‌پرواز محلی و **۶/۶** آزمون هدفمند Linux موفق‌اند؛ CI ویندوز جدید هنوز `NOT_RUN` است و تا موفقیت آن، کنترل Windows `FAIL` باقی می‌ماند.

### نتیجهٔ بازآزمون پس از اصلاح

- Windows Actions run `47506337602` روی commit `6d7c5dacaedd34f141576521ed9961008d7a66eb`: همهٔ ۸ مرحله موفق؛ **۸۴ آزمون و ۳۰ زیرآزمون موفق، صفر شکست**؛ زمان suite برابر ۱۴٫۶۲ ثانیه.
- checkout تمیز GitHub روی همان commit در محیط Linux: `git check-attr` برای Skill مقدار `text/eol=lf` را نشان داد؛ پیش‌پرواز PASS، هش v10 برابر مرجع، R4 برابر ۳۶/۳۶ و **۶/۶ آزمون هدفمند PASS**.
- مجموعهٔ کامل Linux با محیط مستقل و Wheel dev7: **۸۴ آزمون، ۳۰ زیرآزمون، صفر شکست/خطا/رد**؛ زمان runner برابر ۱۳٫۵۸۴ ثانیه و زمان دیواری فرمان ۱۴٫۶۸۴ ثانیه.

این شواهد، اصلاح عملی را در Windows و Linux تأیید می‌کنند؛ گزارش CI اول شکست‌ها و مبنای تشخیص را حفظ کرده است.
