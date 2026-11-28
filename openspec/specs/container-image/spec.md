# container-image Specification

## Purpose

A `container-image` képesség az alkalmazás konténeres leszállítását írja le: az API hardened, nonroot Docker image-ként érhető el, a vektoradatbázis beépítve, a modell-végpontok env-konfigurációval, publikálva Docker Hubra.

## Requirements

### Requirement: Hardened alapú image

A konténerimage buildje KELL (SHALL), hogy a Docker Hardened Images (DHI) ingyenes, Debian-alapú community variánsán alapuljon, és multi-stage buildet HASZNÁLJON: a függőségtelepítés a `-dev` buildervariánsban történjen, a futási szakasz pedig a shell nélküli runtime variáns legyen. A base image tagje RÖZGÍTETT (nem `latest`) legyen.

#### Scenario: Multi-stage build futtatása

- **WHEN** a `docker build` lefut a repóban
- **THEN** a build sikeres, és a keletkező image runtime szakasza a DHI runtime variánsból származik (nincs benne csomagkezelő)

### Requirement: Nonroot futás és ellenőrzött UID

A kész image-ből indított konténer KELL (SHALL), hogy nonroot userként fusson. A build folyamatban ellenőrizni KELL (SHALL) a runtime image tényleges userét és UID-ját (`docker inspect` / DHI dokumentáció), és a beépített adatkönyvtár tulajdonosát (COPY --chown) erre az UID-ra KELL (SHALL) beállítani, hogy az alkalmazás a vektoradatbázist írni tudja. A figyelmen kívül hagyott eltérést (pl. eltérő UID) a build dokumentálja.

#### Scenario: A konténer nem rootként fut

- **WHEN** az image-ből konténer indul
- **THEN** a folyamat usera nem `root` (uid 0), hanem a DHI runtime ajánlása szerinti nonroot user

#### Scenario: Az adatkönyvtár írható

- **WHEN** az API indulásakor megnyitja a beépített vektoradatbázist
- **THEN** a ChromaDB megnyitás és lekérdezés nem utasítódik el jogosultsági hiba miatt

### Requirement: Beépített vektoradatbázis, titok nélkül

Az image KELL (SHALL), hogy tartalmazza az elkészített vektoradatbázist (`data/chroma`), így friss indexelés nélkül is kiszolgálja a kérdés-válasz végpontot. Az image KELL (SHALL), hogy titokmentes legyen: a `.env` és bármilyen API-kulcs nem kerülhet az image-be; a `.dockerignore` KELL (SHALL), hogy kizárja a titkokat és a fejlesztési fájlokat (`.venv`, `tools/`, `source/`, `.git`, adatelőkészítési bemenetek).

#### Scenario: Friss clone helyett kész image

- **WHEN** valaki csak a publikált image-öt tölti le és elindítja
- **THEN** a `/ask` végpont releváns dokumentumrészleteket ad vissza a beépített korpuszból

#### Scenario: Nincs titok az image-ben

- **WHEN** az image rétegeit vizsgálják
- **THEN** a `.env` és a `tools/` nem található meg az image-ben

### Requirement: Env-vezérelt csatlakozás konténerről

Az image-ből indított API KELL (SHALL), hogy a modell-végpontokat környezeti változóval (`EMBEDDING_ENDPOINT`, `LLM_ENDPOINT`) a konténeren kívüli szolgáltatásokhoz irányítsa, és a konténeren belül a `0.0.0.0` címen, a default `API_PORT`-on (8000, 1024 felett) figyeljen. Az alkalmazáskód módosítása nélkül.

#### Scenario: Hoston futó embedding szerver

- **WHEN** a konténer `EMBEDDING_ENDPOINT=http://host.docker.internal:8081/v1` beállítással indul, és a hoston fut a llama-server
- **THEN** az indulási preflight sikeres, és az API kiszolgálja a kéréseket

### Requirement: Publikált image és dokumentált futtatás

A buildelt image KELL (SHALL), hogy publikálva legyen a Docker Hubra `kingtom22/rag-api:<verziótag>` címen (mellette `latest` taggel), és a README KELL (SHALL), hogy tartalmazza a pontos image-nevet és tag-et, a `docker pull` + `docker run` példát, a kötelező környezeti változókat, és a Docker-fiók feltételt (`docker login dhi.io` a base image-hez, `kingtom22` a célrepozhoz).

#### Scenario: Dokumentáció szerinti futtatás

- **WHEN** az olvasó a README-ben lévő parancsokat követi (`docker pull kingtom22/rag-api:...`, `docker run ...`)
- **THEN** az API elérhető a publikált porton, és a `/health` válaszol
