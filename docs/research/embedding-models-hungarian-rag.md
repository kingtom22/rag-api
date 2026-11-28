# Embedding model choice for the Hungarian legal RAG corpus

*Researched 2026-11-27, updated same day after the runtime decision: the local serving stack is **llama.cpp** (GGUF), so llama.cpp support is a hard requirement, not a nice-to-have. Data pulled live from Hugging Face model cards/metadata (via Firecrawl hub tools), the ggml-org GGUF catalog, llama.cpp sources/issues, and vendors' published benchmark tables. Benchmarks are vendor-reported; MTEB v1 vs v2 scores are **not** directly comparable (different task mixes) — treat cross-model differences under ~3 points as noise. Per-language Hungarian MTEB numbers were not scraped (the leaderboard is a JS app).*

> **Follow-up 2026-11-28:** per-language numbers + a 4-model benchmark comparison are in [embedding-benchmarks-4-models.md](embedding-benchmarks-4-models.md). Corrections from it: MIRACL's 18 languages and Snowflake's CLEF eval (EN/FR/ES/IT/DE) do **not** include Hungarian — the "Hungarian included" notes below are wrong. The only direct Hungarian retrieval benchmark found is MTEB Belebele (`hun_Latn-hun_Latn`): **bge-m3 94.36 > arctic-l-v2.0 92.83 > embeddinggemma-2 88.27 > Qwen3-0.6B 87.14** (current repo pin ranks last of the four).

Scope: picking a **free, local, multilingual embedding model** for the assignment's RAG component. The corpus is Hungarian statutory text (Munka törvénykönyve, Ptk., Flt., …) — Hungarian retrieval quality, RAM footprint for a laptop run, and **llama.cpp/GGUF support** are the deciding factors. The assignment's free/local mode must run the whole pipeline (incl. embeddings) without paid API keys.

## Candidates compared

