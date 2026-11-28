"""Küszöbbel szűrt visszakeresés (a spec: politikai A — egyenkénti szűrés).

A Chroma távolságot ad (kisebb = jobb, 0 = azonos szöveg): csak a
`retrieval_max_distance` alatt maradó jelölt jut tovább; ha egy sem, akkor
`NoRelevantDocuments` — ugyanaz a tartományhiba, amit az API-réteg 404-re
képez le (ask-api), így a HTTP-viselkedés változatlan marad. Az embedding
hívás tranziens hibái a pipeline szerződés szerinti tartományhibákká
képeződnek le (502/504).
"""

from __future__ import annotations

import logging

import openai
from langchain_chroma import Chroma
from langchain_core.documents import Document

from rag_api.rag.pipeline import ModelCallError, ModelTimeoutError, NoRelevantDocuments

logger = logging.getLogger(__name__)


def retrieve(
    store: Chroma, *, question: str, top_k: int, max_distance: float
) -> list[tuple[Document, float]]:
    """Top-k jelölt távolság szerint rendezve, egyenként küszöbölve."""
    try:
        hits = store.similarity_search_with_score(query=question, k=top_k)
    except openai.APITimeoutError as error:
        # az eredeti hiba részlete a szerver logjába kerül; a kliens generikus választ kap
        logger.error("embedding hívás időtúllépés: %s", error)
        raise ModelTimeoutError(
            "Az embedding-végpont nem válaszolt határidőn belül (időtúllépés)."
        ) from None
    except openai.APIConnectionError as error:
        logger.error("embedding végpont nem elérhető: %s", error)
        raise ModelCallError("Az embedding-végpont nem elérhető.") from None
    except openai.APIStatusError as error:
        logger.error("embedding végpont hiba: %s", error)
        raise ModelCallError("Az embedding-végpont hibát adott.") from None
    logger.debug(
        "visszakeresés: %s (küszöb=%s)",
        [(doc.metadata.get("document"), round(distance, 3)) for doc, distance in hits],
        max_distance,
    )
    scored = [(doc, distance) for doc, distance in hits if distance <= max_distance]
    if not scored:
        raise NoRelevantDocuments(
            f"Egy jelölt sem teljesítette a küszöböt ({max_distance}); "
            "nincs releváns dokumentum a korpuszban."
        )
    return scored
