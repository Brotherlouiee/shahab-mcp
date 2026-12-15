# G05-POST-READ-P01 | جعبه‌ابزار مشترک 0.2.7.dev1

[Draft PR20](https://github.com/Brotherlouiee/shahab-mcp/pull/20) از `mission/g05-post-read-p01` به `mission/task05a-tourism-independent` در [مبنای PR16](https://github.com/Brotherlouiee/shahab-mcp/commit/069fcdf0ace3fa78bdba50d4e543233557c54959). کامیت کد و Wheel برابر `0aaf4abc5f4fb419d74c920c210eb573b539d7ea` است. مستندات و اصلاح آزمون ویندوز، Wheel را تغییر نمی‌دهند.

**نتیجهٔ محلی** — PASS. [نتیجهٔ نهایی و SHA دقیق](https://github.com/Brotherlouiee/shahab-mcp/pull/20/checks) با هشت job همان HEAD تعیین می‌شود. فقط موفقیت هر هشت، PASS_TECHNICAL است. جدول CI در توضیح PR با شناسهٔ اجراهای همان کامیت تکمیل می‌شود. وضعیت محصول `CANDIDATE_PENDING_OWNER` است. پذیرش، نسخه پایدار و مهاجرت نیازمند تصمیم مستقل مالک‌اند.

## شواهد

[manifest](wheel-0.2.7.dev1-manifest.json) شامل ورودی‌های ساخت و [evidence](evidence.json) شامل شمارش، خروجی، کد خروج، هش لاگ‌ها و سیمای درخواست‌های مصنوعی است. شروع ۲۰۲۶-۱۲-۱۴ ساعت ۰۶:۵۵ UTC. ساخت و آزمون محلی تا ۰۷:۱۹. زمان پایان CI در PR ثبت می‌شود.

- Python 3.12، setuptools 84.2.1، MCP 2.3.0، دو ساخت در پوشه‌های جدا با SOURCE_DATE_EPOCH=0. Wheel به اندازه ۷۰۹۷۵ بایت با SHA-256 یکسان `b32cc701197e7076c131e6214875fe74c86855c743af639837c54f03719ca6b0`. هش lock برابر `cb27cd19a62219dd9f7fedab354373329a5afcd17929f9d24dc3746dc27d3ee4`. کنترل RECORD و ۲۰ فایل runtime، فراداده، pip check و مبدأ import در محیط مجزای نصب‌شده موفق بودند.
- آزمون تاریخی در مبنا ۱۴۷/۱۴۷ و در شاخهٔ نامزد ۱۴۷/۱۴۷. آزمون‌های نصب نامزد با `python -I -B -m unittest discover -s tests_candidate -v` برابر ۲۵/۲۵. مقایسهٔ هش ۱۵ ابزار پس از یکسان‌سازی پیشوند مصنوعی با STAGE03 برابر `b6a7a85495210478ddf32a5da2ccc5de6e42965512135378a39064d0db2aa024`. آزمون‌هایی که خودشان پروژهٔ تولیدشده یا Wheel تاریخی نصب می‌کنند همچنان pin مستقل خود را دارند.
- Acceptance محلی در اجرای اولیه ۱۴۴ موفق از ۱۴۵. آزمون باقی‌مانده به pin منجمد خودش نیاز داشت و با نصب مستقل 0.2.5.dev13 موفق شد. هر ۱۴۵ مورد شاهد موفق دارند. بازپخش مصنوعی پین‌شده dev13 در capture، هر ۱۵ ابزار را بدون خطا فراخواند. هیچ امتیازدهی زنده یا تماس با بانک انجام نشد.

## ماتریس پذیرش

مسیرها نسبت به `mcp core/` هستند. نام‌های کوتاه آزمون به توابع با پیشوند test_ در tests_candidate و شناسه‌های evidence.gate اشاره دارند.

|بند|نتیجه|شاهد مثبت و منفی|
|---|---|---|
|AC01|PASS|هش اسکیل ۱۴، Wheelهای 0.2.5 و 0.2.6، lock پایدار و گردشگری 0.1.2 با مأموریت مطابق‌اند. diff نسبت به مبنا فقط محدوده زیر را دارد.|
|P01-A، AC06|PASS|wire_and_receipt و exact_grant_atomicity_and_parent، racing_same_contract_and_worker_reuse و reject_modified_dynamic_wire_and_wrong_parent. تطابق کامل بایت و هدر، رد تغییرات و یک رزرو برای دو مصرف.|
|P01-B، AC02|PASS|json_nested و closed_schema_and_bounds، v1_real_accept_and_oversize و Alpha. بایت قدیم، آرایه و null، رد کلید تکراری، عمق، UTF-8 و عدد نامعتبر.|
|AC03|PASS|form_wire و scoped_form_and_pages. فارسی، ترتیب، براکت، تکرار مجاز، خالی و کد 0012، رد فیلد خارج از قرارداد.|
|AC04|PASS|multipart_wire. boundary ثابت، رد برخورد، تزریق و فایل.|
|AC05|PASS|xml_wire_and_soap و xml_rejections، wire_and_receipt و xml_and_soap. XML و هر دو SOAP، رد DTD، XInclude، نام و action خارج قرارداد و Fault.|
|P01-C، AC07–08|PASS|scoped_form_and_pages، reject_cookie_token_and_expiry و missing_and_reflected_secret. دو بانک، hidden و X-CSRF-Token، رد Cookie نامعتبر، مقدار مبهم، منقضی و بازتاب راز.|
|P01-D، AC09–10|PASS|scoped_form_and_pages و query_page_and_budget_stops. GET و دو POST با والد و grant متمایز، چهار فیلتر و sort محدود، page/offset/cursor و توقف روی تکرار، تغییر query یا سقف.|
|P01-E، AC11–12|PASS|transport_response_profiles، test_read_result.py و test_runner_replay.py. MIME واقعی، جدول کامل و قطعه، متن و داده ساختاری، فرم مجدد، خالی و خطا. هویت درخواست مجزا از پاسخ و سازگاری GET.|
|P01-F، AC13|PASS|errors_accounted_once و v1_real_accept_and_oversize. پنج redirect، timeout، قطع، لغو، 4xx و 5xx، بدون retry. هزینهٔ chunk مازاد تا سقف مجاز ثبت می‌شود و پاسخ رد می‌شود.|
|AC14|PASS|live_historical_denied_before_process، isolation_policy_pin_and_fresh_state_before_launch و tests/test_harness_host.py. رد هویت و policy و state نادرست، capture آفلاین پین‌شده.|
|AC15|PASS|test_read_stdio.py از نصب Wheel، Host و Provider واقعی، Adapter نمونه و MockTransport. منع DNS و اتصال بیرونی در worker، رد مصرف مجدد.|
|AC16|PASS محلی|stable، regression، accept و devtest. آزمون‌های Package 3، هارنس و Package 2 منجمد در CI مستقل‌اند.|
|AC17|PASS|build و verified. انتخاب فقط با --candidate. مرجع generator و CURRENT_VERSION روی 0.2.6 مانده‌اند.|
|AC18|[کنترل نهایی](https://github.com/Brotherlouiee/shahab-mcp/pull/20/checks)|Core، Package 3، Harness و Candidate هر کدام روی Ubuntu و Windows. فقط نتایج HEAD معتبرند.|

## قرارداد و حدود

Profile نام قرارداد را انتخاب می‌کند. Adapter تنها ورودی معنایی را تحویل می‌دهد. Host فیلترهای دقیق مصوب و schema بسته را کنترل می‌کند. برای مرحلهٔ پویا، worker مورد اعتماد مقدار را در حافظه از پاسخ معتبر می‌گیرد و schema و بایت را می‌سنجد. Host از طریق IPC فقط تعهد هش مقادیر گذرا را دریافت می‌کند. بدنهٔ ثابت را مستقلاً بازمی‌سازد. هر grant به بانک، اجرا، نشست، شناسه قرارداد، مرحله، والد و هویت درخواست مقید است. نشست حداکثر ۳۰۰ ثانیه و عمر CSRF حداکثر ۱۲۰ ثانیه و همواره محدود به مجوز و بودجه است. صفحه‌بندی درون همان فراخوانی حداکثر ۲۰ صفحه است. پیوند پاسخ دنبال نمی‌شود.

در fixture، نگاشت province و city به همین نام، branch_code به code، query به q و sort به order است. کد رشته و ترتیب از enum است. شواهد کامل در gate.wire با Accept برابر application/json هستند.

|kind|قرارداد نمونه|پیشوند SHA-256 بایت ارسال|
|---|---|---|
|json|شیء بسته پنج فیلدی|872bb057dff5|
|form|GET فرم، Cookie امن میزبان و hidden، انتقال در فیلد مصوب، دو POST به یک URL با position در صفحه دوم|314d305686a9 و e9a8e91f58b6|
|multipart|پارت متنی مرتب با boundary برابر ReadBoundary_012|e7d87c22a6f8|
|xml|عنصر Search در urn:test با فرزندان مرتب|a8af16bd70f4|

شاهد v2 شامل منشأ و هش پاسخ اصلی با redacted=true و replay=false است. رکورد عمومی پالایش‌شده در خروجی ابزار بازمی‌گردد. بدنهٔ خام نشست ذخیره نمی‌شود. استخراج محدود به ساختارهای آزموده‌شده است. گردشگری و شعب آن آزموده نشده‌اند. هیچ نسخهٔ پایداری منتشر یا ادغام نشد.

## گروه تغییرات

- src/shahab_mcp_core شامل authorization و source برای مجوز و ارسال واحد، read_codec برای serialization، read_flow برای حالت محدود، read_result برای استخراج، profile و adapter_base برای انتخاب قرارداد.
- scripts شامل test_host_authority برای سیاست و بودجه، run_20q_acceptance برای رد live نامجاز، build_core_wheel، post_candidate و verify_wheel برای ساخت و کنترل صریح.
- tests_candidate برای آزمون‌های جدید و tests/test_task041_selected_destination_stdio.py فقط برای انتخاب صریح نسخهٔ همان replay در آزمون نامزد.
- pyproject، dist، lock و reports برای هویت مستقل. workflowهای Core و Package 3 برای شاخه مقصد و اجرای gate روی دو سیستم.
## Execution record
## Checkpoint 06:55 UTC · 60 min
Base 069fcdf, isolated worktree. Stable 0.2.6. Goal 0.2.7.dev1 pending owner, AC01–18.
Existing post_read pins JSON and wrong Accept digest, Host v1 fixed payload. Reproduce before fix.
Reuse SourceClient, Host, Provider, adapter and wheel builder. No bank traffic or changes.
Core codecs, scoped grants, state and transport (30 min), synthetic installed STDIO (10), build and CI (20).
Only affected Core, harness, tests, candidate metadata, CI and evidence. No stable promotion.
Fail closed on identity, scope, cookie, secret, quota, timeout. Stop after two failed fixes per cause.
Knowledge gate via docs/rea-audit/README.md, SHAHAB_MCP_ENGINEERING_LESSONS.md and version guide.

KG AC02/12/13 — engineering lessons PR10, §2 and line 112 (PR12). Synthetic baseline POST accepted JSON, rejected form, equal digest for distinct Accept, 12 decoded vs 0 recorded and 12 settled at cap 2. Charge permitted prefix then reject. AC17 — version guide 43–44 and lessons 116. Missing pypdfium2 justified isolated pinned dependencies, pip check clean.

KG AC16 — راهنمای SHARED_MCP_TOOLKIT_0_2_6_VERSION_AND_MIGRATION سطرهای ۴۳–۴۵ و ۵۶ و acceptance/test_package2_real_wheel.py سطر ۹۸. اجرای ترکیبی با یک pin برای دو Wheel متفاوت در آزمون هویت dev13 به‌درستی رد شد. اجرای همان آزمون در محیط جدا با Wheel منجمد، بدون دستکاری سناریو. برای خواندن وضعیت CI از API همان GitHub استفاده شد چون این نسخه gh برای pr checks گزینه JSON ندارد.

KG AC15 — engineering lessons PR9 (line 199), REA-AUDIT platform separation. Run 49233380364 job 151462351437 failed in the Windows synthetic step after successful wheel verification. Log download returned 403. Python 3.12 socket._fallback_socketpair uses a loopback connect for event-loop IPC. Reproduce with that implementation, allow only its own loopback pair and keep DNS/external sockets denied. The exact original CI traceback remains unavailable.
KG AC14 — PR9 fixture isolation. Replacing global sys.flags broke asyncio.dev_mode. Confine simulation to runner module, verify no process launch.
