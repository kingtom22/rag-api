# model-engine Specification

## Purpose

A lokális modellmotor (llama.cpp) beszerzése egyetlen parancsból: a rendszer
felismeri a futtató környezetet (OS, CPU-architektúra, GPU), a rögzített
release taghez tartozó megfelelő előre lefordított buildet letölti és
kicsomagolja a konfigurált könyvtárba, így a későbbi embedding-végpont
ráépülhet anélkül, hogy a felhasználónak kézi letöltéssel foglalkoznia kellene.

## Requirements

### Requirement: Platform szerinti buildfelismerés

A `rag-api engine download` parancs KELL (SHALL) az operációs rendszer, a
CPU-architektúra és a GPU-környezet felismerésével kiválassza a letöltendő
llama.cpp buildet: NVIDIA GPU → cuda build, egyéb Vulkan-képes GPU → vulkan
build, felismerés hiányában → cpu build; macOS esetén a macOS (Metal) buildet
válassza. A felismerés felülírható legyen explicit választással
(`--backend {auto,cpu,vulkan,cuda}`).

#### Scenario: Windows x64 AMD iGPU-val

- **WHEN** a parancs Windows x64 rendszeren fut, ahol a GPU-probe AMD
  Radeon integált GPU-t jelez
- **THEN** a kiválasztott build a Windows x64 vulkan asset

#### Scenario: Linux x64 NVIDIA GPU-val

- **WHEN** a parancs Linux x64 rendszeren fut, ahol `nvidia-smi` elérhető
- **THEN** a kiválasztott build a Linux x64 cuda asset (a hozzá tartozó
  cudart futtatókörnyezettel együtt)

#### Scenario: GPU felismerés nélkül

- **WHEN** egyetlen GPU-probe sem talál NVIDIA vagy Vulkan környezetet
- **THEN** a kiválasztott build a cpu asset, és a parancs ezt a döntését
  kiírja

#### Scenario: Nem támogatott kombináció

- **WHEN** a felismert vagy kézzel megadott platform/backend kombinációhoz
  nincs elérhető asset a release-ben
- **THEN** a parancs érthető hibával lép ki, megnevezve a kért kombinációt
  és a release-ben elérhető assetek listáját

### Requirement: Letöltés és kicsomagolás a konfigurált könyvtárba

A parancs KELL (SHALL) a `Settings`-ben rögzített release taghez tartozó
kiválasztott assetet letöltse, és a futtatható llama.cpp fájlokat a
konfigurált motor-könyvtár tag szerinti alkönyvtárába
(`{engine_dir}/{tag}/`) csomagolja ki, oly módon, hogy megszakadt letöltés
ne hagyjon használhatatlannak tűnő, részleges állapotot.

#### Scenario: Sikeres letöltés

- **WHEN** a parancs fut hálózati hozzáféréssel
- **THEN** a `{engine_dir}/{tag}/` alkönyvtárban a kicsomagolt
  `llama-server` (és társ-) binárisok megtalálhatók, és a parancs a
  könyvtár elérési útjával, a letöltött asset nevével és méretével zárul

#### Scenario: Megszakadt letöltés nem hagy részleges állapotot

- **WHEN** a letöltés közben a hálózat megszakad
- **THEN** a parancs érthető hibával lép ki, és a `{engine_dir}/{tag}/`
  alkönyvtár nem marad használhatatlannak tűnő részleges állapotban

#### Scenario: Hálózati vagy API hiba

- **WHEN** a release metaadat lekérése vagy az asset letöltése hálózati
  hibával elhasal
- **THEN** a parancs nem nulla kilépési kóddal, a hiba okát megnevező
  üzenettel lép ki

### Requirement: Verzió rögzítése és újrafelhasználás

A parancs KELL (SHALL) a `Settings`-ben rögzített release taget használja,
és azonos tag esetén, ha a motor már letöltött állapotban van, ne töltse le
újra, hacsak `--force` nincs megadva; eltérő tag esetén a letöltés a saját
tag-alkönyvtárába történik.

#### Scenario: Azonos tagű ismételt futtatás

- **WHEN** a parancsot újra futtatják, és a motor már letöltve van az
  aktuális taghez
- **THEN** a parancs nem tölt le újra, hanem kiírja, hogy a motor már
  elérhető, annak elérési útjával

#### Scenario: Force általi újraletöltés

- **WHEN** a parancsot `--force` kapcsolóval futtatják, és a motor már
  letöltve van
- **THEN** a parancs újraletölti és kicseréli az adott tag alkönyvtárának
  tartalmát

#### Scenario: Érvénytelen release tag

- **WHEN** a rögzített tag nem létező release-re hivatkozik
- **THEN** a parancs érthető hibával lép ki, megnevezve a taget
