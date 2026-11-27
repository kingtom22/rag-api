# Proposal

## Why

A feladatkiírás 4. szakasza előírja, hogy az elsődleges (esetleg felhős) futtatási
mód mellett legyen ténylegesen használható, fizetős API-kulcs nélkül működő lokális
alternatíva — beleértve az embeddinget is. A lokális modellfuttatás alapja a
llama.cpp motorja: az embedding-végpont későbbi change-ekben erre a motorra épül.
Az első lépés a motor megbízható, platformfüggetlen beszerzése: kézi letöltés,
kicsomagolás és build-választás hibalehetőség, és nem reprodukálható.

## What Changes

- Új `rag-api engine download` CLI alparancs: felismeri az operációs rendszert,
  a CPU-architektúrát és a GPU-környezetet, majd ezek alapján kiválasztja a
  megfelelő előre lefordított llama.cpp buildet (cpu / vulkan / cuda / rocm /
  stb.), letölti és kicsomagolja a konfigurált könyvtárba
  (`tools/llama-cpp/{tag}/`).
- A release asset kiválasztása mintaillesztéssel történik a GitHub releases API
  válaszából, nem keménykódolt URL-lel — az asset-elnevezés sémája korábban már
  változott, ezért a mintaillesztés a stabil részre épül (`{tag}-bin-{os}-{backend}-{arch}`).
- A motor verziója (release tag) a `Settings`-ben rögzített, felülírható —
  reprodukálhatóság.
- A már letöltött motor újrafelhasználható: a parancs azonos tag esetén nem
  tölt le újra, hacsak `--force` nincs megadva.
- **Nem része ennek a change-nek** (későbbi change-ek): embedding-modell (GGUF)
  letöltése, `engine serve` alparancs, az alkalmazás-oldali embedding kliens és
  a RAG-index bekötése.

## Capabilities

### New Capabilities

- `model-engine`: a lokális modellmotor (llama.cpp) beszerzésének viselkedése —
  platform- és GPU-alapú buildfelismerés, letöltés, kicsomagolás, verziókezelés
  és újrafelhasználás.

### Modified Capabilities

(nincs — az `ask-api` és a `doc-conversion` követelményei változatlanok)

## Impact

- `src/rag_api/cli.py` — új `engine download` alparancs a meglévő `convert`
  mintájára
- `src/rag_api/config.py` — új mezők: `engine_dir`, `engine_tag` (+ dokumentált
  alapértékek)
- Új modul: `src/rag_api/engine/` (felismerés + letöltés logika, a CLI-től
  különválasztva, tesztelhetőség miatt)
- Függőségek: nincs új külső függőség (stdlib: `urllib`, `zipfile`, `tarfile`,
  `platform`, `subprocess`; a GitHub API és a release letöltése HTTPS)
- `.gitignore` — a `tools/` könyvtár kizárása
- README — a lokális motor beszerzésének dokumentálása (a feladatkiírás 4.
  szakaszának elvárása)
