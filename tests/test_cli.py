"""run_convert (CLI-mag) tesztek tmp forrás- és célkönyvtárral."""

import rag_api.cli as cli
from rag_api.cli import run_convert, run_engine_download
from rag_api.config import Settings
from rag_api.engine.detect import EngineError
from rag_api.engine.download import InstallResult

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
