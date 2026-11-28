# Tasks

## 1. Függőségek és konfiguráció

- [x] 1.1 `chromadb`, `langchain-chroma`, `langchain-text-splitters` felvétele a `pyproject.toml`-ba és a `requirements.lock`-ba — ellenőrzés: `pip install -e .[dev]` után mindhárom importolható a venv-ben
- [x] 1.2 `Settings` bővítése (`chroma_dir=data/chroma`, `collection_name=jogszabalyok`, `retrieval_top_k=4`, `retrieval_max_distance=0.8`) és a `.env.example` frissítése — ellenőrzés: `tests/test_config.py` új esetekkel zöld
- [x] 1.3 Embedding-végpont / modell-identitás mezők összehangolása az `add-model-download-and-serve` javaslataival (duplikáció nélkül) — ellenőrzés: a Settings-mezők listája a README konfigurációs táblájában egyezik a kóddal

## 2. Embedding-integráció (cserélhető szeam) — D4 módosítás: `langchain-openai` `OpenAIEmbeddings`

- [x] 2.1 `langchain-openai` felvétele a `pyproject.toml`-ba és a `requirements.lock`-ba — ellenőrzés: `pip install -e .[dev]` után importolható a venv-ben
- [x] 2.2 A kézműves httpx kliens (`OpenAICompatEmbeddings`) leváltása `OpenAIEmbeddings` factory-ra: `base_url` (a `/v1` a base része), `model`, `api_key`, `timeout`, `check_embedding_ctx_length=False`; az `embedding_identity()` változatlan marad — ellenőrzés: unit teszt MockTransport-tal a `http_client` paraméteren át: sikeres út, hálózati hiba, timeout
- [x] 2.3 Hibakezelés igazítása a hívóhelyeken (indexing, retriever): az openai kivételcsalád leképezése, az `APITimeoutError` az `APIConnectionError` előtt elkapva — ellenőrzés: hálózati hibán az `index` CLI érthető üzenettel, nulla nélküli kilépéssel zár
- [x] 2.4 Offline tesztek átállása determinisztikus fake embeddingre, a módváltás-teszt újraellenőrzése az új factory-ra — ellenőrzés: a teljes store-tesztcsomag hálózat nélkül zöld
- [x] 2.5 `.env`/`.env.example`: `EMBEDDING_ENDPOINT` a `/v1`-es alakra (`http://127.0.0.1:8081/v1`), megjegyzés a base URL szemantikáról — ellenőrzés: az indított llama-serveren a spike bizonyítja az útvonalat

## 3. Chunkezelés

- [x] 3.1 Chunkezelő modul: `MarkdownHeaderTextSplitter` (4 szint) + `RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=180)`, kvázi-üres section-ök átlépése, `document` + címsor-út (`section`) metaadat — ellenőrzés: unit teszt kis markdown fixture-ön a metaadatra, az üres-section szűrésre és a determinizmusra (két futás azonos kimenete)
- [x] 3.2 Korpusz-smoke kézi futtatással: chunk-darabszám és max méret ellenőrzése a valódi markdown-on a README parancsaival — ellenőrzés: a kimenet tartalmazza a chunk-darabszámot és a max méret ≤ 1200 karakter

## 4. Tároló és `rag-api index`

- [x] 4.1 Chroma tároló-modul: collection létrehozás/törlés explicit cosine-nal, collection metadata (modell-identitás + dim), telemetria kikapcsolva, saját `Embeddings` mindig átadva — ellenőrzés: unit teszt tmp könyvtárban fake embeddinggel: metadata visszaolvasható, azonos szöveg keresése ~0 távolságot ad
- [x] 4.2 `rag-api index` CLI parancs: teljes rebuild (törlés + újrakreálás), záró összefoglaló (modell-identitás, dim, chunk-darabszám), hiányzó/üres korpusz nevesített hibája és nulla nélküli exit — ellenőrzés: CLI-teszt fake endpointtal, tmp könyvtárakra: sikeres futás, ismételt futtatás determinisztikus, korpusz-hiba exit kódja
- [x] 4.3 README: az indexelési lépés beillesztése a telepítési/adat-előkészítési folyamatba — ellenőrzés: a dokumentált parancsok szó szerint futtathatók

## 5. Visszakeresés és induláskori guard

- [x] 5.1 Retriever komponens: top-k jelöltek, egyenkénti `retrieval_max_distance` szűrés, `NoRelevantDocuments` tartományhiba, DEBUG szintű távolságnapló — ellenőrzés: unit tesztek a spec három forgatókönyvére (küszöböt teljesítő rendezett találatok; egyetlen átmegyő sincs → hiba; kevesebb jelölt mint top-k → hibátlan)
- [x] 5.2 Induláskori index-konzisztencia-guard: hiányzó index vagy eltérő modell-identitás/dim esetén az alkalmazás nem indul, mindkét értéket és a megoldást nevesítő üzenettel — ellenőrzés: app-factory szintű tesztek a három esetére (eltérő modell, hiányzó index, konzisztens index indul)

## 6. Integráció, kalibráció, dokumentáció

- [x] 6.1 Teljes offline út tesztje: markdown → `rag-api index` (fake embedding) → retriever kérdésre válaszol találatokkal vagy `NoRelevantDocuments`-szal, hálózat és valódi modell nélkül — ellenőrzés: egy pytest lefedi az egész láncot a tesztcsomagban
- [x] 6.2 Küszöb-kalibráció: néhány válaszolható és korpuszon-kívüli kérdés távolságmérése a DEBUG naplóból, `retrieval_max_distance` default véglegesítése — ellenőrzés: a dokumentált 404-es mintakérés (`no_relevant_documents`) valóban elég
- [x] 6.3 README bővítés: ismert korlátok (chromadb dep-súly, táblázatos mellékletek, egy író — index offline lépés) és a skálázási fejezet bővítése a Chroma szerver-mód váltásával (több API-példány útja) — ellenőrzés: a README fejezetek a megvalósított állapotot írják

## Workflow follow-up

- Archive a change-ből (`openspec archive add-vector-store`) a projekt review-elvárásainak teljesülése után.
- Az archivált eredmény ellenőrzése (`openspec list --specs` — az új `vector-store` capability megjelenik).
