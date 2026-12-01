"""GGUF modellfájlok letöltése a Hugging Face-ről.

A `Settings`-ben rögzített repo/fájl/revision pin adja a `resolve` URL-t
(lásd design.md D3); a letöltés `.part` fájlba és atomi átnevezéssel zárul,
közben folyamatosan számolt sha256 összeggel, amelyet a HF API-ból lekért
LFS oid-val ellenőrzünk (D4 — a llama.cpp-vel ellentétben a HF publikálja).
Már meglévő, azonos pin melletti fájl újrafelhasználásra kerül, `--force`
esetén újratöltésre.
"""

from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from rag_api.config import Settings

UA = "rag-api-model-downloader"
HF_API_TREE = "https://huggingface.co/api/models/{repo}/tree/{revision}?recursive=true"
HF_RESOLVE = "https://huggingface.co/{repo}/resolve/{revision}/{file}"
_CHUNK = 1024 * 1024


class ModelError(Exception):
    """A modellfájl beszerzése sikertelen (hálózat, pin vagy checksum hiba)."""


@dataclass(frozen=True)
class ModelDownloadResult:
    """A letöltés kimenete; a CLI ebből írja az üzeneteket."""

    repo: str
    revision: str
    file: str
    target: Path
    size_bytes: int
    reused: bool


def model_pins(settings: Settings, target: str = "embedding") -> tuple[str, str, str]:
    """A target szerinti pin-tripla: (repo, fájl, revision) — D2 az add-local-llm-mode-ban."""
    if target == "embedding":
        return (
            settings.embedding_model_repo,
            settings.embedding_model_file,
            settings.embedding_model_revision,
        )
    if target == "llm":
        return (settings.llm_model_repo, settings.llm_model_file, settings.llm_model_revision)
    raise ValueError(f"Ismeretlen target: {target!r} (választható: embedding, llm)")


def model_target(settings: Settings, target: str = "embedding") -> Path:
    """A modellfájl célútvonala: `{models_dir}/{repo}/{fájl}` (D3)."""
    repo, file, _ = model_pins(settings, target)
    return settings.models_dir / repo / file


def resolve_url(settings: Settings, target: str = "embedding") -> str:
    repo, file, revision = model_pins(settings, target)
    return HF_RESOLVE.format(repo=repo, revision=revision, file=file)


def fetch_model_meta(repo: str, revision: str, file: str) -> tuple[str, int]:
    """A pinált fájl (sha256, méret) metaadata a HF API fájlistájából (D4).

    A HF az LFS oid-ként publikálja a sha256-ot; nem LFS fájl vagy hiányzó
    pin esetén nevesített hiba.
    """
    request = urllib.request.Request(
        HF_API_TREE.format(repo=repo, revision=revision),
        headers={"User-Agent": UA},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            entries = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ModelError(
                f"A pin nem található a Hugging Face-en: {repo}@{revision[:12]}"
            ) from None
        raise ModelError(f"A Hugging Face API hívása elbukott (HTTP {error.code}): {repo}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise ModelError(f"A Hugging Face API nem elérhető: {error}") from None
    for entry in entries:
        if entry.get("path") == file:
            lfs = entry.get("lfs")
            if not lfs or not lfs.get("oid"):
                raise ModelError(f"A pinált fájl nem LFS-kezelésű, nincs sha256: {file}")
            return str(lfs["oid"]), int(lfs["size"])
    raise ModelError(f"A pinált fájl nem található a repóban: {repo}@{revision[:12]} / {file}")


def download_model(
    settings: Settings, *, target: str = "embedding", force: bool = False
) -> ModelDownloadResult:
    """A pinált modell letöltése target szerint (embedding vagy llm); hiba esetén ModelError.

    A letöltés a `.part` fájlba streamel, közben számolja a sha256-ot,
    és csak ellenőrzés után nevezi át a célra — megszakadt letöltés vagy
    eltérő checksum nem hagy részleges állapotot a célútvonalon.
    """
    repo, file, revision = model_pins(settings, target)
    target_path = model_target(settings, target)
    if target_path.is_file() and not force:
        return ModelDownloadResult(
            repo=repo, revision=revision, file=file,
            target=target_path, size_bytes=target_path.stat().st_size, reused=True,
        )
    expected_sha, _ = fetch_model_meta(repo, revision, file)
    part = target_path.with_name(target_path.name + ".part")
    part.parent.mkdir(parents=True, exist_ok=True)
    hasher = hashlib.sha256()
    request = urllib.request.Request(resolve_url(settings, target), headers={"User-Agent": UA})
    try:
        with (
            urllib.request.urlopen(request, timeout=120) as response,
            part.open("wb") as out,
        ):
            while chunk := response.read(_CHUNK):
                hasher.update(chunk)
                out.write(chunk)
    except urllib.error.HTTPError as error:
        part.unlink(missing_ok=True)
        raise ModelError(
            f"A letöltés elbukott (HTTP {error.code}): {resolve_url(settings, target)}"
        ) from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        part.unlink(missing_ok=True)
        raise ModelError(f"A letöltés megszakadt: {error}") from None
    if hasher.hexdigest() != expected_sha:
        part.unlink(missing_ok=True)
        raise ModelError(
            "A letöltött fájl sha256 összege eltér a Hugging Face által publikálttól; "
            "a fájl törölve. Próbáld újra (`--force`), és ha marad, ellenőrizd a pin-t."
        )
    size_bytes = part.stat().st_size
    part.replace(target_path)
    return ModelDownloadResult(
        repo=repo, revision=revision, file=file,
        target=target_path, size_bytes=size_bytes, reused=False,
    )