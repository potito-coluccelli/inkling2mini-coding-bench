# Inkling-2 Mini on Basalt: same benchmark, different engine

**English** · [Italiano](REPORT_INKLING_BASALT_IT.md)

**Date:** December 9, 2026

**Model:** `Inkling-2-Mini-NVFP4-MX8.basalt` (19.6 GB, from [jesdga/Inkling-2-Mini-Basalt](https://huggingface.co/jesdga/Inkling-2-Mini-Basalt), SHA-256 verified), served by [Basalt](https://github.com/jesdga95/basalt) v0.7.2 on `127.0.0.1:8080`.

**Hardware:** the same laptop as in [REPORT.md](REPORT.md): RTX 5060 Laptop GPU with 8 GB of VRAM, 32 threads, 30 GB of RAM.

**Compared with:** the llama.cpp run in [REPORT.md](REPORT.md) (`Inkling-2-Mini-UD-Q4_K_XL.gguf`, December 1). Same harness, same problems, same hidden tests. Basalt's results are in `results-basalt/`; the speed test with drafting off is in `results-basalt-nospec/`.

**Duration:** about 1 hour for tests 1–4 and the effort sweep, against about 1 hour 45 minutes on llama.cpp.

## Summary

| Test | llama.cpp | Basalt |
|---|---|---|
| 1. Python functions, effort high | 19/20 first try, 20/20 after repair, 21.3 min | **20/20** first try, 20/20 after repair, **11.6 min** |
| 2. Bug fixing | 8/8 fixed, 4.9 min | 8/8 fixed, **3.7 min** |
| 3. Multi-file feature | 11/11 in the first round, 6.5 min | 11/11 in the first round, **3.0 min** |
| 4. Polyglot | 5/8 first try, 7/8 after repair, 34.5 min | **7/8** first try, 7/8 after repair, **18.6 min** |
| 5. Generation speed (one request) | 26.5 tok/s | **50.5 tok/s** (45 with drafting off) |
| 5. Prompt processing (28.8k tokens) | 162 tok/s, ~3 minutes before the answer starts | **1,546 tok/s, ~19 seconds** |
| 5. Needle at 1.2k, 9.6k, 28.8k tokens | found | found |

**In short:** on the same laptop, Basalt runs Inkling-2 Mini about **twice as fast in generation** and **about 9 times as fast in prompt processing**, with the same quality of results. The whole benchmark took a little over half the time. The price is memory: Basalt keeps the experts that don't fit on the GPU in **page-locked RAM**, about 15 GB, that the system cannot reclaim. On the first attempt, with browsers open, the start ran out of memory and the kernel's OOM killer stopped it (details below).

The accuracy differences between the two runs (for example 19/20 against 20/20) are within sampling noise: one sample per problem at temperature 1.0. They should not be read as one engine being "smarter" than the other.

## Configuration

Basalt was set up to match the llama.cpp run as closely as possible:

```json
{
  "version": 2,
  "models": [
    {
      "model": "../models/basalt/Inkling-2-Mini-NVFP4-MX8.basalt",
      "max-context": 32768,
      "kv": "int8",
      "max-running": 4,
      "temperature": 1.0,
      "top-p": 1.0,
      "top-k": 0,
      "min-p": 0.0,
      "answer-room": 0,
      "thinking-loop-tokens": 0
    }
  ],
  "server": { "host": "127.0.0.1", "port": 8080 }
}
```

Started with `bin/basalt serve --config basalt_config.json --python venv/bin/python`, using the prebuilt Linux release (CUDA 13.1 runtime, driver 595, compute capability 12.0).

- **32k context, 8-bit KV cache, 4 slots, temperature 1.0 and top-p 1.0:** the same as llama.cpp.
- **`answer-room 0`:** by default Basalt caps the reasoning so that a quarter of `max_tokens` stays free for the answer. llama.cpp does nothing of the kind, so I turned it off.
- **`thinking-loop-tokens 0`:** by default Basalt ends the reasoning when one token repeats 256 times in a row. Turned off for the same reason.
- **Drafting:** left on, as Basalt's default. The pack includes a small drafter model (DSpark) that proposes up to several tokens at a time, which the main model then verifies. The output follows the main model's distribution; only the speed changes. The speed test was also repeated with drafting off (`--spec 1`).
- **Prompt cache:** Basalt ignores llama.cpp's `cache_prompt: false`, so the speed test ran on a server started with `--prompt-cache 0`. Tests 1–4 ran with the cache on, as they did on llama.cpp.
- **Effort:** Basalt reads `chat_template_kwargs.reasoning_effort` like llama.cpp, so the harness needed no changes. I checked that effort is actually applied: the prompt changes by 2 tokens between `none` and `high`, and so does the length of the reasoning.

**What differs and cannot be matched:**

- **The weights.** The Basalt pack keeps the official release's routed experts bit for bit (NVFP4 in layers 0–19, MXFP8 in layers 20–23) and stores attention and the other projections as Q8_0. Unsloth's GGUF also uses NVFP4 for the experts of layers 0–19, but Q8_0 for those of layers 20–23 and its own quantization for the rest. The two files are close but not identical.
- **The placement of the experts.** In llama.cpp I chose by hand which layers stay on the GPU (`-ot`). Basalt decides on its own, expert by expert (see below).

## Memory: where the model goes

This is the most important difference between the two engines, and the reason the first start failed.

| | llama.cpp | Basalt |
|---|---|---|
| Experts on the GPU | those of layers 6–13, about 4.6 GB | 107 out of 3,072 at the start, plus about 380 copies brought back while serving, about 3 GB in total |
| Experts on the CPU | read from the file through `mmap`: the system can reclaim that memory | **copied into page-locked RAM: 14–15 GB** the system cannot reclaim |
| Other locked RAM | none | conversation checkpoints, about 3 GB (`--prompt-cache`, default 6 per conversation) |
| VRAM used | ~7.3 GB | ~6.7 GB, with 1 GB kept free on purpose |

On 8 GB of VRAM, Basalt reserves a lot for itself: about 3.2 GB for its own buffers and safety margin, plus 1 GB of staging for reading prompts. So it keeps far fewer experts on the GPU than llama.cpp does. To make up for it, it chooses **which** experts to keep there: the most-used ones, based on a routing profile shipped with the model, adjusted as it serves. The server log shows that **about 50% of expert lookups** found their expert already on the GPU, even though only about 15% of the experts are there.

**The OOM.** The first start ran with Brave, Edge and the Claude app open, which left about 12 GB of RAM available. Basalt tried to lock 14.1 GB of experts and the kernel's OOM killer stopped it (`Out of memory: Killed process (basalt) ... shmem-rss:14662080kB`). Basalt has a RAM safeguard (`--ram-reserve-mib`, 2 GB by default), but it did not prevent this. With the browsers closed (25.6 GB available) the start went fine, and during the benchmark available RAM stayed between 4.5 and 6 GB. As a precaution, a small script stopped Basalt if available RAM fell below 3 GB; it never had to.

**In practice:** with 8 GB of VRAM, Basalt needs **about 19–20 GB of free RAM** for this model, against llama.cpp's much more forgiving `mmap`. On a 32 GB machine it works, but not alongside a couple of browsers.

## 1. Python functions and reasoning-effort comparison

Same 20 problems, same hidden tests, 2 requests at a time.

| Effort | Engine | pass@1 | After repair | Generated tokens | Tokens per problem (median / max) | Time |
|---|---|---|---|---|---|---|
| none | llama.cpp | 20/20 | 20/20 | 25.9k | 923 / 5,437 | 13.7 min |
| none | Basalt | 19/20 | 20/20 | 29.6k | 765 / 5,204 | **10.2 min** |
| low | llama.cpp | 20/20 | 20/20 | 14.6k | 710 / 1,505 | 7.7 min |
| low | Basalt | 18/20 | 20/20 | 17.3k | 632 / 1,706 | **5.9 min** |
| medium | llama.cpp | 18/20 | 20/20 | 26.8k | 850 / 2,765 | 14.0 min |
| medium | Basalt | 19/20 | 20/20 | 27.7k | 927 / 5,994 | **9.1 min** |
| high | llama.cpp | 19/20 | 20/20 | 40.0k | 1,227 / 5,553 | 21.3 min |
| high | Basalt | **20/20** | 20/20 | 35.5k | 1,262 / 5,649 | **11.6 min** |

First-try failures on Basalt, all fixed on the second attempt and all logic errors (no truncations):

- **none, `semver_compare`:** the parsing helper returned four values where the caller expected two (`ValueError: too many values to unpack`).
- **low, `flatten_dict`:** `flatten({})` didn't return `{}`.
- **low, `spiral`:** wrong order on a 3×3 matrix.
- **medium, `flatten_dict`:** the same empty-dict edge case as with low.

Observations:

- **The ranking between efforts flipped.** On llama.cpp, low was the only level besides none with 20/20 and high had one failure. On Basalt, high got 20/20 and low had two failures. This is exactly the noise that [REPORT.md](REPORT.md) warns about: 1–2 problems out of 20 at temperature 1.0 are not significant. Across both runs, accuracy is equivalent at every effort level.
- **Token cost is consistent across the two engines.** Low is still the cheapest level by far: 17.3k tokens against 35.5k at high, about half. The advice to start from `low` holds, for its cost rather than for its accuracy.
- **`none` uses more tokens than `low` again:** 29.6k against 17.3k. On llama.cpp it was 25.9k against 14.6k. Repeated on a second engine with different weights, this no longer looks like a fluke of one run. At `none` the model still reasons, and apparently does so less efficiently than at `low`.
- **The same problems trigger long reasoning on both engines:** `calc`, `semver_compare`, `csv_line` and `business_days` take over 3–5k tokens either way.

## 2. Bug fixing

| Bug | Fixed | Root cause identified |
|---|---|---|
| Off-by-one binary search (`lo < hi`) | ✅ | ✅ |
| Mutable default `tags=[]` | ✅ | ✅ |
| asyncio race condition (read, `await`, write) | ✅ | ✅ |
| SQL injection / `O'Brien` | ✅ | ✅ |
| UTF-8 truncation splitting a character | ✅ | ✅ |
| Late binding of lambdas in a loop | ✅ | ✅ |
| Splitting a bill with floats (lost cents) | ✅ | ✅ |
| Generator consumed twice | ✅ | ✅ |

**Result: 8/8**, with 10.2k tokens in 3.7 minutes (llama.cpp: 9.2k tokens in 4.9 minutes). This time the automatic keyword check recognised all 8 explanations; on llama.cpp it had missed the binary search one, which I then verified by hand.

## 3. Feature work on a multi-file project

**Result: 11/11 tests passed in the first round**, as on llama.cpp. It changed `models.py`, `storage.py` and `cli.py`, with a 2.4k-token prompt and a 10.7k-token answer. It took **3.0 minutes** against 6.5: as a single request with long reasoning, that's about 59 tok/s against 24. The resulting code is in `results-basalt/t3_workdir_high/`.

## 4. Polyglot

| | Python | JavaScript | Rust | Bash |
|---|---|---|---|---|
| leaderboard, llama.cpp | 9/9 | 6/9 → 9/9 | 0/9 → 9/9 | 6/9 → 2/9 ❌ |
| leaderboard, Basalt | 9/9 | **9/9** | **9/9** | 2/9 → 2/9 ❌ |
| brackets, both engines | 8/8 | 8/8 | 8/8 | 8/8 |

The format is cases passed on the first try → cases passed after the repair.

- **JavaScript and Rust right on the first try**, where on llama.cpp they needed a repair (sort direction and a missing import). With one sample this may well be luck, but it's how 7/8 on the first try comes about.
- **Bash failed the same way, only worse.** Both attempts used up the whole 12,000-token budget still reasoning (`finish=length`) and never wrote the script. Hence 2/9: those are the cases where an empty output happens to be right. This was not a loop: the reasoning was going over edge cases and Bash string-trimming idioms, about 40,000 characters per attempt. On llama.cpp the same problem had produced a script on the first attempt and hit the limit during the repair.
- 52.3k tokens in 18.6 minutes, against 61.4k in 34.5 minutes.

These are the only 2 truncated answers out of 102 (llama.cpp: 1 out of 103), and they're on the same problem. The leaderboard script in Bash is this model's weak spot regardless of the engine.

## 5. Speed

Measured with one request at a time and the prompt cache off (`--prompt-cache 0`), with drafting on (Basalt's default) and off (`--spec 1`).

| Prompt | llama.cpp: prompt / generation | Basalt, drafting on: prompt / generation | Basalt, drafting off: prompt / generation |
|---|---|---|---|
| 1.2k tokens | 170 / 25.9 tok/s | 660 / 40.5 tok/s | 721 / 40.2 tok/s |
| 9.6k tokens | 169 / 24.7 tok/s | 1,479 / 48.5 tok/s | 1,595 / 38.4 tok/s |
| 28.8k tokens | 162 / 23.4 tok/s | 1,546 / 47.1 tok/s | 1,641 / 40.2 tok/s |

Time before the answer starts with a 28.8k-token prompt: **about 3 minutes on llama.cpp, about 19 seconds on Basalt.**

| | llama.cpp | Basalt, drafting on | Basalt, drafting off |
|---|---|---|---|
| Long generation (1,500 tokens, short context) | 26.5 tok/s | **50.5 tok/s** | 44.9 tok/s |
| 2 parallel requests, total | 34.2 tok/s | 49.8 tok/s | **56.6 tok/s** |
| 4 parallel requests, total | 43.5 tok/s | 56.7 tok/s | **59.2 tok/s** |
| Needle at 1.2k / 9.6k / 28.8k tokens | found | found | (not run) |

- **Most of the speedup comes from the engine, not from drafting.** With drafting off Basalt still generates 45 tok/s, 1.7 times llama.cpp. Drafting adds about 12% on a single request, with drafts accepted 64% of the time (median over the benchmark).
- **With parallel requests, drafting doesn't help.** With 2–4 requests at once Basalt is faster with drafting off: the GPU is already busy with several sequences, and verifying drafts takes away time.
- **Prompt processing is the biggest gain.** Basalt reads prompts in chunks on the tensor cores and loads the needed experts onto the GPU for each chunk, so even with about 85% of the experts in RAM it reads 1,500–1,600 tok/s. It goes up as the prompt grows, the opposite of llama.cpp. For agentic use, where prompts of tens of thousands of tokens are normal, this is the difference that matters.
- **During the benchmark** (2 requests at a time, long reasoning) the median generation speed per request was 25.8 tok/s on Basalt against 16.3 on llama.cpp.

The numbers in Basalt's documentation (~350 tok/s on an RTX 5090) assume a card that holds every expert. Here about 85% of the experts are on the CPU, so the CPU and memory bandwidth set the limit.

## Practical advice

1. **If you have the RAM, Basalt is clearly faster** for this model on an 8 GB Blackwell GPU: about 2 times in generation, about 9 times in prompt processing. Check free RAM first: for this model it needs about 19–20 GB available, much more than llama.cpp.
2. **Close the browsers, or protect the system.** Basalt's page-locked RAM can't be reclaimed: if it doesn't fit, the OOM killer steps in. A watchdog that stops Basalt below a threshold of available RAM costs nothing.
3. **Match `answer-room` and `thinking-loop-tokens` to your goal.** For a like-for-like comparison with llama.cpp I turned them off. For everyday use the defaults make sense: they prevent exactly the failure seen on the Bash problem, where the model runs out of tokens still reasoning.
4. **Turn drafting off (`--spec 1`) when running several requests at once.** Keep it on for a single interactive session.
5. **Everything in [REPORT.md](REPORT.md) about the model still applies:** `low` as the default effort, a generous `max_tokens`, a repair loop with the error output, and no complex Bash.

## Limits of this comparison

- One sample per problem and per effort, at temperature 1.0: differences of 1–2 problems between the two engines **are not significant**.
- **Different weights**: the official NVFP4/MXFP8 pack for Basalt, Unsloth's GGUF for llama.cpp. A difference in accuracy, if there were one, could come from either the weights or the engine.
- **One machine**: an 8 GB GPU with most experts in RAM is the scenario Basalt is designed for, but its advantage depends a lot on CPU, RAM bandwidth and the amount of VRAM.
- Basalt is young (v0.7.2, released December 8, 2026) and changes quickly: the numbers refer to this version.

## Folder layout

```
results-basalt/          summary JSONs, logs, transcripts (reasoning included), test 3 workdir, speed and needle tests
results-basalt-nospec/   speed test with drafting off (--spec 1)
```

To rerun on Basalt: start the server with the configuration above, then `SKIP_PERF=1 RESULTS_DIR=results-basalt ./run_all.sh`. Then restart it with `--prompt-cache 0` and run `RESULTS_DIR=results-basalt python3 harness/run_t5_perf.py` and `RESULTS_DIR=results-basalt python3 harness/run_t5_needle.py`.
