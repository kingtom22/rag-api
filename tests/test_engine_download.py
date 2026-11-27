"""Asset-kiválasztás, letöltés és telepítés tesztek: fixture API-válasz, file:// letöltés."""

import io
import json
import tarfile
import urllib.error
import zipfile

import pytest

from rag_api.config import Settings
from rag_api.engine import download as dl
from rag_api.engine.detect import EngineError

TAG = "b12816"

WIN_ASSETS = [
    "llama-b12816-bin-win-cpu-x64.zip",
    "llama-b12816-bin-win-vulkan-x64.zip",
    "llama-b12816-bin-win-vulkan-arm64.zip",
    "llama-b12816-bin-win-cuda-12.4-x64.zip",
    "llama-b12816-bin-win-cuda-13.5-x64.zip",
    "cudart-llama-bin-win-cuda-12.4-x64.zip",
    "cudart-llama-bin-win-cuda-13.5-x64.zip",
    "llama-b12816-bin-win-rocm-10.0-x64.zip",
    "llama-b12816-bin-macos-arm64.tar.gz",
]
UBUNTU_ASSETS = [
    "llama-b12816-bin-ubuntu-x64.tar.gz",
    "llama-b12816-bin-ubuntu-vulkan-x64.tar.gz",
    "llama-b12816-bin-ubuntu-cuda-12.8-x64.tar.gz",
    "llama-b12816-bin-ubuntu-cuda-13.5-x64.tar.gz",
    "cudart-llama-b12816-bin-ubuntu-cuda-13.5-x64.tar.gz",
]


def to_assets(names):
    return [dl.Asset(n, f"https://example.invalid/{n}", 1024) for n in names]


def make_zip_with_root(path, root, files):
    with zipfile.ZipFile(path, "w") as zf:
        for name, content in files.items():
            zf.writestr(f"{root}/{name}", content)


def make_tar_flat(path, files):
    with tarfile.open(path, "w:gz") as tf:
        for name, content in files.items():
            data = content.encode()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))


# --- 2.1: mintaillesztéses asset-kiválasztás ---

def test_win_vulkan_kivalasztas():
    [main] = dl.select_assets(to_assets(WIN_ASSETS), TAG, "win", "x64", "vulkan")
    assert main.name == "llama-b12816-bin-win-vulkan-x64.zip"


def test_win_cpu_kivalasztas():
    [main] = dl.select_assets(to_assets(WIN_ASSETS), TAG, "win", "x64", "cpu")
    assert main.name == "llama-b12816-bin-win-cpu-x64.zip"


def test_macos_kivalasztas():
    [main] = dl.select_assets(to_assets(WIN_ASSETS), TAG, "macos", "arm64", None)
    assert main.name == "llama-b12816-bin-macos-arm64.tar.gz"


def test_cuda_ujabb_verzio_es_cudart_parra():
    [main, cudart] = dl.select_assets(to_assets(UBUNTU_ASSETS), TAG, "ubuntu", "x64", "cuda")
    assert main.name == "llama-b12816-bin-ubuntu-cuda-13.5-x64.tar.gz"
    assert cudart.name == "cudart-llama-b12816-bin-ubuntu-cuda-13.5-x64.tar.gz"


def test_cuda_hianyzo_cudart_hiba():
    assets = [a for a in UBUNTU_ASSETS if "cudart" not in a]
    with pytest.raises(EngineError, match="cudart"):
        dl.select_assets(to_assets(assets), TAG, "ubuntu", "x64", "cuda")


def test_nincs_egyezo_minta_hiba_asset_listaval():
    with pytest.raises(EngineError) as excinfo:
        dl.select_assets(to_assets(WIN_ASSETS), TAG, "win", "x64", "sycl")
    message = str(excinfo.value)
    assert "sycl" in message
    assert "llama-b12816-bin-win-cpu-x64.zip" in message  # az elérhető assetek listája


def test_arch_helytelen_minta():
    assets = [n for n in WIN_ASSETS if n.endswith("x64.zip") or "cudart" in n]
    with pytest.raises(EngineError):
        dl.select_assets(to_assets(assets), TAG, "win", "arm64", "vulkan")


# --- 2.4: fetch_release_assets hibakezelés ---

def test_fetch_404_ervenytelen_tag(monkeypatch):
    def urlopen(request, timeout=30):
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", None, None)

    monkeypatch.setattr(dl.urllib.request, "urlopen", urlopen)
    with pytest.raises(EngineError, match="nem létezik"):
        dl.fetch_release_assets("b9999")


