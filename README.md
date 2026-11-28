# rag-api

Ezt a fájlt kézzel írom. Egyrészt kicsit tiszteletlenségnek érzem, másrészt azt akarom demonstrálni hogy amit leírok azt tényleg értem és nem csak kigenráltattam egy agentel.

A részletes telepítési és architektúra-leírás a
[docs/dev-doc.md](docs/dev-doc.md) fájlban olvasható.

A repóban HUMANS.md konvenció él: az egyes mappákban lévő `HUMANS.md`
fájlok a szerző kézzel írt személyes jegyzetei — az agent ezeket nem
írja felül, csak explicit hivatkozásra veszi figyelembe. Részletek:
[AGENTS.md](AGENTS.md).

---

TDD-vel fejlesztettem először csináltam pár end to end testet, mert az agentic fejlesztésnél ez nagyon fontos hogy tudja magát ellenőrizni az agent, utána fejlesztem le a rag megoldást

local llama.cpp engine: egy amd 5000-es szériáju laptop cpu-m van, azon fogom futtatni az embedding modelt a nyelvi modelt meg apin keresztül openai completions api-t használok. A lokális llm futtatást csak dokumentálom és hozzáadom a cli-hez, ezen a hardware-en kis modeleket sem érdemes futtatni mert a memória sávszélesség csak 50 GB/s ami itt a szűk keresztmetszet és azzal kb 400 token generálás 1 két percbe is telne, ami a fejlesztéshez nagyon kényelmetlen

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
az ezekról szóló kutatásaim a docs/reseach mappában találhatóak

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

## 5. Konkurens felhasználók és skálázhatóság + válaszok

- Kérések elkülönítése: hogyan kerülöd el a megosztott, módosítható állapotból adódó hibákat és a felhasználói adatok keveredését?
Minden kérésnek saját scope-ja van és ezek az adatok nem íródnak sehova (session kezelés, api kulcsos azonosítás stb.) ezért nem is tudnak keveredni. A fast api végponthoz ha beesik a kérés az futtat egy thread poolban lévő workert(uvicorn). Mindeközben több kérés is beeshet amelyek szintén új párhuzamos workereket futtatnak, amelyek mind a közös app.state.pipeline read-only objektumot hívják. Ezek a workerek futtatják párhuzamosan a rag gráfot és végül a retrieval pedig az Chroma fájl alapú adatbázison fog lefutni(nem in memory) de az is tud futni párhuzamosan mert csak olvasunk. Nincs megvalósítva új dokumentum beillesztése api endpoint, de ha lenne akkor a chroma interakciót atomikus módon kellene kezelni vagy pgvectorra, qdrantra, milvusra stb.-re cserélni. 

- Párhuzamos végrehajtás: hol lehet blokkoló művelet, és mikor használnál aszinkron hívást, worker folyamatot vagy háttérfeladatot?
Minden request indít egy új workert és ott fut a rag pipeline párhuzamosan.

- Erőforráskorlátok: hogyan kezelnéd a modellhívások egyidejűségét, az API-limiteket, az időtúllépést, az átmeneti hibákat és a túlterhelést?
Magára a requestre vonatkozó korlátokat inkább egy proxy-ba tennném, mint request méret, maximális request time stb, de itt az appba is érdemes lenne berakni egy maximális nyitott request limitet, tapasztalati alapon. Szintén kell maximális karakter limit a kérdésnek. Nem token limit mert ahhoz token számláló kell és minden modelnek más a token szótára. Lehetne bevezetni kubernetes-el skálázást és indítani több párhuzamos instance-t, ha nő a forgalom. Viszont így a fájl alapú chroma nem lenne használható  Más vektoradatbázisnál ez máshogy nézne ki. Időtúllépések:
 - llm modelhez: implementálva, ha nem kapunk válszt 60 másodpercen belül akkor az openai kliens csinál néhány retry-t, ha az se jó akkor nevesített hibaként van kezelve: ModelTimeoutError
 - embedding modelhez: szintén implementálva
 Egyéb korlát még az llm álltal generált kimenet mérete, ez is korlátozva van az OUTPUT_TOKEN_LIMIT-el

- Több alkalmazáspéldány: mi maradhat állapotmentes, és milyen adatokat vagy indexeket kellene megosztott, tartós tárolóba helyezni?
- Állapotmentes: kérés adatai(kérés, válasz, source-ok), pipeline(itt van megvalósítva a rag gráf), konfiguráció( env-ből jön)
- Megosztott, tartós tárolóba: források, elkészült vektoradatbázis, secret-ek

- Szűk keresztmetszetek: mit tartasz a fő korlátnak, milyen metrikákat figyelnél, és milyen sorrendben fejlesztenél tovább?
Most a chroma fájlos implementálása miatt nem lehetne ezt jól skálázni. Először chroma szerver móddal lehetne ezt egy eloszott rendszerré alakítani és minden podban futna a mostani megoldás és ezek csatlakoznának egy chroma szerver podhoz. Itt már lehetne dinamikusan több podot indítani, ha nő a kérések száma. Fontos az is hogy hogyan nő források mérete, jó lenne ha működne az összes hatályos magyar jogszabállyal, ez növeli a vektoradatbázis kigenerálásának idejét, itt be kellene vezetni az upsert logikát az idősopórlás miatt. A következő az hogy pgvectorra vagy qdrant-ra váltani, pgvectorral lehetne gyorsítani az adatbázis elérésen qdrant-al meg a vektoros keresésen.

jegyzet:
Proxyba tett request-korlátok (méret, max idő) — életszerű, ipari gyakorlat (ingress/LB szint).
Karakter-limit a kérdésre — jó szemű: a kódban ma csak min_length=1 van (routes.py:16), a max tényleg hiányzik, és egy Field(min_length=1, max_length=2000) szintű bővítés volna. A „nem token, mert modellenként más szótár“ indoklás védhető.
App-beli nyitott-request limit — jó ötlet, és van neki konkrét helye: az uvicorn.run(...) egy sorral bővíthető (limit_concurrency=N, cli.py:143).
