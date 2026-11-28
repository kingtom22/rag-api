# rag-graph Specification

## Purpose

A kérdés → visszakeresés → válaszgenerálás gráf-viselkedése: a vector-store-ra
épülő, kontextusból generált válasz forrásazonosítással, a modellhívási
tartományhibák komponens-szintű kiváltása és a konfigurációval cserélhető
LLM-integráció.

## Requirements

### Requirement: Kontextus-alapú válaszgenerálás

A válaszgeneráló komponens KELL (SHALL) a visszakeresés találtainak kontextusából
generálja a választ, és a válasszal együtt visszaadja a felhasznált forrásokat a
chunk-metaadatokból: minden forrás elem azonosítja a dokumentumot és a szakaszt.

#### Scenario: Sikeres kérdésfeldolgozás

- **WHEN** érvényes kérdés érkezik, és a visszakeresés legalább egy küszöböt
  teljesítő találatot ad
- **THEN** a válasz a kontextus-chunkek alapján készül, és a válaszobjektum
  forráslistát tartalmaz, minden eleme dokumentumot azonosít

#### Scenario: Forráslista deduplikálása

- **WHEN** ugyanabból a dokumentumból és szakaszból több chunk is bekerül a
  kontextusba
- **THEN** a forráslista az (dokumentum, szakasz) párt pontosan egyszer tartalmazza,
  a találati sorrendet követve

### Requirement: Hiányzó releváns találat propagálása

Amikor a visszakeresés a kérdéshez a tartományhibáját (`NoRelevantDocuments`)
dobja, a válaszgeneráló komponens KELL (SHALL) a hibát változatlanul továbbadja,
és válaszgeneráló modellhívás nem történik.

#### Scenario: Nincs releváns találat

- **WHEN** a visszakereső a kérdés összes jelöltjét a küszöb miatt kiszűri
- **THEN** a `NoRelevantDocuments` tartományhiba keletkezik, és a válaszgeneráló
  modell nem hívódik meg

### Requirement: Cserélhető, konfigurációvezérelt LLM-integráció

A válaszgenerálás KELL (SHALL) konfigurációból vezérelt, OpenAI-kompatibilis
chat-végpontot használjon (végpont URL, modell-név, API kulcs és időtúllépés a
beállításokból); a felhős és a lokális mód kizárólag konfigurációval váltható,
alkalmazáslogika módosítása nélkül. Az automatizált tesztek KELL (SHALL) valódi
végpont és hálózat nélkül, determinisztikus fake chat-modellel fussanak.

#### Scenario: Módváltás kizárólag konfigurációval

- **WHEN** az LLM-végpont konfigurációja a lokális modellről felhős szolgáltatásra
  vált
- **THEN** a válaszgenerálás az új végpontot használja, kódmódosítás nélkül

#### Scenario: Offline tesztfuttatás

- **WHEN** a fejlesző futtatja a tesztcsomagot internetkapcsolat és modell nélkül
- **THEN** a válaszgenerálási tesztek determinisztikus fake chat-modellel
  hibátlanul lefutnak

### Requirement: Modellhívási hibák tartományhibái

A modellhívás sikertelenségét és időtúllépését — az LLM és a kérdés embeddingjének
hívása esetén egyaránt — a komponens KELL (SHALL) megkülönböztethető
tartományhibákkal kezelje: sikertelen hívás `ModelCallError`, időtúllépés
`ModelTimeoutError` (az ask-api 502/504-es leképezéséhez) — nem generikus
belső hibaként.

#### Scenario: LLM hívás hibája

- **WHEN** a chat-végpont hibával válaszol vagy nem elérhető
- **THEN** `ModelCallError` tartományhiba keletkezik

#### Scenario: LLM hívás időtúllépése

- **WHEN** a chat-hívás a konfigurált határidőn belül nem fejeződik be
- **THEN** `ModelTimeoutError` tartományhiba keletkezik

#### Scenario: Embedding hívás hibája kérés közben

- **WHEN** a kérdés vektorának előállítása a kereséshez a beállított határidőn
  belül nem fejeződik be
- **THEN** `ModelTimeoutError` tartományhiba keletkezik

### Requirement: Válaszgeneráló mód induláskori választása

Az alkalmazás KELL (SHALL) a konfiguráció szerint döntsön induláskor a
válaszgeneráló komponensről: valódi módban a visszakeresésre és modellhívásra
építő komponens (az index-konzisztencia-guard és a modell-végpontok feltételeivel);
helyettesítő (stub) módban a beépített, minden érvényes kérdésre determinisztikus
választ adó komponens.

#### Scenario: Stub mód modellek nélkül

- **WHEN** az alkalmazás helyettesítő módban indul, index és elérhető
  modell-végpont nélkül
- **THEN** elindul, és minden érvényes kérdésre determinisztikus, helyettesítő
  válasz érkezik

#### Scenario: Valódi mód az index feltételeivel

- **WHEN** az alkalmazás valódi módban indul, és az index hiányzik vagy eltérő
  modell-identitású
- **THEN** az alkalmazás nem indul el (a vector-store induláskori guardja szerint)
