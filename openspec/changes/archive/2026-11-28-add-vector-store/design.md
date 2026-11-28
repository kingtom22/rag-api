# Design

## Context

A korpusz-előállítás kész (`doc-conversion`: 7 jogszabály, ~2,5 MB markdown, megőrzött
címsor-hierarchia és §-bekezdések), az API réteg a `RagPipeline` protokoll mögött stubbal
fut (`ask-api`), a lokális modellmotor letöltése és a modell-végpontok beállítása az
in-flight `add-model-download-and-serve` change tárgya. A projekt a LangChain
ökoszisztémát használja: a feladatkiírás előírja a LangGraph-gráfot (későbbi change),
amely kész visszakeresésre épülne. A jelenlegi lock-fájl vektoros komponenst nem tartalmaz.

Skálafaktor, ami minden döntést keretez: várhatóan **1–4 ezer chunk**, 1024 dimenziós
vektorok — a keresés algoritmusi oldala (exact vs. közelítő) bármely választásnál
elhanyagolható költségű; a valódi döntések a tároló, a konfigurálhatóság és az
üzemeltetési viselkedés körül vannak.

## Goals / Non-Goals

**Goals:**

- Kereshető index a markdown-korpuszból, reprodukálható, egy parancsból újraépíthető.
- A modellváltás (felhős ↔ lokális) kizárólag konfigurációval; tesztek offline, fake
  embeddinggel.
- Az elavult index (más embedding-modell) felismerése és az indulás megtagadása.
- A `NoRelevantDocuments` tartományhiba komponens-szintű kiváltása, hogy az ask-api
  404-es útja a későbbi RAG-gráfban automatikusan működjön.

**Non-Goals:**

