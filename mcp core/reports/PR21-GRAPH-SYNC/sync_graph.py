#!/usr/bin/env python3
"""PR21 incremental semantic re-extraction from exact approved prior evidence and current source.
Historical graph is a comparator, not the source of new claims. Run with Graphify 0.9.124.
"""
import argparse, collections, copy, difflib, hashlib, importlib.metadata, importlib.util, json, pathlib, re, shutil, subprocess, sys
P='BANK_PUBLIC_MCP_DEVELOPMENT_PLAYBOOK.md'; L='SHAHAB_MCP_ENGINEERING_LESSONS.md'
SOURCES=(P,L); PREV='42c514009eb5639837bcb3caf6f45fe0b29cfe8d713a017a6e22661bb7c53f7d'; SOURCE_COMMIT='4a5dedfb5a7bbd33d22e288c6385f5bdddee552c'
PFX='docs_bank_public_mcp_development_playbook_'; LFX='docs_shahab_mcp_engineering_lessons_'
PREFIX='docs_bank_public_mcp_development_playbook_quality_'; LPREFIX='docs_shahab_mcp_engineering_lessons_pr20_'

def require(ok,msg):
 if not ok: raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def ranges(nums):
 ns=sorted(set(nums));require(bool(ns),'empty source reference');out=[];a=b=ns[0]
 for n in ns[1:]:
  if n==b+1:b=n
  else:out.append(str(a) if a==b else f'{a}-{b}');a=b=n
 out.append(str(a) if a==b else f'{a}-{b}');return ','.join(out)
def sig(e):return (e['source'],e['relation'],e['target'])

