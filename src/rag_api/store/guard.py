"""Induláskori index-konzisztencia-guard (design D8).

Az elavult index telepítési hiba, nem tranziens kérés-helyzet: nem illik a
502/504 upstream-hiba-szókincsbe, és kéréskori ellenőrzésnél a `/health` hazudna.
Ezért az indulás (a `rag-api serve` preflight) tagadja meg a szolgáltatást
a megoldást nevesítő üzenettel — pont a végpont-ellenőrzéssel egy családban.
"""

from __future__ import annotations

from rag_api.config import Settings
from rag_api.store.embeddings import embedding_identity
from rag_api.store.vector_store import new_client


class IndexNotReady(Exception):
    """Az index hiányzik vagy elavult; az alkalmazás nem indul el."""


def ensure_index_ready(settings: Settings) -> None:
    """Az index meglétét és modell-identitását ellenőrzi; eltérés esetén hiba."""
    expected = embedding_identity(settings)
    chroma_dir = settings.chroma_dir
    if not chroma_dir.is_dir():
        raise IndexNotReady(
            f"Nincs vektorindex a konfigurált könyvtárban: {chroma_dir}. "
            "Megoldás: futtasd a `rag-api index` parancsot."
        )
    client = new_client(chroma_dir)
    try:
        try:
            collection = client.get_collection(settings.collection_name)
        except Exception:  # a chroma több kivételtípuson jelzi a hiányzó collection-t
            raise IndexNotReady(
                f"Nincs vektorindex ({settings.collection_name}) a könyvtárban: "
                f"{chroma_dir}. Megoldás: futtasd a `rag-api index` parancsot."
            ) from None

        metadata = collection.metadata or {}
        stored_model = metadata.get("model")
        stored_dim = metadata.get("dim")
        if stored_model != expected:
            raise IndexNotReady(
                "Az index másképp készült, mint a konfiguráció:\n"
                f"  index:  {stored_model} (dim={stored_dim})\n"
                f"  config: {expected}\n"
                "Megoldás: futtasd a `rag-api index` parancsot."
            )
        if not isinstance(stored_dim, int) or stored_dim <= 0:
            raise IndexNotReady(
                f"Az index metaadata sérült (dim={stored_dim!r}). "
                "Megoldás: futtasd a `rag-api index` parancsot."
            )
    finally:
        client.close()
