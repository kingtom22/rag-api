# HTML & PDF converter tools for document ingestion

*Researched 2026-11-24. Popularity and maintenance data pulled live from the PyPI JSON API, GitHub API, and pypistats.org (monthly download counts). Dependency-weight characteristics are from project documentation knowledge and were not re-verified this session — double-check before adding anything heavy.*

Scope: converting **PDF and HTML documents → plain text** for the RAG ingestion pipeline. Not output/rendering.

## PDF → text

| Tool | Latest | Released | License | Downloads/mo | GitHub stars | Native deps |
|---|---|---|---|---|---|---|
| [pypdf](https://github.com/py-pdf/pypdf) | 7.1.1 | 2026-11-18 | BSD-3-Clause | 206.9M | 10.3k | None (pure Python) |
| [PyMuPDF](https://github.com/pymupdf/pymupdf) | 2.1 | 2026-11-02 | **AGPL-3.0** or commercial (Artifex) | 178.7M | 11.2k | MuPDF C extension (wheels) |
| [pdfplumber](https://github.com/jsvine/pdfplumber) | 0.11.11 | 2026-11-21 | MIT | 71.0M | 10.9k | None (pure Python, on pdfminer.six) |

Notes:
- **pypdf** — de-facto default for text extraction; `extract_text()` is enough for text-based PDFs. Scanned/image PDFs need OCR (none of these do it without extra tooling).
- **PyMuPDF** — fastest and best extraction quality, but AGPL-3.0 licensing and a native MuPDF binary; overkill for a text-only demo corpus.
- **pdfplumber** — shines for tables and layout-precise extraction; heavier than pypdf for plain text.

## HTML → text / Markdown

| Tool | Latest | Released | License | Downloads/mo | GitHub stars | Native deps |
|---|---|---|---|---|---|---|
| [beautifulsoup4](https://www.crummy.com/software/BeautifulSoup/) | 4.15.0 | 2026-06-07 | MIT | 319.4M | (Launchpad-hosted) | None (pure Python) |
| [markdownify](https://github.com/matthewwithanm/python-markdownify) | 1.2.4 | 2026-11-18 | MIT | 59.7M | 2.3k | None (builds on bs4) |
| [trafilatura](https://github.com/adbar/trafilatura) | 2.4.0 | 2026-11-23 | Apache-2.0 | 17.0M | 7.2k | lxml wheels |
| [html2text](https://github.com/Alir3z4/html2text) | 2025.4.15 | 2025-04-15 | **GPL-3.0-or-later** | 13.3M | 2.2k | None (pure Python) |
| [selectolax](https://github.com/rushter/selectolax) | 1.0.2 | 2026-10-22 | MIT | 6.5M | 1.7k | C extension (lexbor) |

Notes:
- **beautifulsoup4** — most-installed HTML parser wrapper in the ecosystem; `soup.get_text()` (or `get_text(separator=" ")`) is the one-liner for ingestion. Works with the stdlib `html.parser`, so zero native deps.
- **trafilatura** — best-in-class *main-content extraction* from noisy web pages (strips nav/ads/boilerplate). Worth it only if sources are messy public web pages.
- **html2text** — solid Markdown conversion, but GPL-3.0 license is worth noting before it lands in a public repo's lockfile.
- **selectolax / markdownify** — fast bulk parsing / HTML→Markdown respectively; more than this project needs.

## All-in-one converters (many formats → Markdown/text)

| Tool | Latest | Released | License | Downloads/mo | GitHub stars | Weight |
|---|---|---|---|---|---|---|
| [MarkItDown](https://github.com/microsoft/markitdown) | 0.1.9 | 2026-10-21 | MIT | 19.2M | 198k | Light core; per-format extras (`markitdown[pdf]` = pdfminer.six) |
| [Docling](https://github.com/docling-project/docling) | 2.152.0 | 2026-11-23 | MIT | 4.3M | 71.0k | Heavy: deep-learning deps + layout/table models on first run; multi-GB Docker images |
| [unstructured](https://github.com/Unstructured-IO/unstructured) | 0.27.37 | 2026-11-06 | Apache-2.0 | 2.5M | 15.8k | Medium-heavy for PDF: extras + system libs (poppler, libmagic) |

Notes: all three are actively maintained by major orgs and popular. Their value is broad format coverage and structure-aware parsing (tables, headings) — real products with real document pipelines. All are heavier than the problem this assignment actually specifies.

## Recommendation for this project

The assignment's own priorities decide this: smallest fully working solution, reproducible Docker, everything runs free/local, deliberate simplifications documented. For a small corpus of *text* documents:

- **PDF: `pypdf`.** Pure Python + BSD + most-downloaded in its category → tiny Docker image, no license questions, and it's exactly what LangChain's default `PyPDFLoader` wraps, so it aligns with the LangGraph stack. ~3 lines per document: `reader = PdfReader(path)`; `"\n".join(page.extract_text() or "" for page in reader.pages)`.
- **HTML: `beautifulsoup4`.** Ubiquitous, MIT, pure Python; `SoupStrainer` + `get_text(" ", strip=True)` covers ingestion. It's also what LangChain's `BSHTMLLoader` uses internally.
- **Avoid as overkill:** `docling` and `unstructured` (dependency trees and model/system-lib downloads that hurt reproducibility and image size far beyond the requirement), `PyMuPDF` (AGPL + native binary for marginal quality gains on text PDFs), `trafilatura`/`selectolax`/`markitdown` (solve broader problems than this corpus has).

Known simplification to document in the README: no OCR — scanned/image-only PDFs yield empty text; and PDFs with complex layout extract as linearized text. Upgrade path if needed later: swap pypdf for PyMuPDF behind the same loader interface, or adopt MarkItDown for multi-format support.

## Sources

- PyPI JSON API (version, release date, license, requires-python): `https://pypi.org/pypi/<pkg>/json` for all 11 packages, fetched 2026-11-24
- pypistats.org (monthly downloads): `https://pypistats.org/api/packages/<pkg>/recent`, fetched 2026-11-24
- GitHub API (stars, last push, license): repos listed in tables above, fetched 2026-11-24
- LangChain loaders (pypdf/bs4/unstructured wrappers): LangChain document-loaders docs (not re-fetched this session)
