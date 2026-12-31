# Ordinary anonymous browser Worker: production portability contract

This component is part of the single Shahab Core version and Host authority. It is not another MCP server, backend, profile repository, or active toolbox version.

## Build identity

Build the Worker image from the exact accepted Core Wheel / manifest, passing CORE_VERSION and CORE_WHEEL_SHA256 explicitly. The Dockerfile pins Python glibc base image and Debian signed archive snapshots (2026-12-31 00:00 UTC), exact Chromium / common / sandbox package SHA256 and version 156.0.8078.159-1~deb12u1. The whole dpkg inventory and installed browser binary hash are recorded in the image. Snapshot InRelease bytes are verified before apt verifies signatures; only these immutable snapshots opt out of expiry-check for reproducibility. Before production release, revalidate the current security update status and generate a new immutable reviewed pin if needed. Never fetch/update browser packages at runtime. The offline OCR component can use the same glibc-compatible canonical wheel; the existing Alpine Backend image is not modified by this recipe.

## Isolation and acceptance

The trusted container orchestrator creates a fresh **network=none**, readonly root, nonroot UID/GID, cap-drop ALL, no-new-privileges, private IPC/PID namespace, approved resource limits and a single session-owned read-only Unix socket directory. No Docker control socket is mounted into Backend/Worker. No host home, user cookies, browser profile or network interface is mounted. The host must verify actual inspect plus in-Worker isolation, Chromium sandbox and exact binary pin. Do not use --no-sandbox, stealth, insecure TLS, privileged, CAP_SYS_ADMIN, host networking, or a browser fallback.

A Host-owned Unix gateway may tunnel native TLS to the exact C02-admitted public peer. CONNECT alone cannot prove the encrypted URL, method or stream: each browser request/redirect/resource needs real all-target Chromium predispatch authorization and a correlated receipt/ledger. Unknown target, failed enforcement, unapproved form/method, access control or CAPTCHA -> typed BLOCKED; never auto-solve, replay credentials, export cookies, or fabricate a receipt. The Worker retains only the ordinary anonymous browser's own in-memory session state until expiry/revocation/close. Agent uses approved visible opaque link/form handles, not arbitrary URL, hidden fields, browser storage or session credentials.

OCI isolation substrate and CDP/provider tests are separate from real source acceptance. Qavanin: prior Chrome normal public list observed; direct fresh HTTP 200 was a transfer intermediary, not law content. Real public navigation, search and exact legal text must each be adjudicated independently. No claim of production until integrated Host authority, container sandbox, actual source test and full security/CI pass.
