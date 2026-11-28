"""Indexelés tesztek: teljes rebuild, csere-atomitás, korpusz-hibák (offline)."""

import openai
import pytest

import httpx

from rag_api.config import Settings
from rag_api.store.embeddings import embedding_identity
from rag_api.store.indexing import IndexBuildError, build_index
from rag_api.store.vector_store import new_client
from tests.fakes import FakeEmbeddings

CORPUS_A = {
    "tv.md": "# tv\n\n## I. fejezet\n\n1. § Első szabály a munkaviszonyról.\n\n2. § Második szabály a bérezésről.\n",
    "mas.md": "# másik\n\n## fejezet\n\n3. § Harmadik szabály a szabadidőről.\n",
}
CORPUS_B = {"kevesebb.md": "# kevesebb\n\n## fejezet\n\n1. § Egy szabály.\n"}


def _settings(tmp_path, corpus):
    markdown = tmp_path / "md"
    markdown.mkdir()
    for name, text in corpus.items():
        (markdown / name).write_text(text, encoding="utf-8")
    return Settings(
        markdown_dir=markdown, chroma_dir=tmp_path / "chroma", collection_name="teszt"
    )


def test_index_rebuild_success(tmp_path):
    settings = _settings(tmp_path, CORPUS_A)
    result = build_index(settings, FakeEmbeddings())

    assert result.chunk_count == 2  # a rövid §-ok bekezdés-határon összevonódnak
    assert result.dim == 8
    assert result.identity == embedding_identity(settings)
    assert settings.chroma_dir.is_dir() and not (tmp_path / "chroma.building").exists()
    client = new_client(settings.chroma_dir)
    collection = client.get_collection("teszt")
    assert collection.count() == 2
    assert collection.metadata["model"] == result.identity
    assert collection.metadata["dim"] == 8
    client.close()


def test_repeated_rebuild_replaces_content(tmp_path):
    settings = _settings(tmp_path, CORPUS_A)
    first = build_index(settings, FakeEmbeddings())
    second_settings = Settings(
        markdown_dir=settings.markdown_dir,
        chroma_dir=settings.chroma_dir,
        collection_name="teszt",
    )
    (settings.markdown_dir / "tv.md").unlink()
    (settings.markdown_dir / "mas.md").unlink()
    for name, text in CORPUS_B.items():
        (settings.markdown_dir / name).write_text(text, encoding="utf-8")

    second = build_index(second_settings, FakeEmbeddings())

    assert first.chunk_count == 2 and second.chunk_count == 1
    client = new_client(settings.chroma_dir)
    assert client.get_collection("teszt").count() == 1  # nincs elavult maradvány
    client.close()


def test_broken_embedder_leaves_old_index_intact(tmp_path):
    settings = _settings(tmp_path, CORPUS_A)
    build_index(settings, FakeEmbeddings())

    class Broken:
        def embed_query(self, text):
            raise openai.APIConnectionError(request=httpx.Request("POST", "http://127.0.0.1:1/embeddings"))

        def embed_documents(self, texts):
            raise openai.APIConnectionError(request=httpx.Request("POST", "http://127.0.0.1:1/embeddings"))

    with pytest.raises(IndexBuildError, match="nem elérhető"):
        build_index(settings, Broken())

    # a régi index használható maradt, részleges állapot nélkül
    client = new_client(settings.chroma_dir)
    assert client.get_collection("teszt").count() == 2
    client.close()
    assert not (tmp_path / "chroma.building").exists()


def test_missing_corpus_is_named(tmp_path):
    settings = Settings(
        markdown_dir=tmp_path / "ures", chroma_dir=tmp_path / "chroma", collection_name="t"
    )
    with pytest.raises(Exception, match="Nincsenek markdown"):
        build_index(settings, FakeEmbeddings())
    assert not settings.chroma_dir.exists()