# Source-derived semantic claims. The actual source lines are attached by the builder.
# Keys are stable concept names, not ordinals. No new policy or acceptance is inferred.
NEW_NODES=[
 ('governance',P,136,'حاکمیت کیفیت مأموریت و دامنه مصوب — Q01–Q09 mission quality governance','همه مأموریت‌های بانک، جعبه‌ابزار، هارنس و قالب؛ دامنه عمومی فراتر از نمونه بانک؛ ابهام مجوز حذف الزام نیست؛ قیود مصوب امنیت و معماری و بودجه حفظ می‌شوند.'),
 ('q01_roles',P,138,'Q01 تفکیک مسئولیت طراحی، اجرا و پذیرش — separation of duties','مالک تصویب و پذیرش نهایی؛ ChatGPT طراحی مستقل و ممیزی سورس/آزمون؛ Codex اجرا و پیشنهاد بدون اختیار پذیرش؛ نویسنده معیار هم باید آن را مستقل بررسی کند.'),
 ('q02_frozen_criteria',P,140,'Q02 تثبیت معیارهای پذیرش قبل از توسعه — frozen criteria','شناسه الزام، دامنه رفتاری، ورودی/خروجی، شرایط، تعاملات، آزمون مثبت/منفی/مرزی/ترکیبی، oracle و شرط قبولی قبل از نخستین تغییر؛ شناخت فقط‌خواندنی مجاز و نمونه‌سازی محدود مصوب جدا.'),
 ('independent_pins',P,140,'هش مستقل مالک و ثبات قرارداد — independent owner pins','هش معیار، آزمون، fixture، oracle، assertion، inventory، runner و مخرج در checkpoint؛ مرجع تصویب خارج از اختیار شاخه مجری؛ خودبازنویسی فایل و هش اثبات ثبات نیست.'),
 ('proportional_test_design',P,140,'طراحی متناسب آزمون توسط طراح مستقل — proportional coverage','تعداد و نوع آزمون متناسب با رفتار و ریسک در طراحی مستقل؛ بازاستفاده آزمون معتبر و پرهیز از ترکیب ریاضی نامؤثر؛ هارنس تازه پیش از پذیرش مستقل تطبیق داده شود.'),
 ('q03_no_test_weakening',P,142,'Q03 ممنوعیت تقلیل آزمون و معیار توسط مجری — no weakening','حذف، skip، xfail، جایگزینی یا تضعیف الزام، oracle، assertion، runner، مخرج و آستانه ممنوع؛ آزمون تکمیلی جایگزین نیست؛ تغییر فنی آزمون تثبیت‌شده فقط Q07؛ آزمون توسعه‌ای غیرمرجع فاقد اثر تقلیلی آزاد.'),
 ('q04_behavior_traceability',P,144,'Q04 جامعیت رفتار و ماتریس ردیابی — coverage traceability','الزام → رفتار → مسیر واقعی کد → آزمون → assertion/انتظار → شاهد → نتیجه؛ مخرج ثابت؛ نمونه، پروفایل، شمارش و round-trip خودسازگار اثبات کل نیست؛ قابلیت عمومی با نیاز یک بانک محدود نمی‌شود.'),
 ('q05_independent_oracle',P,146,'Q05 مرجع مستقل تشخیص صحت — independent oracle','بند استاندارد، بردار مرجع، پیاده‌سازی مستقل، داده واقعی مجاز یا انتظار مستقل بازبینی‌شده؛ fixture معتبر مجاز؛ HTTP 200 یا تولید expected از کد تحت آزمون کافی نیست؛ ابزار خاص تحمیل نشود.'),
 ('q06_three_levels',P,148,'Q06 اعتبارسنجی سه سطح مستقل L1 L2 L3 — independent validation','برای هر الزام سه حکم جدا با شاهد و نسخه؛ هیچ سطح جای سطح دیگر نیست؛ گیت‌های زنده، امنیت و رگرسیون جدا؛ شواهد معتبر نامتأثر قابل بازاستفاده؛ ممیزی فقط‌خواندنی بدون شاهد UNVERIFIED.'),
 ('l1_implementation',P,148,'L1 وجود پیاده‌سازی در مسیر واقعی محصول — implementation presence','مسیر واقعی محصول و artifact مورد آزمون باید وجود داشته باشد.'),
 ('l2_required_tests',P,148,'L2 اجرای موفق همه آزمون‌های الزامی مصوب — execution success','اجرای همه آزمون‌های مقرر در محیط لازم؛ شکست یا اجرا نشدن پنهان نشود.'),
 ('l3_adequacy',P,148,'L3 کفایت پیاده‌سازی و آزمون در کل دامنه — semantic adequacy','سورس، assertion، داده آزمون، oracle، رفتار و تعاملات در برابر الزام و استاندارد بررسی شوند؛ CI سبز و شمارش جای حکم مستقل نیست.'),
 ('q07_change_control',P,150,'Q07 تغییر رسمی معیار و استثنا — approved change control','مجری فقط پیشنهاد با متن، شاهد، مرجع، رفتار متأثر، گزینه‌ها، آثار و بازآزمون می‌دهد؛ بررسی ChatGPT و تأیید مالک، نسخه/هش تازه؛ تاریخ و شواهد نامتأثر حفظ؛ مانع به PASS تبدیل نشود.'),
 ('safe_stop_not_pass',P,150,'توقف ایمن فوری و وضعیت واقعی مانع — safe stop is not pass','عملیات ناامن یا غیرمجاز فوری متوقف؛ بخش متأثر GAP/PARTIAL/BLOCKED/UNVERIFIED/FAIL/NOT_RUN و بخش مستقل مجاز در بودجه ادامه یابد؛ توقف مجوز حذف الزام نیست.'),
 ('q08_no_self_acceptance',P,152,'Q08 ممنوعیت خودپذیری و تصمیم نهایی مالک — no self acceptance','PASS_NEW/PASS_EXISTING مجری ادعای نامزد؛ commit و artifact و معیار و شواهد؛ BLOCKED/SKIP/XFAIL/NOT_RUN به PASS تبدیل نشوند؛ فقط مالک merge/tag/release؛ استثنای مصوب جدا از PASS فنی.'),
 ('q09_no_arbitrary_limits',P,154,'Q09 منع محدودسازی خودسرانه و آزادی مهندسی — no arbitrary restriction','ابزار، الگوریتم، کتابخانه، ساختار داخلی و ترتیب مستقل آزاد در قرارداد؛ قید تقلیلی جدید از جمله سقف، allowlist، نوع، نسخه یا شرط اضافی با ادعای ضرورت مجاز نیست و Q07 لازم است؛ قید مصوب و استاندارد با شاهد و امنیت پابرجا.'),
 ('execution_budget_not_product_cap',P,154,'بودجه اجرا با سقف قابلیت عمومی متفاوت است — runtime budget vs product cap','سهمیه یک اجرای مجاز مجوز سقف مصنوعی ظرفیت عمومی نیست؛ پیکربندی باید دامنه مصوب را پشتیبانی کند؛ منابع نامحدود و unsafe مجاز نیست.'),
 ('existing_workflow_and_history',P,156,'بازاستفاده plan و ledger و حفظ تاریخچه معیار — existing workflow','مالکیت نسخه مصوب از کد مجری جدا؛ plan، ماتریس، checkpoint و ledger موجود؛ در مأموریت جاری فاقد معیار L3 باز و نسخه تکمیلی مصوب؛ پذیرش پیشین خودکار تأیید/رد نشود.'),
 ('machine_gate_trust_boundary',P,156,'کنترل ماشینی mission_gate.py و مرجع trusted — preflight review release-check','کنترل بایتی/ساختاری قرارداد و شواهد؛ verifier مستقل و pin مالک؛ نه داور معنایی، احراز هویت، صدور مجوز یا حفاظت سروری؛ فقدان کنترل مستقل پذیرش را باز می‌گذارد.'),
 ('l3_audit_standard',P,160,'استاندارد ممیزی مستقل تمام رفتارها — six-dimension L3 review','همه رفتارهای الزامی، نه نمونه؛ طراحی دامنه، oracle و اثربخشی پیش از توسعه؛ هیچ درصد mutation، تعداد تست یا ابزار ثابت عمومی؛ استثنا از قبل مصوب یا Q07.'),
 ('l3_six_independent_findings',P,162,'شش حکم مستقل با شاهد همان commit — six review findings','برای هر رفتار، شش حکم مستقل با دلیل و ارجاع به شاهد همان commit ثبت شوند.'),
 ('l3_scope',P,166,'محور scope ممیزی L3 — scope coverage','تطبیق همه خانواده‌ها، شرایط، خطا و ترکیب‌های مؤثر؛ عدم حذف رفتار و مخرج.'),
 ('l3_actual_implementation',P,167,'محور implementation ممیزی L3 — real implementation','مسیر واقعی کد، پیکربندی، dispatch، artifact نصب‌شده، stub، bypass، raw passthrough و رفتار محدود به fixture بررسی شوند.'),
 ('l3_assertions',P,168,'محور assertions ممیزی L3 — test conditions','خواندن assertion و داده؛ سنجش دقیق ورودی/خروجی و خطا/مرز/تعامل به جای نام تست.'),
 ('l3_oracle',P,169,'محور oracle ممیزی L3 — oracle independence','انتظار به استاندارد/مرجع مستقل متصل؛ خودسازگاری و شمارش و expected از خود کد کافی نیست.'),
 ('l3_limits_interactions',P,170,'محور limits_and_interactions ممیزی L3 — constraints and composition','قید واقعی کد و سیاست امنیتی با دامنه مصوب؛ سقف، شرط، خانواده پشتیبانی‌نشده و اثر ترکیب؛ عدم تعامل با ارجاع به قرارداد.'),
 ('l3_effectiveness',P,171,'محور effectiveness ممیزی L3 — test effectiveness','نقص جهشی/تزریق خطای مصوب یا روش جایگزین مستقل از قبل مصوب؛ شواهد واقعی و علت مرتبط شکست.'),
 ('l3_review_evidence',P,173,'شش حکم مستقل و شواهد ممیز — review evidence','یافته و علت هر محور؛ نامعلوم/ناقص یا شاهد مفقود PASS نیست؛ همه محورها و L1/L2 لازم؛ کنترل بایتی کافی نیست.'),
 ('mutation_fault_contract',P,175,'مشخصات منجمد نقص عمدی — mutation fault case','نقص نقض رفتار مصوب، مسیر تغییر مجاز، آزمون، lane و انتظار شکست قبل از توسعه در قرارداد نسخه ۲؛ نمونه‌های cookie rotation و codec و رکورد فقط در دامنه.'),
 ('mutation_detected_assertion',P,175,'کشف نقص با assertion مرتبط — killed vs surviving mutant','baseline باید PASS و mutant همان assertion را نقض کند؛ crash، skip، xfail، شکست نامرتبط یا تغییر آزمون کشف نقص نیست؛ diff واقعی و raw log بررسی شوند.'),
 ('mutation_isolation',P,175,'محیط جدا و ایمن آزمون جهشی — isolated mutation','بدون تماس واقعی نامصوب؛ نسخه معیوب وارد محصول یا شاخه پایدار نشود.'),
 ('effectiveness_alternative',P,175,'روش جایگزین مستقل و منجمد اثربخشی — approved alternative','از ابتدا روش، دلیل، مشخصات و شواهد مصوب؛ بردار ناسازگار یا آزمون منفی مستقل؛ fault ناموفق بدون Q07 جایگزین نشود.'),
 ('contract_v2_effectiveness',P,177,'قرارداد نسخه ۲ mission gate و نسخه ۱ تاریخی — schema v2','inventory مصوب محورها و fault؛ عبور نقص یا تغییر فایل منجمد یا فقدان شاهد رد/باز؛ v1 فقط preflight خواندنی؛ verifier مولد جهش یا داور معنایی نیست.'),
 ('github_independent_merge',P,181,'استقلال کنترل ادغام GitHub و تأیید مالک — merge governance','PR و تأیید همان SHA؛ حساب/مجوز مستقل، قواعد و verifier خارج اختیار مجری؛ CODEOWNERS و ruleset پس از تفکیک و احراز فعال شوند.'),
 ('github_trusted_status',P,181,'منبع status مستقل برای hard machine gate — GitHub App','App مستقل یا required workflow خارج اختیار مجری؛ status شاخه نامزد یا credential مجری شاهد مستقل نیست؛ بدون منبع، release-check مستقل و تأیید مالک؛ وضعیت سروری UNVERIFIED/BLOCKED.'),
 ('github_readback_no_bypass',P,181,'readback حفاظت سروری و آزمون عدم bypass — branch protection verification','تنظیمات مدیریتی و هویت مستقل لازم؛ صرف CODEOWNERS اثبات حفاظت نیست؛ قید تازه محصول ایجاد نشود.'),
 ('security_test_reuse',P,205,'بازاستفاده آزمون امنیت فقط برای مسیر مشترک — shared test coverage','نگاشت واقعی به همه الزامات؛ bypass و رفتار متمایز طبق معیار مستقل؛ تعداد اجرا معیار کفایت نیست؛ POST خواندنی دقیق SD-D02 و رد Write برقرار.'),
 ('parser_assertion_complete',P,206,'رگرسیون parser با assertion مستقل همه رفتارها — parser regression','raw همان بانک، نرخ/واحد/قید/جدول/PDF/XML/UTF8 طبق معیار مصوب؛ داده مصنوعی با oracle مستقل فنی مجاز، نه جای شاهد زنده.'),
 ('approved_optional_scope',P,224,'اختیاری صریح مصوب و فقدان منبع مستقل — optional capability','فقدان منبع اختیاری فقط با شاهد مستقل و معیار مصوب؛ محدودیت واقعی منبع از parser جدا؛ شکاف الزامی PARTIAL/BLOCKED یا وضعیت واقعی؛ خارج دامنه Q07.'),
 ('source_scope_and_fields',P,116,'فیلد تخصصی خدمت طبق قرارداد مصوب — required service fields','fallback صادقانه؛ نقص فیلد الزامی PASS نیست؛ index و روابط فرزند حفظ.'),
 ('lessons_ocr_scope',L,106,'OCR روش مهندسی است نه مجوز حذف پوشش — OCR completeness','PDF/XLSX عمومی؛ متن ناخوانا معتبر نیست؛ اگر رفتار مصوب بدون OCR یا روش دیگر محقق نشود نقص باز است.'),
 ('lessons_budget_scope',L,168,'سهمیه میزبان و ظرفیت عمومی cache/parallel — approved interactions','بودجه اجرا از قرارداد؛ سقف مصنوعی محصول ممنوع؛ Cache و موازی‌سازی در تعاملات مصوب؛ خارج الزام آزادی روش؛ حذف به ادعای عدم نیاز ممنوع.'),
 ('lessons_positive_witness',L,180,'یک شاهد مثبت فقط رفتار آزموده‌شده را ثابت می‌کند — witness sufficiency','برای همه رفتارهای الزامی شاهد و assertion مستقل؛ کفایت قابلیت مرکب در L3؛ replay و آزمون منفی جای live نیست.'),
 ('lessons_required_test_families',L,190,'همه آزمون‌های مصوب رفتار — positive negative boundary combination','همه رفتارها با oracle مستقل؛ مجری حق تعیین یک‌طرفه کفایت یا تغییر لازم‌ها ندارد؛ بازاستفاده معتبر رگرسیون.'),
 ('lessons_metrics',L,270,'شاخص عملکرد با مخرج و آستانه مصوب — measurement governance','دقت، پوشش، موفقیت، درخواست و حجم طبق معیار؛ تغییر مخرج/آستانه ممنوع؛ سرعت بدون صحت و پوشش کافی نیست.'),
 ('lessons_governance_precedence',L,176,'تقدم قواعد حاکمیت بر توصیه‌های تاریخی — governance precedence','حداقل پیاده‌سازی، صرفه‌جویی و نمونه‌برداری تنها با حفظ تمام رفتارهای مصوب معتبر؛ اختیار تقلیل الزام و تأیید استثنا به مجری واگذار نمی‌شود.'),
 ('pr20_problem',L,216,'درس PR20 تفاوت دامنه آزمون و ادعای POST dev5 — false pass','آزمون محدود Cookie و فرم مصنوعی، محدودیت سورس و ماتریس؛ ۵۷ زوج/۲۰ رکورد مصنوعی سازگاری واقعی گردشگری یا جامعیت فرم را ثابت نمی‌کند.'),
 ('pr20_observed_cause',L,218,'درس PR20 نقص freeze تاریخی و استثنای مبهم — observed governance gap','freeze و تفکیک offline/live جلوی assertion محدود و تعمیم L1/L2 به L3 را نگرفت؛ واژه‌های مبهم نیازمند اختیار تصویب؛ انگیزه مجری اثبات نشده.'),
 ('pr20_cookie_policy',L,220,'درس PR20 Cookie Secure و HTTPS — avoid arbitrary cookie restriction','عدم Secure به تنهایی ناامن بودن همه استفاده‌های HTTPS را ثابت نمی‌کند؛ استاندارد، scope و سیاست مصوب جدا؛ مجوز پذیرش Cookie ناامن یا تغییر سیاست POST نیست.'),
 ('pr20_conditional_parallel',L,220,'درس PR20 جریان شرطی و موازی طبق قرارداد — conditional parallel','ملاک کاربرد قرارداد مصوب است نه ترجیح مجری؛ معیار تاریخی POST فقط نسخه تکمیلی مصوب؛ توقف ناامن مجاز ولی عدم تحقق PASS نیست.'),
 ('pr20_evidence_limits',L,222,'درس PR20 مرز شاهد ممیزی و پذیرش واقعی — evidence limitation','شاهد ماتریس dev5، read_cookies، test_r01، test_unified و CI Windows؛ ممیزی ایستا و CI، نه اثبات کل بانک یا رفع نقص dev5 یا پذیرش POST. طراحی/ممیزی ChatGPT، اجرا Codex، پذیرش مالک.')]

