# ---- Stage 1: Build Flutter Web (discarded from final runtime image) ----
FROM debian:bookworm-slim AS flutter-builder

ENV FLUTTER_HOME=/opt/flutter \
    PATH="/opt/flutter/bin:/opt/flutter/bin/cache/dart-sdk/bin:${PATH}"

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git unzip xz-utils zip \
 && rm -rf /var/lib/apt/lists/* \
 && git clone --depth 1 -b 3.50.1 https://github.com/flutter/flutter.git "${FLUTTER_HOME}" \
 && flutter config --no-analytics --enable-web \
 && flutter precache --web

WORKDIR /app/frontend_flutter
COPY frontend_flutter/pubspec.yaml frontend_flutter/pubspec.lock ./
RUN flutter pub get

COPY frontend_flutter ./
RUN flutter analyze --no-fatal-infos \
 && flutter build web --release --no-web-resources-cdn

# ---- Stage 2: Lightweight Python FastAPI Runtime ----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 yuj

COPY backend/requirements.txt ./backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt

COPY backend ./backend
COPY frontend ./frontend
COPY scripts ./scripts
COPY --from=flutter-builder /app/frontend_flutter/build/web ./frontend_flutter/build/web

RUN mkdir -p /app/frontend/uploads && chown -R yuj:yuj /app

USER yuj
EXPOSE 8088

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD sh -c 'curl -fsS "http://127.0.0.1:${PORT:-8088}/health/live" || exit 1'

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8088} --proxy-headers"]
