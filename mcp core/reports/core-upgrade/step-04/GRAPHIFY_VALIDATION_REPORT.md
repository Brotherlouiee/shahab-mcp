# اعتبارسنجی Graphify

- CLI واقعی: `graphify 0.9.125` (از نصب `uv tool run --from graphifyy graphify`). فرمان با `graphify extract --help` احراز شد.
- ورودی staging فقط دو سند مادر؛ `extract --backend openai --out ...` اجرا شد و پس از اسکن ۲ سند با خطای واقعی خاتمه یافت: `backend 'openai' requires OPENAI_API_KEY to be set`.
- کلیدهای موجود فقط با بررسی نام متغیرها کنترل شدند؛ هیچ secret خوانده یا چاپ نشد. credential لازم و CLI/مدل محلی جایگزین موجود نبود.
- گراف قبلی و Manifest آن دست‌نخورده ماندند. هش‌های مورد انتظار تاریخی دیگر هش فعلی اسناد نیستند؛ خروجی دستی یا بازتولید صوری ساخته نشد. lookup معنایی بر گراف جدید اجرا نشد.
- نتیجه: BLOCKED؛ برای تکمیل لازم است محیط مجاز دارای backend/credential اجراکننده Graphify فراهم شود، سپس فقط دو سند مادر پردازش و JSON/Markdown/Manifest و lookup معنایی بررسی شوند.
