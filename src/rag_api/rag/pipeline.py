"""A válaszgeneráló varrat: protokoll, eredménymodellek és tartomány-hibák.

Az API réteg kizárólag ebben a modulban definiált szerződést ismeri. A valódi
RAG-gráf (későbbi change) ugyanezt a protokollt teljesíti majd; a hibák a
szerződés részei, hogy a HTTP-leképezés (api/errors.py) stabil maradjon.
"""

from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class Source(BaseModel):
    """A válaszban felhasznált dokumentumrészlet azonosítása."""

    document: str
    section: str | None = None


class RagAnswer(BaseModel):
    """Egy kérdésre adott válasz a felhasznált források azonosításával."""

    answer: str = Field(min_length=1)
    sources: list[Source] = Field(default_factory=list)


class RagPipelineError(Exception):
    """A válaszgenerálás tartományhibáinak őse."""


class NoRelevantDocuments(RagPipelineError):
    """A visszakeresés releváns dokumentumrészletet nem talált."""


class ModelCallError(RagPipelineError):
    """A modellhívás sikertelen (szolgáltatói hiba)."""


class ModelTimeoutError(RagPipelineError):
    """A modellhívás a konfigurált határidőn belül nem fejeződött be."""


@runtime_checkable
class RagPipeline(Protocol):
    """A kérdés-válasz folyamata: kérdés be, válasz + források ki.

    A hibák: NoRelevantDocuments, ModelCallError, ModelTimeoutError —
    a HTTP-leképezés az api/errors.py-ban történik.
    """

    def answer(self, question: str) -> RagAnswer: ...


class StubPipeline:
    """Bekötött helyettesítő: minden érvényes kérdésre determinisztikus válasz.

    A válasz maga jelzi, hogy helyettesítő — senki ne tévhyesse éles válasznak.
    A valódi RAG-gráf beültetéséig biztosítja a teljes HTTP-út működését.
    """

    def answer(self, question: str) -> RagAnswer:
        # A question a válaszban jelenik meg, hogy a determinizmus ellenőrizhető legyen.
        return RagAnswer(
            answer=(
                f"[Stub válasz — a valódi RAG-folyamat még nincs bekötve.] "
                f"A kérdés megérkezett: {question!r}"
            ),
            sources=[Source(document="stub", section=None)],
        )


def build_default_pipeline(settings: Any) -> RagPipeline:
    """Az app-factory belépési pontja: most a stub, később a Settings dönti el."""
    return StubPipeline()
