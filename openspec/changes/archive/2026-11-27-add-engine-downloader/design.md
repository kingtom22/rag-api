# Design

## Context

A CLI (`src/rag_api/cli.py`) alparancs-mintája (`convert`) és a
`Settings` (pydantic-settings) már kialakult; a change ezen mintákat követi.
A cél platform: elsősorban Windows x64 (fejlesztői gép: Ryzen 7 5700U + Vega 8
iGPU → vulkan build), de a megoldásnak ágynak kell lennie Linuxra és macOS-re is.
A llama.cpp release-ek asset-elnevezése az utolsó ellenőrzés szerint (b12816):
`llama-{tag}-bin-{win|ubuntu|macos}[-{backend}]-{x64|arm64}.zip|.tar.gz`,
ahol a backend token cpu/vulkan/cuda-{ver}/rocm-{ver}/sycl/openvino lehet, a
Windows cuda assetekhez külön `cudart-*.zip` kell, a macOS Metal beépített.
A GitHub API névtelenül hívva óránként 60 kérést enged.

## Goals / Non-Goals

**Goals:**

- Egyetlen parancs (`rag-api engine download`) a motor beszerzésére bármely
  támogatott platformon
- Új külső Python-függőség nélkül (stdlib: `urllib.request`, `zipfile`,
  `tarfile`, `platform`, `subprocess`)
- A felismerési logika hálózat és GPU nélkül is egységtesztelhető
  (tisztán függvény, probe-ok injektálhatók)
- A leendő embedding-végpont change-einek igényeire épülő, stabil
  könyvtárszerkezet (`tools/llama-cpp/{tag}/`)

**Non-Goals:**

- Embedding-modell (GGUF) letöltése, `engine serve`, embedding kliens —
  külön change-ek
- Többi backend (rocm, sycl, openvino) automatikus felismerése — csak a
  cpu/vulkan/cuda/macos lánc támogatott; más kombináció nevesített hiba
- Integritás-ellenőrzés checksummal (a release nem publikál sha256 assetet)

## Decisions

### D1 — Felismerés: tiszta döntési függvény + injektálható probe-ok

A platform/token-döntés (`(os, arch, gpu) → backend asset-minta`) tiszta
függvény; a GPU-probe-ok (`nvidia-smi` jelenlét → cuda, majd `vulkaninfo`
jelenlét → vulkan, különben cpu) injektálható listában állnak, így a tesztek
nincs GPU-t vagy hálózatot igényelnek. Az OS/arch a `platform` modulból jön
(`AMD64 → x64`, `ARM64 → arm64`).

Alternatíva: közvetlen `Win32_VideoController`/`lspci` lekérdezés és
GPU-név-elemzés — elvetve: egyszerűbb a két megbízható probe
(`nvidia-smi`, `vulkaninfo`), és a `--backend` felülírás kezeli a határ-settet
(pl. Vulkan-képes gép vulkaninfo nélkül → a felhasználó kényszerítheti a
vulkan buildet).

### D2 — Asset-feloldás mintaillesztéssel, keménykódolt URL nélkül

A parancs lekéri a `releases/tags/{tag}` metaadatot a GitHub API-ból, és a
visszakapott asset-listán mintaillesztéssel választ
(`llama-{tag}-bin-{os-token}-{backend-token?}-{arch}`). Részleges minta
esetén (pl. új backend-token) a parancs nevesített hibával kilép, kiírva az
elérhető asseteket. Alternatíva: keménykódolt URL-sablon — elvetve, mert az
elnevezés már egyszer változott (a korábbi `-avx2`/`-noavx` CPU-változatok
megszűntek), és a keménykódolt séma törékeny.

### D3 — Letöltés: atomi írás, marker fájl az újrafelhasználáshoz

Az asset ideiglenes fájlba töltődik, majd átnevezéssel kerül végleges helyére —
megszakadt letöltés nem hagy félig kicsomagolt állapotot (spec-követelmény).
A kicsomagolás után a tag-alkönyvtárba kis `engine.json` marker íródik
(tag, asset-név, időpont); az újrafelhasználás döntése ezen alapul, nem a
könyvtár puszta létezésén. Windows → `zipfile`, Linux/macOS → `tarfile`;
a `llama-server` futtatható helye kiíródik a záró üzenetben.

### D4 — CUDA esetén a cudart csomag is letöltésre kerül

A Windows/Linux cuda assetek a CUDA futtatókörnyezetet külön
(`cudart-*.zip` / `cudart-*.tar.gz`) csomagban igénylik; a cuda build
választásakor a parancs a megfelelő cudart assetet is letölti és ugyanoda
csomagolja ki.

### D5 — Konfiguráció: `engine_tag` és `engine_dir` a Settings-ben

`engine_tag: str` — rögzített release tag (alapérték: a change implementálási
idején aktuális stabil tag, pl. `b12816`; dokumentálva, hogyan található az
aktuális), `engine_dir: Path = Path("tools/llama-cpp")`. A tag a
reprodukálhatóságot szolgálja (a feladatkiírás elvárása): azonos gép,
azonos build, csak tudatos verzióváltással mozog. A `tools/` kikerül a
gitből (`.gitignore`).

## Risks / Trade-offs

- [Asset-elnevezés változása jövőbeli release-ekben] → részleges mintaillesztés
  + nevesített hiba az elérhető asset-listával; javítás egy minta-módosítás
- [Nincs checksum-ellenőrzés] → HTTPS szállítás + a zip/tar kicsomagolás
  beépített integritás-ellenőrzése; tudatos egyszerűsítés, a README
  dokumentálja
- [GitHub API rate limit (60/óra névtelenül)] → a parancs kézi, alkalmi
  futtatásra készült, nem az alkalmazás futásidejű útja
- [`vulkaninfo` hiányzik Vulkan-képes gépen] → cpu fallback működik; a
  `--backend vulkan` felülírás kínálja a kényszerített utat
- [CUDA verzió-darabolás az assetekben (12.4 vs 13.5)] → a cuda asset
  kiválasztásnál a legújabb elérhető verziótoken-t választja; ha a felhasználó
  drivere nem kompatibilis, `--backend cpu`/`vulkan` a kerülőút

## Migration Plan

Nem érint meglévő viselkedést (`convert`, API érintetlen); visszagörgetés =
a change revertje, a `tools/` könyvtár törlése. Verzióváltás: `engine_tag`
módosítása, a régi tag alkönyvtára kézzel törölhető.

## Open Questions

(nincs — a konkrét alapértelmezett taget az implementáció kezdetén az aktuális
stabil release-ből vesszük fel)
