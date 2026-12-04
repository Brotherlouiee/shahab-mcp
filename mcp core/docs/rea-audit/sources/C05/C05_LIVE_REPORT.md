PARTIAL — LIVE NETWORK RESTORED; C05 GAPS REMAIN

# گزارش پذیرش زنده C05 — بانک گردشگری

**وضعیت کلی: BLOCKED.** هیچ Bank MCP اجرا یا فراخوانی نشد و هیچ تماس زنده با دامنه بانک انجام نگرفت. این بسته نتیجه آزمون زنده یا PASS_LIVE نیست.

## نسخه و محیط

- مخزن: Brotherlouiee/shahab-mcp.
- PR4 Core: شاخه mission/core-upgrade-c01-c09، HEAD d8cb89b1009617800aa2886fa545370b8a12aad1. Wheel نسخه 0.2.5.dev6 دریافت شد؛ SHA-256 برابر 22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3 و با مقدار مورد انتظار برابر است. Wheel نصب یا import نشد.
- PR3 گردشگری: شاخه mission/gardeshgari-independent-remediation، HEAD 9deeb027413c101370dd2460f5f7a26477cc1438، نسخه پروژه 0.1.0. pin اولیه Core برابر 0.2.4 است؛ فقط در کپی موقت pyproject به 0.2.5.dev6 تغییر کرد.
- Python 3.12.10 بود؛ در Python سراسری mcp/httpx/bs4 قابل import نبودند. venv مستقل ساخته شد، اما دو نصب محدود، یکی از index پیش‌فرض و دیگری از PyPI رسمی، برای mcp==2.3.0 پاسخ «No matching distribution» دادند. علت پایین‌دستی دقیق مشخص نیست. هیچ نصب دیگری انجام نشد.

## قرارداد و ایمنی (بازبینی ایستا)

Schema واقعی Core در PR4 برای tb_digital_systems پارامترهای اختیاری platform، query و service_id دارد. Runner پروژه گردشگری ۱۵ ابزار را انتظار دارد، ولی tools/list از سرور اجرا نشد.

کد Core از TLS معتبر، GET-only، allowlist دقیق HTTPS و redirect دستی با اعتبارسنجی هر hop استفاده می‌کند. Profile timeout درخواست ۱۲s، connect پنج ثانیه، سقف پاسخ ۴MB و حداکثر چهار redirect دارد؛ SourceClient یک retry برای 502/503/504 دارد. کد digital_systems مقصد لینک‌ها را خودکار واکشی نمی‌کند و destination_fetched=false می‌گذارد. این شواهد static هستند؛ egress runtime در این اجرا اثبات نشد.

Profile در PR3 دو route رسمی دیجیتال دارد، اما قاعده صریح banking.digital_system_rules ندارد. اثر آن بر خروجی زنده تأیید نشده؛ نبود نتیجه را به نبود خدمت در بانک نسبت نمی‌دهیم. هیچ JavaScript، مقصد خارجی، login، POST یا عملیات بانکی اجرا نشد.

## ماتریس L01–L10

| گیت | وضعیت | نتیجه |
|---|---|---|
| L01 — اجرای STDIO، tools/list و ۱۵ schema | BLOCKED | SDK mcp==2.3.0 حل نشد؛ سرور اجرا نشد. |
| L02 — tb_digital_systems بدون فیلتر | BLOCKED | فراخوانی واقعی صفر؛ منبع تازه و پاسخ MCP نداریم. |
| L03 — همراه‌بانک | NOT_RUN | ابزار/پاسخ زنده در دسترس نبود. |
| L04 — چک صیادی/خدمت عمومی دیگر | NOT_RUN | جست‌وجوی زنده انجام نشد. |
| L05 — رابطه خدمت و سامانه | NOT_RUN | IDهای همان اجرا وجود ندارد؛ رابطه جعل نشد. |
| L06 — سطح شواهد و جلوگیری از ارتقای ادعا | NOT_RUN | قرارداد ایستا دیده شد؛ خروجی runtime برای امتیازدهی نیست. |
| L07 — GET مستقل مقصد | NOT_RUN | مقصد زنده‌ای از منبع رسمی دریافت نشد؛ هیچ مقصدی حدس/واکشی نشد. |
| L08 — عبارت ناموجود و کنترل منفی | NOT_RUN | MCP اجرا نشد. |
| L09 — اثبات نبود درخواست غیرمجاز | UNVERIFIED | کد مقصد را خودکار fetch نمی‌کند؛ capture شبکه اجرای جاری موجود نیست. |
| L10 — restart و تکرار call | NOT_RUN | سرور یا call اولیه وجود نداشت. |

