# rag-api

Ezt a fájlt kézzel írom. Egyrészt kicsit tiszteletlenségnek érzem, másrészt azt akarom demonstrálni hogy amit leírok azt tényleg értem és nem csak kigenráltattam egy agentel. Van amit agenttel genráltattam, de az inkább kódból generált leírás és architektúra diagram amit amúgy sem kézzel ír az ember.

A részletes telepítési és architektúra-leírás a
[docs/dev-doc.md](docs/dev-doc.md) fájlban olvasható.

---

# Probléma rövid bemutatása

Laikus emberek nehezen tájékozódnak a jogi világban a szaktanácsadás drága a generikus agentek (chatgpt gemini) nem jogi tanácsadásra lett kitalálva generikus keresővel rendelkezik, így nem lesz oyan pontos mint egy speciálisan erre készített RAG rendszer. Érdekesség, létezik már ilyen, ennél akarok majd jobbat csinálni: [Mesterséges intelligencia alapú jogi információ kereső](https://jog.gov.hu/en/jogi-informacio-kereso)

<!-- AI generated -->
# Architektúra

A rétegek a kiírás §3 szerint különülnek el: API-réteg, alkalmazáslogika,
RAG-folyamat (LangGraph), tároló- és modellintegrációk, konfiguráció. Egy
ekérés útja: bemenet-ellenőrzés → visszakeresés (kérdés vektorizálása,
küszöbszűrt hasonlósági keresés a Chroma-indexben) → válaszgenerálás →
`answer` + `sources`; a hibák tartományhibaként (nincs releváns találat,
modellhiba, időtúllépés) jutnak el az egységes problem+json leképezésig.

```mermaid
flowchart TD
    C([Kliens]) -->|"POST /ask — question"| R
    R -->|"200 — answer + sources"| C

    subgraph API["API réteg · rag_api/api"]
        R["routes.py — POST /ask, GET /health<br/>bemenet-ellenőrzés: 1–1000 karakter"]
        ERR["errors.py — RFC 9457 problem+json<br/>404 · 422 · 502 · 504 · 500"]
    end

    subgraph ALK["Alkalmazáslogika · rag_api/rag"]
        P["pipeline.py — RagPipeline protokoll<br/>RAG_PIPELINE: stub vagy rag"]
        G["graph.py — LangGraph<br/>retrieve → generate"]
    end

    subgraph TAR["Vektortár · rag_api/store"]
        RET["retriever.py — top-k + küszöbszűrés<br/>cosine ≤ 0.6, különben nincs találat"]
        CH[("Chroma — data/chroma<br/>induláskor nyílik meg, utána read-only")]
    end

    subgraph MOD["Modell-integráció · OpenAI-kompatibilis"]
        EMB["embeddings.py<br/>kérdés vektorizálása"]
        LLM["ChatOpenAI<br/>kontextusból válasz (timeout)"]
    end

    EXT["Külső modellvégpontok — cseréjük csak konfiguráció:<br/>embedding: llama-server :8081 vagy felhős végpont<br/>LLM: llama-server :8082 (ingyenes mód) vagy GLM felhős (elsődleges)"]

    CFG["Settings · rag_api/config.py<br/>env / .env — USE_LOCAL_LLM, küszöb, top_k"]

    subgraph ELOK["Offline adat-előkészítés (indítás előtt)"]
        direction LR
        SRC[("source/ — html + markdown, verziókezelt")]
        MD[("data/markdown")]
        SRC -->|"rag-api convert,<br/>friss klónban bootstrap"| MD
        MD -->|"rag-api index — chunkolás + embedding"| CH
    end

    R --> P
    P --> G
    G -->|"retrieve"| RET
    RET --> EMB
    RET --> CH
    G -->|"generate"| LLM
    EMB --> EXT
    LLM --> EXT
    P -.->|"tartományhibák → 404/502/504"| ERR
    CFG -.->|"pipeline mód, küszöb, top_k"| ALK
    CFG -.->|"USE_LOCAL_LLM, végpontok"| EXT
```

- A `sources` lista a kontextusba kerülő chunkek `document`/`section`
  metaadatából készül, deduplikálva — nem az LLM-től kérjük a hivatkozást.
- A modellvégpontok cseréje kizárólag konfiguráció (`USE_LOCAL_LLM`,
  `EMBEDDING_ENDPOINT`, `LLM_ENDPOINT`): lokális llama-server és felhős
  szolgáltató ugyanazt az OpenAI-kompatibilis klienst használja.
- A vektorindex offline lépés (`rag-api index`); futó API mellett a Chroma
  csak olvasásra használt. A részletes indoklások:
  [docs/dev-doc.md](docs/dev-doc.md).
<!-- END AI generated -->

<!-- AI generated -->
# Telepítés

Python >= 3.12 kell; a függőségek kizárólag a rögzített `requirements.lock`-ból
települnek (a teszteké is — pytest, httpx benne van), így minden gép ugyanazt kapja:

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.lock   # Linuxon: .venv/bin/pip
.venv/Scripts/pip install --no-deps .            # az alkalmazás + rag-api CLI
```

Konfiguráció: másold a `.env.example`-t `.env`-re és igazítsd szükség szerint
(opcionális — minden beállítás sima env-változóként is működik; felhős LLM-hez
kell az `API_KEY`).

**Adat-előkészítés:** a jogszabály-korpusz verziókezelve van
(`source/markdown/`), és a `rag-api index` friss klónban maga átmásolja onnan —
semmi előkészítés nem kell előtte. (A `rag-api convert` csak akkor kell, ha a
`source/html`-ből újragenerálod a markdownokat.)

**Indítás:**

```
rag-api index    # vektorindex építése — élő embedding végpontot hív (alap: llama-server :8081)
rag-api serve    # API a 127.0.0.1:8000-en — induláskor ellenőrzi a végpontokat és az indexet
```

A modell-végpontok teljes lokális beállítása (llama.cpp motor + modellfájlok
letöltése, két llama-server indítása, hardverigény) 7 lépésben:
[docs/dev-doc.md](docs/dev-doc.md). Modellszerver nélküli gyors próba:
`RAG_PIPELINE=stub` mellett semmilyen végpont nem kell.

## Tesztfuttatás

```
.venv/Scripts/pytest
```

Offline fut, fizetős szolgáltatás és hálózat nélkül (a modell- és
tárolókomponensek helyettesítőkkel).

## Mintakérés

```
curl -s http://127.0.0.1:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "Mennyi a próbaidő, és hogyan bővíthető?"}'
```

További mintakérések (pl. nem korpusz-kérdés → 404 problem+json):
[docs/dev-doc.md](docs/dev-doc.md).
<!-- END AI generated -->

<!-- AI generated -->
# Konténerizáció (Docker)

A publikált Docker Hub-image (`kingtom22/rag-api:0.1.0`) a beépített
vektorindexszel együtt mindent tartalmaz, ami az `/ask` kiszolgálásához
kell — lokális indexelés nélkül:

```
docker pull kingtom22/rag-api:0.1.0

docker run --rm -p 8000:8000 --name rag-api \
  -e EMBEDDING_ENDPOINT=http://host.docker.internal:8081/v1 \
  -e LLM_ENDPOINT=https://api.z.ai/api/coding/paas/v4 \
  -e LLM_MODEL=glm-5.3-flash \
  -e API_KEY=<a kulcsod> \
  kingtom22/rag-api:0.1.0

curl http://localhost:8000/health    # {"status":"ok"}
```

A modellvégpontok a konténeren kívül futnak (llama-server a hoston vagy
felhős szolgáltató); a konténer env-konfigurációval csatlakozik — Docker
Desktop alatt a host elérése `host.docker.internal`. Modell nélküli gyors
próbához `RAG_PIPELINE=stub` env elegendő.

- Biztonság: a runtime Docker Hardened Image (`dhi.io/python:3.14-debian13`)
  — nonroot (uid 65532), shell nélküli; titok nincs a képben, a kulcs csak
  env-ből megy (az `.env` a `.dockerignore`-ben).
- Méret ~0,95 GB (linux/amd64; a venv a fő tétel).
- Repóból build: a `data/chroma` index nincs verziókezelve (élő embedding
  végpont építi), így friss klónból a build az index hiányára tiszta
  hibaüzenettel áll le — használd a publikált image-t, vagy futtasd előbb
  a `rag-api index`-et. A DHI alap image-hez `docker login dhi.io` kell
  (ingyenes Docker-fiók).
- `docker-compose.yml` szándékosan nincs: egyetlen szolgáltatás fut
  konténerben, a modellszerverek külsőek. A teljes Docker-fejezet:
  [docs/dev-doc.md](docs/dev-doc.md).
<!-- END AI generated -->

# Megoldás
TDD-vel fejlesztettem először csináltam pár end to end testet, mert az agentic fejlesztésnél ez nagyon fontos hogy tudja magát ellenőrizni az agent, utána fejlesztem le a rag megoldást

## Local llm erőforrás probléma
Local llama.cpp engine: egy amd 5000-es szériáju laptop cpu-m van, azon fogom futtatni az embedding modelt a nyelvi modelt meg apin keresztül openai completions api-t használok. A lokális llm futtatást csak dokumentálom és hozzáadom a cli-hez, ezen a hardware-en kis modeleket sem érdemes futtatni mert a memória sávszélesség csak 50 GB/s ami itt a szűk keresztmetszet és azzal kb 400 token generálás 1-2 percbe is telne, ami a fejlesztéshez nagyon kényelmetlen.

## Konvertáló eszközök

Én a RAG-megoldásra markdownt használok.

Különböző forrásokból is tudok dolgozni; a HTML formátumot script segítségével konvertálom markdownba(markownify-al), a PDF-re viszont nekem eddig a Docling vált be a legjobban — nem beszélve arról, hogy a Docling sok formátumot támogat.

További lehetőségek, amiket ismerek:

- pymupdf4llm
- markitdown — ezzel nem volt túl jó tapasztalatom
- pandoc
- unstructured — anno nagyon fapados volt, azóta nem tudom, hova fejlődött

## Embedding model

Olyan embedding modelt válsztottam ami jó multilingual benchamrkokon (MTEB), itt szoktam nézni a modeleket:
https://huggingface.co/spaces/mteb/leaderboard

néztem még hogy a jogi szövegeken hogy teljesít.
szóba jött még ~600m paraméterszámú model ami llama.cpp ben támogatott:
 - snowflake-arctic-embed-l-v2.0
 - bge-m3
 - embeddinggemma-2
az ezekról szóló kutatásaim a docs/research mappában találhatóak

 llm-nek jó glm 5.3 flash-t használtam a z.ai előfizetésemből de jobb lett volna a glm 5.3 legal ami egy jogi szövegekre fine-tuneolt model

## Dokumentum hivatkozás
Jelenleg a dokumentumok így vannak hivatkozava, de ezt úgy lehetne fejleszteni hogy itt egy kattintható linket is eltárolunk és akkor a felhasználó meg tudja nézni hogy honnan jött az adott információ, illetve ennek segítségén a UI-on is meg lehetne jeleníteni hogy ezek lettek felhasználva a válaszhoz, vagy a válaszadó modellnek odaadni hogy használjon markdown hivatkozásokat amit majd szintén a chat frontend szépen renderel.
<!-- AI generated -->
**Fejlesztési irányok:**
1. **Kattintható link a metaadatban** — a convert/index lépésnél URL is kerül a
   chunk-metaadatba (pl. netjogtar), az API `sources`-a `url` mezővel bőül.
   Olcsó, determinisztikus, az UI azonnal tud „forrás megnyitása" gombot adni.
2. **UI megjelenítés** — backend-oldalról kész: az API már visszaadja a listát,
   a frontend csak rendereli.
3. **LLM-által beépített hivatkozás** — a kontextusblokkok `[1]`, `[2]` címkét
   kapnak, a modell `[n]`-gel hivatkozik, a frontend lábjegyzetként rendereli.
   Előnye a mondat-szintű pontosság; ára: nem determinisztikus, hallucinált/
   rossz `[n]` szűrésére poszt-processzor kell, plusz token-költség. Megfordítja
   a mostani „nem az LLM-től kérjük a hivatkozást" döntést — csak explicit
   igény esetén éri meg.
<!-- END AI generated -->

## query generálás
További fejlesztési lehetőség lenne hogy ne a kérdést vektorizáljuk hanem adjuk oda egy langgraph agent-nek és adjunk neki egy kereső toolt ahol tud kulcsszavas keresését is csinálni és vektoros keresését is csinálni és az alapján válaszoljon a kérdésre.

## 5. Konkurens felhasználók és skálázhatóság + válaszok

- Kérések elkülönítése: hogyan kerülöd el a megosztott, módosítható állapotból adódó hibákat és a felhasználói adatok keveredését?
Minden kérésnek saját scope-ja van és ezek az adatok nem íródnak sehova (session kezelés, api kulcsos azonosítás stb.) ezért nem is tudnak keveredni. A fast api végponthoz ha beesik a kérés az futtat egy thread poolban lévő workert(uvicorn). Mindeközben több kérés is beeshet amelyek szintén új párhuzamos workereket futtatnak, amelyek mind a közös app.state.pipeline read-only objektumot hívják. Ezek a workerek futtatják párhuzamosan a rag gráfot és végül a retrieval pedig az Chroma fájl alapú adatbázison fog lefutni(nem in memory) de az is tud futni párhuzamosan mert csak olvasunk. Nincs megvalósítva új dokumentum beillesztése api endpoint, de ha lenne akkor a chroma interakciót atomikus módon kellene kezelni vagy pgvectorra, qdrantra, milvusra stb.-re cserélni. 

- Párhuzamos végrehajtás: hol lehet blokkoló művelet, és mikor használnál aszinkron hívást, worker folyamatot vagy háttérfeladatot?
Minden request indít egy új workert és ott fut a rag pipeline párhuzamosan.

- Erőforráskorlátok: hogyan kezelnéd a modellhívások egyidejűségét, az API-limiteket, az időtúllépést, az átmeneti hibákat és a túlterhelést?
Magára a requestre vonatkozó korlátokat inkább egy proxy-ba tennném, mint request méret, maximális request time stb, de itt az appba is érdemes lenne berakni egy maximális nyitott request limitet, tapasztalati alapon. Szintén kell maximális karakter limit a kérdésnek. Nem token limit mert ahhoz token számláló kell és minden modelnek más a token szótára. Lehetne bevezetni kubernetes-el skálázást és indítani több párhuzamos instance-t, ha nő a forgalom. Viszont így a fájl alapú chroma nem lenne használható  Más vektoradatbázisnál ez máshogy nézne ki.Karakter limit van megadva(min és max) a kérdésre, illetve egy worker max 20 kérést szolgál ki egyszerre, ezt jobb lett volna metrikák alapján beállítani. Időtúllépések:
 - llm modelhez: implementálva, ha nem kapunk válszt 60 másodpercen belül akkor az openai kliens csinál néhány retry-t, ha az se jó akkor nevesített hibaként van kezelve: ModelTimeoutError
 - embedding modelhez: szintén implementálva
 Egyéb korlát még az llm álltal generált kimenet mérete, ez is korlátozva van az OUTPUT_TOKEN_LIMIT-el

- Több alkalmazáspéldány: mi maradhat állapotmentes, és milyen adatokat vagy indexeket kellene megosztott, tartós tárolóba helyezni?
- Állapotmentes: kérés adatai(kérés, válasz, source-ok), pipeline(itt van megvalósítva a rag gráf), konfiguráció( env-ből jön)
- Megosztott, tartós tárolóba: források, elkészült vektoradatbázis, secret-ek

- Szűk keresztmetszetek: mit tartasz a fő korlátnak, milyen metrikákat figyelnél, és milyen sorrendben fejlesztenél tovább?
Most a chroma fájlos implementálása miatt nem lehetne ezt jól skálázni. Először chroma szerver móddal lehetne ezt egy eloszott rendszerré alakítani és minden podban futna a mostani megoldás és ezek csatlakoznának egy chroma szerver podhoz. Itt már lehetne dinamikusan több podot indítani, ha nő a kérések száma. Fontos az is hogy hogyan nő források mérete, jó lenne ha működne az összes hatályos magyar jogszabállyal, ez növeli a vektoradatbázis kigenerálásának idejét, itt be kellene vezetni az upsert logikát az idősopórlás miatt. A következő az hogy pgvectorra vagy qdrant-ra váltani, pgvectorral lehetne gyorsítani az adatbázis elérésen qdrant-al meg a vektoros keresésen.

# Fejlesztési irányok

Chroma külön podban fusson és ne fájla lapon hanem szerver módban legyen kezelve. Skálázni az adatokat: összes hatályos jogszabály és a több rag api podot indítani a terhelésnek megfelelően.
