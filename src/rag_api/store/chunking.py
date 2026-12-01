"""Chunkezelés: a markdown-korpusz szerkezetét őrző chunkek (design D9).

Kétlépcsős, a LangChain chunking-útmutató strukturált markdownra javasolt
mintája szerint: `MarkdownHeaderTextSplitter` a címsor-határokon (a teljes
címsor-út a chunk metaadatába kerül -> ez a `section` mező), majd
`RecursiveCharacterTextSplitter` a méretlimitre. A `". "` separatort
szándékosan nem használjuk: az `N. §` jelölést szétszabná. A kvázi-üres
section-ök (két címsor között nincs szöveg — pl. egyedül álló fejezetcím)
retrieval-zaj lennének, ezért átlépésre kerülnek.
"""

from __future__ import annotations

import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 180

_HEADERS = [("#", "h1"), ("##", "h2"), ("###", "h3"), ("####", "h4")]
_HEADER_LINE = re.compile(r"^\s*#{1,6}\s.*$", re.MULTILINE)


class ChunkingError(Exception):
    """A korpusz nem feldolgozható (hiányzó vagy üres markdown-könyvtár)."""


def _body_without_headers(text: str) -> str:
    lines = text.splitlines()
    start = 0
    while start < len(lines) and lines[start].lstrip().startswith("#"):
        start += 1
    return "\n".join(lines[start:]).strip()


# Személyes/agent-jegyzet fájlnevek — sosem korpusz (a bootstrap sem másolja át őket).
NOTE_FILES = frozenset({"HUMANS.md", "AGENTS.md"})


def chunk_markdown(markdown_dir: Path) -> list[Document]:
    """A könyvtár összes `.md` fájljából determinisztikus chunk-listát készít."""
    files = sorted(f for f in markdown_dir.glob("*.md") if f.name not in NOTE_FILES)
    if not files:
        raise ChunkingError(
            f"Nincsenek markdown fájlok a konfigurált könyvtárban: {markdown_dir} "
            "(a data/markdown és a source/markdown egyaránt korpusz nélküli)"
        )

    header_splitter = MarkdownHeaderTextSplitter(_HEADERS, strip_headers=False)
    size_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )

    sections: list[Document] = []
    for path in files:  # sorted -> determinisztikus
        for doc in header_splitter.split_text(path.read_text(encoding="utf-8")):
            if not _body_without_headers(doc.page_content):
                continue  # csak címsorból álló section (pl. egyedül álló fejezetcím)
            doc.metadata["document"] = path.stem
            doc.metadata["section"] = " > ".join(
                doc.metadata[name] for _, name in _HEADERS if name in doc.metadata
            )
            sections.append(doc)

    chunks = size_splitter.split_documents(sections)
    if not chunks:
        raise ChunkingError(
            f"A konfigurált markdown-könyvtár nem tartalmaz feldolgozható "
            f"tartalmat: {markdown_dir}"
        )
    return chunks