# Relationship directions below are propositions anchored in the exact cited lines.
NEW_EDGES=[
 ('governance','defines','q01_roles',P,138),('governance','defines','q02_frozen_criteria',P,140),('governance','defines','q03_no_test_weakening',P,142),('governance','defines','q04_behavior_traceability',P,144),('governance','defines','q05_independent_oracle',P,146),('governance','defines','q06_three_levels',P,148),('governance','defines','q07_change_control',P,150),('governance','defines','q08_no_self_acceptance',P,152),('governance','defines','q09_no_arbitrary_limits',P,154),
 ('q02_frozen_criteria','requires','independent_pins',P,140),('q02_frozen_criteria','requires','proportional_test_design',P,140),('q02_frozen_criteria','requires','q05_independent_oracle',P,140),('q03_no_test_weakening','exception_requires','q07_change_control',P,142),('q04_behavior_traceability','out_of_scope_requires','q07_change_control',P,144),('q06_three_levels','requires','l1_implementation',P,148),('q06_three_levels','requires','l2_required_tests',P,148),('q06_three_levels','requires','l3_adequacy',P,148),('l3_adequacy','requires','q05_independent_oracle',P,148),('l3_adequacy','requires','q04_behavior_traceability',P,148),('q07_change_control','preserves','safe_stop_not_pass',P,150),('q08_no_self_acceptance','requires','q01_roles',P,152),('q09_no_arbitrary_limits','exception_requires','q07_change_control',P,154),('q09_no_arbitrary_limits','distinguishes','execution_budget_not_product_cap',P,154),('governance','uses','existing_workflow_and_history',P,156),('governance','uses','machine_gate_trust_boundary',P,156),('machine_gate_trust_boundary','requires','independent_pins',P,156),('l3_adequacy','requires','l3_audit_standard',P,160),('l3_audit_standard','requires','l3_six_independent_findings',P,162),('l3_audit_standard','requires','l3_scope',P,166),('l3_audit_standard','requires','l3_actual_implementation',P,167),('l3_audit_standard','requires','l3_assertions',P,168),('l3_audit_standard','requires','l3_oracle',P,169),('l3_audit_standard','requires','l3_limits_interactions',P,170),('l3_audit_standard','requires','l3_effectiveness',P,171),('l3_audit_standard','requires','l3_review_evidence',P,173),('l3_review_evidence','requires','l1_implementation',P,173),('l3_review_evidence','requires','l2_required_tests',P,173),('l3_effectiveness','can_use','mutation_fault_contract',P,175),('l3_effectiveness','can_use','effectiveness_alternative',P,175),('mutation_fault_contract','requires','mutation_detected_assertion',P,175),('mutation_fault_contract','requires','mutation_isolation',P,175),('effectiveness_alternative','change_requires','q07_change_control',P,175),('machine_gate_trust_boundary','enforces_structure_of','contract_v2_effectiveness',P,177),('contract_v2_effectiveness','requires','l3_effectiveness',P,177),('q08_no_self_acceptance','requires','github_independent_merge',P,181),('github_independent_merge','machine_gate_requires','github_trusted_status',P,181),('github_independent_merge','requires','github_readback_no_bypass',P,181),('q04_behavior_traceability','requires','security_test_reuse',P,205),('q04_behavior_traceability','requires','parser_assertion_complete',P,206),('q04_behavior_traceability','qualifies','approved_optional_scope',P,224),('q04_behavior_traceability','requires','source_scope_and_fields',P,116),('q09_no_arbitrary_limits','qualifies','lessons_ocr_scope',L,106),('q09_no_arbitrary_limits','qualifies','lessons_budget_scope',L,168),('q06_three_levels','requires','lessons_positive_witness',L,180),('q04_behavior_traceability','requires','lessons_required_test_families',L,190),('q03_no_test_weakening','qualifies','lessons_metrics',L,270),('lessons_governance_precedence','references','governance',L,176),('pr20_problem','has_observed_cause','pr20_observed_cause',L,218),('pr20_problem','addressed_by','governance',L,220),('pr20_observed_cause','addressed_by','q06_three_levels',L,220),('pr20_problem','illustrated_by','pr20_cookie_policy',L,220),('pr20_problem','illustrated_by','pr20_conditional_parallel',L,220),('pr20_problem','qualified_by','pr20_evidence_limits',L,222),('pr20_cookie_policy','requires','q09_no_arbitrary_limits',L,220),('pr20_conditional_parallel','change_requires','q07_change_control',L,220),('pr20_evidence_limits','references','q01_roles',L,222),
 # The previously accepted four-member evidence-chain hyperedge is also a source-backed inference: raw-response provenance supports acceptance. This is not an identity or a replacement for independent acceptance.
 ('@'+LFX+'raw_response_evidence_hash','supports','@'+LFX+'mcp_acceptance_evidence_levels',L,(52,180)),
 # Existing nodes explicitly connected by the revised propositions.
 ('@'+PFX+'mission_inputs_and_ambiguity_gate','requires','q02_frozen_criteria',P,13),('@'+PFX+'mission_owner_scope','governed_by','governance',P,136),('@'+PFX+'acceptance_criteria_axes','requires','l3_adequacy',P,219),('@'+PFX+'test_result_classes','qualified_by','q08_no_self_acceptance',P,224),('@'+PFX+'tool_service_details','requires','source_scope_and_fields',P,116),('@'+LFX+'pdf_text_quality_and_ocr','qualified_by','lessons_ocr_scope',L,106),('@'+LFX+'grouped_reads_cache_freshness','qualified_by','lessons_budget_scope',L,168),('@'+LFX+'tests_semantic_vs_smoke','requires','lessons_positive_witness',L,180),('@'+LFX+'mcp_acceptance_evidence_levels','distinguishes','q06_three_levels',L,220),('@'+LFX+'freeze_integrity','qualified_by','q03_no_test_weakening',P,142),('@'+LFX+'performance_measurement','requires','lessons_metrics',L,270),('@'+PFX+'gate_evidence_levels','distinguishes','q06_three_levels',P,148),('@'+PFX+'six_stdio_user_journeys','qualified_by','q04_behavior_traceability',P,208),('@'+PFX+'live_test_and_security_gate','qualified_by','parser_assertion_complete',P,206),('@'+PFX+'core_change_authorization','qualified_by','q09_no_arbitrary_limits',P,39),('@'+PFX+'final_delivery_manifest','requires','machine_gate_trust_boundary',P,156),('@playbook_safety_and_merge_approval_boundary','qualified_by','github_independent_merge',P,181)]

