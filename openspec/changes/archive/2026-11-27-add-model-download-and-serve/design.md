# Design

## Context

Az `engine download` (model-engine capability) már megoldja a llama.cpp motor
beszerzését: rögzített tag, atomi letöltés, újrafelhasználás — a modellfájlokra
(GGUF) viszont ma a kézi Hugging Face letöltés az egyetlen út. Az API-nak nincs
CLI indító parancsa. A pipeline embedding integrációja későbbi change; ez itt
nem érintett (lásd proposal.md — Why).

## Goals / Non-Goals

**Goals:**

- Modellfájlok parancsos beszerzése a motor-letöltő mintájára (pin, atomi,
  reuse, `--force`), sha256 ellenőrzéssel.
- `rag-api serve` induláskori végpont-ellenőrzéssel (preflight), default
  konfigurációval minden végpontra, az API kulcs kivételével.

**Non-Goals:**

- LLM modell letöltésének implementálása (README: továbbfejlesztési lehetőség).
- Pipeline embedding/LLM integrációja, llama-server programozott indítása.
- Felhőszolgáltató-specifikus hívási logika (a végpontok itt csak URL-ek).

## Decisions

- **D1 — Külön `model` alparancs-csoport, pozicionális targettel.**
  `rag-api model download [embedding|llm]`: a motor (bináris) és a modellfájl
  (súlyok) külön allatorvost érdemel, az `engine download` formátuma pedig így
  tükröződik. A flag-alak (`--models`) helyett pozicionális argumentum,
  ahogy a felhasználó kérte.
- **D2 — Dinamikus default a `use_local_llm` konfigurációból.** A `Settings`
  új `use_local_llm: bool = False` mezője dönt: false → default target az
  embedding; true → a default halmaz az LLM-et is igényli, ami ma nem
  implementált, ezért letöltés nélküli, érthető hiba. Amikor az LLM change
  érkezik, csak a flaget kell bekapcsolni, a CLI nem változik. Ma a mező csak
  a defaultot és a serve preflightot befolyásolja — szándékos, dokumentált
  előre-horgony.
- **D3 — Letöltés `urllib`-bel, pin-ek a `Settings`-ben.** `embedding_model_repo`
  / `embedding_model_file` / `embedding_model_revision` rögzített értékei
  (mint az `ENGINE_TAG`) adják a HF `resolve` URL-t; cél:
  `{models_dir}/{repo}/{fájl}` a `tools/models/` alatt (verziókezeletlen, mint
  a `tools/llama-cpp`). Letöltés `.part` fájlba, atomi rename — a motor
  staging-könyvtáras mintájának egyfájlos egyszerűsítése. Új függőség nincs.
- **D4 — sha256 ellenőrzés a HF API-ból.** A llama.cpp release nem publikál
  checksumot (ezért az `engine download` lemondatott róla); a HF viszont az
  LFS oid-ként publikálja a sha256-ot, így a letöltött fájl ellenőrzése itt
  olcsó és megakadályozza, hogy csonka GGUF csak a llama-server kusza hibájánál
  bukjon el. Eltérésnél a célfájl törlődik.
- **D5 — `llm` target szigorú szemantikája.** A kért halmaz ma nem
  teljesíthető → a parancs semmit nem tölt le, nem nulla kilépéssel, nevesített
  üzenettel lép ki (részleges siker félrevezető lenne). A README az LLM
  letöltést továbbfejlesztési lehetőségként dokumentálja.
- **D6 — Preflight: olcsó HTTP probe.** A `serve` minden ellenőrzött végpontra
  rövid timeouttal HTTP kérést küld (`urllib`, nincs új függőség); bármilyen
  HTTP válasz (401/403 is) = elérhető — a kulcs érvényességét szándékosan nem
  validáljuk előre; kapcsolódási/DNS hiba = végzetes, az API nem indul el. Az
  embedding végpont mindig, az LLM végpont csak `use_local_llm=true` esetén
  kerül ellenőrzésre.
- **D7 — Default értékek.** `embedding_endpoint` =
  `http://127.0.0.1:8081`, `llm_endpoint` = `http://127.0.0.1:8082` (a kézi
  llama-server indítás dokumentált portjai; kettő külön példány, nem ütköznek
  az API 8000-es portjával). `api_key` = `""` — szándékosan default nélkül:
  hiánya `use_local_llm=false` esetén figyelmeztetés, el nem vét.
- **D8 — Serve = `uvicorn.run` a `Settings` cím-portján.** Az uvicorn a
  meglévő FastAPI stack része; az alkalmazás (`api/app.py`) nem változik.

## Risks / Trade-offs

- [A rögzített revision pin a HF-en elavulhat, és a repo letörölheti a fájlt]
  → a pin és a forrás a README-ben dokumentált; a pin kézzel frissíthető a
  `Settings`-ben, a hiba a hiányzó fájlra nevesítve szól.
- [A HF API hívás (sha256) névtelen rate limit alá esik] → a parancs alkalmi,
  kézi futtatásra készül (mint az `engine download`); reuse-útvonal API hívás
  nélkül is működik, ha a fájl már megvan.
- [A preflight 401-et is „elérhetőnek" fogad, a rossz kulcs csak az első
  kérésnél bukik el] → szándékos egyszerűsítés; a kulcs-validálás szolgáltató-
  specifikus lenne, az integrációs change feladata.
- [A default végpontok localhost portjai ütközhetnek más helyi szolgáltatással]
  → env-ben felülírhatók; az ütközés a preflightban azonnal látszik.

## Migration Plan

Nem érintett: nincs adatmigráció; a `tools/models/` kézzel letöltött fájlok a
későbbi reuse-útvonalon felismerhetők (azonos útvonal-séma), különben az első
`model download` letölti őket.

## Open Questions

(nincs — a tervezés során minden hatókör-döntés lezárult)