def test_fetch_halozati_hiba(monkeypatch):
    def urlopen(request, timeout=30):
        raise urllib.error.URLError("nincs hálózat")

    monkeypatch.setattr(dl.urllib.request, "urlopen", urlopen)
    with pytest.raises(EngineError, match="GitHub API"):
        dl.fetch_release_assets(TAG)


def test_fetch_sikeres(monkeypatch):
    payload = {"assets": [{"name": "a.zip", "browser_download_url": "u", "size": 5}]}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(payload).encode()

    monkeypatch.setattr(dl.urllib.request, "urlopen", lambda request, timeout=30: Response())
    assert dl.fetch_release_assets(TAG) == [dl.Asset("a.zip", "u", 5)]


# --- letöltés: atomi írás és hibák ---

def test_download_atomi_iras(tmp_path):
    src = tmp_path / "src.bin"
    src.write_bytes(b"tartalom")
    dest = tmp_path / "out.bin"
    dl.download_file(src.as_uri(), dest)
    assert dest.read_bytes() == b"tartalom"
    assert not list(tmp_path.glob(".part-*"))


def test_download_404(monkeypatch, tmp_path):
    def urlopen(request, timeout=120):
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", None, None)

    monkeypatch.setattr(dl.urllib.request, "urlopen", urlopen)
    with pytest.raises(EngineError, match="404"):
        dl.download_file("https://example.invalid/a.zip", tmp_path / "a.zip")


def test_download_halozati_hiba(monkeypatch, tmp_path):
    def urlopen(request, timeout=120):
        raise urllib.error.URLError("nincs hálózat")

    monkeypatch.setattr(dl.urllib.request, "urlopen", urlopen)
    with pytest.raises(EngineError, match="megszakadt"):
        dl.download_file("https://example.invalid/a.zip", tmp_path / "a.zip")
    assert not (tmp_path / "a.zip").exists()
    assert not list(tmp_path.glob(".part-*"))


# --- 2.2 + 2.3: telepítés végigfuttatással ---

@pytest.fixture
def win_archives(tmp_path):
    vulkan = tmp_path / "llama-b12816-bin-win-vulkan-x64.zip"
    make_zip_with_root(
        vulkan,
        "llama-b12816-bin-win-vulkan-x64",
        {"llama-server.exe": "fake-binary", "llama-cli.exe": "fake"},
    )
    return {"llama-b12816-bin-win-vulkan-x64.zip": vulkan}


def patch_platform(monkeypatch, os_token, arch, backend):
    monkeypatch.setattr(dl, "detect_os", lambda: os_token)
    monkeypatch.setattr(dl, "detect_arch", lambda: arch)
    monkeypatch.setattr(dl, "detect_backend", lambda os_token, override=None: backend)


def make_fetcher(archives):
    calls = {"n": 0}

    def fetch(tag):
        calls["n"] += 1
        if tag != TAG:
            raise EngineError(f"A release tag nem létezik: {tag}")
        return [dl.Asset(n, archives[n].as_uri(), 123) for n in sorted(archives)]

    return fetch, calls


def test_telepites_windows_vulkan_zip_gyokermappaval(tmp_path, win_archives, monkeypatch):
    patch_platform(monkeypatch, "win", "x64", "vulkan")
    fetch, calls = make_fetcher(win_archives)
    settings = Settings(engine_dir=tmp_path, engine_tag=TAG)

    result = dl.install_engine(settings, assets_fetcher=fetch)

    assert result.reused is False
    assert (tmp_path / TAG / "llama-server.exe").is_file()
    assert (tmp_path / TAG / "llama-cli.exe").is_file()  # gyökérmappa kiegyenlítve
    marker = json.loads((tmp_path / TAG / "engine.json").read_text(encoding="utf-8"))
    assert marker["tag"] == TAG
    assert result.assets == ("llama-b12816-bin-win-vulkan-x64.zip",)
    assert result.total_bytes == 123
    assert not any(p.name.startswith(".staging-") for p in tmp_path.iterdir())

    reused = dl.install_engine(settings, assets_fetcher=fetch)
    assert reused.reused is True
    assert calls["n"] == 1  # újrafuttatásnál nem tölt újra

    forced = dl.install_engine(settings, assets_fetcher=fetch, force=True)
    assert forced.reused is False
    assert calls["n"] == 2


