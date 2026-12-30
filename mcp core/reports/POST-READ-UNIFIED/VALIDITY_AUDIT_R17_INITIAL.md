# ممیزی محدودیت‌های POST بر اساس R17 — مرحله اول، ۱۵ دسامبر ۲۰۲۶

**وضعیت: PARTIAL_STATIC_AUDIT_NOT_ACCEPTANCE.** نامزد ثابت dev12: `089b5edec1629e164c1e0578ada208007ae6b31e`. مرجع حاکمیتی R17: `b3569bc645dfd8f3a83493f89c0a8825dfe9e3c7` (PR21 هنوز draft). مرجع طراحی مستقل: ACCEPTANCE-DESIGN-v3.0.md (SHA256: `7143e9efc5e9f4c793e8313c6b2326f044c33810c754de179931eebcffb25cd2`). قرارداد و معیار تاریخی، مخرج، سورس و Wheel دست‌نخورده‌اند. این شاخه مستقل برای جلوگیری از دخالت در شاخه مجری ساخته شده است.

## نتیجه و روش
۱۵۳ ردیف تفصیلی (۱۵۰ REQUIRED، سه NA) و ۱۵ معیار کلان REQUIRED بازیابی و در دفتر ردیابی ثبت شدند. 73 شناسه REQUIRED حداقل یک یافته مرتبط دارند؛ 92 شناسه REQUIRED هنوز یافته مرتبط ندارند و باز هستند. حتی ردیف دارای یافته، ممیزی کامل تمام رفتارهای آن محسوب نمی‌شود. یافته‌ها خانواده‌های محدودیت هستند، نه شمار تک‌تک ifها و نه درصد تکمیل. دسته‌ها: LIVE_CONFIRMED=1؛ STATIC_CONTRACT_CONFLICT=23؛ STATIC_DEFECT=1؛ NECESSITY_UNRESOLVED=11. اثبات ایستا از روی شرط و معیار با آزمون اجرایی مستقل متفاوت است. قیود ضروری مانند TLS، منع write/login/crawler، مالکیت Host، domain/endpoint authorization، XXE/SSRF، جداسازی و بودجه حفظ می‌شوند. رفع CAPTCHA/مانع واقعی یا تغییر مجوز هدف این ممیزی نیست.

## دفتر یافته‌ها
### R01 — LIVE_CONFIRMED

- الزام‌ها: E03.1، E03.2، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_cookies.py#L95-L105)
- مسئله: منع همه ویژگی‌های تکراری؛ HttpOnly تکراری یکسان در GET واقعی dev12 موجب توقف شد؛ A10 نیز رد کلی را مقرر کرده است.
- اصلاح عمومی پیشنهادی: تحلیل و نرمال‌سازی ویژگی‌های هم‌معنا بدون دستکاری معنای کوکی و تطبیق jar؛ تعارض امنیتی رد؛ بازنگری A10 با Q07.
- آزمون پذیرش معتبر: HttpOnly و Secure bare یکسان تکراری، ترتیب و case مجاز؛ خروجی هدر و jar دقیق.
- آزمون رد نامعتبر: Domain/Path متناقض یا پرچم بدشکل؛ توقف و عدم ارسال وابسته.

### R02 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: E03.1، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_cookies.py#L20-L25)
- مسئله: استفاده از ID داخلی برای نام واقعی کوکی؛ محدود به ۶۴ کاراکتر و حروف/اعداد/خط تیره/زیرخط. token معتبر RFC 6265 دامنه وسیع‌تری دارد.
- اصلاح عمومی پیشنهادی: جدا کردن شناسه داخلی از grammar نام روی wire؛ حد منابع مستند؛ نام دقیق مصوب.
- آزمون پذیرش معتبر: نام foo.bar و نام دارای کاراکتر token مجاز؛ هدر دقیق.
- آزمون رد نامعتبر: فاصله، delimiter غیرمجاز، CRLF، نام خارج سیاست.

### R03 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: E03.1، E03.2، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_cookies.py#L144-L175)
- مسئله: VALUE مشترک کوکی را به ۱ تا ۵۱۲ و مجموعه محدود کاراکترها تقلیل می‌دهد؛ cookie-octet و empty value معتبر گسترده‌ترند.
- اصلاح عمومی پیشنهادی: validator اختصاصی cookie-octet و semantics quoted/empty با ظرفیت policy؛ عدم تبدیل empty به deletion.
- آزمون پذیرش معتبر: مقدار خالی غیرحذفی، درصد، colon و مقدار بالاتر از ۵۱۲ زیر بودجه؛ مقایسه هدر واقعی.
- آزمون رد نامعتبر: مقدار شامل CRLF/semicolon نامجاز، expiry/deletion و اندازه بالای بودجه.

### R04 — NECESSITY_UNRESOLVED

