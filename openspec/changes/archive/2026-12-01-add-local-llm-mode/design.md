# Design: add-local-llm-mode

## Context

Az embedding már lokális: llama.cpp `llama-server` a 8081-es porton, modell
letöltés (`rag-api model download`) rögzített pinről, atomi `.part` + sha256 +
újrahasznosítás logikával (`models/download.py`). A válaszgeneráló LLM viszont
kizárólag felhős: a `rag/graph.py` a `ChatOpenAI`-t `LLM_ENDPOINT` + `LLM_MODEL`
+ `API_KEY` hármas hívja. A `use_local_llm` ma három helyen él: a `model
download` defaultját hibára hajtja, a serve API_KEY-figyelmeztetését nyomja el,
és a `.env.example`-ben dokumentált. A research
([docs/research/local-llm-hungarian-rag.md](../../../docs/research/local-llm-hungarian-rag.md))
már kiválasztotta a lokális modellt; a hardver-korlát (16 GB RAM, ~50 GB/s
memória-sávszélesség, ~3–6 token/s) a README-ben és a dev-docban dokumentált.

## Goals / Non-Goals

**Goals:**

- A teljes RAG-folyamat API-kulcs nélküli futtatása (feladatkiírás §4).
- `USE_LOCAL_LLM=true/false` egyetlen env-változóval váltson a két mód között,
  alkalmazáslogika-változás nélkül.
- A letöltési út (pin, sha256, atomi csere, `--force`) egységes a két modellre.

**Non-Goals:**

- llama-server indító CLI-parancs (`serve`-szerű wrapper) — az embedding oldal
  is kézi indítás, a kiírás dokumentált elérést kér, nem orkesztrációt (D4).
- lokális módú fejlesztési/CI-környezet — a fejlesztés felhős LLM-mel marad (D5).
- Docker-compose, README-újraírás, Dockerfile-javítás — a hiányosságlista
  külön tételei.

## Decisions

**D1 — Modellpin: `ggml-org/Qwen3.5-4B-GGUF` @ `8d43d974…`, fájl
`Qwen3.5-4B-Q4_K_M.gguf` (3,03 GB, publikált sha256).**
Élőben ellenőrizve (HF API, 2026-11-28): a Qwen org nem ad ki hivatalos GGUF-ot
a 3.5-höz; jelöltek `ggml-org` (a llama.cpp csapat konverziója, kártyáján tipikusan
pontos llama-server paraméterek), `unsloth` (több kvantváltozat) és
`lmstudio-community`. A `ggml-org`-ot választjuk, mert a motor készítőjének
konverziója — de a pin a Settingsben kézzel cserélhető, mint az embedding pin.
Alternatíva elvetve: `Qwen/Qwen3.5-4B-GGUF` nem létezik.

**D2 — `download_model(settings, target=...)`: pin-feloldás per target.**
A letöltési logika (stream + sha256 + atomi csere + reuse) már cél-agnosztikus,
csak az embedding pinre van bedrótozva. A változás: a pin-tripla és a
célútvonal a target szerint oldódik meg; maga a letöltő kód változatlan.
Alternatíva: külön LLM-letöltő modell — elvetve, duplikáció lenne.

**D3 — Modell-név defaultálás pydantic `model_validator`-rel a Settingsben.**
`use_local_llm=true` + üres `llm_model` esetén a validálás után a `llm_model`
a pinált `llm_model_file` kiterjesztés nélküli neve (llama-server a chat
`model` mezőt úgyis figyelmen kívül hagyja; az SDK viszont megköveteli). Így a
`serve.py` preflight (`if not settings.llm_model`) és a `rag/graph.py`
(`ChatOpenAI(model=settings.llm_model, ...)`) változatlan marad — felhős módban
az üres név továbbra is indulási hiba. Alternatívák: (a) defaultolás a
preflightban és a gráfban külön-külön — két hívási hely, eltérhetnek; (b) új
`effective_llm_model()` segédfüggvény — minden olvasási helyet át kell írni.
A validator a legkisebb diff, egyetlen forrással.

**D4 — Nem készítünk llama-server indító parancsot.**
A dev-doc „lokális mód teljes futtatása" listája a kézi chat-indítást
dokumentálja: `llama-server -m tools/models/ggml-org/Qwen3.5-4B-GGUF/Qwen3.5-4B-Q4_K_M.gguf --port 8082 -c 8192`.
A `-c 8192` azért kell, hogy a 4 chunk kontextusa (~2k token) plusz az 1024-es
kimeneti keret biztosan beleférjen a defaultnál szűkebb ablakba. Ez tudatos
simplifikáció, a README korlátok szekciója jelzi.

**D5 — A default marad `use_local_llm=false` (felhős), a `.env.example`-ben
komment indokolja.**
Felhasználói döntés: a projekt a felhős LLM-mel készült, mert a fejlesztőgép
hardvere (Ryzen 7 5700U, ~50 GB/s memória-sávszélesség, Vega 8 iGPU) a lokális
generálást ~1–2 perc / 300–400 token sebességre lassítja — az agilis,
tesztvezérelt fejlesztéshez használhatatlan (README hardver-jegyzet). A default
ezért azt tükrözi, ahogy a rendszer fejlesztve lett; a lokális mód a feladat
§4-es követelményét teljesítő, egyszer élesben ellenőrzött ingyenes alternatíva.
A komment szövege erre a korlátra hivatkozik.

**D6 — Default target `use_local_llm=true` esetén: mindkét modell, sorban.**
Előbb embedding, aztán LLM; a reuse-logika miatt az ismételt futás csak a
hiányzót tölti. Ez egyértelműsíti a spec „az alapértelmezett halmaz" megfogalmazását.

## Risks / Trade-offs

- [A pinált `b12816` motor nem támogatja a Qwen3.5 hibrid (Gated DeltaNet)
  architektúráját] → a záró éles ellenőrzés (mindkét llama-server + egy valódi
  kérdés) mutatja ki; ilyenkor `ENGINE_TAG` emelés, vagy a research szerinti
  fallback pin (`Qwen3-4B-Instruct-2507` GGUF) — a pin cseréje csak Settings,
  nem kód.
- [3 GB modell + 0,6 GB embedding + KV ≈ 4 GB RAM] → a dev-doc hardver szakasza
  már most natív Windows-futtatást ajánl a WSL2 7,4 GB-os capja ellen; a korlát
  dokumentált, nem rejtett.
- [A lokális válasz 1–2 perc — a felhasználó türelmetlennek találhatja] → a
  dev-doc korlát-szakasz explikálja; a felhős mód default, és nem változik.
- [A validator bántja a `Settings` immutabilitását?] → pydantic
  `model_validator(mode="after")` szabványos, tesztelt viselkedés; a
  `test_config.py` fedli.

## Migration Plan

Nincs adatmigráció. A régi index él marad (az embedding pin nem változik).
Visszagörgetés: a change revertje — a `use_local_llm=true` felhasználóknál a
régi állapot (hibás `llm` target) tér vissza, de mivel a default `false` és a
publikált image felhős módot használ, egyetlen ismert felhasználót érint.

## Open Questions

*(nincs — a pin és a kapcsoló szemantikája le van zárva; a b12816 architektúra-támogatás a záró éles ellenőrzés tárgya, nem tervezési döntés)*
