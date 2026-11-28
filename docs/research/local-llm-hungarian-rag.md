# Local answer-generation LLM for the Hungarian legal RAG (next to Qwen3-Embedding)

*Researched 2026-11-27. Data pulled live from Hugging Face model cards/metadata (Firecrawl hub tools), vendor blogs and llama.cpp references. **Hardware context (verified on the actual machine via CIM):** Lenovo 82LN laptop, AMD Ryzen 7 5700U (8C/16T, Zen 2), Radeon Vega 8 iGPU (2 GB UMA, shared), **16 GB DDR4 total (~13.9 GiB usable, ~4.6 GB free with the desktop running)**, Windows 11 Pro, WSL2 Ubuntu (version 2) — `.wslconfig` has **no memory override, so WSL2 is capped at ~50% of RAM ≈ 7.4 GB**. No llama.cpp/Ollama install found yet. Bandwidth is DDR4-class (~50 GB/s): expect roughly 3–6 tok/s generation on a 4B Q4 model, ~5–9 tok/s on a 2B, with iGPU offload. Candidates evaluated for: Hungarian answer quality, GGUF + mainline llama.cpp support, license, memory budget next to `qwen3-embedding:0.6b` (~0.6 GB).*

## User-listed candidates

| Model | Params / ctx | License | GGUF source | Hungarian? | Verdict for this corpus |
|---|---|---|---|---|---|
| [openbmb/MiniCPM5-2B](https://huggingface.co/openbmb/MiniCPM5-2B) | 2.5B / 131k | Apache-2.0 | ✅ vendor GGUF | ⚠️ no multilingual claims; MiniCPM lineage is zh/en-centric | Fastest viable option (Q4_K_M ~1.6 GB); only if the Hungarian sanity test passes |
| [ornith-ai/Ornith-1.5-9B](https://huggingface.co/ornith-ai/Ornith-1.5-9B) | 9B / 256k | MIT | ✅ vendor GGUF (5.2M dl/30d) | ⚠️ inherits Qwen3.5 (201 langs) + Gemma4, but post-training targets **coding/agent benchmarks** (SWE-bench, Terminal-Bench) | Out: wrong tool for cite-and-answer QA, and 9B Q4 ≈ 5.5–6 GB **exceeds the WSL2 default memory cap** alongside the embedding model; ~2–4 tok/s on Vega 8 |
| [KRAFTON/Raon-1-nano](https://huggingface.co/KRAFTON/Raon-1-nano) | 3.1B dense (hybrid linear attn) / 262k | Apache-2.0 | ✅ vendor GGUF/MLX/LiteRT | ❌ **trained on Korean and English only** | Out |
| [LiquidAI/LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B) | 1.7B tri-hybrid / 256k | "other" (Liquid open-weight terms) | ✅ vendor GGUF + llama.cpp docs | ❌ **card's language list has no Hungarian** (en, ar, zh, fr, de, it, ja, ko, pt, es, vi, th, id, hi, ru…) | Out |

## Better-fitting finds (sweep for more)

| Model | Params / ctx | License | llama.cpp | Why it fits |
|---|---|---|---|---|
| [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen) (instruct; family: 0.8B/2B/4B/9B/35B-A3B) | 4B hybrid (Gated DeltaNet + softmax) / 262k | Apache-2.0 | ✅ mainline hybrid arch, GGUFs from Qwen/Ollama/unsloth | **201 languages incl. Hungarian** (vendor claim), small-family sizing, same ecosystem as the chosen Qwen3-Embedding |
| **Gemma 4 E4B / E2B** (QAT edge builds) | ~4B/~2B effective / long ctx | Gemma terms | ✅ native from launch (llama.cpp + vLLM) | Gemma lineage explicitly covers Hungarian (140+ languages); QAT variants are made for exactly this hardware class |
| [Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | 4B / 262k | Apache-2.0 | ✅ long-proven, GGUFs everywhere | Safe fallback if the Qwen3.5 hybrid arch misbehaves on a given llama.cpp/Vulkan build |

A Hungarian-specific open LLM sweep surfaced nothing credible (no maintained Hungarian instruct model with GGUF beats the big multilingual families).

## Recommendation (16 GB / Vega 8 reality-checked)

Memory budget next to `qwen3-embedding:0.6b` (~0.6 GB), inside the ~7.4 GB WSL2 default cap (or Windows host if run natively):

| Configuration | Weights | + embedding + KV | Fits WSL2 default cap? |
|---|---|---|---|
| **Qwen3.5-4B** Q4_K_M | ~2.4 GB | ~3.2 GB | ✅ with room to spare (hybrid arch = tiny KV) |
| **MiniCPM5-2B** Q4_K_M | ~1.6 GB | ~2.3 GB | ✅ most comfortable, fastest tokens |
| **Gemma 4 E2B** QAT | ~2.5–3 GB | ~3.5 GB | ✅ |
| **Gemma 4 E4B** QAT | ~4–4.5 GB | ~5.2 GB | ⚠️ tight — run natively on Windows, close desktop apps |
| any 9B Q4 (Qwen3.5-9B, Ornith) | ~5.5–6 GB | ~6.8–7.3 GB | ❌ over the default cap; only with a `.wslconfig` bump, and too slow on Vega 8 |

1. **Default: Qwen3.5-4B (Q4_K_M).** Only candidate pairing explicit 201-language coverage (Hungarian included) with Apache-2.0, vendor GGUF, mainline llama.cpp support and a memory profile that fits this laptop. Same ecosystem as the chosen Qwen3-Embedding.
2. **Speed pick: MiniCPM5-2B** — smallest viable, most comfortable under the WSL2 cap; adopt only if its Hungarian answers pass the sanity test (no multilingual claims on the card).
3. **Challenger: Gemma 4 E2B QAT** (not E4B on this box) — if Gemma's Hungarian phrasing reads more naturally. Gemma terms license.
4. **Fallback: Qwen3-4B-Instruct-2507** — if the Qwen3.5 hybrid arch misbehaves on the chosen llama.cpp/Vulkan build.

Deployment notes for THIS machine:
- Prefer running llama.cpp **natively on Windows** (Vulkan works with the Adrenalin driver) — avoids the WSL2 7.4 GB cap entirely. If staying in WSL2/Docker, add `memory=10GB` to `.wslconfig` first.
- One `llama-server` hosts one model — run embedding and LLM as two instances (separate ports), both URLs in config; keeps the assignment's cloud↔local switch config-only.

Test regardless of choice: the same tiny Hungarian sanity set as the embedding side (3–5 question→expected-§ pairs), judged on answer groundedness and Hungarian phrasing.

## Sources

- Cards/metadata retrieved 2026-11-27 via `huggingface-co/hub/{model,card}`: MiniCPM5-2B (131k ctx, Apache-2.0, official GGUF, 2B-class SOTA avg 53.9), Ornith-1.5-9B (Qwen3.5+Gemma4 base, MIT, agentic benchmarks), Raon-1-nano (Korean+English, 262k, hybrid linear attention, MoE-to-Dense distillation), LFM3-1.7B (language table without Hungarian, tri-hybrid, 256k, GGUF + llama.cpp docs links).
- Qwen3.5 family + 201-language claim: [Qwen3.5 blog](https://qwen.ai/blog?id=qwen3.5), [unsloth/Qwen3.5-9B-GGUF](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF), HF org listing (0.8B/2B/4B/9B/35B-A3B, Apache-2.0).
- Gemma 4 (E2B/E4B QAT, llama.cpp native): [insiderllm Gemma guide](https://insiderllm.com/guides/gemma-models-guide/), [Gemma 4 hardware guide](https://gemma4all.com/blog/gemma-4-hardware-requirements).
- Hardware reference from this repo's earlier research: `.firecrawl/ryzen-vulkan.md` (Ryzen 5 7640HS / Radeon 760M / 96 GB DDR5 / Vulkan llama.cpp).
- Raw JSON retained in `.firecrawl/{hf,card}-{minicpm5,ornith,raon,lfm3}.json`, `.firecrawl/search-{qwen35,gemma4,hu-llm,qwen35-4b}.json`.