- الزام‌ها: E03.1، A02.1، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_cookies.py#L20-L25)
- مسئله: مسیر فقط ASCII زیرمجموعه و ۲۵۶ طول؛ مبنای ضرورت عمومی احراز نشده.
- اصلاح عمومی پیشنهادی: مبنای grammar، canonical path و path-match دقیق استاندارد؛ سقف فقط سیاست مستند.
- آزمون پذیرش معتبر: مسیر percent-encoded مجاز، طول بیشتر در ظرفیت؛ مقایسه scope.
- آزمون رد نامعتبر: مسیر نامنطبق، delimiter/control و ارسال خارج origin.

### R05 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: E02.4، E04.1، F03.1، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_plan.py#L554-L560)
- مسئله: توکن raw HTML به alphabet ثابت محدود و binding header نیز VALUE عمومی دارد؛ معیار طول/charset را قراردادی می‌داند.
- اصلاح عمومی پیشنهادی: validator per-source/placement با semantics صحیح bytes؛ ممنوعیت injection و expiry مستقل.
- آزمون پذیرش معتبر: توکن با punctuation مجاز قرارداد، طول/encoding متفاوت در دو profile.
- آزمون رد نامعتبر: توکن malformed طبق schema، CRLF هدر، stale و cross-session.

### R06 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: B06.1، B05.1، B09.1، F01.1، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_result.py#L122-L139)
- مسئله: مسیر document HTML/text همیشه UTF8 و XML به safe_xml محدود؛ مسیر decoder دارای پشتیبانی BOM/charset جداست؛ رفتار تمام مسیرها یکسان نیست.
- اصلاح عمومی پیشنهادی: یک مسیر مشترک تشخیص charset طبق نوع رسانه، precedence مصوب، decode strict و حفظ bytes؛ بدون اجرای محتوا.
- آزمون پذیرش معتبر: HTML/text غیر UTF8 مصوب، XML UTF16 و BOM، فارسی و چند charset.
- آزمون رد نامعتبر: تعارض declarations طبق policy، invalid byte، DTD/XXE و over budget.

### R07 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: D03.1، D03.2، D03.3، G05.1، U05
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_plan.py#L483-L527)
- مسئله: فقط هفت نوع control، پیش از ارزیابی successful بودن؛ انواع HTML معتبر و skip کنترل غیرارسالی پوشش کامل ندارند.
- اصلاح عمومی پیشنهادی: successful controls طبق استاندارد و submitter مصوب، dynamic state فقط با شاهد مجاز؛ native browser oracle.
- آزمون پذیرش معتبر: email/tel/url/date/range و textarea، control بیرون فرم و submitter معتبر؛ ترتیب دقیق.
- آزمون رد نامعتبر: disabled/unchecked/submitter نامجاز، file بدون مجوز، override خارج scope.

### R08 — NECESSITY_UNRESOLVED

- الزام‌ها: D05.1، A05.6، U08
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_fields.py#L10-L23)
- مسئله: سقف CAPACITY سراسری با default جدا هست ولی مبنای ظرفیت واقعی تمام مقادیر احراز نشده؛ سقف‌های موازی در read_plan و source نیز باقی‌اند.
- اصلاح عمومی پیشنهادی: اندازه‌گیری و inventory همه حدها؛ تفکیک hard safety bound، default و budget و امکان سیاست متناسب؛ حذف کور ممنوع.
- آزمون پذیرش معتبر: همان داده زیر بودجه بزرگ‌تر، مرز دقیق، accounting تجمعی.
- آزمون رد نامعتبر: فراتر از بودجه یا capacity ایمن، cancellation، cleanup و no extra send.

### R09 — NECESSITY_UNRESOLVED

- الزام‌ها: E03.1، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_cookies.py#L96-L119)
- مسئله: SimpleCookie و شرط دقیق یک morsel ممکن است extension attribute بی‌اثر را رد کند؛ رفتار برای هر نوع extension هنوز با آزمون واقعی احراز نشده.
- اصلاح عمومی پیشنهادی: جداسازی extension ناشناخته از کوکی جدید و ویژگی امنیتی؛ سیاست explicit ignore/reject و تطبیق jar.
- آزمون پذیرش معتبر: extension بی‌اثر مجاز در policy با همان cookie semantics.
- آزمون رد نامعتبر: ابهام parser، unknown security-affecting attribute، cookie نامصوب.

### R10 — NECESSITY_UNRESOLVED

- الزام‌ها: E03.1، E03.2، G04.1، G06.1، U06، U12
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/scripts/owner_branches.py#L184-L205)
- مسئله: تمام Secureها required و در full هر چهار required؛ ضرورت کاربردی همه از HAR پالایش‌شده ثابت نشده.
- اصلاح عمومی پیشنهادی: required/optional/ignore فقط از قرارداد و شاهد مستقل؛ پروفایل بانک را از رفتار عمومی جدا نگه دار.
- آزمون پذیرش معتبر: optional absent بدون تغییر scope؛ required و optional present.
- آزمون رد نامعتبر: required غایب یا expired، ارسال cookie ignore/نامصوب.

