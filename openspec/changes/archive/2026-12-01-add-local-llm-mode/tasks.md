# Tasks

## 1. Settings: LLM pin + modell-név defaultálás (D3, D5)

- [x] 1.1 TDD piros: `tests/test_config.py` — a mezőlista bővül a 3 LLM pin mezővel (`LLM_MODEL_REPO/_FILE/_REVISION`); új esetek: `use_local_llm=true` + üres `LLM_MODEL` → a pinált `llm_model_file` kiterjesztés nélküli neve lesz; explicit `LLM_MODEL` felülírja; `use_local_llm=false` + üres → üres marad. Futtatás: `pytest tests/test_config.py` → piros
- [x] 1.2 `src/rag_api/config.py`: 3 pin mező (default: `ggml-org/Qwen3.5-4B-GGUF` / `Qwen3.5-4B-Q4_K_M.gguf` / `8d43d974…`) + pydantic `model_validator` a modell-név defaultálásra. Futtatás: `pytest tests/test_config.py` → zöld

## 2. LLM modell letöltése (D2)

- [x] 2.1 TDD piros: `tests/test_model_download.py` — llm target: pin-feloldás a `llm_model_*` mezőkből, célútvonal `{models_dir}/{repo}/{fájl}`, reuse és `--force` (mockolt HTTP-vel, mint az embedding tesztek). Futtatás: `pytest tests/test_model_download.py` → piros
- [x] 2.2 `src/rag_api/models/download.py`: `download_model(settings, target="embedding"|"llm")` — a letöltési logika változatlan, csak a pin-tripla és a célútvonal függ a targettől. Futtatás: `pytest tests/test_model_download.py` → zöld

## 3. CLI: `model download llm` target és default (D6)

- [x] 3.1 TDD piros: `tests/test_cli.py` — `llm` target letölt (a mai „nem implementált" hiba helyett); target nélkül `use_local_llm=true` → mindkét modell (embedding, majd llm), `use_local_llm=false` → csak embedding (a `test_model_download_default_use_local_llm_le_hiba` teszt átírva). Futtatás: `pytest tests/test_cli.py` → piros
- [x] 3.2 `src/rag_api/cli.py` `run_model_download`: target-kezelés és üzenetek átírása. Futtatás: `pytest tests/test_cli.py` → zöld

## 4. Konfigurációs minta és dokumentáció (D4, D5)

- [x] 4.1 `.env.example`: `LLM_MODEL_REPO/_FILE/_REVISION` blokk + `USE_LOCAL_LLM` komment kiegészítése: a default `false`, mert a fejlesztés felhős LLM-mel történt — a gép hardvere (README hardver-jegyzet: ~50 GB/s sávszélesség, 1–2 perc / 300–400 token) a lokális generálást a fejlesztéshez használhatatlanná teszi; a lokális mód a feladat §4-es ingyenes alternatíva. Ellenőrzés: a fájl tartalma átolvasható, a pin-ek egyeznek a Settings defaultjaival
- [x] 4.2 `docs/dev-doc.md`: a „lokális mód teljes futtatása" listája 6 lépésre bővül a chat llama-server indításával (`--port 8082 -c 8192`); settings-tábla új pin sorai; a „a lokális LLM még nem része a lokális módnak" és „nem implementált" megfogalmazások törlése/frissítése a korlát-szakaszban és a `model download` fejezetben. Ellenőrzés: a dokumentált 6 lépés sorrendben végigkövethető, nincs belső ellentmondás

## 5. Teljes ellenőrzés (integráció)

- [x] 5.1 Teljes tesztfuttatás fizetős szolgáltatás nélkül: `pytest` → minden zöld, beleértve a preflight új esetét (`use_local_llm=true` + üres `LLM_MODEL` → indulás megy, nincs kulcs-figyelmeztetés)
- [x] 5.2 Éles lokális mód-ellenőrzés (kézi, egyszer — a „ténylegesen használható" bizonyíték és a D1/D6 architektúra-ellenőrzés): `rag-api engine download` + `rag-api model download` (mindkét modell) → mindkét llama-server kézi indítása (8081 embedding, 8082 chat) → `USE_LOCAL_LLM=true`, üres `LLM_MODEL`, `API_KEY` nélkül `rag-api serve` → `/health` ok, egy valódi magyar munkajogi kérdés `/ask`-on → 200 + források, válaszidő és minőség a dev-doc korlátainak megfelelő. Ha a b12816 motor nem ismeri a Qwen3.5 architektúrát: ENGINE_TAG emelés vagy D1 fallback pin, majd 5.2 ismét

## Workflow follow-up

- A projekt review-elvárásainak teljesülése után a change archiválása (`openspec archive add-local-llm-mode`), majd az archivált eredmény ellenőrzése.
