# rag-api — fejlesztői dokumentáció

Ez a korábbi README technikai tartalma: telepítési és architektúra-referencia;
a projekt README-je mostantól kézzel készül.

RAG-komponenst használó backendalkalmazás — magyar munkajogi korpusz
kérdés-válasz rendszer. (A projekt OpenSpec change-ekenként épül fel.)

## Telepítés és tesztek

Python >= 3.12 kell (fejlesztve 3.14-en). A függőségek kizárólag a rögzített
`requirements.lock`-ból települnek — a teszteké is (pytest, httpx benne van),
így minden gép ugyanazokat a verziókat kapja. Az első telepítéshez internet
kell (a build izolációhoz és a letöltésekhez):

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.lock   # Windows; Linuxon: .venv/bin/pip
.venv/Scripts/pip install --no-deps .            # az alkalmazás + rag-api CLI
```

A `--no-deps` szándékos: a feloldást kizárólag a lock vezeti (a pyproject
verziótartományai csak tájékoztatók) — a Dockerfile is így telepít.

### Tesztfuttatás

```
.venv/Scripts/pytest
```

A teljes tesztkorpusz **offline és fizetős szolgáltatás nélkül fut**: a
modell- és tárolókomponensek helyettesítőkkel (fake/mock), az integrációs
láncok (API, RAG-gráf, vektortár) tmp könyvtárakkal és fake embeddinggel
futnak — hálózat és API-kulcs nem kell hozzájuk. A valódi szolgáltatásokat
használó ellenőrzés nem pytest-lépés, hanem a lokális mód 7 lépéses
futtatása (lent) vagy a felhős módú `rag-api serve` (preflight a valódi
végpontokkal).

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
rag-api model download llm        # LLM modell letöltése (~3 GB)
rag-api model download --force    # újraletöltés, ha már megvan
```

- **`embedding` target:** a `Settings`-ben rögzített pin alapján tölti a
  [Qwen/Qwen3-Embedding-0.6B-GGUF](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF)
  repóból a `Qwen3-Embedding-0.6B-Q8_0.gguf` fájlt (rögzített commit revision,
  ~609 MB) a `MODELS_DIR/{repo}/` alá (alap: `tools/models/`). A letöltés
  közben sha256-tal ellenőrzött (a HF API-ból publikált összeggel), és atomi:
  megszakadt letöltés nem hagy részleges fájlt. Azonos pin mellett, ha a fájl
  már megvan, a parancs nem tölt le újra (`--force` felülírja).
- **`llm` target:** a `Settings`-ben rögzített LLM pin alapján tölti a
  [ggml-org/Qwen3.5-4B-GGUF](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF)
  repóból a `Qwen3.5-4B-Q4_K_M.gguf` fájlt (rögzített commit revision, ~3 GB;
  indoklás és kiesett jelöltek:
  [docs/research/local-llm-hungarian-rag.md](research/local-llm-hungarian-rag.md))
  — ugyanazzal a sha256-ellenőrzött, atomi letöltési és újrahasznosítási
  viselkedéssel, mint az embedding target.
- **Dinamikus default:** target nélkül a `USE_LOCAL_LLM` környezeti változó
  dönt — `false` (alap) esetén az embedding modell töltődik; `true` esetén
  az alapértelmezett halmaz mindkét modell (embedding, majd llm), a már
  letöltött fájl újratiletöltés nélkül újrahasznosul.

**Igények és korlátok:** az első letöltéshez internet és Hugging Face-elérés
kell. A pin a `Settings`-ben (`EMBEDDING_MODEL_REPO` / `EMBEDDING_MODEL_FILE` /
`EMBEDDING_MODEL_REVISION`) kézzel frissíthető, ha új modellre váltasz; a HF
API névtelen hívása rate limit alá eshet — a parancs kézi, alkalmi futtatásra
csinált.

## HTML-források konvertálása (`rag-api convert`)

A verziókezelt HTML-forrásokat (`source/html/`) konvertálja markdownná a
`data/markdown/` könyvtárba — ez a korpusz újragenerálható forrása:

```
rag-api convert
```

