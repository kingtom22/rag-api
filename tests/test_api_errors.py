"""Hibaválasz-tesztek: RFC 9457 konformitás, szivárgásvédelem, naplózás."""

import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator

from rag_api.api.errors import register_error_handlers
from rag_api.rag.pipeline import (
    ModelCallError,
    ModelTimeoutError,
    NoRelevantDocuments,
)


class QuestionIn(BaseModel):
    question: str = Field(min_length=1)

    @field_validator("question")
    @classmethod
    def nem_csak_szokoz(cls, value):
        if not value.strip():
            raise ValueError("a kérdés nem lehet üres")
        return value


def make_app():
    app = FastAPI()
    register_error_handlers(app)

    @app.post("/ask")
    async def ask(body: QuestionIn):
        return {"answer": "ok", "sources": []}

    @app.get("/boom")
    async def boom(kind: str = "runtime"):
        if kind == "no_relevant":
            raise NoRelevantDocuments("nincs találat a vektortárban")
        if kind == "model_error":
            raise ModelCallError("upstream 500: connection reset")
        if kind == "timeout":
            raise ModelTimeoutError("30s határidő letelt")
        raise RuntimeError("belső fájlútvonal: C:/titkos/x.py")
    return app


def test_validacios_hiba_problem_json():
    client = TestClient(make_app())
    resp = client.post("/ask", json={"question": ""})
    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith("application/problem+json")
    body = resp.json()
    for key in ("title", "status", "code"):
        assert key in body
    assert body["code"] == "validation_error"
    assert body["errors"][0]["field"] == "question"


def test_tartomany_hibak_lekepezese():
    client = TestClient(make_app(), raise_server_exceptions=False)
    expected = {
        "no_relevant": (404, "no_relevant_documents"),
        "model_error": (502, "model_upstream_error"),
        "timeout": (504, "model_timeout"),
    }
    for kind, (status, code) in expected.items():
        resp = client.get("/boom", params={"kind": kind})
        assert resp.status_code == status, kind
        assert resp.headers["content-type"].startswith("application/problem+json")
        body = resp.json()
        assert body["code"] == code, kind
        assert body["status"] == status


def test_varatlan_hiba_nem_szivargat():
    client = TestClient(make_app(), raise_server_exceptions=False)
    resp = client.get("/boom")
    assert resp.status_code == 500
    body = resp.json()
    assert body["code"] == "internal_error"
    assert "C:/titkos/x.py" not in resp.text


def test_hibas_json_torzs_problem_json():
    # A hibásan formázott JSON is egységes hibaválaszt kap, nem FastAPI-defaultot.
    client = TestClient(make_app(), raise_server_exceptions=False)
    resp = client.post(
        "/ask", content="{nem json", headers={"Content-Type": "application/json"}
    )
    assert resp.status_code in (400, 422)
    assert resp.headers["content-type"].startswith("application/problem+json")
    assert "detail" not in resp.json() or "code" in resp.json()


def test_varatlan_hiba_reszletei_a_logba_kerulnek(caplog):
    with caplog.at_level(logging.ERROR):
        client = TestClient(make_app(), raise_server_exceptions=False)
        client.get("/boom")
    assert any("x.py" in record.getMessage() or "x.py" in str(record.exc_info) for record in caplog.records)
