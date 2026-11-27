# Design

## Context

Zöldmező: a repóban forrásdokumentumok (`source/html/`, LFS alatti `source/pdf/`)
és kutatási jegyzetek vannak, kód nincs. A korpusz forrása a `source/html/`
7 net.jogtar HTML-fájl (döntés: HTML-only). A sablon anatómiája, a §-entitás
(`&#167;`), a két §-forma és a csonkaság számszerű tényei: `src/rag_api/AGENTS.md`.
A konverziós eszközválasztást spike előzte meg (temp venvben, a valódi fájlokon):
bs4 + markdownify ATX-módban tiszta, egymásba ágyazott címsor-hierarchiát adott.

## Goals / Non-Goals

**Goals:**
- `rag-api convert` parancs, ami offline, determinisztikusan, egy futással
  legyártja a teljes markdown-korpuszt.
- A konverzió logikája tiszta függvényként tesztelhető fájl-IO nélkül.
- Minimális projektváz (pyproject, csomag, config, .env-minta), amire a
  későbbi szakaszok (chunk, index, retrieve, API) ráépülnek.

**Non-Goals:**
- Chunkolás, indexelés, retrieve/generate, FastAPI, LangGraph, Ollama, Docker.
- PDF-konverzió bármilyen formában (tartalék a `source/pdf/`, upgrade-útvonal
- lent).
- Teljesítmény (7 fájl), párhuzamosítás, bemeneti API a feltöltéshez.

## Decisions

1. **bs4 (`html.parser`) + markdownify (ATX).** A cél *markdown*, nem sima szöveg:
   a spike szerint a markdownify megőrzi a h2→RÉSZ / h3→fejezet / h4→témafejléc
   hierarchiát, ami a későbbi chunkolás alapja. Alternatívák: `get_text()`
   (nincs struktúra), trafilatura (koszos weblapok fő-tartalom-nyerésére való,
   lxml-függőség), html2text (GPL), selectolax (sebesség, C-kiterjesztés —
   7 fájlhoz nem kell). A markdownify MIT, tiszta Python, a már kellő bs4-re épül.
2. **Kétfázisú zajszűrés, a ismert sablonhoz kötve.** Node-szinten
   (bs4-selecttorral) kerülnek ki: `#tartalom`-on kívül minden, `.timestatetext`,
   `a.lbjlink`, a Jogtár- és időállapot-link; a konverzió után sorszinten
   droppoljuk a maradék ismert zajt („Jelen dokumentum… weboldalát…",
   „Vissza az oldal tetejére"). Miért mindkettő: az lbjlink inline jelölő, nodeban
   a leghatékonyabb; a figyelmeztető szöveg sorként jelenik meg a kimenetben.
   A szelektorok egyetlen modulban élnek, nem szórnak.
3. **Tiszta függvény + vékony CLI.** `ingestion/convert.py`: `convert_html(html:
   str) -> str` (parse → szelekt → zajszűrés → markdown), fájl-mentes, fixture-
   alapú teszthez ideális. A CLI-hurok (`cli.py`) intézi az IO-t, fájlonkénti
   hibafogást, összefoglalót és a kilépési kódot.
4. **src-layout + uv.** `pyproject.toml`, `[project.scripts] rag-api =
   "rag_api.cli:main"`, `uv.lock` commitolva (a kiírás rögzített függőséget kér),
   `.venv/` gitignore. Alternatíva: pip + requirements.txt — működne, de a
   lockfile-történet gyengébb. Argparse, nem typer: nulla extra függőség.
5. **Konfiguráció: pydantic-settings.** `config.py`: `SOURCE_DIR` (default
   `source`), `MARKDOWN_DIR` (default `data/markdown`), `.env`-támogatással;
   `.env.example` commit, `.env` és `data/` gitignore. Alternatíva: közvetlen
   `os.environ`-olvasás — nincs validáció, nincs `.env`.
6. **Lapos kimenet.** `$MARKDOWN_DIR/<stem>.md` — HTML-only döntés miatt nincs
   formátum-ütközés, alkönyvtárakra nincs szükség.

## Risks / Trade-offs

- [Sablon-kötöttség: `#tartalom`, `.timestatetext`, `lbjlink`] → a korpusz
  letöltött és befagyott (2026-11), a sablonváltás csak újraletöltésnél jelentkezik;
  a szelektorok egy helyen élnek, hiányuk világos hibaüzenetet ad.
- [Csonka korpusz: a HTML jogszabályonként csak az 1. weboldal] → elfogadott,
  dokumentált egyszerűsítés (számok a `src/rag_api/AGENTS.md`-ben); upgrade-útvonal
  PDF-konverterrel a `convert_html` varrat mögött (a megbízó eszköztapasztalata
  alapján Docling, a kutatási jegyzet szerint pypdf is elég lenne).
- [markdownify kimenetét csak 4/7 fájlon futtattuk le] → az első teljes futás
  ellenőrzi mindet; a §-darabszámokat a spike-táblázathoz hasonlítjuk.
- [Lábjegyzet-bulletek („Beiktatta: …") a kimenet végén maradnak] → szándékos,
  kód nélküli egyszerűsítés; ha a chunkolást zavarja, ott kiszűrhetők.

## Migration Plan

Zöldmező — nincs migráció; az első futás létrehozza a `data/markdown/`-t.
Visszagörgetés = könyvtár törlése.
