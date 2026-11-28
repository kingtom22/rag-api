"""A valódi RAG-gráf: kérdés → visszakeresés → kontextus-alapú válasz (LangGraph).

Két csomópont, egyirányú él (add-rag-graph design D1): a `[retrieve]` a
vector-store retriever függvényét hívja — a küszöbpolitika és az embedding-hívás
hibáinak 502/504 leképezése ott él —, a `[generate]` a kontextusból generál
(ChatOpenAI, D2). A `NoRelevantDocuments` továbbterjed, így az API-réteg kész
404-es útja váltódik ki; modellhívás nem is történik. A források a
chunk-metaadatokból állnak össze, (document, section) páron deduplikálva,
sorrendtartással (D4) — nem az LLM-től kérünk hivatkozást.

Hibaleképezés (D3): az openai kivételcsaládból az `APITimeoutError` az
`APIConnectionError` alosztálya, ezért az előbbit kell előbb elkapni — különben
minden időtúllépés 502-é válna. A GLM thinking módja kötelező, és a reasoning
tartalom is a `max_tokens`-ba számolódik: a kimeneti limit ezért nagylelkű, és
üres `content` esetén modellhibát jelentünk, nem sikert.
"""

from __future__ import annotations

import logging
from typing import TypedDict

import openai
from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from rag_api.rag.pipeline import (
    ModelCallError,
    ModelTimeoutError,
    RagAnswer,
    RagPipelineError,
    Source,
)
from rag_api.store.retriever import retrieve

logger = logging.getLogger(__name__)

# A thinking tokenek a max_tokens-ából együtt fogyasztanak (mért: reasoning
# ~90–170 token, válasz ~150–300); 1024 bőven fedezi a választ is.
OUTPUT_TOKEN_LIMIT = 1024

SYSTEM_PROMPT = (
    "Kizárólag a megadott kontextus alapján válaszolj magyarul. "
    "Ha a kontextus nem tartalmazza a választ, mondd ki, hogy a kontextus "
    "nem tartalmazza."
)


class RagGraphState(TypedDict):
    """A gráf állapota: kérdés be, válasz + források ki."""

    question: str
    chunks: list[tuple[Document, float]]
    answer: str
    sources: list[Source]


def _context_block(doc: Document) -> str:
    """Címkézett kontextusblokk: a dokumentum és a szakasz út a válasz alapja."""
    document = doc.metadata.get("document")
    section = doc.metadata.get("section")
    label = f"{document} — {section}" if section else document
    return f"### {label}\n{doc.page_content}"


def _dedupe_sources(chunks: list[tuple[Document, float]]) -> list[Source]:
    """(document, section) páron deduplikálva, első előfordulás sorrendjében."""
    seen: set[tuple[str | None, str | None]] = set()
    sources: list[Source] = []
    for doc, _ in chunks:
        pair = (doc.metadata.get("document"), doc.metadata.get("section"))
        if pair in seen:
            continue
        seen.add(pair)
        sources.append(Source(document=pair[0], section=pair[1]))
    return sources


def map_llm_error(error: Exception) -> RagPipelineError:
    """OpenAI-kivétel → pipeline tartományhiba; a timeout az előbb (D3)."""
    if isinstance(error, openai.APITimeoutError):
        return ModelTimeoutError(
            "A válaszgeneráló modell nem válaszolt a határidőn belül."
        )
    return ModelCallError("A válaszgeneráló modell hívása sikertelen.")


def build_rag_graph(
    *, store, llm: BaseChatModel, top_k: int, max_distance: float
):
    """A két csomópontú gráf felépítése és lefordítása (compile)."""

    def retrieve_node(state: RagGraphState) -> dict:
        hits = retrieve(
            store,
            question=state["question"],
            top_k=top_k,
            max_distance=max_distance,
        )
        return {"chunks": hits}

    def generate_node(state: RagGraphState) -> dict:
        context = "\n\n".join(_context_block(doc) for doc, _ in state["chunks"])
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(
                content=f"Kontextus:\n{context}\n\nKérdés: {state['question']}"
            ),
        ]
        try:
            response = llm.invoke(messages)
        except openai.APITimeoutError as error:
            # az eredeti hiba részlete (státuszkód, szolgáltatói üzenet) a szerver
            # logjába kerül — a kliens csak a generikus tartományhibát látja
            logger.error("LLM hívás időtúllépés: %s", error)
            raise map_llm_error(error) from None
        except openai.APIError as error:  # az APITimeoutError alosztály — az előbb kellett
            logger.error("LLM hívási hiba: %s", error)
            raise map_llm_error(error) from None
        content = (response.text or "").strip()
        if not content:
            raise ModelCallError(
                "A válaszgeneráló modell üres választ adott (a kimeneti keret "
                "felmerülőleg a thinking tartalmára fogyott el)."
            )
        logger.info(
            "válaszgenerálás: %d karakter, %d forrás (kontextus: %d chunk)",
            len(content),
            len(state["chunks"]),
            len(state["chunks"]),
        )
        return {"answer": content, "sources": _dedupe_sources(state["chunks"])}

    graph = StateGraph(RagGraphState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", END)
    return graph.compile()


class RagGraph:
    """A `RagPipeline` protokollt teljesítő LangGraph-gráf."""

    def __init__(self, graph) -> None:
        self._graph = graph

    def answer(self, question: str) -> RagAnswer:
        final = self._graph.invoke({"question": question})
        return RagAnswer(answer=final["answer"], sources=final["sources"])


def build_rag_pipeline(settings) -> RagGraph:
    """A Settings szerinti valódi pipeline: guard + tároló + retriever + ChatOpenAI.

    Induláskor egyszer fut (D8: utána a tároló read-only, a kérések osztoznak
    rajta). A guard az elavult/hiányzó indexet itt is megtagadja — nem csak a
    `rag-api serve` előtti preflightban —, így közvetlen uvicorn-indításnál is
    a megoldást nevesítő hiba születik.
    """
    from langchain_openai import ChatOpenAI
    from langchain_chroma import Chroma

    from rag_api.store.embeddings import build_embeddings
    from rag_api.store.guard import ensure_index_ready
    from rag_api.store.vector_store import new_client

    ensure_index_ready(settings)
    embeddings = build_embeddings(settings)
    client = new_client(settings.chroma_dir)
    store = Chroma(
        client=client,
        collection_name=settings.collection_name,
        embedding_function=embeddings,
    )
    llm = ChatOpenAI(
        model=settings.llm_model,
        base_url=settings.llm_endpoint,
        api_key=settings.api_key or "EMPTY",  # a llama-server nem nézi, az SDK megköveteli
        timeout=settings.llm_timeout,
        temperature=0.2,
        max_tokens=OUTPUT_TOKEN_LIMIT,
    )
    graph = build_rag_graph(
        store=store,
        llm=llm,
        top_k=settings.retrieval_top_k,
        max_distance=settings.retrieval_max_distance,
    )
    return RagGraph(graph)
