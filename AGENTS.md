# AGENTS.md

This repo is a solution to a take-home assignment for a Medior/Senior Backend Developer position: a Python backend application with a simple RAG (question-answering) component. The goal is to demonstrate software engineering skill — sound architecture, reliable integration, testability, reproducibility — not AI sophistication.

The full task description is the source of truth: read [feladatkiiras.md](feladatkiiras.md) (Hungarian) before doing any work here. When the assignment and anything else in this repo disagree, the assignment wins.

Guiding priority, straight from the assignment: a smaller, fully working, well-reasoned solution beats a feature-heavy, hard-to-run system. Prefer the smallest change that fully satisfies a requirement, and document every deliberate simplification in the README.

## HUMANS.md konvenció

A repó mappáiban `HUMANS.md` fájlok vannak: a szerző kézzel írt személyes
jegyzetei (háttér, döntési okok, ötletek). Az agent ezeket nem írja felül és
nem módosítja, és csak akkor veszi figyelembe, ha a user kifejezetten hivatkozik
rá. Az agenteknek szóló tények és döntések az AGENTS.md-ekben élnek.

Helyszínek: `data/markdown/`, `source/`, `source/markdown/`, `src/rag_api/`,
`src/rag_api/rag/`.

## AI-generated blokk konvenció (README)

A README.md-t a szerző kézzel írja. Az agent által generált tartalom — szöveg,
táblázat, diagram — mindig `<!-- AI generated -->` és
`<!-- END AI generated -->` HTML-komment jelölők közé, és kizárólag azok közé
kerül; a jelölőkön kívüli szöveg a szerző sajátja, ott az agent csak explicit
kérésre változtat. A blokkon belül tárgyszerű stílus: parancsok, tények, rövid
indoklások — a meglévő blokkok a formátum mintapéldái.
