# syntax=docker/dockerfile:1
# Multi-stage: a függőségtelepítés a DHI -dev (shell + pip) variánsban fut,
# a szállított image a shell nélküli runtime variáns — Docker Hardened Image.
# Feladat: feladatkiiras.md 6. pont (Dockerfile kötelező), spec: container-image.

FROM dhi.io/python:3.14-debian13-dev AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/venv/bin:$PATH"

WORKDIR /app

# A vektoradatbázis szándékosan nincs verziókezelve: az indexet élő embedding-
# végpont építi (rag-api index), az build alatt nem futtatható — kész index
# nélkül nem buildelhető a kép. Ez az ellenőrzés a lassú lépések ELŐTT állít
# le a COPY érthetetlen "not found" üzenete helyett egyértelmű hibával.
# shortcut: sikeres build UTÁNI index-törlésnél ez a lépés CACHED lehet (a bind
# mount nincs a cache-keyben) — ilyenkor a runtime COPY szabvány hibája fut;
# friss klónban (hideg cache, a fő eset) ez az üzenet jelenik meg.
RUN --mount=type=bind,target=/ctx \
    test -d /ctx/data/chroma || { \
      echo "HIBA: nincs data/chroma (vektoradatbázis) — így a kép nem buildelhető." ; \
      echo "  - Használd a kész image-t: docker pull kingtom22/rag-api:0.1.0 (nem kell buildelni), vagy" ; \
      echo "  - építsd fel az indexet: rag-api index (friss klónban a korpuszt maga átmásolja a source/markdown-ból, l. docs/dev-doc.md), majd buildelj újra." ; \
      exit 1 ; \
    }

RUN python -m venv /app/venv

COPY pyproject.toml requirements.lock ./
COPY src/ ./src/
# Függőségek kizárólag a lockból, az alkalmazás --no-deps (determinisztikus build)
RUN pip install --no-cache-dir -r requirements.lock \
 && pip install --no-cache-dir --no-deps .

# A data/ a builderbe is kell: a stage-1 onnan veszi az indexet (lásd lent).
# A sorrend számít: ez a lépés a fenti check UTÁN jön, így index hiányában
# mindig a check egyértelmű hibája bukik be, sose egy COPY "not found".
COPY data/ ./data/

# Runtime: a base image alapból nonroot userként fut — ellenőrzött érték
# (task 1.2): Config.User=65532, /etc/passwd: nonroot:x:65532, Shell=null.
FROM dhi.io/python:3.14-debian13

ENV PYTHONUNBUFFERED=1 \
    API_HOST=0.0.0.0 \
    ANONYMIZED_TELEMETRY=False \
    PATH="/app/venv/bin:$PATH"

WORKDIR /app

COPY --from=builder /app/venv /app/venv
# A beépített vektoradatbázis a builderből jön (nem a kontextusból — ezért
# hiányában a fenti check üzenete fut, nem egy COPY "not found"), és a
# nonroot (65532) tulajdonába kerül, hogy a ChromaDB írni tudja.
COPY --chown=65532:65532 --from=builder /app/data/chroma ./data/chroma

ENTRYPOINT ["/app/venv/bin/rag-api", "serve"]
