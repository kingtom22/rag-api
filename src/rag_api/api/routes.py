"""API-végpontok: POST /ask és GET /health."""

import logging

from fastapi import Depends, Request
from pydantic import BaseModel, Field, field_validator

from rag_api.rag.pipeline import RagAnswer, RagPipeline

logger = logging.getLogger(__name__)


class QuestionIn(BaseModel):
    """A kérdés-válasz kérés törzse."""

    question: str = Field(min_length=1, max_length=1000, description="A felhasználó kérdése")

    @field_validator("question")
    @classmethod
    def nem_csak_szokoz(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("a kérdés nem lehet üres vagy csak szóköz")
        return value.strip()


def get_pipeline(request: Request) -> RagPipeline:
    """Függőségi pont: az app-factory által bekötött válaszgeneráló komponens.

    Tesztek `app.dependency_overrides[get_pipeline]`-szal cserélik.
    """
    return request.app.state.pipeline


def ask(
    body: QuestionIn, pipeline: RagPipeline = Depends(get_pipeline)
) -> RagAnswer:
    logger.info("Kérdés érkezett (%d karakter)", len(body.question))
    return pipeline.answer(body.question)


def health() -> dict:
    return {"status": "ok"}
