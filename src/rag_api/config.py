"""Környezeti változókból és opcionális `.env` fájlból olvasott beállítások."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """A `rag-api` beállításai.

    Forrás: környezeti változók, opcionálisan a munkakönyvtárban lévő `.env`
    fájlból (lásd `.env.example`). Későbbi szakaszok (chunk, index, LLM) új
    mezőkkel bővítik.
    """

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    source_dir: Path = Path("source")
    markdown_dir: Path = Path("data/markdown")
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    # A lokális modellmotor (llama.cpp) rögzített release tagje — reprodukálhatóság.
    engine_tag: str = "b12816"
    engine_dir: Path = Path("tools/llama-cpp")
