# One ordinary browser component for the canonical Core, not a separate MCP or Backend.
# Production deployment is gated on actual sandbox, Host C02 and receipt acceptance.
FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
ARG CORE_VERSION
ARG CORE_WHEEL_SHA256
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HOME=/tmp/shahab-browser
WORKDIR /app
# Snapshot signatures are still checked by apt; validate immutable InRelease bytes
# before disabling Valid-Until solely for this exact historical snapshot.
RUN python -I -B -c 'import hashlib,urllib.request; pins={"https://snapshot.debian.org/archive/debian/20261231T000000Z/dists/bookworm/InRelease":"77737fa4b34f2693e982cc9ee35736816c35a7778fc2d326cc1bbf5b301fe1aa","https://snapshot.debian.org/archive/debian-security/20261231T000000Z/dists/bookworm-security/InRelease":"bc5ba36a4008b305f05e87d18548c2406485d1ea79b627288b153b7b3f5c919d"}; assert all(hashlib.sha256(urllib.request.urlopen(u,timeout=90).read()).hexdigest()==h for u,h in pins.items())' \
    && rm -f /etc/apt/sources.list.d/debian.sources \
    && printf '%s\n' \
      'deb [check-valid-until=no signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://snapshot.debian.org/archive/debian/20261231T000000Z/ bookworm main' \
      'deb [check-valid-until=no signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://snapshot.debian.org/archive/debian-security/20261231T000000Z/ bookworm-security main' \
      > /etc/apt/sources.list \
    && apt-get update \
    && mkdir -p /tmp/browser-debs \
    && cd /tmp/browser-debs \
    && apt-get download chromium=156.0.8078.159-1~deb12u1 chromium-common=156.0.8078.159-1~deb12u1 chromium-sandbox=156.0.8078.159-1~deb12u1 \
    && printf '%s\n' \
       '9ba47e834fccfc539891a6d9b4c6deccf1fc950861e949ace77ef3337839c123  chromium_156.0.8078.159-1~deb12u1_amd64.deb' \
       '415cb102cdc4e7b1f1fd3ae89a6209b01213da781998c5b1989f59f2b89f0bb9  chromium-common_156.0.8078.159-1~deb12u1_amd64.deb' \
       '89543265af28ef6eefb93cbb32fb61b766e7644a138605425ba41b25c4838a1b  chromium-sandbox_156.0.8078.159-1~deb12u1_amd64.deb' \
       | sha256sum -c - \
    && apt-get install -y --no-install-recommends ./chromium_156.0.8078.159-1~deb12u1_amd64.deb ./chromium-common_156.0.8078.159-1~deb12u1_amd64.deb ./chromium-sandbox_156.0.8078.159-1~deb12u1_amd64.deb fonts-noto-core \
    && test -x /usr/lib/chromium/chromium \
    && mkdir -p /opt/shahab \
    && dpkg-query -W -f='${Package}\t${Version}\n' | sort > /opt/shahab/browser-dpkg-inventory.txt \
    && sha256sum /usr/lib/chromium/chromium > /opt/shahab/browser-binary.sha256 \
    && cd /app \
    && rm -rf /tmp/browser-debs /var/lib/apt/lists/* \
    && groupadd --gid 10001 shahab-browser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin shahab-browser
COPY requirements-${CORE_VERSION}.lock requirements-browser-render.lock ./
RUN test -n "$CORE_VERSION" && test -n "$CORE_WHEEL_SHA256" \
    && python -m pip install --only-binary=:all: -r "requirements-${CORE_VERSION}.lock" -r requirements-browser-render.lock
COPY dist/shahab_mcp_core-${CORE_VERSION}-py3-none-any.whl ./
RUN printf '%s  %s\n' "$CORE_WHEEL_SHA256" "shahab_mcp_core-${CORE_VERSION}-py3-none-any.whl" | sha256sum -c - \
    && python -m pip install --no-deps "shahab_mcp_core-${CORE_VERSION}-py3-none-any.whl" && python -m pip check
USER 10001:10001
# Default intentionally refuses standalone activation; trusted Host launches one
# SessionV2-owned Worker with a verified OCI/Unix gateway policy.
CMD ["python", "-I", "-B", "-c", "raise SystemExit('Host-owned ordinary browser launch required')"]
