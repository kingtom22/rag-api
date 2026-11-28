# syntax=docker/dockerfile:1
# Multi-stage: a függőségtelepítés a DHI -dev (shell + pip) variánsban fut,
# a szállított image a shell nélküli runtime variáns — Docker Hardened Image.
# Feladat: feladatkiiras.md 6. pont (Dockerfile kötelező), spec: container-image.

FROM dhi.io/python:3.14-debian13-dev AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/venv/bin:$PATH"

WORKDIR /app

RUN python -m venv /app/venv

COPY pyproject.toml requirements.lock ./
COPY src/ ./src/
# Függőségek kizárólag a lockból, az alkalmazás --no-deps (determinisztikus build)
RUN pip install --no-cache-dir -r requirements.lock \
 && pip install --no-cache-dir --no-deps .

# Runtime: a base image alapból nonroot userként fut — ellenőrzött érték
# (task 1.2): Config.User=65532, /etc/passwd: nonroot:x:65532, Shell=null.
FROM dhi.io/python:3.14-debian13

ENV PYTHONUNBUFFERED=1 \
    API_HOST=0.0.0.0 \
    ANONYMIZED_TELEMETRY=False \
    PATH="/app/venv/bin:$PATH"

WORKDIR /app

COPY --from=builder /app/venv /app/venv
# A beépített vektoradatbázis a nonroot (65532) tulajdonában legyen, hogy a ChromaDB írni tudja.
COPY --chown=65532:65532 data/chroma ./data/chroma

ENTRYPOINT ["/app/venv/bin/rag-api", "serve"]
