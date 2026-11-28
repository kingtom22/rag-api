# Design

## Context

Az API réteg kész és stabil: a `RagPipeline` protokoll (`answer(question) →
RagAnswer{answer, sources}`), a tartományhibák (`NoRelevantDocuments`,
`ModelCallError`, `ModelTimeoutError`) és a HTTP-leképezés (422/404/502/504/500,
RFC 9457) működik; ma a `build_default_pipeline` stubot köt be. Az alsó réteg az
in-flight `add-vector-store`: Chroma index, induláskori guard és küszöbbel szűrt
retriever komponens, amely `NoRelevantDocuments`-szal jelzi a találat nélküli
keresést; a D4-módosítással annak embedding-integrációja is a `langchain-openai`
klienscsaládból érkezik (`OpenAIEmbeddings`). A konfiguráció a felhős LLM-re
mutat (base URL + API kulcs), az embedding lokális llama-serveren fut.

## Goals / Non-Goals

**Goals:**

- Az első végig működő e2e: kérdés → lokális embedding → Chroma keresés küszöbbel →
  kontextus-prompt → LLM válasz forrásokkal — a `RagPipeline` protokoll mögé kötve.
- A feladatkiírás előírta egyszerű LangGraph-gráf (visszakeresés → válaszgenerálás).
- Felhős ↔ lokális LLM váltás kizárólag konfigurációval; tesztek offline, fake
  chat-modellel.
- A hibák mind a kész tartományhiba-szókincsbe mennek — az API réteg változatlan.

**Non-Goals:**

- RAG-minőség-értékelés, mérőszámok, kérdéskészlet (a feladat kifejezetten nem kéri).
- Streaming válasz, beszélgetés-memória, LangGraph checkpointer (állapot-persistencia).
- Újrapróbálkozás/backoff finomhangolása (az SDK alapértelmezett újrapróbálása elég).
- Válasznyelv-felismerés: a prompt magyar választ kér, a korpusz magyar.
- A retriever belső működése — a `vector-store` capability tartalma, csak fogyasztjuk.

## Decisions

### D1: Gráfforma — két csomópont, egyirányú él, kivételpropagáció

