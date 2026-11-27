# Tasks

## 1. Függőségek és konfiguráció

- [x] 1.1 `fastapi` és `uvicorn` (futtatás), `httpx` (dev) hozzáadása a `pyproject.toml`-hoz, `requirements.lock` frissítése; ellenőrzés: `pip install -e ".[dev]"` hibátlanul lefut, `python -c "import fastapi, uvicorn, httpx"` sikeres
- [x] 1.2 `Settings` bővítése API-beállításokkal (`api_host`, `api_port`) és a `.env.example` frissítése; ellenőrzés: új `tests/test_config.py` esetek a mezőkre, pytest zöld

## 2. A varrat: `rag/` csomag

- [x] 2.1 `src/rag_api/rag/pipeline.py`: `RagPipeline` protokoll (`answer(question) -> RagAnswer`), `RagAnswer` és `Source` modellek, tartomány-hibák (`NoRelevantDocuments`, `ModelCallError`, `ModelTimeoutError`); ellenőrzés: `python -c "from rag_api.rag.pipeline import RagPipeline"` sikeres
- [x] 2.2 `StubPipeline` implementáció: determinisztikus, helyettesítő-választ jelző válasz, egységes forráslista; ellenőrzés: új `tests/test_pipeline.py` egységtesztek (determinisztikus válasz, jelzés megléte), pytest zöld

## 3. API réteg: hibaválasz-séma

- [x] 3.1 `src/rag_api/api/errors.py`: RFC 9457 hibaobjektum építő (`title`, `status`, `code` + opcionális `errors` lista) és az exception handlerek bekötése (validációs 422, tartomány-hibák 404/502/504, catch-all 500, `application/problem+json`); ellenőrzés: `tests/test_api_errors.py` — minden hibaválasz problem+json tartalomtípusú `title`/`status`/`code` mezőkkel
- [x] 3.2 Szivárgásvédelem és naplózás: a catch-all a kivételt naplózza, generikus `internal_error` választ ad; tartomány-hibák részletei (kivétel üzenete, timeout határidő) a logba; ellenőrzés: `tests/test_api_errors.py` eset — váratlan hibánál a törzs nem tartalmazza a kivételüzenetet, `caplog` a részletet tartalmazza

## 4. API réteg: végpontok

- [x] 4.1 `src/rag_api/api/routes.py` + `app.py`: `create_app(Settings)` app-factory, `POST /ask` pydantic request modellel (nem üres, nem szóköz `question`), a pipeline bekötése függőségi ponton, kéréséletciklus-naplózás; ellenőrzés: `tests/test_routes.py` — érvényes kérdés 200 `{answer, sources[]}`, üres/hiányzó/szóköz kérdés 422 `validation_error`
- [x] 4.2 `GET /health` végpont; ellenőrzés: `tests/test_routes.py` — health 200 és működést jelez

## 5. Integrációs tesztek

- [x] 5.1 `tests/test_api_integration.py`: a kiírás négy kötelező útja a teljes HTTP-veremen szkriptelt fake pipeline-okkal — sikeres kérdésfeldolgozás (200 + forrás), hibás bemenet (422), üres találati lista (404 `no_relevant_documents`), modellhiba (502 `model_upstream_error`) és timeout (504 `model_timeout`); ellenőrzés: pytest hálózat és API-kulcs nélkül zöld
- [x] 5.2 Alapbekötés tesztje: az app beépített `StubPipeline`-sel érvényes kérdésre 200-at és helyettesítő-jelzést adó választ ad, külső szolgáltatás nélkül; ellenőrzés: az 5.1-es csomag egy eseteként zöld

## 6. Záró ellenőrzés

- [x] 6.1 Teljes tesztcsomag offline futtatása (régi + új tesztek); ellenőrzés: `pytest` zöld, internetkapcsolat nélkül is
- [x] 6.2 Füstpróba: `uvicorn rag_api.api.app:app` indítás, majd `curl` mintakérések (`POST /ask` érvényes és üres kérdéssel, `GET /health`); ellenőrzés: a válaszok megfelelnek a spec forgatókönyveinek, `/docs` megnyílik
