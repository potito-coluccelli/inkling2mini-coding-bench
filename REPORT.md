# Inkling-2 Mini: local coding benchmark

**English** · [Italiano](REPORT_IT.md)

**Date:** December 1, 2026

**Model:** `Inkling-2-Mini-UD-Q4_K_XL.gguf`, served by `llama-server` (llama.cpp) on `127.0.0.1:8080`.

**Hardware:** RTX 5060 Laptop GPU with 8 GB of VRAM, 32 threads, 30 GB of usable RAM. The MoE experts of layers 0–5 and 14–23 run on the CPU (`-ot ... =CPU`).

**Server configuration:** 32k context (unified KV cache, 4 slots), q8_0 KV cache, temperature 1.0, top-p 1.0.

**Duration:** about 2 hours of generation in total. Each suite sends 2 requests at a time unless stated otherwise.

## Summary

| Test | Result | Notes |
|---|---|---|
| 1. Python functions (20 problems, hidden tests) | **19/20** on the first try, **20/20** after one repair | effort high, the model's default |
| 2. Bug fixing (8 realistic bugs) | **8/8** fixed, **8/8** root causes explained correctly | |
| 3. Feature work on a multi-file project | **11/11** tests (4 existing + 7 hidden) **in the first round** | 3 files changed, about 9.4k tokens, 6.5 minutes |
| 4. Polyglot (2 problems × 4 languages) | **5/8** perfect on the first try, **7/8** after one repair | Bash is the weak spot |
| 5. Speed | about 26 tok/s generation, about 165 tok/s prompt processing | needle found even at 29k tokens |

**In short:** for a model running on a laptop with 8 GB of VRAM, it is very solid on intermediate-level Python: algorithms, edge cases, classic bugs and consistent changes across several files. It makes few mistakes, and almost always fixes them once it sees the traceback. Two practical limits:

- **It thinks a lot.** Each answer takes 500 to 10,000 reasoning tokens, which at 26 tok/s means 20 seconds to 6 minutes.
- **It is weak on non-trivial Bash scripts.** Details in test 4.

## 1. Python functions and reasoning-effort comparison

The test uses 20 problems with precise specs and hidden tests: edge cases, expected exceptions, performance constraints and bans such as "no `eval`" or "no `csv` module". All hidden tests were first validated against reference solutions. If a problem fails, the model gets the traceback and a second attempt.

Effort is set through `chat_template_kwargs.reasoning_effort` (none, low, medium or high; the template default is 0.9, i.e. high).

| Effort | pass@1 | After repair | Generated tokens (total) | Tokens per problem (median / max) | Time |
|---|---|---|---|---|---|
| none | **20/20** | 20/20 | 25.9k | 961 / 5437 | 13.6 min |
| low | **20/20** | 20/20 | **14.6k** | 723 / 1505 | **7.7 min** |
| medium | 18/20 | 20/20 | 26.8k | 871 / 2765 | 14 min |
| high | 19/20 | 20/20 | 40.0k | 1250 / 5553 | 21.3 min |

First-try failures, all fixed on the second attempt:

- **high, `semver_compare`:** ranked `1.0.0-alpha` above `1.0.0-alpha.1`. It got wrong the SemVer rule that, when all preceding identifiers are equal, the version with more identifiers wins.
- **medium, `longest_palindrome`:** misses `"bb"` in `"cbbd"`, because it doesn't handle even-length palindromes.
- **medium, `edit_distance`:** logic bug in the dynamic programming.

Observations:

- **Effort does not switch reasoning off.** Even with `none` the model always reasons: no answer came without reasoning, and the median length is about 75% of the high level. The setting modulates the length; it doesn't remove it.
- **On problems of this difficulty, more effort doesn't buy more correctness.** At temperature 1.0, one failure more or less out of 20 is within sampling noise. Low was the most efficient: same accuracy, about a third of the tokens and a third of the time compared with high.
- **Hard problems trigger longer reasoning at any effort.** These spend more than 5k tokens: `semver_compare`, `calc` (parser without `eval`), `business_days` (O(1)) and `csv_line`.

## 2. Bug fixing

The model gets the buggy code and one visible failing test. Its fix is then checked against broader hidden tests.

| Bug | Fixed | Root cause identified |
|---|---|---|
| Off-by-one binary search (`lo < hi`) | ✅ | ✅ (the automatic keyword check missed it; verified by hand) |
| Mutable default `tags=[]` | ✅ | ✅ |
| asyncio race condition (read, `await`, write) | ✅ | ✅ (kept the simulated `await`, as required) |
| SQL injection / `O'Brien` | ✅ | ✅ (parameterized query) |
| UTF-8 truncation splitting a character | ✅ | ✅ |
| Late binding of lambdas in a loop | ✅ | ✅ |
| Splitting a bill with floats (lost cents) | ✅ | ✅ |
| Generator consumed twice | ✅ | ✅ |