## شمارش، زمان و محدودیت

- تماس MCP بانکی واقعی: ۰؛ تماس زنده اثبات‌شده با بانک: ۰؛ GET مستقل مقصد: ۰.
- از ۱۰ گیت: موفق ۰، ناموفق آزمون ۰، ناقص ۳ (دو BLOCKED و یک UNVERIFIED)، اجرا‌نشده ۷. دو خطای pip مانع محیط‌اند، نه assertion شکست‌خورده C05.
- زمان monotonic ثبت‌شده تا پیش از بسته‌بندی: 1736.320 ثانیه (۲۸ دقیقه و ۵۶.۳۲۰ ثانیه)؛ سقف ۲۰ دقیقه ۵۳۶.۳۲۰ ثانیه رد شده بود. UTC شروع و زمان نهایی پس از seal دقیق ثبت نشده‌اند؛ زمان کل نهایی از مقدار ثبت‌شده بیشتر است.
- آرشیو R3 و سند مرتبط با شکست نصب پس از خطا read-only بررسی شدند؛ راهکار موفق مستند برای SDK mcp==2.3.0 پیدا نشد. جزئیات در evidence/rea_reference_review.md است.

**هیچ سورس/پروفایل GitHub، شاخه یا PR تغییر نکرد؛ commit/push/merge انجام نشد.**

## Continuation checkpoint ? 2026-12-04

A validated isolated Python 3.12.10 environment was recovered from the archived Tourism project (system site packages disabled; MCP SDK 2.3.0). The exact local Core wheel 0.2.5.dev6 was installed offline into the permitted C05 runtime vendor directory; its SHA-256 matches the expected wheel. No PR files were fetched again and the archived environment was not modified.

A real MCP SDK/STDIO session initialized successfully. `tools/list` returned 15 tools, including `tb_digital_systems`. One real call to `tb_digital_systems` returned a tool-level `blocked` response. Both configured official source URLs were reported as `network_unavailable`, with null HTTP status and `freshness=offline`. Therefore: one MCP tool call, zero verified live bank contacts, and no fresh live bank data. This is a successful transport/tool invocation but not a live-data acceptance pass.

Raw structured evidence: `evidence/first_mcp_call.json`.


## Network recovery and C05 continuation

REA-AUDIT T08 and the Core lessons/playbook were checked before the network retry. T08 documents that WinError 10013 occurs before HTTP, that sandbox proxy state can differ from the signed-in user, and that the previously successful pattern was a per-process proxy bridge in an approved signed-in-user execution.

In the restricted context, DNS resolved `www.tourismbank.ir` to `185.31.126.93`, while direct TCP and HTTPX GET failed with WinError 10013 before TLS. The context was `[LOCAL_IDENTITY_REDACTED]`, had no HTTP proxy environment, no HKCU user proxy and WinHTTP direct mode. In the approved signed-in-user context, the T08 proxy bridge supplied the existing proxy only to the child process; both exact HTTPS GETs returned 200 with verification enabled. No permanent proxy, firewall, ACL or TLS setting changed. The enforcing sandbox/firewall component for the original denial is not identified beyond the socket permission denial.

The same MCP STDIO runtime was then used. It exposed 15 tools. `tb_digital_systems` fetched both configured official pages live (HTTP 200) and returned 83 unverified links but zero identified systems. `platform=mobile` is unsupported by the current Profile. `tb_services` and a same-run `tb_service_details` lookup returned live results, but no service-to-system relation was asserted. A correctly Unicode-encoded `?? ?????` search and a negative query returned `not_found` from cached content. An observed same-host short link returned 302; its redirect was not followed. After process restart, `tb_digital_systems` returned two fresh HTTP 200 source records.

C05 remains PARTIAL: public connectivity and actual MCP execution work in the approved proxy context, but digital-system classification and service/system linkage are unconfigured/unverified; cache-based search results do not prove live absence; no complete process-level egress capture was obtained. Detailed evidence: `evidence/network_recovery_and_live_matrix.json`.