### R11 — STATIC_DEFECT

- الزام‌ها: B01.1، B03.1، G01.1، G04.1، U10
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/scripts/owner_branches.py#L40-L74)
- مسئله: field.get(value, empty) فیلد غایب را با خالی برابر می‌کند؛ ValueError ناشی از syntax هم مسیر تشخیصی مشخص ندارد؛ ambiguity policy درباره params-only نیاز بازبینی مستقل.
- اصلاح عمومی پیشنهادی: نمایش canonical raw و params با presence صریح؛ decoding واحدِ معلوم، نه حدس و نه merge؛ error typed.
- آزمون پذیرش معتبر: empty موجود، absent قابل تشخیص، literal plus و percent با representation مشخص.
- آزمون رد نامعتبر: مغایرت واقعی، percent malformed، UTF8 invalid، redacted unknown.

### R12 — NECESSITY_UNRESOLVED

- الزام‌ها: F01.2، F02.2، F02.3، U07
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_result.py#L207-L217)
- مسئله: صرف role=alert یا نام captcha یا وجود input password رد کل صفحه را فعال می‌کند. F01.2 عمداً رد خطای واقعی حتی کنار جدول را لازم می‌داند؛ حذف کور detector نقض معیار است.
- اصلاح عمومی پیشنهادی: تشخیص app-error/blocked با شواهد قراردادی مثبت، تمایز هشدار بی‌اثر از مانع واقعی؛ هیچ دورزدن CAPTCHA یا login.
- آزمون پذیرش معتبر: هشدار اطلاع‌رسانی بی‌اثر و جدول عمومی معتبر در fixture مستقل.
- آزمون رد نامعتبر: صفحه challenge/login/maintenance واقعی با جدول ظاهراً معتبر؛ no further dispatch.

### R13 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: A04.2، E02.5، U02، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_wire.py#L27-L33)
- مسئله: trailer فقط سه نام ثابت، در حالی که معیار trailer نام اختصاصی مجاز و چندمقداری می‌خواهد.
- اصلاح عمومی پیشنهادی: header grammar و trailer policy نام‌دار مستقل از کد؛ forbid reserved و بودجه؛ preserve ordered values.
- آزمون پذیرش معتبر: دو trailer اختصاصی متفاوت و تکرار مجاز در H1/H2/H3.
- آزمون رد نامعتبر: trailer ممنوع/مفقود یا مبهم و قطع قبل terminal.

### R14 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: A05.4، A05.6، U02، U08
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_wire.py#L89-L93)
- مسئله: Zstd frame_content_size نامعلوم را به ceiling مقایسه و decode یک frame با no extra data؛ معیار frame بدون content-size و چند frame می‌خواهد.
- اصلاح عمومی پیشنهادی: decoder جریانی bounded با مدیریت frame sequence و window limit مستند طبق RFC 8878/9659، خروجی دقیق.
- آزمون پذیرش معتبر: frame بدون size، چند frame معتبر و window مصوب.
- آزمون رد نامعتبر: truncation، dictionary نامصوب، window/decoded over budget.

### R15 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: B02.1، D02.1، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_fields.py#L74-L85)
- مسئله: همه $ref و pattern و patternProperties حتی refs محلی و schema مصوب ممنوع؛ B02.1 صریحاً pattern و local refs می‌خواهد.
- اصلاح عمومی پیشنهادی: JSON Schema validator موجود با registry local pinned و no external retrieval؛ regex/resource controls متناسب.
- آزمون پذیرش معتبر: local $defs/$ref، pattern و composition معتبر draft مصوب.
- آزمون رد نامعتبر: ref خارجی غیرمجاز، unsafe regex budget، invalid instance.

### R16 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: E02.2، E02.3، E02.5، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_plan.py#L55-L94)
- مسئله: XPath فقط . / نام‌های محدود بدون namespace/attribute؛ CSS فقط tag.id/class و سه attr family، header extractor allowlist ثابت. معیار namespace و selector متنوع/multiple می‌خواهد.
- اصلاح عمومی پیشنهادی: selector policy صریح و bounded بر library معتبر؛ allowlist per profile برای header، optional/cardinality typed.
- آزمون پذیرش معتبر: XPath namespace و attribute/text، CSS descendant/data/multiple values، header مصوب جدید.
- آزمون رد نامعتبر: ambiguous required scalar، external XPath function، malformed selector و secret خارج scope.

