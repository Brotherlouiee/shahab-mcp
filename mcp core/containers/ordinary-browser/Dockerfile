# Single ordinary browser component for canonical Core, not a separate MCP or Backend.
# Fedora 45 exact base package preflight passed 53140695926; full runtime scan still mandatory.
FROM registry.fedoraproject.org/fedora@sha256:080ec8621adb54387380bbf9ba3d5c5da25c3b3c2e905916ace253271781ac85
RUN set -eux; \
    printf '%s\n' '846912c73a910dab32da8ef0c0d68cb89d11ff514f598d2d1dd96d04d58b2425  /usr/share/pki/rpm-gpg/RPM-GPG-KEY-fedora-45-primary' | sha256sum -c -; \
    release=https://dl.fedoraproject.org/pub/fedora/linux/releases/45/Everything/x86_64/os; \
    updates=https://dl.fedoraproject.org/pub/fedora/linux/updates/45/Everything/x86_64; \
    curl -fsSL "$release/repodata/repomd.xml" -o /tmp/release.xml; \
    curl -fsSL "$updates/repodata/repomd.xml" -o /tmp/updates.xml; \
    printf '%s\n' 'b773d5b26da503ff3512dd90059216904a980ae046e77ec3cb6e65aec62a5802  /tmp/release.xml' '6c246969b73210e346e0919f80de4bd35304e4c94f3b64fcb1c40c8b80c6d1cf  /tmp/updates.xml' | sha256sum -c -; \
    printf '%s\n' '[shahab-release]' "baseurl=$release" 'enabled=1' 'gpgcheck=1' 'gpgkey=file:///usr/share/pki/rpm-gpg/RPM-GPG-KEY-fedora-45-primary' '[shahab-updates]' "baseurl=$updates" 'enabled=1' 'gpgcheck=1' 'gpgkey=file:///usr/share/pki/rpm-gpg/RPM-GPG-KEY-fedora-45-primary' > /etc/yum.repos.d/shahab-preflight.repo; \
    dnf -y --disable-repo='*' --enable-repo=shahab-release --enable-repo=shahab-updates --setopt=install_weak_deps=False --refresh upgrade; \
    dnf -y --disable-repo='*' --enable-repo=shahab-release --enable-repo=shahab-updates --setopt=install_weak_deps=False install chromium-159.0.8154.112-1.fc45 python3.12-3.12.16-2.fc45 google-noto-sans-arabic-fonts; \
    rpm -q chromium python3.12; python3.12 -V; \
    curl -fsSL "$release/repodata/repomd.xml" -o /tmp/release.xml; \
    curl -fsSL "$updates/repodata/repomd.xml" -o /tmp/updates.xml; \
    printf '%s\n' 'b773d5b26da503ff3512dd90059216904a980ae046e77ec3cb6e65aec62a5802  /tmp/release.xml' '6c246969b73210e346e0919f80de4bd35304e4c94f3b64fcb1c40c8b80c6d1cf  /tmp/updates.xml' | sha256sum -c -; \
    dnf clean all; rm -f /tmp/release.xml /tmp/updates.xml
ARG CORE_VERSION
ARG CORE_WHEEL_SHA256
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HOME=/tmp/shahab-browser
WORKDIR /app
RUN test -x /usr/lib64/chromium-browser/chromium-browser && test ! -L /usr/lib64/chromium-browser/chromium-browser \
    && mkdir -p /opt/shahab \
    && rpm -qa --qf '%{NAME}\t%{EPOCHNUM}:%{VERSION}-%{RELEASE}.%{ARCH}\n' | sort > /opt/shahab/browser-rpm-inventory.txt \
    && sha256sum /usr/lib64/chromium-browser/chromium-browser > /opt/shahab/browser-binary.sha256 \
    && python3.12 -m venv /opt/shahab-venv \
    && groupadd --gid 10001 shahab-browser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin shahab-browser
ENV PATH="/opt/shahab-venv/bin:${PATH}"
COPY requirements-${CORE_VERSION}.lock requirements-browser-render.lock ./
RUN test -n "$CORE_VERSION" && test -n "$CORE_WHEEL_SHA256" \
    && python -c 'import sys; assert sys.version_info[:3]==(3,12,16)' \
    && python -m pip install --only-binary=:all: -r "requirements-${CORE_VERSION}.lock" -r requirements-browser-render.lock
COPY dist/shahab_mcp_core-${CORE_VERSION}-py3-none-any.whl ./
RUN printf '%s  %s\n' "$CORE_WHEEL_SHA256" "shahab_mcp_core-${CORE_VERSION}-py3-none-any.whl" | sha256sum -c - \
    && python -m pip install --no-deps "shahab_mcp_core-${CORE_VERSION}-py3-none-any.whl" && python -m pip check
USER 10001:10001
CMD ["python", "-I", "-B", "-c", "raise SystemExit('Host-owned ordinary browser launch required')"]
