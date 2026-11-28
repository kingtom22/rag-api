# Tasks

## 1. Függőségek és konfiguráció

- [x] 1.1 `langgraph` és `langchain-openai` felvétele a `pyproject.toml`-ba és a `requirements.lock`-ba — ellenőrzés: `pip install -e .[dev]` után mindkettő importolható a venv-ben
- [x] 1.2 `Settings` bővítése (`llm_model` üres defaulttal, `llm_timeout=60`, `pipeline_mode="rag"`) és a `.env.example` frissítése (`LLM_MODEL`, `LLM_TIMEOUT`, `RAG_PIPELINE`, base URL `/v1` megjegyzéssel) — ellenőrzés: `tests/test_config.py` új esetekkel zöld

## 2. RagGraph

- [x] 2.1 Gráf-modul: TypedDict állapot (`question`, `chunks`, `answer`, `sources`) és a `[retrieve]` csomópont (a retriever komponens hívása, kivételpropagáció) — ellenőrzés: unit teszt fake retrieverrel: találat → a chunkok a kontextus-állapotba kerülnek; minden jelölt kiszűrve → `NoRelevantDocuments` propagálódik, modellhívás nem történik
- [x] 2.2 `[generate]` csomópont: magyar kontextus-prompt (rendszerutasítás + chunk-blokkok dokumentum/szakasz címkével), `ChatOpenAI` hívás a Settingsből (base_url, model, api_key helyőrzővel üres kulcsnál, timeout) és a hibaleképezés (`APITimeoutError` az `APIConnectionError` előtt elkapva → `ModelTimeoutError`; egyéb → `ModelCallError`) — ellenőrzés: unit tesztek fake chat modellel: sikeres út; hibás út → `ModelCallError`; timeout → `ModelTimeoutError`
- [x] 2.3 Forráslista összeállítás: `(document, section)` párok deduplikálva, első előfordulás sorrendjében — ellenőrzés: unit teszt: ugyanabból a szakaszból több chunk → pontosan egy `Source` elem
- [x] 2.4 Gráf összeállítása (`[retrieve]` → `[generate]`, egyirányú él) és `RagPipeline` protokoll-konformitás — ellenőrzés: `runtime_checkable` `isinstance` ellenőrzés + invoke-teszt fake komponensekkel
- [x] 2.5 `build_default_pipeline`: `pipeline_mode` szerint stub vagy gráf; az aktív mód naplózása induláskor — ellenőrzés: app-factory teszt: stub mód index és modell nélkül determinisztikus választ ad; rag mód a konfigurált komponensekből gráfot épít

## 3. Preflight

- [x] 3.1 `serve` preflight: rag módban az embedding és az LLM végpont probe-ja egyaránt (függetlenül a `use_local_llm`-től), stub módban nincs probe; üres `LLM_MODEL` rag módban indulási hiba, a beállítást és a megoldást nevesítő üzenettel — ellenőrzés: `tests/test_serve_preflight.py` új esetekkel: felhős konfigurációnál is probe-olja az LLM végpontot; stub módban nem elérhető végpontok mellett is indul; üres modell-név → nem nulla kilépés

## 4. Integráció és dokumentáció

- [x] 4.1 Teljes offline integrációs teszt: fake embedding + fake chat modell + tmp könyvtárú Chroma index → `/ask` 200 válasz forrásokkal; küszöb feletti távolságoknál 404 `no_relevant_documents`; hibás fake chat → 502 — ellenőrzés: egy pytest a teljes HTTP-úton lefedi a három esetet
- [x] 4.2 Élő smoke (kézi): indított llama-server (embedding) + felhős LLM végpont: README-mintakérdés válasz forrásokkal; korpuszon-kívüli kérdés → 404; válaszidő-mérés az `LLM_TIMEOUT` default döntéséhez — ellenőrzés: a lejegyzett futás lefedi a mintakéréseket, és a default timeoutról dönt születik
- [x] 4.3 README: teljes indítási folyamat (convert → model/engine download → index → serve), a két futtatási mód és az offline demó (`RAG_PIPELINE=stub`), a base URL `/v1` szemantika, az új függőségek súlyának korlátja — ellenőrzés: a dokumentált parancsok szó szerint futtathatók

## Workflow follow-up

- Archive a change-ből (`openspec archive add-rag-graph`) a projekt review-elvárásainak teljesülése után — az `add-vector-store` archiválása után.
- Az archivált eredmény ellenőrzése (`openspec list --specs` — az új `rag-graph` capability megjelenik).
