"""HTML-forrás (net.jogtar jogszabályoldal) → markdown konverzió.

A sablon anatómiája (id=\"tartalom\" konténer, `&#167;` entitás, §-formák) és a
zajlista: `src/rag_api/AGENTS.md`. A szelektorok ezért itt élnek egy helyen.
"""

import re
import shutil
from pathlib import Path

from rag_api.config import Settings
from rag_api.store.chunking import NOTE_FILES

from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

# Sorszintű zaj: a weboldal-határolt figyelmeztetés, valamint a visszalépő link
# szövege (utóbbi általában már node-szinten kikerül; ez a védőháló).
_NOISE_LINE_PATTERNS = (
    re.compile(r"^Jelen dokumentum a jogszabály \d+\. weboldal"),
    re.compile(r"^Vissza az oldal tetejére"),
)


class ConversionError(ValueError):
    """A HTML nem tartalmaz azonosítható jogszabányszöveget."""


def bootstrap_corpus(settings: Settings) -> int:
    """Üres data/markdown feltöltése a verziókezelt source/markdown-ból.

    Ha a markdown-könyvtárban nincs egyetlen jogszabály-md sem (friss klón:
    ott csak a jegyzetfájl lehet), átmásolja a source/markdown/*.md fájlokat,
    a jegyzetfájlokat mindkét helyen kihagyva. Visszaadja a másolt fájlok
    számát; ha már van korpusz, nem nyúl semmihez (0) — a convert ekkor
    nem is kell, csak a source/html újrakonvertálásához kell.
    """
    markdown_dir = settings.markdown_dir
    markdown_dir.mkdir(parents=True, exist_ok=True)
    if any(f.name not in NOTE_FILES for f in markdown_dir.glob("*.md")):
        return 0
    copied = 0
    for path in sorted((settings.source_dir / "markdown").glob("*.md")):
        if path.name in NOTE_FILES:
            continue
        shutil.copy2(path, markdown_dir / path.name)
        copied += 1
    return copied


def convert_html(html: str) -> str:
    """Kinyeri a jogszabányszöveget egy net.jogtar HTML-oldalból markdown formában.

    Node-szinten: csak a `#tartalom` konténer jut be, a `.timestatetext`
    (hatály-banner) és minden horgony (navigáció, lbjlink-change-markerek)
    kiesik; sorszinten a maradék ismert zaj. A horgony-eltávolítás
    törvényszöveget nem veszít: a valós korpuszban minden horgony a
    konténerben menüpont/change-marker (`*`), nem tartalom.

    Raises:
        ConversionError: ha a HTML-ben nincs `#tartalom` konténer.
    """
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find(id="tartalom")
    if main is None:
        raise ConversionError('nem található a jogszabányszöveg konténere (id="tartalom")')
    for node in main.select(".timestatetext"):
        node.decompose()
    for node in main.find_all("a"):
        node.decompose()
    text = MarkdownConverter(heading_style="ATX").convert_soup(main)
    lines = [line for line in text.splitlines() if not _is_noise_line(line)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def _is_noise_line(line: str) -> bool:
    stripped = line.strip()
    return any(pattern.match(stripped) for pattern in _NOISE_LINE_PATTERNS)