# For changed source lines, this manual adjudication is the semantic re-review basis.
CHANGED_REVIEW={P:{13:'Owner input and ambiguity gate retained; prior approval of acceptance contract added.',39:'Real path proof and independent common-tool change retained; only approved out-of-scope behavior is excluded.',116:'Service-details row retained; required fields governed by approved contract, honest fallback not PASS.',156:'Old security test line now 205: same positive and negative SD-D02 boundary; shared test reuse conditional on full mapping.',157:'Old parser test line now 206: semantic assertion required for all approved behaviors; independent synthetic fixture allowed, not live substitute.',159:'Six STDIO journeys and cold/restart independence retained; approved criteria replace vague sufficiency.',168:'Optional is explicitly approved with independent evidence; required capabilities remain.',170:'Coverage expanded to all approved behaviors/interactions, L3; documented gap not pass.',175:'Status classes/source-vs-parser retained; optional/out-of-scope controlled by approval and Q07.'},L:{98:'PDF retrieval vs text adequacy retained; incompleteness based on approved content, not tool choice.',106:'Public extraction reuse and glyph handling retained; OCR is permitted method, not basis to exclude required content.',168:'Grouping/cache constraints retained; approved host budget is not product cap and required parallel behaviors cannot be omitted.',178:'Positive witness and raw/live boundary retained, one witness no longer proof of entire capability.',179:'Layer-specific fixes and fixed 20Q retained; prohibit expansion outside approved scope, not reduction of generic scope.',188:'Positive/negative independent coverage expanded to all approved behavior families; historical regression remains.',258:'Measurement dimensions retained; approved denominator/threshold and coverage now explicit.'}}