### R17 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: A02.3، F03.2، U06، U07
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_plan.py#L375-L396)
- مسئله: مقدار dynamic query باید enum تک‌عضوی برابر URL ثابت باشد و next_url تمام آدرس‌ها را پیشاپیش enumerate کند؛ معیار schema-based runtime unknown values را مقرر کرده.
- اصلاح عمومی پیشنهادی: مجوز Host مقید origin/path/query schema و provenance؛ هر مقصد runtime مجدداً canonicalize و validate؛ exact mode حفظ.
- آزمون پذیرش معتبر: دو nonce/query ناشناخته قبل approval اما valid، continuation مجاز غیر enumerate.
- آزمون رد نامعتبر: origin/path/schema خارج grant، query اضافی، tamper، replay.

### R18 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: B06.8، C09.2، U03، U04
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_payload.py#L519-L576)
- مسئله: SSE در resume شناسه عددی صعودی و در تمام eventها strict_loads JSON؛ معیار opaque id و data text را می‌خواهد.
- اصلاح عمومی پیشنهادی: SSE framing مطابق قرارداد، opaque ID، text data و JSON فقط در protocol profile، replay/expiry policy مستقل.
- آزمون پذیرش معتبر: id رشته‌ای و multiline text، empty id/reset و chunk split مجاز.
- آزمون رد نامعتبر: malformed UTF8 طبق policy، expired cursor، قطع قبل terminal در subscription.

### R19 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: B06.10، C09.1، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_payload.py#L539-L576)
- مسئله: JSON-seq بر newline split و هر خط RS می‌خواهد؛ معیار RFC7464 pretty-printed multi-line را صریحاً مقرر کرده.
- اصلاح عمومی پیشنهادی: parser جریانی RS framing و JSON boundary درست با recovery مصوب؛ distinction NDJSON.
- آزمون پذیرش معتبر: record چندخطی، scalar و split در codepoint/RS.
- آزمون رد نامعتبر: missing RS، truncated final، malformed record و over budget.

### R20 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: B06.11، C09.1، G05.3، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_payload.py#L680-L707)
- مسئله: stream_parts همه chunkها را feed و پس از EOF close و leaf استخراج می‌کند؛ consumer قبل EOF هیچ part نمی‌گیرد.
- اصلاح عمومی پیشنهادی: stream parser/consumer موجود با تحویل bounded part قبل EOF و cleanup؛ نه ساخت stack تازه.
- آزمون پذیرش معتبر: part1 قبل تولید part2/EOF و cancel بعد part1.
- آزمون رد نامعتبر: boundary ناقص، oversize، invalid MIME و no read after cancel.

### R21 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: B07.5، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_payload.py#L78-L90)
- مسئله: TLV فقط integer و UTF8String و int64؛ BER/DER decoder در lines 465+ نیز UTF8String. معیار Boolean/Octet/Bit/OID/Sequence/Set و schema می‌خواهد.
- اصلاح عمومی پیشنهادی: pyasn1 schema مصوب typed با bounds و BER/DER mode جدا؛ نه parser دستی جدید.
- آزمون پذیرش معتبر: golden vectors انواع مذکور و nested/length variants.
- آزمون رد نامعتبر: malformed tag/length، DER noncanonical، budget، schema mismatch.

### R22 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: B07.8، B07.9، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_binary.py#L15-L53)
- مسئله: FlatBuffers و CapnProto فقط string/Text و نام‌های ثابت؛ معیار schema واقعی typed, vector/nested و primitive را مقرر کرده.
- اصلاح عمومی پیشنهادی: schema/generated code یا library مرجع trusted/pinned بدون eval یا class lookup نامطمئن؛ حدود offset/traversal.
- آزمون پذیرش معتبر: integer/bool/binary/vector/nested و non-text fields با golden independent.
- آزمون رد نامعتبر: invalid offset/pointer، unknown schema، over traversal، no raw pass.

### R23 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: C02.4، U04، U06
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_protocol.py#L275-L307)
- مسئله: incremental GraphQL فقط path با index و items append؛ patch data و سایر موقعیت‌های مصوب پشتیبانی نشده‌اند.
- اصلاح عمومی پیشنهادی: پیاده‌سازی patch semantics نسخه مصوب با path/schema/ordering و error mapping مستقل.
- آزمون پذیرش معتبر: defer data merge و stream items index معتبر، چند patch/partial errors.
- آزمون رد نامعتبر: invalid path/index، duplicate ambiguity، missing terminal و cancel.

### R24 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: C03.2، C08.1، U04
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_protocol.py#L108-L116)
- مسئله: JSON-RPC 2 هر عضو را مجبور به id رشته/عدد می‌کند؛ notification بی id طبق معیار مجاز است.
- اصلاح عمومی پیشنهادی: notification و request جدا، correlation id typed، batch mixed write پیش از dispatch رد؛ no invented reply.
- آزمون پذیرش معتبر: notification بدون id و batch request/notification read-only، پاسخ فقط request.
- آزمون رد نامعتبر: write عضو batch، پاسخ غیرمنتظره notification، duplicate/unknown id.