- **Mikor kell:** ha a HTML-források változnak (új jogszabályváltozat,
  hatály-frissítés) vagy saját HTML-forrást adsz hozzá. Friss klónban
  **elhagyható**: ha a `data/markdown`-ban nincs jogszabály-md, az
  `rag-api index` maga átmásolja a verziókezelt `source/markdown/` korpuszt
  (bootstrap) — lásd a Vektorindex fejezetet.
- **Hibatűrés:** egy hibás fájl nem állítja le a futást — a hiba a fájl
  nevével a stderrre kerül, a többi fájl konvertálása folytatódik; a kilépési
  kód jelzi, ha bármelyik fájl elbukott.
- **Célzott kinyerés:** csak a jogszabály-szöveg konténer (`#tartalom`) jut
  át; a hatály-banner, a navigáció és a horgonyok kiszűrve.

## Vektorindex építése (`rag-api index`)

A konvertált markdown-korpuszból egyetlen parancs építi fel a kereshető
vektorindexet (Chroma, embedded mód):

```
rag-api index
```

Friss klónban a `data/markdown` gyakorlatilag üres (a jogszabály-korpusz
nincs verziókezelve): a parancs ilyenkor **bootstrapként** a verziókezelt
`source/markdown/` könyvtárból tölti fel a jogszabály-mdeket, és kiírja a
másolt fájlok számát. A jegyzetfájlok (`HUMANS.md`, `AGENTS.md`) mindig
kizárásra kerülnek az indexelésből — sosem kerülnek be az indexbe.

A parancs **teljes rebuildet** hajt végre: az új index egy munkakönyvtárban
épül fel, és csak a sikeres, megszámolt feltöltés után cserélődik a helyére —
megszakadt futás nem hagy részleges indexet (a régi használható marad). A
chunkek a dokumentumszerkezetet követik: címsor-hierarchia mentén bontás,
majd ~1200 karakteres méretre igazítás (~180 karakter átfedéssel), minden
chuncken a forrásdokumentum és a címsor-út (`document`, `section`) — ezekből
készül az API válaszának forráslistája. A távolság-mérték explikált cosine; a
collection metaadatába bekerül a pinált modell identitása
(`repo/fájl@revision`) és a vektorok dimenziója. Az indexelés az
`EMBEDDING_ENDPOINT` végpontot hívja — lokálisan a llama-server
`/embeddings`-ét, felhős szolgáltató esetén ugyanez a kliens, csak más
konfigurációval.

**Friss klónban a korpusz magától megvan:** ha a `data/markdown`-ben nincs
jogszabály-md (egyenlőre csak a személyes jegyzetfájl lehet ott), az
indexelés előtt az `rag-api index` átmásolja a verziókezelt
`source/markdown/*.md` fájlokat — a `rag-api convert` csak akkor kell, ha
a `source/html`-ből újragenerálod a markdown-eket. A személyes jegyzetfájl
(`HUMANS.md`/`AGENTS.md`) sosem kerül az indexbe: a chunking mindkét néven
kizárja.

**Beállítások (a `Settings` teljes mezőlistája, mind felülírható env-vel
vagy `.env`-fel):**

