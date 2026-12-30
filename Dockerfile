# ─── Build stage ──────────────────────────────────────────────────────
# pyswisseph wheels aren't always prebuilt for Alpine, so we use slim Debian
# and a builder stage to keep the final image small.
# Python 3.13: the version the test suites run on locally (backend/venv), so
# production runs exactly what was tested. Every pinned dependency supports it
# (pyswisseph builds from source in this stage either way), and 3.13 is in
# security support until 2029. Keep this in step with the venv.
FROM python:3.13-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

# Build tools needed for pyswisseph + a couple other compiled deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY requirements.txt ./
RUN pip install --user --no-cache-dir -r requirements.txt

# ─── Runtime stage ────────────────────────────────────────────────────
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/home/app/.local/bin:${PATH}"

# Non-root user for security
RUN useradd --create-home --shell /bin/bash app

WORKDIR /app

# Copy installed Python packages from builder
COPY --from=builder /root/.local /home/app/.local
RUN chown -R app:app /home/app/.local

# Copy app code
COPY --chown=app:app . /app

USER app

# Fly.io / Railway / Render all set $PORT — default to 8000 locally
ENV PORT=8000
EXPOSE 8000

# Simple healthcheck for the platform's load balancer
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request,sys; \
urllib.request.urlopen(f'http://127.0.0.1:{__import__(\"os\").environ.get(\"PORT\",8000)}/api/').read(); \
sys.exit(0)" || exit 1

# One worker on the 512 MB VM: CPU-heavy work (password hashing, timezone
# polygons) runs in threads, so the event loop stays free. Each extra worker
# costs ~150 MB (timezone data + ephemeris); scale out with machines instead.
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*' --no-server-header"]
