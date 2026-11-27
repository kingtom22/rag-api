# ask-api Specification

## Purpose

A kérdés-válasz HTTP API felület viselkedése: felhasználói kérdés fogadása,
válasz szolgáltatása forrásazonosítással, egységes hibaválaszok, állapotellenőrzés
és a válaszgeneráló komponens cserélhetősége — fizetős szolgáltatás és valódi
modell nélkül is teljesen működő és tesztelhető felület.

## Requirements

### Requirement: Kérdés-válasz végpont

Az API KELL (SHALL) rendelkezzen kérdés-válasz végponttal, amely egy felhasználói
kérdést fogad, és választ ad vissza a válaszgeneráló komponensétől, a válasszal
együtt azonosítva a felhasznált forrásokat (dokumentum, szakasz).

#### Scenario: Sikeres kérdésfeldolgozás

- **WHEN** a kliens érvényes, nem üres kérdést küld a végpontra
- **THEN** a válasz HTTP 200, a törzs tartalmazza a válaszszöveget és a források
  listáját, minden forrás elem azonosítja a dokumentumot

#### Scenario: A forráslista üres is lehet

- **WHEN** a válaszgeneráló komponens választ ad forrás nélkül
- **THEN** a válasz HTTP 200, a források lista üres tömbként szerepel a törzsben

### Requirement: Bemenetellenőrzés

A kérdés-válasz végpont KELL (SHALL) elutasítsa az üres, hiányzó, nem szöveg
típusú vagy csak szóközből álló kérdést, és 422-es hibaválaszt adjon a egységes
hibaválasz-formátumban.

#### Scenario: Üres kérdés

- **WHEN** a kliens üres karakterláncot küld kérdésként
- **THEN** a válasz HTTP 422, problem+json formátumú, `validation_error` kóddal

#### Scenario: Hiányzó mező

- **WHEN** a kérés törzse nem tartalmaz `question` mezőt
- **THEN** a válasz HTTP 422, problem+json formátumú, `validation_error` kóddal

### Requirement: Hiányzó releváns találat

Amikor a visszakeresés egy kérdéshez releváns dokumentumrészletet nem talál, az
API KELL (SHALL) 404-es hibaválaszt adjon a egységes hibaválasz-formátumban,
`no_relevant_documents` kóddal — nem pedig sikeres, tartalom nélküli választ.

#### Scenario: Nincs releváns találat

- **WHEN** a válaszgeneráló komponens a kérdéshez releváns dokumentumrészletet nem talál
- **THEN** a válasz HTTP 404, problem+json formátumú, `no_relevant_documents` kóddal

### Requirement: Modellhívási hiba és időtúllépés

Az API KELL (SHALL) a modellhívás sikertelenségét és időtúllépését egymástól
megkülönböztethető, egységes hibaválasz-formátumú válaszokkal kezelje: sikertelen
hívás 502, időtúllépés 504 státusszal.

#### Scenario: Modellszolgáltató hibája

- **WHEN** a modellhívás hibával tér vissza
- **THEN** a válasz HTTP 502, problem+json formátumú, `model_upstream_error` kóddal

#### Scenario: Modellhívás időtúllépése

- **WHEN** a modellhívás a konfigurált határidőn belül nem fejeződik be
- **THEN** a válasz HTTP 504, problem+json formátumú, `model_timeout` kóddal

### Requirement: Egységes hibaválasz-formátum

Minden hibaválasz KELL (SHALL) az RFC 9457 Problem Details formátumot kövesse
(`application/problem+json`), legalább `title`, `status` és `code` mezőkkel,
ahol a `code` gépileg kezelhető, rövid angol hibakód. A válasz NEM
tartalmazhat (MUST NOT) stack trace-t, belső üzenetet, fájlútvonalat vagy más
implementációs részletet; a hiba részletei a szerver-oldali naplóba kerülnek.
Váratlan hiba esetén a válasz 500-as, generikus `internal_error` kódú.

#### Scenario: Formátum-konformitás

- **WHEN** bármely hibaválasz keletkezik (validációs, keresési vagy modellhiba)
- **THEN** a válasz tartalomtípusa problem+json, és tartalmaz `title`, `status`, `code` mezőket

#### Scenario: Váratlan hiba nem szivárogtat információt

- **WHEN** a kérést feldolgozó kód váratlan kivételt dob
- **THEN** a válasz HTTP 500, generikus `internal_error` kódú, és a törzs nem
  tartalmazza a kivétel üzenetét vagy veremkövetését; a részletek a naplóban jelennek meg

### Requirement: Állapotellenőrző végpont

Az API KELL (SHALL) rendelkezzen állapotellenőrző végponttal, amely szabadon,
paraméter nélkül megtudhatóvá teszi, hogy a szolgáltatás fut.

#### Scenario: Állapot lekérdezése

- **WHEN** a kliens lekérdezi az állapotellenőrző végpontot
- **THEN** a válasz HTTP 200, és jelzi, hogy a szolgáltatás működik

### Requirement: Cserélhető válaszgeneráló komponens

Az API réteg a kérdések megválaszolását egy cserélhető komponensnek KELL (MUST)
delegálja, és az alkalmazás KELL (SHALL) valódi modell, vektortár és külső
hálózati hívás nélkül is teljesen működjön: a beépített stub komponens minden
érvényes kérdésre determinisztikus választ ad. A komponens hibái
(`no_relevant_documents`, `model_upstream_error`, `model_timeout`) a fenti
hibaválaszokként jelennek meg.

#### Scenario: Teljes működés külső szolgáltatás nélkül

- **WHEN** az alkalmazás beépített stub komponenssel indul, hálózat és modell nélkül
- **THEN** egy érvényes kérdésre HTTP 200 és determinisztikus válasz érkezik,
  a stub jelzi, hogy válasza helyettesítő

#### Scenario: A komponens cseréje az API viselkedésének változtatása nélkül

- **WHEN** a válaszgeneráló komponenst egy másik, azonos szerződést teljesítő
  implementációra cserélik
- **THEN** a végpontok kérés-válasz szerződése változatlan marad

### Requirement: Naplózás

A szolgáltatás KELL (SHALL) naplózza a beérkező kéréseket és a hibákat a
szerver-oldali naplóba, a hibák esetén a diagnózishoz szükséges részletekkel
(kivétel típusa és üzenete, időtúllépés esetén a határidő), a kliensnek küldött
generikus üzenettől elkülönítve.

#### Scenario: Hibás kérés naplózása

- **WHEN** egy kérés feldolgozása bármilyen hibával végződik
- **THEN** a szerver-oldali napló tartalmazza a hiba részleteit, miközben a
  kliensnek küldött válasz generikus marad

### Requirement: Offline integrációs tesztek

A végpont viselkedése automatizált tesztekkel KELL (SHALL) ellenőrizhető legyen
fizetős szolgáltatás, valódi modell és külső hálózat nélkül: legalább a sikeres
kérdésfeldolgozás, a hibás bemenet, a hiányzó releváns találat és a modellhiba
illetve időtúllépés útjai, a teljes HTTP-veremen át, szkriptelt helyettesítő
komponenssel.

#### Scenario: Teszt futtatása külső szolgáltatás nélkül

- **WHEN** a fejlesztő futtatja a tesztcsomagot internetkapcsolat és API-kulcs nélkül
- **THEN** az integrációs tesztek a négy kötelező utat lefedik, és hibátlanul lefutnak