### R25 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: C08.2، C05.2، U04
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_payload.py#L619-L635)
- مسئله: application/http عضو فقط GET و Host-only؛ معیار C08.2 صریحاً می‌گوید نه GET-only، روش POST خواندنی مجاز هم لازم است.
- اصلاح عمومی پیشنهادی: parser مستقل HTTP message + grant تک‌عضو و read-only proof و content/header policy؛ write ممنوع.
- آزمون پذیرش معتبر: GET و POST read-only دقیق approved nested body/headers؛ correlation.
- آزمون رد نامعتبر: write یا method/target خارج scope، framing ambiguous، mixed batch.

### R26 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: F02.1، F02.3، U07
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_result.py#L199-L253)
- مسئله: projection فقط scalar و الزام data-row/data-field مصنوعی برای card؛ schema عمومی nested و selector واقعی طبق معیار پشتیبانی نمی‌شود.
- اصلاح عمومی پیشنهادی: schema typed public projection nested و selector profile با class/provenance؛ no inference/secret leakage.
- آزمون پذیرش معتبر: cards بدون marker، nested object/array و public fields نامتعارف.
- آزمون رد نامعتبر: secret projection، selector ambiguous، missing required/schema mismatch.

### R27 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: F03.3، F03.5، U07
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_plan.py#L917-L938)
- مسئله: keyset فقط عدد و dedup در غیر next_url بر tuple کل فیلدهاست؛ معیار string/time/composite و key-based winner را می‌خواهد.
- اصلاح عمومی پیشنهادی: key schema/comparator و stable dedup identity/winner policy مصوب در تمام modeها.
- آزمون پذیرش معتبر: string/time/composite key و دو record با key یکسان metadata متفاوت.
- آزمون رد نامعتبر: out-of-order/cycle، missing key، type mismatch و conflict طبق policy.

### R28 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: F03.1، F03.4، U07
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_plan.py#L939-L961)
- مسئله: offset empty page با next_value متوقف می‌شود؛ معیار empty middle با continuation مجاز. resume state عمومی هنوز شاهد کافی ندارد.
- اصلاح عمومی پیشنهادی: continuation semantic per profile و safe cursor bound، حفظ partial؛ no implicit restart.
- آزمون پذیرش معتبر: empty middle با continuation واقعی و resume مجاز same context.
- آزمون رد نامعتبر: cursor expired/tampered، cycle/over budget و unauthorized next.

### R29 — NECESSITY_UNRESOLVED

- الزام‌ها: A03.1، A03.2، A03.3، U02
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_plan.py#L156-L205)
- مسئله: application headers ساختار dict و joining list با comma، ASCII و trim؛ header grammar و تکرار هر header یکسان نیست، معیار تکرار طبق قرارداد و encoding مجاز را می‌خواهد.
- اصلاح عمومی پیشنهادی: typed per-header semantics و ordered multi-value فقط where legal؛ reserved/security headers همچنان تحت Host.
- آزمون پذیرش معتبر: header اختصاصی با case و repeated valid، negotiation q list طبق policy.
- آزمون رد نامعتبر: CRLF/NUL، forbidden header، ambiguous duplicates و secret cross-origin.

### R30 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: B07.4، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_payload.py#L457-L461)
- مسئله: DiscardUnknownFields و الزام ByteSize ثابت همه unknown field را رد می‌کند؛ معیار unknown-field policy وابسته به descriptor می‌خواهد.
- اصلاح عمومی پیشنهادی: allow/preserve/skip/reject صریح طبق schema و reference parser، no unsafe interpretation.
- آزمون پذیرش معتبر: بردار unknown field معتبر در profile skip/preserve و known types.
- آزمون رد نامعتبر: unknown تحت reject، invalid wire type/truncation.

### R31 — NECESSITY_UNRESOLVED

- الزام‌ها: E05.1، E05.2، F02.1، U07
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_result.py#L170-L183)
- مسئله: رد همه نام‌های دارای substring card/account/session و نظایر فارسی حتی در schema public؛ ممکن است public product card یا account type را رد کند؛ امنیت افشا ضروری است.
- اصلاح عمومی پیشنهادی: classification مثبت صریح per field و provenance به جای نام تنها؛ redaction canary واقعی، no downgrade.
- آزمون پذیرش معتبر: نام عمومی و مقدار غیرمحرمانه با substring مشابه راز، exact output.
- آزمون رد نامعتبر: حساب/کارت واقعی خصوصی، secret alias و encoded leak.

### R32 — NECESSITY_UNRESOLVED

- الزام‌ها: B04.1، B04.2، B06.11، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_payload.py#L109-L120)
- مسئله: boundary فقط [A-Za-z0-9_-] و طول ۱۲–۷۰؛ حداقل ۱۲ و مجموعه محدود از MIME مجازتر محدودتر است، ضرورت safety باید جدا اثبات شود.
- اصلاح عمومی پیشنهادی: grammar MIME و collision check معتبر با resource limit، header injection guard؛ no arbitrary lower bound.
- آزمون پذیرش معتبر: boundary کوتاه و مجاز و quoted punctuation معتبر، nested MIME.
- آزمون رد نامعتبر: CRLF، collision/ambiguous boundary، malformed و oversize.

