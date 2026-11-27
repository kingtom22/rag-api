# Tasks

## 1. Projektváz és függőségek

- [x] 1.1 `pyproject.toml` (src-layout, `rag_api` csomag, `[project.scripts] rag-api = "rag_api.cli:main"`; függőségek: `beautifulsoup4`, `markdownify`, `pydantic-settings`; dev: `pytest`) — ellenőrzés: a venv létrejött, a lockfile megszületett *(uv hiányzik a gépről — a designban rögzített alternatíva futott: `python -m venv` + `pip install -e ".[dev]"`, lockfile `requirements.lock`)*
- [x] 1.2 `.gitignore` (`.venv/`, `.env`, `data/`, `__pycache__/`, `.pytest_cache/`) és `.env.example` (`SOURCE_DIR`, `MARKDOWN_DIR` mintaértékekkel) — ellenőrzés: `git status` nem mutat ignorálandó fájlt, a `.env.example` verziókezelésbe kerül
- [x] 1.3 Csomagváz: `src/rag_api/__init__.py`, `cli.py` (üres alparancs-diszpécser), `ingestion/__init__.py` — ellenőrzés: `.venv/Scripts/rag-api --help` fut hibátlanul *(uv helyett a venv Scripts-be telepített belépési ponttal)*

## 2. Konfiguráció

- [x] 2.1 `config.py`: pydantic-settings `Settings` osztály (`SOURCE_DIR` default `source`, `MARKDOWN_DIR` default `data/markdown`, `.env`-betöltés) — ellenőrzés: pytesttesztek default értékekre, környezeti változó-felülírásra és `.env`-betöltésre (tmp fájl)

## 3. HTML→markdown konverzió

- [x] 3.1 `ingestion/convert.py`: `convert_html(html: str) -> str` — bs4-parse, `#tartalom` kiválasztása, node-szintű zajszűrés (`.timestatetext`, `a.lbjlink`, Jogtár-/időállapot-linkek), markdownify ATX-módban — ellenőrzés: fixture-teszt (mini net.jogtar-sablon) a címsor-hierarchiára és a §-bekezdésekre
- [x] 3.2 Sorszintű zajszűrés a konvertált szövegben („Jelen dokumentum… weboldalát…", „Vissza az oldal tetejére") — ellenőrzés: fixture-teszt assert, hogy ezek a sorok nem jelennek meg a kimenetben
- [x] 3.3 Hibaútvonal: `#tartalom` hiányában a függvény értelmes hibát dob — ellenőrzés: fixture-teszt hibás HTML-lel, a hibaüzenet a probléma forrását nevesíti
- [x] 3.4 Fixture kiegészítés a Ptk-formára (`N:M. §` jelölés) — ellenőrzés: teszt mindkét §-forma megtartására a kimenetben

## 4. CLI

- [x] 4.1 `rag-api convert` alparancs a `cli.py`-ban: forráskönyvtár beolvasása, fájlonkénti konverzió per-fájl hibafogással, összefoglaló a stdoutra, nem-nulla kilépési kód ha bármi hibázott, kimeneti könyvtár szükség szerinti létrehozása — ellenőrzés: CLI-teszt tmp forrás- és célkönyvtárral (érvényes + hibás fájl + üres forráskönyvtár)

## 5. Integráció a valódi korpuszon

- [x] 5.1 Teljes futás a 7 valódi forrásfájlon — ellenőrzés: 7 markdown-fájl keletkezik, mindegyik nem-üres; a `N. §`/`N:M. §` darabszámok a spike-eredményekkel egyeznek (Mt. ~296, Ptk. ~1580 `N:M.`), és egy kimenet kézi szemléje (címsorok, zajmentesség) rendben van — *futva 2026-11-27: mind a 6 törvénynél pontos egyezés, Ptk 1577 N:M. §, zaj nulla, Mt.-szemle rendben*

## Workflow follow-up

- Change archiválása a felülvizsgálat után (`openspec archive`)
- A csonka korpusz egyszerűsítésének dokumentálása a projekt README-jében annak megírásakor (külön change)
