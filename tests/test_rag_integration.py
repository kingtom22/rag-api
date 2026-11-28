"""Teljes offline integrációs út: /ask a valódi RagGraph-pal, fake komponensekkel.

markdown → `rag-api index` út (fake embedding, tmp könyvtár) → /ask a valódi
routingon, validáción és hibakezelésen át: találatos kérdés 200 válasz
forrásokkal, küszöb feletti kérdés 404 no_relevant_documents, hibás
chat-modell 502 model_upstream_error — hálózat és valódi modell nélkül.
"""

import httpx
import openai
from fastapi.testclient import TestClient
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_chroma import Chroma

from rag_api.api.app import create_app
from rag_api.api.routes import get_pipeline
from rag_api.config import Settings
from rag_api.rag.graph import RagGraph, build_rag_graph
from rag_api.store.indexing import build_index
from rag_api.store.vector_store import new_client
from tests.fakes import FakeEmbeddings

CORPUS = {
    "tv.md": "# tv\n\n## I. fejezet\n\n1. § A próbaidő egy hónap, indokolással három hónapra bővíthető.\n\n2. § A munkabér teljesítményhez köthető.\n",
}


class ConnectionFailChat(BaseChatModel):
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise openai.APIConnectionError(
            request=httpx.Request("POST", "http://teszt-lokal")
        )

    @property
    def _llm_type(self) -> str:
        return "fake-connection-fail"


def _app(tmp_path):
    markdown = tmp_path / "md"
    markdown.mkdir()
    for name, text in CORPUS.items():
        (markdown / name).write_text(text, encoding="utf-8")
    settings = Settings(
        markdown_dir=markdown,
        chroma_dir=tmp_path / "chroma",
        collection_name="teszt",
        pipeline_mode="rag",
        llm_model="fake-modell",
    )
    build_index(settings, FakeEmbeddings())
    # az app-factory a valódi bekötést építi (guard + tároló; a ChatOpenAI
    # példányosítás offline), a chat-modell függőség-felülírással fake
    return settings, create_app(settings)


def _client_with_fake_llm(settings, app, llm):
    client = new_client(settings.chroma_dir)
    store = Chroma(
        client=client, collection_name="teszt", embedding_function=FakeEmbeddings()
    )
    graph = build_rag_graph(
        store=store,
        llm=llm,
        top_k=settings.retrieval_top_k,
        max_distance=settings.retrieval_max_distance,
    )
    app.dependency_overrides[get_pipeline] = lambda: RagGraph(graph)
    return TestClient(app, raise_server_exceptions=False)


def test_talalatos_kerdes_200_valasz_forrasokkal(tmp_path):
    settings, app = _app(tmp_path)
    client = _client_with_fake_llm(
        settings, app, FakeListChatModel(responses=["A próbaidő egy hónap."])
    )
    resp = client.post(
        "/ask",
        json={"question": "1. § A próbaidő egy hónap, indokolással három hónapra bővíthető."},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] == "A próbaidő egy hónap."
    assert body["sources"], "forráslista a chunk-metaadatokból"
    assert body["sources"][0]["document"] == "tv"
    assert body["sources"][0]["section"]


def test_kuszob_feletti_kerdes_404_no_relevant_documents(tmp_path):
    settings, app = _app(tmp_path)
    client = _client_with_fake_llm(settings, app, FakeListChatModel(responses=["x"]))
    resp = client.post(
        "/ask", json={"question": "kvantummechanika fekete lyuk entanglement"}
    )
    assert resp.status_code == 404
    body = resp.json()
    assert body["code"] == "no_relevant_documents"
    assert resp.headers["content-type"].startswith("application/problem+json")


def test_hibas_chat_modell_502_model_upstream_error(tmp_path):
    settings, app = _app(tmp_path)
    client = _client_with_fake_llm(settings, app, ConnectionFailChat())
    resp = client.post(
        "/ask",
        json={"question": "1. § A próbaidő egy hónap, indokolással három hónapra bővíthető."},
    )
    assert resp.status_code == 502
    body = resp.json()
    assert body["code"] == "model_upstream_error"
    assert "http://teszt-lokal" not in resp.text  # nem szivárog a részlet
