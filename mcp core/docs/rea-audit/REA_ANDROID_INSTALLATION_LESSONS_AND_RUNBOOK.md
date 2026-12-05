# دستورالعمل قابل بازتولید نصب و استقرار REA

این بخش برای نصب در محیط‌های دیگر است. بخش پس از آن تجربهٔ یک نصب مشخص روی Windows را حفظ می‌کند. مسیرها، نسخه‌ها، پورت‌ها و نتایج آن دستگاه را به محیط جدید تعمیم ندهید. این راهنما بر اساس بسته و مهارت محلی REA نسخهٔ 7.0.0 تهیه شده؛ پیش از اجرای نصب در آینده، مستندات و `package.json` **همان نسخهٔ انتخاب‌شده** را بخوانید، زیرا وابستگی‌ها و فرمان‌ها ممکن است تغییر کنند. مثال‌ها قرارداد ثابت همهٔ نسخه‌ها نیستند.

## ۱. تعریف نتیجه و انتخاب دامنه

ابتدا هدف را بنویسید: تحلیل فایل محلی، وب زنده، APK ایستا، Android پویا یا iOS. برای هرکدام یک نمونهٔ مجاز و یک نتیجهٔ قابل مشاهده تعریف کنید. نصب REA، ثبت MCP، آماده بودن provider، و موفقیت تحلیل یک هدف چهار معیار مستقل‌اند. فقط ابزارهای لازم برای دامنهٔ انتخاب‌شده را نصب کنید؛ Frida، emulator، Android CLI، Ghidra و ابزارهای iOS پیش‌نیاز همگانی REA نیستند.

| هدف | پیش‌نیاز اضافی | آزمون پذیرش محدود |
|---|---|---|
| اتصال REA به Codex | Node/npm سازگار، بسته REA و ثبت MCP | ابزارها در نشست جدید ظاهر شوند و یک فراخوانی read-only پاسخ دهد. |
| وب زنده | مرورگر سازگار با CDP، صفحهٔ مجاز و endpoint فعال | target را فهرست و همان صفحه را inspect کنید؛ port/session را ثبت کنید. |
| APK ایستا | JDK کامل 17 یا بالاتر و headless JADX MCP JAR سازگار؛ برای decode منابع، ابزار مناسب مانند Apktool در صورت نیاز | روی APK آزمایشی مجاز، package/manifest واقعی برگردد؛ SHA و پوشش ثبت شود. Emulator لازم نیست. |
| Android پویا | Android SDK، ADB، دستگاه مجاز یا emulator؛ برای سناریوی Appium، سرور و driver سازگار | دستگاه online، boot کامل و یک سناریوی کنترل‌شده شامل مشاهده، تعامل و نتیجهٔ مستقل. |
| iOS | macOS، Xcode و ابزارهای متناسب با هدف | به‌طور جداگانه در میزبان واجد شرایط آزمون شود؛ Windows جایگزین آن نیست. |

## ۲. پیش‌بررسی قبل از نصب

1. سیستم‌عامل، معماری، حساب واقعی، `whoami`، مسیر پروفایل و مرز sandbox را ثبت کنید. روی Windows، HKCU حساب sandbox را با HKCU کاربر واقعی یکی نگیرید. روی macOS/Linux هویت کاربر و محیط اجرایی ابزار را جدا بررسی کنید.
2. فضای آزاد محل بسته‌ها، SDK و دادهٔ emulator را با اندازهٔ رسمی دانلود **و** فضای استخراج و userdata مقایسه کنید. قبل از انتخاب مسیر نصب، محل SDK و AVD را مشخص کنید.
3. نسخه‌های موجود Node، npm، Java، مرورگر و SDK را بخوانید. برای بستهٔ محلی `rea-agents` نسخهٔ 7.0.0 شرط Node برابر `^22.23.4 || ^24.22.1 || >=26.12.1` است؛ این شرط فقط برای آن نسخه است. نسخهٔ جدیدتر REA را از `package.json` خودش بررسی کنید.
4. وضعیت اینترنت، پراکسی سیستم/مرورگر و محدودیت sandbox را با یک درخواست هدفمند به منبع رسمی بررسی کنید. نشانی پراکسی، credential، token یا دادهٔ خصوصی را در لاگ ذخیره نکنید. TLS و کنترل‌های دسترسی باید فعال بمانند.
5. پوشهٔ نصب مورد اعتماد و مستقل از پروژهٔ هدف انتخاب کنید؛ وجود نصب و ثبت قبلی، نسخه، محل runtime و مالک ثبت را بررسی کنید. از بازنصب ابزار سالم خودداری کنید.
6. برای هر فرمان، زمان، هویت، exit code، مقصد، نسخه، retry و مسیر لاگ را ثبت کنید. پیش از نصب سقف زمان و شرایط توقف را مشخص کنید.

## ۳. دریافت و نصب REA و ثبت MCP

- از مخزن رسمی `https://github.com/morluto/rea` و مستندات همراه نسخهٔ بسته استفاده کنید. پیش از دریافت، مجوز استفاده و تغییر مسیر نصب را بررسی کنید. از محیط مورد اعتماد و خارج از پروژهٔ مورد تحلیل کار کنید.
- بستهٔ محلی بررسی‌شده روش `npx rea-agents setup` را برای setup تعاملی، و `npm install --global rea-agents` را برای CLI دائمی مستند کرده است. در کار قابل تکرار نسخهٔ انتخابی و منبع بسته را ثبت و در صورت امکان pin کنید؛ `latest` در زمان‌های مختلف یکسان نیست. نصب سراسری فقط در صورت نیاز به فرمان دائمی انجام شود.
- روش مالک ثبت را انتخاب کنید: plugin خود client یا setup متعلق به REA. اگر plugin مسئول ثبت است، صرف مشاهدهٔ `missing` در doctor دلیل اجرای setup دوم نیست. نصب skill به‌تنهایی MCP server یا providerها را نصب نمی‌کند و ابزار جدیدی به نشست در حال اجرا اضافه نمی‌کند.
- در setup متعلق به REA، ابتدا طرح و تغییرات را ببینید. پس از اینکه دامنهٔ نوشتن و جایگزینی skill مطابق درخواست کاربر مشخص و مجاز بود، همان طرح را اعمال کنید:

```powershell
rea doctor --client codex --json
rea setup --client codex --dry-run --json
rea setup --client codex --yes
```

این مثال‌ها فرض می‌کنند `rea` برای همان نسخه در PATH وجود دارد؛ در غیر این صورت از مسیر اجرایی همان نصب یا روش بستهٔ رسمی همان نسخه استفاده کنید. مسیرهای config، backup و skill را پیش از اعمال بررسی کنید. setup به‌طور خودکار Node، Java، JADX یا سایر engineها را نصب نمی‌کند. برای کلاینت فاقد پشتیبانی setup، طبق مستندات همان کلاینت ثبت دستی stdio با runtime و entry script مطلقِ نصب‌شده انجام شود. از قرار دادن کلید یا رمز در config خودداری کنید.
- کلاینت را reconnect/restart کنید، سپس فهرست ابزارها و schema واقعی **همان نشست** را بررسی کنید. یک `binary_session` یا health call خواندنی، ثبت و پاسخ MCP را ثابت می‌کند؛ `rea doctor` به‌تنهایی موفقیت فراخوانی ابزار را ثابت نمی‌کند. زمان، نسخه، مسیر server، تعداد ابزار و error را ثبت کنید.

## ۳.۱. تثبیت runtime و دسترسی Windows (F01/F01B)

- نسخه واقعی Node در PATH و runtime ثبت‌شده MCP را جدا بخوانید. در نمونه 7.0.0، Node بسته‌بندی‌شده 22.23.5 سازگار و Node در PATH با نسخه 22.23.3 ناسازگار بود. مسیر مطلق runtime و entry point را در ثبت MCP بررسی کنید؛ نسخه را از package.json همان release استخراج کنید.
- خطای `Windows native self-test failed: Open Windows path component [[LOCAL_IDENTITY_REDACTED]] (Win32 5): Access is denied` پیش از parse رخ داد؛ inventory سه فایل و صفر parse نشانه موفقیت نیست. در سورس tag 7.0.0، WindowsNativeLoader پس از load، inspect self-test را اجرا می‌کند و filesystem.cc مؤلفه‌های مسیر را با READ_CONTROL و FILE_READ_ATTRIBUTES و برای دایرکتوری FILE_LIST_DIRECTORY باز می‌کند. این قرینه برای بررسی مجوز مسیر است، نه اثبات ACL خاص یا آنتی‌ویروس.
- مسیر کوتاه/بلند، هویت و SID، TEMP/TMP، مجوز مؤلفه‌های مسیر و تفاوت CLI و MCP را بررسی کنید. فضای مستقل و مجاز روی فایل‌سیستم محلی بسازید؛ در نمونه E:\REA-LAB و temp آن. تغییر TEMP/TMP به‌تنهایی کافی نبود؛ دسترسی محدود همان lab نیز فراهم شد. جزئیات دقیق ACL در شواهد دریافتی نیست؛ فرمان grant عمومی تجویز نمی‌شود. تغییرات محدود، قابل بازگشت و با مجوز مالک باشند.
- TEMP/TMP را برای فرایند و در محیط per-server ثبت MCP تنظیم کنید؛ تنظیم global یا HKCU حساب دیگر جایگزین نیست. کلاینت را کاملاً بازراه‌اندازی کنید و PID/runtime جدید و محیط مؤثر را بررسی کنید. doctor سالم و STDIO مستقیم به معنی ابزار قابل استفاده در نشست جاری نیست.
- fixture سه‌فایلی JS با توابع معلوم بسازید. inventory، parsed، parse_failures و توابع مورد انتظار را جدا ثبت کنید. در نمونه CLI و STDIO هرکدام سه بار موفق و سپس فراخوانی واقعی Codex با 3 parsed، صفر failure و getQuote/quote/addTax موفق شد. شواهد واقعی MCP و Evidence ID را ذخیره کنید. health probe وابسته به ADB را برای پذیرش JS الزامی نکنید.
- doctor کامل ممکن است به دلیل provider اختیاری یا ثبت Copilot ناسالم باشد؛ خطاها را بر اساس دامنه دسته‌بندی کنید. از بازنصب REA/Java یا تغییر سورس بدون شاهد و مجوز پرهیز کنید.

## ۳.۲. تثبیت مرورگر و CDP (F02/F02B)

