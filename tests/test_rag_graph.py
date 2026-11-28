"""RagGraph egységtesztek: gráf-viselkedés, hibaleképezés, forrásdedup — offline.

A valós Chroma-tárolót fake embeddinggel, tmp könyvtárban építjük (a
`rag-api index` útján), a chat-modellt determinisztikus fake helyettesíti:
hálózat és valódi modell nélkül.
"""

import httpx
import openai
import pytest
from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_chroma import Chroma

from rag_api.config import Settings
from rag_api.rag.graph import (
    RagGraph,
    _dedupe_sources,
    build_rag_graph,
    map_llm_error,
)
from rag_api.rag.pipeline import (
    ModelCallError,
    ModelTimeoutError,
    NoRelevantDocuments,
    RagPipeline,
)
from rag_api.store.indexing import build_index
from rag_api.store.vector_store import new_client
from tests.fakes import FakeEmbeddings

CORPUS = {
    "tv.md": "# tv\n\n## I. fejezet\n\n1. § A próbaidő egy hónap, indokolással három.\n\n2. § A bérezés teljesítményhez kötött.\n",
    "mas.md": "# mas\n\n## fejezet\n\n3. § A szabadidősport nem munkaidő.\n",
}


def _settings(tmp_path):
    markdown = tmp_path / "md"
    markdown.mkdir()
    for name, text in CORPUS.items():
        (markdown / name).write_text(text, encoding="utf-8")
    return Settings(
        markdown_dir=markdown,
        chroma_dir=tmp_path / "chroma",
        collection_name="teszt",
    )


def _graph(tmp_path, llm=None, max_distance=1.5):
    settings = _settings(tmp_path)
    build_index(settings, FakeEmbeddings())
    client = new_client(settings.chroma_dir)
    store = Chroma(
        client=client,
        collection_name="teszt",
        embedding_function=FakeEmbeddings(),
    )
    return build_rag_graph(
        store=store,
        llm=llm or FakeListChatModel(responses=["Kontextusalapu valasz."]),
        top_k=2,
        max_distance=max_distance,
    )


class ConnectionFailChat(BaseChatModel):
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise openai.APIConnectionError(
            request=httpx.Request("POST", "http://teszt-lokal")
        )

    @property
    def _llm_type(self) -> str:
        return "fake-connection-fail"


class TimeoutFailChat(BaseChatModel):
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise openai.APITimeoutError(
            request=httpx.Request("POST", "http://teszt-lokal")
        )

    @property
    def _llm_type(self) -> str:
        return "fake-timeout-fail"


REQUEST = httpx.Request("POST", "http://teszt-lokal")


# --- hibaleképezés (D3: a timeout az APIConnectionError alosztálya) ---


def test_timeout_elobb_kapod_mint_a_kapcsolati_hiba():
    error = map_llm_error(openai.APITimeoutError(request=REQUEST))
    assert isinstance(error, ModelTimeoutError)


def test_kapcsolati_hiba_model_call_error():
    error = map_llm_error(openai.APIConnectionError(request=REQUEST))
    assert isinstance(error, ModelCallError)


def test_statusz_hiba_model_call_error():
    response = httpx.Response(500, request=REQUEST)
    error = map_llm_error(openai.APIStatusError("szerver hiba", response=response, body=None))
    assert isinstance(error, ModelCallError)


# --- gráf-viselkedés ---


def test_graf_kerdese_valaszol_forrasokkal(tmp_path):
    pipeline = RagGraph(_graph(tmp_path))
    assert isinstance(pipeline, RagPipeline)
    result = pipeline.answer("1. § A próbaidő egy hónap, indokolással három.")
    assert result.answer == "Kontextusalapu valasz."
    assert result.sources, "a forráslista a chunk-metaadatokból épül"
    assert result.sources[0].document == "tv"


def test_no_relevant_documents_propagal_modellhivas_nelkul(tmp_path):
    pipeline = RagGraph(_graph(tmp_path, max_distance=0.3))
    with pytest.raises(NoRelevantDocuments):
        pipeline.answer("kvantummechanika fekete lyuk entanglement")


def test_llm_kapcsolati_hiba_model_call_errorra_mappelesi(tmp_path):
    pipeline = RagGraph(_graph(tmp_path, llm=ConnectionFailChat()))
    with pytest.raises(ModelCallError):
        pipeline.answer("1. § A próbaidő egy hónap, indokolással három.")


def test_llm_timeout_model_timeout_errorra_mappelesi(tmp_path):
    pipeline = RagGraph(_graph(tmp_path, llm=TimeoutFailChat()))
    with pytest.raises(ModelTimeoutError):
        pipeline.answer("1. § A próbaidő egy hónap, indokolással három.")


def test_ures_valasz_model_call_error(tmp_path):
    """A kimeneti keret a thinking tartalmára fogyhat el: üres content = modellhiba."""
    pipeline = RagGraph(_graph(tmp_path, llm=FakeListChatModel(responses=[""])))
    with pytest.raises(ModelCallError):
        pipeline.answer("1. § A próbaidő egy hónap, indokolással három.")


# --- forrásdedup (D4: (document, section) páron, sorrendtartással) ---


def test_forras_dedup_azonos_szakaszbol_egyszer():
    def doc(i, document="tv.md", section="62. §"):
        return Document(
            page_content=f"szoveg {i}", metadata={"document": document, "section": section}
        )

    chunks = [
        (doc(1), 0.1),
        (doc(2), 0.2),  # ugyanabból a (document, section) párból
        (doc(3, document="mas.md", section="3. §"), 0.3),
        (doc(4), 0.4),  # harmadszorra ugyanaz a tv.md/62. §
    ]
    sources = _dedupe_sources(chunks)
    assert [(s.document, s.section) for s in sources] == [
        ("tv.md", "62. §"),
        ("mas.md", "3. §"),
    ]


def test_statusz_hiba_oka_a_logban_marad(tmp_path, caplog):
    """A szolgáltatói hiba részlete (pl. 429 insufficient balance) a szerver
    logjába kerül — a kliens csak a generikus 502-t látja (nincs szivárgás)."""
    import logging

    class StatusFailChat(BaseChatModel):
        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            response = httpx.Response(
                429, request=httpx.Request("POST", "http://teszt-lokal")
            )
            raise openai.APIStatusError(
                'Error code: 429 - {"error":"insufficient balance"}',
                response=response,
                body={"error": "insufficient balance"},
            )

        @property
        def _llm_type(self) -> str:
            return "fake-status-fail"

    pipeline = RagGraph(_graph(tmp_path, llm=StatusFailChat()))
    with caplog.at_level(logging.WARNING, logger="rag_api.rag.graph"):
        with pytest.raises(ModelCallError):
            pipeline.answer("1. § A próbaidő egy hónap, indokolással három.")
    assert "insufficient balance" in caplog.text
