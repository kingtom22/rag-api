"""Preflight tesztek: mockolt HTTP probe, végzetes és figyelmeztető esetek.

A serve spec szerint: rag módban MINDKÉT végpontot ellenőrzi a rendszer
(felhős LLM-mel is), és felhős módban megköveteli az LLM_MODEL-t; lokális
LLM-mel az üres modell-név a pinált lokális modellből defaultol; stub módban
egyik végpontot sem és a modell-név sem kell.
"""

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


def rag_settings(**overrides):
    """Rag módú Settings: mindkét végpont + modellnév; a tesztek felülírhatják."""
    base = dict(
        embedding_endpoint="http://127.0.0.1:8081/v1",
        llm_endpoint="http://127.0.0.1:8082/v1",
        llm_model="teszt-modell",
    )
    base.update(overrides)
    return Settings(**base)


def test_minden_vegpont_elereo(tmp_path, monkeypatch):
    settings = rag_settings(use_local_llm=True, api_key="titok")
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint, settings.llm_endpoint})
    report = run_preflight(settings)
    assert report.checked == (settings.embedding_endpoint, settings.llm_endpoint)
    assert report.warnings == ()


def test_llm_vegpont_is_ellenorzott_felhos_llm_mellett(tmp_path, monkeypatch):
    """Felhős LLM (use_local_llm=false): az LLM végpont is mindig útban van."""
    settings = rag_settings(use_local_llm=False, api_key="titok")
    patch_probe(
        monkeypatch,
        ok_urls={settings.embedding_endpoint},
        bad_urls={settings.llm_endpoint},
    )
    with pytest.raises(ServePreflightError, match="8082"):
        run_preflight(settings)


def test_stub_modban_vegpontok_nelkul_is_elindul(tmp_path, monkeypatch):
    """Stub mód: egyik végpontot sem kell ellenőrizni, nem élő végpontok mellett is indul."""
    settings = Settings(
        embedding_endpoint="http://127.0.0.1:8081/v1",
        llm_endpoint="http://127.0.0.1:8082/v1",
        pipeline_mode="stub",
        llm_model="",
    )

    def urlopen(request, timeout=3.0):
        raise AssertionError("stub módban nem szabad végpontot probe-olni")

    monkeypatch.setattr("rag_api.serve.urllib.request.urlopen", urlopen)
    report = run_preflight(settings)
    assert report.checked == ()
    assert report.warnings == ()


def test_llm_vegpont_nincs_ellenorizve_stub_modban_lokalis_llm_nelkul(tmp_path, monkeypatch):
    """A régi viselkedés stub módban él tovább: use_local_llm=false → LLM végpont ellenőrzés nélkül."""
    settings = Settings(
        embedding_endpoint="http://127.0.0.1:8081/v1",
        llm_endpoint="http://127.0.0.1:8082/v1",
        use_local_llm=False,
        pipeline_mode="stub",
    )

    def urlopen(request, timeout=3.0):
        if request.full_url == settings.llm_endpoint:
            raise AssertionError("az LLM végpontot nem szabad ellenőrizni stub módban")
        return type("R", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: False})()

    monkeypatch.setattr("rag_api.serve.urllib.request.urlopen", urlopen)
    report = run_preflight(settings)
    assert report.checked == ()


def test_nem_elereheto_embedding_vegpont_vedzetes(tmp_path, monkeypatch):
    settings = rag_settings(use_local_llm=False)
    patch_probe(monkeypatch, bad_urls={settings.embedding_endpoint})
    with pytest.raises(ServePreflightError, match="8081"):
        run_preflight(settings)


def test_nem_elereheto_llm_vegpont_true_esetben_vedzetes(tmp_path, monkeypatch):
    settings = rag_settings(use_local_llm=True, api_key="")
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint}, bad_urls={settings.llm_endpoint})
    with pytest.raises(ServePreflightError, match="8082"):
        run_preflight(settings)


def test_hianyzo_llm_model_rag_modban_vedzetes(tmp_path, monkeypatch):
    """Üres LLM_MODEL rag módban felhős LLM-mel: indulási hiba, a beállítást és a megoldást nevesítve."""
    settings = rag_settings(llm_model="", use_local_llm=False)
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint, settings.llm_endpoint})
    with pytest.raises(ServePreflightError, match="LLM_MODEL"):
        run_preflight(settings)


def test_hianyzo_llm_model_lokalis_llm_mellett_pinbol_defaultol(tmp_path, monkeypatch):
    """Lokális LLM (use_local_llm=true): az üres modell-név a pinból defaultol, az API kulcs nélkül is elindul."""
    settings = rag_settings(llm_model="", use_local_llm=True, api_key="")
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint, settings.llm_endpoint})
    report = run_preflight(settings)
    assert report.checked == (settings.embedding_endpoint, settings.llm_endpoint)
    assert report.warnings == ()  # sem kulcs-figyelmeztetés, sem egyéb
    assert settings.llm_model == "Qwen3.5-4B-Q4_K_M"


def test_hianyzo_llm_model_stub_modban_nem_akadaly(tmp_path, monkeypatch):
    settings = Settings(pipeline_mode="stub", llm_model="")
    report = run_preflight(settings)
    assert report.checked == ()


def test_hianyzo_api_kulcs_csak_figyelmeztetes(tmp_path, monkeypatch):
    settings = rag_settings(use_local_llm=False, api_key="")
    patch_probe(monkeypatch, ok_urls={settings.embedding_endpoint, settings.llm_endpoint})
    report = run_preflight(settings)
    assert len(report.warnings) == 1
    assert "API kulcs" in report.warnings[0]


def test_http_hiba_is_elereheto(tmp_path, monkeypatch):
    """401-es válasz is elég: a végpont él, a kulcsot nem validáljuk előre."""
    settings = rag_settings(api_key="titok")

    def urlopen(request, timeout=3.0):
        if request.full_url == settings.embedding_endpoint:
            raise urllib.error.HTTPError(
                request.full_url, 401, "nem engedelyezett", {}, None
            )
        return type("R", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: False})()

    monkeypatch.setattr("rag_api.serve.urllib.request.urlopen", urlopen)
    report = run_preflight(settings)
    assert settings.embedding_endpoint in report.checked