1. fixture محلی مجاز شامل HTML، JS، کلیک، تغییر DOM، GET/JSON و خطای کنترل‌شده بسازید. مرورگر اختصاصی با پروفایل تازه، temp مجاز و sandbox روشن استفاده شود؛ پروفایل شخصی کاربر استفاده نشود.
2. Launch (مرورگر متعلق به REA) و Connect (مرورگر خارجی) مستقل‌اند. در Launch مسیر executable و قرارداد واقعی سناریو را از نسخه نصب‌شده استخراج کنید. validate فقط schema را می‌سنجد. در Connect endpoint HTTP loopback و target ID زنده لازم است؛ Chrome جدید ممکن است برای پروفایل پیش‌فرض CDP را محدود کند. از پروفایل مستقل استفاده کنید؛ WebSocket-only discovery جایگزین HTTP برای همه ابزارها نیست.
3. نمونه پیکربندی موفق Windows: Chrome 158.0.8127.107، Node 22.23.5، REA 7.0.0، TEMP/TMP و پروفایل آزمایشی در E:\REA-LAB\temp، CDP روی 127.0.0.1:9337. این مقادیر نمونه‌اند؛ مسیر مجاز و پورت آزاد میزبان جدید را انتخاب کنید. از `--remote-debugging-address=127.0.0.1`، `--remote-debugging-port=<port>` و `--user-data-dir=<isolated-profile>` با executable معتبر استفاده کنید؛ binding واقعی را بررسی کنید و هیچ پورت عمومی باز نکنید. sandbox مرورگر روشن بماند. فرمان دقیق اجرای موفق F02B در فایل‌های فعلی موجود نیست.
4. ابتدا زنده‌بودن process و پاسخ `/json/version` و `/json/list` را بررسی کنید؛ سپس `list_browser_targets` و `capture_browser_scenario` در Connect با همان endpoint/target. کلیک، DOM و پاسخ API را با fixture تطبیق دهید؛ مرورگر خارجی باید پس از disconnect زنده بماند. فقط فرایند و پروفایل آزمایشی متعلق به خود را پاک کنید.
5. اگر GPU child با `0xC0000022` (Access denied) یا GPU cache با خطای اشتراک‌گذاری شکست خورد، نبود listener را با خرابی REA اشتباه نگیرید. ابتدا temp و پروفایل مجاز و تازه را امتحان کنید. در F02B انتقال هم‌زمان هر دو به lab موفق شد؛ عامل دقیق جدا نشده است. در صورت تکرار، یک متغیر در هر آزمون و مقایسه اجرای مجاز در حساب عادی و sandbox؛ Process Monitor در صورت دسترسی مجاز برای تشخیص عملیات ردشده. `--disable-gpu` در F02 مؤثر نبود. غیرفعال‌کردن sandbox/GPU sandbox، Administrator، تغییر ACL سراسری یا رجیستری راهکار پیش‌فرض نیست.
6. ابزارهای passive (inspect_web_page، analyze_web_bundle، observe_web_session، discover_webmcp_tools، capture_web_screenshot) را با target معتبر و داده مناسب جدا بسنجید. در F02/F02B هنوز تأیید نشده بودند؛ F02C سه ابزار inspect/bundle/screenshot را تأیید کرد؛ observe و WebMCP مثبت همچنان بازند. برای مقایسه capture نام واقعی `compare_web_captures` در بسته نصب‌شده بود؛ changed یا incomplete events به معنی برابری نیست. ثبت ۱۳ رویداد Connect پوشش کامل را ثابت نمی‌کند.
7. در نسخه رسمی 7.0.0 اصلاح `noDefaults: true` در PlaywrightScenarioBrowser وجود دارد و طبق F02 در dist نصب‌شده نیز دیده شد. مسئله #7167 و #3752 به attach/cleanup مربوط‌اند؛ #8312 گزارش timeout پس از discovery است و علت قطعی ندارد. نسخه و قرارداد را قبل از تغییر بررسی کنید. CLI Launch در F02 در ۲۰ ثانیه timeout شد، ولی MCP Launch سه بار موفق بود؛ اختلاف محیط/مهلت هنوز حل نشده است.
8. برای پذیرش کامل، CLI و MCP واقعی، Launch/Connect تکرارپذیر، passive، cleanup و کیفیت Evidence را جدا ثبت کنید. F02C اجرا شد و F02D نیز با محدودیت‌های ثبت‌شده پایان یافت؛ بخش ۳.۳ را ببینید. هیچ‌یک از fixtureها تحلیل سایت واقعی را ثابت نمی‌کنند.

### منابع فنی و راهکارهای بیرونی (آزمون‌نشده در این میزبان)

- مرجع نسخه: https://github.com/morluto/rea/tree/rea-agents-7.0.0 ؛ فایل‌های package.json، src/windows/WindowsNativeLoader.ts، native/windows/src/filesystem.cc، docs/providers/windows-ghidra-p0.md، src/browser/PlaywrightScenarioBrowser.ts و docs/guides/web/browser-observation.md و browser-scenario-contract.md.
- گزارش‌های upstream: https://github.com/morluto/rea/issues/7167 ، https://github.com/morluto/rea/issues/3752 ، https://github.com/morluto/rea/issues/8312 و https://github.com/morluto/rea/pull/7188 .
- در پژوهش قبلی راهکار ACL محدود AppContainer (خواندن/اجرا برای ALL APPLICATION PACKAGES) در BrowserOS #3149، اجرای موردی با مجوز خارج از sandbox در Codex #59246، ابزار رسمی تنظیم مجوز Chromium در Puppeteer، مرورگر Chrome for Testing مستقل و فرضیه SessionViewSize در Codex #15777 مطرح شدند. این‌ها در این میزبان آزموده نشده‌اند؛ منابع بیرونی در این نوبت بازخوانی نشده‌اند و نسخه/جزئیات باید پیش از استفاده مجدداً تأیید شوند. تغییر registry یا grant گسترده یا full-access پیش‌فرض نیست. گزارش Codex #52566 قبلاً به اشتباه شاهد مستقیم تلقی شد و از شواهد مستقیم کنار گذاشته می‌شود.

## ۳.۳. وضعیت جاری و بازیابی دانش قبلی (F02C تا F03، ۴ دسامبر)

**وضعیت فعلی گزارش‌شده: نصب محلی سالم؛ ثبت پایدار مطابق F01B؛ ۲۷۴ ابزار در نشست اخیر قابل کشف؛ فراخوانی واقعی search_guidance در همین نشست موفق گزارش شد؛ آمادگی پایدار هنوز تأیید نشده.** موفقیت دیروز تاریخی است و شکست امروز آن را باطل نمی‌کند. پیش از هر مأموریت، ابتدا همین راهنما، رجیستر خطا و شواهد F01/F01B/F02B را بخوانید؛ فقط مغایرت با آخرین محیط موفق را بررسی کنید.

### پیکربندی مرجع و ترتیب بازیابی

1. مسیر Node پین‌شده: `E:\SHAHAB-MCP\REA\runtime\node-v22.23.5-win-x64\node.exe`؛ entry: `E:\SHAHAB-MCP\REA\node_modules\rea-agents\scripts\rea.mjs`؛ نسخه REA 7.0.0. Node عمومی 22.23.3 جایگزین معتبر نیست. فایل ثبت گزارش‌شده: `[LOCAL_IDENTITY_REDACTED]\.codex\config.toml`. مسیر مؤثر نشست و حساب اجرا را بررسی کنید، نه صرفاً وجود فایل.
2. راه‌حل F01: TEMP/TMP تنها کافی نبود؛ دسترسی محدود lab لازم شد. پیکربندی موفق F02B: `E:\REA-LAB\temp` برای temp و پروفایل ایزوله Chrome، CDP loopback 9337، sandbox روشن. مسیرها و ACL دقیق موفق باید از شواهد محلی بازیابی شوند؛ تغییر سراسری مجوز ممنوع. Launch خود REA به CDP خارجی نیاز ندارد؛ Connect به listener و target معتبر نیاز دارد.
3. راه‌حل F01B: پس از بسته‌شدن کامل و بازکردن Codex، فراخوانی واقعی MCP موفق شد. ثبت aligned و handshake مستقیم سالم گزارش شدند؛ timeout startup 30s مربوط به نشست قبلی است. در checkpoint اخیر ابزارها دوباره ظاهر شدند و config بدون تغییر گزارش شد؛ فعلاً اصلاح config لازم نیست. ابتدا مقایسه config/env/identity/entry/scope و لاگ نشست موفق با نشست جاری؛ در صورت نیاز مالک میزبان را عادی ببندد و باز کند. اگر timeout تکرار شد، زمان و مرحله startup را از لاگ تعیین کنید؛ افزایش timeout تنها با شاهد و backup، نه حدس. نبود ابزار REA مانع تشخیص از ترمینال نیست. اگر ترمینال یا میزبان محلی در دسترس نیست، BLOCKED را دقیق گزارش کنید.
4. اسکریپت‌های F03 در sources/F03 صرفاً مرجع تاریخی‌اند: Start با setlocal، Doctor را اجرا و خارج می‌شود؛ Test سرور مستقل را می‌سنجد. هیچ‌کدام Codex را launch نمی‌کنند یا env را به نشست بعد منتقل نمی‌کنند. آنها را راه‌حل دائمی معرفی نکنید. اجرای PS1 با policy مسدود بود؛ سیاست را دور نزنید. راه‌انداز نهایی باید واقعاً فرایند هدف را با env لازم ایجاد کند یا تنظیمات مجاز پایدار همان سرور را اعمال کند؛ بدون تغییر بی‌دلیل ثبت سالم. اجرای عادی مورد انتظار مالک باید معیار باشد.
5. پیش‌بررسی کوتاه: هویت میزبان محلی/ابری، مسیرهای موجود، config مؤثر، دسترسی temp، ابزار واقعی در نشست، و فقط برای مأموریت مربوطه Python/مرورگر/شبکه. وضعیت‌های جدا: registration aligned، local server reachable، tool exposed، actual operation completed. READY_LOCAL_MCP معادل READY نیست. نبود ابزار در ALL_TOOLS و discovery را با scope/لاگ واقعی بررسی کنید.
6. پذیرش پایدار: دو نشست تازه مستقل (ترجیحاً cwd متفاوت) و یک نشست بعد از cold boot ویندوز، بدون تنظیم دستی PATH/TEMP، نصب یا ثبت مجدد. فراخوانی واقعی ابزار تحلیل بی‌خطر از Codex، Launch محلی با DOM/network و cleanup؛ Connect تنها اگر مورد نیاز؛ Python صحیح با import و fixture در مأموریت بانکی. اگر مالک باید restart کند، RESTART_REQUIRED و توقف. آزمون پایداری دو نشست و cold boot هنوز انجام نشده؛ فراخوانی search_guidance فعلی موفق گزارش شده است. برای خرابی آینده، تشخیص و بازیابی مستند پس از update/توقف process؛ تضمین همیشگی در برابر تغییرات بیرونی ممکن نیست.

### قابلیت‌های مرورگر و تحلیل

F02C: inspect، bundle و screenshot از MCP و CLI موفق؛ Connect دو بار موفق؛ WebMCP API غایب و observe timeline خالی. F02D: observe target_not_allowed، CLI Launch timeout 20s و WebMCP مثبت BLOCKED. Connect events ذاتاً ناقص طبق گزارش بررسی کد؛ نه نقص نصب. observe برای navigation/lifecycle/failure است نه ثبت عمومی DOM/console/network. این موارد محدودیت مستندند و نباید بی‌دلیل مانع استفاده از Launch موفق MCP شوند. B01 نشان داد تحلیل زنده محدود ممکن بود ولی FAQ و شعب حل نشدند؛ ارزش افزوده اقتصادی اثبات نشده.

### شبکه و تحلیل بانکی

