# بازتولید بسته نهایی نامزد

- Core candidate: `0.2.5.dev5`; Python 3.12.16, Linux x86_64; Windows runner uses Python 3.12.10.
- Backend: `setuptools==84.2.1`; `SOURCE_DATE_EPOCH=1796256000` در دو ساخت مستقل.
- Wheel SHA-256: `7515c968c1c8505f46c699cc5741a219c44afc467dc3ed2904a90da93c602165`, size 42,361 bytes. دو Wheel مستقل بایت‌به‌بایت برابر بودند.
- Stable 0.2.4 Wheel unchanged; SHA-256 مطابق مرجع: `c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db`.
- نصب Wheel، metadata/runtime، import path، RECORD و `pip check` موفق. Lock دقیق نصب شد؛ marker ویندوز در Linux اعمال نمی‌شود.
- Generated bank wheel مستقل به Core نامزد وابسته است و سورس Core را شامل نمی‌شود؛ SHA در `artifacts/generated_project_acceptance.json`.
- Windows Python 3.12.10 installed the locked dependencies and candidate Wheel, passed `pip check`, import-origin verification, wheel verification, and 73/73 tests (16 subtests); see `artifacts/windows_regression_result.json`.
