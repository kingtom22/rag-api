# Design

## Context

Az API működik lokálisan (FastAPI + uvicorn, `rag-api serve`), a függőségek `requirements.lock`-ban Python 3.14-re vannak rögzítve, a vektoradatbázis (`data/chroma`, ~47 MB) elkészült. A modell-végpontok konténeren kívül futnak: embedding llama-server a 8081-en, LLM a 8082-en vagy felhő (konfiguráció váltja, l. `serve` spec — a preflight kapcsolódási hibánál végzetes). Tervezéskor a Docker Desktop daemon nem futott; a dhi.io tag-létezés registry-lekérdezéssel (manifest) ellenőrizve: `3.14-debian13`, `3.14-debian13-dev` léteznek. Motiváció: proposal.md — Why.

## Goals / Non-Goals

**Goals**
- Ingyenes, hardened (DHI community) alapú, nonroot futó image, rögzített taggel.
- A kész vektoradatbázis beépítve: az image önmagában demora kész.
- Reprodukálható build: telepítés kizárólag a lockból.
- Publikálás `kingtom22/rag-api` alá, README-ben dokumentált futtatás.

**Non-Goals**
- Nem készül docker-compose (döntés) és nem kerül modellfájl az image-be.
- Nem épül CI/CD pipeline és nem cél a multi-arch build (linux/amd64 elég a leadáshoz).
- Nem állítunk elő egyedi CIS/STIG keményítést a DHI alapértékein túl.

## Decisions

1. **Base image: `dhi.io/python:3.14-debian13(-dev)`** (a `python:3.14-slim-bookworm` helyett) — a user döntése a hardened irányról: közel nulla ismert CVE, nonroot alapértelék, ingyenes community tier. Kölcsönös kompromisszum: a base image lehúzásához is ingyenes Docker-fiók + `docker login dhi.io` kell (ez a README-be kerül). A tag rögzített (nem `latest`); a `3.14` alias nem használható, a debian-specifikus tag a jövőbeni base-váltásokat is elválasztja.
2. **Multi-stage: venv a `-dev` szakaszban, `COPY --from` a runtime-ba** — a DHI hivatalos python-mintája ([forrás](https://docs.docker.com/dhi/migration/examples/python/)): a runtime vál­ianzban nincs shell és csomagkezelő, ezért a `pip install` a buildeléskor fut. Alternatíva (egylépcsős `-dev` image futtatásra) elvetve: shell + csomagkezelő maradna a szállított image-ben.
3. **Az alkalmazás a venv-be települ (`pip install .`, hatchling)**, így a runtime csak a venvet és az adatot kapja. Alternatíva (`COPY src` + PYTHONPATH) elvetve: szétszórná a futó könyvtár tulajdonosi beállítását.
4. **UID-ellenőrzés buildkor**: `docker inspect --format '{{.Config.User}}' dhi.io/python:3.14-debian13`; a DHI doki szerint a runtime nonroot userrel fut (tipikus uid: 65532 — a tényleges értéket a task rögzíti), a `data/chroma` `COPY --chown=<ellenőrzött-uid>`-kal kerül be, és az ENTRYPOINT exec-formában íródik (shell nélküli runtime). Ez a spec `Nonroot futás és ellenőrzött UID` követelménye.
5. **Adat-beépítés kiválogatással**: csak `data/chroma` megy be; kizárva `.env` (titok), `.venv`, `tools/` (610 MB modellek), `source/`, `data/markdown` (indexelési bemenet, a serving nem használja), `.git`, cache-ek.
6. **Hálózat compose nélkül**: `ENV API_HOST=0.0.0.0` az image-ben; a hoston futó llama-server elérése Docker Desktopon `EMBEDDING_ENDPOINT=http://host.docker.internal:8081/v1` env-vel, dokumentálva. A `serve` preflight viselkedése változatlan.
7. **ChromaDB nonroot alatt**: `ANONYMIZED_TELEMETRY=False` env (a telemetry külső hívást és írást próbálna), és a beépített adatkönyvtár az ellenőrzött nonroot UID tulajdonában van. Ha a konténerindítás azt mutatja, hogy a chroma a HOME alá is ír, `ENV HOME` beállítással javítjuk (rögzítve a smoke taskban).

## Risks / Trade-offs

- [Docker daemon nem fut] → a build első taskja a Docker Desktop indítása; a build/push ehhez kötött.
- [A tényleges UID eltér a tipikus 65532-től] → az inspect eredménye alapján egy sorban (`COPY --chown`) javítjuk; a task rögzíti a talált értéket.
- [ChromaDB írási igénye nonroot + vend könyvtárban hibát dobhat] → chown + telemetry kikapcsolás + smoke indítás; ha továbbra is írni akar máshová, HOME/`/tmp` beállítás.
- [A bíráló fiókot kell regisztráljon a base image miatt (`docker login dhi.io`)] → ingyenes, README-ben vezetett lépés; a user által elfogadott kompromisszum a hardened irányért.
- [Image mérete ~0,5–0,8 GB (venv: onnxruntime, grpcio)] → elfogadott; a modellek és a forrásdokumentumok még így is kint maradnak.
- [A pusholt `latest` és a verziótag elválhat] → mindkettőt ugyanabból a buildből címkézzük (`docker build -t ...:0.1.0 -t ...:latest`).

## Migration Plan

Build → konténer-smoke (health + kérés host-futó embeddinggel) → tag `kingtom22/rag-api:0.1.0` + `latest` → push → README futtatási szakasz. Visszagörgetés: az image additív, a repó működését nem érinti; hibás tag esetén a tag újrapusholása vagy törlése.

## Open Questions

- Digest-rögzítés (`@sha256:...`) a tag mellett: buildkor döntés, ha a push előtt nézünk rá a manifestre; a spec csak a tag rögzítését követeli.
