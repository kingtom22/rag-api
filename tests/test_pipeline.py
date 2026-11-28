"""StubPipeline egységtesztek: determinizmus és helyettesítő-jelzés."""

from rag_api.rag.pipeline import (
    ModelCallError,
    ModelTimeoutError,
    NoRelevantDocuments,
    RagPipeline,
    StubPipeline,
)


def test_stub_determinisztikus():
    pipeline = StubPipeline()
    first = pipeline.answer("Mennyi a próbaidő?")
    second = pipeline.answer("Mennyi a próbaidő?")
    assert first == second


def test_stub_valasza_jelzi_hogy_helyettesito():
    result = StubPipeline().answer("Mi a munkaidő-keret?")
    assert "Stub" in result.answer
    assert result.sources, "a stub a forráslistát is kitölti"


def test_stub_teljesiti_a_protokollt():
    # strukturális típusellenőrzés: a stub illeszkedik a RagPipeline-ra
    assert isinstance(StubPipeline(), RagPipeline)


def test_tartomany_hibak_leteznek():
    # a protokoll szerződésének hibái importálhatók és emelhetők
    for error_class in (NoRelevantDocuments, ModelCallError, ModelTimeoutError):
        assert issubclass(error_class, Exception)
        assert error_class("hiba")


# --- build_default_pipeline módváltás (add-rag-graph 2.5) ---


def test_build_default_stub_modban_stubot_ad():
    from rag_api.config import Settings
    from rag_api.rag.pipeline import build_default_pipeline

    pipeline = build_default_pipeline(Settings(pipeline_mode="stub"))
    assert isinstance(pipeline, StubPipeline)


def test_build_default_stub_modban_naplozza_a_modot(caplog):
    import logging

    from rag_api.config import Settings
    from rag_api.rag.pipeline import build_default_pipeline

    with caplog.at_level(logging.INFO, logger="rag_api.rag.pipeline"):
        build_default_pipeline(Settings(pipeline_mode="stub"))
    assert "Válaszgeneráló mód: stub" in caplog.text


def test_build_default_rag_modban_valodi_grafot_ad(tmp_path):
    from langchain_chroma import Chroma

    from rag_api.config import Settings
    from rag_api.rag.graph import RagGraph
    from rag_api.rag.pipeline import build_default_pipeline
    from rag_api.store.indexing import build_index
    from tests.fakes import FakeEmbeddings

    markdown = tmp_path / "md"
    markdown.mkdir()
    (markdown / "tv.md").write_text(
        "# tv\n\n## fejezet\n\n1. § A próbaidő egy hónap.\n", encoding="utf-8"
    )
    settings = Settings(
        markdown_dir=markdown,
        chroma_dir=tmp_path / "chroma",
        collection_name="teszt",
        pipeline_mode="rag",
        llm_model="fake-modell",
    )
    build_index(settings, FakeEmbeddings())
    # a valódi bekötés a lemezen lévő indexszel épül; a ChatOpenAI példányosítás
    # offline — hálózati hívást a teszt nem indít
    pipeline = build_default_pipeline(settings)
    assert isinstance(pipeline, RagGraph)
