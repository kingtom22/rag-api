# Spec Delta: serve

## Purpose

A `rag-api serve` egyetlen paranccsal indítja az API-t, induláskor ellenőrizve,
hogy a konfigurált modell-végpontok elérhetők-e; így a rossz konfiguráció nem
az első kérdésnél, hanem indításkor, azonnal derül ki.

## ADDED Requirements

### Requirement: Induláskori végpont-ellenőrzés

A `rag-api serve` parancs KELL (SHALL) induláskor, az API indítása előtt ellenőrizze a
`Settings`-ből (környezeti változók, `.env`) származó modell-végpontok
elérhetőségét HTTP hívással: az embedding végpontot mindig, az LLM végpontot
csak `use_local_llm=true` esetén. Bármelyik ellenőrzött végpont nem válaszol,
a parancs KELL (SHALL) ne indítsa el az API-t, hanem a végpontot megnevező, érthető
hibával, nem nulla kilépéssel lépjen ki.

#### Scenario: Nem elérhető embedding végpont

- **WHEN** a serve indul, és az embedding végpont nem válaszol
- **THEN** az API nem indul el; a parancs a végpont címét megnevező, érthető
  hibával, nem nulla kilépéssel zár

#### Scenario: Nem elérhető LLM végpont lokális LLM-mel

- **WHEN** a serve indul `use_local_llm=true` mellett, és az LLM végpont nem
  válaszol
- **THEN** az API nem indul el; a parancs a végpont címét megnevező, érthető
  hibával, nem nulla kilépéssel zár

#### Scenario: LLM végpont nincs ellenőrizve lokális LLM nélkül

- **WHEN** a serve indul `use_local_llm=false` mellett, és az LLM végpont nem
  válaszol
- **THEN** az LLM végpont ellenőrzés nélkül marad, és az API elindul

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
