"""run_convert (CLI-mag) tesztek tmp forrás- és célkönyvtárral."""

import rag_api.cli as cli
from rag_api.cli import run_convert, run_engine_download, run_model_download
from rag_api.config import Settings
from rag_api.engine.detect import EngineError
from rag_api.engine.download import InstallResult
from rag_api.models import ModelDownloadResult, ModelError

VALID_HTML = """\
<html><body>
<nav><a href="/">menü</a></nav>
<div id="tartalom">
    <div class="timestatetext">Hatály: ( 2026.XI.14. - )</div>
    <p>Jelen dokumentum a jogszabály 1. weboldalát tartalmazza.</p>
    <h1>2012. évi I. törvény</h1>
    <h4>1. A törvény célja</h4>
    <p>1. &#167; E törvény a tisztességes foglalkoztatás szabályait állapítja meg.</p>
</div>
</body></html>
"""

BROKEN_HTML = "<html><body><p>nincs konténer benne</p></body></html>"


def test_sikeres_es_hibas_fajl_egyutt(tmp_path, capsys):
    source = tmp_path / "src"
    (source / "html").mkdir(parents=True)
    out = tmp_path / "out"
    (source / "html" / "jo.html").write_text(VALID_HTML, encoding="utf-8")
    (source / "html" / "rossz.html").write_text(BROKEN_HTML, encoding="utf-8")

    code = run_convert(Settings(source_dir=source, markdown_dir=out))

    assert code == 1  # hiba történt, de a jó fájl elkészült
    markdown = (out / "jo.md").read_text(encoding="utf-8")
    assert "1. §" in markdown
    assert not (out / "rossz.md").exists()
    stderr = capsys.readouterr().err
    assert "rossz.html" in stderr  # a hiba nevesíti a fájlt


def test_ismetelt_futas_hibatlan(tmp_path):
    source = tmp_path / "src"
    (source / "html").mkdir(parents=True)
    out = tmp_path / "out"
    (source / "html" / "jo.html").write_text(VALID_HTML, encoding="utf-8")
    settings = Settings(source_dir=source, markdown_dir=out)

    assert run_convert(settings) == 0
    assert run_convert(settings) == 0  # ismételt futtatás is hibátlan
    assert (out / "jo.md").exists()


def test_ures_forraskonyvtar(tmp_path, capsys):
    source = tmp_path / "src"
    (source / "html").mkdir(parents=True)
    code = run_convert(Settings(source_dir=source, markdown_dir=tmp_path / "out"))
    assert code == 1
    assert "nincsenek HTML" in capsys.readouterr().err


def test_hianyzo_forraskonyvtar(tmp_path, capsys):
    code = run_convert(Settings(source_dir=tmp_path / "nincs", markdown_dir=tmp_path / "out"))
    assert code == 1
    assert "nem létezik" in capsys.readouterr().err


# --- engine download (mockolt telepítővel) ---

def fake_result(tmp_path, reused=False):
    return InstallResult(
        tag="b12816",
        install_dir=tmp_path / "b12816",
        llama_server=tmp_path / "b12816" / "llama-server.exe",
        assets=("llama-b12816-bin-win-vulkan-x64.zip",),
        total_bytes=5 * 1024 * 1024,
        reused=reused,
    )


def test_engine_download_sikeres(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "install_engine", lambda settings, **kw: fake_result(tmp_path))
    assert run_engine_download(Settings(engine_dir=tmp_path)) == 0
    out = capsys.readouterr().out
    assert "Kész: b12816" in out
    assert "llama-b12816-bin-win-vulkan-x64.zip" in out  # asset neve
    assert "5.0 MB" in out  # méret
    assert "llama-server" in out  # bináris elérési útja


