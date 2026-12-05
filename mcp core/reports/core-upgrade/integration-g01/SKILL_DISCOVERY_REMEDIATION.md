# اصلاح کشف پروژه‌ای Skill

## یافته و مبنا

Skill v10 در `mcp core/.agents/skills/` قرار داشت؛ این مسیر برای checkout مخزن از ریشه، مسیر استاندارد پروژه‌ای Codex نیست. مستندات رسمی Codex محل Skill پروژه را `.agents/skills/` معرفی می‌کند: https://developers.openai.com/api/reference/cli .

## راهکار اجراشده

- فایل مرجع با `git mv` به `.agents/skills/bank-mcp-builder/SKILL.md` منتقل شد؛ symlink یا نسخهٔ محتوایی دوم ساخته نشد.
- هش بایت فایل بعد از انتقال `96490663041e9f57a345c4d3014f8e59459819b4f1a88494d7b52d1491af2cc6` است؛ با هش مرجع Skill v10 برابر است.
- README و AGENTS ریشه، README و STATE هسته، و تولیدکنندهٔ Manifest با مسیر ریشه هماهنگ شدند. Manifest هسته مسیر نسبی `../.agents/...` را ثبت می‌کند.
- `scripts/validate_skill_discovery.py` به‌همراه تست‌ها اضافه شد. پیش‌پرواز یکتایی نام Skill، مسیر استاندارد، نبود نسخه قدیمی/symlink، نسخه، هش، مسیرهای machine-specific، دسترسی و ۳۶ هش payload دانش R4، و ردیف Manifest هسته را کنترل می‌کند.
- پنج سناریوی unittest شامل checkout معتبر، Skill غایب، نسخه تکراری، نسخه/هش اشتباه، مسیر قدیمی، مسیر machine-specific و فقدان R4 اجرا شدند؛ ۵ تست PASS.
- همان پیش‌پرواز در fixture تمیز مستقل از checkout توسعه موفق شد؛ این شاهد معادل checkout تمیز GitHub نیست. پس از انتشار، checkout مستقل GitHub در commit `151e984adc433135b5569c5192c4d01e6f8eff47` ساخته شد؛ وضعیت Git آن پاک بود، پیش‌پرواز PASS و هر پنج آزمون PASS شدند.

## حد اثبات

این نتایج کشف ساختاری و پیش‌پرواز را ثابت می‌کنند. نشست جاری بعد از تغییر مسیر دوباره آغاز نشد و ابزار این محیط امکان مشاهدهٔ فهرست Skills بارگذاری‌شده توسط عامل Codex را نمی‌دهد؛ بنابراین «فعال‌شدن واقعی خودکار توسط عامل» `NOT_VERIFIED` است. این مورد در ماتریس پذیرش به‌عنوان شاهد مستقل باقی می‌ماند.

## اختلاف پایان‌خط در Windows CI

در Actions run `47505817204` ویندوز، دو آزمون G3 به `skill_hash_mismatch` رسیدند؛ آزمون machine-specific path پیش از رسیدن به بررسی مسیر با همان guard متوقف شد. فایل `.gitattributes` قبلاً برای Skill canonical قاعده پایان‌خط نداشت. علت محتمل تبدیل خودکار LF/CRLF است، اما بایت checkout در log موجود نیست. قاعدهٔ صریح `eol=lf` برای همان Skill اضافه شد و validator اکنون وجود آن را کنترل می‌کند. آزمون محلی Linux: پیش‌پرواز PASS و ۶/۶ آزمون PASS. CI ویندوز پس از اصلاح هنوز اجرا نشده است.

## بازآزمون Windows و Linux

پس از افزودن قاعدهٔ LF، checkout تمیز GitHub در commit `6d7c5dacaedd34f141576521ed9961008d7a66eb` مقدار `text/eol=lf` را نشان داد؛ پیش‌پرواز و ۶/۶ آزمون هدفمند PASS شدند. Windows Actions run `47506337602` تمام مراحل و ۸۴ آزمون/۳۰ زیرآزمون را PASS کرد. مجموعهٔ کامل Linux نیز ۸۴ آزمون و ۳۰ زیرآزمون را بدون شکست گذراند. بنابراین کنترل بازگشت Windows موفق است؛ نشست تازهٔ Codex برای مشاهدهٔ activation خودکار هنوز خارج از دید این اجراست.
