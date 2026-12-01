"""Környezeti változókból és opcionális `.env` fájlból olvasott beállítások."""

from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """A `rag-api` beállításai.

    Forrás: környezeti változók, opcionálisan a munkakönyvtárban lévő `.env`
    fájlból (lásd `.env.example`). Későbbi szakaszok (chunk, index, LLM) új
    mezőkkel bővítik.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,  # a RAG_PIPELINE alias mellett mezőnévvel is állítható
    )

    source_dir: Path = Path("source")
    markdown_dir: Path = Path("data/markdown")
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    # A lokális modellmotor (llama.cpp) rögzített release tagje — reprodukálhatóság.
    engine_tag: str = "b12816"
    engine_dir: Path = Path("tools/llama-cpp")
    # GGUF modellfájl pin-ek (Hugging Face) — reprodukálhatóság, mint az ENGINE_TAG.
    models_dir: Path = Path("tools/models")
    embedding_model_repo: str = "Qwen/Qwen3-Embedding-0.6B-GGUF"
    embedding_model_file: str = "Qwen3-Embedding-0.6B-Q8_0.gguf"
    embedding_model_revision: str = "370f27d7550e0def9b39c1f16d3fbaa13aa67728"
    # A válaszgeneráló LLM GGUF pin-je (rag-api model download llm) —
    # ggml-org konverzió (a llama.cpp csapaté); lásd add-local-llm-mode design D1.
    llm_model_repo: str = "ggml-org/Qwen3.5-4B-GGUF"
    llm_model_file: str = "Qwen3.5-4B-Q4_K_M.gguf"
    llm_model_revision: str = "8d43d974efc48399cb58957ad49c8b26bf5a109c"
    # A lokális LLM kapcsolója: a `model download` defaultját, a modell-név
    # defaultját és a serve preflightot befolyásolja. Default false: a fejlesztés
    # felhős LLM-mel történt (lásd .env.example), a lokális mód az ingyenes alternatíva.
    use_local_llm: bool = False
    # Modell-végpontok (a `rag-api serve` preflight ellenőrzi őket).
    # Az OpenAI-kompatibilis alap: a llama-servernél a /v1/embeddings adja
    # a {"data": [...]} formátumot (a sima /embeddings csupasz tömböt ad).
    embedding_endpoint: str = "http://127.0.0.1:8081/v1"
    llm_endpoint: str = "http://127.0.0.1:8082/v1"
    # Titok: szándékosan default nélkül; üres = nincs beállítva.
    api_key: str = ""
    # Vektortár (Chroma, embedded mód) és visszakeresés.
    chroma_dir: Path = Path("data/chroma")
    collection_name: str = "jogszabalyok"
    # Hány chunk megy a promptba és mi számít relevánsnak (cosine távolság,
    # kisebb = jobb). Kalibrált érték: a korpuszon belüli kérdések legjobb
    # távolsága 0.32-0.58, a korpuszon kívülieké 0.62-0.75 (lásd README).
    retrieval_top_k: int = 4
    retrieval_max_distance: float = 0.6
    # Válaszgenerálás (LangGraph-gráf, OpenAI-kompatibilis chat-végpont).
    # Mód: "rag" (valódi gráf) vagy "stub" (modell nélküli helyettesítő —
    # offline demó/teszt; lásd ask-api: teljes működés külső szolgáltatás nélkül).
    pipeline_mode: Literal["stub", "rag"] = Field(
        default="rag",
        validation_alias=AliasChoices("RAG_PIPELINE", "PIPELINE_MODE"),
    )
    # A chat-modell azonosítója a végponton; üresen a `serve` rag módban nem indul.
    llm_model: str = ""
    # A chat-hívás határideje másodpercben (a GLM kötelező thinking módja miatt
    # nagylelkű; mért válaszidő 2,3–3,7 s — lásd add-rag-graph design).
    llm_timeout: float = 60.0

    @model_validator(mode="after")
    def _default_llm_model_from_local_pin(self) -> "Settings":
        """Lokális LLM mellett az üres modell-név a pinált fájl nevéből defaultol.

        A llama-server a chat `model` mezőt figyelmen kívül hagyja (a szerver
        azt a modellt szolgálja, amellyel indították), az SDK viszont megköveteli
        a mezőt — így a `serve` és a gráf konfiguráció nélkül is elindul.
        Felhős módban az üres név marad üres (a preflight ilyenkor nem indul).
        """
        if self.use_local_llm and not self.llm_model:
            self.llm_model = Path(self.llm_model_file).stem
        return self