# Legacy hyperedge members are derived from the previously reviewed source extraction/crosswalk and explicit 15-tool table.
HYPER_MEMBERS={
 'public_mcp_tool_surface':[PFX+'tool_'+s for s in ('sitemap','categories','list_pages','read_page','services','service_details','search','documents','read_document','digital_systems','contact','branches','news','rss','faq')],
 'playbook_evidence_based_mission_delivery':[PFX+s for s in ('authoritative_inputs','approved_source_identity','wheel_provenance','evidence_to_mcp_flow','gate_evidence_levels','final_delivery_manifest')],
 'shahab_mcp_engineering_lessons_evidence_chain':[LFX+s for s in ('raw_response_evidence_hash','response_framing_size_schema','retrieval_quality','mcp_acceptance_evidence_levels')]}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--core',type=pathlib.Path,required=True);ap.add_argument('--out',type=pathlib.Path,required=True);args=ap.parse_args()
 core=args.core.resolve();docs=core/'docs';out=args.out.resolve();require(not out.exists(),'fresh output directory required');out.mkdir(parents=True);corpus=out/'corpus';(corpus/'docs').mkdir(parents=True)
 require(importlib.metadata.version('graphifyy')=='0.9.124','unexpected Graphify version')
 audit=core/'reports/TASK-4.1-P4-REMAINING-STATUS/graph-audit'; prior=load(audit/'graph-item-semantic-audit.json'); ledger=load(audit/'source-line-proposition-audit.json'); cross=load(audit/'complete-semantic-crosswalk.json'); prior_extract=load(audit/'extraction/combined-source-extraction.json'); old_by={x['id']:x for x in prior_extract['nodes']}; old_meta=collections.defaultdict(list)
 for x in cross['records']:
  if x['kind']=='node':
   for cid in x['canonical_ids']:old_meta[cid].append(old_by[x['extracted_id']])
 baseline=docs/'Graphify_MCP_Documents_Graph.json';require(sha(baseline)==PREV,'prior graph mismatch');require(prior['hashes']['current_graph_sha256']==PREV,'prior item audit graph mismatch')
 current={};old={};line_map={};changes={};added={};old_rows={};source_hashes={};lineaudit=[]
 for n in SOURCES:
  sf='docs/'+n;rs=sorted([r for r in ledger['records'] if r['source_file']==sf],key=lambda r:r['line']);old_rows[n]={r['line']:r for r in rs};old[n]=[r['text'] for r in rs];require(digest(('\n'.join(old[n])+'\n').encode())==ledger['source_hashes'][sf],'old source audit bytes mismatch:'+n)
  shutil.copyfile(docs/n,corpus/sf);source_hashes[sf]=sha(docs/n);current[n]=(docs/n).read_text(encoding='utf-8').splitlines();line_map[n]={};changes[n]={};added[n]=set()
  for op,i,j,a,b in difflib.SequenceMatcher(a=old[n],b=current[n],autojunk=False).get_opcodes():
   if op=='equal':line_map[n].update({x+1:y+1 for x,y in zip(range(i,j),range(a,b))})
   elif op=='replace' and j-i==b-a:
    for x,y in zip(range(i,j),range(a,b)):line_map[n][x+1]=y+1;changes[n][x+1]=y+1
   elif op=='insert':added[n].update(range(a+1,b+1))
   else:raise ValueError(f'unreviewed source deletion or unequal replacement: {n} {op} {i}:{j} {a}:{b}')
  require(set(changes[n])==set(CHANGED_REVIEW[n]),'unreviewed changed source lines '+n)
  require(len(line_map[n])==len(old[n]),'prior source map incomplete')
 # Comparator is consulted only to preserve already-reviewed display identifiers/precise anchors.
 bg=load(baseline); comparator_nodes={n['id']:n for n in bg['nodes']}
 spec=importlib.util.spec_from_file_location('existing_lookup',core/'scripts/lookup_knowledge.py');lookup=importlib.util.module_from_spec(spec);spec.loader.exec_module(lookup)
 nodes=[];edges=[];hypers=[];item_rows=[];refs=collections.defaultdict(list);olditems=prior['graph_items'];require(len(olditems)==373,'prior semantic audit inventory mismatch')
 def witness(n,nums):
  nums=sorted(set(nums));require(all(1<=i<=len(current[n]) for i in nums),'current locator outside source');return {'source_file':'docs/'+n,'source_location':ranges(nums),'line_numbers':nums,'exact_source_text':[{'line':i,'text':current[n][i-1]} for i in nums]}
 def index_ref(kind,i,ev):
  for v in ev:
   for ln in v['line_numbers']:refs[(v['source_file'],ln)].append({'kind':kind,'id':i,'source_location':v['source_location']})
 # Re-extract accepted semantic propositions against the current source; compare all old witness bytes.
 for it in olditems:
  kind=it['item_type'];iid=it['graph_item_id'];ev=[];affected=[]
  for w in it['source_evidence']:
   n=pathlib.PurePosixPath(w['source_file']).name;nums=w['line_numbers'];require(n in SOURCES and bool(nums),'invalid prior source witness '+iid)
   for row in w['exact_source_text']:
    require(row['text']==old[n][row['line']-1],f'prior witness differs from verified source {iid} {n}:{row["line"]}')
   for ln in nums:
    require(ln in line_map[n],'missing prior anchor')
    if ln in changes[n]:affected.append({'source_file':n,'old_line':ln,'new_line':changes[n][ln],'adjudication':CHANGED_REVIEW[n][ln]})
   v=witness(n,[line_map[n][i] for i in nums]);v['claim_status']=w['claim_status_in_graph'];ev.append(v)
  first=ev[0];common={'source_file':first['source_file'],'source_location':first['source_location']};c='INFERRED' if any(w.get('claim_status')=='INFERRED' for w in ev) or it['graph_origin']=='INFERRED' else 'EXTRACTED';score=1.0 if c=='EXTRACTED' else (0.75 if iid in [LFX+'graph_identity_and_lifecycle --conceptually_related_to--> '+LFX+'link_local_context',LFX+'performance_measurement --conceptually_related_to--> '+LFX+'incremental_capability_workflow'] else 0.85)
  # Preserve independent prior semantic extraction rationale, not text generated by the old graph.
  if kind=='node':
   meta=old_meta.get(iid,[]);m=next((m for m in meta if m.get('rationale')),meta[0] if meta else {})
   r={'id':iid,'label':it['node_label'],'file_type':m.get('file_type','concept'),**common,'source_evidence':ev,'_origin':'semantic'}
   if m.get('rationale') and comparator_nodes[iid].get('rationale'):r['rationale']=m['rationale']
   prior_display=comparator_nodes[iid];pd=pathlib.PurePosixPath(prior_display['source_file']).name;pn=lookup.locs(prior_display['source_location'],len(old[pd]));new_primary=witness(pd,[line_map[pd][j] for j in pn]);r.update(source_file=new_primary['source_file'],source_location=new_primary['source_location']);ev.append(new_primary)
   if iid==LFX+'current_read_only_scope':r['historical_claim']='دامنهٔ جاری: خواندن عمومی فقط با HTTPS GET ناشناس و TLS معتبر — current anonymous GET-only scope';r['historical_claim_status']='SUPERSEDED_HISTORICAL_ONLY'
   if iid==LFX+'file_and_pdf_extraction':r['rationale']='دریافت فایل و کفایت استخراج متن جدا ارزیابی شوند؛ OCR یکی از روش‌های مجاز و آزموده است؛ هر نقص محتوای مقرر باز می‌ماند؛ glyph ناخوانا دانش معتبر نیست.'
   if iid==LFX+'grouped_reads_cache_freshness':r['rationale']='Read مستقل و وابسته طبق رفتار مصوب؛ سهمیه اجرای میزبان سقف مصنوعی محصول نیست؛ Cache منشأ و تازگی هر قلم را حفظ کند؛ نیاز نداشتن یک پروفایل مجوز حذف رفتار مصوب نیست.'
   if iid==LFX+'mcp_acceptance_evidence_levels':r['rationale']=m['rationale']+' علاوه بر این سه سطح L1/L2/L3 جدا و کفایت رفتار و assertion مستقل الزامی است.'
   nodes.append(r)
  elif kind=='directed_relation':
   r={'source':it['source_node_id'],'target':it['target_node_id'],'relation':it['relation_label'],'confidence':c,'confidence_score':score,'weight':1.0,**common,'relation_evidence':{'claim_status':c,'source_file':first['source_file'],'source_location':first['source_location'],'proposition':iid,'prior_adjudication_status':it['adjudication']['status']},'_origin':'semantic'};edges.append(r)
  elif kind=='hyperedge':
   require(iid in HYPER_MEMBERS,'unknown hyperedge');r={'id':iid,'label':it['node_label'],'nodes':HYPER_MEMBERS[iid],'relation':'form','confidence':c,'confidence_score':score,**common,'source_evidence':ev};hypers.append(r)
  else:raise ValueError('unknown item type')
  item_rows.append({'kind':kind,'id':iid,'source_evidence':ev,'status':'CHANGED_SOURCE_REVIEWED' if affected else 'UNCHANGED_SOURCE_REVALIDATED','changed_source_review':affected,'prior_adjudication_status':it['adjudication']['status']});index_ref(kind,iid,ev)
 # Add newly authored semantic claims using exact source lines and stable IDs.
 newid={k:(LPREFIX+k[5:] if k.startswith('pr20_') else PREFIX+k) for k,_,_,_,_ in NEW_NODES}
 def nodeid(k):return k[1:] if k.startswith('@') else newid[k]
 for k,n,ln,label,rationale in NEW_NODES:
  ev=witness(n,[ln]);iid=newid[k];r={'id':iid,'label':label,'file_type':'concept','source_file':ev['source_file'],'source_location':ev['source_location'],'rationale':rationale,'source_evidence':[ev],'_origin':'semantic'};nodes.append(r);index_ref('node',iid,[ev]);item_rows.append({'kind':'node','id':iid,'status':'NEW_SOURCE_EXTRACTED','source_evidence':[ev],'semantic_proposition':rationale})
 for s,rel,t,n,ln in NEW_EDGES:
  ev=witness(n,list(ln) if isinstance(ln,tuple) else [ln]);a,b=nodeid(s),nodeid(t);conf='INFERRED' if s.startswith('@') or t.startswith('@') or rel in ('qualifies','qualified_by','illustrated_by','has_observed_cause','addressed_by','distinguishes','governed_by') else 'EXTRACTED';iid=f'{a} --{rel}--> {b}';r={'source':a,'target':b,'relation':rel,'confidence':conf,'confidence_score':1.0 if conf=='EXTRACTED' else 0.85,'weight':1.0,'source_file':ev['source_file'],'source_location':ev['source_location'],'relation_evidence':{'source_file':ev['source_file'],'source_location':ev['source_location'],'proposition':iid,'claim_status':conf},'_origin':'semantic'};edges.append(r);index_ref('directed_relation',iid,[ev]);item_rows.append({'kind':'directed_relation','id':iid,'status':'NEW_SOURCE_EXTRACTED','source_evidence':[ev]})
 # Complete source-line inventory, using prior independently reviewed claim lines only when byte identical.
 # New/changed paragraphs carry explicit new semantic references; formatting rows remain nonclaims.
 for n in SOURCES:
  inv={v:k for k,v in line_map[n].items()};sf='docs/'+n
  for i,s in enumerate(current[n],1):
   oldline=inv.get(i);r0=old_rows[n].get(oldline);rrefs=refs[(sf,i)];unchanged=oldline is not None and oldline not in changes[n]
   if unchanged:
    status=r0['status'];priorrefs=r0['graph_references'];rrefs=rrefs or [dict(x) for x in priorrefs]
    # A prior reference may express a claim by a cross-section anchor; IDs must remain valid.
    result='UNCHANGED_TEXT_AND_PRIOR_REVIEW_REUSED'
   elif not s.strip() or re.match(r'^#{1,6}\s|^\|\s*(?:---|محور\s*\|)',s):status='STRUCTURAL_NO_STANDALONE_PROPOSITION';result='NEW_OR_CHANGED_STRUCTURE'
   else:status='CITED_CLAIM_SEMANTICALLY_SUPPORTED';result='NEW_OR_CHANGED_SOURCE_REVIEWED';require(bool(rrefs),f'new/changed line missing semantic reference {n}:{i}')
   lineaudit.append({'source_file':sf,'line':i,'text':s,'status':status,'review_basis':result,'prior_line':oldline,'graph_references':rrefs})
 # Additional line 162 is the review inventory lead-in; bind it directly to all six axes and the standard.
 # Any semantic omissions must fail before publishing.
 ids={n['id'] for n in nodes};require(len(ids)==len(nodes),'duplicate IDs');require(len(set(map(sig,edges)))==len(edges),'duplicate relation signature');require(all(e['source'] in ids and e['target'] in ids and e['source']!=e['target'] for e in edges),'dangling or self relation');require(all(set(h['nodes'])<=ids for h in hypers),'dangling hyperedge')
 refs_ids=ids|{f"{e['source']} --{e['relation']}--> {e['target']}" for e in edges}|{h['id'] for h in hypers}
 require(all(r['status']!='CITED_CLAIM_SEMANTICALLY_SUPPORTED' or r['graph_references'] for r in lineaudit),'claim without graph references');require(all(x['id'] in refs_ids for r in lineaudit for x in r['graph_references']),'unresolved source-line audit graph item')
 extraction={'nodes':nodes,'edges':edges,'hyperedges':hypers,'coverage':{'docs/'+n:len(current[n]) for n in SOURCES}};dump(out/'semantic-extraction.json',extraction);dump(out/'source-line-audit.json',{'source_hashes':source_hashes,'records':lineaudit,'source_lines_by_status':dict(collections.Counter(r['status'] for r in lineaudit))});dump(out/'semantic-item-audit.json',{'source_hashes':source_hashes,'records':item_rows,'status':'INCREMENTAL_SOURCE_REVIEW; PRIOR_UNCHANGED_EVIDENCE_REVALIDATED; OWNER_REVIEW_PENDING'})
 # Verbatim source witnesses remain in semantic audit; the graph carries source locator and claim metadata.
 for obj in nodes+hypers:
  obj['source_evidence']=[{k:v for k,v in w.items() if k not in ('exact_source_text','line_numbers')} for w in obj['source_evidence']]
 # Native Graphify build with portable source paths, directed graph and parallel relation retention.
 from graphify.build import build_from_json
 from graphify.cluster import cluster,score_all
 from graphify.export import to_json
 native=copy.deepcopy(extraction)
 for obj in native['nodes']+native['edges']+native['hyperedges']:obj['source_file']=str(corpus/obj['source_file'])
 native['coverage']={str(corpus/k):v for k,v in native['coverage'].items()}
 G=build_from_json(native,root=str(corpus),directed=True,dedup=False)
 require(set(G.nodes)==ids,'native builder changed canonical IDs: '+str(sorted(ids-set(G.nodes)))[:500])
 communities=cluster(G);cohesion=score_all(G,communities);labels={k:f'Community {k}' for k in communities};gp=out/'Graphify_MCP_Documents_Graph.json'
 require(to_json(G,communities,str(gp),original_links=copy.deepcopy(edges),community_labels=labels),'native Graphify export failed');g=load(gp)
 require({n['id'] for n in g['nodes']}==ids,'native export node inventory changed');require(collections.Counter(map(sig,g['links']))==collections.Counter(map(sig,edges)),'native export relation inventory changed');require(g['directed'] is True,'direction lost');require(g.get('hyperedges')==g.get('graph',{}).get('hyperedges'),'dual hyperedge mismatch')
 require({h['id']:h['nodes'] for h in g['hyperedges']}=={h['id']:h['nodes'] for h in hypers},'hyperedges changed');require(all(n.get('community') is not None for n in g['nodes']),'community missing')
 # Baseline comparison only, not an extraction source.
 bg=load(baseline);oldids={n['id'] for n in bg['nodes']};oldedges=collections.Counter(map(sig,bg['links']));require(oldids<=ids,'lost prior node IDs');require(not (oldedges-collections.Counter(map(sig,g['links']))),'lost directed relation');require({h['id']:h['nodes'] for h in bg['hyperedges']}=={h['id']:h['nodes'] for h in g['hyperedges'] if h['id'] in {h['id'] for h in bg['hyperedges']}},'lost prior hyperedge members')
 require(all(n['label']==next(x['label'] for x in bg['nodes'] if x['id']==n['id']) for n in g['nodes'] if n['id'] in oldids),'prior label changed')
 # Exact paired Markdown sections required by legacy consumers. Source excerpts are preserved verbatim in evidence.
 md=out/'Graphify_MCP_Documents_Graph.md';parts=['# گراف دانش اسناد توسعه MCP شهاب — PR21\n','استخراج افزایشی معنایی از دو سند مادر با بازبینی بندهای تغییرکرده و تطبیق شواهد معتبر نامتأثر؛ ساخت و خوشه‌بندی واقعی Graphify 0.9.124. پذیرش مالک باز است.\n','## Graph metadata\n\n```json\n'+json.dumps({k:v for k,v in g.items() if k not in ('nodes','links','hyperedges')},ensure_ascii=False,indent=2)+'\n```\n']
 for title,k in [('Nodes','nodes'),('Directed Relations','links'),('Hyperedges','hyperedges')]:
  body=json.dumps(g[k],ensure_ascii=False,indent=2);fence='`'*max(3,1+max((len(x) for x in re.findall(r'`+',body)),default=0));parts.append(f'## {title} ({len(g[k])})\n\n{fence}json\n{body}\n{fence}\n');require(json.loads(body)==g[k],'Markdown roundtrip failed')
 md.write_text('\n'.join(parts),encoding='utf-8');pairs={(e['source'],e['target']) for e in g['links']};counts={'nodes':len(g['nodes']),'directed_edges':len(g['links']),'hyperedges':len(g['hyperedges']),'directed_unique_endpoint_pairs':len(pairs),'unassigned_nodes':0,'assigned_communities':len(communities)}
 manifest={'manifest_version':4,'status':'NATIVE_BUILD_PASS; SEMANTIC_INCREMENTAL_REVIEW; OWNER_REVIEW_PENDING','graphify_version':'0.9.124','graphify_executable':'graphify','graphify_command':'graphify diagnose multigraph --graph Graphify_MCP_Documents_Graph.json --json --directed','generation_method':'Host-agent semantic extraction of revised propositions; prior audited source propositions revalidated against exact current source text, unchanged evidence reused; native Graphify build_from_json/cluster/to_json; prior graph used only for comparison.','source_commit':SOURCE_COMMIT,'inputs':{n:source_hashes['docs/'+n] for n in SOURCES},'outputs':{p.name:sha(p) for p in (gp,md)},'graph_counts':counts,'baseline_graph':{'sha256':PREV,'nodes':len(bg['nodes']),'directed_edges':len(bg['links']),'hyperedges':len(bg['hyperedges'])},'preservation':{'all_previous_node_ids':True,'all_previous_directed_relation_signatures':True,'all_previous_hyperedge_members':True,'prior_graph_used_as_extraction_input':False,'historical_evidence_unmodified':True},'source_metadata':{n:{'sha256':source_hashes['docs/'+n],'lines':len(current[n]),'size_bytes':(docs/n).stat().st_size} for n in SOURCES},'extraction':{'new_nodes':len(NEW_NODES),'new_relations':len(NEW_EDGES),'source_lines':len(lineaudit),'changed_old_lines':sum(map(len,changes.values())),'new_lines':sum(map(len,added.values())),'old_semantic_items_revalidated':len(olditems),'changed_anchor_items':sum(r['status']=='CHANGED_SOURCE_REVIEWED' for r in item_rows),'source_line_audit':'source-line-audit.json','semantic_item_audit':'semantic-item-audit.json','extraction_sha256':sha(out/'semantic-extraction.json')},'acceptance':{'native_build':'PASS','owner_review':'PENDING','cli_retrieval':'NOT_RUN','historical_retrieval_regression':'NOT_RUN'},'cohesion':cohesion}
 dump(out/'Graphify_MCP_Documents_Graph.manifest.json',manifest);print(json.dumps({'status':'NATIVE_BUILD_PASS','counts':counts,'extraction':manifest['extraction']},ensure_ascii=False))
if __name__=='__main__':main()
