# AGENTS.md — source/

Forrásdokumentumok — magyar munkajogi korpusz. Nyers forrásanyag a RAG-korpuszhoz:
a magyar munkajog magot adó törvényei, **hatályos, egységes szerkezetű szöveggént**,
a net.jogtar.hu ingyenes Hatályos Jogszabályok Gyűjteményéből letöltve
(2026. november).

## Letöltött dokumentumok

| Fájlnév | Jogszabály | net.jogtar docid |
|---|---|---|
| `2012_ev_I_Mt` | 2012. évi I. törvény a munka törvénykönyvéről (Mt.) | `A1200001.TV` |
| `1991_ev_IV_Flt` | 1991. évi IV. törvény a foglalkoztatás elősegítéséről és a munkanélküliek ellátásáról (Flt.) | `99100004.TV` |
| `1993_ev_XCIII_Mvt` | 1993. évi XCIII. törvény a munkavédelemről (Mvt.) | `99300093.TV` |
| `1997_ev_LXXXIII_Ket` | 1997. évi LXXXIII. törvény a kötelező egészségbiztosítás ellátásairól (Ket.) | `99700083.TV` |
| `2006_ev_XL_Erdekegyeztetesi_tv` | 2006. évi XL. törvény a munkavállalói és munkáltatói érdekképviseleti szervezetekről és az érdekegyeztetésről | `A0600040.TV` |
| `2013_ev_LXXVII_Felnottkepzesi_tv` | 2013. évi LXXVII. törvény a felnőttképzésről | `A1300077.TV` |
| `2013_ev_V_Ptk` | 2013. évi V. törvény a Polgári Törvénykönyvről (Ptk.) | `A1300005.TV` |

Letöltési URL-ek: `https://net.jogtar.hu/getpdf?docid=<docid>` (PDF) és
`https://net.jogtar.hu/jogszabaly?docid=<docid>` (HTML).

## Formátumok és fontos megjegyzések

- **`pdf/`** — teljes hatályos szöveg, a `/getpdf` végpontról. A PDF-ek binárisak,
  ezért **git LFS alatt** trackingelődnek (lásd `.gitattributes`).
- **`html/`** — a jogszabály HTML-oldala. **Figyelem: a net.jogtar HTML-nézete
  nagy jogszabálynál csak az 1. „weboldalt” tartalmazza** (pl. az Mt.-nél kb. a
  §150-ig), a teljes szöveg a PDF-ben van. A HTML-emel jelentős oldalszerkezeti
  elemeket (menü, hirdetés-konfiguráció) is tartalmaz — a 2026-11-26-i döntés
  szerint a korpusz mégis kizárólag ebből készül (a részletek a
  `src/rag_api/AGENTS.md`-ben), a PDF-ek tartalékforrásként maradnak meg.
- A törvényszöveg maga nem szerzői jogi védelem alatt áll; a hatályos, egységes
  szerkezetű szöveg szerkesztése a Wolters Kluwer (net.jogtar) munkája, ingyenesen
  elérhető. Hivatalos alternatíva a Nemzeti Jogszabálytár (njt.jog.gov.hu).

## Nyitott tételek

- **Tbj. (1997. évi LXXX. tv.)** — hatályos szövege a net.jogtáron az
  újraközlés éve alatti docid alatt él, még feloldásra vár (NJT-vel
  megoldható). A táppénz/betegszabadság kérdésekhez a Ket. egyelőre elegendő.
- Implementáló rendeletek („C-lite” bővítés) jelöltjei a szövegkeresésben már
  felbukkantak: 5/1993. (XII. 26.) MüM rendelet (`99300005.MUM`),
  11/2020. (II. 7.) Korm. rendelet (`A2000011.KOR`), 11/2025. (IV. 30.) NGM
  rendelet (`A2500011.NGM`).
