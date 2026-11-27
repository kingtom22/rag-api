# Design

## Context

A projekt állapota: a korpusz-előkészítés kész (`rag-api convert`, HTML→markdown,
7 törvény), a konfiguráció pydantic-settings alapú (`Settings`), a tesztek pytesttel
futnak offline. API-réteg még nincs. Fejlesztés Windows-on történik; a konténer
(későbbi change) Linux lesz. A change-ek sorrendje a kiírást követi: ez a szakasz
a minimális API-váz, a RAG-belsőjár (chunkolás, embedding, vektortár, LangGraph)
későbbi, TDD-vezérelt change-ek dolga.

## Goals / Non-Goals

**Goals:**

- Teljes HTTP-út működtetése validációval, egységes hibaválaszokkal, naplózással —
  valódi RAG komponensek nélkül is.
- Olyan varrat kialakítása, amelyen a későbbi RAG-gráf az API réteg módosítása
  nélkül csatlakozik (a kiírás 3. szakasza: cserélhető, tesztelhető külső szolgáltatások).
- A kiírás 6. szakaszának négy tesztútját lefedő, offline futó integrációs tesztek.

**Non-Goals:**

- Valódi visszakeresés, embedding, vektortár, LLM-hívás, LangGraph — későbbi change-ek.
- Docker, docker-compose — későbbi change.
- Konkurencia-kezelés (worker, limit, retry) — a README skálázási fejezetében lesz
  leírva, nem implementálva.

## Decisions

### 1. Keretrendszer: FastAPI + uvicorn

**Alternatívák:** Flask (minimális, de validáció + OpenAPI kézzel, WSGI-gyökerű,
gyenge async — több kézi munka ugyanazért a szerződésért); Django/DRF (full-stack
súly két végponthoz, ORM-központú — túlméretezett). A kutatás (JetBrains
framework-összehasonlítás, 2025) a FastAPI-t API-first és ML-szolgáltatásokhoz
javasolja.

**Miért:** a kiírás szó szerint említi; a Pydantic validáció már a projekt stackje;
az automatikus OpenAPI `/docs` lefedi a „mintakérések dokumentálása" követelményt;
az async alap az 5. szakasz (blokkoló LLM-hívás, konkurencia) leírását segíti.

**Szerver:** fejlesztésre és az indítási leírásba sima `uvicorn`. Producciós út
(gunicorn + UvicornWorker több processzre) a README skálázási fejezetének témája —
gunicorn Windows-on nem fut, ezért lokálisan nem is ellenőrizhető.

### 2. A varrat: `RagPipeline` protokoll + stub, FastAPI dependency injection

Az API réteg egy `RagPipeline` protokollt (typing.Protocol: `answer(question) ->
RagAnswer`) ismer, egyetlen függőségi ponton. Beépített `StubPipeline` adja az
alapbekötést: determinisztikus válasz, amely maga jelzi, hogy helyettesítő.
A tartomány-hibák (`NoRelevantDocuments`, `ModelCallError`, `ModelTimeoutError`)
a protokoll szerződésének részei — így a későbbi valódi implementációnak ugyanazt
a hibafelületet kell teljesítenie.

**Alternatívák:** absztrakt osztály (több kód, a Protocol elegendő és structurally
typchecked); függvényparaméter végpontról végpontra (nem skálázható a későbbi
több-lépéses gráf esetére).

Az app-factory (`create_app`) a `Settings`-ből dönti el, mit köt be; tesztek a
dependency-override mechanizmussal cserélik a komponenst — ez a hivatalos FastAPI
tesztvarrat, nem workaround.

### 3. Hibaválasz: RFC 9457 Problem Details + `code` extension mező

Minden hiba `application/problem+json` tartalomtípussal, legalább `title`,
`status`, `code` mezőkkel; a `code` rövid, angol, gépileg kezelhető azonosító
(Stripe-minta szerinti értéknyelv: `validation_error`, `no_relevant_documents`,
`model_upstream_error`, `model_timeout`, `internal_error`). Az RFC kifejezetten
engedi az extension mezőket, így nem kell standard és kód között választani.

**Alternatívák:** sima Stripe-minta (`{"error": {code, message}}` — nem standard,
nincs tooling-támogatás); FastAPI default `{"detail": ...}` (validációnál lista,
egyébként string — nem egységes). A kutatás (Speakeasy errors-guide, Redocly
RFC 9457-ismertető) kifejezetten a standardot javasolja kis csapatoknak.

Implementáció: közös hibaobjektum és néhány exception handler (validációs hiba,
tartomány-hibák, catch-all 500). A catch-all a kivételt naplózza, a kliensnek
generikus `internal_error` üzenetet ad (OWASP Improper Error Handling: stack
trace és belső üzenet soha nem megy a kliensnek; modellszolgáltatói hiba részletei
ugyanígy logba).

### 4. Rétegek: `api/` és `rag/` csomagok

`src/rag_api/api/` (app-factory, route-ok, hibakezelés) és `src/rag_api/rag/`
(protokoll, stub, tartomány-hibák). A tartomány-hibák a `rag/`-ban élnek (a
protokoll szerződése), a HTTP-leképezés az `api/`-ban — a RAG-réteg nem tud a
HTTP-ról. A konfiguráció a meglévő `Settings`-et bővíti (pl. `api_host`,
`api_port`).

### 5. Integrációs tesztek: teljes HTTP-verem + szkriptelt fake pipeline

A tesztek a szervert a saját HTTP-interfészén hívják (TestClient), csak a
`RagPipeline` komponens cserélt szkriptelt fake-re — ez felel meg a kiírásnak
(„mockolt modell- és visszakereső komponensekkel"). Egy plusz teszt az éles
stub-bekötést ellenőrzi. A nyolc teszteset: sikeres kérés, üres kérdés, hiányzó
mező, nincs találat, modellhiba, timeout, váratlan hiba (500 + szivárgásmentesség),
health + alapbekötés.

**Alternatíva:** élő szerver indítása a tesztekhez (lassabb, port-kötés, Windows-on
bonyolultabb CI) — a TestClient ugyanazt a WSGI/ASGI-veremet futtatja alkalmazásrétegben.

## Risks / Trade-offs

- [A stub válasza éles válasznak tűnhet egy demóban] → a stub válasza magát
  helyettesítőként jelöli; a README korlát-listája is rögzíti.
- [RFC 9457 `application/problem+json` ritkább content-type] → a FastAPI-ban
  explicit `Response`-rel(adjuk vissza); a formátum dokumentált a `/docs`-ban.
- [Az uvicorn fejlesztői szerver egy process] → a konkurencia a kiírás szerint
  dokumentációs téma; a README skálázási fejezete adja a gunicorn/replica utat.
- [A protocol-stub még nem langgraph-alapú] → szándékos: a LangGraph-gráf a
  későbbi change-ekben ugyanerre a protokollra épül, a tesztek változatlanul futnak.

## Migration Plan

Nem érinti a meglévő funkciót: a `convert` CLI és a `doc-conversion` viselkedés
változatlan marad. Visszagörgetés: a change commitjának revertje.

## Open Questions

(nincs — a döntések az explore szakaszban megszülettek)
