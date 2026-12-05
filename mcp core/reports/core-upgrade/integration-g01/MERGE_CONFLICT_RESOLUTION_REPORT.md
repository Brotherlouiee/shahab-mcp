# گزارش تعارض و تاریخچه ادغام

- PR2 نسبت به `main` فقط فایل‌های گزارش/شواهد زیر `Gardeshgari-MCP/reports/rea-source-analysis/` را اضافه می‌کرد. پیش از ادغام، ۶ رخداد مسیر محلی پالایش شد؛ کنترل `merge-tree` بدون تعارض بود و PR2 با merge commit معمولی در `main` ثبت شد.
- PR5 نسبت به PR4 تغییر مسیر اسکیل، Manifest و بسته R4 را اضافه کرد. پیش از merge، هش Skill و ۳۶ فایل Manifest کنترل شد. merge commit عادی `e7f8675…` ساخته شد.
- پس از ادغام PR5، PR6 ابتدا با وضعیت جدید شاخه مقصد همگام شد. `git merge-tree` و ادغام `ort` تعارض متنی نشان ندادند؛ تغییر مشترک `PROJECT_FILE_MANIFEST.csv` بدون حذف ردیف حل شد. merge commit همگام‌سازی PR6، دو والد PR6 قدیمی و PR4 جدید را حفظ می‌کند.
- PR6 در PR4 ادغام شد؛ ۱۸ مسیر تغییرکردهٔ آن از شاخهٔ واقعی GitHub خوانده شد و هر ۱۸ SHA blob با checkout یکسان بود.
- سپس `main` پس از PR2 با merge غیرمخرب به PR4 وارد شد؛ ۲۶ مسیر PR2 اضافه شدند و تعارضی نبود.
- هیچ PR یا شاخه force-push/rebase مخرب نشد؛ PR4 در main ادغام نشد. شناسه‌های commit در `PR_INTEGRATION_REGISTER.json` ثبت شده‌اند.