| Változó | Alapérték | Jelentés |
|---|---|---|
| `SOURCE_DIR` | `source` | HTML-források gyökere (a `html/` almappa) |
| `MARKDOWN_DIR` | `data/markdown` | a konvertált korpusz — az index bemenete |
| `CHROMA_DIR` | `data/chroma` | a vektorindex könyvtára (nincs verziókezelve) |
| `COLLECTION_NAME` | `jogszabalyok` | a Chroma collection neve |
| `RETRIEVAL_TOP_K` | `4` | hány chunk megy a válaszgenerálás kontextusába |
| `RETRIEVAL_MAX_DISTANCE` | `0.6` | relevancia-küszöb: cosine távolság, KISEBB = jobb; ha minden jelölt felette van, a rendszer „nincs releváns dokumentum" választ ad (HTTP 404) |
| `EMBEDDING_ENDPOINT` | `http://127.0.0.1:8081/v1` | OpenAI-kompatibilis embedding végpont — felhős és lokális mód ugyanez a kliens, csak más konfiguráció. A `/v1` a base URL része: az SDK az `/embeddings` útvonalat fűzi hozzá |
| `EMBEDDING_MODEL_REPO` / `_FILE` / `_REVISION` | Qwen3-Embedding-0.6B pin | a modell identitása; eltérés az indexben rögzítettől a `serve` indulását tiltja |
| `API_KEY` | *(nincs default)* | a felhős végpont kulcsa; lokális módban nem kell |
| `API_HOST` / `API_PORT` | `127.0.0.1` / `8000` | az API címe |
| `ENGINE_TAG` / `ENGINE_DIR` | `b12816` / `tools/llama-cpp` | llama.cpp motor pin és telepítés |
| `MODELS_DIR` | `tools/models` | letöltött GGUF modellfájlok |
| `LLM_MODEL_REPO` / `_FILE` / `_REVISION` | ggml-org Qwen3.5-4B pin | a lokális LLM modell identitása (`rag-api model download llm`); üres `LLM_MODEL` ebből defaultol lokális módban |
| `USE_LOCAL_LLM` / `LLM_ENDPOINT` | `false` / `http://127.0.0.1:8082/v1` | az LLM mód kapcsolója és a chat-végpont base URL-je (a `/v1` a base része, ahogy az embeddingnél is). Default `false` — a fejlesztés felhős LLM-mel történt (lásd `.env.example`) |
| `LLM_MODEL` | *(nincs default)* | a válaszgeneráló chat-modell azonosítója (GLM Coding Plan: `glm-5.3-flash`); üresen a `serve` rag módban nem indul el |
| `LLM_TIMEOUT` | `60` | a chat-hívás határideje másodpercben (a GLM kötelező thinking módja miatt nagylelkű) |
| `RAG_PIPELINE` | `rag` | `rag` = valódi RAG-gráf, `stub` = modell nélküli helyettesítő (offline demó, HTTP-teszt) |

**Induláskori index-ellenőrzés:** a `rag-api serve` a végpontok mellett az
indexet is ellenőrzi: hiányzó index vagy a konfigurációtól eltérő
modell-identitás esetén **nem indul el** — az üzenet mindkét értéket és a
megoldást (`rag-api index`) nevesíti. Ez telepítési hiba, nem kéréskori hiba:
500-ös hibaválaszok helyett az indulás bukik el, és a `/health` nem hazudik.

## Az API indítása (`rag-api serve`)

```
rag-api serve
```

A parancs induláskor, az alkalmazás elindítása **előtt** ellenőrzi a
konfigurált modell-végpontokat (induláskori preflight):

- rag módban (default) **mindkét végpontot**: az embedding (`EMBEDDING_ENDPOINT`)
  és az LLM (`LLM_ENDPOINT`) végpontot egyaránt — a gráf mindkettőt használja,
  felhős és lokális LLM mellett is; a hiányzó `LLM_MODEL` szintén indulási hiba,
- stub módban (`RAG_PIPELINE=stub`) egyiket sem — a helyettesítő nem hív modellt.

Bármilyen HTTP válasz (401/403 is) azt jelzi, hogy a végpont él — a kulcs
érvényességét a preflight nem nézi előre. Nem elérhető végpont esetén az API
**nem indul el**: a parancs a végpont címét megnevező, érthető hibával, nem
nulla kilépéssel zár, így a rossz konfiguráció azonnal, nem az első kérésnél
derül ki. A hiányzó `API_KEY` csak figyelmeztetés (lokális LLM mellett nem is
kell); minden végpontnak van default értéke, egyedül az API kulcsnak nincs.

A végpont-ellenőrzés után a parancs az **index konzisztenciáját** is
ellenőrzi: hiányzó vagy elavult index esetén nem indul el (lásd a
Vektorindex fejezetet).

### A kérdés-válasz folyamat és mintakérések

