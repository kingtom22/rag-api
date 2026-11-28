# HUMANS.md

Saját jegyzetek a konverzióról és a korpuszról. Ez a fájl a kezedben van:
az agent ne írja felül, csak akkor vegye figyelembe, ha kifejezetten hivatkozol rá.

(Az agenteknek szóló tények és döntések az AGENTS.md-ben vannak.)

itt a forráskód fő mappája, tdd-vel fejlesztettem először csináltam pár end to end testet, mert az agentic fejlesztésnél ez nagyon fontos hogy tudja magát ellenőrizni az agent, utána fejlesztem le a rag megoldást

local llama.cpp engine: egy amd 5000-es szériáju laptop cpu-m van, azon fogom futtatni az embedding modelt a nyelvi modelt meg apin keresztül openai completions api-t használok. A lokális llm futtatást csak dokumentálom és hozzáadom a cli-hez, ezen a hardware-en kis modeleket sem érdemes futtatni mert a memória sávszélesség csak 50 GB/s ami itt a szűk keresztmetszet és azzal kb 400 token generálás 1 két percbe is telne, ami a fejlesztéshez nagyon kényelmetlen

olyan embedding modelt válsztottam ami jó multilingual benchamrkokon (MTEB), itt szoktam nézni a modeleket:
https://huggingface.co/spaces/mteb/leaderboard

néztem még hogy a jogi szövegeken hogy teljesít.
szóba jött még ~600m paraméterszámú model ami llama.cpp ben támogatott:
 - snowflake-arctic-embed-l-v2.0
 - bge-m3
 - embeddinggemma-2
az ezekról szóló kutatásaim a docs/reseach mappában találhatóak

 llm-nek jó glm 5.3 flash-t használtam a z.ai előfizetésemből de jobb lett volna a glm 5.3 legal ami egy jogi szövegekre fine-tuneolt model

## 5. Konkurens felhasználók és skálázhatóság

- Kérések elkülönítése: hogyan kerülöd el a megosztott, módosítható állapotból adódó hibákat és a felhasználói adatok keveredését?

- Párhuzamos végrehajtás: hol lehet blokkoló művelet, és mikor használnál aszinkron hívást, worker folyamatot vagy háttérfeladatot?
- Erőforráskorlátok: hogyan kezelnéd a modellhívások egyidejűségét, az API-limiteket, az időtúllépést, az átmeneti hibákat és a túlterhelést?
- Több alkalmazáspéldány: mi maradhat állapotmentes, és milyen adatokat vagy indexeket kellene megosztott, tartós tárolóba helyezni?
- Szűk keresztmetszetek: mit tartasz a fő korlátnak, milyen metrikákat figyelnél, és milyen sorrendben fejlesztenél tovább?
