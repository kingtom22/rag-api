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
