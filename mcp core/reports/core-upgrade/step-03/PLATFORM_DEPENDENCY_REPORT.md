# سازگاری وابستگی پلتفرم — C09

## تغییر

قفل قبلی `pywin32==312` را بی‌شرط نصب می‌کرد و resolver لینوکس آن را رد می‌کرد. اکنون همان نسخه با marker استاندارد `pywin32==312; sys_platform == "win32"` حفظ شده است. نسخهٔ pin ارتقا، حذف یا تغییر نکرده است. parser قفل در `verify_generated_project.py` اکنون pinهای دقیق و marker پلتفرم را می‌خواند و روی Linux مورد Windows را از تطبیق نصب‌شده مستثنا می‌کند.

## شواهد Linux

- Python: `3.12.16`، Linux x86_64.
- ساخت venv تازه و نصب کل `requirements.lock`: موفق؛ pip پیام داد marker پکیج pywin32 با Linux منطبق نیست.
- Wheel نامزد جداگانهٔ `0.2.5.dev3` نصب شد؛ import version/path: `0.2.5.dev3` از venv مستقل.
- `pip check`: `No broken requirements found`؛ اختلاف قفل: صفر.
- آزمون کامل Wheel نصب‌شده: ۷۰ موفق، صفر ناموفق، صفر skip.
- اسکریپت پذیرش، پروژهٔ بانک مصنوعی را از مسیر core دارای فاصله اجرا کرد؛ Wheel بانک را در venv مجزای Linux نصب کرد؛ MCP SDK/STDIO، ۱۵ ابزار، نصب در مسیر دارای فاصله، و import با `python -I` موفق شدند. آزمون جداگانهٔ مسیر نسبی با فاصله نیز ساخت Wheel، نصب و import ایزوله را گذراند.

## محدودیت قطعی

این اجرا میزبان Linux داشت؛ PowerShell، `cmd.exe` و mount ویندوزی در دسترس نبود. cross-platform resolver یا marker جای نصب واقعی ویندوز نیست. بنابراین تطبیق اجرای Windows، نصب واقعی pywin32 و اجرای SDK روی Windows هنوز تأیید نشده و معیار C09 در وضعیت `PARTIAL` است.

## حفظ مرجع

Wheel پایدار `0.2.4` دست‌نخورده ماند: SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`. Wheel آزمایشی این گام نسخهٔ متمایز `0.2.5.dev3` دارد و جایگزین Wheel پایدار نیست.
