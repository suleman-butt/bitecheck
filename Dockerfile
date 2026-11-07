# BiteCheck container image (SPEC-01 §11).
# Build: docker build --build-arg APP_VERSION=1.0.0 --build-arg GIT_COMMIT_SHA=abc1234 \
#          --build-arg BUILD_TIME=$(date -u +%Y-%m-%dT%H:%M:%SZ) -t bitecheck:local .

# ---- builder: install runtime dependencies into a virtualenv (NFR-C1) ----------------
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# The venv gets no pip of its own: the base image's pip installs into it, so the runtime
# image carries no package installer in the venv (smaller, less attack surface).
RUN python -m venv --without-pip /opt/venv
COPY requirements.txt /tmp/requirements.txt
RUN pip --python /opt/venv/bin/python install --requirement /tmp/requirements.txt

# ---- runtime ----------------------------------------------------------------------------
FROM python:3.12-slim

ARG APP_VERSION=0.0.0-dev
ARG GIT_COMMIT_SHA=unknown
ARG BUILD_TIME=unknown
ARG SOURCE_URL=https://gitlab.com/sulemanb/devops-cloud/bitecheck
ARG LICENSE=MIT

# NFR-C4
LABEL org.opencontainers.image.title="bitecheck" \
      org.opencontainers.image.description="BiteCheck - product allergen checker" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.revision="${GIT_COMMIT_SHA}" \
      org.opencontainers.image.created="${BUILD_TIME}" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.licenses="${LICENSE}"

# NFR-C3, NFR-C6
ENV APP_VERSION="${APP_VERSION}" \
    GIT_COMMIT_SHA="${GIT_COMMIT_SHA}" \
    BUILD_TIME="${BUILD_TIME}" \
    PORT=8080 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}"

# Security updates Debian released after the base image was built; the CI image scan
# fails on fixable HIGH/CRITICAL vulnerabilities (DR-034).
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get upgrade --yes --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*

# NFR-C2: fixed non-root UID/GID so Kubernetes runAsUser/fsGroup can match.
RUN groupadd --system --gid 10001 bitecheck \
 && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin bitecheck

WORKDIR /srv
COPY --from=builder /opt/venv /opt/venv
# Owned by root and not writable by the app user; bytecode is compiled at build time
# because the root filesystem is read-only at runtime (§10.1).
COPY app/ ./app/
RUN python -m compileall -q app

USER 10001:10001
EXPOSE 8080

# NFR-C5: `exec` replaces the shell, so uvicorn runs as PID 1 and receives SIGTERM.
# The shell is only needed to expand ${PORT} (DR-022). Single worker; Kubernetes scales
# by replicas. No HEALTHCHECK: Kubernetes probes are used (NFR-C10, DR-023).
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*' --timeout-graceful-shutdown 10"]