WinError 10013 پیش از HTTP نشانه رد socket در محیط آزموده‌شده است؛ علت دقیق sandbox/firewall نامعلوم، نه اثبات خرابی سایت یا TLS. مجوز شبکه و gate پیش‌ارسال را مستقل از سلامت REA بررسی کنید: origin و method مجاز، redirect، subresource، iframe/popup و WebSocket، جلوگیری از ارسال خارج scope و ثبت sanitized evidence. صرف فیلتر پس از capture کافی نیست. getToken تاریخی با method/role نامعلوم را بازپخش نکنید. در نبود gate، تحلیل پویا متوقف؛ تحلیل آفلاین مجاز مستقل بماند. structure-only موفق معادل semantic یا runtime نیست؛ timeout 20s را ثبت کنید و فقط با نیاز واقعی و بودجه مصوب تکرار کنید. snapshot تاریخی جای داده تازه نیست. Core 19/19 در F03 موفق؛ import httpx قبلی را با انتخاب interpreter درست بررسی کنید نه نصب کورکورانه.

### کنترل مأموریت و هزینه

قبل از شروع، هدف، ارزش افزوده، پیش‌نیاز، شواهد قبلی، ریسک مرحله بعد، معیار پذیرش و بودجه را ثبت کنید. اگر هدف تثبیت محیط است، تحلیل بانک و آزمون Core خارج دامنه است. آزمون موفق را فقط در صورت تغییر محیط یا برای معیار پذیرش جدید تکرار کنید. بودجه شامل گزارش و cleanup است؛ پس از cutoff آزمون جدید ممنوع. اگر مانع نیازمند مالک است، توقف و درخواست دقیق؛ نه مصرف بودجه با فعالیت جایگزین. هر راه‌حل موفق باید به تنظیم/راه‌انداز قابل استفاده مجدد و آزمون پس از restart تبدیل شود. پیش از ساخت اسکیل، این قواعد و موارد باز را به قرارداد اجرایی تبدیل کنید؛ اسکیل هنوز ساخته نشده است.


### ۳.۴. دروازه اجباری دانش و پذیرش پایدار

آخرین checkpoint: config با F01B مطابق و ۲۷۴ ابزار قابل کشف گزارش شده‌اند. هش و جزئیات در نمایه شواهد و فایل گفتگو ثبت شده‌اند. هیچ تغییر پیکربندی، نصب یا افزایش timeout در این وضعیت توجیه ندارد. فراخوانی search_guidance در نشست فعلی موفق گزارش شد؛ ابتدا راه‌اندازی عادی پس از خاموش/روشن شدن کامل Windows و سپس نشست مستقل دیگر (ثبت boot جدید و عدم اتکا به Fast Startup در صورت نیاز، بدون تغییر دائمی تنظیمات سیستم). هر مرحله با زمان، هویت، PID/نشست، نتیجه و Evidence ثبت شود. در پذیرش نهایی Launch محلی، DOM/API و cleanup، Python صحیح و شبکه مجاز را متناسب با دامنه بسنجید. کنترل پیش‌ارسال برای وب بانکی مستقل و الزامی است. Connect و provider اختیاری فقط در صورت نیاز. هیچ نتیجه جدیدی در این بازنگری اجرا نشده است.

قواعد الزامی برای طراح مأموریت (ChatGPT) و مجری (Codex):

1. پیش از طراحی، تاریخچه قابل دسترس و نسخه مرجع اسناد را بخوانید؛ تصمیم، شواهد، راه‌حل و محدودیت را استخراج کنید. اگر منبع در دسترس نیست، آن را صریح ثبت کنید؛ حدس جای دانش نیست. مسئولیت مطالعه ChatGPT به Codex واگذار نمی‌شود.
2. آخرین محیط موفق را با محیط فعلی مقایسه کنید؛ فقط مغایرت یا معیار پذیرش جدید را بررسی کنید. نبود ابزار مانع تشخیص از ترمینال نیست. CLI/STDIO/Doctor فقط تشخیص‌اند نه پذیرش کلاینت.
3. پیش از مصرف منابع، هدف، ارزش افزوده، پیش‌نیاز، وابستگی، اثر بر مراحل بعد، ریسک، هزینه و گزینه کم‌هزینه را ثبت کنید؛ ریسک قابل پیش‌بینی را به مالک اطلاع دهید.
4. راه‌حل موقت و پایدار را جدا کنید؛ اگر ثبت موجود سالم است، ساخت launcher جدید الزام نیست. راه‌اندازی عادی بدون تنظیم دستی معیار است. helper تشخیصی را launcher ننامید.
5. آزمون موفق را بدون تغییر محیط یا معیار جدید تکرار نکنید. اگر خطای تاریخی بازنگشت و پذیرش پایدار گذشت، علت نامعلوم را به‌عنوان ریسک ثبت کنید؛ علت اثبات‌نشده را قطعی ننامید.
6. دامنه، سقف زمان، cutoff، cleanup و گزارش را پیش از اجرا تعیین کنید؛ در مانع نیازمند مالک توقف کنید. فعالیت نامرتبط جایگزین هدف نشود. هزینه نامعلوم را عددسازی نکنید.
7. برای هر تغییر ضروری backup، readback، rollback و آزمون مرتبط؛ بدون مجوز تغییر امنیت یا نصب ممنوع. در update آینده ابتدا نسخه و سازگاری و سپس آزمون محدود؛ بازگشت فقط با مجوز و شواهد.
8. در لحظه هر خطا، پیش از retry/نصب/تغییر یا BLOCKED، کارت فنی مرتبط و شواهد موفق قبلی را بازیابی کنید؛ مسیر منبع، راهکار، انطباق و نتیجه را در ledger ثبت کنید. اگر دسترسی یا مجوز ندارید، توقف و گزارش؛ مطالعه ابتدای مأموریت کافی نیست. پیش از نصب، محیط و cache موجود را بررسی کنید. cutoff شامل بسته‌بندی است؛ نتیجه ناتمام را بدون تمدید خودسرانه تحویل دهید.
9. پس از هر مأموریت ChatGPT اسناد مرجع را یکپارچه و وضعیت‌های متعارض را اصلاح می‌کند؛ Codex شواهد و گزارش می‌دهد. اسکیل آینده باید این دروازه‌ها را قابل اجرا کند؛ هنوز ساخته نشده است.

## ۴. آماده‌سازی هدف Android

### تحلیل ایستا

1. JDK کامل 17+ و نسخهٔ سازگار headless JADX MCP JAR را جداگانه از منابع رسمی مربوط تهیه یا از نصب سالم استفاده کنید. برای REA نسخه و مهارت محلی ثبت‌شده، JAR نسخهٔ 0.8.0 موردنیاز بود. `JAVA_HOME` و `REA_JADX_MCP_JAR` را در محیط همان سرور MCP به مسیر مطلق تنظیم کنید؛ پس از تغییر محیط، سرور را مجدداً متصل کنید. دانلود و نصب provider بدون مجوز یا نیاز مشخص انجام نشود.
2. در صورت نبود provider، `rea doctor --provider jadx --json` را برای تشخیص بخوانید. سپس روی یک APK آزمایشی مجاز، SHA-256 را ثبت و `inspect_android_package` را با مسیر واقعی اجرا کنید. نام package و manifest را با نمونه مقایسه کنید. آماده بودن provider یا نمایش نسخه، جایگزین تحلیل موفق APK نیست.
3. برای منابع APK از Apktool در صورت نیاز استفاده کنید و مسیر framework/cache آن را در محل مجاز و قابل نوشتن تعیین کنید. static analysis اجرای APK، نتیجهٔ runtime یا دورزدن کنترل‌های آن را اثبات نمی‌کند.

### تحلیل پویا

1. SDK/ADB و emulator یا دستگاه آزمایشی را فقط در صورت نیاز نصب کنید. نسخه‌ها، مسیر SDK، JDK، system image و فضای لازم را مستند کنید. Android Studio و command-line tools مسیرهای متفاوت مدیریت SDK هستند؛ نصب همهٔ ابزارها پیش‌شرط اجرای REA ایستا نیست.
2. AVD را در محل دارای فضای کافی ایجاد یا از AVD سالم موجود استفاده کنید. قبل از Appium، `adb devices -l` و `adb shell getprop sys.boot_completed` را در همان context اجرا و دستگاه مجاز را مشخص کنید. ADB در sandbox و حساب کاربر ممکن است daemonهای متفاوت داشته باشد.
3. فقط اگر سناریوی UI لازم است، Appium و driver سازگار را با نسخه‌های ثبت‌شده تهیه کنید. روی اپ آزمایشی یا دستگاه مجاز یک سناریوی واقعی اجرا کنید: خواندن وضعیت، تعامل کنترل‌شده، و تأیید مستقل نتیجه. screenshot، درخت accessibility و نتیجهٔ action را جدا بسنجید. موفقیت عکس به‌تنهایی صحت source یا رفتار اپ هدف را ثابت نمی‌کند.
4. خطای ANR یا timeout را با log همان نشست و وضعیت boot بررسی کنید؛ برای هر retry فرضیهٔ جدید و سقف زمان ثبت کنید. از تکرار بی‌پایان یا تغییر کنترل‌های امنیتی جلوگیری کنید.

## ۵. شبکه، پراکسی و محدودیت دسترسی

- مسیر مرورگر و CLI را با حفظ TLS مقایسه کنید: پراکسی کاربر، PAC، WinHTTP، متغیرهای فرایند، policy مرورگر و هویت را بدون ثبت دادهٔ حساس بررسی کنید. نبود پراکسی در sandbox ثابت نمی‌کند پراکسی کاربر واقعی غیرفعال است.
- `HTTP 404`، خطای TLS، socket 10013 و نبود فضا علت یکسان ندارند. برای هرکدام پاسخ خام و context را ثبت کنید. یک پاسخ تکراری بدون فرضیهٔ تازه را دوباره آزمایش نکنید.
- اگر ابزار تحت sandbox به مسیر SDK یا پراکسی دسترسی ندارد، ابتدا راهکار پشتیبانی‌شده در پوشهٔ مجاز و سپس سازوکار رسمی مجوز خارج از sandbox را بررسی کنید. تنظیم ACL، فایروال یا sandbox برای دورزدن محدودیت مجاز نیست. profile جداگانه، راهکاری برای cache و lock است؛ دسترسی به SDK خارج از فضای مجاز را خودبه‌خود ایجاد نمی‌کند.
- launcher، installer و payload ممکن است فایل‌های جدا و نسخه‌های متفاوت باشند. هنگام شکست دانلود، نام دقیق، اندازه، URL رسمی، امضای دیجیتال و هش همان نسخه را بررسی کنید؛ مالک ممکن است فایل رسمی را دستی دریافت کرده باشد و باید سهم او در شواهد ثبت شود.

## ۶. ماتریس پذیرش و تحویل

برای هر ردیف، وضعیت «موفق»، «جزئی»، «ناموفق»، «آزمون‌نشده» یا «خارج از دامنه» را همراه شاهد و محدودیت ثبت کنید:

| ردیف | شاهد لازم |
|---|---|
| package و runtime | نسخهٔ REA/Node، مسیر مطلق، منبع و اعتبار artifact. |
| MCP | ثبت و tool list همان نشست، فراخوانی موفق و نسخهٔ server. |
| provider ایستا | JDK/JADX JAR و خروجی تحلیل APK نمونه، نه صرفاً نسخه یا doctor. |
| ADB/emulator | شناسهٔ دستگاه، boot، مسیر AVD و نتیجهٔ سناریوی مرتبط. |
| Appium/UI | نشست، action، نتیجهٔ مستقل، screenshot و tree در صورت نیاز. |
| وب | endpoint/CDP و نتیجهٔ واقعی inspect یا capture هدف مجاز. |
| محدودیت‌ها | خطای خام، علت احرازشده، فرضیه‌های حل‌نشده، مجوز موردنیاز و شرایط رفع. |

