# serve Specification

## Purpose

A `rag-api serve` egyetlen paranccsal indítja az API-t, induláskor ellenőrizve,
hogy a konfigurált modell-végpontok elérhetők-e; így a rossz konfiguráció nem
az első kérdésnél, hanem indításkor, azonnal derül ki.

## Requirements

### Requirement: Induláskori végpont-ellenőrzés

A `rag-api serve` parancs KELL (SHALL) induláskor, az API indítása előtt
ellenőrizze a `Settings`-ből származó modell-végpontok elérhetőségét HTTP
hívással: valódi módban az embedding és az LLM végpontot egyaránt, függetlenül
a `use_local_llm`-től; stub módban egyetlen végpontot sem. Bármelyik ellenőrzött
végpont nem válaszol, a parancs KELL (SHALL) ne indítsa el az API-t, hanem a
végpontot megnevező, érthető hibával, nem nulla kilépéssel lépjen ki.

#### Scenario: Nem elérhető embedding végpont

- **WHEN** a serve valódi módban indul, és az embedding végpont nem válaszol
- **THEN** az API nem indul el; a parancs a végpont címét megnevező, érthető
  hibával, nem nulla kilépéssel zár

#### Scenario: Nem elérhető LLM végpont lokális LLM-mel

- **WHEN** a serve valódi módban indul `use_local_llm=true` mellett, és az LLM
  végpont nem válaszol
- **THEN** az API nem indul el; a parancs a végpont címét megnevező, érthető
  hibával, nem nulla kilépéssel zár

#### Scenario: Nem elérhető LLM végpont felhős LLM-mel

- **WHEN** a serve valódi módban indul `use_local_llm=false` mellett, és az LLM
  végpont nem válaszol
- **THEN** az API nem indul el — a felhős LLM is mindig használatban van, így a
  végpont ellenőrzés nélkül nem maradhat

#### Scenario: LLM végpont nincs ellenőrizve lokális LLM nélkül

- **WHEN** a serve helyettesítő (stub) módban indul `use_local_llm=false` mellett,
  és az LLM végpont nem válaszol
- **THEN** az LLM végpont ellenőrzés nélkül marad, és az API elindul

#### Scenario: Stub módban végpontok nélkül is elindul

- **WHEN** a serve helyettesítő (stub) módban indul, és egyik modell-végpont sem
  válaszol
- **THEN** a végpontok ellenőrzés nélkül maradnak, és az API elindul

### Requirement: Default értékek és az API kulcs kivétele

A végpont-beállítások KELL (SHALL) mind rendelkezzenek működő default értékkel, így
konfiguráció nélkül is ellenőrizhető és elindítható a lokális mód; az API kulcs
KELL (SHALL) ne rendelkezzen default értékkel. Ha `use_local_llm=false` és az API kulcs
nincs beállítva, a serve KELL (SHALL) figyelmeztetéssel induljon el (a modellhívások
kulcs hiányában hibásak lesznek), ne pedig elutasítsa az indítást.

#### Scenario: Kulcs nélküli indulás

- **WHEN** a serve indul `use_local_llm=false` mellett, és az API kulcs nincs
  beállítva
- **THEN** a parancs figyelmeztető üzenettel elindítja az API-t

#### Scenario: Kulcs nem kell lokális LLM-mel

- **WHEN** a serve indul `use_local_llm=true` mellett, és az API kulcs nincs
  beállítva
- **THEN** a parancs figyelmeztetés nélkül indítja el az API-t

### Requirement: Sikeres ellenőrzés után az API szolgál

Ha az ellenőrzés sikeres, a parancs KELL (SHALL) elindítsa az API-t a `Settings`
általi cím-porton, a meglévő, ask-api capability szerinti viselkedéssel.

#### Scenario: Sikeres indulás

- **WHEN** minden ellenőrzött végpont válaszol
- **THEN** az API elindul, és a kérdés-válasz végpont kéréseket fogad

### Requirement: Modell-név validáció induláskor

Valódi válaszgenerálási módban a serve KELL (SHALL) induláskor ellenőrizze az
LLM modell-név konfigurációját: ha nincs beállítva, ne indítsa el az API-t,
hanem a beállítást és a megoldást megnevező, érthető hibával, nem nulla
kilépéssel lépjen ki; kivétel `use_local_llm=true`, amikor az üres modell-név
KELL (SHALL) a pinált lokális LLM modell azonosítójából defaultoljon — explicit
modell-név nélkül is indul. Helyettesítő (stub) módban a modell-név hiánya nem
akadály.

#### Scenario: Üres modell-név valódi módban

- **WHEN** a serve valódi módban indul `use_local_llm=false` mellett, és az LLM
  modell-név konfiguráció nincs beállítva
- **THEN** az API nem indul el; a hibaüzenet megnevezi a beállítást és a megoldást

#### Scenario: Üres modell-név lokális LLM-mel

- **WHEN** a serve valódi módban indul `use_local_llm=true` mellett, és az LLM
  modell-név konfiguráció nincs beállítva
- **THEN** az API elindul, és a válaszgenerálás a pinált lokális LLM modell
  azonosítóját használja

#### Scenario: Explicit modell-név felülírja a lokális defaultot

- **WHEN** a serve valódi módban indul `use_local_llm=true` mellett, és az LLM
  modell-név konfiguráció be van állítva
- **THEN** az API a beállított modell-nevet használja, nem a lokális defaultot

#### Scenario: Üres modell-név stub módban

- **WHEN** a serve helyettesítő módban indul, és az LLM modell-név konfiguráció
  nincs beállítva
- **THEN** az API elindul, mert a helyettesítő komponens nem használ modellt
