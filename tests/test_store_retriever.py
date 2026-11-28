"""Retriever tesztek: a spec három forgatókönyve + DEBUG távolságnapló + hibaleképezés."""

import logging

import httpx
import openai
import pytest

from rag_api.rag.pipeline import (
    ModelCallError,
    ModelTimeoutError,
    NoRelevantDocuments,
)
from rag_api.store.retriever import retrieve
from rag_api.store.vector_store import build_store, new_client
from tests.fakes import FakeEmbeddings

DOCS = [
    ("1", "munkaviszony létesítése", "tv1", "I. fejezet"),
    ("2", "nyugdíj jogosultság", "tv2", "II. fejezet"),
    ("3", "szabadság kiadásának ideje", "tv1", "III. fejezet"),
]


@pytest.fixture()
def store(tmp_path):
    client = new_client(tmp_path)
    built = build_store(
        collection_name="teszt", embeddings=FakeEmbeddings(dim=16), client=client
    )
    built.add_texts(
        [text for _, text, _, _ in DOCS],
        metadatas=[{"document": d, "section": s} for _, _, d, s in DOCS],
        ids=[i for i, *_ in DOCS],
    )
    yield built
    client.close()


def test_passing_hits_sorted_and_filtered(store, caplog):
    caplog.set_level(logging.DEBUG, logger="rag_api.store.retriever")
    scored = retrieve(store, question="munkaviszony létesítése", top_k=4, max_distance=0.3)

    # csak a küszöböt teljesítő találat; a többi (idegen szöveg) kimaradt
    assert [doc.metadata["document"] for doc, _ in scored] == ["tv1"]
    assert scored[0][1] <= 0.3
    assert "visszakeresés" in caplog.text  # DEBUG távolságnapló
    assert "tv1" in caplog.text and str(round(scored[0][1], 1))[:2] in caplog.text


def test_no_hit_raises_domain_error(store):
    with pytest.raises(NoRelevantDocuments):
        retrieve(
            store,
            question="halászati engedélyezési eljárás",
            top_k=4,
            max_distance=0.05,
        )


def test_fewer_candidates_than_top_k_is_fine(store):
    scored = retrieve(store, question="munkaviszony létesítése", top_k=4, max_distance=2.0)
    assert len(scored) == len(DOCS)  # kevesebb jelölt, mint top-k: hibátlan
    distances = [distance for _, distance in scored]
    assert distances == sorted(distances)  # távolság szerint rendezve


def test_embedding_upstream_errors_map_to_pipeline_errors(tmp_path):
    """Az openai kivételcsalád a pipeline szerződés hibáivá képeződik (502/504)."""
    request = httpx.Request("POST", "http://127.0.0.1:1/embeddings")

    class Boom:
        def __init__(self, error):
            self.error = error

        def similarity_search_with_score(self, query, k):
            raise self.error

    with pytest.raises(ModelTimeoutError):  # 504
        retrieve(
            Boom(openai.APITimeoutError(request=request)),
            question="q", top_k=4, max_distance=0.6,
        )
    with pytest.raises(ModelCallError):  # 502
        retrieve(
            Boom(openai.APIConnectionError(request=request)),
            question="q", top_k=4, max_distance=0.6,
        )