### R33 — NECESSITY_UNRESOLVED

- الزام‌ها: B09.1، F01.1، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_fields.py#L26-L30)
- مسئله: فهرست ثابت خانواده charset؛ آیا همه codecهای متنی مقرر در دامنه و حدهای معتبر پوشش دارند باید احراز شود.
- اصلاح عمومی پیشنهادی: registry charset امن مصوب، فقط text codec و strict decode، no transform codec یا unsafe import.
- آزمون پذیرش معتبر: charset استاندارد لازم خارج allowlist فعلی با golden bytes.
- آزمون رد نامعتبر: unknown/non-text codec، malformed bytes و policy conflict.

### R34 — NECESSITY_UNRESOLVED

- الزام‌ها: B07.7، U03
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_thrift.py#L36-L54)
- مسئله: map key فقط scalar و schema نام‌ها/ساختار محدود؛ پشتیبانی واقعی تمامی IDLهای مصوب هنوز احراز نشده.
- اصلاح عمومی پیشنهادی: تعیین دقیق دامنه IDL از compiler/reference SDK و typed keys؛ no arbitrary deserialization.
- آزمون پذیرش معتبر: map/set/list nested مجاز با complex type مطابق IDL مصوب.
- آزمون رد نامعتبر: unknown type، malicious length و wrong field.

### R35 — NECESSITY_UNRESOLVED

- الزام‌ها: B06.6، B06.7، C06.1، U04
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_protocol.py#L29-L53)
- مسئله: SQL/SPARQL AST allowlist کوچک ممکن است query خواندنی مصوب معتبر را رد کند؛ قید منع write/remote SERVICE ضروری است.
- اصلاح عمومی پیشنهادی: grammar profile مستقل و read-only effect proof؛ گسترش صرفاً پس از تأیید semantics، بدون اجرای DB/query engine.
- آزمون پذیرش معتبر: SELECT/ASK/CONSTRUCT/DESCRIBE و read-only variants مصوب با oracle مستقل.
- آزمون رد نامعتبر: write/mixed/locking/unsafe function/SERVICE یا external dataset نامصوب.

### R36 — STATIC_CONTRACT_CONFLICT

