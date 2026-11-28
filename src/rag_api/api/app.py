"""App-factory: az alkalmazás egyetlen felépítési pontja.

A `Settings` dönti el, mi kerül bekötésre: `pipeline_mode=rag` esetén a valódi
RAG-gráf (guard + Chroma + retriever + ChatOpenAI), `stub` esetén a helyettesítő
komponens. Az API-réteg többi része mindkét módban azonos.
"""

from fastapi import FastAPI

from rag_api.api.errors import register_error_handlers
from rag_api.api.routes import ask, health
from rag_api.config import Settings
from rag_api.rag.pipeline import build_default_pipeline


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(
        title="rag-api",
        description=(
            "RAG-komponenst használó backendalkalmazás — magyar munkajogi "
            "korpusz kérdés-válasz rendszer."
        ),
        version="0.1.0",
    )
    app.state.pipeline = build_default_pipeline(settings)
    register_error_handlers(app)
    app.get("/health", tags=["meta"])(health)
    app.post("/ask", tags=["ask"])(ask)
    return app


app = create_app()
