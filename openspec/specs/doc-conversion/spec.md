# doc-conversion Specification

## Purpose

A forrás HTML-dokumentumok (net.jogtar jogszabályoldalak) konfigurációból
vezérelten, zajmentesen, struktúrát megőrző markdown-korpuszokká alakításának
viselkedése — a RAG-folyamat első, önállóan futtatható adat-előkészítő szakasza.

## Requirements

### Requirement: Markdown-korpusz előállítása HTML-forrásokból

A konverziós parancs minden forrás HTML-fájlhoz pontosan egy markdown-fájlt KELL
(SHALL) hozzon létre a konfigurált kimeneti könyvtárban, a forrás fájlnevéből
képzett névvel, UTF-8 kódolással.

#### Scenario: Teljes korpusz konvertálása
- **WHEN** a felhasználó futtatja a konverziós parancsot a 7 törvényt tartalmazó forráskönyvtárral
- **THEN** a kimeneti könyvtárban 7 markdown-fájl jön létre (pl. `2012_ev_I_Mt.md`), mindegyik nem-üres törvényszöveget tartalmaz

#### Scenario: Ismételt futtatás
- **WHEN** a konverziós parancsot újra lefuttatják változatlan forráson
- **THEN** a kimeneti fájlok újrakészülnek, és a futás hiba nélkül befejeződik

### Requirement: Oldalszerkezeti zaj eltávolítása

A kimeneti markdown KIZÁRÓLAG a jogszabányszöveget tartalmazhatja: a forrás
oldalszerkezeti elemei (hatály-bannerek, navigációs és külső hivatkozások,
oldal-váltó és visszalépő linkek, bekezdésváltozás-jelölő linkek, a weboldal-
csonkolságra figyelmeztető szöveg) NEM jelenhetnek (MUST NOT) meg benne.

#### Scenario: Zajmentes kimenet
- **WHEN** egy jogszabályt konvertálnak
- **THEN** a kimenet nem tartalmazza a hatály-érvényességi bannert, a jogtári megnyitó linket, a weboldal-határolt figyelmeztetést, az időállapot-váltó linket, a "vissza az oldal tetejére" linket és a bekezdésváltozás-jelölő linkeket

### Requirement: Dokumentumstruktúra megőrzése

A konverzió MEG KELL (MUST) őrizze a forrás címsor-hierarchiáját (törvénycím,
rész/könyv, fejezet, témafejléc, egymásba ágyazott címsorszintekként), és a
§-bekezdéseket folyó szövegként, a forrásban szereplő §-jelölési formákban
(`N. §` és `N:M. §`).

#### Scenario: Címsor-hierarchia
- **WHEN** a forrás törvénycímet, részt, fejezetet és témafejlécet tartalmaz
- **THEN** a kimenetben ezek egymásba ágyazott markdown-címsorokként jelennek meg, a törvénycím a legmagasabb szinten

#### Scenario: Mindkét §-forma megmarad
- **WHEN** a forrás `N. §` és `N:M. §` alakú bekezdésjelöléseket is tartalmaz
- **THEN** a kimenet mindkét formát megtartja a bekezdésszövegben

### Requirement: Konfiguráció környezeti változókból

A forrás- és kimeneti könyvtárak környezeti változókból KELL (SHALL) jöjjenek,
opcionális
`.env` fájl támogatással; a `.env.example` minta verziókezelt, a tényleges `.env`
és a virtuális környezet könyvtára nem.

#### Scenario: Egyedi kimeneti könyvtár
- **WHEN** a kimeneti könyvtár környezeti változóban más útvonalra van állítva
- **THEN** a konverzió oda írja a markdown-fájlokat, a könyvtárat szükség esetén létrehozva

#### Scenario: Default értékek
- **WHEN** nincs sem `.env` fájl, sem felülírt környezeti változó
- **THEN** a konverziás a dokumentált alapértelmezett útvonalakon dolgozik

### Requirement: Hibakezelés és folytatás

Egy hibás vagy fel nem dolgozható forrásfájl NEM állíthatja (MUST NOT) le a
teljes futást:
a hiba nevesíti az érintett fájlt, értelmes üzenettel, a többi fájl feldolgozása
folytatódik, és a parancs kilépési kódja jelzi, hogy hiba történt.

#### Scenario: Hiányzó forráskönyvtár
- **WHEN** a konfigurált forráskönyvtár nem létezik
- **THEN** a parancs értelmes hibaüzenettel leáll stacktrace nélkül

#### Scenario: Fel nem dolgozható fájl a halmazban
- **WHEN** a forrásfájlok egyike nem tartalmaz azonosítható jogszabányszöveget
- **THEN** a hibaüzenet nevesíti a fájlt, a többi fájl markdownja elkészül, és a kilépési kód nem nulla
