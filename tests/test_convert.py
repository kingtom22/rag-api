"""convert_html tesztek mini net.jogtar-sablonon (a valódi sablon szerkezetével)."""

import pytest

from rag_api.ingestion.convert import ConversionError, convert_html

# A valódi Mt.-oldal szerkezetét metsző mini fixture: menü a konténeren kívül,
# timestatetext-banner, gombok/linkek, figyelmeztető sor, h1-h4 hierarchia,
# style-félkövér §-jelölés (&#167; entitásként), lbjlink-marker, lábjegyzetlista.
FIXTURE = """\
<!doctype html>
<html><head><title> Mt. </title></head>
<body>
<nav class="mainMenu"><a href="/">Főmenü</a></nav>
<div class="row-fluid bordered docviewer-wrap" role="main" id="tartalom">
    <div class="timestatetext">
        Hatály: ( 2026.XI.14. - )<br/>
        A <span class="bchgd intext"></span> <span class="bchgw intext"></span>
        jelek a bekezdések múltbeli és jövőbeli változásait jelölik.<br/>
    </div>
    <a class="button" href="https://uj.jogtar.hu/#doc/db/1/id/A1200001.TV">Megnyitom a Jogtárban</a>
    <a href="/jogszabaly?docid=A1300005.TV&amp;timeshift=20261205">Váltás a jogszabály következő időállapotára</a>
    <p>Jelen dokumentum a jogszabály 1. weboldalát tartalmazza. A teljes jogszabály nyomtatásához válassza a nyomtatás gombot.</p>
    <h1>2012. évi I. törvény</h1>
    <h1>a munka törvénykönyvéről<a class="lbjlink" href="#lbj0idf216">*</a></h1>
    <h2>ELSŐ RÉSZ</h2>
    <h2>ÁLTALÁNOS RENDELKEZÉSEK</h2>
    <h3>I. fejezet</h3>
    <h3>Bevezető rendelkezések</h3>
    <h4>1. A törvény célja</h4>
    <p><span style="font-weight:bold;">1. &#167; </span>E törvény a tisztességes foglalkoztatás alapvető szabályait állapítja meg.</p>
    <h4>2. A törvény hatálya</h4>
    <p><span style="font-weight:bold;">2. &#167; </span>(1) E törvény hatálya a munkáltatóra és a munkavállalóra terjed ki.<a class="lbjlink" href="#lbj1idf216">*</a></p>
    <ul>
        <li>Beiktatta: 2019. évi CXXVI. törvény 88. &#167; (2). Hatályos: 2020. VII. 30-tól.</li>
    </ul>
    <a href="#">Vissza az oldal tetejére</a>
</div>
</body></html>
"""

# Ptk-szerkezet: N:M. § forma, szögletes zárójelbe tett témafejléc-típus.
PTK_FIXTURE = """\
<html><body>
<div id="tartalom">
    <h1>2013. évi V. törvény</h1>
    <p>1:1. &#167; [A törvény hatálya] E törvény a mellérendeltség és egyenjogúság elve szerint szabályozza a személyek alapvető vagyoni és személyi viszonyait.</p>
    <p>1:2. &#167; [Értelmezési alapelv] Az e törvényben használt fogalmakat a törvény célja szerint kell értelmezni.</p>
</div>
</body></html>
"""


def test_cimsor_hierarchia_megmarad():
    out = convert_html(FIXTURE)
    assert "# 2012. évi I. törvény" in out
    assert "## ELSŐ RÉSZ" in out
    assert "### I. fejezet" in out
    assert "#### 1. A törvény célja" in out


def test_paragrafok_megmaradnak():
    out = convert_html(FIXTURE)
    # a &#167; entitás dekódolódik; a style-félkövér jelölés jelöletlen szöveg marad
    assert "1. § E törvény a tisztességes" in out
    assert "2. § (1) E törvény hatálya" in out
    # a lábjegyzet-bulletlista szándékosan marad
    assert "Beiktatta: 2019. évi CXXVI." in out


def test_zaj_nincs_a_kimenetben():
    out = convert_html(FIXTURE)
    for zaj in (
        "Hatály:",
        "jelek a bekezdések",
        "Megnyitom a Jogtárban",
        "Váltás a jogszabály",
        "Jelen dokumentum",
        "Vissza az oldal tetejére",
        "Főmenü",  # a #tartalomon kívüli menü
    ):
        assert zaj not in out, f"zaj a kimenetben: {zaj}"
    assert "](#" not in out and "](http" not in out  # semmilyen link nem marad
    assert "[*]" not in out  # lbjlink-marker nem marad


def test_ptk_paragrafforma_megmarad():
    out = convert_html(PTK_FIXTURE)
    assert "1:1. § [A törvény hatálya]" in out
    assert "1:2. § [Értelmezési alapelv]" in out


def test_hianyzo_tartalom_ertelmes_hibat_ad():
    with pytest.raises(ConversionError) as excinfo:
        convert_html("<html><body><p>nincs konténer benne</p></body></html>")
    assert "tartalom" in str(excinfo.value)


# --- bootstrap_corpus: üres data/markdown feltöltése a source/markdown-ból ---

from rag_api.config import Settings  # noqa: E402
from rag_api.ingestion.convert import bootstrap_corpus  # noqa: E402


def test_bootstrap_masol_ha_csak_jegyzet_van(tmp_path):
    src = tmp_path / "source" / "markdown"
    src.mkdir(parents=True)
    (src / "2012_ev_I_Mt.md").write_text("# Mt.\n\n1. § szöveg", encoding="utf-8")
    (src / "1991_ev_IV_Flt.md").write_text("# Flt.\n\n1. § szöveg", encoding="utf-8")
    (src / "HUMANS.md").write_text("# személyes jegyzet", encoding="utf-8")
    md = tmp_path / "data" / "markdown"
    md.mkdir(parents=True)

    copied = bootstrap_corpus(Settings(source_dir=tmp_path / "source", markdown_dir=md))

    assert copied == 2
    assert (md / "2012_ev_I_Mt.md").exists()
    assert (md / "1991_ev_IV_Flt.md").exists()
    assert not (md / "HUMANS.md").exists(), "a jegyzetfájl nem kerül be a korpuszba"


def test_bootstrap_noop_ha_van_korpusz(tmp_path):
    src = tmp_path / "source" / "markdown"
    src.mkdir(parents=True)
    (src / "2012_ev_I_Mt.md").write_text("# Mt.", encoding="utf-8")
    md = tmp_path / "data" / "markdown"
    md.mkdir(parents=True)
    (md / "sajat_korpusz.md").write_text("# saját", encoding="utf-8")

    copied = bootstrap_corpus(Settings(source_dir=tmp_path / "source", markdown_dir=md))

    assert copied == 0
    assert [p.name for p in md.glob("*.md")] == ["sajat_korpusz.md"]


def test_bootstrap_ures_forras_nem_dob_hibat(tmp_path):
    md = tmp_path / "data" / "markdown"
    md.mkdir(parents=True)

    copied = bootstrap_corpus(Settings(source_dir=tmp_path / "source", markdown_dir=md))

    assert copied == 0  # a hibát majd a chunking nevesíti
