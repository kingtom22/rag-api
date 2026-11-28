"""Integrációs tesztek: a teljes HTTP-verem, csak a pipeline cserélt.

A kiírás 6. szakaszának kötelező útjai — sikeres kérdésfeldolgozás, hibás
bemenet, üres találati lista, modellhiba és timeout — fizetős szolgáltatás,
valódi modell és hálózat nélkül: szkriptelt fake pipeline fut a valódi
routingon, validáción, hibakezelésen és szerializáción át.
"""

import pytest
from fastapi.testclient import TestClient

from rag_api.api.app import create_app
from rag_api.api.routes import get_pipeline
from rag_api.rag.pipeline import (
    ModelCallError,
    ModelTimeoutError,
    NoRelevantDocuments,
    RagAnswer,
    Source,
)


class ScriptedPipeline:
    """Fix viselkedésű helyettesítő: egy függvény a teljes szerződés."""

    def __init__(self, script):
        self.script = script
        self.calls: list[str] = []

    def answer(self, question: str) -> RagAnswer:
        self.calls.append(question)
        return self.script(question)


def client_with(pipeline) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_pipeline] = lambda: pipeline
    return TestClient(app, raise_server_exceptions=False)


def test_sikeres_kerdesfeldolgozas_forrasokkal():
    pipeline = ScriptedPipeline(
        lambda q: RagAnswer(
            answer="A próbaidő egy hónap, ami indokolással három hónapra bővíthető.",
            sources=[Source(document="2012_ev_I_Mt", section="62. §")],
        )
    )
    resp = client_with(pipeline).post("/ask", json={"question": "Mennyi a próbaidő?"})
    assert resp.status_code == 200
    body = resp.json()
    assert "próbaidő" in body["answer"]
    assert body["sources"] == [
        {"document": "2012_ev_I_Mt", "section": "62. §"}
    ]
    assert pipeline.calls == ["Mennyi a próbaidő?"]


def test_ures_forraslista_is_sikeres():
    pipeline = ScriptedPipeline(
        lambda q: RagAnswer(answer="Általános válasz forrás nélkül.", sources=[])
    )
    resp = client_with(pipeline).post("/ask", json={"question": "Mi a minimálbér?"})
    assert resp.status_code == 200
    assert resp.json()["sources"] == []


def test_hibas_bemenet_nem_erinti_a_pipeline_t():
    pipeline = ScriptedPipeline(
        lambda q: pytest.fail("érvénytelen bemenetnél nem szabadna meghívódni")
    )
    resp = client_with(pipeline).post("/ask", json={"question": ""})
    assert resp.status_code == 422
    assert resp.json()["code"] == "validation_error"


def test_ures_talalati_lista_404():
    pipeline = ScriptedPipeline(
        lambda q: (_ for _ in ()).throw(NoRelevantDocuments("nincs releváns részlet"))
    )
    resp = client_with(pipeline).post("/ask", json={"question": "Mi a csillagok száma?"})
    assert resp.status_code == 404
    body = resp.json()
    assert body["code"] == "no_relevant_documents"
    assert body["status"] == 404


def test_modellhiba_502():
    pipeline = ScriptedPipeline(
        lambda q: (_ for _ in ()).throw(ModelCallError("provider 500"))
    )
    resp = client_with(pipeline).post("/ask", json={"question": "Ki bonthatja fel?"})
    assert resp.status_code == 502
    body = resp.json()
    assert body["code"] == "model_upstream_error"
    assert "provider" not in resp.text  # a szolgáltatói részlet nem szivárog


def test_timeout_504():
    pipeline = ScriptedPipeline(
        lambda q: (_ for _ in ()).throw(ModelTimeoutError("30s letelt"))
    )
    resp = client_with(pipeline).post("/ask", json={"question": "Mi a szakszervezet?"})
    assert resp.status_code == 504
    assert resp.json()["code"] == "model_timeout"


def test_varatlan_hiba_500_generikus():
    pipeline = ScriptedPipeline(
        lambda q: (_ for _ in ()).throw(RuntimeError("titkos belső részlet"))
    )
    resp = client_with(pipeline).post("/ask", json={"question": "Mikor fizetünk?"})
    assert resp.status_code == 500
    body = resp.json()
    assert body["code"] == "internal_error"
    assert "titkos belső részlet" not in resp.text


def test_alapbekotes_stub_kulso_szolgaltatas_nelkul():
    # Nem cserélünk pipeline-t: a stub mód élőben is működik modell és index nélkül
    # (ask-api spec: „teljes működés külső szolgáltatás nélkül” — RAG_PIPELINE=stub).
    from rag_api.config import Settings

    resp = TestClient(create_app(Settings(pipeline_mode="stub"))).post(
        "/ask", json={"question": "Mennyi a próbaidő?"}
    )
    assert resp.status_code == 200
    assert "Stub" in resp.json()["answer"]


def test_health_valos_veremen():
    resp = TestClient(create_app()).get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
