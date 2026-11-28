# Tasks

## 1. Build alapok: daemon, UID-vizsgálat, Dockerfile

- [x] 1.1 Docker Desktop indítása és `docker login dhi.io` ellenőrzése — ellenőrzés: `docker pull dhi.io/python:3.14-debian13` sikeres
- [x] 1.2 Runtime user/UID vizsgálat a base image-en: `docker inspect --format '{{.Config.User}}' dhi.io/python:3.14-debian13`, a talált user/UID rögzítése a Dockerfile mellé (kommentben); eltérés esetén a DHI ajánlása követ — ellenőrzés: a rögzített UID-érték látható a Dockerfile-ban
- [x] 1.3 `.dockerignore` létrehozása: kizárva `.env`, `.venv`, `tools/`, `source/`, `data/markdown`, `.git`, `.firecrawl`, `tests/`, cache-könyvtárak — ellenőrzés: `docker build` kontextus mérete a `data/chroma` + `src` + konfigfájlok nagyságrendjére esik
- [x] 1.4 Multi-stage `Dockerfile` (a dhi.io/python:3.14-debian13-dev buildel, venv + `pip install -r requirements.lock` + `pip install .`, runtime szakasz `dhi.io/python:3.14-debian13`, `COPY --from` venv, `COPY --chown=<1.2-ben talált uid>` data/chroma, `ENV API_HOST=0.0.0.0`, `ENV ANONYMIZED_TELEMETRY=False`, exec-form `ENTRYPOINT ["python", "-m", "rag_api.cli", "serve"]`) — ellenőrzés: `docker build -t kingtom22/rag-api:0.1.0 -t kingtom22/rag-api:latest .` sikeres

## 2. Konténer-smoke: nonroot, adat, titokmentesség

- [x] 2.1 Konténer indítása host-futó embeddinggel (`-e EMBEDDING_ENDPOINT=http://host.docker.internal:8081/v1 -p 8000:8000`), preflight átmegy — ellenőrzés: `curl http://localhost:8000/health` 200-at válaszol
- [x] 2.2 Nonroot futás ellenőrzése és valós kérés — ellenőrzés: `docker exec <konténer> id` nem uid 0 (runtime shell nélküli, így `docker inspect` / python egysoros); `curl /ask` a beépített korpuszból válaszol hivatkozásokkal
- [x] 2.3 Titok- és fájlkizárás ellenőrzése az image-ben — ellenőrzés: `docker create` + `docker export | tar -t` listában nincs `.env`, `tools/`, `source/`, `data/markdown`
- [x] 2.4 ChromaDB nonroot írás átellenőrzése (indulási log tiszta, nincs PermissionError; ha a chroma a HOME alá akar írni, `ENV HOME` javítás és újraépítés) — ellenőrzés: a 2.2 /ask hívás jogosultsági hiba nélkül fut

## 3. Publikálás és dokumentáció

- [x] 3.1 Push: `docker push kingtom22/rag-api:0.1.0` + `docker push kingtom22/rag-api:latest` (ugyanabból a buildből címkézve) — ellenőrzés: a Docker Hubon mindkét tag látszik
- [x] 3.2 README Docker szakasz: a pontos image név és tag (`kingtom22/rag-api:0.1.0`), `docker login dhi.io` feltétel, `docker pull` + `docker run` példa a kötelező env-ekkel (`EMBEDDING_ENDPOINT`, portleképezés; felhős LLM-módhoz `OPENAI_API_KEY`/`LLM_MODEL`), image méret, ismert korlátok — ellenőrzés: a README-beli tag egyezik a pusholttal, a példaparancsok időrendben végigfutnak
- [x] 3.3 Integrációs végigpróba a README szerint friss shellből: pull → run → `/health` → `/ask` — ellenőrzés: a README parancsai sorrendben, javítás nélkül sikeresek

## Workflow follow-up

- A change implementációja után: `openspec archive add-docker-packaging`
- Opcionális (push előtti döntés): digest-rögzítés a tag mellett (`dhi.io/python:3.14-debian13@sha256:...`), l. design.md — Open Questions
- Opcionális: `docker scout compare` a DHI runtime és a python:slim között, az eredmény egy sor a README-be
