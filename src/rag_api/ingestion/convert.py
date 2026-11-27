"""HTML-forrás (net.jogtar jogszabályoldal) → markdown konverzió.

A sablon anatómiája (id=\"tartalom\" konténer, `&#167;` entitás, §-formák) és a
zajlista: `src/rag_api/AGENTS.md`. A szelektorok ezért itt élnek egy helyen.
"""

import re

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