به‌روزرسانی‌ها یا engineهای اختیاری فقط با نیاز مستند نصب شوند. اگر یکی از معیارها با مانع واقعی متوقف شد، همان بخش را صریح ثبت و سایر کارهای مستقل را ادامه دهید؛ نتیجهٔ نمونهٔ محلی را به بانک، اپ هدف یا محیط دیگر تعمیم ندهید.

## ۷. قواعد جلوگیری از دوباره‌کاری

- پیش از هر نصب، موجود بودن و عملکرد ابزار را از شاهد قابل اعتماد همان محیط بررسی کنید.
- هر retry باید یک فرضیه، تغییر و نتیجهٔ متفاوت داشته باشد؛ بدون آن توقف و ثبت مانع.
- از `latest`، hash متعلق به نسخهٔ دیگر، mtime فایل یا خروجی نسخه برای ادعای نصب موفق استفاده نکنید.
- نصب، پیکربندی، دسترسی شبکه، اجرا و کیفیت خروجی هر کدام gate جدا هستند.
- هر تصمیم متکی به محیط باید هویت حساب، مسیر واقعی، سطح دسترسی و نسخه را در شاهد داشته باشد.
- راهنمای زیر شرح یک استقرار مشخص است و جایگزین preflight محیط جدید نیست.

---
# مرجع فنی بازیابی و رفع خطا — نسخه R4

این بخش مرجع عملیاتی است؛ ابتدا با متن خطا جست‌وجو کنید، سپس کارت مرتبط را اجرا کنید. فرمان‌های نمونه زیر برای تشخیص خواندنی یا fixture مجاز هستند؛ مگر آنکه صریحاً «فرمان موفق ثبت‌شده» ذکر شود، بازسازی پیشنهادی‌اند و در این بازنگری روی Windows اجرا نشده‌اند. مسیرهای میزبان شهاب را به سیستم دیگر تعمیم ندهید. شواهد خام غایب را با حدس تکمیل نکنید.

## T01 — Node ناسازگار / فرمان rea در PATH نیست (F01-E02)
نشانه: Node عمومی 22.23.3؛ شرط engines بسته 7.0.0 برابر `^22.23.4 || ^24.22.1 || >=26.12.1`. نبود فرمان rea در PATH به معنی حذف MCP نیست. راه‌حل موفق: runtime پین‌شده 22.23.5 و entry مطلق. تشخیص نمونه PowerShell:
```powershell
$root='E:\SHAHAB-MCP\REA'
$node=Join-Path $root 'runtime\node-v22.23.5-win-x64\node.exe'
$entry=Join-Path $root 'node_modules\rea-agents\scripts\rea.mjs'
& $node --version
(Get-Content (Join-Path $root 'node_modules\rea-agents\package.json') -Raw | ConvertFrom-Json).engines.node
& $node $entry doctor --client codex --json
```
پذیرش: نسخه سازگار، مسیر موجود و فراخوانی واقعی در کلاینت. نصب Node جدید یا اصلاح PATH عمومی برای ثبت سالم ممنوع. در نسخه جدید engines همان نسخه را بخوانید.

## T02 — Win32 5 قبل از parse / دسترسی native (F01-E01)
خطای دقیق: `Windows native self-test failed: Open Windows path component [[LOCAL_IDENTITY_REDACTED]] (Win32 5): Access is denied`. inventory سه فایل و صفر parse شکست است. در کد tag 7.0.0، WindowsNativeLoader پس از load، inspect را اجرا می‌کند؛ filesystem.cc با READ_CONTROL، FILE_READ_ATTRIBUTES و برای دایرکتوری FILE_LIST_DIRECTORY مسیر را باز می‌کند. علت دقیق ACL اثبات نشده. راه‌حل موفق F01: TEMP/TMP تنها کافی نبود؛ lab مستقل E و دسترسی محدود همان پوشه لازم شد. تشخیص خواندنی:
```powershell
whoami
$env:TEMP; $env:TMP; $env:USERPROFILE
Get-Item -LiteralPath 'E:\REA-LAB\temp'
Get-Acl -LiteralPath 'E:\REA-LAB\temp' | Format-List Owner,AccessToString
```
در فرایند مجاز، temp همان lab را استفاده کنید؛ برای MCP env همان ثبت server باید مؤثر باشد. فرمان دقیق ACL موفق در منابع موجود نیست؛ از grant عمومی یا تغییر مالکیت C خودداری کنید. پذیرش F01: CLI و STDIO هر کدام سه بار 3 parsed/0 failures؛ F01B فراخوانی واقعی Codex و getQuote/quote/addTax. Evidence `ev_d09b182df4b2796b417fc95689c51c095d04bd469e7475240ae9400f80532180` گزارش شده. اگر این خطا بازنگشت، آزمایش ACL جدید لازم نیست.

## T03 — MCP در Codex غایب / startup timeout 30s (F01-E03/F03-E01)
چهار لایه را جدا کنید: نصب، registration، handshake مستقل، ابزار واقعی نشست. `aligned` و `live_server: unknown` اثبات خرابی یا سلامت اتصال نیست. F03 ثبت سالم و 274 ابزار STDIO داشت اما ALL_TOOLS خالی بود. لاگ تاریخی timeout سی‌ثانیه‌ای؛ علت داخلی نامعلوم. پس از مراجعه به دانش F01B، config بدون تغییر و ابزارها مجدداً حاضر شدند؛ سپس search_guidance واقعی موفق شد. ترتیب کم‌هزینه:
```powershell
$cfg='[LOCAL_IDENTITY_REDACTED]\.codex\config.toml'
Get-FileHash -LiteralPath $cfg -Algorithm SHA256
Get-Item -LiteralPath $cfg | Select-Object LastWriteTime,Length
Get-Process Code,codex -ErrorAction SilentlyContinue | Select-Object Id,ProcessName,StartTime
```
هش گزارش‌شده موفق: `F4A501DAF75E57BE9B8E7C243B62178CFBFEDE8505B940476EA443B645C9DDCF`. فایل کامل config ممکن است اسرار داشته باشد؛ فقط بخش REA و مسیر مؤثر را محلی مقایسه کنید. تفاوت میزبان ابری/محلی، حساب، scope و discovery را بررسی کنید. اگر ثبت مطابق است، setup دوباره نکنید؛ مالک کلاینت و میزبان VS Code را عادی ببندد و باز کند، لاگ تازه و فراخوانی واقعی را ثبت کند. در صورت تکرار timeout، زمان handshake و مرحله startup را مقایسه کنید؛ افزایش timeout بدون شاهد ممنوع. search_guidance آزمون سبک اتصال است؛ binary_session ممکن است provider اختیاری را probe کند و timeout دهد. آخرین timeout Apktool نباید به‌عنوان شکست اتصال یا نصب تفسیر شود. برای آمادگی JS همان fixture سه‌فایلی را فقط در پذیرش جدید اجرا کنید.

## T04 — helper موقت به جای launcher / PS1 policy (F03-E04/E05)
`Start-REAEnvironment.cmd` در sources/F03 با setlocal، Node، JAVA_HOME، REA_JADX_MCP_JAR و TEMP/TMP را برای فرزند تنظیم می‌کند، Doctor اجرا و خارج می‌شود. Test مستقل STDIO است. این دو ابزار فقط تشخیصی‌اند؛ تنظیمات به نشست بعد منتقل نمی‌شوند. PS1 با policy مسدود بود؛ CMD بدون تغییر policy استفاده شد. اگر config پایدار سالم است launcher تازه نسازید. در صورت نیاز واقعی، launcher باید فرایند هدف را با env لازم ایجاد کند و مالک روش عادی استفاده را تأیید کند. هیچ bypass policy یا تغییر سراسری PATH لازم نیست. پذیرش: پس از boot واقعی و یک نشست مستقل دیگر، بدون فرمان دستی env، اتصال واقعی و عملیات مرتبط. ثبت boot نمونه:
```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object LastBootUpTime
```
آخرین boot گزارش‌شده ۲ دسامبر؛ هنوز آزمون جدید نیست. Restart کامل ویندوز برای آزمون boot جدید مناسب است؛ اگر خاموش/روشن با Fast Startup زمان boot را تغییر نداد، آن را cold boot محسوب نکنید. تغییر دائمی تنظیمات برق لازم نیست.

## T05 — GPU crash و CDP unreachable (F02-E01/E03)
نشانه: `exit_code=-1073741790` = `0xC0000022`، `GPU process isn't usable`، cache sharing violation؛ 9331/9332 listener ناپایدار؛ `provider_unavailable/endpoint_unreachable`. اجرای Edge با `--disable-gpu` نیز شکست خورد. راه‌حل موفق F02B: Chrome 158.0.8127.107، temp و profile هر دو در E:\REA-LAB\temp، loopback 9337، sandbox روشن. عامل دقیق جدا نشده. نمونه بازسازی، نه فرمان خام ثبت‌شده F02B:
```powershell
$env:TEMP='E:\REA-LAB\temp'; $env:TMP=$env:TEMP
$profile=Join-Path $env:TEMP ('chrome-rea-'+[guid]::NewGuid())
$chrome='C:\Program Files\Google\Chrome\Application\chrome.exe'
# ابتدا آزاد بودن پورت و مجاز بودن مسیر را بررسی کنید
Start-Process -FilePath $chrome -ArgumentList @('--remote-debugging-address=127.0.0.1','--remote-debugging-port=9337',"--user-data-dir=$profile",'about:blank')
Invoke-RestMethod 'http://127.0.0.1:9337/json/version'
Invoke-RestMethod 'http://127.0.0.1:9337/json/list'
```
فقط profile و process متعلق به آزمون را پاک کنید. پروفایل شخصی، port عمومی، no-sandbox، disable-gpu-sandbox و ACL سراسری ممنوع. اگر Launch خود REA کافی است، مرورگر خارجی و CDP دستی پیش‌نیاز نیست. Chrome جدید ممکن است default profile را برای debug نپذیرد. browser WebSocket-only برای همه ابزارها کافی نیست؛ HTTP discovery برای Connect و بعضی ابزارها لازم است. F02B Connect موفق، مرورگر خارجی بعد از disconnect زنده ماند؛ F02C دو Connect موفق دیگر. اگر مشکل بازگشت فقط یک متغیر را تغییر دهید و لاگ واقعی را ثبت کنید.

## T06 — schema سناریو و تفاوت CLI/MCP (F02-E02/F02D-E02)
دو درخواست action/capture نامعتبر F02 قبل از launch رد شدند؛ قرارداد واقعی بسته نصب‌شده خوانده و ورودی اصلاح شد. CLI `validate-browser-scenario` فقط schema را می‌سنجد؛ ابزار MCP متناظر در آن نسخه عرضه نشده. CLI Launch در F02 و F02D با provider_timeout 20000ms شکست خورد، MCP Launch سه بار موفق بود. نمونه فرمان تشخیصی با runtime T01:
```powershell
& $node $entry validate-browser-scenario .\browser-scenario.json --json
& $node $entry list-browser-targets http://127.0.0.1:9337 --json
```
`command_timeout_ms` در JSON سناریو است، نه پرچم CLI؛ schema نسخه را بخوانید. Launch executable صریح و profile متعلق به REA؛ Connect endpoint loopback و target ID زنده. اصلاح noDefaults:true در dist 7.0.0 موجود است؛ patch دوباره نکنید. برای وب از MCP Launch موفق استفاده کنید؛ CLI timeout را تنها در نیاز مستقل بررسی کنید. پذیرش F02: fixture 5187، سه HTTP 2xx (document/script/fetch)، DOM fixture:1، cleanup؛ compare_web_captures اجرا شد و changed گزارش کرد، نه برابری. شناسه‌ها در sources/REA_F02_REPORT.md.

