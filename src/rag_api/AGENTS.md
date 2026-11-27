# AGENTS.md — src/rag_api/

A dokumentumkonverzió és a korpuszkészítés tényei. Döntés (2026-11-26): a korpusz **kizárólag a `source/html/` fájlokból** készül, bs4 (`html.parser`) + markdownify (ATX) pipeline-pel, spike-on validálva. PDF-konverter nincs; a PDF-ekről szóló kutatás a `docs/research/html-pdf-converter-tools.md`-ben marad referenciaként.

## A forrás HTML-fájlok szerkezete (mind a 7 ugyanaz a net.jogtar-sablon)

- A jogszabányszöveg a `<div id="tartalom" role="main">` belsejében van.
- A § karakter **`&#167;` entitásként** van kódolva — sima szövegkeresés/grep nullát talál, a bs4-parse után dekódolódik.
- Két §-jelölési forma: `N. §` (hat törvény) és `N:M. §` (Ptk) — minden §-ra épülő regex ezt a kettőt fedje.
- Hierarchia: `h2` = RÉSZ/KÖNYV, `h3` = fejezet, `h4` = témafejléc, a §-bekezdések `p`-k.

## Korpusz-korlát

A HTML-nézet **mindig csonka**: jogszabályonként csak az 1. weboldalt tartalmazza. Létező § a HTML-ben / a teljes szövegben: Mt. 296/1115, Flt. 47/986, Mvt. 90/685, Ket. 84/1525, Felnőttképzési tv. 33/380, Érdekegyeztetési tv. 5/9, Ptk. 1580 (N:M. forma). A teljes szöveg a `source/pdf/`-ben él, de nem része a korpusznak — a vágás a projekt README-jében dokumentálandó egyszerűsítés.

## A konverzió előtt levágandó zaj

`.timestatetext` div (Hatály-banner), Jogtár-gomb link, „Jelen dokumentum a jogszabály 1. weboldalát tartalmazza" sor, időállapot-váltó link, „Vissza az oldal tetejére", `a.lbjlink` change-marker linkek. A lábjegyzet-bulletlista („Beiktatta: …") a szöveg végén maradhat.