- RAG-minőség-értékelés, mérőszámok, kérdéskészlet (a feladat kifejezetten nem kéri).
- Szerver-módú Chroma, docker-compose szolgáltatás, több író támogatása (ez a skálázási
  fejezet „következő lépés" története, nem implementáció).
- A LangGraph-gráf és a válaszgenerálás — külön change.
- Upstream embedding-batch optimalizálás, gyorsítótárazás.

## Decisions

### D1: Tároló — Chroma a `langchain-chroma` integráción keresztül, embedded módban

Megfontolt alternatívák:

| Opció | Miért nem az lett |
|---|---|
| `InMemoryVectorStore` + `dump()`/`load()` | nullák a saját kódban, de a dump indentált JSON (~tízszeres méret), nincs modell-identitás meta a store-ban, nincs beépített skálázási út |
| saját SQLite-alapú `VectorStore` subclass | ~120–150 sor tároló-kód, amit a Chroma ingyen ad; erős mérnök-történet, de a projekt legyen kisebb |
| sqlite-vec | natív extension-kezelés platformfüggő bosszúság, amit e korpuszméret nem ér meg |
| pgvector / Qdrant most | külön szolgáltatás — a feladat kifejezetten kicsi, könnyen futtatható rendert kér |

Indoklás: a Chroma embedded módban (persist_directory) nulla szolgáltatás, de igazi
tároló-behavior (perzisztencia, upsert/filter/query); a `Chroma` osztály `host`/`port`
paraméterrel **ugyanabból a kódból** szerver módba vált — a skálázási fejezet
„több példány → Chroma konténer a compose-ban" lépése így konfiguráció, nem átírás.
Döntéshozó: a change tulajdonosa (a felhasználó) választotta a Chromát a fenti
alternatívák bemutatása után.

### D2: Teljes rebuild, nem upsert

Az index **származtatott artefakt** a markdown-ból — a `convert` parancs
„újrakeszül" mintáját követi. A futás elején a korábbi index tartalma eldobásra
kerül, az új a futás végéig teljes állapotban készül el, hogy megszakadt futás
ne hagyjon félkész, de használhatatlannak tűnő indexet (az `engine download`
atomitás-mintája). Alternatíva (determinisztikus hash-ID + upsert) elvetve:
idempotens részleges újraindexelést adna, amire nincs igény, cserébe plusz
azonosság-logika.

### D3: Cosine mérték explikált; modell-identitás a tároló metaadatában

A Chroma alapértelmezett távolsága L2 — a `retrieval_max_distance` küszöb ehhez
képest értelmezhetetlen lenne, ezért a cosine space explicit beállításra kerül
(a távolság ekkor 1 − cos_hasonlóság). A modell-azonosító és a dimenziószám a
tároló szintű metaadatba íródik az indexeléskor — ez váltja ki a korábban tervezett
külön meta-fájlt: a guard olvasni tudja, az indexCLI kiírja, nincs második
állapotfájl, ami szinkronból csúszhatna ki.

### D4: Embedding-integráció — `langchain-openai` `OpenAIEmbeddings`, mindig átadva

A Chroma `embedding_function` nélkül a saját alapértelmezett ONNX
embedding-modelljét tölti/letölti — ez szigorúan tilos: mindig a projekt
konfigurációból példányosított embedding-integrációja kerül átadásra. Az eredetileg
tervezett kézzel írt httpx-kliens helyett a `langchain-openai` `OpenAIEmbeddings`
osztálya: a felhős és a lokális (llama-server) mód ugyanez az osztály, eltérő
`base_url`/`model`/`api_key` konfigurációval — a feladat „váltás konfigurációval"
követelménye így is teljesül, de saját hálózati kód nélkül; a válaszgeneráló LLM
hívása is ugyanabból a klienscsaládból érkezik (`ChatOpenAI` — lásd az
`add-rag-graph` change). Két kötelező beállítás: `check_embedding_ctx_length=False`
(nem-OpenAI végpontnál különben a szövegek tiktoken tokenizálás után, token-listákként
indulnak útnak), és a base URL-ben a `/v1` is rész (llama-server:
`http://127.0.0.1:8081/v1`) — az SDK illeszti a `/embeddings` útvonalat. Tesztekhez
a LangChain determinisztikus fake embeddingjei, illetve MockTransport a kliens
`http_client` paraméterén át. A modell-identitás sztring formátumát az
`add-model-download-and-serve` mezőihez illesztjük (repo/fájl/revision alapú) — az
`OpenAIEmbeddings.model` mező ezt nem hordozza, a tároló-metaadat a Settings
pinekiből képzett sztring marad.

### D5: Telemetria kikapcsolva

A Chroma anonymized telemetriája alapból be van kapcsolva; a tároló-kliens
konfigurációja kikapcsolja. Take-home repo: reprodukálhatóság és privát szféra —
ne legyen kimenő forgalom, aminek nincs feladati indoka.

### D6: Score-szematika és küszöbpolitika

A Chroma `similarity_search_with_score` eredménye **távolság, kisebb = jobb**
(0 = azonos szöveg) — a logika és a konfigmező nevezéktana (max_distance) ezt
tükrözi, nem a hasonlóság-irányt. Küszöbpolitika: **egyenkénti szűrés** — csak a
küszöböt teljesítő jelölt megy tovább a promptba (alternatíva: „csak a legjobb dönt,
minden top_k bekerül" elvetve, mert a legjobb chunk miatt szemét is bekerülne a
kontextusba). A távolságok DEBUG szinten naplózásra kerülnek — ez az éles hangolás
eszköze; nem építünk külön kalibrációs CLI-t.

### D7: A küszöb értéke kalibrációval dől el, kiindulás 0.8

A szám modell-, nyelv- és chunkméret-függő — fejből nem állítható. A change-ben
kalibrációs feladat: néhány válaszolható és válaszolhatatlan kérdés távolság-eloszlásának
felmérése a DEBUG naplóból, a küszöb a két klaszter közé. Kemény megszorítás: a README
404-es mintakérésének működnie kell — túl laza küszöbnél szigorítás. Kiinduló default
0.8 (recall-barát: a hamis 404 bosszantóbb, mint az alkalmankénti gyenge találat, amit
a generálási prompt „csak a kontextusból válaszolj" utasítása is fékez).

### D8: Guard induláskor, nem kéréskor

Az elavult index (eltérő modell-identitás vagy dimenzió) **telepítési hiba**, nem
tranziens kérés-helyzet: (1) nem illik a 502/504 upstream-hiba-szókincsbe, az egyetlen
őszinte HTTP válasz egy generikus 500 lenne, ami elrejti az okot; (2) kéréskori guard
esetén a `/health` hazudna (200, miközben minden kérés elhasal); (3) az azonos minta,
mint az in-flight `serve` induláskori végpont-ellenőrzése — egy validációs család.
Az üzenet megnevezi mindkét értéket és a megoldást („futtasd: `rag-api index`").
Melléknyereség: az induláskor egyetlen közös, utána read-only tároló-példány készül —
a párhuzamos kérések állapotmódosítás nélkül osztoznak rajta (a §5-ös skálázási
gondolatmenet alapja).

### D9: Chunkezelés — kétlépcsős: MarkdownHeaderTextSplitter → RecursiveCharacterTextSplitter

A hivatalos LangChain chunking-útmutató strukturált markdownra pont ezt a mintát írja
(„split on document structure… follow with a size-based splitter”), a webes best
practice-kutatás is ezt támasztja alá (recursive baseline, 10–20% overlap; jogi
szövegre struktúra-érzékeny bontás). Megfontolt alternatívák: saját §-feldolgozó
(plusz kód, amit a splitter ad); `MarkdownTextSplitter` (csak markdown-separatoros
recursive — nincs címsor-metaadat, nálunk az kell); token-alapú méretezés
(`from_tiktoken_encoder` — magyar jogi szövegre pontatlan becslés, a Qwen3 32k
limitje miatt nem szükséges).

Konkrét konfiguráció: `MarkdownHeaderTextSplitter` mind a 4 címsorszintre
(`#`–`####`, a doc-conversion hierarchiája), a teljes címsor-út a chunk
metaadatában → ez a `section` mező; utána `RecursiveCharacterTextSplitter`
`chunk_size=1200`, `chunk_overlap=180` (10–20%), alap separator-listával — a
`". "` separator szándékosan kimarad, mert az `N. §` jelölést szétszabná.

**A döntést spike erősítette meg a valódi korpuszon** (2026-11, temp szkript,
később törölve): 2633 chunk, median 1068 karakter, max 1199 (a limit mindenhol
tart), 100% címsor-metaadat, rövid §-ok automatikusan csoportosulnak (Ptk: 1577
§ → 1280 chunk), hosszú §-ok a (1)(2)(3) bekezdés-határokon szakadnak. Megfigyelések
kezelése: kvázi-üres section-ök (két címsor között nincs szöveg; 241 db, pl. egyedül
álló „## I. Fejezet”) indexeléskor átlódnak — retrieval-zaj lennének; a §-bekezdés
csapdáját a `. ` separator kihagyása kezeli.

## Risks / Trade-offs

- [chromadb transitív függőségi súlya (onnxruntime, grpcio, kubernetes-kliens stb.)]
  → dokumentált korlát a README-ben; lock-fájl rögzíti; a Docker image méretnövekedését
  a Dockerfile-fejlesztésnél mérjük.
- [Rosszul kalibrált küszöb: túl szigorú = gyakori 404, túl laza = kontextusból
  hallucinált válaszok] → kalibrációs feladat + DEBUG távolságnapló + a README 404-es
  mintakérése mint állandó ellenőrzés.
- [A llama-server `/embeddings` végpontjának OpenAI-kompatibilitása feltevés]
  → a `langchain-openai` integráció vékony bekötése; a megvalósítás elején kis spike
  a lokális végpont ellenőrzésére.
- [Rövid §-ok gyenge embedding-jelkel] → a spike ezt kezelte: a recursive splitter
  a bekezdés-határon csoportosítja őket a chunk_size-ig; a kalibráció még visszajelezhet.
- [Ptk-méretű mellékletek táblázatai (egymagában ~78 ezer karakteres bekezdés)
  sor-értelmükben chunkolódnak] → dokumentált korlát a README-ben; a célfelhasználói
  kérdések §-okra kérdeznek, a melléklet-táblák ritkán relevánsak.
- [Ugyanazon §-ból több chunk kerülhet a találatokba → ismétlődő Source-elemek]
  → a forráslista deduplikálása (document, section) páron a RAG-gráf change
  feladataként jegyezve.
- [Index-újraépítés futó API mellett embedded módban nem támogatott (egy író)]
  → dokumentált üzemeltetési minta: index offline lépés, az API read-only fogyasztó;
  több író iránti igény = szerver-mód váltás (D1) a skálázási fejezet szerint.
- [A Chroma feltételezett sqlite-követelménye szűk Docker-alapképeken] → modern
  python:3.12 alapképen adott; a Docker-teszt a change teendője.

## Migration Plan

Nincs adatmigráció: az index származtatott artefakt, `rag-api index` bármikor
újraépíti; `data/` gitignored. Visszagörgetés = a change revertje (a korpusz és a
konvertálás érintetlen). Üzembe helyezési sorrend az `add-model-download-and-serve`
után: függőségek felvétele → `rag-api index` → `rag-api serve`; a README telepítési
folyamata ezzel bővül.

## Open Questions

- LEZÁRULT — a `retrieval_max_distance` default 0.6: valódi Qwen3-embedding
  kalibráció a teljes korpuszon (belső kérdések 0.32–0.58, korpuszon kívüliek
  0.62–0.75; a két klaszter nem fed át).
- A modell-identitás sztring pontos formátuma — az `add-model-download-and-serve`
  `Settings` mezőinek véglegesülésével zárható.