## T07 — passive و رویداد ناقص (F02C/D)
F02C روی fixture 5188: inspect MCP/CLI 28 DOM و16 accessibility؛ bundle یک script،206 AST،2 endpoint،0 parse error؛ screenshot 762×484 با SHA256 `be1fda1ac4ae7b714fc0343cf11b70f0bffe2d9ba1f2d0bf3ff217d613eec2bd`. این سه قابلیت تاریخی موفق‌اند؛ تکرار لازم نیست مگر محیط تغییر کند. Connect دو بار 3 HTTP 2xx و DOM f02c:1؛ events incomplete به دلیل ناتوانی بازیابی pre-attach طبق بررسی گزارش‌شده BrowserScenarioPartialObservation.js. compare changed/incomplete را شکست نصب ننامید. observe timeline خالی و سپس F02D `target_unavailable / target_not_allowed` قبل از collector؛ علت قطعی نیست. observe برای navigation/lifecycle/failure است، نه کلیک/DOM/console عمومی. اگر واقعاً لازم شد target admission و fixture navigation مناسب را بررسی کنید. WebMCP API غایب بود؛ اجرای discovery بدون tool موفقیت مثبت نیست. فقط با نیاز واقعی و fixture دارای API آزمون کنید. CLI capture F02C اجرا نشد؛ F02D شکست خورد. هیچ‌یک مانع MCP Launch معمول نیست.

## T08 — شبکه 10013 / 404 / پراکسی (E04/E05/F03-E02)
WinError 10013 پیش از HTTP یعنی socket در context آزموده‌شده رد شده؛ علت دقیق sandbox/firewall نامعلوم. 404 یعنی پاسخ HTTP دریافت شده و با خطای TLS/سوکت فرق دارد. در Android CLI، پراکسی حساب واقعی مسیر رسمی SDK را از 404 به 200 رساند؛ این الگو در C05 برای Python MCP/STDIO نیز موفق گزارش و با شواهد HTTP 200 پشتیبانی شد؛ جزئیات زیر. تشخیص خواندنی هویت، WinHTTP و وجود proxy حساب، بدون چاپ credential:
```powershell
whoami
netsh winhttp show proxy
(Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings').ProxyEnable
```
خروجی پراکسی را قبل از انتشار پاک‌سازی کنید. wrapper موفق ثبت‌شده `E:\SHAHAB-MCP\REA\bin\android.cmd sdk list` با مجوز رسمی require_escalated در حساب واقعی، TLS روشن، exit 0. این مجوز فقط همان عملیات را پوشش می‌دهد و تضمین نشست بعد یا بانک نیست. در F03 دو GET بانک قبل از HTTP رد شدند؛ نصب مجدد REA یا خاموش‌کردن TLS کمکی اثبات‌شده نیست. فقط یک GET مجاز به مقصد بی‌خطر برای پذیرش شبکه؛ در رد مجوز توقف و درخواست مجوز رسمی مالک. هیچ bypass.


### T08.1 — بازیابی شبکه Python/MCP در C05 (2026-12-04)
**نشانه:** `network_unavailable` در پاسخ MCP، DNS موفق، TCP 443 با `PermissionError / WinError 10013` پیش از TLS. در context `[LOCAL_IDENTITY_REDACTED]` متغیرهای proxy غایب، HKCU ProxyEnable=0 و WinHTTP direct بود. USERPROFILE به تنهایی هویت واقعی را ثابت نمی‌کند. علت دقیق مؤلفه اعمال‌کننده منع socket احراز نشد. در Core، `httpx.ConnectError` به `SourceError("network_unavailable")` نگاشت می‌شود؛ خطای ابزار به تنهایی علت را تعیین نمی‌کند.
**روش موفق:** با مجوز صریح همان عملیات در حساب واقعی، پراکسی موجود HKCU را خوانده و فقط در محیط process و childهای Python/STDIO قرار دهید. ابتدا GET مستقل محدود با `verify=True, trust_env=True, follow_redirects=False`؛ سپس همان runtime معتبر MCP. برای proxy per-scheme مقدار https و سپس http انتخاب شد. PAC، proxy احراز هویت‌شده یا فرمت ناشناخته نیازمند بررسی جداگانه است؛ حدس نزنید. نمونه بازسازی‌شده زیر فقط در context مجاز و برای proxy دستی ساده است؛ فرمان خام کامل C05 در بسته نیست.
```powershell
$cfg = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings'
if ($cfg.ProxyEnable -ne 1 -or -not $cfg.ProxyServer) { throw 'No approved manual proxy' }
$proxy = [string]$cfg.ProxyServer
if ($proxy -match '=') {
  $pairs = @{}; foreach ($part in $proxy.Split(';')) { $kv=$part.Split('=',2); if($kv.Count -eq 2){$pairs[$kv[0].Trim()]=$kv[1].Trim()} }
  $proxy = $pairs['https']; if (-not $proxy) {$proxy=$pairs['http']}
}
if (-not $proxy) { throw 'No supported proxy' }
if ($proxy -notmatch '^[a-zA-Z][a-zA-Z0-9+.-]*://') {$proxy='http://'+$proxy}
# فقط در process اختصاصی مجاز؛ مقدار را چاپ نکنید.
$env:HTTP_PROXY=$proxy; $env:HTTPS_PROXY=$proxy
# $python مسیر مطلق محیط معتبر؛ $url نشانی عمومی HTTPS مصوب
& $python -c "import httpx,sys; r=httpx.get(sys.argv[1],verify=True,trust_env=True,follow_redirects=False,timeout=10); print(r.status_code,len(r.content))" $url
```
پیش از اجرا اثر `NO_PROXY` و `ALL_PROXY` و محیط child را بررسی کنید؛ اگر SDK محیط را فیلتر می‌کند، متغیرهای لازم را صریحاً در `StdioServerParameters.env` منتقل کنید، نه کل محیط حاوی اسرار. در پایان process اختصاصی را ببندید؛ هیچ `setx`، Registry write، تغییر WinHTTP/ACL/Firewall یا خاموش‌کردن TLS مجاز نیست. مجوز یک اجرا به نشست بعد منتقل نمی‌شود؛ در رد مجوز توقف کنید.
**شاهد:** دو GET مستقل رسمی `/fa/general_content/45609.html` و `/fa/page/50904.html` به ترتیب HTTP 200، 69266 و 72755 بایت، 4438 و 2969 ms؛ سپس MCP هر دو منبع را زنده خواند. HEAD ممکن است 302 به صفحه 403 بدهد؛ GET و محتوای واقعی را جدا بسنجید. پاسخ 200 به تنهایی صحت محتوا یا طبقه‌بندی نیست. در C05 ابزار `partial/live` با صفر سامانه و 83 لینک تأییدنشده بود. این موفقیت مجوز اجرای JS زنده یا دورزدن T09 نیست. شواهد: `sources/C05/evidence/network_recovery_and_live_matrix.json` و `first_mcp_call.json`؛ گزارش خلاصه فرمان است، نه capture کامل egress.

## T09 — کنترل پیش‌ارسال و getToken (B01/F03)
B01 ثبت زنده DOM/accessibility صفحه سرمایه در گردش و 14 پاسخ same-origin 2xx؛ XHR خودکار getToken مشاهده شد، محتوای احتمالی حساس حذف شد؛ method/status/initiator دقیق باقی نماند. نام تابع اثبات GET، CSRF یا mutation نیست. بازپخش ممنوع. قبل از سایت بانکی، gate مستقل باید origin/method، redirect، subresource، iframe/popup، WebSocket را پیش از ارسال کنترل کند؛ GET/HEAD تنها در scope مصوب و بدون عمل حساس. فیلتر بعد از capture کافی نیست. آزمون پیشنهادی فقط fixture محلی: درخواست مجاز و درخواست عمداً خارج allowlist به sink محلی کنترل‌شده؛ اثبات عدم رسیدن درخواست ممنوع به sink، نه صرفاً حذف از log. این gate هنوز اثبات نشده؛ live bank مسدود است. تحلیل آفلاین مستقل مجاز بماند. 66/150 تاریخی و بدون امتیاز جدید.

## T10 — JavaScript semantic timeout / استخراج ناقص (F03-E03/B01-E01)
F03 structure-only: یک فایل 46534 bytes،6966 AST،5 یافته،0 parse failure، SHA256 `7d04e052d555cbfddf402028cd94d70dd0a68808d4b42e9a7209300da77ac3ee`؛ semantic کامل 20s timeout. کد اجرا نشد. ساختار را معادل semantic یا runtime ننامید؛ فقط در نیاز واقعی، با فایل محدود و بودجه مصوب semantic را دوباره بررسی کنید. B01 شش script،55031 AST،0 parse error،0 endpoint candidate فقط در نمونه. FAQ selector ده heading و strict-mode failure: در fixture مجاز selector را به عنصر مشخص با scope و count محدود کنید؛ انتخاب اولین عنصر بدون دلیل ممنوع. branch select دو timeout 8/15s؛ ساختار واقعی و آماده بودن control را ابتدا inspect کنید؛ هیچ POST یا replay انجام ندهید. راه‌حل موفق شعب هنوز نداریم. PDF چهارصفحه‌ای F03 تا 20000 نویسه بدون OCR؛ بریدگی ممکن است. snapshot 3 دسامبر 20 FAQ و چهار صفحه وام؛ داده تازه نیست.

## T11 — Python import httpx (پیش‌توسعه)
نشانه `ModuleNotFoundError: No module named 'httpx'` پیش از parser. F03 با محیط Python موجود 19/19 Core در 6.031s موفق شد؛ نصب جدید انجام نشد. مسیر دقیق interpreter موفق را از raw محلی F03 بازیابی کنید؛ در شواهد F03 مسیر قطعی نداریم؛ مسیر موفق C05 جداگانه در ادامه ثبت شده است. نمونه تشخیص با interpreter موجود:
```powershell
& $python -c "import sys,httpx; print(sys.executable); print(httpx.__version__)"
```
`$python` باید مسیر مطلق محیط پروژه باشد؛ قبل از import آن را تعیین کنید. نصب کورکورانه یا تکرار suite برای تثبیت MCP ممنوع. در مأموریت بانکی فقط import و fixture مرتبط؛ شکست import شکست parser نیست.


