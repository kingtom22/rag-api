"""Chroma tároló tesztek: metadata körvisszaírás, cosine mérték, keresés."""

import pytest
from langchain_chroma import Chroma

from rag_api.store.vector_store import (
    COSINE_CONFIGURATION,
    build_store,
    new_client,
)
from tests.fakes import FakeEmbeddings


def test_metadata_roundtrip_and_search(tmp_path):
    client = new_client(tmp_path)
    store = build_store(
        collection_name="teszt",
        embeddings=FakeEmbeddings(dim=8),
        client=client,
        metadata={"model": "Qwen/m@1", "dim": 8},
    )
    store.add_texts(
        ["a munkaviszony létesítése", "nyugdíj jogosultság megállapítása"],
        metadatas=[
            {"document": "tv1", "section": "I. fejezet"},
            {"document": "tv2", "section": "II. fejezet"},
        ],
        ids=["1", "2"],
    )

    collection = client.get_collection("teszt")
    assert collection.metadata == {"model": "Qwen/m@1", "dim": 8}

    hits = store.similarity_search_with_score("a munkaviszony létesítése", k=2)
    doc, distance = hits[0]
    assert doc.metadata["document"] == "tv1"
    assert distance == pytest.approx(0.0, abs=1e-6)  # azonos szöveg -> ~0
    client.close()


def test_cosine_metric_is_explicit(tmp_path):
    # [1,0] vs [0,1]: cosine távolság 1.0, L2 távolság sqrt(2)~1.41 — a mérés dönt
    client = new_client(tmp_path)
    collection = client.get_or_create_collection(
        "metrika", configuration=COSINE_CONFIGURATION
    )
    collection.add(ids=["a", "b"], embeddings=[[1.0, 0.0], [0.0, 1.0]])
    result = collection.query(query_embeddings=[[1.0, 0.0]], n_results=2)
    distances = result["distances"][0]
    assert distances[0] == pytest.approx(0.0, abs=1e-6)
    assert distances[1] == pytest.approx(1.0, abs=1e-6)  # cosine, nem L2
    client.close()


def test_build_store_without_metadata_still_opens_existing(tmp_path):
    client = new_client(tmp_path)
    store = build_store(
        collection_name="ujra", embeddings=FakeEmbeddings(dim=4), client=client
    )
    store.add_texts(["szöveg"], ids=["1"])
    reopened = Chroma(
        collection_name="ujra",
        embedding_function=FakeEmbeddings(dim=4),
        client=new_client(tmp_path),
        collection_configuration=COSINE_CONFIGURATION,
    )
    assert reopened.similarity_search("szöveg", k=1)[0].page_content == "szöveg"
    client.close()
