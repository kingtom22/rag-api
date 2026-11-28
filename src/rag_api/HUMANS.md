# HUMANS.md

Saját jegyzetek a konverzióról és a korpuszról. Ez a fájl a kezedben van:
az agent ne írja felül, csak akkor vegye figyelembe, ha kifejezetten hivatkozol rá.

(Az agenteknek szóló tények és döntések az AGENTS.md-ben vannak.)

itt a forráskód fő mappája, tdd-vel fejlesztettem először csináltam pár end to end testet, mert az agentic fejlesztésnél ez nagyon fontos hogy tudja magát ellenőrizni az agent, utána fejlesztem le a rag megoldást

local llama.cpp engine: egy amd 5000-es szériáju laptop cpu-m van, azon fogom futtatni az embedding modelt a nyelvi modelt meg apin keresztül openai completions api-t használok. A lokális llm futtatást csak dokumentálom és hozzáadom a cli-hez, ezen a hardware-en kis modeleket sem érdemes futtatni mert a memória sávszélesség csak 50 GB/s ami itt a szűk keresztmetszet és azzal kb 400 token generálás 1 két percbe is telne, ami a fejlesztéshez nagyon kényelmetlen

olyan embedding modelt válsztottam ami jó multilingual benchamrkokon (MTEB), itt szoktam nézni a modeleket:
https://huggingface.co/spaces/mteb/leaderboard

néztem még hogy a jogi szövegeken hogy teljesít.