### T11.1 — بازیابی SDK و overlay آفلاین Wheel (C05)
**نشانه:** Python سراسری فاقد mcp/httpx/bs4؛ ساخت venv جدید و دو تلاش pip (index پیش‌فرض و PyPI رسمی) با `No matching distribution for mcp==2.3.0` شکست خورد. علت index دقیق معلوم نیست؛ این پیام نبود بسته در همه منابع را ثابت نمی‌کند. راه‌حل موفق: محیط آرشیوی گردشگری `E:\SHAHAB-MCP\پروژه های قدیمی\MCP گردشگری\.venv\Scripts\python.exe`، Python 3.12.10، MCP SDK 2.3.0، `include-system-site-packages=false`؛ Core نصب‌شده 0.2.3 بود. محیط آرشیوی تغییر نکرد. Wheel دقیق 0.2.5.dev6 با SHA256 `22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3` در target مستقل آزمایش قرار گرفت. این نسخه و مسیر نمونه تاریخی‌اند، نه پیش‌فرض همه مأموریت‌ها.
نمونه فرمان بازسازی‌شده؛ `$python`، `$wheel`، `$vendor`، `$project` و `$profile` را از مسیرهای مجاز و نسخه مصوب تعیین کنید. ابتدا hash و lock و سازگاری وابستگی‌های موجود را بررسی کنید؛ `--no-deps` فقط پس از احراز سازگاری، نه برای پنهان‌کردن وابستگی ناقص. target تازه و خالی باشد.
```powershell
Get-FileHash -LiteralPath $wheel -Algorithm SHA256
& $python -m pip check
& $python -m pip install --no-index --no-deps --target $vendor $wheel
$env:PYTHONPATH="$vendor;$project\src"
$env:PYTHONIOENCODING='utf-8'
$env:SHAHAB_BANK_PROFILE=$profile
Set-Location -LiteralPath $project
& $python -c "import sys,importlib.metadata as m,shahab_mcp_core,mcp; print(ascii(sys.executable)); print(m.version('mcp'),m.version('shahab-mcp-core')); print(ascii(shahab_mcp_core.__file__),ascii(mcp.__file__))"
```
برای تأیید وابستگی‌های overlay، metadata Wheel و lock را با نسخه‌های import شده مقایسه کنید؛ pip check محیط پایه به تنهایی کافی نیست. مسیر import Core باید vendor باشد نه Core قدیمی. هیچ نصب اینترنتی یا تغییر venv مرجع لازم نیست. خطای `No module named mcp` با Python مطلق در **کلاینت و child** رفع شد؛ `No module named bank_project` با `CWD=project` و افزودن `project\src` به PYTHONPATH رفع شد. Profile صریح و state/evidence مستقل آزمایش الزامی است. فرمان child: همان Python مطلق، `-m bank_project`. آزمون پذیرش: initialize واقعی، tools/list 15 ابزار مورد انتظار، call واقعی، سپس بررسی status/freshness/source HTTP مستقل از موفقیت transport. در C05 اولین call blocked/offline بود و پس از T08 live شد. زمان بازیابی کمتر از 180 ثانیه گزارش شد؛ monotonic کامل موجود نیست.

## T16 — قرارداد Python SDK و harness آزمون STDIO (C05)
**نشانه:** `AttributeError` روی `inputSchema` یا `isError` پس از دریافت مدل SDK. alias JSON با نام فیلد Python متفاوت است. در SDK 2.3.0 مدل واقعی را بررسی کنید:
```python
from mcp.types import Tool, CallToolResult
print(Tool.model_fields.keys())
print(CallToolResult.model_fields.keys())
# tool.input_schema; result.is_error; result.structured_content; result.content
```
نمونه ساخت child (بازسازی، نه transcript خام): `StdioServerParameters(command=python_absolute, args=['-m','bank_project'], cwd=project, env=approved_child_env)`؛ سپس `stdio_client`، `ClientSession`، `initialize`، `list_tools` و `call_tool`. stdout سرور برای پروتکل محفوظ؛ log به stderr. پاسخ خام را قبل از assertion یا accessor ثبت کنید تا خطای harness باعث از دست رفتن شاهد نشود. در C05 یک call واقعاً اجرا شد ولی accessor مانع ثبت کامل شد؛ تکرار محدود فقط برای ثبت پاسخ. شمار call ارسال‌شده، پاسخ ثبت‌شده، HTTP source و گیت پذیرش را جدا نگه دارید. نام فیلدها را برای نسخه‌های بعد دوباره از مدل واقعی احراز کنید.

## T17 — Unicode در PowerShell/Python/STDIO و مسیر فارسی (C05)
**نشانه ۱:** here-string به `python -` باعث تبدیل query فارسی به `?` شد. `PYTHONIOENCODING=utf-8` فقط encoding stream پایتون را تنظیم می‌کند و فساد قبلی pipe را ترمیم نمی‌کند. برای آزمون کنترل‌شده از فایل UTF-8 یا ساخت رشته ASCII-safe استفاده کنید:
```python
query = '\u0686\u06a9 \u0635\u06cc\u0627\u062f\u06cc'
assert [ord(x) for x in query] == [0x686,0x6a9,32,0x635,0x6cc,0x627,0x62f,0x6cc]
print(query.encode('unicode_escape').decode('ascii'))
```
ورودی دریافت‌شده در سرور/SDK را با code point مقایسه کنید. پاسخ `not_found/cached` C05 برای «چک صیادی» اثبات نبود خدمت یا سلامت کل زنجیره نیست. call دارای `?` برای ارزیابی فارسی نامعتبر است.
**نشانه ۲:** `FileNotFoundError` در مسیر فارسی بازسازی‌شده در source و `UnicodeEncodeError` با codec cp1256 هنگام چاپ sys.executable. مسیر را در PowerShell با `-LiteralPath` بازیابی و به عنوان argument یا env منتقل کنید؛ از بازنویسی مسیر در here-string اجتناب کنید. خروجی با `PYTHONIOENCODING=utf-8` یا `ascii()`/`json.dumps(...,ensure_ascii=True)` امن شود. پذیرش: مسیر واقعی، import موفق و code point صحیح؛ نه صرفاً نبود exception.

## T18 — بازیابی دانش و بسته‌بندی شواهد (C05)
**نشانه:** `re.error: nothing to repeat at position 55` در جست‌وجوی مستندات. regex خام موجود نیست؛ علت دقیق نویسه معلوم نیست. راه‌حل موفق literal case-insensitive: `needle.casefold() in text.casefold()` یا `Select-String -SimpleMatch -LiteralPath $doc -Pattern 'WinError 10013'`. برای regex ضروری `re.escape` برای بخش literal و compile پیش از پیمایش. فایل ZIP را با `zipfile.ZipFile` بخوانید؛ جست‌وجوی نام فایل به تنهایی کافی نیست. خطای PowerShell ZipFile با Python stdlib رفع گزارش شد؛ `testzip()` و SHA256 تک‌تک فایل‌ها را با manifest تطبیق دهید. فایل manifest خارج ZIP نیز ممکن است موجود باشد؛ آن را جداگانه تحویل دهید. venv، cache، executable و داده حساس را در بسته دانش کپی نکنید. گزارش تاریخی را با وضعیت جاری اشتباه نگیرید؛ ledger C05 خط مرزی JSONL نامعتبر و شمارش متعارض دارد. جزئیات در REVISION_R4_VALIDATION.md.

## T12 — Android disk/SDK/ADB (E01/E08/E09)
AVD روی C: 7629.72 MB آزاد در برابر 12288 MB لازم؛ D-copy موفق، نسخه C حفظ شد. SDK D:\Android-SDK، AVD D:\Android-AVD، JBR D:\android studio\jbr. `Premature EOF` و `Connection reset` جدا از کمبود فضا. پیش از boot:
```powershell
Get-PSDrive C,D | Select-Object Name,Free
whoami
$env:ANDROID_AVD_HOME; $env:ANDROID_HOME; $env:ANDROID_SDK_ROOT
& 'D:\Android-SDK\platform-tools\adb.exe' devices -l
& 'D:\Android-SDK\platform-tools\adb.exe' -s emulator-5554 shell getprop sys.boot_completed
```
شناسه emulator-5554 تاریخی است؛ ابتدا devices را بخوانید و شناسه واقعی را جایگزین کنید. حساب sandbox [LOCAL_IDENTITY_REDACTED] با [LOCAL_IDENTITY_REDACTED] فرق دارد؛ HKCU/PATH/ADB daemon جدا. اجرای مجاز در حساب واقعی device و boot=1 داد. تنظیم User در حساب غلط پایدار برای مالک نیست؛ readback همان حساب لازم. Appium 4.0.2 و UiAutomator2 10.4.2؛ پس از boot، timeout نصب/راه‌اندازی و waitForIdleTimeout=0 در یک سناریو Settings→Network & internet موفق؛ XML labels خالی. مقادیر دقیق timeout در منابع حاضر نیست. screenshot، tree و action مستقل؛ idle0 ممکن است زود عمل کند، انتظار و assert لازم. Android برای وب خارج دامنه است.

## T13 — APK static / Java / Apktool (E02/F01-E04)
JDK کامل 17+، نمونه JDK21 و JADX headless 0.8.0. مسیرهای تاریخی F03: `E:\SHAHAB-MCP\REA\runtime\temurin-21.0.13.1+2\jdk-21.0.13.1+2` و `E:\SHAHAB-MCP\REA\android\jadx-headless-mcp-0.8.0-all.jar`. env همان server را بررسی کنید. Apktool 3.0.3 ابتدا framework path نامناسب؛ با framework قابل نوشتن در lab، manifest/resources/smali decode شد. فرمان دقیق خام decode در منابع حاضر نیست؛ گزینه framework را از help همان نسخه استخراج کنید. JADX 26 ابزار،3558 کلاس روی helper APK io.appium.settings؛ REA inspect_android_package evidence داد. آخرین binary_session در probe Apktool timeout شد؛ علت جدید نامعلوم؛ ADB probe قبلی 10s timeout. این دو probe را برای وب تکرار نکنید. APK هدف مستقل و مجاز، SHA و manifest واقعی برای پذیرش Android لازم؛ نصب emulator برای static ضروری نیست.

## T14 — Android CLI دانلود تکراری، hash و Java security (E05/E06/E07)
launcher android.exe با payload android-cli.exe فرق دارد؛ install.cmd همان payload را درخواست می‌کند. 404 تکراری با همان شرایط را متوقف کنید. دو launcher 3177624 bytes، SHA و signer یکسان؛ دانلود مجدد بی‌فایده. ZIP alias latest را با hash نسخه دیگر مقایسه نکنید؛ revision 24.0 از source.properties و avdmanager موفق. payload دستی مالک `E:\SHAHAB-MCP\REA\_downloads\android-cli.exe` با امضای Google LLC و SHA256 `4b7d9dc15b3609ac7c952edff6b26fc131dff531a864692903676a886ea9b5b2`؛ --version خارج sandbox 1.1.16919734. تشخیص نمونه:
```powershell
Get-FileHash 'E:\SHAHAB-MCP\REA\_downloads\android-cli.exe' -Algorithm SHA256
Get-AuthenticodeSignature 'E:\SHAHAB-MCP\REA\_downloads\android-cli.exe'
```
در sandbox `Could not initialize class java.security.Security` و `Error loading java.security file`؛ main.jar استخراج‌شده با Java25 و -Dandroid.cli.dir نسخه را نشان داد؛ Java21 class file 69 را پشتیبانی نمی‌کند. این workaround تشخیصی است، نه نصب پایدار. sdk list سپس D:\Android-SDK\.sdk\lock AccessDenied؛ راه‌حل موفق wrapper مجاز حساب واقعی T08. sdkmanager از معیار اولیه حذف شده؛ بدون نیاز جدید دوباره نصب نکنید. Frida و iOS تأیید نشده؛ Windows جای macOS/Xcode نیست.