| Model | Loadable params | Dims | Max ctx | MTEB Multiling. | License | llama.cpp / GGUF | Hungarian |
|---|---|---|---|---|---|---|---|
| [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | 596M | 1,024 (MRL→32) | 32,768 | 64.33 (v1) | Apache-2.0 | ✅ official [GGUF](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF), documented `--embeddings` usage | ✅ 100+ langs |
| [google/embeddinggemma-2](https://huggingface.co/google/embeddinggemma-2) (text-only config) | 270M (744M total incl. vision+audio towers) | 768 (MRL→128) | 8,192 | 61.36 (v2, text-only) | Apache-2.0 | ✅ official [ggml-org GGUF](https://huggingface.co/ggml-org/embeddinggemma-2-GGUF), `llama serve -hf ggml-org/embeddinggemma-2-GGUF` | ⚠️ "100+ langs", no fixed list |
| [microsoft/harrier-oss-v1-270m](https://huggingface.co/microsoft/harrier-oss-v1-270m) | 268M | 640 | 32,768 | **66.5** (v2) | MIT | ⚠️ community GGUF only ([Seneelya](https://huggingface.co/Seneelya/harrier-oss-v1-270m-GGUF), [cstr](https://huggingface.co/cstr/harrier-270m-GGUF)); tested on llama.cpp b10054+, but converter patches are **not mainline** | ✅ explicit `hu` tag |
| [microsoft/harrier-oss-v1-0.6b](https://huggingface.co/microsoft/harrier-oss-v1-0.6b) | 596M | 1,024 | 32,768 | **69.0** (v2) | MIT | ⚠️ same community-GGUF situation | ✅ explicit `hu` tag |
| [nomic-ai/nomic-embed-text-v2-moe](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe) | 475M (305M active) | 768 (MRL→256) | **512** | ~62 (v1-era); MIRACL 65.8 | Apache-2.0 | ✅ mainline `nomic-bert-moe` arch + official [GGUF](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe-GGUF); early eval bug [#13534](https://github.com/ggml-org/llama.cpp/issues/13534) predates the merged support | ✅ 101 langs |
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | 568M | 1,024 | 8,192 | MIRACL 69.2 | MIT | ✅ long-supported XLMRoberta embeddings; community GGUFs (e.g. gpustack) | ✅ proven on EU langs |

Notes per model:

- **Qwen3-Embedding-0.6B** — 100+ languages, 32k context, instruction-aware (vendor: instructions add 1–5%), MRL down to 32 dims. Official GGUF from Qwen, first-class llama.cpp embedding support, mature and widely deployed (6.6M downloads/30d).
- **embeddinggemma-2** — the "270m/440m/570m" sizes are **modality variants of one multimodal model**: 270M = text-only, 440M = +image encoder, 570M = +audio encoder (744M total with all towers). For this corpus you load the text-only 270M config. 8K context (v1 had 2K), mean pooling, MRL to 128, and now **Apache-2.0** (v1 was Gemma-licensed). Official ggml-org GGUF = the smoothest llama.cpp path of the whole list. Trade-off: text-only MTEB multilingual is the weakest of the group (61.36), and Google still declines to guarantee a language list — validate Hungarian before committing.
- **harrier-oss-v1** — Microsoft's Gemma3-architecture embedding family (decoder-only, last-token pooling, L2-norm, instruction-aware; the 270m/0.6b are distilled). Best published quality-per-parameter of the group, MIT, Hungarian explicitly tagged. But on llama.cpp it exists **only via community GGUFs** — the GGUF author had to patch `convert_hf_to_gguf.py` (tokenizer pre-tokenizer hash + a vocab-size assertion) to produce them, and those patches are not merged mainline. Runs (`llama-server --embeddings -m harrier-270m-q8_0.gguf`, tested on b10054+), but a single-maintainer conversion is a real supply-chain risk for a graded take-home.
- **nomic-embed-text-v2-moe** — first MoE embedder, Apache-2.0, 101 languages. llama.cpp now ships `nomic-bert-moe` in mainline and Nomic publishes the official GGUF; the May-2025 eval bug (#13534) is from build 5372, before support landed — use a current build. Still constrained by the 512-token max sequence, and its multilingual score sits a tier below Qwen3-0.6B/harrier.
- **bge-m3** — the conservative benchmark-warhorse: best MIRACL score in its class (69.2; ~~Hungarian included~~ — corrected 2026-11-28: MIRACL has no Hungarian), 8K context, MIT, XLMRoberta supported in llama.cpp since 2024. Only community GGUFs, but that conversion path is long-stabilized.

## Additional candidates (llama.cpp-focused sweep, 2026-11-27)

| Model | Params | Max ctx | Multilingual evidence | License | llama.cpp status |
|---|---|---|---|---|---|
| [Snowflake/snowflake-arctic-embed-l-v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-l-v2.0) | 568M (303M non-emb) | 8,192 (builds on bge-m3-retromae) | MIRACL + **CLEF** (CLEF eval covers EN/FR/ES/IT/DE only — no Hungarian); Snowflake reports it beating bge-m3-class models | Apache-2.0 | ⚠️ community GGUFs ([infosecinnovations](https://huggingface.co/infosecinnovations/snowflake-arctic-embed-l-v2.0-GGUF), Casual-Autopsy, hherb), `llama-server -hf …:Q8_0 --embeddings`; roberta-family arch, multiple independent conversions |
| [Snowflake/snowflake-arctic-embed-m-v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v2.0) | 307M | 8,192 | same suite, smaller | Apache-2.0 | ⚠️ community GGUFs only |
| [intfloat/multilingual-e5-large(-instruct)](https://huggingface.co/intfloat/multilingual-e5-large) | 560M | **512** | the historically most-proven open embedder for Hungarian/EU retrieval (MIRACL ~66) | MIT | ✅ XLMRoberta mainline since 2024, abundant GGUFs; instruct variant needs its `Query:` prompt |
| [Alibaba-NLP/gte-multilingual-base](https://huggingface.co/Alibaba-NLP/gte-multilingual-base) | 305M | 8,192 | MIRACL 66.1, 70+ langs | Apache-2.0 | ❌ custom `new-impl` arch, no mainline support / GGUF path found |
| [jinaai/jina-embeddings-v5-text-nano](https://huggingface.co/jinaai/jina-embeddings-v5-text-nano) | 212M | 8,192 | strong multilingual, MRL 32–768 | ❌ **CC-BY-NC-4.0** | ❌ custom `JinaEmbeddingsV5Model` arch, no GGUF; non-commercial license rules it out anyway |

A 2026-landscape sweep surfaced no other major *open, multilingual, llama.cpp-capable* embedders beyond the table above (closed/API models — Cohere, OpenAI, Voyage — are out of scope for the free/local mode).

## Recommendation for this repo (llama.cpp runtime)

1. **Default: `Qwen3-Embedding-0.6B` official GGUF.** First-class llama.cpp embedding support, strong multilingual scores (64.33 v1; harrier's higher v2 numbers come from a different benchmark mix), 32k context (chunking freedom), Apache-2.0, ~640 MB. Best quality/risk ratio for a graded take-home.
2. **Strongest Hungarian-quality challenger: `bge-m3`** — best MIRACL-class score (69.2), 8K ctx, MIT, battle-tested llama.cpp support; the historically safest pick for EU-language retrieval.
3. **Also strong: `snowflake-arctic-embed-l-v2.0`** — bge-m3's architecture with newer training, evaluated on CLEF (EN/FR/ES/IT/DE — no Hungarian), 8K ctx, Apache-2.0; runs via community GGUFs (lower conversion risk than harrier: plain roberta-family arch, several independent converters). Use `m-v2.0` (307M) if RAM is tight.
4. **RAM-tight fallback: `embeddinggemma-2` text-only (270M)** via the official ggml-org GGUF (`llama serve -hf ggml-org/embeddinggemma-2-GGUF`). Smoothest install, 8K context, Apache-2.0 — but weakest multilingual score of the group and no guaranteed Hungarian list, so run the sanity check first.
5. **Quality upgrade (accepted risk): `harrier-oss-v1-270m`** — MTEB v2 66.5 at 268M is the best quality-per-byte here and Hungarian is explicitly tagged, but the only llama.cpp path is a community GGUF whose converter patches are not mainline. Pin the exact GGUF file (sha/revision) in the README if used.
6. **Skip for this corpus: nomic-embed-text-v2-moe** (512-token ceiling + mid-tier multilingual score; the MoE efficiency buys nothing at this scale), **harrier-0.6b** (69.0 v2 is tempting, but doubles RAM over the 270m for a demo corpus and inherits the same community-GGUF risk), **multilingual-e5-large** (512-token ceiling, superseded by bge-m3/arctic-v2), **gte-multilingual-base** and **jina-v5-nano** (no llama.cpp support; jina also CC-BY-NC).

Whatever is chosen: keep a tiny Hungarian retrieval sanity check (3–5 question→expected-§ pairs) as a marked integration test, since vendor multilingual scores are aggregates and Hungarian legal phrasing is the actual test.

## Sources

- Model cards + hub metadata: HF pages linked in the table (retrieved via `huggingface-co/hub/model` and `hub/card`, 2026-11-27).
- EmbeddingGemma v1 language coverage: [HF discussion #34](https://huggingface.co/google/embeddinggemma-300m/discussions/34) — Google: trained on 100+ languages, no fixed supported list.
- EmbeddingGemma 2 modality sizes/pooling/benchmarks: [google/embeddinggemma-2 card](https://huggingface.co/google/embeddinggemma-2); official llama.cpp GGUF: [ggml-org/embeddinggemma-2-GGUF](https://huggingface.co/ggml-org/embeddinggemma-2-GGUF).
- llama.cpp nomic-bert-moe support: [src/models/nomic-bert-moe.cpp](https://github.com/ggml-org/llama.cpp/blob/master/src/models/nomic-bert-moe.cpp), official [nomic-ai/nomic-embed-text-v2-moe-GGUF](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe-GGUF), historical eval bug [#13534](https://github.com/ggml-org/llama.cpp/issues/13534).
- harrier GGUF status: [Seneelya/harrier-oss-v1-270m-GGUF](https://huggingface.co/Seneelya/harrier-oss-v1-270m-GGUF) — tested with llama.cpp b10054+; documents non-mainline converter patches (tokenizer hash, vocab-size assertion).
- Qwen3 official GGUF: [Qwen/Qwen3-Embedding-0.6B-GGUF](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF).
- Arctic Embed 2.0: [Snowflake engineering blog](https://www.snowflake.com/en/blog/engineering/snowflake-arctic-embed-2-multilingual/) and [model card](https://huggingface.co/Snowflake/snowflake-arctic-embed-l-v2.0) (bge-m3-retromae base, MIRACL/CLEF evals, 8K ctx); community GGUF with llama.cpp usage: [infosecinnovations/snowflake-arctic-embed-l-v2.0-GGUF](https://huggingface.co/infosecinnovations/snowflake-arctic-embed-l-v2.0-GGUF).
- ggml-org's own GGUF catalog for embeddings (only embeddinggemma-2/300m, bge-small-en, jina-v2 code/en — most other embedders rely on vendor/community GGUFs): HF `ggml-org` org listing, task=feature-extraction.
- jina-embeddings-v5-text-nano license/arch: [jina.ai model page](https://jina.ai/models/jina-embeddings-v5-text-nano/) (CC-BY-NC-4.0) and HF hub metadata (custom `JinaEmbeddingsV5Model`).
- llama.cpp embeddings tutorial (supported flow incl. e5/roberta-family): [discussion #7712](https://github.com/ggml-org/llama.cpp/discussions/7712).
- Independent multilingual comparisons: [OpenAI vs open-source multilingual embeddings](https://medium.com/data-science/openai-vs-open-source-multilingual-embedding-models-e5ccb7c90f05) (BGE-M3 best avg), [r/LocalLLaMA on EU languages](https://www.reddit.com/r/LocalLLaMA/comments/1chqkph/best_open_source_embedding_models_for_eu_languages/) (mE5-large-instruct, bge-m3).
- Raw search/card JSON retained in `.firecrawl/search-*.json`, `.firecrawl/{hf,card}-*.json`, `.firecrawl/gguf-*.md`.
