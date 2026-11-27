# rag-api

RAG-komponenst használó backendalkalmazás — magyar munkajogi korpusz
kérdés-válasz rendszer. (A projekt OpenSpec change-ekenként épül fel; a
teljes telepítési és architektúra-leírás a későbbi change-ekkel készül el.)

## Lokális modellmotor beszerzése (llama.cpp)

Az ingyenes, lokális futtatási mód alapja a llama.cpp motorja. A megfelelő
előre lefordított buildet egyetlen parancs beszerzi:

```
rag-api engine download
```

A parancs felismeri az operációs rendszert, a CPU-architektúrát és a
GPU-környezetet (NVIDIA → cuda build, Vulkan-képes GPU → vulkan build,
egyébként cpu build), majd a `Settings`-ben rögzített release taghez
tartozó assetet letölti és kicsomagolja a `tools/llama-cpp/{tag}/`
könyvtárba.

- **`ENGINE_TAG`** (alapérték: `b12816`): a rögzített llama.cpp release tag —
  reprodukálhatóság miatt az azonos gép mindig ugyanazt a buildet használja.
  Az aktuális tag itt található:
  <https://github.com/ggml-org/llama.cpp/releases> (pl. `b12816`).
- **`ENGINE_DIR`** (alapérték: `tools/llama-cpp`): a telepítési könyvtár;
  tag-enkénti almappával, verzióváltásnál a régi mappa kézzel törölhető.
- **`--backend {auto,cpu,vulkan,cuda}`**: a felismerés felülírása — pl.
  Vulkan-képes gépen `vulkaninfo` hiányában a cpu build jön létre; ilyenkor
  `--backend vulkan` kényszeríti a vulkan buildet.
- **`--force`**: újraletöltés, ha a motor már letöltve van.
- **Újrafelhasználás**: azonos tag esetén a parancs nem tölt le újra.

**Igények:** az első letöltéshez internet és GitHub-elérés kell; a cpu/vulkan
build jellemzően ~40 MB, a cuda build (cudarttal együtt) nagyobb, tag-enkénti
almappában (a `tools/` könyvtár nincs verziókezelve). A leendő lokális
futtatáshoz a korpusz méretétől függően 2–8 GB együttes RAM ajánlott.

**Korlátok:** a letöltött build integritása a HTTPS szállításra és a
kicsomagolás beépített ellenőrzésére épül, checksum-ellenőrzés nincs (a
llama.cpp release nem publikál sha256 összefoglalót). A GitHub API névtelen
hívása óránként 60 kérésre van korlátozva — a parancs kézi, alkalmi futtatásra
készült. Az embedding-végpont (a motor gyakorlati használata) külön
change-ben épül erre az alapra.

## Modellfájlok beszerzése (`rag-api model download`)

Az `engine download` kizárólag a **llama.cpp motort** (a `llama-server`
binárist) szerzi be. A modellfájlokat (GGUF súlyokat) egy másik parancs,
a `rag-api model download` tölti le a Hugging Face-ről:

```
rag-api model download            # default: az embedding modell
rag-api model download embedding  # explicit: csak az embedding modell
rag-api model download llm        # LLM letöltés — még NEM implementált
rag-api model download --force    # újraletöltés, ha már megvan
```

- **`embedding` target:** a `Settings`-ben rögzített pin alapján tölti a
  [Qwen/Qwen3-Embedding-0.6B-GGUF](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF)
  repóból a `Qwen3-Embedding-0.6B-Q8_0.gguf` fájlt (rögzített commit revision,
  ~609 MB) a `MODELS_DIR/{repo}/` alá (alap: `tools/models/`). A letöltés
  közben sha256-tal ellenőrzött (a HF API-ból publikált összeggel), és atomi:
  megszakadt letöltés nem hagy részleges fájlt. Azonos pin mellett, ha a fájl
  már megvan, a parancs nem tölt le újra (`--force` felülírja).
- **Dinamikus default:** target nélkül a `USE_LOCAL_LLM` környezeti változó
  dönt — `false` (alap) esetén az embedding modell töltődik; `true` esetén a
  default az LLM modellt is igényelné, ami még nem implementált, ezért a
  parancs letöltés nélkül, érthető hibával zár.