**Result: 8/8.** 9.2k tokens and 4.9 minutes in total, i.e. 450 to 2,300 tokens per bug. This was the fastest test: given a concrete traceback, the model is precise and concise.

## 3. Feature work on a multi-file project

The starting project is a todo-list CLI in 3 modules (`models`, `storage` and `cli`), with JSON storage and 4 existing tests. The model had to add 5 features:

- repeatable tags with deduplication;
- `--tag` and `--status` filters;
- `--sort due` ordering with tie-break rules;
- a `remove` command that never reuses ids;
- an `export --csv` command with correct escaping.

It also had to stay compatible with JSON files written by earlier versions.

**Result: 11/11 tests passed in the first round**, with no repair needed. The prompt was 2.4k tokens and the answer 9.4k tokens, in 6.5 minutes. It changed `models.py`, `storage.py` and `cli.py` while respecting the existing architecture. The resulting code is in `results/t3_workdir_high/`.

## 4. Polyglot

Two problems, in 4 languages:

- **leaderboard:** parsing with many malformed inputs, max per name, multi-key sorting, 64-bit integers;
- **brackets:** bracket validation with the position of the error.

| | Python | JavaScript | Rust | Bash |
|---|---|---|---|---|
| leaderboard | 9/9 | 6/9 → 9/9 | 0/9 → 9/9 | 6/9 → **2/9** ❌ |
| brackets | 8/8 | 8/8 | 8/8 | 8/8 |

The format is cases passed on the first try → cases passed after the repair.

- **Rust:** the first attempt didn't compile because `use std::io::BufRead` was missing. Given the compiler error, it fixed it in 840 tokens. This is the typical small-model mistake in Rust: right logic, wrong import.
- **JavaScript:** the first attempt sorted ascending instead of descending. Fixed on the second try.
- **Bash:** the first attempt didn't strip the leading space from names. During the repair it ran out of its 12k-token budget while still reasoning (`finish=length`), and the extracted script was worse than the first one. It's the only case in the benchmark where long reasoning did harm.

61k tokens and about 35 minutes in total. This suite is the most expensive: the model reasons a lot on less comfortable languages, with 8–20k tokens for the Bash script.

## 5. Speed

Measured with one request at a time and the prompt cache disabled.

| Prompt | Prompt processing | Generation | Time before the answer starts |
|---|---|---|---|
| 1.2k tokens | 170 tok/s | 25.9 tok/s | about 7 s |
| 9.6k tokens | 169 tok/s | 24.7 tok/s | about 57 s |
| 28.8k tokens | 162 tok/s | 23.4 tok/s | about 178 s |

- **Long generation** (1,500 tokens, short context): 26.5 tok/s, steady.
- **Parallel requests:** with 2 requests, 17.3 tok/s each, i.e. **34 tok/s aggregate**; with 4 requests, 11 tok/s each, i.e. **43.5 tok/s aggregate**.
- **Long-context retrieval (needle):** the constant hidden in a synthetic code file was found correctly at 1.2k, 9.6k and 28.8k tokens. It needs a sufficient token budget, though: with `max_tokens=64` everything goes into reasoning and the answer comes back empty.

Prompt processing is the bottleneck for agentic use. With about 30k tokens of context it takes 3 minutes before the answer starts, unless the prompt cache helps. In a normal agentic session llama.cpp's cache reuses the prefix, so the cost falls mostly on the first turn.

## Practical advice

1. **Use `reasoning_effort: "low"` as the default for coding.** In these tests it matched high's accuracy with about a third of the tokens.
2. **Always allow a generous `max_tokens`** (at least 8–16k). Answers cut off mid-reasoning are the main way it fails.
3. **Let the model iterate with tests and the compiler.** On the first try it gets details wrong (Rust imports, sort direction), but given the error output it almost always fixes them in a few tokens.
4. **Avoid handing it complex Bash**, or ask it to use `awk` or Python instead.
5. **With parallel requests** aggregate throughput rises to about 43 tok/s with 4 slots. Useful for batches, not for single-request latency.

## Limits of this benchmark

- One sample per problem and per effort, at temperature 1.0: differences of 1–2 problems between effort levels **are not significant**.
- The difficulty is "intermediate": advanced technical-interview problems and classic bugs. No agentic tasks with tool calling and no large repositories.
- The test 2 explanation scores were re-checked by hand only where the automatic keyword check came back negative.

## Folder layout

```
harness/      client (llm.py) and test runners (run_t1.py … run_t5_needle.py)
suites/       problems, hidden tests, reference solutions, todo project
results/      summary JSONs, logs, full transcripts (reasoning included), test 3 workdir
run_all.sh    reruns the whole pipeline
```

To rerun a single test, for example: `python3 harness/run_t1.py low --jobs 2`.
