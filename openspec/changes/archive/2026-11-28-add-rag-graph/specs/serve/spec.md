# Spec Delta

## ADDED Requirements

### Requirement: Modell-név validáció induláskor

Valódi válaszgenerálási módban a serve KELL (SHALL) induláskor ellenőrizze az
LLM modell-név konfigurációját: ha nincs beállítva, ne indítsa el az API-t,
hanem a beállítást és a megoldást megnevező, érthető hibával, nem nulla
kilépéssel lépjen ki. Helyettesítő (stub) módban a modell-név hiánya nem akadály.

#### Scenario: Üres modell-név valódi módban

- **WHEN** a serve valódi módban indul, és az LLM modell-név konfiguráció nincs
  beállítva
- **THEN** az API nem indul el; a hibaüzenet megnevezi a beállítást és a megoldást

#### Scenario: Üres modell-név stub módban

- **WHEN** a serve helyettesítő módban indul, és az LLM modell-név konfiguráció
  nincs beállítva
- **THEN** az API elindul, mert a helyettesítő komponens nem használ modellt

## MODIFIED Requirements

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
