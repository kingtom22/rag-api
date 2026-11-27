"""run_convert (CLI-mag) tesztek tmp forrás- és célkönyvtárral."""

from rag_api.cli import run_convert
from rag_api.config import Settings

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
