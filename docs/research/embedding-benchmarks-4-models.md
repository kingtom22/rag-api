# Benchmark comparison: Qwen3-Embedding-0.6B vs embeddinggemma-2 vs bge-m3 vs snowflake-arctic-embed-l-v2.0

*Researched 2026-11-28. Question: which of these four open embedders is best for this repo's use case — a free/local llama.cpp RAG over **Hungarian statutory text** (Munka törvénykönyve, Ptk., Flt., …)? Follow-up to [embedding-models-hungarian-rag.md](embedding-models-hungarian-rag.md); this file adds **per-language benchmark data** that the earlier pass could not scrape (the MTEB leaderboard is a JS app — the official results repo is not).*

Primary sources used here:

- **Per-task, per-language scores**: the official MTEB results repo [`embeddings-benchmark/results`](https://github.com/embeddings-benchmark/results) — raw JSON per model revision. Revisions used: `BAAI__bge-m3@5617a9f`, `Qwen__Qwen3-Embedding-0.6B@b22da49`, `google__embeddinggemma-2@914f7f8`, `Snowflake__snowflake-arctic-embed-l-v2.0@edc2df7`. Metric shown is the task's main score (NDCG@10 for retrieval, accuracy for classification, F1 for bitext), ×100. Local copies: `.firecrawl/mteb/*.json`.
- **Vendor aggregates**: HF model cards (raw READMEs) and the [Snowflake Arctic Embed 2.0 blog](https://www.snowflake.com/en/blog/engineering/snowflake-arctic-embed-2-multilingual/) (`arctic-blog.md`, `qwen3-raw.md`, `card-*.json` in `.firecrawl/`).
- Vendor-reported numbers and MTEB-run numbers are **different evaluation pipelines** — compare within a table, not across tables.

## 1. Hungarian-specific benchmark data

**BelebeleRetrieval** is the only MTEB retrieval task with a Hungarian subset that all four models have results for (FLORES-200-based passage retrieval; `hun_Latn-hun_Latn` = Hungarian query vs Hungarian passages — the RAG retrieval direction):

| Model | Belebele hu→hu | Belebele en→hu | Belebele hu→en | MASSIVE-Intent hu (acc) | FLORES en↔hu (F1) |
|---|---:|---:|---:|---:|---:|
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | **94.36** | **91.87** | **92.00** | **65.03** | 100 / 100 |
| [Snowflake/snowflake-arctic-embed-l-v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-l-v2.0) | 92.83 | 89.47 | 90.20 | 62.31 | 99.4 / 99.7 |
| [google/embeddinggemma-2](https://huggingface.co/google/embeddinggemma-2) (text-only) | 88.27 | 85.11 | 90.90 | 56.62 | 98.4 / 99.3 |
| [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | 87.14 | 77.46 | 88.44 | 59.16 | 99.9 / 99.7 |

Reading: **bge-m3 wins every Hungarian subset**, arctic-l-v2.0 is a consistent second, embeddinggemma-2 mid, and Qwen3-0.6B — the repo's current default — is **last on Hungarian retrieval** (−7.2 pts vs bge-m3 on hu→hu; −14.4 on en→hu). FLORES is at ceiling (~99–100) and doesn't discriminate; it only rules out broken Hungarian tokenization.

Caveats: single benchmark family, zero-shot for all four (none fine-tuned on Belebele as far as the cards disclose); MTEB applies each model's standard query prompt, so numbers carry ~1–3 pts of prompt sensitivity; Qwen3 is instruction-aware and its vendor numbers assume a task instruction — the penalty shown here may partly reflect that.

## 2. Closest available proxies (no Hungarian subset exists in these)

| Model | WikipediaRetrieval **fi** (agglutinative proxy) | WikipediaRetrieval avg (16 langs) | MIRACL (MTEB run) | MIRACL-HardNegatives (18-lang avg) |
|---|---:|---:|---:|---:|
| bge-m3 | 91.77 | 89.87 | 71.07 — **3 langs only** (ru/fa/th) | — |
| arctic-l-v2.0 | **92.41** | **90.50** | 66.11 (full 18 langs) | — |
| embeddinggemma-2 | 89.84 | 89.47 | — | 66.14 (harder task variant — not comparable to plain MIRACL) |
| Qwen3-0.6B | 86.70 | 87.13 | 74.66 — **1 lang only** (th) | — |

WikipediaRetrievalMultilingual has **no Hungarian** (16-language task: bg bn cs da de en fa fi hi it nl pt ro sr no sv). Finnish is the best structural proxy for Hungarian (agglutinative, rich morphology, vowel harmony) — arctic leads, bge-m3 close second, Qwen3 last again. The partial MIRACL submissions (bge-m3: 3 langs, Qwen3: 1 lang) make cross-model MIRACL averages from the results repo meaningless; use vendor numbers below instead.

## 3. Vendor-reported aggregates (their own pipelines, included for completeness)

| Model | Vendor aggregate | Note |
|---|---|---|
| Qwen3-Embedding-0.6B | MTEB Multilingual (v1) **64.33** | model card README; series leads the aggregate boards |
| embeddinggemma-2 | MTEB Multilingual (**v2**) **61.36** (text-only) | card table; v1/v2 mixes are not comparable |
| bge-m3 | MIRACL avg **69.2** (18 langs) | card/paper ([arXiv:2402.03216](https://arxiv.org/pdf/2402.03216), corrected 2024-07-01 eval) |
| arctic-l-v2.0 | BEIR(15) 55.6 · MIRACL(4) 55.8 · CLEF-Focused 52.9 · CLEF-Full 54.3 | card table; **bge-m3 row in the same table: MIRACL(4) 56.8, CLEF 40.8/41.3** |

**Correction to the earlier research file:** Snowflake's CLEF eval covers **only EN/FR/ES/IT/DE** — their blog states it licenses "the 2000–2003 test suite for CLEF" and scores "average across German, English, Spanish, French and Italian". No Hungarian. Same for MIRACL: its 18 languages (ar bn de en es fa fi fr hi id ja ko ru sw te th yo zh) **do not include Hungarian**. So neither vendor suite directly evidences Hungarian quality — the Belebele numbers in §1 are the only direct Hungarian retrieval evidence.

## 4. Runtime fit for this repo (llama.cpp GGUF, laptop RAM, Chroma index)

| | Qwen3-0.6B | embeddinggemma-2 | bge-m3 | arctic-l-v2.0 |
|---|---|---|---|---|
| Loaded params / dims / max ctx | 596M / 1024 (MRL→32) / **32k** | 270M (text) / 768 (MRL→128) / 8k | 568M / 1024 / 8k | 568M (303M non-emb) / 1024 (MRL→256) / 8k |
| License | Apache-2.0 | Apache-2.0 | MIT | Apache-2.0 |
| GGUF source | ✅ official [Qwen GGUF](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF) — **currently pinned** in `Settings` (Q8_0 @370f27d) | ✅ official [ggml-org GGUF](https://huggingface.co/ggml-org/embeddinggemma-2-GGUF) | ⚠️ community GGUFs only (long-stabilized XLMRoberta path) | ⚠️ community GGUFs only (multiple independent) |
| Q8_0 disk/RAM | ~0.6 GB | ~0.3 GB | ~0.6 GB | ~0.6 GB |
| Query prompt needed | instruction recommended (vendor: +1–5%) | task-instruction prefix recommended | **none** (symmetric) | **required** on queries only (`Represent this sentence for searching relevant passages:`) |
| Switch cost here | — | reindex (dims 768 vs 1024) | reindex; plain text client works as-is | reindex + query-prefix handling in the embed client |

## 5. Conclusion for this use case

1. **Hungarian retrieval quality (only direct evidence, §1): bge-m3 > arctic-l-v2.0 > embeddinggemma-2 > Qwen3-0.6B.** The current repo default (Qwen3) ranks last of the four on Hungarian subsets, despite topping aggregate multilingual boards (64.33) — the aggregate doesn't track Hungarian specifically.
2. **bge-m3 is also the cheapest to adopt correctly**: no query prompt (works with the existing plain-text embed client), MIT, 8k context, battle-tested llama.cpp support. Costs: community GGUF instead of a vendor build, and a reindex (same 1024 dims, so only re-embedding of the corpus is needed; `EMBEDDING_MODEL_REPO/_FILE/_REVISION` pin update).
3. **arctic-l-v2.0** is the strongest aggregate-quality challenger (best wiki-fi, CLEF out-of-domain robustness) but requires a query prefix on queries only — a code change in the embedding path — and also a community GGUF.
4. **embeddinggemma-2** remains the RAM-cheapest, smoothest-install option, mid-tier Hungarian (~6 pts behind bge-m3).
5. Whatever is pinned: the 3–5 question→§ Hungarian retrieval sanity check (already recommended in the earlier file) stays the deciding test, because Belebele Hungarian ≠ statutory Hungarian.

Practical default going forward: **bge-m3 (Q8_0 GGUF from a reputable community converter, revision pinned) as the quality pick; keep Qwen3 as the documented fallback** if the bge-m3 GGUF conversion shows any numerical issue.

## Sources

- MTEB per-task JSONs: https://raw.githubusercontent.com/embeddings-benchmark/results/master/results/{`BAAI__bge-m3`/5617a9f, `Qwen__Qwen3-Embedding-0.6B`/b22da49, `google__embeddinggemma-2`/914f7f8, `Snowflake__snowflake-arctic-embed-l-v2.0`/edc2df7}/{WikipediaRetrievalMultilingual,MIRACLRetrieval,MIRACLRetrievalHardNegatives,MKQARetrieval,BelebeleRetrieval,STS22.v2,FloresBitextMining,MassiveIntentClassification}.json (retrieved 2026-11-28; local: `.firecrawl/mteb/`, extracted summary: `.firecrawl/mteb/hungarian-comparison.json`).
- Qwen3 card (64.33, MTEB Multilingual v1): https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/raw/main/README.md (`.firecrawl/qwen3-raw.md`).
- embeddinggemma-2 card (61.36 v2 text-only, MRL table): cached scrape `.firecrawl/card-gemma2.json` (huggingface.co/google/embeddinggemma-2).
- Snowflake card + blog (BEIR/MIRACL(4)/CLEF tables; **CLEF = EN/FR/ES/IT/DE only**): `.firecrawl/card-arctic.json`, `.firecrawl/arctic-blog.md` (https://www.snowflake.com/en/blog/engineering/snowflake-arctic-embed-2-multilingual/).
- bge-m3 card/paper (MIRACL 69.2 corrected eval): https://huggingface.co/BAAI/bge-m3/raw/main/README.md and https://arxiv.org/pdf/2402.03216.
- GGUF availability re-checked via HF API search, 2026-11-28 (bge-m3, arctic: community; qwen3/gemma2: vendor).
- MIRACL 18-language list (no Hungarian): MIRACLRetrieval eval subsets in the results repo files above.