`[retrieve]` (retriever hívás) → `[generate]` (prompt + LLM hívás), a gráfállapot
egyszerű TypedDict (`question`, `chunks`, `answer`, `sources`). A
`NoRelevantDocuments` esetére **nincs feltételes él**: a retriever kivételét a
gráf hagyja továbbterjedni, az API réteg (meglévő mapping) 404-et ad. Alternatívák:
feltételes él + üres-kontextus csomópont (több kód, viselkedésben ugyanaz); egyetlen
csomópont (nem gráf, a feladatkiírás gráfot kér); nagyobb állapotgép
(kérdés-átírás, önértékelés csomópontokkal — yagni, a feladat „egyszerű gráfot" ír).

### D2: LLM integráció — `langchain-openai` `ChatOpenAI`, base URL szemantika

Egyetlen klienscsalád a projektben: a kérdés embeddingje és a válaszgenerálás
ugyanabból a `langchain-openai` integrációból él (a `vector-store` D4-es
döntésével egyvonalban; kézzel írt hálózati kód egyik helyen sincs). Beállítás:
`base_url` (a `/v1` a base része — az SDK illeszti az útvonalat, lásd README),
`model` (`LLM_MODEL`), `api_key` (`API_KEY`), `timeout` (`LLM_TIMEOUT`). A lokális
llama-server nem ellenőrzi a kulcsot, de az SDK megköveteli: üres `API_KEY` mellett
helyőrző érték megy. Közvetlen `openai` SDK használat nincs. Alternatíva (elvetve):
kézzel írt httpx kliens — két klienscsalád, önkarbantartott szélsőségek
(sorbarendezés, batchelés), amit a szállított integráció ingyen ad.

### D3: Hibaleképezés — timeout előbb, embedding is modellhívás

A `generate` csomópont az openai kivételcsaládot tartományhibákra képezi le:
**`APITimeoutError` előbb** (`APIConnectionError` alosztálya — fordított sorrend
minden timeoutot 502-é tenné) → `ModelTimeoutError`; minden más
(`APIConnectionError`, `APIStatusError` és társai) → `ModelCallError`. Ugyanez a
mapping érvényes a kérdés embedding hívására is: az embedding ugyanolyan
modellhívás, kérés-közbeni kimaradása 502/504-et ad, nem generikus 500-at. Az
`index` CLI saját kontextusban (nulla nélküli kilépés, érthető üzenet) kezeli
ugyanazokat a kivételeket — ez a `vector-store` 2.3-as taskja.

### D4: Prompt — kontextusblokkok metaadat-címkével; források nem az LLM-től

Minimalista, magyar nyelvű sablon: rendszerutasítás („kizárólag a megadott
kontextusból válaszolj magyarul; ha nem tartalmazza a választ, mondd ki") +
felhasználói üzenet: chunkonkénti kontextusblokk (címsor-út és dokumentum felcímkézve) +
kérdés. A forráslista a chunk-metaadatokból, `(document, section)` páron
**deduplikálva, első előfordulás szerinti sorrendben** készül — nem kérünk az LLM-től
citációt: determinisztikusabb, olcsóbb, és a dedup a `vector-store` designja által
ide jegyzett feladat. Alternatíva (elvetve): LLM-általi hivatkozás — plusz prompt-logika,
hallucinált hivatkozás kockázata, nincs rá feladati igény.

### D5: Módváltás — `pipeline_mode` (`stub|rag`), default `rag`

Az ask-api spec előírja, hogy a rendszer beépített stub komponenssel, modell
nélkül is teljesen működjön — ez élőben csak akkor érhető el, ha a mód
konfigurációval választható: rag módban a guard hiányzó/eltérő indexnél
megtagadja az indulást, stub módban viszont ma is futnia kell. Alternatívák
(elvetve): implicit detektálás (index megléte szerint — elrejti a félrekonfigurálást,
a guard pont a hangos hibáért lett tervezve); stub csak teszt-fixture-ként (a
spec-forgatókönyv élőben nem elérhető). A stub válasza továbbra is jelzi önmagát
(helyettesítő) — félrekonfigurált stub mód nem tűnhet éles válasznak.

### D6: Preflight — rag módban mindkét végpont; üres modell-név indulási hiba

Rag módban a gráf mindkét végpontot használja, felhős és lokális LLM mellett
egyaránt — ezért a probe már nem a `use_local_llm`-hez kötött (a régi feltétel
csak a lokális LLM-et ismerte), hanem a módhoz; stub módban nincs probe. Az üres
`LLM_MODEL` rag módban garantált hívási hiba lenne minden kérésnél — induláskori
validációval (a guard család mintája) az ok azonnal látszik, nem az első kérésnél.
A `use_local_llm` megmaradó szerepe: a `model download` default targetje és az
API kulcs figyelmeztetés feltétele — ezeket a spec nem érinti.

### D7: Időtúllépés — `LLM_TIMEOUT` konfiguráció, default 60 s

A jogi szövegből generált válasz lassabb lehet az általános chatnél; a küszöb
konfiguráció, nem kód. Az embedding hívás timeoutja a factoryban rögzített
konstans marad (az indexelés batch-méretéhez hangolt érték) — új beállítási mezőt
csak élő igény vesz fel.

## Risks / Trade-offs

- [A Z.AI coding-végpont viselkedése (modell-név érvényessége, nem-kódolási
  kérdésekre adott válasz, rate limit) élő teszt nélkül feltevés] → a change
  smoke-feladata indított llama-server + felhős kulcs mellett lefuttatott kézi
  ellenőrzőlista; a hibaleképezés a 401/404/429 válaszokat is `ModelCallError`-ként
  kezeli.
- [Feloldva 2026-11-27: a pi konfiguráció kulcsa aktív GLM Coding Plánnal él —
  a `.env` korábbi kulcsa csomag nélküli fiókhoz tartozott (429). Élő modell:
  `glm-5.3-flash`; a `glm-5.3-flashx-legal` érvényes plán-kulccsal is 429 — a
  FlashX tényleg nincs a plánban (docs + élő mérés egybehangzó)] → a `-legal`-
  hoz pay-as-you-go egyenleg kell; plán-kulccsal a `glm-5.3-flash` az elérhető
  modell — kizárólag konfiguráció.
- [A `glm-5.3-flash` magyar jogi szövegre támaszkodó RAG-minősége — ellenőrizve
  a korpusz valódi szakaszaival (Mt. 116–117. § és 166–167. §): 2/2 kontextusos
  kérdés helyes, szakaszt hivatkozó magyar válasz; a rossz kontextusú kérdésre
  korrekt, indokolt visszautasítás; latencia 2,3–3,7 s hívásonként] → maradék
  kockázat: a teljes láncon (valódi retriever, top-4 hosszabb kontextus)
  való viselkedést a smoke feladat igazolja.
- [A lokális llama-server LLM ma nem alternatíva: az LLM modell-letöltés nincs
  implementálva (a `local-models` jövőbeli bővítése), így amíg az elkészül, a
  válaszgenerálás egyetlen útja a konfigurált felhős végpont]
- [A GLM-5.3-Flash mandatory thinking módja kikapcsolhatatlan — és a thinking
  tokenek a max_tokens-ba számolódnak: 150-es limittél finish=length, üres
  tartalom] → a gráf nagylelkű output-limitet állít (≥1024), a
  `message.content` mezőből dolgozik, a reasoning mezőt tolerálja; mért
  latencia 2,3–3,7 s, így az `LLM_TIMEOUT` 60 s defaultja kényelmesen elég.
- [langgraph + langchain-openai transitív függőségi súlya (openai SDK, pydantic
  stb.)] → lock-fájl rögzíti; korlát a README-ben, mint a chromadb súlya.
- [Túl alacsony timeout → gyakori 504 élas válaszoknál] → konfiguráció; a smoke
  feladat méri a tipikus válaszidőt, ha kell, a default módosul.
- [Forrás = kontextus-szintű attribúció, nem citáció-szintű: a válasz olyan
  chunkot is listázhat, amire nem támaszkodott] → dokumentált korlát; a feladat
  „forrásazonosítás" szintjén elegendő a kontextus pontossága.
- [Félrekonfigurált stub mód csendes elvárnál] → az indulás naplózza az aktív módot,
  a stub válasza önmagát jelzi.

## Migration Plan

Nincs adatmigráció: az index formátuma változatlan, a change csak fogyasztja.
Sorrend az `add-vector-store` implementációja után: függőségek felvétele →
`rag-api index` → `rag-api serve` (rag mód). Visszagörgetés = a change revertje;
az új beállítások defaultja nélkül a korábbi viselkedés (stub) nem áll helyre —
de a stub mód `RAG_PIPELINE=stub`-bal egy parancssal elérhető marad. README
telepítési folyamat ezzel bővül.

## Open Questions

Nincs — az `LLM_TIMEOUT` default (60 s) kérdése az élő latenciaméréssel lezárult
(2,3–3,7 s hívásonként, thinking-gel együtt).
