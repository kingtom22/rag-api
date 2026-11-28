"""Embedding-szeam: a LangChain `OpenAIEmbeddings` factory-án át (D4 módosítás).

A llama-server `/v1` alapú és a felhős OpenAI-kompatibilis végpont ugyanazt a
factoryt használja — a módváltás kizárólag konfiguráció. Fontos a base URL
szemantika: a `/v1` a base része, az SDK ehhez fűzi az `/embeddings` útvonalat.
A modellnév a pinált GGUF fájl neve — a llama-server nem értelmezi, de a napló
önazonosító marad. A `check_embedding_ctx_length=False` kikapcsolja a tiktoken
alapú határellenőrzést (a tokenizálás a szerver dolga).
"""

from __future__ import annotations

from pathlib import Path

import httpx
from langchain_openai import OpenAIEmbeddings

from rag_api.config import Settings

EMBED_TIMEOUT = 600.0  # lokális hardveren egy batch is perces lehet
EMBED_BATCH = 16       # az indexelő ekkora szeletekben küldi a szövegeket


def build_embeddings(
    settings: Settings, *, http_client: httpx.Client | None = None
) -> OpenAIEmbeddings:
    """Settings szerinti embedding-kliens: lokális és felhős mód ugyanez.

    A http_client csak teszteknek (MockTransport); élesben None, az SDK
    saját kapcsolatkezelését használja.
    """
    return OpenAIEmbeddings(
        model=Path(settings.embedding_model_file).stem,
        base_url=settings.embedding_endpoint,
        api_key=settings.api_key or "not-needed-for-local-server",
        timeout=EMBED_TIMEOUT,
        check_embedding_ctx_length=False,
        http_client=http_client,
    )


def embedding_identity(settings: Settings) -> str:
    """A modell-identitás sztringje: az elavult index felismerésének alapja."""
    return f"{settings.embedding_model_repo}/{settings.embedding_model_file}@{settings.embedding_model_revision}"
