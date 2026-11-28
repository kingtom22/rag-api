# Proposal

## Why

A RAG-folyamat alsó fele készülőben (`add-vector-store`: index, küszöbbel szűrt
visszakeresés, induláskori guard), de a `RagPipeline` protokoll mögött még a stub
válaszgeneráló dolgozik — a kérdés → visszakeresés → válaszgenerálás lánc nincs
bekötve. A feladatkiírás előírja az egyszerű LangGraph-gráfot („visszakeresés →
válaszgenerálás") és a felhős/lokális mód konfigurációval való váltását; ez a
change köti be az első, végig működő e2e utat.

## What Changes

- Új `RagGraph`: a `RagPipeline` protokollt teljesítő egyszerű LangGraph-gráf —
  `[retrieve]` (a vector-store retriever komponense) → `[generate]` (kontextus-prompt
  + LLM hívás); a `NoRelevantDocuments` a gráfból továbbterjed, így a kész 404-es
  HTTP-út váltható ki.
- Válaszgenerálás `langchain-openai` `ChatOpenAI`-val: konfigurált base URL
  (`LLM_ENDPOINT`), modell (`LLM_MODEL`, új Settings mező), `API_KEY`,
  `LLM_TIMEOUT` (új, default 60 s). Hibaleképezés: `APITimeoutError` →
  `ModelTimeoutError`, egyéb openai kivétel → `ModelCallError` — a kész 502/504-es
  HTTP-leképezéshez.
- Prompt: magyar, „csak a kontextusból válaszolj" rendszerutasítás; kontextusblokkok
  dokumentum- és szakzascímkével; források a chunk-metaadatokból, `(document, section)`
  páron deduplikálva, sorrendtartással — nem az LLM-től kérjük a hivatkozást.
- Bekötés: `build_default_pipeline(settings)` rag módban a gráfot építi (guard +
  tároló + retriever + ChatOpenAI); új `pipeline_mode` beállítás (`stub|rag`,
  default `rag`) — stub módban a mai viselkedés fut (guard és végpont-probe nélkül),
  így az ask-api „teljes működés modell nélkül" forgatókönyve élőben is demózható.
- Preflight bővítés (`serve.py`): rag módban mindkét modell-végpont (embedding + LLM)
  ellenőrzésre kerül, lokális és felhős módban egyaránt (a gráf mindkettőt használja);
  üres `LLM_MODEL` rag módban indulási hiba.
- Függőségek: `langgraph` (a feladatkiírás előírja a gráfot), `langchain-openai`
  (velé transzitíven az openai SDK).

## Capabilities

### New Capabilities

- `rag-graph`: a kérdés → visszakeresés → válaszgenerálás gráf-viselkedése:
  kontextusból generált válasz forrásazonosítással, tartományhibák (nincs releváns
  találat; modellhívási hiba és időtúllépés az embedding és az LLM hívás esetén
  egyaránt) komponens-szintű kiváltása, cserélhető, konfigurációvezérelt
  LLM-integráció.

### Modified Capabilities

- `serve`: az induláskori végpont-ellenőrzés rag módban mindkét végpontot nézi (a
  felhős LLM is mindig használatban van, nem csak `use_local_llm=true` mellett), és
  új requirement: a hiányzó modell-név (`LLM_MODEL`) rag módban megtagadja az indulást.

## Impact

- `src/rag_api/rag/`: új `graph.py`; a `pipeline.py` `build_default_pipeline`-je
  `pipeline_mode` szerint épít; `config.py` új mezők (`llm_model`, `llm_timeout`,
  `pipeline_mode`); `serve.py` preflight bővítés; `.env.example` új változók.
- Függőségek: `langgraph`, `langchain-openai` felvétele a `pyproject.toml`-ba és a
  `requirements.lock`-ba.
- Sorrend: az `add-vector-store` implementációja után (a gráf annak retriever
  komponensére és induláskori guardjára épül).
- README: teljes indítási folyamat (convert → model/engine download → index →
  serve), a két futtatási mód dokumentálása, a base URL `/v1` szemantika.
