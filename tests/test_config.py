"""Settings-tesztek: default értékek, env-felülírás, .env-betöltés."""

from pathlib import Path

from rag_api.config import Settings


def test_defaults(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # a tmp-ben nincs .env
    for name in ("SOURCE_DIR", "MARKDOWN_DIR", "API_HOST", "API_PORT", "ENGINE_TAG", "ENGINE_DIR"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings()
    assert settings.source_dir == Path("source")
    assert settings.markdown_dir == Path("data/markdown")
    assert settings.api_host == "127.0.0.1"
    assert settings.api_port == 8000
    assert settings.engine_tag == "b12816"
    assert settings.engine_dir == Path("tools/llama-cpp")


def test_engine_env_override(monkeypatch):
    monkeypatch.setenv("ENGINE_TAG", "b9999")
    monkeypatch.setenv("ENGINE_DIR", "C:/motor")
    settings = Settings()
    assert settings.engine_tag == "b9999"
    assert settings.engine_dir == Path("C:/motor")


def test_env_override(monkeypatch):
    monkeypatch.setenv("SOURCE_DIR", "C:/forras")
    monkeypatch.setenv("MARKDOWN_DIR", "C:/kimeno")
    monkeypatch.setenv("API_HOST", "0.0.0.0")
    monkeypatch.setenv("API_PORT", "9000")
    settings = Settings()
    assert settings.source_dir == Path("C:/forras")
    assert settings.markdown_dir == Path("C:/kimeno")
    assert settings.api_host == "0.0.0.0"
    assert settings.api_port == 9000


def test_dotenv_betoltes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SOURCE_DIR", raising=False)
    (tmp_path / ".env").write_text("SOURCE_DIR=mas_forras\n", encoding="utf-8")
    settings = Settings()
    assert settings.source_dir == Path("mas_forras")
