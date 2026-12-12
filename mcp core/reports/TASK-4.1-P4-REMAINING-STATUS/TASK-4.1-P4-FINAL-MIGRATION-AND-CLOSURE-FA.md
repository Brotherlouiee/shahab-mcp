# گزارش مهاجرت و خاتمهٔ نهایی بستهٔ چهارم شهاب

**شناسه:** `TASK-4.1-P4-FINAL-MIGRATION-AND-CLOSURE`
**تاریخ اجرا:** ۱۲ دسامبر ۲۰۲۶
**مخزن/PR:** `Brotherlouiee/shahab-mcp`، PR #15، شاخهٔ `evidence/task4-1-r4-status-scope-20261208` به `main`
**HEAD مبنا:** `be2ac74333ff8f3dac376806e506a08d120245c0`؛ checkout هنگام آغاز روی این HEAD نبود و ۳۳ commit عقب بود، با fast-forward بدون تغییر محلی به HEAD PR رسید.
**وضع PR در آغاز:** OPEN و draft؛ merge، tag و release انجام نشد.
**وضعیت این گزارش:** فنی جزئی؛ نتیجهٔ CI نهایی، انتشار config محیط و نشست اصلی تازه هنوز باید احراز شود.

## نتیجهٔ نسخه و حفاظت

Wheel پایدار موجود در HEAD همان artifact مانیفست است: `0.2.5`، ۵۶٬۱۸۰ بایت، SHA-256 برابر `4cd098be9cb949653ca207fe4e3f2345320b52ecab1fbd87f637a26b7e8ed391`. Wheel بازگشت `0.2.4` با SHA-256 `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db` و Wheel replay تاریخی `0.2.5.dev13` با SHA-256 `c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9` دست‌نخورده‌اند. manifest مرجع و metadata نامزد تغییر نکردند. `pyproject.toml`، سورس runtime، lockها، freezeها، oracle و گراف در این اصلاح تغییر نکردند.

هش اسکیل canonical در آغاز `b611d5d4a4b24ae99945ecb120ce894f0819803f897fdeafd2d752ac4a88dc94` و revision 13 بود. هیچ فایل محافظت‌شده‌ای برای سازگارکردن نتیجه تغییر داده نشد.

## تغییرات مصرف‌کننده

| مسیر | پیش از اصلاح | اصلاح / شاهد |
|---|---|---|
| `mcp core/scripts/verify_wheel.py` | Wheel پایدار انتخاب‌شده از `pyproject.toml` بود؛ SHA جاری پیش از نصب با manifest سنجیده نمی‌شد. | پیش از ساخت venv/نصب، هویت manifest، نام، نسخه، اندازه و SHA بایت‌های Wheel با helper مشترک سنجیده می‌شود. نصب ایزوله، metadata، dependencyها، RECORD، source و import حفظ شدند. اجرای واقعی: PASS، ۱۶ فایل source، runtime و metadata هر دو ۰.۲.۵. |
| `mcp core/scripts/run_20q_acceptance.py` | پیش‌فرض `core_version` Wheel هم‌نام را برمی‌گزید؛ فقط pin صریح plan بررسی می‌شد. | پیش‌فرض ۰.۲.۵ فقط Wheel manifest را می‌پذیرد؛ مسیر صریح ۰.۲.۵ افزون بر pin plan با manifest تطبیق می‌شود. مسیر تاریخی ۰.۲.۴ از مرجع قبلی باقی است. |
| `mcp core/scripts/current_wheel_manifest.py` | وجود نداشت. | helper مشترک fail-closed برای manifest، identity، filename، size و digest افزوده شد؛ خارج از runtime هسته است. |
| سه workflow فعال Core، acceptance و Package 3 | نصب با نام ثابت Wheel بدون preflight manifest انجام می‌شد. | preflight `verify_wheel.py` پیش از نصب/ساخت فعال افزوده شد؛ نصب dev13 در snapshot تاریخی Package 2 تغییر نکرد. |
| `mcp core/tests/test_skill_workflow.py` | تست پیش‌فرض جاری و drift manifest موجود نبود. | تست پیش‌فرض مانیفست و رد drift افزوده شد. |

