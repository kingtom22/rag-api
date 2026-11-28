# vector-store Specification

## Purpose

A markdown-korpusz kereshető vektorindexének teljes életciklusa: a dokumentumok
szerkezetét őrző chunkekre bontás, teljes-újraépítéses indexelés konfigurált
embedding-végpontról, a tároló cosines konfigurálása modell-identitás metaadattal,
induláskori index-konzisztencia-ellenőrzés és a küszöbbel szűrt visszakeresés
komponens-viselkedése — HTTP-rétegtől függetlenül, az ask-api 404-es útját
kiváltó tartományhibával.

## Requirements

### Requirement: Teljes-újraépítéses indexelés

Az indexelési parancs KELL (SHALL) a konfigurált markdown-korpuszból a vektorindexet
a nulláról építse fel: a meglévő index tartalmát eldobja, és az újat a futás végéig
teljes állapotban elérhetővé tegye, oly módon, hogy megszakadt futás ne hagyjon
használhatatlannak tűnő, részleges indexet. A futás a végén KELL (SHALL) kiírja a
rögzített modell-identitást, a dimenziószámot és az indexelt chunk-darabszámot.

#### Scenario: Sikeres indexelés

- **WHEN** a felhasználó futtatja az indexelési parancsot a konvertált 7 törvény
  markdown-korpuszán, működő embedding-végponttal
- **THEN** az index a konfigurált tároló-könyvtárban épül fel, és a futás végén
  kiírja a modell-identitást, a dimenziószámot és a chunk-darabszámot

#### Scenario: Ismételt futtatás

- **WHEN** az indexelési parancsot változatlan korpuszon újrakezdik
- **THEN** a korábbi index teljes tartalma eldobásra kerül, az új index
  determinisztikusan azonos tartalommal épül fel, és a futás hiba nélkül zárul

#### Scenario: Nem használható forrás

- **WHEN** a konfigurált markdown-könyvtár nem létezik vagy nem tartalmaz
  feldolgozható dokumentumot
- **THEN** a parancs a könyvtárat nevesítő, értelmes hibával, nulla nélküli
  kilépési kóddal áll meg, és nem marad használhatatlannak tűnő részleges index

### Requirement: Chunkek a dokumentumszerkezet mentén

A chunkezelés KELL (SHALL) a dokumentumok szerkezeti egységei mentén bontsa a szöveget,
és minden chunkhez KELL (SHALL) rögzítse a dokumentum azonosítóját és a szerkezeti
egységet azonosító szakasz-metaadatot — legalább olyan finomságú azonosítást, amellyel
az API válaszának forráslista-elemei (dokumentum, szakasz) kitölthetők. Az azonos
korpuszból futtatott chunkezelés KELL (SHALL) determinisztikus legyen.

#### Scenario: Szakasz-metaadat a chunken

- **WHEN** egy törvény §-bekezdését tartalmazó chunk az indexbe kerül
- **THEN** a chunk a forrásdokumentum azonosítóját és a §-bekezdést azonosító
  szakasz-metaadatot hordozza

#### Scenario: Determinisztikus chunkezelés

- **WHEN** azonos korpuszból a chunkezelést kétszer futtatják
- **THEN** a két futás chunk-határai és chunk-metaadatai megegyeznek

### Requirement: Cserélhető embedding-integráció

Az indexelés és a visszakeresés KELL (SHALL) konfigurációból vezérelt, a LangChain
`Embeddings` szerződést teljesítő embedding-integrációt használjon: a felhős és a
lokális (OpenAI-kompatibilis végpont) mód kizárólag konfigurációval váltható,
alkalmazáslogika módosítása nélkül. Az automatizált tesztek KELL (SHALL) valódi
végpont és hálózat nélkül, determinisztikus fake embedding-implementációval fussanak.

#### Scenario: Módváltás kizárólag konfigurációval

- **WHEN** az embedding-végpont konfigurációja a lokális modellről felhős
  szolgáltatásra vált
- **THEN** az indexelés és a visszakeresés az új végpontot használja, kódmódosítás
  nélkül

