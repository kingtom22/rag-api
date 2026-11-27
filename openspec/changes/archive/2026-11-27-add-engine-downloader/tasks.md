# Tasks

## 1. Konfiguráció és felismerési logika

- [x] 1.1 `Settings` bővítése `engine_tag` és `engine_dir` mezőkkel, `.env.example` frissítése; ellenőrzés: a `tests/test_config.py` új tesztje zöld az alapértékekre
- [x] 1.2 Új `src/rag_api/engine/` modul: tiszta `detect_backend` függvény injektálható probe-okkal (`nvidia-smi` → cuda, `vulkaninfo` → vulkan, különben cpu; macOS → macos asset); ellenőrzés: egységtesztek a design D1 forgatókönyveire (Windows+x64+vulkan, Linux+cuda, probe-nélküli cpu, macOS, nem támogatott kombináció → hiba), GPU és hálózat nélkül futnak

## 2. Asset-feloldás és letöltés

- [x] 2.1 Release-metaadat lekérés (`releases/tags/{tag}`) és mintaillesztéses asset-kiválasztás; ellenőrzés: egységtesztek rögzített (fixture) API-válaszból — egyező minta megtalálja az assetet, nem egyező minta nevesített hibát ad az elérhető assetek listájával
- [x] 2.2 Letöltés ideiglenes fájlba + atomi átnevezés + kicsomagolás (`zipfile`/`tarfile`) ide: `{engine_dir}/{tag}/`, majd `engine.json` marker; ellenőrzés: egységteszt helyi fixture archívumból kicsomagol, marker keletkezik, megszakadt letöltés (temp maradvány) nem hagy részleges tag-alkönyvtárat
- [x] 2.3 CUDA build választásnál a hozzá tartozó `cudart` asset letöltése és kicsomagolása; ellenőrzés: egységteszt fixture válaszból mindkét asset feldolgozása zöld
- [x] 2.4 Hálózati/API hibák kezelése nevesített üzenettel és nem nulla kilépési kóddal; ellenőrzés: egységteszt hálózati hiba-szimulációval

## 3. CLI bekötés

- [x] 3.1 `rag-api engine download` alparancs `--backend {auto,cpu,vulkan,cuda}` és `--force` kapcsolókkal, az újrafelhasználási döntés a markeren alapul (azonos tag → kihagyás, üzenettel); ellenőrzés: CLI-teszt (mockolt letöltővel) a három spec-forgatókönyvre: ismételt futtatás kihagy, `--force` újraletölt, érvénytelen tag hibát ad
- [x] 3.2 Záró üzenet a `llama-server` elérési útjával, asset nevével és méretével; ellenőrzés: CLI-teszt kimenet-ellenőrzéssel

## 4. Dokumentáció és kézi integrációs próba

- [x] 4.1 `.gitignore`: `tools/` kizárása; ellenőrzés: `git status` nem mutatja a letöltött motort
- [x] 4.2 README szakasz: lokális motor beszerzése (parancs, `engine_tag` jelentése, hogyan található az aktuális tag, várható helyigény kb. néhény száz MB, hálózati igény az első letöltéshez, korlát: checksum-ellenőrzés nincs); ellenőrzés: a dokumentált parancs szó szerint futtatható
- [x] 4.3 Kézi integrációs próba Windows x64-en: `rag-api engine download` → a kicsomagolt `llama-server.exe` létezik és a `--version` hívás válaszol; ellenőrzés: parancskimenet bemásolva a change megjegyzésébe

## Workflow follow-up

- Archiválás a projekt review-elvárásainak teljesülése után (`openspec archive`).
- Az archivált eredmény ellenőrzése (`openspec list --specs` tartalmazza a `model-engine`-t).
