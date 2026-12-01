"""Chunkezelés tesztek: metaadat, üres-section szűrés, determinizmus."""

from pathlib import Path

import pytest

from rag_api.store.chunking import ChunkingError, chunk_markdown

FIXTURE = """# 2012. évi I. törvény a munka törvénykönyvéről

## ELSŐ RÉSZ

### I. fejezet

#### 1. A törvény célja

1. § E törvény célja a munkaviszonyból származó jogok és kötelezettségek rendeltetésszerű gyakorlásának, illetve teljesítésének előmozdítása.

2. § E törvény hatálya a Magyarország területén végzett munkavégzésre irányuló jogviszonyra vonatkozik.

#### 2. Hatály

3. § Ez a fejezet külön rövid szöveg.

## MÁSODIK RÉSZ

"""

# fejezetcím + következő címsor: nincs szövege -> kimarad
FIXTURE += "### Önálló üres fejezet\n\n#### Következő téma\n\n4. § Ez már valódi tartalom.\n"


def test_chunk_metadata_carries_document_and_section(tmp_path: Path):
    (tmp_path / "2012_ev_I_Mt.md").write_text(FIXTURE, encoding="utf-8")
    chunks = chunk_markdown(tmp_path)

    assert chunks, "legalább egy chunk keletkezik"
    for chunk in chunks:
        assert chunk.metadata["document"] == "2012_ev_I_Mt"
        assert chunk.metadata["section"], "minden chunken ott a címsor-út"
    sections = " | ".join(c.metadata["section"] for c in chunks)
    assert "2012. évi I. törvény" in sections
    assert "I. fejezet" in sections


def test_quasi_empty_sections_are_skipped(tmp_path: Path):
    (tmp_path / "tv.md").write_text(FIXTURE, encoding="utf-8")
    chunks = chunk_markdown(tmp_path)

    texts = [c.page_content for c in chunks]
    # az 'Önálló üres fejezet' cím nem chunk önmagában
    assert not any(t.strip() == "### Önálló üres fejezet" for t in texts)
    # de a 4. § tartalma megvan, a saját címsor-útjával
    assert any("4. §" in t for t in texts)


def test_chunking_is_deterministic(tmp_path: Path):
    (tmp_path / "tv.md").write_text(FIXTURE, encoding="utf-8")
    first = chunk_markdown(tmp_path)
    second = chunk_markdown(tmp_path)

    assert [(c.page_content, c.metadata) for c in first] == [
        (c.page_content, c.metadata) for c in second
    ]


def test_missing_or_empty_corpus_is_named(tmp_path: Path):
    with pytest.raises(ChunkingError, match="Nincsenek markdown"):
        chunk_markdown(tmp_path / "nincs_ilyen")
    (tmp_path / "csak_jegy.png").write_text("x", encoding="utf-8")
    with pytest.raises(ChunkingError, match="Nincsenek markdown"):
        chunk_markdown(tmp_path)


def test_size_cap_respected(tmp_path: Path):
    long_paragraph = (
        "9. § " + ("A munkaviszony tartalmát a felek határozzák meg. " * 300)
    )
    (tmp_path / "hosszu.md").write_text(
        f"# törvény\n\n## fejezet\n\n{long_paragraph}\n", encoding="utf-8"
    )
    chunks = chunk_markdown(tmp_path)
    assert len(chunks) > 1
    assert all(len(c.page_content) <= 1200 for c in chunks)


def test_jegyzetfajlok_kimaradnak_a_korpuszbol(tmp_path: Path):
    (tmp_path / "2012_ev_I_Mt.md").write_text(FIXTURE, encoding="utf-8")
    (tmp_path / "HUMANS.md").write_text("# Személyes jegyzet\n\nne ez legyen az index", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("# Agent jegyzet", encoding="utf-8")

    chunks = chunk_markdown(tmp_path)

    stems = {c.metadata["document"] for c in chunks}
    assert stems == {"2012_ev_I_Mt"}, "csak a jogszabály-md-ből készül chunk"


def test_csak_jegyzetfajlbol_nincs_index(tmp_path: Path):
    (tmp_path / "AGENTS.md").write_text("# jegyzet", encoding="utf-8")

    with pytest.raises(ChunkingError):
        chunk_markdown(tmp_path)
