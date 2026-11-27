"""A buildfelismerés tiszta döntési logikájának tesztjei (GPU és hálózat nélkül)."""

import platform

import pytest

from rag_api.engine.detect import (
    EngineError,
    asset_pattern,
    detect_backend,
    detect_os,
    detect_arch,
)


# --- spec-forgatókönyvek (R1) ---

def test_windows_x64_amd_igpu_valaszt_vulkant():
    assert detect_backend("win", cuda_probe=lambda: False, vulkan_probe=lambda: True) == "vulkan"
    assert asset_pattern("b12816", "win", "vulkan", "x64") == "llama-b12816-bin-win-vulkan-x64"


def test_linux_x64_nvidia_valaszt_cudat():
    assert detect_backend("ubuntu", cuda_probe=lambda: True, vulkan_probe=lambda: True) == "cuda"


def test_gpu_felismeres_nelkul_cpu_marad():
    assert detect_backend("win", cuda_probe=lambda: False, vulkan_probe=lambda: False) == "cpu"


def test_macos_backend_token_nelkul():
    assert detect_backend("macos", cuda_probe=lambda: True, vulkan_probe=lambda: True) is None
    assert asset_pattern("b12816", "macos", None, "arm64") == "llama-b12816-bin-macos-arm64"


def test_macos_en_nincs_backend_valasztas():
    with pytest.raises(EngineError, match="macOS"):
        detect_backend("macos", override="vulkan")


# --- felülírás és platform-tokenek ---

def test_override_felulirja_a_felismerest():
    assert (
        detect_backend("win", cuda_probe=lambda: False, vulkan_probe=lambda: False, override="vulkan")
        == "vulkan"
    )
    assert (
        detect_backend("win", cuda_probe=lambda: False, vulkan_probe=lambda: True, override="cpu")
        == "cpu"
    )


def test_os_token(monkeypatch):
    for system, token in (("Windows", "win"), ("Linux", "ubuntu"), ("Darwin", "macos")):
        monkeypatch.setattr(platform, "system", lambda s=system: s)
        assert detect_os() == token
    monkeypatch.setattr(platform, "system", lambda: "SunOS")
    with pytest.raises(EngineError, match="Nem támogatott operációs rendszer"):
        detect_os()


def test_arch_token(monkeypatch):
    for machine, token in (("AMD64", "x64"), ("x86_64", "x64"), ("arm64", "arm64"), ("aarch64", "arm64")):
        monkeypatch.setattr(platform, "machine", lambda m=machine: m)
        assert detect_arch() == token
    monkeypatch.setattr(platform, "machine", lambda: "i386")
    with pytest.raises(EngineError, match="Nem támogatott CPU-architektúra"):
        detect_arch()
