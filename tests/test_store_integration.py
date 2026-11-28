"""Teljes offline lánc: markdown -> index -> guard -> visszakeresés (6.1).

Hálózat és valódi modell nélkül: fake embedding, tmp könyvtárak, a CLI-futás
útvonala (run_index) révén.
"""

import pytest

from rag_api.cli import run_index
from rag_api.config import Settings
from rag_api.store.guard import ensure_index_ready
from rag_api.store.retriever import retrieve
from rag_api.store.vector_store import build_store, new_client
from tests.fakes import FakeEmbeddings

CORPUS = {
    "mt.md": (
        "# Munka törvénykönyve\n\n## I. fejezet\n\n"
        "1. § E törvény célja a munkaviszonyból származó jogok "
        "rendeltetésszerű gyakorlásának előmozdítása.\n\n"
        "2. § A munkaviszony a felek megállapodása alapján jön létre.\n"
    ),
    "nyugdij.md": (
        "# Nyugdíjtörvény\n\n## fejezet\n\n"
        "1. § A nyugellátás jogosultságát a biztosítási idő határozza meg.\n"
    ),
}


def test_full_offline_chain(tmp_path, capsys):
    markdown = tmp_path / "md"
    markdown.mkdir()
    for name, text in CORPUS.items():
        (markdown / name).write_text(text, encoding="utf-8")
    settings = Settings(
        markdown_dir=markdown, chroma_dir=tmp_path / "chroma", collection_name="teszt"
    )

    # 1) indexelés a CLI útvonalán, fake embeddinggel
    assert run_index(settings, embeddings=FakeEmbeddings(dim=64)) == 0
    printed = capsys.readouterr().out
    assert "2 chunk" in printed and "dim=64" in printed

    # 2) a guard átengedi a friss indexet
    assert ensure_index_ready(settings) is None

    # 3) visszakeresés: releváns találat
    client = new_client(settings.chroma_dir)
    store = build_store(
        collection_name="teszt", embeddings=FakeEmbeddings(dim=64), client=client
    )
    scored = retrieve(
        store,
        question=(
            "1. § E törvény célja a munkaviszonyból származó jogok "
            "rendeltetésszerű gyakorlásának előmozdítása. "
            "2. § A munkaviszony a felek megállapodása alapján jön létre."
        ),
        top_k=4,
        max_distance=0.4,
    )
    assert scored[0][0].metadata["document"] == "mt"
    assert scored[0][0].metadata["section"]

    # 4) visszakeresés: korpuszon kívüli kérdés -> NoRelevantDocuments
    with pytest.raises(Exception, match="releváns dokumentum"):
        retrieve(
            store, question="fenntartható fejlődési célok listája", top_k=4,
            max_distance=0.05,
        )
    client.close()
