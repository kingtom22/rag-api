"""A futtató környezet felismerése: OS, CPU-architektúra és GPU → build-választás.

A döntési logika tiszta függvény, a GPU-probe-ok injektálhatók, így a tesztek
GPU és hálózat nélkül futnak (lásd design.md D1).
"""

from __future__ import annotations

import platform
import shutil


class EngineError(Exception):
    """A motor beszerzésének tartományhibái (felismerés, feloldás, letöltés)."""


OS_TOKENS = {"Windows": "win", "Linux": "ubuntu", "Darwin": "macos"}

BACKEND_CHOICES = ("auto", "cpu", "vulkan", "cuda")


def detect_os() -> str:
    """A llama.cpp release-ek OS-tokenje: win | ubuntu | macos."""
    try:
        return OS_TOKENS[platform.system()]
    except KeyError:
        raise EngineError(
            f"Nem támogatott operációs rendszer: {platform.system()}"
        ) from None


def detect_arch() -> str:
    """A release-ek arch-tokenje: x64 | arm64."""
    machine = platform.machine().lower()
    if machine in ("amd64", "x86_64"):
        return "x64"
    if machine in ("arm64", "aarch64"):
        return "arm64"
    raise EngineError(f"Nem támogatott CPU-architektúra: {platform.machine()}")


def probe_cuda() -> bool:
    return shutil.which("nvidia-smi") is not None


def probe_vulkan() -> bool:
    return shutil.which("vulkaninfo") is not None


def asset_pattern(tag: str, os_token: str, backend: str | None, arch: str) -> str:
    """A várt asset-név részmintája. CUDA esetén a verzió-token illeszti ki magát
    (`...-cuda-{ver}-{arch}`), macOS-en nincs backend-token (Metal beépített)."""
    if os_token == "macos":
        return f"llama-{tag}-bin-macos-{arch}"
    return f"llama-{tag}-bin-{os_token}-{backend}-{arch}"


def detect_backend(
    os_token: str,
    *,
    cuda_probe=probe_cuda,
    vulkan_probe=probe_vulkan,
    override: str | None = None,
) -> str | None:
    """A backend-token kiválasztása, macOS esetén None.

    Prioritás: NVIDIA (cuda) → vulkan → cpu. A nem-'auto' override felülírja
    a felismerést; macOS-en nincs backend-választás.
    """
    if os_token == "macos":
        if override not in (None, "auto"):
            raise EngineError(
                "macOS-en nincs backend-választás: a Metal beépített, a macOS "
                f"buildet kell használni (a(z) '{override}' felülírás nem alkalmazható)."
            )
        return None
    if override not in (None, "auto"):
        return override
    if cuda_probe():
        return "cuda"
    if vulkan_probe():
        return "vulkan"
    return "cpu"
