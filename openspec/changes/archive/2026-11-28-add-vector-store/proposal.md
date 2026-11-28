# Proposal

## Why

A RAG-folyamat középső láncszeme hiányzik: a konvertált markdown-korpusz még nem kereshető,
a kérdésfeldolgozás (LangGraph-gráf) pedig csak meglévő, küszöbbel szűrt visszakeresésre
épülhet. A tárolót és az indexelést most kell rögzíteni, hogy a későbbi RAG-gráf change
kész szeamra kössön, ne a stub pipeline-ra.

## What Changes

- Új `rag-api index` CLI parancs: **teljes rebuild** — a konfigurált markdown-korpuszból
  törli és újrakészíti a Chroma collection-t: chunkek a dokumentumszerkezet mentén,
  embedding a konfigurált végpontról, cosine space, a collection metadata-ba írt
  modell-identitás (modell + dim), a futás végén kiírt összefoglalóval.
- Chroma tároló integráció a `langchain-chroma` csomagon keresztül, **embedded módban**
  (`persist_directory`); a saját `Embeddings` implementáció **mindig** átadásra kerül
  (a Chroma default ONNX embedding-modellje sosem aktiválódik), az anonymized telemetry
  kikapcsolva.
- Cserélhető embedding-szeam: LangChain `Embeddings` interfészt teljesítő, Settingsből
  konfigurált, OpenAI-kompatibilis HTTP-kliens — a felhős és a lokális (llama-server)
  mód ugyanazt az osztályt használja, csak a konfiguráció tér el; tesztekhez
  determinisztikus fake implementáció, hálózat és modell nélkül.
- Visszakereső komponens komponens-szinten (HTTP-től függetlenül): top-k jelöltek
  distance szerint, majd egyenkénti küszöbszűrés (`retrieval_max_distance`) — ha egy
  jelölt sem marad, `NoRelevantDocuments` tartományhiba (az ask-api 404-es útját
  ez váltja ki).
- Induláskori index-konzisztencia guard: hiányzó vagy eltérő modell-identitású index
  esetén az alkalmazás nem indul el, a megoldást nevesítő üzenettel („futtasd:
  `rag-api index`") — azonos minta, mint a `serve` induláskori végpont-ellenőrzése.
- `Settings` bővítése: `chroma_dir`, `collection_name`, `retrieval_top_k`,
  `retrieval_max_distance` (az aktív `add-model-download-and-serve` change
  `embedding_endpoint` és modell-identitás mezőit használja, nem duplikálja).
- Függőségek: `chromadb`, `langchain-chroma` (velé `numpy` is) — a chromadb
  transitív függőségi súlya (onnxruntime, grpcio stb.) dokumentált korlát lesz.

## Capabilities

### New Capabilities

- `vector-store`: a markdown-korpusz kereshető vektorindexének teljes életciklusa —
  strukturális chunkezelés, indexelés (teljes rebuild), tároló-konfiguráció (cosine,
  modell-identitás metadata), induláskori konzisztencia-guard és a küszöbbel szűrt
  visszakeresés komponens-viselkedése.

### Modified Capabilities

<!-- Nincs: az ask-api, doc-conversion és model-engine követelményei változatlanok maradnak;
     az ask-api 404-es útját ez a change komponens-szinten teszi kiváltinak, a
     HTTP-viselkedés változatlan. -->

## Impact

- `src/rag_api/`: új `store` (vagy hasonló) modulcsalád: chunkezelés, embeddings-kliens,
  Chroma tároló, guard, retriever; `cli.py` új `index` alparancs; `config.py` új mezők.
- Függőségek: `chromadb`, `langchain-chroma` felvétele a `pyproject.toml`-ba és a
  `requirements.lock`-ba; a Docker image mérete érezhetően nő (chromadb transitív függőségei).
- Az in-flight `add-model-download-and-serve` change `embedding_endpoint` /
  modell-identitás beállításait fogyasztja — sorrendben annak után (vagy azzal
  összefonva) valósítandó meg.
- README: új indexelési lépés a telepítési/indítási folyamatban, chromadb korlátok
  (dep-súly, embedded mód egy író) a skálázási fejezetben.
