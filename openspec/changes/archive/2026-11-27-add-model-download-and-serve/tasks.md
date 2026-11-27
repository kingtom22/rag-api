# Tasks

## 1. Konfiguráció

- [x] 1.1 `Settings` bővítése: `models_dir`, `embedding_model_repo`, `embedding_model_file`, `embedding_model_revision`, `use_local_llm`, `embedding_endpoint`, `llm_endpoint`, `api_key` a design D2/D7 szerinti defaultokkal — ellenőrzés: `tests/test_config.py` új tesztjei (defaultok, env-felülírás) zöldek
- [x] 1.2 `.env.example` frissítése az új mezőkkel, megjegyzéssel az API kulcs default nélküliségéről — ellenőrzés: a fájl tartalmazza az öss új mezőt

## 2. Modellletöltés (`model download`)

- [x] 2.1 HF metaadat-lekérés és letöltő modul: resolve URL, sha256 lekérés a HF API-ból, `.part` → atomi rename, reuse-ellenőrzés — ellenőrzés: új `tests/test_model_download.py` egységtesztek mockolt HTTP-val (sikeres letöltés, checksum-eltérés, megszakadt letöltés, reuse, `--force`) zöldek
- [x] 2.2 `rag-api model download` CLI alparancs: pozicionális target `[embedding|llm]`, dinamikus default a `use_local_llm` szerint, `--force`; `llm` target → nevesített, nem nulla kilépésű üzenet letöltés nélkül — ellenőrzés: `tests/test_cli.py` új tesztjei (default false/true, explicit embedding, explicit llm) zöldek
- [x] 2.3 README „Modellfájlok beszerzése" fejezet megfordítása: az embedding modell parancsos letöltése, az LLM letöltés mint továbbfejlesztési lehetőség, pin-ek dokumentálása — ellenőrzés: a dokumentált parancs szó szerint futtatható

## 3. Serve parancs preflighttal

- [x] 3.1 Preflight modul: HTTP probe rövid timeouttal (bármilyen válasz = elérhető, kapcsolódási hiba = végzetes); embedding mindig, LLM csak `use_local_llm=true`; kulcs-figyelmeztetés `use_local_llm=false` és üres `api_key` esetén — ellenőrzés: új `tests/test_serve_preflight.py` tesztek mockolt HTTP-val (nem elérhető végpont, LLM kihagyása false-nál, figyelmeztetés) zöldek
- [x] 3.2 `rag-api serve` CLI parancs: preflight → hiba esetén nevesített nem nulla kilépés, siker esetén `uvicorn.run` a `Settings` cím-portjén — ellenőrzés: `tests/test_cli.py` tesztje (preflight-hiba nem indítja az appot) zöld
- [x] 3.3 README: a `rag-api serve` futtatása, a default végpontok/portok és a kézi llama-server indítás dokumentálása — ellenőrzés: a dokumentált lépések sorrendben végigvihetők

## 4. Integrációs ellenőrzés

- [x] 4.1 Teljes tesztfuttatás + `openspec validate --strict` — ellenőrzés: `pytest` mind zöld, validátor warn nélkül zár
- [x] 4.2 Kézi próba: `rag-api model download` (valódi letöltés), ismételt futás (reuse), `rag-api model download llm` (hibaüzenet), `rag-api serve` llama-server nélkül (nevesített hiba), majd kézi llama-serverrel (elindul) — ellenőrzés: mind az öt lépés a spec szerint viselkedik