A `/ask` egy egyszerű LangGraph-gráfon fut: **visszakeresés → válaszgenerálás**.
A kérdést a pinált Qwen3-Embedding vektorizálja (a lokális llama-serveren), a
legfeljebb `RETRIEVAL_TOP_K` db, a `RETRIEVAL_MAX_DISTANCE` alatt maradó chunk
a kontextus; a választ az `LLM_ENDPOINT`-on elérhető OpenAI-kompatibilis
chat-modell generálja (alap: GLM Coding Plan, `glm-5.3-flash`) — csak a
kontextusból, magyarul. A forráslista a chunkek `document`/`section`
metaadatából készül, páronként deduplikálva — nem az LLM-től kérjük a
hivatkozást.

```
curl -s http://127.0.0.1:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "Mennyi a próbaidő, és hogyan bővíthető?"}'
# → 200: {"answer": "...45. § (5)...", "sources": [{"document": "2012_ev_I_Mt", "section": "..."}]}

curl -s http://127.0.0.1:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "Mennyibe kerül egy kvantumszámítógép?"}'
# → 404 problem+json: {"code": "no_relevant_documents"} — modellhívás nélkül
```

Megjegyzések:

- **A GLM thinking módja kötelező** (nem kapcsolható ki): a válaszidő
  jellemzően 3–6 másodperc; az `LLM_TIMEOUT` (60 s) ezért nagylelkű.
- **Offline demó / HTTP-teszt:** `RAG_PIPELINE=stub` mellett az API modell és
  index nélkül is fut — minden kérdésre determinisztikus, önjelölő
  helyettesítő választ ad.

### A lokális mód teljes futtatása lépésenként

```
rag-api engine download                                        # 1. llama.cpp motor (~40 MB)
rag-api model download                                         # 2. mindkét modell (~609 MB + ~3 GB)
rag-api convert                                                # 3. HTML→markdown (friss klónban elhagyható: az index a source/markdown-ból pótolja a korpuszt)
llama-server --embeddings -m tools/models/Qwen/Qwen3-Embedding-0.6B-GGUF/Qwen3-Embedding-0.6B-Q8_0.gguf --port 8081   # 4. embedding szerver
llama-server -m tools/models/ggml-org/Qwen3.5-4B-GGUF/Qwen3.5-4B-Q4_K_M.gguf --port 8082 -c 8192 --reasoning-budget 0                      # 5. chat szerver
rag-api index                                                  # 6. vektorindex (~2400 chunk)
rag-api serve                                                  # 7. API a 8000-es porton
```

A 4. és 5. lépés a letöltött `llama-server` binárissal fut (pl.
`tools/llama-cpp/b12816/llama-server.exe`); a végpontok az
`EMBEDDING_ENDPOINT`-en és az `LLM_ENDPOINT`-en válaszolnak, az alkalmazást
külön konfigurálni nem kell. Az 5. lépés `-c 8192`-je a kontextus-ablak:
4 chunk kontextusa (~2k token) plusz az 1024-es kimeneti keret fér bele; a
`--reasoning-budget 0` a Qwen3.5 alapból bekapcsolt thinking módját kapcsolja
ki — a RAG-kérdésekre a válasz kivonatoló, a thinking önmagában túlfogyasztaná
az 1024-es keretet és üres választ adna (élesben ellenőrizve).
A chat szerverhez `API_KEY` nem kell; `USE_LOCAL_LLM=true` (pl. a `.env`-ben)
mellett az üres `LLM_MODEL` is működik: a modell-név a pinált fájl nevéből
(`Qwen3.5-4B-Q4_K_M`) defaultol — a llama-server a chat `model` mezőjét úgyis
figyelmen kívül hagyja. A két futtatási mód közti váltás tehát kizárólag
konfiguráció: a felhős módhoz `USE_LOCAL_LLM=false` + `LLM_ENDPOINT` +
`LLM_MODEL` + `API_KEY`, a lokálishoz `USE_LOCAL_LLM=true` — alkalmazáslogika
nem változik.

## Docker futtatás (publikált image)

Az API konténerként is elérhető: **`kingtom22/rag-api:0.1.0`** (és `latest`),
mely a már elkészített vektoradatbázist (`data/chroma`) is tartalmazza —
indexelés nélkül is kiszolgálja a `/ask`-ot. A kép Docker Hardened Image
alapú (`dhi.io/python:3.14-debian13`, Debian 13, nonroot, shell nélküli
runtime — a base image lehúzásához egyszer be kell jelentkezni egy ingyenes
Docker-fiókkal: `docker login dhi.io`).

