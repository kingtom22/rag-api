# Proposal

## Why

A RAG-alkalmazás kérdés-válasz rendszerének korpusza a magyar munkajogi törvények
`source/html/`-ban lévő HTML-forrásaiból **markdown** formátumban készül (döntés:
2026-11-26, HTML-only). Ehhez kell az első, önállóan futtatható adat-előkészítő
szakasz, amely tiszta, strukturált bemenetet ad a későbbi chunkolásnak és
indexelésnek — a kiírás reprodukálható adat-előkészítést és minden működési
szakasz külön tesztelhetőségét követeli meg.

## What Changes

- Új CLI-parancs: `rag-api convert` — a `source/html/` minden HTML-fájljából
  `$MARKDOWN_DIR/<stem>.md` állít elő (pl. `2012_ev_I_Mt.md`).
- A konverzió a net.jogtar-sablonra szabott zajszűrést végez (`#tartalom`
  konténer kiválasztása, Hatály-banner, navigációs linkek, change-marker linkek
  levágása), és megőrzi a címsor-hierarchiát (`#` → RÉSZ/KÖNYV, `###` → fejezet,
  `####` → témafejléc) valamint a §-bekezdéseket.
- Minimális projektváz, hogy a parancs fusson: `pyproject.toml` (src-layout, uv,
  lockfile), `src/rag_api/` csomag (`config.py`, `cli.py`, `ingestion/convert.py`),
  `.env.example` (commit), `.env` (gitignore), `.venv/` (gitignore),
  `data/` artifact-könyvtár (gitignore).
- Offline futtatható tesztek fixture HTML-lel (mini net.jogtar-sablon).

**Kimarad** (szándékosan, későbbi change-ek): PDF-konverzió (a HTML-only döntés
miatt a PDF-ek tartalékforrásként maradnak), chunkolás, vektoradatbázis,
retrieve/generate, FastAPI réteg, LangGraph, Ollama-mód, Docker.

## Capabilities

### New Capabilities

- `doc-conversion`: a forrás HTML-dokumentumok konfigurációból vezérelt
  markdown-dokumentumokká alakítása — zajszűrés, struktúramegőrzés, hibakezelés
  és offline tesztelhetőség kerete.

### Modified Capabilities

(nincs — a projektben még nincs egyéb spec)

## Impact

- **Új függőségek:** `beautifulsoup4`, `markdownify` (konverzió),
  `pydantic-settings` (env-konfiguráció); dev: `pytest`. PDF-oldali csomagok
  (`pypdf`, `pymupdf`) nem kerülnek be.
- **Új fájlstruktúra:** `src/rag_api/**` (a már létező `src/rag_api/AGENTS.md`
  mellett), `pyproject.toml`, `.gitignore`, `.env.example`, `data/markdown/`
  (futáskor keletkezik, nem commitolódik).
- **Nem érintett:** meglévő kód nincs (zöldmező a `source/` és `docs/` kivételével).
- **Ismert korlát, amit ez a change rögzít:** a HTML-nézet jogszabályonként
  csonka (a `src/rag_api/AGENTS.md`-ben számszerűen) — a korpusz teljességének
  egyszerűsítése a projekt README-jében dokumentálandó.
