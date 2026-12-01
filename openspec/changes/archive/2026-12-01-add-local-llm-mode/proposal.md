# Proposal: add-local-llm-mode

## Why

A feladatkiírás §4 szerint a teljes RAG-folyamatnak — válaszgenerálással együtt — fizetős
API-kulcs nélkül is futnia kell, és a két futtatási mód (felhős ↔ lokális) között
konfigurációval kell váltani. Ma az embedding már lokális (llama-server), de a válaszgeneráló
LLM kizárólag felhős (`glm-5.3-flash`): az `rag-api model download llm` nevesített hibával zár,
a `USE_LOCAL_LLM` kapcsoló csak egy figyelmeztetést nyom el, semmit nem kapcsol. Ez a
hiányosságlista (tasklist) legfontosabb, kritikus tétele.

## What Changes

- **Settings**: új LLM pin mezők (`LLM_MODEL_REPO` / `LLM_MODEL_FILE` / `LLM_MODEL_REVISION`),
  default a `ggml-org/Qwen3.5-4B-GGUF` @ `8d43d974…`, fájl `Qwen3.5-4B-Q4_K_M.gguf` (3,03 GB).
- **`rag-api model download`**: az `llm` target valódi letöltést végez ugyanazzal az atomi +
  sha256-ellenőrzött + újrahasznosító logikával, mint az embedding; target nélkül
  `use_local_llm=true` esetén mindkét modell letöltődik (a „nem implementált" hibák megszűnnek).
- **`USE_LOCAL_LLM` valódi kapcsoló lesz**: `true` + üres `LLM_MODEL` esetén a modell-név
  default a pinált GGUF-fájl neve lesz (a llama-server a chat `model` mezőt úgyis figyelmen
  kívül hagyja), a végpont defaultja már most a lokális 8082, és nem kell `API_KEY`. A default
  **`use_local_llm=false` marad** (felhős) — lásd design D5 a fejlesztési indoklással.
- **Kód nem változik**: a `rag/graph.py` és a `serve.py` érintetlen marad — a gráf a
  `ChatOpenAI`-t már most bármilyen OpenAI-kompatibilis végponttal működteti
  (`api_key` fallback `"EMPTY"`), a preflight rag módban már mindkét végpontot ellenőrzi.
- **Dokumentáció**: a dev-doc „lokális mód teljes futtatása" lépéslistája kiegül a kézi
  llama-server chat-indítással (`--port 8082`); a `.env.example` `USE_LOCAL_LLM` kommentje
  elmagyarázza, miért `false` a default (a fejlesztés felhős LLM-mel történt a gép
  hardver-korlátja miatt, lásd README).
- **Spec delták**: `local-models` és `serve` — a „nem implementált" hibaszcenáriók valódi
  letöltési/indulási viselkedéssé válnak.
- **Tesztek**: a meglévő CLI/model/config/preflight tesztek elvárásai frissülnek, új tesztek
  az llm-pin letöltésre és a modell-név defaultálásra.

## Capabilities

### New Capabilities

*(nincs — a változás meglévő capability-k Requirements szintjét módosítja)*

### Modified Capabilities

- `local-models`: az `llm` target és a `use_local_llm=true` alapú default target valódi
  letöltéssé válik (rögzített LLM pin, sha256, atomi csere, újrahasznosítás) — a
  „még nem implementált" hibaszcenáriók törlődnek, helyükre letöltési sczenáriók kerülnek.
- `serve`: valódi módban az üres `LLM_MODEL` csak `use_local_llm=false` esetén tiltja meg az
  indulást; `use_local_llm=true` mellett a modell-név a pinált lokális modellből defaultol,
  így az API kulcs és explicit modell-név nélkül is elindul.

## Impact

- **Kód**: `src/rag_api/config.py` (pin mezők + modell-név defaultáló validator),
  `src/rag_api/models/download.py` (target-paraméteres pin-feloldás), `src/rag_api/cli.py`
  (default-target logika + llm üzenetek). `serve.py`, `rag/graph.py`, API-réteg: változatlan.
- **Konfiguráció**: `.env.example` (új pin változók, `USE_LOCAL_LLM` komment).
- **Dokumentáció**: `docs/dev-doc.md` (lokális mód lépések, settings-tábla, korlátok).
- **Tesztek**: `tests/test_cli.py`, `tests/test_model_download.py`, `tests/test_config.py`,
  `tests/test_serve_preflight.py` — frissítés + új esetek.
- **Függőségek**: nincs új függőség; a letöltésre kerülő modell ~3 GB diszk- és RAM-igényű
  (dokumentált hardver-korlát: natív Windows-futtatás ajánlott).
- **Kockázat**: a pinált `b12816` motor Qwen3.5 hibrid architektúra-támogatása csak éles
  futtatáson ellenőrizhető — fallback a `Qwen3-4B-Instruct-2507` pin (design D6).