**Nem kell buildelni:** a kép a kész vektoradatbázissal együtt van publikálva,
az alábbi pull + run elegendő. A repóból `docker build` friss klónból **nem
működik** — a `data/chroma` szándékosan nincs verziókezelve, mert az indexet
élő `EMBEDDING_ENDPOINT` építi (`rag-api index`), ami build alatt nem
futtatható. A Dockerfile ezért a build legelején ellenőrzi a kész indexet, és
hiánya esetén — a lassú lépések előtt — a két lehetőséget (publikált image
vagy helyi indexelés) nevesítő hibaüzenettel áll le.

```
docker pull kingtom22/rag-api:0.1.0

# hoston futó embedding szerverrel (llama-server, l. fent) és felhős LLM-mel:
docker run --rm -p 8000:8000 --name rag-api \
  -e EMBEDDING_ENDPOINT=http://host.docker.internal:8081/v1 \
  -e LLM_ENDPOINT=https://api.z.ai/api/coding/paas/v4 \
  -e LLM_MODEL=glm-5.3-flash \
  -e API_KEY=<a kulcsod> \
  kingtom22/rag-api:0.1.0

curl http://localhost:8000/health    # {"status":"ok"}
```

- Modellszerver **teljesen nélkül** is kipróbálható (stub mód, modellhívás
  nélküli válasz): adj `RAG_PIPELINE=stub` env-t, és nem kell `EMBEDDING_ENDPOINT`/LLM sem.
- A konténer **nonroot (uid 65532)** userként fut (`API_HOST=0.0.0.0` az
  image-ben); a beépített vektor-DB a konténeren belül `data/chroma` útvonalon van,
  a konténer uid-ja tulajdonában.
- Méret ~0,95 GB (linux/amd64; a venv a nagy tétel). Titok nincs a képben
  (`.env` kizárva); a kulcsok kizárólag env-ből mennek.
- `docker-compose` nincs: a modell-végpontok konténeren kívül futnak, a
  csatlakozás env-konfiguráció (`host.docker.internal` Docker Desktopon).

## Hardver megjegyzés (fejlesztői gép, 16 GB RAM)

A lokális mód fejlesztése és használata egy Lenovo laptopon történik:
AMD Ryzen 7 5700U (8C/16T), Radeon Vega 8 iGPU, **16 GB DDR4 össz-RAM**,
Windows 11 Pro + WSL2. Ez a következőket jelenti:

- **Memória-igény:** embedding (~0,6 GB) + LLM Q4_K_M (~3 GB, l. a pinált
  `Qwen3.5-4B-Q4_K_M.gguf`) + KV cache együtt ~4 GB — belefér, de más nagy
  memóriafaló alkalmazások (böngésző, IDE) mellett érdemes bőven szabad
  RAM-mal indítani (jelenlegi gépen nyugodt állapotban ~10 GB foglalt).
- **WSL2 korlát:** a WSL2 alapértelmezetten a fizikai RAM ~50%-át kapja
  (~7,4 GB); ennél több kell, ha a motor Dockerben/WSL2-ben fut, akkor
  `.wslconfig`-be `memory=10GB` (vagy több) kell. A legegyszerűbb út a
  llama.cpp **natív Windows-os futtatása** (a Vulkan buildhez elég az
  Adrenalin driver).
- **Várt sebesség:** Vega 8 iGPU-n + CPU-n mért ~8 token/s generálás 4B Q4_K_M
  modellel, thinking nélkül (valós /ask mérés: 35 s teljes válaszidő a 8000-es
  API-n át, 713 tokenes kontextussal). Ez a lokális mód ismert, elfogadott
  korlátja; az elsődleges (felhős) mód nem érintett.

## Ismert korlátok és egyszerűsítések (vektortár)

- **Chroma függőségi súlya:** a `chromadb` nagy transitív függőségi fát húz
  (onnxruntime, grpcio stb.) — a telepítés és a Docker image mérete ennek
  megfelelő; cserébe kész perzisztens tároló és beépített szerver-mód jár.
