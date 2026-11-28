"""Teljes-újraépítéses indexelés (`rag-api index`) — design D2.

A régi index tartalma csak az ÚJ teljes felépülése után kerül cserére: az
új collection egy `.building` munkakönyvtárban készül el, és csak a sikeres,
számba vett feltöltés után váltódik a helyére. Megszakadt futás esetén a régi
index marad (feltétlenül nem részleges), a félkész munkakönyvtár a következő
futás elején törlődik.
"""

from __future__ import annotations

import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

import openai
from langchain_core.embeddings import Embeddings

from rag_api.config import Settings
from rag_api.store.chunking import chunk_markdown
from rag_api.store.embeddings import EMBED_BATCH, embedding_identity
from rag_api.store.vector_store import build_store, new_client


class IndexBuildError(Exception):
    """Az index felépítése vagy a csere nem sikerült; a régi index érintetlen."""


def _embedding_index_error(error: Exception) -> IndexBuildError:
    """Az openai kivételcsalád érthető üzenetté alakítása (időtúllépés előre!)."""
    if isinstance(error, openai.APITimeoutError):
        return IndexBuildError(
            "Az embedding-végpont nem válaszolt határidőn belül "
            "(időtúllépés). Ellenőrizd, hogy fut-e a llama-server."
        )
    if isinstance(error, openai.APIConnectionError):
        return IndexBuildError(
            f"Az embedding-végpont nem elérhető: {error}. "
            "Ellenőrizd az EMBEDDING_ENDPOINT beállítást."
        )
    return IndexBuildError(f"Az embedding-végpont hibát adott: {error}")


@dataclass(frozen=True)
class IndexResult:
    collection_name: str
    persist_directory: Path
    identity: str
    dim: int
    chunk_count: int


def _building_dir(chroma_dir: Path) -> Path:
    return chroma_dir.parent / (chroma_dir.name + ".building")


def build_index(settings: Settings, embeddings: Embeddings) -> IndexResult:
    """Teljes rebuild: régi index cseréje az újonnan építettre, vagy hiba."""
    chunks = chunk_markdown(settings.markdown_dir)
    identity = embedding_identity(settings)
    try:
        dim = len(embeddings.embed_query(chunks[0].page_content))
    except openai.APITimeoutError as error:
        raise _embedding_index_error(error) from None
    except openai.APIConnectionError as error:
        raise _embedding_index_error(error) from None
    except openai.APIStatusError as error:
        raise _embedding_index_error(error) from None

    chroma_dir = settings.chroma_dir
    building = _building_dir(chroma_dir)
    if building.exists():
        shutil.rmtree(building)  # egy korábbi megszakadt futás maradványa
    chroma_dir.parent.mkdir(parents=True, exist_ok=True)

    client = new_client(building)
    try:
        store = build_store(
            collection_name=settings.collection_name,
            embeddings=embeddings,
            client=client,
            metadata={"model": identity, "dim": dim},
        )
        try:
            # az embed_documents az EF belső batchelése nélkül is kicsi lépésben fut:
            # ekkora szeletekben küldjük, hogy egy kérés sose legyen óriás
            for start in range(0, len(chunks), EMBED_BATCH):
                slice_chunks = chunks[start : start + EMBED_BATCH]
                store.add_texts(
                    [chunk.page_content for chunk in slice_chunks],
                    metadatas=[
                        {"document": chunk.metadata["document"], "section": chunk.metadata["section"]}
                        for chunk in slice_chunks
                    ],
                    ids=[str(uuid.uuid4()) for _ in slice_chunks],
                )
        except openai.APITimeoutError as error:
            raise _embedding_index_error(error) from None
        except openai.APIConnectionError as error:
            raise _embedding_index_error(error) from None
        except openai.APIStatusError as error:
            raise _embedding_index_error(error) from None
        stored = client.get_collection(settings.collection_name).count()
        if stored != len(chunks):
            raise IndexBuildError(
                f"Az feltöltés száma nem egyezik ({stored} != {len(chunks)}); "
                "a régi index érintetlen maradt."
            )
    finally:
        client.close()  # Windows: a sqlite-kapcsolat nélkül nem cserélhető a mappa

    if chroma_dir.exists():
        shutil.rmtree(chroma_dir)
    try:
        building.rename(chroma_dir)
    except OSError as error:
        raise IndexBuildError(
            f"Az új index nem cserélhető a helyére ({error}); "
            f"a teljes, kész index itt maradt: {building}"
        ) from None

    return IndexResult(
        collection_name=settings.collection_name,
        persist_directory=chroma_dir,
        identity=identity,
        dim=dim,
        chunk_count=len(chunks),
    )
