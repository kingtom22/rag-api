"""Végpont-tesztek az alap (stub) bekötéssel: /ask validáció és /health."""

from fastapi.testclient import TestClient

from rag_api.api.app import create_app
from rag_api.config import Settings


def client() -> TestClient:
    # A stub mód a ask-api „teljes működés külső szolgáltatás nélkül” forgatókönyve:
    # default (rag) módban a valódi gráf élne valódi végpontokkal.
    return TestClient(create_app(Settings(pipeline_mode="stub")), raise_server_exceptions=False)


def test_ask_sikeres_kerdes_stubbal():
    resp = client().post("/ask", json={"question": "Mennyi a próbaidő?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"]
    assert isinstance(body["sources"], list)
    assert body["sources"][0]["document"] == "stub"


def test_ask_ures_kerdes_422():
    resp = client().post("/ask", json={"question": ""})
    assert resp.status_code == 422
    assert resp.json()["code"] == "validation_error"


def test_ask_szokoz_kerdes_422():
    resp = client().post("/ask", json={"question": "   "})
    assert resp.status_code == 422
    assert resp.json()["code"] == "validation_error"


def test_ask_hianyzo_mezo_422():
    resp = client().post("/ask", json={})
    assert resp.status_code == 422
    assert resp.json()["code"] == "validation_error"


def test_health():
    resp = client().get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
