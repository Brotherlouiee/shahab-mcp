# گزارش ساخت و اعتبارسنجی گراف MCP شهاب

- نسخه: Graphify CLI `0.9.125`؛ مسیر اجرا: `/home/agent/.cache/uv/archive-v0/MhQkD-O_Xt631ye9/bin/graphify`.
- ورودی‌ها: فقط دو سند کامل مجاز؛ هش و اندازهٔ دقیق ورودی و خروجی در `Graphify_MCP_Documents_Graph.manifest.json` ثبت شده‌اند.
- استخراج معنایی: گردش extraction-spec رسمی Graphify با مدل میزبان؛ backend API headless در این محیط در دسترس نبود (`OPENAI_API_KEY` موجود نبود). ساخت و خوشه‌بندی با کتابخانهٔ Graphify 0.9.125 انجام شد؛ سپس CLIهای `cluster-only` و `diagnose multigraph` اجرا شدند. از سند قبلی، خزش وب یا ورودی بیرونی استفاده نشد.
- فرمان‌های CLI:
  - `uv tool run --from 'graphifyy==0.9.125' graphify cluster-only <TEMP_CORPUS> --graph <TEMP_CORPUS>/graphify-out/graph.json --no-label --no-viz`
  - `uv tool run --from 'graphifyy==0.9.125' graphify diagnose multigraph --graph <TEMP_CORPUS>/graphify-out/graph.json --json`
- نتیجه: 56 گره، 76 پیوند، 1 ابرپیوند و 6 خوشه؛ هر 15 ابزار MCP گره مستقل دارند.
- کنترل ساختاری و معنایی: JSON معتبر؛ شناسه و پیوند تکراری، مقصد نامعتبر، گره منزوی، ارجاع بیرونی یا شماره خط نامعتبر پیدا نشد. ممیزی منبع‌به‌منبع انجام شد؛ ممنوعیت خزش و قید جاری HTTPS GET ناشناس نقض یا تضعیف نشده‌اند. شش رابطهٔ استنباطی با `INFERRED` مشخص شده‌اند.

## پرس‌وجوهای بازیابی با Graphify CLI

| پرس‌وجو | نتیجهٔ بازیابی‌شده | منبع |
|---|---|---|
| ممنوعیت خزش و دامنهٔ فقط‌خواندنی | `Absolute crawler ban`; `Current public read-only scope` | آموخته‌ها، خطوط 5 و 34–42 |
| کشف منبع بدون دنبال‌کردن خودکار پیوندها | `Direct access to identified resources` | آموخته‌ها، خطوط 5، 30، 35، 38، 41 |
| GET ناشناس، TLS و redirect | `TLS and redirect validation` | آموخته‌ها، خطوط 35، 46، 48، 54 |
| امنیت redirect و مقصد | `TLS and redirect validation`; `Raw source evidence and provenance` | آموخته‌ها، خطوط 46–56 |
| آزمون، شواهد و پذیرش | `Test layers and gap classification`; `Acceptance gates and evidence requirements` | آموخته‌ها، خطوط 142–184؛ راهنما، خطوط 111–143 و 152–164 |
| مرز Profile و Adapter | `Profile and Adapter ownership boundary`; `Four-layer architecture` | آموخته‌ها، خطوط 24، 90–112 |
| مهلت، بودجه و checkpoint | `Execution budget, deadline, and checkpoint`; `Acceptance gates and evidence requirements` | راهنما، خطوط 32–55 و 111–143 |
| خطاهای تاریخی و ضدالگوها | `Historical authentication and Write knowledge`; `Content completeness and soft-error checks` | آموخته‌ها، خطوط 49–56 و 115–132 |
| مترادف «ممنوعیت site scraping» | `Current owner policy: no crawler and GET-only` | راهنما، خطوط 5–7 |

همهٔ پرس‌وجوها با کد خروج صفر اجرا شدند و به گره‌های دارای ارجاع مستقیم به متن رسیدند. هش‌های فایل‌های خروجی در Manifest آمده‌اند.