## T15 — بازیابی پس از update و انتخاب آزمون
اگر نسخه، config hash، identity، cwd یا policy تغییر کرد، فقط لایه متأثر را دوباره بسنجید. اگر تغییری نیست و فراخوانی واقعی موفق است، stop؛ ریشه‌یابی timeout تاریخی را باز نکنید. برای update ابتدا engines و schema و مسیر provider همان نسخه؛ backup و rollback مجاز، نه upgrade خودکار. آزمون پذیرش جدید بعد از boot: search_guidance واقعی، fixture JS، Launch محلی و cleanup، HTTPS مجاز، Python مرتبط؛ نشست مستقل دیگر برای تکرارپذیری. gate بانکی T09 مستقل است. در صورت failure، شناسه کارت، خطا، command/context، تغییر واحد، نتیجه و Evidence را ثبت کنید؛ اگر فرمان دقیق موفق در منابع نیست، از مالک فقط همان شاهد را بخواهید، نه تکرار مأموریت کامل.

---

# راهنمای نصب، مشکلات و نگهداری REA و محیط Android

تاریخ ثبت: ۳ دسامبر ۲۰۲۶. این سند وضعیت و شواهد مأموریت نصب را تا همین تاریخ ثبت می‌کند. مسیرها و قابلیت‌ها ممکن است بعداً تغییر کنند؛ قبل از هر مأموریت، فقط پیش‌نیاز مرتبط را بررسی کنید. گزارش ممیزی اصلی در `E:\SHAHAB-MCP\REA-AUDIT\REA_INSTALLATION_FAILURE_AND_EFFICIENCY_AUDIT.md` و رجیستر شواهد در همان پوشه موجود است.

## نتیجهٔ عملی

REA نسخهٔ 7.0.0 از طریق MCP در Codex پاسخ داده است. تحلیل ایستای یک APK آزمایشی با JADX، Apktool و فراخوانی REA تأیید شده است. شبیه‌ساز Android از درایو D بوت و با ADB و Appium کنترل شده و صفحهٔ Settings و سپس Network & internet مشاهده شده است. این آزمون‌ها روی نمونهٔ کمکی Appium و تنظیمات سیستم انجام شده‌اند؛ تحلیل موفق یک APK بانکی یا هر اپ هدف دیگر را ثابت نمی‌کنند.

Android CLI نسخهٔ `1.1.16919734` اجرا شده و `sdk list` با پراکسی حساب واقعی ویندوز، از طریق فرمان آماده‌شده، فهرست SDK را با کد خروج صفر برگردانده است. Codex برای این مسیر فعلاً باید از سازوکار مجاز اجرای خارج از sandbox استفاده کند. قابلیت استفاده از مجوز ذخیره‌شده در نشست‌های آینده به‌طور مستقل اثبات نشده است.

## سهم کاربر در نصب

مالک پروژه در بخش مهمی از عملیات شخصاً دخالت کرد: Android Studio را دانلود و نصب کرد، ویزارد Standard را اجرا کرد، پس از مشکل فضای دیسک مسیر نصب و SDK را روی D قرار داد، و فایل‌های موردنیاز را که دریافت آن‌ها برای عامل شکست خورده بود، دستی دانلود و در مسیر اعلام‌شده قرار داد. از جمله فایل Command-line Tools، `android.exe`، `install.cmd` و در نهایت payload اصلی `android-cli.exe` با حجم 76,160,664 بایت. در گفتگو اعلام شد دو فایل نصب اولیه را نیز کاربر دانلود و در پوشهٔ تعیین‌شده قرار داده بود؛ شواهد موجود انتساب تک‌تک سایر دانلودهای پوشه را ثابت نمی‌کنند. این کمک مستقیم مالک عامل مهم پیشرفت نصب بود.

عامل یک‌بار به‌اشتباه از مالک خواست فایل سالم را دوباره دانلود کند؛ `android.exe` و `android (1).exe` اندازه و SHA-256 یکسان داشتند. این دوباره‌کاری ناشی از خطای عامل بود.

## مسیرها و اجزای کلیدی

| مورد | مسیر/نسخه ثبت‌شده | توضیح |
|---|---|---|
| REA | `E:\SHAHAB-MCP\REA`؛ نسخه 7.0.0 | سرور MCP در `[LOCAL_IDENTITY_REDACTED]\.codex\config.toml` ثبت شده بود. |
| Node برای REA | `E:\SHAHAB-MCP\REA\runtime\node-v22.23.5-win-x64\node.exe` | نسخهٔ استفاده‌شده در تنظیم MCP. |
| Android Studio | `D:\android studio` | نصب‌شده توسط مالک؛ JBR در زیرپوشهٔ `jbr`. |
| Android SDK | `D:\Android-SDK` | شامل platform-tools، emulator، build-tools 36 و platform 37. |
| AVD نسخهٔ کاری | `D:\Android-AVD\Medium_Phone.avd` | با `ANDROID_AVD_HOME=D:\Android-AVD` اجرا شد. نسخهٔ اصلی روی C حفظ شد. |
| Android Command-line Tools | `D:\Android-SDK\cmdline-tools\latest`؛ revision 24.0 | `avdmanager list avd` موفق بود. |
| Android CLI اصلی | `E:\SHAHAB-MCP\REA\_downloads\android-cli.exe` | امضای Authenticode معتبر Google LLC؛ SHA-256: `4b7d9dc15b3609ac7c952edff6b26fc131dff531a864692903676a886ea9b5b2`. |
| راه‌انداز Google | `E:\SHAHAB-MCP\REA\_downloads\android.exe` | 3,177,624 بایت؛ خود payload اصلی نیست. |
| فرمان آماده برای حساب واقعی | `E:\SHAHAB-MCP\REA\bin\android.cmd` | اسکریپت همراه `android-codex.ps1` پراکسی فعال HKCU را هنگام اجرا می‌خواند. |
| Appium | 4.0.2؛ UiAutomator2 driver 10.4.2 | نشست واقعی روی emulator-5554 ثبت شد. |
| شواهد ممیزی | `E:\SHAHAB-MCP\REA-AUDIT` | در بررسی مجدد با حساب واقعی ویندوز، پوشه و شش فایل وجود داشتند. |

## زنجیرهٔ Android CLI

بستهٔ ZIP با نام `commandlinetools-win_latest.zip` حاوی ابزارهای Command-line Tools است. فایل کوچک `android.exe` یک راه‌انداز امضاشده است؛ هنگام اولین اجرا تلاش می‌کند فایل بزرگ‌تر `android-cli.exe` را دریافت کند. `install.cmd` رسمی نیز راه‌انداز را می‌گیرد و مقداردهی اولیه می‌کند. این سه فایل را یکسان فرض نکنید.

فایل ZIP فعلی 148,405,829 بایت و SHA-256 آن `38b020bc7228564ced7ca5657410569f2528e1a64d4987d9a3eb5ca19c2fdf4a` ثبت شد. عامل در ابتدا آن را اشتباهاً با هش `90ae...` مربوط به بستهٔ نام‌دار دیگری مقایسه و نامعتبر اعلام کرد. بعداً صفحهٔ رسمی فعلی نام alias `commandlinetools-win_latest.zip` را نشان داد و ساختار ZIP و revision آن بررسی شدند. تفاوت هش برای دو نام/نسخهٔ متفاوت به‌تنهایی نشانهٔ فساد نیست. برای هر فایل، هش باید با مقدار رسمی همان نام و نسخه مقایسه شود؛ اگر هش رسمی همان artifact در دسترس نبود، این عدم قطعیت را ثبت کنید و امضای ناشر و منشأ دریافت را بررسی کنید.

## مشکلات و اقدامات انجام‌شده

### کمبود فضای درایو C

AVD اولیه هنگام ساخت userdata گزارش کرد حدود 7,629.72 مگابایت فضا در برابر نیاز 12,288 مگابایت موجود است. مالک نصب Android Studio/SDK را به درایو D هدایت کرد و یک کپی AVD در `D:\Android-AVD` اجرا شد. نسخهٔ اصلی AVD روی C حذف یا بازنویسی نشد. برای اجرای بعدی ابتدا فضای درایو میزبان AVD و مقدار `ANDROID_AVD_HOME` را بررسی کنید؛ ظرفیت آزاد گزارش‌شده در یک زمان تضمین زمان‌های بعد نیست.

### خطاهای دانلود SDK و ویزارد

در ویزارد، `Premature EOF` و `Connection reset` و سپس `There is not enough space on the disk` برای Platform Tools، Build Tools، platform و system image گزارش شدند. قطع اتصال و کمبود فضا دو دستهٔ جدا از خطا بودند؛ نباید همهٔ آن‌ها را صرفاً به یک علت نسبت داد. مالک محل SDK را تغییر داد و ویزارد را تکمیل کرد. پس از آن بسته‌های نصب‌شده با فهرست CLI و وجود فایل‌های SDK مشاهده شدند.

### ADB و تفاوت حساب Windows و sandbox

در sandbox، ADB در بعضی تلاش‌ها قادر به راه‌اندازی یا اتصال به daemon نبود. با اجرای مجاز در context کاربر واقعی، `adb devices -l` دستگاه `emulator-5554` را به صورت `device` نشان داد و `sys.boot_completed` مقدار `1` داشت. پیش از هر تشخیص، `whoami`، مسیر پروفایل، محل SDK و context اجرای daemon باید مشخص شود. از restart بی‌دلیل daemon یا کشتن فرآیندهای متعلق به کاربر خودداری شود.

عامل یک‌بار اعلام کرد متغیرهای User برای کاربر واقعی تنظیم شده‌اند، در حالی که یک بررسی در حساب `[LOCAL_IDENTITY_REDACTED]` انجام شده بود. این نتیجه‌گیری غلط بود. بررسی بعدی در حساب واقعی `[LOCAL_IDENTITY_REDACTED]` مقدار `ANDROID_HOME=D:\Android-SDK`، `ANDROID_SDK_ROOT=D:\Android-SDK` و `JAVA_HOME=D:\android studio\jbr` را نشان داد. هر ادعای پایداری متغیرها باید با هویت و readback همان حساب همراه باشد.

### Appium، بوت و ANR

Appium 4.0.2 و UiAutomator2 10.4.2 نصب بودند. نشست‌های اولیه به مشکلاتی از جمله boot ناقص، تأخیر راه‌اندازی Appium Settings، timeout سرور UiAutomator2 و پنجره‌های «Google Play services isn’t responding» و «System UI isn’t responding» رسیدند. بعد از تکمیل boot، افزایش timeoutهای نصب/راه‌اندازی سرور و استفاده از تنظیم مستند `waitForIdleTimeout=0` در یک سناریو، Appium نشست گرفت، Settings را باز کرد و Network & internet را انتخاب کرد. تصویر مقصد ثبت شد، اما labels مقصد در خروجی XML خالی بود. کاهش idle timeout ممکن است تعامل را پیش از پایان انیمیشن انجام دهد؛ باید با انتظار و assert مناسبِ همان اپ همراه شود.

شاهد سناریو: `[LOCAL_IDENTITY_REDACTED]\Downloads\SHAHAB_READ_WRITE_RESEARCH\evidence\android-appium-idle0\appium-smoke-result.json` و `network-detail.png`. ID نشست ثبت‌شده `[LOCAL_IDENTITY_REDACTED]` است. این یک سناریوی system Settings است و عملکرد اپ هدف را تضمین نمی‌کند.

