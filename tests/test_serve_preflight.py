"""Preflight tesztek: mockolt HTTP probe, végzetes és figyelmeztető esetek."""

import urllib.error

import pytest

from rag_api.config import Settings
from rag_api.serve import ServePreflightError, run_preflight


def patch_probe(monkeypatch, ok_urls=(), bad_urls=()):
    """URL hozzárendelés: ok_urls válaszol (HTTP 200 vagy 401), bad_urls nem éri el."""

    def urlopen(request, timeout=3.0):
        url = request.full_url
        if url in ok_urls:
            return type("R", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: False})()
        if url in bad_urls:
            raise urllib.error.URLError("nincs kapcsolat")
        raise AssertionError(f"Nem várt URL: {url}")

    monkeypatch.setattr("rag_api.serve.urllib.request.urlopen", urlopen)


def test_minden_vegpont_elereo(tmp_path, monkeypatch):
    settings = Settings(
        embedding_endpoint="http://127.0.0.1:8081",
        llm_endpoint="http://127.0.0.1:8082",
        use_local_llm=True,
        api_key="titok",
    )
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint, settings.llm_endpoint})
    report = run_preflight(settings)
    assert report.checked == (settings.embedding_endpoint, settings.llm_endpoint)
    assert report.warnings == ()


def test_llm_vegpont_nem_ellenorzott_false_esetben(tmp_path, monkeypatch):
    settings = Settings(
        embedding_endpoint="http://127.0.0.1:8081",
        llm_endpoint="http://127.0.0.1:8082",
        use_local_llm=False,
        api_key="titok",
    )
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint})
    report = run_preflight(settings)
    assert report.checked == (settings.embedding_endpoint,)  # az LLM végpont nem került ellenőrzésre


def test_nem_elereheto_embedding_vegpont_vedzetes(tmp_path, monkeypatch):
    settings = Settings(
        embedding_endpoint="http://127.0.0.1:8081",
        llm_endpoint="http://127.0.0.1:8082",
        use_local_llm=False,
        api_key="titok",
    )
    patch_probe(monkeypatch, bad_urls={settings.embedding_endpoint})
    with pytest.raises(ServePreflightError, match="8081"):
        run_preflight(settings)


def test_nem_elereheto_llm_vegpont_true_esetben_vedzetes(tmp_path, monkeypatch):
    settings = Settings(
        embedding_endpoint="http://127.0.0.1:8081",
        llm_endpoint="http://127.0.0.1:8082",
        use_local_llm=True,
        api_key="",
    )
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint}, bad_urls={settings.llm_endpoint})
    with pytest.raises(ServePreflightError, match="8082"):
        run_preflight(settings)


def test_hianyzo_api_kulcs_csak_figyelmeztetes(tmp_path, monkeypatch):
    settings = Settings(
        embedding_endpoint="http://127.0.0.1:8081",
        use_local_llm=False,
        api_key="",
    )
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint})
    report = run_preflight(settings)
    assert len(report.warnings) == 1
    assert "API kulcs" in report.warnings[0]


def test_http_hiba_is_elereheto(tmp_path, monkeypatch):
    """401-es válasz is elég: a végpont él, a kulcsot nem validáljuk előre."""
    settings = Settings(embedding_endpoint="http://127.0.0.1:8081", api_key="titok")

    def urlopen(request, timeout=3.0):
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", None, None)

    monkeypatch.setattr("rag_api.serve.urllib.request.urlopen", urlopen)
    report = run_preflight(settings)
    assert report.checked == (settings.embedding_endpoint,)
