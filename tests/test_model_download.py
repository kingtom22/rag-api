"""Modellletöltés tesztek: mockolt HF API, streamelt letöltés, checksum, atomitás."""

import hashlib
import json
import urllib.error

import pytest

from rag_api.config import Settings
from rag_api.models import download as mdl

CONTENT = b"gguf-tartalom"
SHA = hashlib.sha256(CONTENT).hexdigest()
TREE_ENTRY = {
    "path": "Qwen3-Embedding-0.6B-Q8_0.gguf",
    "size": len(CONTENT),
    "lfs": {"oid": SHA, "size": len(CONTENT)},
}


class Response:
    """Faker urlopen-válasz: json-lista vagy streamelhető bájtsorozat."""

    def __init__(self, payload, chunks=()):
        self._payload = payload
        self._chunks = list(chunks)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        if self._chunks:
            return self._chunks.pop(0)
        payload, self._payload = self._payload, None
        return json.dumps(payload).encode() if payload is not None else b""


def make_settings(tmp_path):
    return Settings(models_dir=tmp_path / "models")


def patch_urlopen(monkeypatch, mapping):
    """URL-prefix → Response hozzárendelés; ismeretlen URL hibát dob."""

    def urlopen(request, timeout=30):
        url = request.full_url
        for prefix, factory in mapping.items():
            if url.startswith(prefix):
                response = factory(url)
                if isinstance(response, Exception):
                    raise response
                return response
        raise AssertionError(f"Nem várt URL: {url}")

    monkeypatch.setattr(mdl.urllib.request, "urlopen", urlopen)


# --- metaadat-lekérés ---

def test_meta_sha_es_meret(monkeypatch):
    patch_urlopen(
        monkeypatch,
        {"https://huggingface.co/api/models/": lambda url: Response([TREE_ENTRY])},
    )
    assert mdl.fetch_model_meta("repo", "rev", TREE_ENTRY["path"]) == (SHA, len(CONTENT))


def test_meta_404_ervenytelen_pin(monkeypatch):
    patch_urlopen(
        monkeypatch,
        {
            "https://huggingface.co/api/models/": lambda url: urllib.error.HTTPError(
                url, 404, "Not Found", None, None
            )
        },
    )
    with pytest.raises(mdl.ModelError, match="nem található"):
        mdl.fetch_model_meta("repo", "rev", "x.gguf")


def test_meta_halozati_hiba(monkeypatch):
    patch_urlopen(
        monkeypatch,
        {"https://huggingface.co/api/models/": lambda url: urllib.error.URLError("nincs hálózat")},
    )
    with pytest.raises(mdl.ModelError, match="nem elérhető"):
        mdl.fetch_model_meta("repo", "rev", "x.gguf")


def test_meta_hianyzo_fajl_a_repoban(monkeypatch):
    patch_urlopen(
        monkeypatch,
        {"https://huggingface.co/api/models/": lambda url: Response([{"path": "mas.gguf"}])},
    )
    with pytest.raises(mdl.ModelError, match="nem található a repóban"):
        mdl.fetch_model_meta("repo", "rev", "x.gguf")


def test_meta_nem_lfs_fajl(monkeypatch):
    patch_urlopen(
        monkeypatch,
        {"https://huggingface.co/api/models/": lambda url: Response([{"path": "x.gguf"}])},
    )
    with pytest.raises(mdl.ModelError, match="LFS"):
        mdl.fetch_model_meta("repo", "rev", "x.gguf")


# --- letöltés ---

def resolve_url():
    return "https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF/resolve/rev/x.gguf"


def patched_download(monkeypatch, chunks, tree=[TREE_ENTRY]):
    patch_urlopen(
        monkeypatch,
        {
            "https://huggingface.co/api/models/": lambda url: Response(tree),
            "https://huggingface.co/Qwen/": lambda url: Response(None, chunks=chunks),
        },
    )


def test_letoltes_sikeres(tmp_path, monkeypatch):
    patched_download(monkeypatch, [CONTENT])
    result = mdl.download_model(make_settings(tmp_path))
    assert result.target.read_bytes() == CONTENT
    assert not result.reused
    assert result.size_bytes == len(CONTENT)
    assert not list(result.target.parent.glob("*.part"))  # atomi: nincs maradék


def test_checksum_eltieres_torli_a_reszleges_fajlt(tmp_path, monkeypatch):
    patched_download(monkeypatch, [CONTENT], tree=[{**TREE_ENTRY, "lfs": {"oid": "rossz", "size": 1}}])
    with pytest.raises(mdl.ModelError, match="sha256"):
        mdl.download_model(make_settings(tmp_path))
    target = mdl.model_target(make_settings(tmp_path))
    assert not target.exists()
    assert not list(target.parent.glob("*.part"))