#### Scenario: Offline tesztfuttatás

- **WHEN** a fejlesző futtatja a tesztcsomagot internetkapcsolat és modell nélkül
- **THEN** az indexelési és visszakeresési tesztek a determinisztikus fake
  embedding-implementációval hibátlanul lefutnak

### Requirement: Tároló-konfiguráció: cosine és modell-identitás

A vektorindex KELL (SHALL) cosine hasonlóságot használjon, és a tároló szintű
metaadatokban KELL (SHALL) rögzítse az indexeléshez használt embedding-modell
azonosítóját és a vektorok dimenziószámát. Az embedding-integráció
konfigurálásakor a tároló saját alapértelmezett embedding-modellje NEM aktiválódhat
(MUST NOT), és a tároló névtelenített telemetriája KELL (SHALL) kikapcsolt legyen.

#### Scenario: Modell-identitás lekérdezhető

- **WHEN** az indexelés befejeződik
- **THEN** a tároló metaadataiból kiolvasható az embedding-modell azonosítója
  és a dimenziószám

#### Scenario: Cosine mérték megfigyelhető

- **WHEN** a visszakeresés egy korábbi, változatlan chunk szövegével azonos
  kérdést keres
- **THEN** a kapott távolság közel nulla, bizonyítva a cosine mértéket

### Requirement: Induláskori index-konzisztencia-guard

Az alkalmazás indulásakor a rendszer KELL (SHALL) ellenőrizze az index
konzisztenciáját a konfigurációval szemben: hiányzó index vagy eltérő
modell-identitás, illetve dimenziószám esetén KELL (SHALL) megtagadja az
indulást, a konfigurált és rögzített értékeket megnevező, a megoldást
(„futtasd az indexelési parancsot") tartalmazó üzenettel, nulla nélküli
kilépési kóddal — a kéréskori hibaválaszok helyett.

#### Scenario: Eltérő modell-identitás

- **WHEN** az alkalmazás olyan konfigurációval indul, amelynek embedding-modell
  azonosítója eltér az indexben rögzítettől
- **THEN** az alkalmazás nem indul el, az üzenet megnevezi mindkét modell-identitást
  és az újraindexelést mint megoldást

#### Scenario: Hiányzó index

- **WHEN** az alkalmazás olyan tároló-könyvtárral indul, amelyben nincs index
- **THEN** az alkalmazás nem indul el, az üzenet az indexelési parancsot jelöli meg
  megoldásként

#### Scenario: Konzisztens index

- **WHEN** az alkalmazás a konfigurációval egyező modell-identitású és
  dimenziószámú indexszel indul
- **THEN** az alkalmazás elindul, és a kérések az indexet használják

### Requirement: Küszöbbel szűrt visszakeresés

A visszakereső komponens KELL (SHALL) a kérdés embeddingje alapján legfeljebb a
konfigurált top-k jelöltet adjon vissza távolság szerint rendezve, és a jelölteket
egyenként KELL (SHALL) szűrje a konfigurált maximális távolsággal: csak a küszöböt
teljesítő jelölt jut tovább. Ha egyetlen jelölt sem teljesíti a küszöböt, a
komponens KELL (SHALL) a visszakeresés tartományhibáját (`NoRelevantDocuments`)
dobja — nem pedig üres eredményt ad sikerként.

#### Scenario: Küszöböt teljesítő találatok

- **WHEN** a keresés top-k jelöltje közül több a konfigurált maximális távolságon
  belül van
- **THEN** a komponens csak a küszöböt teljesítőket adja vissza, távolság szerint
  rendezve

#### Scenario: Egyetlen releváns találat sincs

- **WHEN** minden jelölt távolsága meghaladja a konfigurált maximális távolságot
- **THEN** a komponens `NoRelevantDocuments` tartományhibát dob

#### Scenario: Kevesebb jelölt, mint top-k

- **WHEN** az index kevesebb chunkot tartalmaz, mint a konfigurált top-k, és
  mindegyik a küszöbön belül van
- **THEN** a komponens az összes jelöltet visszaadja hiba nélkül
