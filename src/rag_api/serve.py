"""`rag-api serve` induláskori modell-végpont ellenőrzése (preflight).

Olcsó HTTP probe rövid timeouttal: bármilyen HTTP válasz (401/403 is) azt
jelzi, hogy a végpont él — a kulcs érvényességét szándékosan nem validáljuk
előre (D6). Kapcsolódási/DNS hiba végzetes: az API nem indul el. Az embedding
végpont mindig, az LLM végpont csak `use_local_llm=true` esetén kerül
ellenőrzésre; a hiányzó API kulcs csak figyelmeztetés.

Rag módban MINDKÉT végpontot ellenőrizzük — a gráf mindkettőt használja,
függetlenül a `use_local_llm`-től (a felhős LLM is mindig útban van) —, és
megköveteljük a modell-nevet (LLM_MODEL); stub módban egyiket sem (a
helyettesítő nem hív modellt).
"""

from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass

from rag_api.config import Settings

UA = "rag-api-serve-preflight"
PROBE_TIMEOUT = 3.0


class ServePreflightError(Exception):
    """Egy ellenőrzött végpont nem elérhető; az API nem indul el."""


@dataclass(frozen=True)
class PreflightReport:
    """Az ellenőrzés kimenete: mit nézett meg és mit jelez csak figyelmeztetéssel."""

    checked: tuple[str, ...]
    warnings: tuple[str, ...]


def probe_endpoint(url: str, timeout: float = PROBE_TIMEOUT) -> None:
    """Egyetlen végpont elérhetőségi próba; nem elérhetőség esetén hiba."""
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError:
        pass  # válasz érkezett — a végpont él (401/403 is elég a létbizonyítékhoz)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        raise ServePreflightError(f"A modell-végpont nem elérhető: {url} ({error})") from None


def run_preflight(settings: Settings) -> PreflightReport:
    """A konfigurált modell-végpontok ellenőrzése; végzetes hiba esetén kivétel."""
    if settings.pipeline_mode == "stub":
        # A helyettesítő komponens nem hív modellt: nincs mit ellenőrizni.
        return PreflightReport(checked=(), warnings=())
    if not settings.llm_model:
        raise ServePreflightError(
            "Az LLM_MODEL nincs beállítva (a válaszgeneráló modell azonosítója). "
            "Megoldás: add meg az .env-ben, pl. LLM_MODEL=glm-5.3-flash."
        )
    endpoints = [settings.embedding_endpoint, settings.llm_endpoint]
    for url in endpoints:
        probe_endpoint(url)
    warnings: list[str] = []
    if not settings.use_local_llm and not settings.api_key:
        warnings.append(
            "Az API kulcs nincs beállítva (API_KEY); use_local_llm=false mellett "
            "a modellhívások hibásak lesznek, amíg be nem állítod."
        )
    return PreflightReport(checked=tuple(endpoints), warnings=tuple(warnings))