def test_engine_download_ujrafelhasznalas(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(
        cli, "install_engine", lambda settings, **kw: fake_result(tmp_path, reused=True)
    )
    assert run_engine_download(Settings(engine_dir=tmp_path)) == 0
    assert "már letöltve" in capsys.readouterr().out


def test_engine_download_backend_es_force_atadas(tmp_path, monkeypatch):
    captured = {}

    def spy(settings, *, backend_override=None, force=False):
        captured.update(backend_override=backend_override, force=force)
        return fake_result(tmp_path)

    monkeypatch.setattr(cli, "install_engine", spy)
    assert run_engine_download(Settings(engine_dir=tmp_path), backend="vulkan", force=True) == 0
    assert captured == {"backend_override": "vulkan", "force": True}
    assert run_engine_download(Settings(engine_dir=tmp_path)) == 0  # auto → None


def test_engine_download_hiba(tmp_path, capsys, monkeypatch):
    def raise_engine(settings, **kw):
        raise EngineError("A GitHub API nem elérhető (teszt)")

    monkeypatch.setattr(cli, "install_engine", raise_engine)
    assert run_engine_download(Settings(engine_dir=tmp_path)) == 1
    assert "HIBA" in capsys.readouterr().err


# --- model download (mockolt letöltővel) ---

def fake_model_result(tmp_path, reused=False):
    return ModelDownloadResult(
        repo="Qwen/Qwen3-Embedding-0.6B-GGUF",
        revision="rev0123456789",
        file="Qwen3-Embedding-0.6B-Q8_0.gguf",
        target=tmp_path / "models" / "x.gguf",
        size_bytes=609 * 1024 * 1024,
        reused=reused,
    )


def test_model_download_default_embedding(tmp_path, capsys, monkeypatch):
    targets = []

    def fakl(settings, **kw):
        targets.append(kw["target"])
        return fake_model_result(tmp_path)

    monkeypatch.setattr(cli, "download_model", fakl)
    assert run_model_download(Settings(models_dir=tmp_path)) == 0
    # default target nélkül, use_local_llm=false: csak az embedding modell
    assert targets == ["embedding"]
    out = capsys.readouterr().out
    assert "Kész" in out
    assert "Q8_0.gguf" in out
    assert "sha256 ellenőrizve" in out


def test_model_download_default_use_local_llm_mindket_modellt_toltesi(tmp_path, capsys, monkeypatch):
    """Target nélkül use_local_llm=true: az alapértelmezett halmaz mindkét modell (D6)."""
    targets = []

    def fakl(settings, **kw):
        targets.append(kw["target"])
        return fake_model_result(tmp_path)

    monkeypatch.setattr(cli, "download_model", fakl)
    settings = Settings(models_dir=tmp_path, use_local_llm=True)
    assert run_model_download(settings) == 0
    assert targets == ["embedding", "llm"]
    assert capsys.readouterr().out.count("Kész") == 2


def test_model_download_explicit_embedding(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "download_model", lambda settings, **kw: fake_model_result(tmp_path))
    assert run_model_download(Settings(models_dir=tmp_path), target="embedding") == 0
    assert "Kész" in capsys.readouterr().out


def test_model_download_explicit_llm(tmp_path, capsys, monkeypatch):
    """Az explicit `llm` target letölt — függetlenül a use_local_llm beállítástól."""
    seen = {}

    def fakl(settings, **kw):
        seen["target"] = kw.get("target")
        return fake_model_result(tmp_path)

    monkeypatch.setattr(cli, "download_model", fakl)
    assert run_model_download(Settings(models_dir=tmp_path), target="llm") == 0
    assert seen["target"] == "llm"
    assert "Kész" in capsys.readouterr().out


def test_model_download_llm_hiba_atadodik(tmp_path, capsys, monkeypatch):
    def raise_model(settings, **kw):
        raise ModelError("A pin nem található (teszt)")

    monkeypatch.setattr(cli, "download_model", raise_model)
    assert run_model_download(Settings(models_dir=tmp_path), target="llm") == 1
    assert "HIBA" in capsys.readouterr().err


def test_model_download_ujrafelhasznalas(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(
        cli, "download_model", lambda settings, **kw: fake_model_result(tmp_path, reused=True)
    )
    assert run_model_download(Settings(models_dir=tmp_path)) == 0
    assert "már letöltve" in capsys.readouterr().out


def test_model_download_hiba(tmp_path, capsys, monkeypatch):
    def raise_model(settings, **kw):
        raise ModelError("A letöltés megszakadt (teszt)")

    monkeypatch.setattr(cli, "download_model", raise_model)
    assert run_model_download(Settings(models_dir=tmp_path)) == 1
    assert "HIBA" in capsys.readouterr().err


def test_main_cseréli_a_kódolhatatlan_jeleket(tmp_path, monkeypatch):
    """A main() állítsa be az errors="replace"-et mindkét streamre (ő, ű miatt)."""
    import io

    class FakeStream(io.StringIO):
        def __init__(self):
            super().__init__()
            self.cfg = None

        def reconfigure(self, **kw):
            self.cfg = kw

    out, err = FakeStream(), FakeStream()
    monkeypatch.setattr(cli.sys, "stdout", out)
    monkeypatch.setattr(cli.sys, "stderr", err)
    monkeypatch.setattr("sys.argv", ["rag-api", "model", "download", "llm"])
    monkeypatch.setattr(cli, "download_model", lambda settings, **kw: ModelDownloadResult(
        repo="teszt/llm", revision="r" * 40, file="modell.gguf",
        target=tmp_path / "modell.gguf", size_bytes=1024, reused=False,
    ))
    try:
        cli.main()
        code = None
    except SystemExit as exit_exc:
        code = exit_exc.code
    assert code == 0
    assert out.cfg == {"errors": "replace"}
    assert err.cfg == {"errors": "replace"}


# --- serve (mockolt preflighttal és uvicornnal) ---

def test_serve_preflight_hiba_nem_inditja_az_appot(tmp_path, capsys, monkeypatch):
    from rag_api.serve import ServePreflightError

    monkeypatch.setattr(
        "rag_api.serve.run_preflight",
        lambda settings: (_ for _ in ()).throw(ServePreflightError("A modell-végpont nem elérhető: http://x")),
    )

    def bocteszt(*args, **kw):
        raise AssertionError("preflight-hiba esetén az app nem indíthat el")

    monkeypatch.setattr("uvicorn.run", bocteszt)
    assert cli.run_serve(Settings(api_host="127.0.0.1", api_port=8000)) == 1
    err = capsys.readouterr().err
    assert "HIBA" in err
    assert "nem elérhető" in err


def test_serve_sikeres_inditas_figyelmeztetessel(tmp_path, capsys, monkeypatch):
    from rag_api.serve import PreflightReport
    from rag_api.store.indexing import build_index
    from tests.fakes import FakeEmbeddings

    report = PreflightReport(
        checked=("http://127.0.0.1:8081",),
        warnings=("Az API kulcs nincs beállítva (API_KEY)",),
    )
    monkeypatch.setattr("rag_api.serve.run_preflight", lambda settings: report)
    markdown = tmp_path / "md"
    markdown.mkdir()
    (markdown / "tv.md").write_text(
        "# tv\n\n## fejezet\n\n1. § Egy szabály a munkaviszonyról.\n", encoding="utf-8"
    )
    settings = Settings(
        api_host="0.0.0.0",
        api_port=9000,
        markdown_dir=markdown,
        chroma_dir=tmp_path / "chroma",
        collection_name="teszt",
    )
    build_index(settings, FakeEmbeddings())  # a guard ehhez az indexhez enged el
    captured = {}

    def fake_run(config, **kwargs):
        captured.update(config=config, **kwargs)

    monkeypatch.setattr("uvicorn.run", fake_run)
    assert cli.run_serve(settings) == 0
    out = capsys.readouterr()
    assert "Preflight ok" in out.out
    assert "FIGYELMEZTETÉS" in out.err
    assert captured == {
        "config": "rag_api.api.app:app", "host": "0.0.0.0", "port": 9000,
        "limit_concurrency": 20,
    }


def test_serve_index_hiba_nem_inditja_az_appot(tmp_path, capsys, monkeypatch):
    """Elavult/hiányzó index: a serve nem indul (guard, D8) — megoldás nevesítve."""
    from rag_api.serve import PreflightReport

    monkeypatch.setattr(
        "rag_api.serve.run_preflight",
        lambda settings: PreflightReport(checked=(), warnings=()),
    )
    settings = Settings(chroma_dir=tmp_path / "nincs_ilyen", collection_name="teszt")
    assert cli.run_serve(settings) == 1
    assert "rag-api index" in capsys.readouterr().err
