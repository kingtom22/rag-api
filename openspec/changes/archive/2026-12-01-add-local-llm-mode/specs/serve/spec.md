# Spec Delta: serve

## MODIFIED Requirements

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
