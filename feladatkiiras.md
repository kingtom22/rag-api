# Feladatleírás: Medior/Senior Backend Developer

**Projekt: RAG-komponenst használó backendalkalmazás fejlesztése**

A feladat egy működőképes, jól strukturált és reprodukálható backendalkalmazás fejlesztése Pythonban, amely egy egyszerű RAG (Retrieval-Augmented Generation) AI-komponenst is tartalmaz. A cél elsősorban a szoftverfejlesztői szemlélet, az alkalmazástervezés és a megbízható integráció bemutatása, nem pedig egy összetett AI-rendszer vagy kutatási prototípus elkészítése.

Nem várunk AI Engineer szintű specializációt, modellfinomhangolást vagy részletes RAG-minőségértékelést. Inkább egy kisebb, végig működő és átgondolt megoldást készíts, mint egy sok funkciót tartalmazó, nehezen futtatható rendszert.

## 1. Problémaválasztás és adatforrás

Válassz egy egyszerű, valós felhasználói problémát, amelyhez dokumentumalapú kérdés-válasz funkció hasznos lehet. Például: belső tudásbázis, termékdokumentáció, szabályzatok vagy ügyféltámogatási segédlet.

- Röviden mutasd be a célfelhasználót, az igényt és azt, hogyan segít az alkalmazás.
- Használj kis méretű, szabadon választott szöveges dokumentumkészletet.
- Mellékelj megosztható mintaadatokat vagy reprodukálható adat-előkészítést, hogy a megoldás saját dokumentumok nélkül is kipróbálható legyen. Bizalmas adatot ne használj.

## 2. Elvárt alkalmazásműködés

Készíts HTTP API-val elérhető backendalkalmazást. A webes keretrendszer szabadon választható, például FastAPI. Frontendet nem szükséges készíteni, és annak megvalósítása nem jelent értékelési előnyt.

- Legyen kérdés-válasz végpont, amely fogad egy felhasználói kérdést, releváns dokumentumrészleteket keres, majd ezek felhasználásával választ generál.
- A válasz mellett legyen azonosítható, mely dokumentumokat vagy részleteket használta fel a rendszer. Nem szükséges külön hivatkozásellenőrző mechanizmus.
- A dokumentumok betöltése és indexelése külön paranccsal vagy induláskori folyamattal is megoldható; feltöltési API nem kötelező.
- Legyen alapvető bemenetellenőrzés, következetes hibaválasz és naplózás. Kezeld értelmezhetően az üres vagy hibás kérést, a hiányzó releváns találatot, illetve a modellhívás hibáját vagy időtúllépését.
- Legyen egyszerű állapotellenőrző végpont és néhány dokumentált mintakérés, például curl használatával vagy az API automatikus dokumentációjában.

Beszélgetési előzmények, felhasználókezelés és autentikáció implementálása nem kötelező. Jelezd egyértelműen, milyen képességeket és korlátokat vállal a prototípus.

## 3. Egyszerű RAG-folyamat és projektarchitektúra

A RAG-komponens legalább a dokumentumok előkészítését, a releváns részletek visszakeresését és a kontextus alapján történő válaszgenerálást valósítsa meg. A technikai részletek – például darabolás, embedding és tároló – szabadon választhatók; röviden indokold a döntéseidet.

A kérdésfeldolgozást egyszerű LangGraph-gráffal valósítsd meg. Elegendő például egy visszakeresés → válaszgenerálás folyamat, szükség esetén egy hibakezelési vagy válasz-előkészítési lépéssel.

- Különítsd el az API-réteget, az alkalmazáslogikát, a RAG-folyamatot, a modell- és tárolóintegrációkat, valamint a konfigurációt.
- A külső szolgáltatások legyenek cserélhetők és tesztelhetők. A szolgáltatóspecifikus részletek ne szóródjanak szét a projektben.
- Mutasd be a fő komponenseket, az adatáramlást és a fontosabb tervezési kompromisszumokat. Egy egyszerű ábra vagy szöveges leírás elegendő.

## 4. Modellhasználat és ingyenes lokális alternatíva