- **`llm` target — továbbfejlesztési lehetőség:** a lokális LLM (tervezett:
  Qwen3.5-4B Q4_K_M, ~2,4 GB; részletes indoklás és kiesett jelöltek:
  [docs/research/local-llm-hungarian-rag.md](docs/research/local-llm-hungarian-rag.md))
  letöltése a későbbi change-ekkel épül be ugyanennek a parancsnak az
  `llm` targetjére; ma a parancs nevesített hibával zár.

**Igények és korlátok:** az első letöltéshez internet és Hugging Face-elérés
kell. A pin a `Settings`-ben (`EMBEDDING_MODEL_REPO` / `EMBEDDING_MODEL_FILE` /
`EMBEDDING_MODEL_REVISION`) kézzel frissíthető, ha új modellre váltasz; a HF
API névtelen hívása rate limit alá eshet — a parancs kézi, alkalmi futtatásra
csinált.

## Az API indítása (`rag-api serve`)

```
rag-api serve
```

A parancs induláskor, az alkalmazás elindítása **előtt** ellenőrzi a
konfigurált modell-végpontokat (induláskori preflight):

- az **embedding végpontot** mindig (`EMBEDDING_ENDPOINT`, alap:
  `http://127.0.0.1:8081`),
- az **LLM végpontot** csak `USE_LOCAL_LLM=true` esetén (`LLM_ENDPOINT`,
  alap: `http://127.0.0.1:8082`).

Bármilyen HTTP válasz (401/403 is) azt jelzi, hogy a végpont él — a kulcs
érvényességét a preflight nem nézi előre. Nem elérhető végpont esetén az API
**nem indul el**: a parancs a végpont címét megnevező, érthető hibával, nem
nulla kilépéssel zár, így a rossz konfiguráció azonnal, nem az első kérésnél
derül ki. A hiányzó `API_KEY` csak figyelmeztetés (lokális LLM mellett nem is
kell); minden végpontnak van default értéke, egyedül az API kulcsnak nincs.

### A lokális mód teljes futtatása lépésenként

```
rag-api engine download                                        # 1. llama.cpp motor (~40 MB)
rag-api model download                                         # 2. embedding modell (~609 MB)
llama-server --embeddings -m tools/models/Qwen/Qwen3-Embedding-0.6B-GGUF/Qwen3-Embedding-0.6B-Q8_0.gguf --port 8081   # 3. kézi indítás
rag-api serve                                                  # 4. API a 8000-es porton
```

A 3. lépés a letöltött `llama-server` binárissal fut (pl.
`tools/llama-cpp/b12816/llama-server.exe`); az embedding szerver a
`EMBEDDING_ENDPOINT`-on válaszol, az alkalmazást nem kell külön
konfigurálni. Az LLM szerver indítása (a 8082-es porton) a későbbi LLM
change-ekkel válik használhatóvá — ma nem része a lokális módnak.

## Hardver megjegyzés (fejlesztői gép, 16 GB RAM)

A lokális mód fejlesztése és használata egy Lenovo laptopon történik:
AMD Ryzen 7 5700U (8C/16T), Radeon Vega 8 iGPU, **16 GB DDR4 össz-RAM**,
Windows 11 Pro + WSL2. Ez a következőket jelenti:

- **Memória-igény:** embedding (~0,6 GB) + LLM Q4 (~2,4 GB) + KV cache
  együtt ~3,5 GB — belefér, de más nagy memóriafaló alkalmazások
  (böngésző, IDE) mellett érdemes bőven szabad RAM-mal indítani
  (jelenlegi gépen nyugodt állapotban ~10 GB foglalt).
- **WSL2 korlát:** a WSL2 alapértelmezetten a fizikai RAM ~50%-át kapja
  (~7,4 GB); ennél több kell, ha a motor Dockerben/WSL2-ben fut, akkor
  `.wslconfig`-be `memory=10GB` (vagy több) kell. A legegyszerűbb út a
  llama.cpp **natív Windows-os futtatása** (a Vulkan buildhez elég az
  Adrenalin driver).
- **Várt sebesség:** Vega 8 iGPU-n becsült ~3–6 token/s generálás 4B Q4
  modellel (~1–2 perc egy 300–400 tokenes, kontextusba ágyazott válasz).
  Ez a lokális mód ismert, elfogadott korlátja; az elsődleges (felhős)
  mód nem érintett.
