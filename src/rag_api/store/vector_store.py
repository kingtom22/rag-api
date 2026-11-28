"""Chroma tároló: cosine konfiguráció, modell-identitás metaadat, kliens-kezelés.

A tároló tudatosan "buta": a küszöbpolitika és a tartományhibák a retrieverben
élnek; ez a modul csak létrehoz, megnyit és lezár. A Chroma saját, alapértelmezett
ONNX embedding-modellje sosem aktiválódik — mindig a hívó ad saját `Embeddings`
implementációt. A telemetria kikapcsolt (take-home: nincs indokolt kimenő forgalom).
"""

from __future__ import annotations

from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

# A távolság-mérték tudatos választása: a küszöb (retrieval_max_distance)
# cosine-távolságban értendő (0 = azonos szöveg, 1 = ortogonális).
COSINE_CONFIGURATION = {"hnsw": {"space": "cosine"}}


def client_settings() -> ChromaSettings:
    """Chroma kliens-beállítás: telemetria ki, perzisztens mód."""
    return ChromaSettings(anonymized_telemetry=False, is_persistent=True)


def new_client(persist_directory: Path) -> chromadb.api.ClientAPI:
    """Új, perzisztens Chroma-kliens; hívó köteles lezárni (`close()`)."""
    return chromadb.PersistentClient(path=str(persist_directory), settings=client_settings())


def build_store(
    *,
    collection_name: str,
    embeddings: Embeddings,
    client: chromadb.api.ClientAPI,
    metadata: dict | None = None,
) -> Chroma:
    """LangChain `VectorStore` nézet a kliens felett; első íráskor létrehoz."""
    return Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,  # mindig a hívó sajátja — sosem a Chroma default
        client=client,
        collection_metadata=metadata,
        collection_configuration=COSINE_CONFIGURATION,
    )