ماتریس تفصیلی مصرف‌کنندگان فعال، تاریخی و rollback در `wheel-consumer-inventory.json` تکمیل/ارجاع شده است. عدد نسخه یا hashهای ثابت در تست‌ها و baselineهای تاریخی عمداً به‌عنوان oracle باقی مانده‌اند.

## مستندات عملیاتی

- `mcp core/STATE.md`: الحاقیهٔ تاریخ‌دار افزوده شد تا وضعیت snapshot قدیمی ۰.۲.۴ با وضعیت جاری ۰.۲.۵ اشتباه نشود؛ متن تاریخی حفظ شد.
- `mcp core/README.md`: دستور preflight manifest پیش از نصب Wheel اضافه شد؛ وضعیت نامزد، نه release، و rollback ۰.۲.۴ حفظ شد.
- در محیط `SHAHAB-MCP-DEVELOPMENT`، `ENVIRONMENT_SETUP_SCRIPT.sh` و `ENVIRONMENT_PREFLIGHT_SCRIPT.py` به candidate ۰.۲.۵، replay مستقل dev13 و revision/hash اسکیل ۱۳ به‌روز شدند. `ENVIRONMENT_CONFIGURATION.json` نیز در working copy همین هدف اصلاح شد. اسکریپت setup پس از اصلاح با exit 0 اجرا شد و هر دو `pip check` موفق بودند.
- preflight قدیمی محیط به‌صورت کامل PASS نشد: شواهد همان اجرا `evidence/p4-final-preflight.json` شامل PASS برای stable wheel، provenance نصب، lockها، pip check و آزمون‌های STDIO است، اما همچنین دو FAIL قدیمی/نامرتبط دارد: انتظار hash اسکیل revision 11 در ابتدای اجرای آن شمار ۳۷ اعلام‌شده در manifest R4 در برابر ۳۶ ردیف یکتا دارد؛ هر ۳۶ payload تأیید شد. این موارد به PASS تبدیل یا پنهان نشدند.

## آزمون‌های اجراشده روی محیط درست

محیط: `/workspace/SHAHAB-MCP-DEVELOPMENT/.venv-core/bin/python`، Python 3.12.14، MCP SDK 2.3.0، Core نصب‌شده 0.2.5؛ منشأ نصب `direct_url.json` به artifact محلی مانیفست اشاره می‌کند و SHA برابر مقدار مرجع است.

| فرمان/آزمون | نتیجه |
|---|---|
| `python mcp core/scripts/verify_wheel.py` | PASS؛ هویت manifest پیش از نصب، hash، source/metadata، RECORD و isolated import |
| `unittest test_skill_workflow` | PASS؛ ۱۳/۱۳، شامل اجرای واقعی Persian replay از STDIO، انتخاب manifest، pin تاریخی ۰.۲.۴ و رد drift |
| `unittest test_generator test_package3_template_reuse test_task041_selected_destination_stdio` | PASS؛ ۸/۸، شامل دو پروژهٔ مصنوعی مستقل با ۱۵ ابزار و مسیر مقصد انتخابی |
| `acceptance/test_stable_candidate_wheel.py` با envهای workflow | PASS؛ ۱/۱، فهرست ۱۵ ابزار و رد schema-invalid بدون dispatch |
| `pip check` در venv هدف | PASS؛ هیچ وابستگی شکسته‌ای گزارش نشد. `pywin32==312` در lock وابستگی شرطی Windows است و در Linux نصب نمی‌شود. |
| اجرای suite همانطور که از Python عمومی executor آغاز شد | پیش از اجراهای معتبر دو خطای import به‌علت SDK متفاوت ثبت شد؛ suite با interpreter قفل‌شدهٔ venv هدف مجدداً اجرا و موفق شد. |

شواهد آزمون‌ها در `closure-validation-results.json` و ledger این مأموریت ارجاع داده شده‌اند. بازساخت Wheel انجام نشد: تنها تغییرات مؤثر در مصرف‌کننده‌ها، اسناد و workflowها بودند؛ سورس runtime، pyproject، دادهٔ بسته‌بندی و lockهای Wheel نسبت به commit ساخت `c930c8d300b480203c3aa798ba95912b59d69bae` تغییر نکرده‌اند. دو ساخت مستقل و برابری hash پیشین مانیفست برقرار است.

## استقرار محیط و دوام

