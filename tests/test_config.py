"""Settings-tesztek: default értékek, env-felülírás, .env-betöltés."""

from pathlib import Path

from rag_api.config import Settings


def test_defaults(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # a tmp-ben nincs .env
    for name in (
        "SOURCE_DIR", "MARKDOWN_DIR", "API_HOST", "API_PORT", "ENGINE_TAG", "ENGINE_DIR",
        "MODELS_DIR", "EMBEDDING_MODEL_REPO", "EMBEDDING_MODEL_FILE",
        "EMBEDDING_MODEL_REVISION", "USE_LOCAL_LLM", "EMBEDDING_ENDPOINT",
        "LLM_ENDPOINT", "API_KEY", "CHROMA_DIR", "COLLECTION_NAME",
        "RETRIEVAL_TOP_K", "RETRIEVAL_MAX_DISTANCE", "LLM_MODEL", "LLM_TIMEOUT", "RAG_PIPELINE",
    ):
        monkeypatch.delenv(name, raising=False)
    settings = Settings()
    assert settings.source_dir == Path("source")
    assert settings.markdown_dir == Path("data/markdown")
    assert settings.api_host == "127.0.0.1"
    assert settings.api_port == 8000
    assert settings.engine_tag == "b12816"
    assert settings.engine_dir == Path("tools/llama-cpp")
    assert settings.models_dir == Path("tools/models")
    assert settings.embedding_model_repo == "Qwen/Qwen3-Embedding-0.6B-GGUF"
    assert settings.embedding_model_file == "Qwen3-Embedding-0.6B-Q8_0.gguf"
    assert len(settings.embedding_model_revision) == 40  # HF commit sha
    assert settings.use_local_llm is False
    assert settings.embedding_endpoint == "http://127.0.0.1:8081/v1"
    assert settings.llm_endpoint == "http://127.0.0.1:8082/v1"
    assert settings.api_key == ""  # titok: nincs default értéke
    assert settings.chroma_dir == Path("data/chroma")
    assert settings.collection_name == "jogszabalyok"
    assert settings.retrieval_top_k == 4
    assert settings.retrieval_max_distance == 0.6
    assert settings.llm_endpoint == "http://127.0.0.1:8082/v1"
    assert settings.llm_model == ""
    assert settings.llm_timeout == 60.0
    assert settings.pipeline_mode == "rag"


def test_engine_env_override(monkeypatch):
    monkeypatch.setenv("ENGINE_TAG", "b9999")
    monkeypatch.setenv("ENGINE_DIR", "C:/motor")
    settings = Settings()
    assert settings.engine_tag == "b9999"
    assert settings.engine_dir == Path("C:/motor")


def test_model_env_override(monkeypatch):
    monkeypatch.setenv("MODELS_DIR", "C:/modellek")
    monkeypatch.setenv("USE_LOCAL_LLM", "true")
    monkeypatch.setenv("EMBEDDING_ENDPOINT", "http://127.0.0.1:9991")
    monkeypatch.setenv("LLM_ENDPOINT", "http://127.0.0.1:9992")
    monkeypatch.setenv("API_KEY", "titok")
    settings = Settings()
    assert settings.models_dir == Path("C:/modellek")
    assert settings.use_local_llm is True
    assert settings.embedding_endpoint == "http://127.0.0.1:9991"
    assert settings.llm_endpoint == "http://127.0.0.1:9992"
    assert settings.api_key == "titok"


def test_env_override(monkeypatch):
    monkeypatch.setenv("SOURCE_DIR", "C:/forras")
    monkeypatch.setenv("MARKDOWN_DIR", "C:/kimeno")
    monkeypatch.setenv("API_HOST", "0.0.0.0")
    monkeypatch.setenv("API_PORT", "9000")
    monkeypatch.setenv("CHROMA_DIR", "C:/vektorok")
    monkeypatch.setenv("COLLECTION_NAME", "mas_gyujtemeny")
    monkeypatch.setenv("RETRIEVAL_TOP_K", "6")
    monkeypatch.setenv("RETRIEVAL_MAX_DISTANCE", "0.7")
    monkeypatch.setenv("LLM_MODEL", "teszt-modell")
    monkeypatch.setenv("LLM_TIMEOUT", "90")
    monkeypatch.setenv("RAG_PIPELINE", "stub")
    settings = Settings()
    assert settings.source_dir == Path("C:/forras")
    assert settings.markdown_dir == Path("C:/kimeno")
    assert settings.api_host == "0.0.0.0"
    assert settings.api_port == 9000
    assert settings.chroma_dir == Path("C:/vektorok")
    assert settings.collection_name == "mas_gyujtemeny"
    assert settings.retrieval_top_k == 6
    assert settings.retrieval_max_distance == 0.7
    assert settings.llm_model == "teszt-modell"
    assert settings.llm_timeout == 90.0
    assert settings.pipeline_mode == "stub"


def test_valaszgeneralo_alapertekek(tmp_path, monkeypatch):
    """RAG-gráf beállítások defaultjai: rag mód, üres modellnév, 60 s határidő."""
    monkeypatch.chdir(tmp_path)  # ne töltse be a repó .env-jét
    for name in ("LLM_MODEL", "LLM_ENDPOINT", "LLM_TIMEOUT", "RAG_PIPELINE"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings()
    assert settings.pipeline_mode == "rag"
    assert settings.llm_model == ""
    assert settings.llm_timeout == 60.0
    assert settings.llm_endpoint == "http://127.0.0.1:8082/v1"


def test_dotenv_betoltes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SOURCE_DIR", raising=False)
    (tmp_path / ".env").write_text("SOURCE_DIR=mas_forras\n", encoding="utf-8")
    settings = Settings()
    assert settings.source_dir == Path("mas_forras")
