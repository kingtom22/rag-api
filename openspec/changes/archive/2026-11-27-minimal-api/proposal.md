# Proposal

## Why

A kiírás 2. szakasza HTTP API-t ír elő (kérdés-válasz végpont, állapotellenőrzés,
bemenetellenőrzés, következetes hibaválasz, naplózás, mintakérések). A korpusz-előkészítés
(`doc-conversion`) után ez a következő önállóan futtatható szakasz: egy **minimális API-váz**,
amely mögött a RAG-folyamat még nem áll — cserélhető varraton keresztül egy stub van bekötve.
Így a teljes HTTP-út (validáció, hibakezelés, naplózás, tesztek) most is végig működik, és a
későbbi TDD-s szakaszok a varrat mögé illesztik a valódi RAG-gráfot az API réteg érintése nélkül.

## What Changes

- Új API-réteg: `src/rag_api/api/` — FastAPI alkalmazás (`create_app`), `POST /ask` és
  `GET /health` végpontok, exception handlerek, naplózás a kérések életciklusán.
- Új varrat: `src/rag_api/rag/pipeline.py` — `RagPipeline` protokoll (`answer(question) ->
  RagAnswer`), `StubPipeline` implementáció determinisztikus válasszal, és tartomány-hibák
  (`NoRelevantDocuments`, `ModelCallError`, `ModelTimeoutError`). Az API réteg kizárólag a
  protokollt ismeri; a bekötés FastAPI dependency-injection-en keresztül történik
  (`dependency_overrides` tesztcseréhez).
- Egységes hibaválasz-formátum: **RFC 9457** `application/problem+json` + `code` extension
  mező (gépileg kezelhető hibakód) minden hibán — validáció (422), nincs releváns találat
  (404), modellhiba (502), timeout (504), váratlan hiba (500). Szivárgásvédelem az OWASP
  irányelvei szerint: stack trace és belső részletek csak a szerver-oldali logba mennek,
  a kliens generikus üzenetet kap.
- Integrációs tesztek (`tests/test_api_integration.py`, TestClient, hálózat és fizetős
  szolgáltatás nélkül): a kiírás 6. szakaszának négy útja — sikeres kérdésfeldolgozás,
  hibás bemenet, üres találati lista, modellhiba/timeout — szkriptelt fake pipeline-okkal,
  a teljes HTTP veremen át; plusz egy teszt az éles stub-bekötésre.
- Függőségek bővítése: `fastapi`, `uvicorn` (futtatás), `httpx` (dev, TestClient);
  `requirements.lock` frissítése.

**Kimarad** (szándékosan, későbbi change-ek): chunkolás, embedding, vektoradatbázis,
LangGraph-gráf, valódi LLM- és embedding-integráció, Ollama lokális mód, Dockerfile,
README-frissítés.

## Capabilities

### New Capabilities

- `ask-api`: a kérdés-válasz HTTP API felület — `POST /ask` szerződés (validáció, sikeres
  válasz forrásazonosítással, hiányzó találat és modellhiba leképezése), `GET /health`,
  egységes RFC 9457 hibaválasz-formátum `code` hibakóddal, naplózás, a cserélhető
  `RagPipeline` varrat és az offline integrációs tesztek követelménye.

### Modified Capabilities

(nincs — a meglévő `doc-conversion` spec nem változik)

## Impact

- **Új függőségek:** `fastapi`, `uvicorn` (futtatás); `httpx` (dev — a Starlette TestClient
  igényli). Keretválasztás háttere: a kiírás szó szerint említi a FastAPI-t; a Pydantic
  validáció már a projekt stackje (`pydantic-settings`), az automatikus OpenAPI `/docs`
  lefedi a „mintakérések dokumentálása" követelményt, az async alap a későbbi 5. szakasz
  (konkurencia) leírását segíti. Producciós fejlődési út (gunicorn + UvicornWorker) a
  skálázási README-fejezet témája, nem ennek a change-nek.
- **Új fájlstruktúra:** `src/rag_api/api/` (`app.py`, `routes.py`, `errors.py`),
  `src/rag_api/rag/` (`pipeline.py` — protokoll, stub, tartomány-hibák),
  `tests/test_api_integration.py`.
- **Módosított fájlok:** `pyproject.toml` (függőségek), `requirements.lock`,
  `src/rag_api/config.py` (API-beállítások, pl. host/port).
- **Nem érintett:** `src/rag_api/ingestion/`, a CLI `convert` alparancsa, a meglévő tesztek.