در venv موجود هدف، پیش از نصب Core برابر `0.2.5.dev13` با hash تاریخی بود. پس از بررسی lock و `pip check`، Wheel پایدار محلی مانیفست با `--no-deps --force-reinstall` نصب شد. پس از آن:

- `importlib.metadata.version('shahab-mcp-core')` برابر ۰.۲.۵؛ `mcp` برابر ۲.۳.۰؛
- archive hash و `direct_url.json` برابر manifest؛ import از venv هدف؛
- setup script تکرارپذیر با ref شاخهٔ PR15 و wheel manifest اجرا شد؛
- آزمون STDIO فارسی، generator و قرارداد ۱۵ ابزار از همان interpreter موفق شد.

`ENVIRONMENT_CONFIGURATION.json` و setup/preflight محلی نشان‌دهندهٔ working-copy پیکربندی‌اند. config draft ابزار Cloud برای `install_script` و `start_skill` با شناسهٔ `a2d9f859545cd7370ea3bc466ebe752984e86426c65c7cccbe994653e03f4ba0~cecfgdraft_960b13140d248198a9090299655cc667` ذخیره شد و `requires_publish=true` است. **انتشار پیکربندی Cloud و آزمون یک نشست تازهٔ اصلی هنوز تأیید نشده است.** این اجرا معادل دوام پس از restore/publish نیست. استقرار محیط در این گزارش `PASS_TEMP_RUNTIME` است، نه پذیرش کامل دوام. Wheelهای dev13 replay و ۰.۲.۴ rollback دست‌نخورده‌اند.

## ST-G4 و گیت‌ها

تصمیم مالک ثبت‌شده در گفتگو: «محدودیت احراز فعال‌سازی ST-G4 را به‌عنوان استثنای مستند، می پذیریم.» و «ادغام هم بعد از اصلاح همه این موارد انجام می شود.» وضعیت فنی `activation_status=NOT_EVALUATED` باقی می‌ماند؛ استثنا صرفاً اثر آن را بر تصمیم نهایی غیرمسدودکننده می‌داند. هیچ MCP Server پلاگین، activation bypass یا ادعای فنی PASS ساخته/ثبت نشد.

| گیت | وضعیت این نوبت |
|---|---|
| P4-G1 | PARTIAL؛ نصب و آزمون محلی stable انجام شد، انتشار config و نشست تازه در انتظار است. |
| P4-G2 | PASS پیشین حفظ؛ این نوبت منابع محافظت‌شده دست‌نخورده‌اند. |
| P4-G3 | PASS پیشین حفظ؛ گراف بازگشایی نشد؛ hash ورودی‌ها و خروجی‌ها در preflight با manifest تطبیق یافت. |
| P4-G4 | پذیرش ساختاری/رفتاری پیشین حفظ؛ activation همچنان NOT_EVALUATED، استثنای مالک مستقل. |
| P4-G5 | PARTIAL؛ stable acceptance و frozen replay در CI روی Linux/Windows موفق‌اند؛ crosswalk نهایی معیارها و تفکیک ST-G4 همچنان جداگانه ثبت شده است. |
| P4-G6 | PASS برای نسخهٔ جاری در Linux و Windows، همراه با Package 3، Acceptance harness و PowerShell 5.1/7؛ runهای 48950228677، 48950228886 و 48950228679. |
| P4-G7 | NOT_EVALUATED؛ تصمیم merge/release فقط با مالک است. PR draft باقی می‌ماند. |

## اقدام باقیمانده

1. CI سه workflow تغییریافته روی HEAD نهایی باید از GitHub با job/step و conclusion واقعی بازخوانی شود؛ تا آن زمان وضعیت آن PENDING است.
2. Cloud config باید در محیط تنظیمات بازبینی و publish شود؛ سپس نشست اصلی تازه و نسخهٔ default با همان preflight/STDIO احراز گردد. فایل محلی، setup موفق یا نشست فعلی جای آن را نمی‌گیرد.
3. گزارش، ماتریس current و project manifest پس از تعیین HEAD تحویل همگام شوند. پس از این‌ها وضعیت مناسب «آمادهٔ ممیزی و پذیرش نهایی مالک با استثنای مستند ST-G4» است؛ در حال حاضر این نتیجه هنوز صادر نمی‌شود.