def test_megszakadt_letoltes_nem_hagy_reszleges_allapotot(tmp_path, monkeypatch):
    def urlopen(request, timeout=30):
        if "api/models" in request.full_url:  # a metaadat-lekérés sikerül…
            return Response([TREE_ENTRY])
        response = Response(None, chunks=[])  # …a letöltés olvasása szakad meg
        response.read = lambda size=-1: (_ for _ in ()).throw(urllib.error.URLError("szakadt"))
        return response

    monkeypatch.setattr(mdl.urllib.request, "urlopen", urlopen)
    with pytest.raises(mdl.ModelError, match="megszakadt"):
        mdl.download_model(make_settings(tmp_path))
    target = mdl.model_target(make_settings(tmp_path))
    assert not target.exists()
    assert not list(target.parent.glob("*.part"))


def test_ujrafelhasznalas_nem_hiv_apiat(tmp_path, monkeypatch):
    settings = make_settings(tmp_path)
    target = mdl.model_target(settings)
    target.parent.mkdir(parents=True)
    target.write_bytes(CONTENT)

    def bocteszt(url):
        raise AssertionError("reuse útvonal nem hívhat hálózatot")

    monkeypatch.setattr(mdl.urllib.request, "urlopen", bocteszt)
    result = mdl.download_model(settings)
    assert result.reused
    assert result.target == target


def test_force_ujraletoltes(tmp_path, monkeypatch):
    settings = make_settings(tmp_path)
    target = mdl.model_target(settings)
    target.parent.mkdir(parents=True)
    target.write_bytes(b"regi")
    patched_download(monkeypatch, [CONTENT])
    result = mdl.download_model(settings, force=True)
    assert not result.reused
    assert result.target.read_bytes() == CONTENT


# --- LLM target letöltés ---

LLM_TREE_ENTRY = {
    "path": "teszt-llm-Q4_K_M.gguf",
    "size": len(CONTENT),
    "lfs": {"oid": SHA, "size": len(CONTENT)},
}


def make_llm_settings(tmp_path):
    return Settings(
        models_dir=tmp_path / "models",
        llm_model_repo="teszt/llm-gguf",
        llm_model_file="teszt-llm-Q4_K_M.gguf",
        llm_model_revision="rev",
    )


def llm_target(tmp_path):
    settings = make_llm_settings(tmp_path)
    return settings.models_dir / settings.llm_model_repo / settings.llm_model_file


def patched_llm_download(monkeypatch, chunks, tree=[LLM_TREE_ENTRY]):
    patch_urlopen(
        monkeypatch,
        {
            "https://huggingface.co/api/models/": lambda url: Response(tree),
            "https://huggingface.co/teszt/": lambda url: Response(None, chunks=chunks),
        },
    )


def test_llm_letoltes_sikeres_pin_alapjan(tmp_path, monkeypatch):
    patched_llm_download(monkeypatch, [CONTENT])
    result = mdl.download_model(make_llm_settings(tmp_path), target="llm")
    # a célútvonal az LLM pin-ből {models_dir}/{repo}/{fájl}
    assert result.target == llm_target(tmp_path)
    assert result.target.read_bytes() == CONTENT
    assert result.repo == "teszt/llm-gguf"
    assert result.file == "teszt-llm-Q4_K_M.gguf"
    assert not result.reused
    assert not list(result.target.parent.glob("*.part"))  # atomi: nincs maradék


def test_llm_ujrafelhasznalas_nem_hiv_apiat(tmp_path, monkeypatch):
    settings = make_llm_settings(tmp_path)
    target = llm_target(tmp_path)
    target.parent.mkdir(parents=True)
    target.write_bytes(CONTENT)

    def bocteszt(url):
        raise AssertionError("reuse útvonal nem hívhat hálózatot")

    monkeypatch.setattr(mdl.urllib.request, "urlopen", bocteszt)
    result = mdl.download_model(settings, target="llm")
    assert result.reused
    assert result.target == target


def test_llm_checksum_eltieres_torli_a_reszleges_fajlt(tmp_path, monkeypatch):
    patched_llm_download(
        monkeypatch, [CONTENT], tree=[{**LLM_TREE_ENTRY, "lfs": {"oid": "rossz", "size": 1}}]
    )
    with pytest.raises(mdl.ModelError, match="sha256"):
        mdl.download_model(make_llm_settings(tmp_path), target="llm")
    assert not llm_target(tmp_path).exists()
    assert not list(llm_target(tmp_path).parent.glob("*.part"))


def test_embedding_target_mindig_az_embedding_pin_kovi(tmp_path, monkeypatch):
    """Az explicit `embedding` target az embedding modellt tölti, use_local_llm-től függetlenül."""
    patched_download(monkeypatch, [CONTENT])
    settings = make_settings(tmp_path)
    result = mdl.download_model(settings, target="embedding")
    assert result.target == mdl.model_target(settings)
    assert result.target.read_bytes() == CONTENT
