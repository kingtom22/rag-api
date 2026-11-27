"""llama.cpp motor letöltése: release-feloldás, atomi letöltés, kicsomagolás.

Az asset-kiválasztás mintaillesztéssel történik a GitHub releases API válaszából,
keménykódolt URL nélkül (lásd design.md D2); a letöltés ideiglenes fájlba és
a kicsomagolás staging-könyvtárba történik, atomi átnevezéssel zárul, így
megszakadt letöltés nem hagy részleges, „telepítettnek tűnő" állapotot (D3).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tarfile
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from rag_api.engine.detect import (
    EngineError,
    asset_pattern,
    detect_arch,
    detect_backend,
    detect_os,
)

UA = "rag-api-engine-downloader"
RELEASES_API = "https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/{tag}"


@dataclass(frozen=True)
class Asset:
    """Egy release asset: név, letöltési URL, méret bájtban."""

    name: str
    url: str
    size: int


@dataclass(frozen=True)
class InstallResult:
    """A telepítés kimenete; a CLI ebből írja az üzeneteket."""

    tag: str
    install_dir: Path
    llama_server: Path
    assets: tuple[str, ...]
    total_bytes: int
    reused: bool


def fetch_release_assets(tag: str) -> list[Asset]:
    """A `{tag}` release asset-listája a GitHub API-ból; hiba esetén EngineError."""
    request = urllib.request.Request(
        RELEASES_API.format(tag=tag),
        headers={"User-Agent": UA, "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise EngineError(f"A release tag nem létezik: {tag}") from None
        raise EngineError(f"A GitHub API hívása elbukott (HTTP {error.code}): {tag}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise EngineError(f"A GitHub API nem elérhető ({tag}): {error}") from None
    if "assets" not in payload:
        raise EngineError(f"A GitHub API válasza nem tartalmaz asseteket: {tag}")
    return [
        Asset(a.get("name", ""), a.get("browser_download_url", ""), a.get("size", 0))
        for a in payload["assets"]
    ]


_CUDA_RE = re.compile(
    r"^llama-(?P<tag>[^-]+)-bin-(?P<os>win|ubuntu)-cuda-(?P<ver>\d+\.\d+)-(?P<arch>x64|arm64)\.(zip|tar\.gz)$"
)
_CUDART_WIN_RE = re.compile(
    r"^cudart-llama-bin-win-cuda-(?P<ver>\d+\.\d+)-(?P<arch>x64|arm64)\.zip$"
)
_CUDART_UBUNTU_RE = re.compile(
    r"^cudart-llama-(?P<tag>[^-]+)-bin-ubuntu-cuda-(?P<ver>\d+\.\d+)-(?P<arch>x64|arm64)\.tar\.gz$"
)


def _no_match_error(pattern: str, assets: list[Asset]) -> EngineError:
    available = ", ".join(sorted(a.name for a in assets if a.name))
    return EngineError(
        f"Nem található megfelelő asset ({pattern}).\nElérhető assetek: {available}"
    )


def select_assets(
    assets: list[Asset], tag: str, os_token: str, arch: str, backend: str | None
) -> list[Asset]:
    """Mintaillesztéses asset-kiválasztás; CUDA esetén a cudart is (D4).

    CUDA-nál a legújabb elérhető verzió-token kerül kiválasztásra, és a
    hozzá tartozó cudart csomag (eltérő verzió → nevesített hiba).
    """
    if backend == "cuda":
        candidates: dict[tuple[int, ...], Asset] = {}
        for asset in assets:
            match = _CUDA_RE.match(asset.name)
            if match and match.group("tag") == tag and match.group("arch") == arch:
                candidates[tuple(int(x) for x in match.group("ver").split("."))] = asset
        if not candidates:
            raise _no_match_error(asset_pattern(tag, os_token, backend, arch), assets)
        newest = max(candidates)
        version = ".".join(str(x) for x in newest)
        cudart = _select_cudart(assets, tag, os_token, arch, version)
        return [candidates[newest], cudart]

    pattern = asset_pattern(tag, os_token, backend, arch)
    matches = [a for a in assets if a.name.startswith(pattern)]
    if not matches:
        raise _no_match_error(pattern, assets)
    return [matches[0]]


def _select_cudart(
    assets: list[Asset], tag: str, os_token: str, arch: str, version: str
) -> Asset:
    pattern = (
        f"cudart-llama-bin-{os_token}-cuda-{version}-{arch}.zip"
        if os_token == "win"
        else f"cudart-llama-{tag}-bin-{os_token}-cuda-{version}-{arch}.tar.gz"
    )
    matches = [a for a in assets if a.name.startswith(pattern)]
    if not matches:
        raise EngineError(
            f"A cuda {version} buildhez nem található cudart csomag ({pattern}).\n"
            + "Elérhető cudart assetek: "
            + ", ".join(sorted(a.name for a in assets if a.name.startswith("cudart")))
        )
    return matches[0]


def download_file(url: str, dest: Path) -> Path:
    """Letöltés ideiglenes fájlba, majd atomi átnevezés a célra (D3)."""
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with (
            urllib.request.urlopen(request, timeout=120) as response,
            tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".part-", delete=False) as part,
        ):
            shutil.copyfileobj(response, part)
            part_path = Path(part.name)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise EngineError(f"Az asset nem található a release-ben (HTTP 404): {url}") from None
        raise EngineError(f"A letöltés elbukott (HTTP {error.code}): {url}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise EngineError(f"A letöltés megszakadt: {error}") from None
    part_path.replace(dest)
    return dest


def _extract_archive(archive: Path, staging: Path) -> None:
    """Kicsomagolás a staging gyökerére: gyökérmappa kiegyenlítése (flatten)."""
    work = staging / "_extract"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir()
    try:
        if archive.name.endswith(".zip"):
            with zipfile.ZipFile(archive) as zf:
                zf.extractall(work)
        elif archive.name.endswith((".tar.gz", ".tgz")):
            with tarfile.open(archive) as tf:
                tf.extractall(work, filter="data")
        else:
            raise EngineError(f"Ismeretlen archívumformátum: {archive.name}")
        entries = list(work.iterdir())
        if len(entries) == 1 and entries[0].is_dir():
            entries = list(entries[0].iterdir())  # egyetlen gyökérmappa tartalma
        for entry in entries:
            os.replace(entry, staging / entry.name)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    archive.unlink()


def _load_marker(install_dir: Path) -> dict | None:
    marker = install_dir / "engine.json"
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) and data.get("tag") else None


def _find_llama_server(install_dir: Path) -> Path | None:
    """A futtatható llama-server; az újabb buildek `-impl.dll` mellékfájlt is
    csomagolnak, ezért a pontos név és a nem-dll kiterjesztés élvez elsőbbséget."""
    exact = install_dir / ("llama-server.exe" if os.name == "nt" else "llama-server")
    if exact.is_file():
        return exact
    for candidate in sorted(install_dir.glob("llama-server*")):
        if candidate.is_file() and not candidate.name.endswith((".dll", ".so", ".dylib")):
            return candidate
    return None


def _clean_staging(engine_dir: Path) -> None:
    for leftover in engine_dir.glob(".staging-*"):
        shutil.rmtree(leftover, ignore_errors=True)


def install_engine(
    settings,
    *,
    backend_override: str | None = None,
    force: bool = False,
    assets_fetcher=fetch_release_assets,
    file_downloader=download_file,
) -> InstallResult:
    """A motor telepítése a `settings` szerint; felismerés → feloldás → letöltés.

    Azonos tag, érvényes marker és megtalálható bináris esetén nem tölt le újra,
    hacsak `force` nincs megadva (spec R3).
    """
    tag = settings.engine_tag
    engine_dir = Path(settings.engine_dir)
    install_dir = engine_dir / tag

    if not force:
        marker = _load_marker(install_dir)
        if marker and marker.get("tag") == tag:
            llama_server = _find_llama_server(install_dir)
            if llama_server:
                return InstallResult(
                    tag=tag,
                    install_dir=install_dir,
                    llama_server=llama_server,
                    assets=tuple(marker.get("assets", ())),
                    total_bytes=0,
                    reused=True,
                )

    os_token = detect_os()
    arch = detect_arch()
    backend = detect_backend(os_token, override=backend_override)
    assets = assets_fetcher(tag)
    selected = select_assets(assets, tag, os_token, arch, backend)

    engine_dir.mkdir(parents=True, exist_ok=True)
    _clean_staging(engine_dir)
    staging = engine_dir / f".staging-{tag}"
    staging.mkdir()
    try:
        total_bytes = 0
        for asset in selected:
            file_downloader(asset.url, staging / asset.name)
            total_bytes += asset.size
            _extract_archive(staging / asset.name, staging)
        llama_server = _find_llama_server(staging)
        if llama_server is None:
            raise EngineError(
                "A kicsomagolt tartalomban nincs llama-server bináris — a telepítés megszakad."
            )
        marker = {
            "tag": tag,
            "assets": [a.name for a in selected],
            "installed": datetime.now(timezone.utc).isoformat(),
        }
        (staging / "engine.json").write_text(json.dumps(marker, indent=2), encoding="utf-8")
        if install_dir.exists():
            shutil.rmtree(install_dir)
        os.replace(staging, install_dir)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return InstallResult(
        tag=tag,
        install_dir=install_dir,
        llama_server=install_dir / llama_server.name,
        assets=tuple(a.name for a in selected),
        total_bytes=total_bytes,
        reused=False,
    )
