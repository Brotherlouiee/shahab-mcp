# Runbook عملیاتی محلی REA

## واقعیت فنی

ثبت Codex در `[LOCAL_IDENTITY_REDACTED]\.codex\config.toml` به Node و `rea.mjs` با مسیر مطلق اشاره دارد و Doctor آن را `aligned` می‌بیند. افزودن Node به PATH یا نصب دوباره لازم نیست. نبود فرمان `rea` روی PATH shell با ثبت MCP جداست.

## Preflight محلی

از Command Prompt اجرا کنید:

```cmd
.rea-f03\Start-REAEnvironment.cmd
.rea-f03\Test-REAEnvironment.cmd
```

`Start` مسیرهای لازم را بررسی و Doctor را اجرا می‌کند. `Test` یک فرایند مستقل MCP STDIO می‌سازد و وجود ابزار تحلیل JavaScript را در `tools/list` می‌سنجد. هر دو فقط env فرایند فرزند را تنظیم می‌کنند و تنظیم پایدار یا PATH کاربر/سیستم را تغییر نمی‌دهند.

این دو آزمون سلامت سرور محلی‌اند؛ حضور ابزار در کاتالوگ Codex جاری را اثبات نمی‌کنند. در اجرای این مأموریت، اجرای PS1 محلی با policy دستگاه مسدود شد؛ هیچ policy یا کنترل امنیتی تغییر نکرد.

## اگر REA در Codex دیده نمی‌شود

1. ابتدا `rea doctor --client codex --json` را از `Start-REAEnvironment.cmd` بررسی کنید؛ setup را بی‌هدف تکرار نکنید.
2. اگر ثبت `aligned` است ولی ابزار در کاتالوگ نیست، Codex را به‌صورت عادی ببندید و دوباره باز کنید. process میزبان را از agent اجباری terminate نکنید.
3. در نشست جدید، tools/list و `binary_session` را ثبت کنید. اگر خانوادهٔ `session` از scope حذف شده باشد، پیش از تغییر scope، فهرست کامل فعلی و backup لازم است؛ `--tool-families=session` به‌تنهایی ممکن است سایر خانواده‌های ابزار را حذف کند.
4. معیار دو نشست تازه، مستقل است. نتیجه باید در `SESSION_COMPARISON.csv` ثبت شود.

## اجرای مرورگر عمومی

تحلیل زندهٔ سایت تنها بعد از اثبات gate پیش‌ارسال اجرا شود: allowlist دقیق origin، محدودکردن روش‌ها به GET/HEAD، بررسی هر redirect، کنترل popup/iframe/subresource/WebSocket، توقف درخواست خارج scope، و ثبت خروجی شبکه. خطای socket فعلی را با خاموش‌کردن TLS یا دورزدن فایروال حل نکنید.

## قاعدهٔ نتیجه

`registration aligned`, `local server reachable`, `tool exposed in client`, و `analysis completed` چهار وضعیت جدا هستند. هیچ‌یک به‌تنهایی دیگری را ثابت نمی‌کند.
