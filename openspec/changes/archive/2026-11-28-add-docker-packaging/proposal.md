# Proposal

## Why

A feladatkiírás 6. pontja kötelezővé teszi a Dockerfile-t ("Dockerfile kötelező"), a repo azonban jelenleg nem futtatható konténerből. A leadásnál az értékelőnek egy letölthető, azonnal indítható image-öt adunk, amely a már elkészített vektoradatbázist is tartalmazza — adatelőkészítés és indexelés nélkül kipróbálható.

## What Changes

- Új, **multi-stage Dockerfile** Docker Hardened Image (DHI) alapokon: build szakasz `dhi.io/python:3.14-debian13-dev` (pip + shell), futási szakasz `dhi.io/python:3.14-debian13` (shell nélküli, nonroot runtime).
- Új **`.dockerignore`**: `.env` (titok!), `.venv`, `tools/` (610 MB modellek), `source/`, `data/markdown`, `.git`, `.firecrawl`, teszt- és cache-könyvtárak kizárása.
- A **már elkészített vektoradatbázis (`data/chroma`, ~47 MB) belegelés az image-be**, így az image önmagában demóra kész (nem kell újraindexelni).
- Runtime **user/UID vizsgálat** a DHI ajánlásai szerint: a runtime variáns nonroot userként fut és nem tartalmaz shellt; a tényleges UID-ot buildkor ellenőrizzük, és a `COPY --chown` értékét ahhoz igazítjuk.
- **README frissítés**: a Docker Hubra pusholt `kingtom22/rag-api:<tag>` image letöltési és futtatási leírása, beleértve a konténerről a hoston futó llama-server elérését (`EMBEDDING_ENDPOINT=http://host.docker.internal:8081/v1`).
- Image **publikálása Docker Hubra**: `kingtom22/rag-api:0.1.0` (+ `latest`).
- **Nincs docker-compose** (döntés): a modell-szerverek konténeren kívül futnak, a README dokumentálja a csatlakozást.

## Capabilities

### New Capabilities

- `container-image`: az API hardened, nonroot konténerimage-ként kerül leszállításra — a vektoradatbázis be van építve, a végpontok env-konfigurációval érhetők el, az image Docker Hubról letölthető és dokumentált módon futtatható.

### Modified Capabilities

<!-- nincs: a serve, ask-api stb. követelményei nem változnak; a konténer csomagolás új képesség -->

## Impact

- **Új fájlok**: `Dockerfile`, `.dockerignore`; **módosul**: `README.md`.
- Az image-build a `pyproject.toml` + `requirements.lock` fájlokból telepít (fix függőségek megvannak), a `src/rag_api` csomag kerül be a venv-be.
- `data/chroma` az image része lesz; az alkalmazáskód **nem változik** (a konfiguráció már env-vezérelt).
- Új külső függőség: a `dhi.io/python:3.14-debian13(-dev)` base image-ek (ingyenes DHI Community, Docker-fiók + `docker login dhi.io` szükséges a pull-hoz).
- Docker Desktop daemon futása szükséges a buildhez/pushhoz (Windows fejlesztőkörnyezet).
