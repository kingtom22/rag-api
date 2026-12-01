# local-models Specification

## Purpose

A lokális futtatási módhoz szükséges modellfájlok (GGUF súlyok) egyetlen
parancsból, rögzített pin-ekkel, ellenőrzött és atomi letöltéssel szerezhetők be,
így a kézi Hugging Face letöltés hibalehetősége megszűnik; az LLM modell
letöltése ennek a capability-nek a jövőbeli bővítése.

## Requirements

### Requirement: Alapértelmezett target a konfigurációból

A `rag-api model download` parancs pozicionális target nélkül KELL (SHALL) a
konfiguráció szerint döntsön: `use_local_llm=false` esetén az embedding modellt
töltse le; `use_local_llm=true` esetén az alapértelmezett halmaz mindkét modell
— az embedding és az LLM — letöltése, a parancs mindkettőt töltse le (a már
letöltött modellt újratiletöltés nélkül újrahasznosítva).

#### Scenario: Default futás lokális LLM nélkül

- **WHEN** a parancs target nélkül fut, és `use_local_llm=false`
- **THEN** az embedding modell letöltése zajlik, és a parancs a letöltés
  eredményével zár

#### Scenario: Default futás lokális LLM-mel

- **WHEN** a parancs target nélkül fut, és `use_local_llm=true`
- **THEN** mind az embedding, mind az LLM modell letöltése megtörténik, és a
  parancs mindkét eredménnyel zár

### Requirement: Explicit targetválasztás

A parancs KELL (SHALL) fogadja a pozicionális `embedding` és `llm` targetet. Az
`embedding` target az embedding modellt töltse le. Az `llm` target a
`Settings`-ben rögzített LLM pin (repo, fájl, revision) alapján töltse le az
LLM modellt, ugyanazzal a sha256-ellenőrzött, atomi letöltési és
újrahasznosítási viselkedéssel, mint az embedding target — függetlenül a
`use_local_llm` beállítástól.

#### Scenario: Explicit embedding target

- **WHEN** a parancs `embedding` targettel fut
- **THEN** az embedding modell letöltése zajlik, függetlenül a
  `use_local_llm` beállítástól

#### Scenario: Explicit llm target

- **WHEN** a parancs `llm` targettel fut
- **THEN** az LLM modell a rögzített pin alapján töltődik, és a parancs az
  útvonal, a forrás pin és a méret megadásával zár

### Requirement: Rögzített pin alapú LLM letöltés sha256 ellenőrzéssel

A parancs KELL (SHALL) az LLM modellt a `Settings`-ben rögzített LLM repo,
fájl és revision pin alapján töltse a célútvonalra `{models_dir}/{repo}/{fájl}`,
és a letöltött fájl sha256 összegét ellenőrizze a Hugging Face API-ból lekért
értékkel; eltérés esetén a hibás fájlt ne hagyja a célútvonalon, hanem érthető
hibával lépjen ki.

#### Scenario: Sikeres LLM letöltés

- **WHEN** a parancs `llm` targettel fut hálózati hozzáféréssel
- **THEN** a fájl a `{models_dir}/{repo}/{fájl}` útvonalon található, és a
  parancs az útvonal, a forrás pin és a méret megadásával zár

#### Scenario: LLM checksum eltérés

- **WHEN** a letöltött LLM fájl sha256 összege nem egyezik a Hugging Face API
  által publikált értékkel
- **THEN** a parancs érthető hibával lép ki, és a célútvonalon nem marad hibás
  fájl

### Requirement: Rögzített pin alapú embedding letöltés sha256 ellenőrzéssel

A parancs KELL (SHALL) az embedding modellt a `Settings`-ben rögzített repo, fájl és
revision pin alapján töltse, a célútvonalra `{models_dir}/{repo}/{fájl}`, és a
letöltött fájl sha256 összegét ellenőrizze a Hugging Face API-ból lekért
értékkel; eltérés esetén a hibás fájlt ne hagyja a célútvonalon, hanem érthető
hibával lépjen ki.

#### Scenario: Sikeres letöltés

- **WHEN** a parancs hálózati hozzáféréssel fut
- **THEN** a fájl a `{models_dir}/{repo}/{fájl}` útvonalon található, és a
  parancs az útvonal, a forrás pin és a méret megadásával zár

#### Scenario: Checksum eltérés

- **WHEN** a letöltött fájl sha256 összege nem egyezik a Hugging Face API által
  publikált értékkel
- **THEN** a parancs érthető hibával lép ki, és a célútvonalon nem marad hibás
  fájl

### Requirement: Atomi letöltés

A letöltés KELL (SHALL) úgy történjen, hogy megszakadt vagy hibás letöltés ne hagyjon
használhatónak tűnő, részleges állapotot a célkönyvtárban.

#### Scenario: Megszakadt letöltés

- **WHEN** a letöltés közben a hálózat megszakad
- **THEN** a parancs nem nulla kilépésű, érthető hibával lép ki, és a
  célútvonalon nem marad részleges fájl

### Requirement: Újrafelhasználás és --force

Azonos pin mellett, ha a modell már a célútvonalon van, a parancs KELL (SHALL) ne töltse
le újra, hanem jelezze az újrafelhasználást az útvonal megadásával; `--force`
esetén azonban újra töltse és cserélje a fájlt.

#### Scenario: Ismételt futtatás force nélkül

- **WHEN** a parancs újra fut, és a modell már a célútvonalon van
- **THEN** a parancs nem tölt le újra, hanem kiírja, hogy a modell már elérhető,
  annak útvonalával

#### Scenario: Force általi újraletöltés

- **WHEN** a parancs `--force` kapcsolóval fut, és a modell már a célútvonalon van
- **THEN** a parancs újra letölti, ellenőrzi és cseréli a fájlt