- Az elsődleges megoldás használhat fizetős vagy felhős LLM-szolgáltatást. A modellválasztást röviden indokold.
- Mellékelj ténylegesen használható, ingyenes, lokális futtatási lehetőséget is, például Ollama és egy szabadon elérhető modell használatával. Ebben az üzemmódban a teljes RAG-folyamat működjön fizetős API-kulcs nélkül, beleértve az embeddinget is, ha használsz ilyet.
- A két futtatási mód közötti váltás konfigurációval történjen, az alkalmazáslogika módosítása nélkül.
- Dokumentáld a lokális modell beszerzését, indítását, a konfigurációt, a várható memória- és hardverigényt, valamint a korlátokat. A kezdeti csomag- és modellletöltéshez internet szükséges lehet.
- A lokális mód lehet lassabb vagy gyengébb válaszminőségű. Mock vagy dummy modell használható tesztekhez, de nem helyettesíti a működő lokális alternatívát.

## 5. Konkurens felhasználók és skálázhatóság

Nem szükséges nagy terhelésre kész infrastruktúrát építeni vagy kötelező terheléses tesztet futtatni. A dokumentációban viszont konkrétan, a saját megoldásodra vonatkoztatva mutasd be, hogyan készítenéd fel az alkalmazást több párhuzamos felhasználó kiszolgálására.

- Kérések elkülönítése: hogyan kerülöd el a megosztott, módosítható állapotból adódó hibákat és a felhasználói adatok keveredését?
- Párhuzamos végrehajtás: hol lehet blokkoló művelet, és mikor használnál aszinkron hívást, worker folyamatot vagy háttérfeladatot?
- Erőforráskorlátok: hogyan kezelnéd a modellhívások egyidejűségét, az API-limiteket, az időtúllépést, az átmeneti hibákat és a túlterhelést?
- Több alkalmazáspéldány: mi maradhat állapotmentes, és milyen adatokat vagy indexeket kellene megosztott, tartós tárolóba helyezni?
- Szűk keresztmetszetek: mit tartasz a fő korlátnak, milyen metrikákat figyelnél, és milyen sorrendben fejlesztenél tovább?

Különítsd el, mit valósítottál meg, és mi lenne egy következő fejlesztési lépés. A konkrét, reális gondolatmenet fontosabb, mint a technológianevek felsorolása. Egy rövid párhuzamosítási vagy terhelési próba opcionális; nem helyettesíti az architektúra indoklását.

## 6. Tesztelés és reprodukálhatóság

- Készíts néhány automatizált tesztet a fontos működési utakra: sikeres kérdésfeldolgozás, hibás bemenet, üres találati lista és modellhívási hiba vagy timeout.
- Az alaptesztek fizetős szolgáltatás nélkül is fussanak, például mockolt modell- és visszakereső komponensekkel. A valódi szolgáltatást használó integrációs próbák legyenek külön indíthatók.
- Dockerfile kötelező. Ha több szolgáltatás szükséges, adj docker-compose.yml-t vagy ugyanilyen egyértelmű indítási leírást.
- Adj rögzített függőségeket vagy lockfájlt és titkok nélküli konfigurációs mintát. A lokális modell külön folyamatban vagy konténerben is futhat, de az alkalmazásból való elérését dokumentáld.

Nem szükséges 10–20 kérdéses RAG-értékelő készlet, relevancia- vagy válaszminőségi mérőszám, illetve modellek összehasonlítása. A cél az alkalmazás helyes működésének és tesztelhetőségének bemutatása.

## 7. Leadandók

- A teljes projekt forráskódja egy nyilvános Git repoban, a tesztekkel és a szükséges konfigurációs mintákkal.
- Dockerfile, és szükség esetén docker-compose.yml.
- Mintaadatok vagy reprodukálható adat-előkészítés, valamint néhány kipróbálható API-kérés.

A README.md tartalmazza:

- A választott probléma és a megvalósított funkciók rövid bemutatását.
- A projekt felépítését, a rendszerarchitektúrát és a fő tervezési döntéseket.
- A telepítés, adat-előkészítés, indítás és tesztfuttatás pontos lépéseit.
- Az elsődleges modellkonfiguráció és az ingyenes lokális alternatíva teljes futtatási leírását.
- A konkurens felhasználók kiszolgálására és a skálázásra vonatkozó megfontolásokat.
- Az ismert korlátokat, egyszerűsítéseket és a következő fejlesztési lépéseket.