def test_telepites_linux_tar_gz(tmp_path, monkeypatch):
    patch_platform(monkeypatch, "ubuntu", "x64", "vulkan")
    archive = tmp_path / "llama-b12816-bin-ubuntu-vulkan-x64.tar.gz"
    make_tar_flat(archive, {"llama-server": "fake-binary", "README": "x"})
    fetch, _ = make_fetcher({"llama-b12816-bin-ubuntu-vulkan-x64.tar.gz": archive})

    result = dl.install_engine(Settings(engine_dir=tmp_path, engine_tag=TAG), assets_fetcher=fetch)

    assert (tmp_path / TAG / "llama-server").is_file()
    assert result.llama_server.name == "llama-server"


def test_telepites_cuda_cudarttal_egyutt(tmp_path, monkeypatch):
    patch_platform(monkeypatch, "win", "x64", "cuda")
    main = tmp_path / "llama-b12816-bin-win-cuda-13.5-x64.zip"
    make_zip_with_root(main, "llama-b12816-bin-win-cuda-13.5-x64", {"llama-server.exe": "fake"})
    cudart = tmp_path / "cudart-llama-bin-win-cuda-13.5-x64.zip"
    make_zip_with_root(cudart, "cudart-llama-bin-win-cuda-13.5-x64", {"cudart64.dll": "fake-dll"})
    fetch, _ = make_fetcher(
        {
            "llama-b12816-bin-win-cuda-13.5-x64.zip": main,
            "cudart-llama-bin-win-cuda-13.5-x64.zip": cudart,
            "cudart-llama-bin-win-cuda-12.4-x64.zip": cudart,
            "llama-b12816-bin-win-cuda-12.4-x64.zip": main,
        }
    )

    result = dl.install_engine(Settings(engine_dir=tmp_path, engine_tag=TAG), assets_fetcher=fetch)

    assert result.assets == (
        "llama-b12816-bin-win-cuda-13.5-x64.zip",
        "cudart-llama-bin-win-cuda-13.5-x64.zip",
    )
    assert (tmp_path / TAG / "cudart64.dll").is_file()  # mindkét asset kicsomagolva


def test_megszakadt_letoltes_nem_hagy_allapotot(tmp_path, win_archives, monkeypatch):
    patch_platform(monkeypatch, "win", "x64", "vulkan")
    fetch, _ = make_fetcher(win_archives)

    def boom(url, dest):
        raise EngineError("A letöltés megszakadt: hálózati hiba")

    with pytest.raises(EngineError, match="megszakadt"):
        dl.install_engine(
            Settings(engine_dir=tmp_path, engine_tag=TAG),
            assets_fetcher=fetch,
            file_downloader=boom,
        )
    assert not (tmp_path / TAG).exists()
    assert not any(p.name.startswith(".staging-") for p in tmp_path.iterdir())


def test_llama_server_impl_dll_elott_az_exe_valasztodik(tmp_path, monkeypatch):
    """Az új build-formátum: llama-server.exe + llama-server-impl.dll — az exe kell."""
    patch_platform(monkeypatch, "win", "x64", "vulkan")
    archive = tmp_path / "llama-b12816-bin-win-vulkan-x64.zip"
    make_zip_with_root(
        archive,
        "llama-b12816-bin-win-vulkan-x64",
        {"llama-server.exe": "fake-binary", "llama-server-impl.dll": "fake-dll"},
    )
    fetch, _ = make_fetcher({"llama-b12816-bin-win-vulkan-x64.zip": archive})

    result = dl.install_engine(Settings(engine_dir=tmp_path, engine_tag=TAG), assets_fetcher=fetch)

    assert result.llama_server.name == "llama-server.exe"


def test_marker_es_binaries_hianya_eseten_ujratolt(tmp_path, win_archives, monkeypatch):
    patch_platform(monkeypatch, "win", "x64", "vulkan")
    fetch, calls = make_fetcher(win_archives)
    settings = Settings(engine_dir=tmp_path, engine_tag=TAG)
    dl.install_engine(settings, assets_fetcher=fetch)

    (tmp_path / TAG / "llama-server.exe").unlink()  # kézi törlés: a marker önmagában nem elég
    result = dl.install_engine(settings, assets_fetcher=fetch)

    assert result.reused is False
    assert calls["n"] == 2


def test_ervenytelen_tag_hiba(tmp_path, win_archives, monkeypatch):
    patch_platform(monkeypatch, "win", "x64", "vulkan")
    fetch, _ = make_fetcher(win_archives)
    with pytest.raises(EngineError, match="nem létezik"):
        dl.install_engine(Settings(engine_dir=tmp_path, engine_tag="b9999"), assets_fetcher=fetch)
