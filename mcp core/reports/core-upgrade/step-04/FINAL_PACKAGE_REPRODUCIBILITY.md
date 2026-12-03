# بازتولید بسته نهایی نامزد

- Core candidate: `0.2.5.dev4`; Python 3.12.16, Linux x86_64.
- Backend: `setuptools==84.2.1`; `SOURCE_DATE_EPOCH=1796256000` در دو ساخت مستقل.
- Wheel SHA-256: `f71ab4dcb8ea418117970f1fdca3f4b7802cf993c1849a93e9e259ea5a4def97`, size 42,194 bytes. دو Wheel مستقل بایت‌به‌بایت برابر بودند.
- Stable 0.2.4 Wheel unchanged; SHA-256 مطابق مرجع: `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`.
- نصب Wheel، metadata/runtime، import path، RECORD و `pip check` موفق. Lock دقیق نصب شد؛ marker ویندوز در Linux اعمال نمی‌شود.
- Generated bank wheel مستقل به Core نامزد وابسته است و سورس Core را شامل نمی‌شود؛ SHA در `artifacts/generated_project_acceptance.json`.
- Windows واقعی و نصب/ساخت ویندوزی آزموده نشده است.
