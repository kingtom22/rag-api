"""Induláskori index-guard tesztek: hiányzó, elavult és konzisztens index."""

import pytest

from rag_api.config import Settings
from rag_api.store.guard import IndexNotReady, ensure_index_ready
from rag_api.store.indexing import build_index
from tests.fakes import FakeEmbeddings


def _corpus(tmp_path):
    markdown = tmp_path / "md"
    markdown.mkdir()
    (markdown / "tv.md").write_text(
        "# tv\n\n## fejezet\n\n1. § Egy szabály a munkaviszonyról.\n",
        encoding="utf-8",
    )
    return Settings(
        markdown_dir=markdown, chroma_dir=tmp_path / "chroma", collection_name="teszt"
    )


def test_missing_index_names_remedy(tmp_path):
    settings = Settings(
        markdown_dir=tmp_path / "md",
        chroma_dir=tmp_path / "nincs_ilyen",
        collection_name="teszt",
    )
    with pytest.raises(IndexNotReady, match="rag-api index"):
        ensure_index_ready(settings)


def test_stale_model_identity_named_on_both_sides(tmp_path):
    settings = _corpus(tmp_path)
    build_index(settings, FakeEmbeddings())

    stale = Settings(
        markdown_dir=settings.markdown_dir,
        chroma_dir=settings.chroma_dir,
        collection_name="teszt",
        embedding_model_file="MasModell-Q8_0.gguf",
    )
    with pytest.raises(IndexNotReady) as info:
        ensure_index_ready(stale)
    message = str(info.value)
    assert "Qwen/Qwen3-Embedding-0.6B-GGUF" in message  # az indexben rögzített
    assert "MasModell-Q8_0.gguf" in message  # a konfiguráció által várt
    assert "rag-api index" in message  # a megoldás


def test_consistent_index_passes(tmp_path):
    settings = _corpus(tmp_path)
    build_index(settings, FakeEmbeddings())
    assert ensure_index_ready(settings) is None