- **Táblázatos mellékletek:** a Ptk-méretű melléklet-táblák (egymagában
  ~78 ezer karakteres bekezdések) sor-értelmükben chunkolódnak — ezek a
  részek gyengén kereshetők; a célfelhasználói kérdések §-okra kérdeznek,
  így ez ritkán releváns.
- **Egy író:** embedded módban a tároló egy folyamatnak adható át. Az index
  offline CLI-lépés (`rag-api index`); futó API mellett újraépíteni nem
  támogatott — az API futás közben kizárólag olvassa az indexet.
- **Küszöb-kalibráció:** a `RETRIEVAL_MAX_DISTANCE` 0.6-os defaultja
  mért érték: a korpuszon belüli kérdések legjobb cosine távolsága 0.32–0.58,
  a korpuszon kívüliéké 0.62–0.75 — a küszöb a két klaszter közé került.
  A DEBUG szintű távolságnapló az új hangolás eszköze.
- **A válaszgeneráló LLM felhősben a GLM Coding Plan** (`glm-5.3-flash`): a FlashX/
  `-legal` változatok a plánban egyelőre nem elérhetők (csak feltöltött
  egyenleggel). A kötelező thinking mód miatt a válaszidő 3–6 másodperc, és
  a thinking tokenek a `max_tokens`-ba számolódnak — a gráf ezért 1024-es
  kimeneti limittel hív.
- **A lokális LLM** (`USE_LOCAL_LLM=true`, ggml-org Qwen3.5-4B Q4_K_M): a teljes
  RAG-folyamat API-kulcs nélkül fut — élesben ellenőrizve: magyarul korrekt,
  Mtk.-hivatkozásos válasz ~35 s alatt. A fejlesztőgép hardverén ez így is
  lassabb, mint a felhős modell 3–6 másodperce, és a válaszminőség is gyengébb
  lehet. A default ezért `false` (a fejlesztés felhős LLM-mel történt, lásd
  `.env.example`); a lokális mód a feladatkiírás §4-es ingyenes alternatívája.
  Az llama-server indítása kézi (fent, 4–5. lépés) —
  tudatos simplifikáció, az embedding szerver is kézi indítású.
- **Forrás = kontextus-szintű attribúció:** a forráslista a kontextusba tett
  chunkekből készül (deduplikálva), nem az LLM citációiból — egy chunk
  szerepelhet a források között anélkül, hogy a válasz konkrétan rá
  támaszkodott volna.

## Skálázás és párhuzamos felhasználók (vektortár nézőpontból)

- **Kérések elkülönítése:** az API állapotmentesen dolgoz — a vektorindex
  induláskor egyszer nyílik meg, utána kizárólag olvasásra használt, így
  párhuzamos kérések nem osztoznak módosítható állapotban; felhasználói
  adat a korpuszban nincs.
- **Párhuzamos végrehajtás:** a blokkoló műveletek a modell-végpontok HTTP
  hívásai (embedding most, LLM később); nagyobb terhelésnél aszinkron
  kliens és worker-pool, vagy több alkalmazás-példány mögött ugyanaz az
  index olvasása.
- **Erőforráskorlátok:** az embedding hívások timeouttal és batchelve
  (64 szöveg/kérés) mennek; a modell-végpont egyidejűségét a llama-server
  (vagy a felhős szolgáltató limitje) határolja — az LLM hívások
  timeout/retry/limit kezelése a következő change-ek területe.
- **Több példány és megosztott index:** a `CHROMA_DIR` egy kötetben osztva
  több read-only példánynak olvasható (Docker volume); ez a mai mód, írás
  nélkül. Ha több író vagy több gép kell: **a Chroma szerver-módra váltása
  ugyanaz a klienskód, csak konfiguráció** — `chromadb/chroma` konténer a
  docker-compose-ban, az alkalmazásban `host`/`port` csatlakozás.
- **Szűk keresztmetszet:** várhatóan a modell-végpont (embedding/LLM)
  átbocsátóképessége, nem a vektortár — a ~2400 chunkos indexen a cosine
  keresés milliszekundumos. Figyelt metrikák: kérés-késleltetés,
  modell-hívások ideje és hibaaránya, küszöb-átlépések aránya.