### نصب APK و تحلیل ایستا

APK نمونهٔ `io.appium.settings` از فایل کمکی Appium انتخاب شد؛ داده یا اپ بانکی واقعی نبود. Apktool 3.0.3 پس از تعیین مسیر framework قابل‌نوشتن در فضای تحقیق، manifest، resources و smali را decode کرد. تلاش اولیه به دلیل مسیر framework نامناسب شکست خورده بود؛ از تغییر مسیرهای سیستمی و حذف framework موجود پرهیز شد. فایل‌ها و log در `...\evidence\android-static\apktool-out` و `apktool-decode.log` ثبت شده‌اند.

JADX MCP روی همان APK وضعیت LOADED، 26 ابزار و 3,558 کلاس گزارش کرد؛ لاگ `jadx-mcp-tools.json` موجود است. REA از طریق MCP نیز `inspect_android_package` را روی همان نمونه اجرا و evidence برگرداند. این نمونه کافی است تا مسیر تحلیل ایستا احراز شود؛ پوشش‌پذیری، مبهم‌سازی، کد native و حفاظت هر APK واقعی جداگانه بررسی می‌شوند.

### Android CLI: 404، دانلود دستی و نسخهٔ قابل اجرا

راه‌انداز Google در محیط sandbox خطای socket 10013 داد. تلاش خارج از sandbox برای دریافت payload آن به HTTP 404 رسید. `install.cmd` نیز همان مسیر را می‌پیمود؛ اجرای مجدد آن بدون تغییر شرایط نتیجهٔ متفاوتی ایجاد نکرد. مالک نهایتاً فایل اصلی `android-cli.exe` را دستی در `E:\SHAHAB-MCP\REA\_downloads` گذاشت. امضای Google LLC معتبر بود. اجرای `--version` خارج از sandbox با خروج صفر نسخهٔ `1.1.16919734` داد.

در sandbox اجرای native launcher پس از unpack خطای `Could not initialize class java.security.Security` و `Error loading java.security file` داد. عامل با اجرای `main.jar` استخراج‌شده توسط Java 25 موجود در Android Studio و تعیین `-Dandroid.cli.dir` توانست نسخه را در sandbox ببیند؛ Java 21 برای class file version 69 کافی نبود. این مسیر مستقیم یک workaround تشخیصی است، نه روش تضمین‌شده یا پایدار برای همهٔ نسخه‌های CLI. `sdk list` در همان sandbox سپس روی `D:\Android-SDK\.sdk\lock` به AccessDenied رسید؛ محدودیت دسترسی sandbox به درایو D برطرف نشده است.

### پراکسی Chrome، Windows و Codex

بررسی خواندنی نشان داد در حساب واقعی مالک، پراکسی Windows فعال است؛ Chrome در فرآیندهای مشاهده‌شده آرگومان اختصاصی `--proxy-server`، `--no-proxy-server` یا `--proxy-pac-url` نداشت. این شواهد به‌تنهایی تمام تنظیمات یا extensionهای Chrome را اثبات نمی‌کنند. در محیط Codex/HKCU حساب ایزوله و WinHTTP پراکسی فعال دیده نشد. درخواست مستقیم HTTPS به فهرست رسمی SDK پاسخ 404 داده بود؛ همان درخواست با پراکسی فعال حساب واقعی، با حفظ اعتبارسنجی TLS، پاسخ HTTP 200 برگرداند. سپس `sdk list` با پراکسی همان حساب کد خروج صفر داد.

برای استفادهٔ تکراری، `E:\SHAHAB-MCP\REA\bin\android.cmd` و `android-codex.ps1` ساخته شد. مسیر پوشه به PATH کاربر واقعی اضافه شد؛ اسکریپت در زمان اجرا تنظیم پراکسی آن حساب را می‌خواند و متغیرهای HTTP_PROXY/HTTPS_PROXY را فقط برای فرایند قرار می‌دهد. فرمان موفق:

```powershell
E:\SHAHAB-MCP\REA\bin\android.cmd sdk list
```

این فرمان از Codex با `sandbox_permissions=require_escalated` و هویت واقعی کاربر اجرا شد و `EXIT_CODE=0` و بسته‌های نصب‌شده را نشان داد. فراخوانی مستقیم بدون مجوز در sandbox هنوز به PATH حساب واقعی/پروفایل قفل/نوشتن SDK دسترسی ندارد. تنظیم پراکسی کاربر ممکن است تغییر کند یا غیرفعال شود؛ اسکریپت از HKCU حسابی که آن را اجرا می‌کند می‌خواند، بنابراین `whoami` اهمیت دارد. در sandbox نباید با دستکاری ACL، خاموش‌کردن firewall یا تضعیف TLS از محدودیت عبور کرد.

### REA، وب و CDP

`E:\SHAHAB-MCP\REA\evidence\mcp-sdk-smoke.json` ثبت می‌کند سرور MCP نسخهٔ 7.0.0، تعداد 274 ابزار و بدون خطا پاسخ داده است. یک suite مرورگر با 12 مورد، 11 PASS و یک FAIL در `compare_web_captures` ثبت کرد. جزئیات علت مقایسهٔ ناموفق از summary قابل احراز نبود. probe بعدی روی `127.0.0.1:9222` با `endpoint_unreachable` شکست خورد؛ endpoint مرورگر قبلی لزوماً همان پورت یا همان فرآیند نبوده است. برای تحلیل زنده باید مرورگر با CDP مجاز و endpoint فعال در همان نشست موجود باشد. نتیجهٔ موفق قدیمی را به وضعیت زندهٔ فعلی تعمیم ندهید.

### Node، Frida و iOS

Node 22 مشخص‌شده در تنظیم REA و فایل‌های Node 26 در downloads وجود دارند. شواهد در دسترس برای بازسازی همهٔ مشکلات یا تلاش‌های Node و Frida کافی نیست؛ موفقیت نصب یا کارکرد Frida را فرض نکنید. iOS و Xcode در Windows قابل اعتبارسنجی کامل نیستند و برای آزمایش iOS باید محیط macOS و ابزارهای مربوطه به‌طور مستقل فراهم شود. این محدودیت به معنی نقص نصب Android نیست.

## محدودیت‌ها و نکات باقی‌مانده

وضعیت به‌روز تا فراخوانی موفق search_guidance پس از F03 در بخش‌های ۳.۱ تا ۳.۳ ثبت شده است؛ گزارش تاریخی زیر نباید به‌عنوان وضعیت فعلی تفسیر شود.

1. اجرای `sdk list` با مجوز خارج از sandbox موفق است؛ درخواست مجوز ذخیره‌شده ارائه شد، اما رفتار آن در نشست آینده هنوز تأیید نشده است.
2. اجرای native Android CLI در sandbox به خطای Java رسید؛ workaround Java 25 نسخه را نشان داد، ولی دسترسی نوشتن به lock داخل SDK و خواندن HKCU مالک محدود است.
3. پایداری emulator در بار بالا و UI tree روی اپ هدف تأیید نشده است. APK هدف مستقل باید با مجوز و دادهٔ مجاز بررسی شود.
4. suite اولیه مقایسه ناموفق داشت؛ F02 مقایسه را اجرا کرد اما changed گزارش شد. F02B CDP و Connect را در lab تثبیت کرد؛ F02C ابزارهای inspect/bundle/screenshot و تکرار Connect را تأیید کرد؛ observe، CLI capture و WebMCP مثبت باز هستند؛ کامل‌بودن رویداد Connect محدودیت طراحی گزارش‌شده است.
5. SDK list در گزارش CLI، revision `cmdline-tools/latest` را `unknown -> 24.0.0` نشان داد؛ این خروجی را به معنی نیاز قطعی به نصب مجدد تلقی نکنید. `avdmanager` از ابزار نصب‌شده اجرا شده است.
6. ابزارها/نسخه‌های اختیاری، تحلیل رفتار واقعی، Frida و iOS به‌صورت کلی تأیید نشده‌اند.
7. sandbox و حساب مالک می‌توانند registry، PATH، TEMP و دسترسی شبکهٔ متفاوت داشته باشند؛ هر دستور را با context روشن گزارش کنید.

## روال پیشنهادی برای مأموریت بعدی

- اول هدف و مجوز تحلیل APK یا وب را مشخص و SHA-256 فایل هدف را ثبت کنید.
- وضعیت فعلی را با حداقل بررسی‌های مرتبط بسنجید: context کاربر، فضای SDK/AVD، REA MCP و در صورت نیاز ADB device و CDP endpoint. موفقیت قبلی را بی‌دلیل تکرار نکنید.
- برای عملیات SDK از wrapper بالا با مجوز رسمی خارج از sandbox استفاده کنید؛ اگر پراکسی یا firewall نیاز به اقدام مالک داشت، دلیل مشخص را ثبت کنید و کنترل‌ها را دور نزنید.
- برای APK، static manifest/classes/resources را با REA/JADX/Apktool بررسی کرده و خروجی هر ابزار و محدودیت آن را ثبت کنید. runtime را فقط روی شبیه‌ساز یا دستگاه مجاز و بدون اطلاعات حساس انجام دهید.
- برای UI، موفقیت screenshot، accessibility/XML و action را مستقل ثبت کنید. اگر ANR رخ داد، boot/resources را بررسی و قبل از تکرار فرضیهٔ تازه و سقف زمان تعیین کنید.
- هر failure را با فرمان، هویت اجرا، خروجی، timestamp، exit code، مقصد و شاهد ثبت کنید. بعد از 404 تکراری یا mismatch هش، ابتدا artifact و مسیر شبکه را تأیید کنید.
- نتیجه را به همان محیط و نمونه‌ای که آزموده شده محدود کنید؛ درصد پیشرفت بدون معیار وزن‌دار اعلام نکنید.

## فهرست شواهد و محدودیت ممیزی

- `E:\SHAHAB-MCP\REA-AUDIT\EXECUTION_TIMELINE.csv`, `ERROR_AND_RETRY_REGISTER.csv`, `ACCEPTANCE_CRITERIA_MATRIX.csv`, `EVIDENCE_INDEX.csv`, `TIME_AND_RESOURCE_METRICS.json` و گزارش ممیزی.
- `E:\SHAHAB-MCP\REA\evidence\mcp-sdk-smoke.json`, `browser-mcp-test-results.json`, `browser-evidence-bundle.json`.
- `[LOCAL_IDENTITY_REDACTED]\Downloads\SHAHAB_READ_WRITE_RESEARCH\evidence\android-static` و `android-appium-idle0`.
- خروجی‌های گفتگوی جاری برای امضای CLI، مقایسهٔ شبکه/پراکسی، خروجی موفق `sdk list` و خطای sandbox؛ این موارد لزوماً فایل raw مستقل ندارند.

ممیزی قبلی ثبت می‌کند transcript زمان‌دار کامل، مجموع زمان هر فعالیت، شمار کل retryها، مجموع حجم انتقال، تفکیک توکن و هزینه واقعی قابل احراز نیستند. در خود آن ممیزی سه probe برخلاف دستور audit-only انجام شد؛ این خطا در گزارش ممیزی صریح ثبت شده است. ادعای قبلی ۷۰٪ پیشرفت مبنای وزنی نداشت و نباید مبنای تصمیم باشد.

