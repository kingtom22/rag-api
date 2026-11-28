"""Embedding-szeam tesztek: OpenAIEmbeddings factory, módváltás, fake."""

import httpx
import openai
import pytest
from langchain_openai import OpenAIEmbeddings

from rag_api.config import Settings
from rag_api.store.embeddings import build_embeddings
from tests.fakes import FakeEmbeddings


def _factory(handler, endpoint="http://127.0.0.1:8081/v1", api_key="titok"):
    return build_embeddings(
        Settings(embedding_endpoint=endpoint, api_key=api_key),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_openai_embeddings_success_and_request_shape():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        seen["json"] = request.read()
        return httpx.Response(
            200,
            json={"data": [
                {"index": 0, "embedding": [1.0, 2.0]},
                {"index": 1, "embedding": [3.0, 4.0]},
            ]},
        )

    client = _factory(handler)
    vectors = client.embed_documents(["első", "második"])

    assert vectors == [[1.0, 2.0], [3.0, 4.0]]
    assert seen["url"].endswith("/embeddings")
    assert seen["auth"] == "Bearer titok"
    assert b'"input"' in seen["json"] and "első".encode() in seen["json"]
    assert client.embed_query("kérdés") == [1.0, 2.0]


def test_openai_embeddings_network_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("nem érhető el")

    client = _factory(handler)
    with pytest.raises(openai.APIConnectionError):
        client.embed_query("kérdés")


def test_openai_embeddings_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("túllépte a határidőt")

    client = _factory(handler)
    with pytest.raises(openai.APITimeoutError):
        client.embed_query("kérdés")


def test_openai_embeddings_http_error():
    client = _factory(
        lambda request: httpx.Response(500, json={"error": {"message": "x"}})
    )
    with pytest.raises(openai.APIStatusError):
        client.embed_query("kérdés")


def test_fake_deterministic_and_constant_dim():
    fake = FakeEmbeddings(dim=8)
    assert fake.embed_query("a munkaviszony létesítése") == fake.embed_query(
        "a munkaviszony létesítése"
    )
    assert len(fake.embed_query("szöveg")) == 8
    assert len(fake.embed_documents(["a", "b"])) == 2
    # szó-átfedés -> hasonló vektor; teljesen más szöveg -> messze
    close = fake.embed_query("a munkaviszony létesítése")
    other = fake.embed_query("kenyérsütés recepthez való hozzávalók")
    dot = sum(a * b for a, b in zip(close, other))
    assert dot < 0.5


def test_mode_switch_by_config_only():
    local = build_embeddings(Settings(embedding_endpoint="http://127.0.0.1:8081/v1"))
    cloud = build_embeddings(
        Settings(
            embedding_endpoint="https://api.pelda.hu/v1",
            api_key="kulcs",
        )
    )
    assert isinstance(local, OpenAIEmbeddings)
    assert isinstance(cloud, OpenAIEmbeddings)  # ugyanaz a factory, más konfig
    assert local.openai_api_base == "http://127.0.0.1:8081/v1"
    assert cloud.openai_api_base == "https://api.pelda.hu/v1"
    assert local.check_embedding_ctx_length is False  # tiktoken ellenőrzés nincs
    assert "Qwen3-Embedding" in local.model  # a pinált fájl neve a modellnév
