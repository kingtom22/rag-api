# Proposal

## Why

A modellfájlok (GGUF súlyok) beszerzése ma kézi Hugging Face letöltés — hibalehetőség,
nem reprodukálható, és a README-be írt ellenőrzési teher a felhasználóra hárul. Az API-hoz
nincs CLI indító parancs, és a konfigurált modell-végpontok elérhetősége csak az első
kérésnél bukna el. A lokális mód használhatóságához (és a későbbi embedding-integrációs
change-hez) egy parancsos, rögzített, ellenőrzött modellbeszerzés és induláskori
végpont-ellenőrzés kell.

## What Changes

- Új `rag-api model download [embedding|llm] [--force]` CLI parancs:
  - pozicionális target nélkül (default) az **embedding** modellt tölti le; ha a
    konfigurációban `use_local_llm=true`, a default **mindkét** modell,
  - `embedding`: a Settingsben rögzített Hugging Face repo/fájl/revision pin alapján
    letölti a Qwen3-Embedding-0.6B GGUF-ot, HF API-ból származó sha256 ellenőrzéssel,
    atomi letöltéssel (`.part` → rename), már meglévő fájl esetén újrafelhasználással,
  - `llm`: ma egyértelmű, nem nulla kilépésű „még nem implementált" üzenet — az LLM
    modell letöltése a README-ben továbbfejlesztési lehetőségként dokumentálandó,
  - `--force`: újraletöltés (az `engine download` mintájára).
- Új `rag-api serve` CLI parancs: az API elindítása előtt ellenőrzi a konfigurált
  modell-végpontokat (URL + HTTP elérhetőség); elérhetetlen végpont esetén nem indul el;
  a hiányzó API kulcs csak figyelmeztetés. Minden végpont-beállításnak van default
  értéke, az API kulcsnak nincs.
- `Settings` bővítése: `models_dir`, `embedding_model_repo`, `embedding_model_file`,
  `embedding_model_revision`, `use_local_llm`, `embedding_endpoint`, `llm_endpoint`,
  `api_key`.
- README frissítés: a „Modellfájlok beszerzése — a CLI ezt NEM tölti le" fejezet
  megfordítása az embedding modellre, a llama-server kézi indításának
  dokumentálása, az LLM modell letöltése mint továbbfejlesztési lehetőség.

## Capabilities

### New Capabilities

- `local-models`: modellfájlok (GGUF súlyok) parancsos beszerzése — rögzített pin,
  ellenőrzött, atomi letöltés, újrafelhasználás; a target-választás (embedding/llm)
  és az LLM letöltés ma még nem implementált viselkedése.
- `serve`: az API szerver CLI-ből történő indítása induláskori modell-végpont
  ellenőrzéssel (preflight): mikor indul el, mikor nem, mi csak figyelmeztetés.

### Modified Capabilities

(nincs — a meglévő `ask-api`, `doc-conversion`, `model-engine` követelményei nem változnak)

## Impact

- `src/rag_api/cli.py`: két új alparancs (`model download`, `serve`).
- Új modul a modellletöltésnek (az `engine/download.py` mintáján), `urllib`-alapú,
  új Python-függőség nélkül.
- `src/rag_api/config.py`: új Settings-mezők; `.env.example` frissítése.
- `src/rag_api/api/app.py` körül serve-indítás (uvicorn); az API viselkedése nem változik.
- Tesztek: új egységtesztek mockolt HTTP-val és tmp-könyvtárral (mint
  `test_engine_download.py`).
- README, `.env.example` dokumentációs frissítése.