- الزام‌ها: F01.2، B05.3، U07
- [شاهد سورس](https://github.com/Brotherlouiee/shahab-mcp/blob/089b5edec1629e164c1e0578ada208007ae6b31e/mcp%20core/src/shahab_mcp_core/read_result.py#L122-L139)
- مسئله: هر key error/errors در JSON و هر element با نام محلی error/fault در XML مساوی app error است؛ می‌تواند داده معتبر در schema باشد. تشخیص fault واقعی ضروری است.
- اصلاح عمومی پیشنهادی: error semantics per protocol/schema و classification صریح؛ نه رد صرف نام در داده.
- آزمون پذیرش معتبر: public record با property/element error در داده مشروع و status معتبر.
- آزمون رد نامعتبر: SOAP Fault، app error واقعی حتی HTTP200 و table ظاهراً معتبر.

## ردیابی تمام ردیف‌ها
| ID | رفتار | وضعیت تاریخی | یافته مرتبط | وضعیت ممیزی |
|---|---|---|---|---|
| A01.1 | HTTP/1.0 | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A01.2 | HTTP/1.1 | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A01.3 | HTTP/2 | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A01.4 | HTTP/3 QUIC | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A01.5 | TLS ALPN CA | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A01.6 | proxy CONNECT SOCKS | PARTIAL | — | PENDING_DETAILED_REVIEW |
| A01.7 | mTLS | PARTIAL | — | PENDING_DETAILED_REVIEW |
| A01.8 | pool cancellation | PARTIAL | — | PENDING_DETAILED_REVIEW |
| A02.1 | URI IDNA path | PARTIAL | R04 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| A02.2 | query multimap | PARTIAL | — | PENDING_DETAILED_REVIEW |
| A02.3 | dynamic query approval | UNVERIFIED | R17 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| A03.1 | application headers | PARTIAL | R29 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| A03.2 | negotiation q | PARTIAL | R29 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| A03.3 | injection | PARTIAL | R29 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| A04.1 | chunked | PARTIAL | — | PENDING_DETAILED_REVIEW |
| A04.2 | trailers | UNVERIFIED | R13 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| A04.3 | 100 continue | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A04.4 | status | PARTIAL | — | PENDING_DETAILED_REVIEW |
| A04.5 | redirect | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A05.1 | gzip | PARTIAL | — | PENDING_DETAILED_REVIEW |
| A05.2 | deflate | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A05.3 | br | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A05.4 | zstd | UNVERIFIED | R14 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| A05.5 | stacked encoding | PARTIAL | — | PENDING_DETAILED_REVIEW |
| A05.6 | expansion bounds | PARTIAL | R08, R14 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| A06.1 | typed errors | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| A06.2 | repeat safe retry | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B01.1 | absent vs empty | UNVERIFIED | R11 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B01.2 | octets | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B01.3 | vendor MIME | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B02.1 | JSON schema | PARTIAL | R15 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B02.2 | decimal | PARTIAL | — | PENDING_DETAILED_REVIEW |
| B02.3 | duplicate keys | PARTIAL | — | PENDING_DETAILED_REVIEW |
| B03.1 | ordered form | PARTIAL | R11 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B04.1 | multipart form files | UNVERIFIED | R32 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B04.2 | mixed related alternative nested | UNVERIFIED | R32 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B04.3 | attachments | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B05.1 | XML namespaces | PARTIAL | R06 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B05.2 | XSD C14N | PARTIAL | — | PENDING_DETAILED_REVIEW |
| B05.3 | SOAP | UNVERIFIED | R36 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B05.4 | MTOM XOP | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B05.5 | DTD guard | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B06.1 | text HTML XHTML | PARTIAL | R06 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B06.2 | CSV TSV | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B06.3 | YAML | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B06.4 | TOML | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B06.5 | INI | PARTIAL | — | PENDING_DETAILED_REVIEW |
| B06.6 | SQL | UNVERIFIED | R35 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B06.7 | SPARQL | UNVERIFIED | R35 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B06.8 | SSE | UNVERIFIED | R18 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B06.9 | NDJSON | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B06.10 | JSON-seq | UNVERIFIED | R19 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B06.11 | multipart stream | UNVERIFIED | R20, R32 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B07.1 | CBOR | PARTIAL | — | PENDING_DETAILED_REVIEW |
| B07.2 | MessagePack | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B07.3 | BSON | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B07.4 | Protobuf | UNVERIFIED | R30 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B07.5 | ASN.1 BER DER TLV | UNVERIFIED | R21 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B07.6 | Avro | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B07.7 | Thrift | PARTIAL | R34 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B07.8 | FlatBuffers | UNVERIFIED | R22 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B07.9 | CapnProto | UNVERIFIED | R22 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| B07.10 | Arrow IPC | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B07.11 | fixed record | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B07.12 | length delimiter | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B07.13 | base encodings | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B08.1 | PDF | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B08.2 | OpenXML | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B08.3 | image | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B08.4 | opaque | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| B09.1 | charset BOM meta | PARTIAL | R06, R33 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C01.1 | REST | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C01.2 | custom RPC | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C02.1 | GraphQL AST | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C02.2 | persisted APQ | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C02.3 | batch | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C02.4 | incremental | PARTIAL | R23 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C02.5 | subscription | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C03.1 | JSON-RPC 1 | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C03.2 | JSON-RPC 2 | UNVERIFIED | R24 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C03.3 | XML-RPC | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C03.4 | SOAP WSDL WS-Addressing | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C04.1 | gRPC native | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C04.2 | gRPC-Web | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C04.3 | Connect | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C04.4 | Flight | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C05.1 | OData query | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C05.2 | OData batch | UNVERIFIED | R25 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C05.3 | Elasticsearch OpenSearch | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C05.4 | Solr | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C06.1 | SPARQL | UNVERIFIED | R35 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C06.2 | RDF | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| C07.1 | AMF | BLOCKED | — | PENDING_DETAILED_REVIEW |
| C07.2 | Hessian | BLOCKED | — | PENDING_DETAILED_REVIEW |
| C07.3 | Burlap | BLOCKED | — | PENDING_DETAILED_REVIEW |
| C08.1 | batch correlation | UNVERIFIED | R24 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C08.2 | application/http | UNVERIFIED | R25 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C09.1 | backpressure | UNVERIFIED | R19, R20 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C09.2 | resume | UNVERIFIED | R18 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| C09.3 | WebSocket | NA | — | HISTORICAL_NA_RETAINED_PENDING_SCOPE_REVIEW |
| C09.4 | WebTransport | NA | — | HISTORICAL_NA_RETAINED_PENDING_SCOPE_REVIEW |
| C09.5 | GET EventSource | NA | — | HISTORICAL_NA_RETAINED_PENDING_SCOPE_REVIEW |
| C10.1 | extension manifest | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| D01.1 | ordered fields | PARTIAL | — | PENDING_DETAILED_REVIEW |
| D02.1 | typed transforms | UNVERIFIED | R15 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| D02.2 | lookup | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| D02.3 | internal filters | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| D03.1 | successful controls | UNVERIFIED | R07 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| D03.2 | submit overrides | UNVERIFIED | R07 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| D03.3 | image coordinates | UNVERIFIED | R07 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| D04.1 | hydration | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| D04.2 | browser dependent | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| D05.1 | resource ceilings | UNVERIFIED | R08 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E01.1 | sequence | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E01.2 | branch | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E01.3 | parallel | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E01.4 | HEAD OPTIONS | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E01.5 | origins | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E02.1 | JSON Pointer | PARTIAL | — | PENDING_DETAILED_REVIEW |
| E02.2 | XPath | UNVERIFIED | R16 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E02.3 | CSS meta | UNVERIFIED | R16 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E02.4 | raw HTML token | UNVERIFIED | R05 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E02.5 | trailers | UNVERIFIED | R13, R16 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E02.6 | multipart | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E02.7 | binary | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E02.8 | embedded state | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E03.1 | scoped cookies | PARTIAL | R01, R02, R03, R04, R09, R10 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E03.2 | rotation | UNVERIFIED | R01, R03, R10 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E03.3 | partitioned | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E04.1 | public tokens | UNVERIFIED | R05 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E04.2 | credential provider | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E04.3 | signatures | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| E05.1 | classification | UNVERIFIED | R31 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| E05.2 | redaction | UNVERIFIED | R31 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F01.1 | MIME | UNVERIFIED | R06, R33 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F01.2 | technical failure | UNVERIFIED | R12, R36 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F02.1 | public schema | UNVERIFIED | R26, R31 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F02.2 | table spans | UNVERIFIED | R12 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F02.3 | cards | UNVERIFIED | R12, R26 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F03.1 | cursor | PARTIAL | R05, R28 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F03.2 | link | PARTIAL | R17 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F03.3 | keyset | UNVERIFIED | R27 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F03.4 | resume | UNVERIFIED | R28 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F03.5 | dedup | UNVERIFIED | R27 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| F04.1 | SDK registry | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| G01.1 | observations | PARTIAL | R11 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| G02.1 | 57 pairs | PARTIAL | — | PENDING_DETAILED_REVIEW |
| G03.1 | 20 records | PARTIAL | — | PENDING_DETAILED_REVIEW |
| G04.1 | local HAR | UNVERIFIED | R10, R11 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| G05.1 | large form | UNVERIFIED | R07 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| G05.2 | RPC session | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| G05.3 | binary stream | UNVERIFIED | R20 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| G06.1 | owner drafts | PARTIAL | R10 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U01 | Inventory integrity | PARTIAL | — | PENDING_DETAILED_REVIEW |
| U02 | HTTP versions and TLS | PARTIAL | R13, R14, R29 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U03 | Codec evidence | PARTIAL | R06, R15, R18, R19, R20, R21, R22, R30, R32, R33, R34 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U04 | Read protocols | PARTIAL | R18, R23, R24, R25, R35 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U05 | Ordered controls | PARTIAL | R07 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U06 | Flow and session | PARTIAL | R01, R02, R03, R04, R05, R09, R10, R13, R16, R17, R23 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U07 | Projection and paging | PARTIAL | R12, R17, R26, R27, R28, R31, R36 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U08 | Budgets and denials | PARTIAL | R08, R14 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U09 | Compatible interactions | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| U10 | Sanitized catalogue | PARTIAL | R11 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U11 | Trusted extensions | UNVERIFIED | — | PENDING_DETAILED_REVIEW |
| U12 | Owner launcher | PARTIAL | R10 | FINDINGS_LINKED_FULL_SEMANTIC_REVIEW_OPEN |
| U13 | Historical regression | PARTIAL | — | PENDING_DETAILED_REVIEW |
| U14 | Build identity | PARTIAL | — | PENDING_DETAILED_REVIEW |
| U15 | Layer ownership | PARTIAL | — | PENDING_DETAILED_REVIEW |

## گام بعد بر مبنای Q07
ابتدا ردیف‌های باقی‌مانده و رفتارهای کامل ردیف‌های مرتبط، به‌ویژه سایر codecها و مسیرهای transport/Host/extension، با متن کامل معیار، مسیر واقعی اجرا، آزمون و oracle بررسی شوند. معیار A10 در قرارداد زیرمأموریت session-cookie-v3 با شاهد واقعی متعارض است: زیرحالت duplicate_attribute کلی به تکرار بی‌تعارض معتبر، تعارض امنیتی و malformed تفکیک شود؛ استاندارد و policy تعیین‌کننده‌اند. برای همه قیود اثبات‌شده، inventory نسخه ۴ و بردار/جهش دوطرفه طراحی و pin مستقل مالک دریافت شود؛ کد و آزمون سپس اجرا شوند. هیچ معیار تاریخی بازنویسی نشده و هیچ live جدیدی انجام نشده است. در این checkpoint ادعای رفع همه محدودیت‌های محصول یا پذیرش ۱۶۵ الزام نداریم.
