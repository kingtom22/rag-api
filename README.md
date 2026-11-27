# rag-api

RAG-komponenst használó backendalkalmazás — magyar munkajogi korpusz
kérdés-válasz rendszer. (A projekt OpenSpec change-ekenként épül fel; a
teljes telepítési és architektúra-leírás a későbbi change-ekkel készül el.)

## Lokális modellmotor beszerzése (llama.cpp)

Az ingyenes, lokális futtatási mód alapja a llama.cpp motorja. A megfelelő
előre lefordított buildet egyetlen parancs beszerzi:

```
rag-api engine download
```

A parancs felismeri az operációs rendszert, a CPU-architektúrát és a
GPU-környezetet (NVIDIA → cuda build, Vulkan-képes GPU → vulkan build,
egyébként cpu build), majd a `Settings`-ben rögzített release taghez
tartozó assetet letölti és kicsomagolja a `tools/llama-cpp/{tag}/`
könyvtárba.

- **`ENGINE_TAG`** (alapérték: `b12816`): a rögzített llama.cpp release tag —
  reprodukálhatóság miatt az azonos gép mindig ugyanazt a buildet használja.
  Az aktuális tag itt található:
  <https://github.com/ggml-org/llama.cpp/releases> (pl. `b12816`).
- **`ENGINE_DIR`** (alapérték: `tools/llama-cpp`): a telepítési könyvtár;
  tag-enkénti almappával, verzióváltásnál a régi mappa kézzel törölhető.
- **`--backend {auto,cpu,vulkan,cuda}`**: a felismerés felülírása — pl.
  Vulkan-képes gépen `vulkaninfo` hiányában a cpu build jön létre; ilyenkor
  `--backend vulkan` kényszeríti a vulkan buildet.
- **`--force`**: újraletöltés, ha a motor már letöltve van.
- **Újrafelhasználás**: azonos tag esetén a parancs nem tölt le újra.

**Igények:** az első letöltéshez internet és GitHub-elérés kell; a cpu/vulkan
build jellemzően ~40 MB, a cuda build (cudarttal együtt) nagyobb, tag-enkénti
almappában (a `tools/` könyvtár nincs verziókezelve). A leendő lokális
futtatáshoz a korpusz méretétől függően 2–8 GB együttes RAM ajánlott.

**Korlátok:** a letöltött build integritása a HTTPS szállításra és a
kicsomagolás beépített ellenőrzésére épül, checksum-ellenőrzés nincs (a
llama.cpp release nem publikál sha256 összefoglalót). A GitHub API névtelen
hívása óránként 60 kérésre van korlátozva — a parancs kézi, alkalmi futtatásra
készült. Az embedding-végpont (a motor gyakorlati használata) külön
change-ben épül erre az alapra.
