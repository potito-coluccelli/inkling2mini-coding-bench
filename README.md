# Inkling-2 Mini: a coding benchmark you can run locally

**English** · [Italiano](README_IT.md)

This repository contains a small suite of programming tests for locally hosted LLMs. I wrote it to put Inkling-2 Mini through its paces on my laptop (RTX 5060 Laptop GPU with 8 GB of VRAM), and I'm publishing it so anyone can repeat the experiment on their own hardware, or with a different model.

Every answer from the model is **executed and checked against automated tests the model never sees**. If it fails, the model gets the actual error (traceback, compiler output or test output) and a second attempt.

The full story and my comments on the results are in the [blog post](https://entangledev.com/blog/inkling-2-mini-local-coding/); the technical write-up is in [REPORT.md](REPORT.md). I also ran the same benchmark on [Basalt](https://github.com/jesdga95/basalt), a newer engine for NVIDIA Blackwell GPUs: the comparison with llama.cpp is in [REPORT_INKLING_BASALT.md](REPORT_INKLING_BASALT.md).

## What it measures

| Test | Content | Runner |
|---|---|---|
| 1. Functions | 20 Python functions with precise specs, edge cases and performance constraints | `harness/run_t1.py` |
| 2. Bug fixing | 8 realistic bugs: off-by-one, asyncio race condition, SQL injection, UTF-8, etc. | `harness/run_t2.py` |
| 3. Multi-file | 5 features to add to a small 3-module CLI without breaking the existing tests | `harness/run_t3.py` |
| 4. Polyglot | 2 problems in Python, JavaScript, Rust and Bash | `harness/run_t4.py` |
| 5. Speed | prompt processing (1k, 10k, 29k tokens), generation, parallel requests, long-context retrieval | `harness/run_t5_perf.py`, `harness/run_t5_needle.py` |

## Requirements

- **Python 3.10+** and **pytest** (`pip install pytest`). The harness itself only uses the standard library.
- **Node.js 18+**, **rustc** (stable Rust) and **Bash 5**, for test 4 only.
- **An OpenAI-compatible server** running the model. I used `llama-server` from [llama.cpp](https://github.com/ggml-org/llama.cpp); Ollama, LM Studio and vLLM work too (see below).

No external services are called: everything stays on your machine.

## 1. Start the server

This is the configuration I used, with the `UD-Q4_K_XL` quantization:

```bash
llama-server \
  -m /path/to/Inkling-2-Mini-UD-Q4_K_XL.gguf \
  -ngl 99 \
  -ot 'blk\.(0|1|2|3|4|5|14|15|16|17|18|19|20|21|22|23)\.ffn_.*_exps\.=CPU' \
  --no-op-offload \
  -c 32768 -fa on \
  --cache-type-k q8_0 --cache-type-v q8_0 \
  --temp 1.0 --top-p 1.0 --top-k 0 --min-p 0.0 \
  --host 127.0.0.1 --port 8080
```

What the main options do:

- **`-ngl 99`** loads every layer onto the GPU…
- **`-ot '...=CPU'`** …except the MoE experts of the listed layers, which stay in system RAM and run on the CPU. This is the option to tune for your GPU. Layers 6–17 form a loop that runs 3 times per token (see `inkling2_loop.loop.*` in the GGUF metadata), so their experts are the most valuable ones to keep on the GPU: the list keeps layers 6–13 on the GPU and moves the rest of the experts to the CPU. **With more VRAM, remove layers from the list**, starting with the loop tail (14–17); **if you get out-of-memory errors, add some**. The model file is 17.6 GB: on a 24 GB GPU it should fit entirely along with the context, and you can drop the option. With less VRAM you need enough system RAM for the part left on the CPU (I have 32 GB).
- **`--no-op-offload`** stops llama.cpp from copying the CPU-resident expert weights to the GPU while processing the prompt. With this model it is required: without it, the unrolled loop pushes the compute buffer to about 6.9 GB and the 8 GB card runs out of memory.
- **`-c 32768`** sets a 32k-token context. Test 3 and the speed test get close to 29k tokens, so don't go lower.
- **`--cache-type-k/v q8_0`** quantizes the KV cache to 8 bits, halving the memory used by the context with negligible impact on quality.
- **`--temp 1.0 --top-p 1.0 ...`** are the sampling settings stored in the model's GGUF metadata. At temperature 1.0 results vary from run to run: keep that in mind when comparing numbers.

By default the server opens 4 slots sharing one KV cache. The harness sends 2 requests at a time.

Check that it responds:

```bash
curl -s http://127.0.0.1:8080/v1/models
```

## 2. Run the tests

Everything in sequence (about **2 hours** on my hardware):

```bash
./run_all.sh
```

Or one test at a time:

```bash
python3 harness/run_t1.py high --jobs 2   # functions, effort high, 2 parallel requests
python3 harness/run_t2.py high            # bug fixing
python3 harness/run_t3.py high            # multi-file feature
python3 harness/run_t4.py high            # polyglot
python3 harness/run_t5_perf.py            # speed (run it with no other load on the server)
python3 harness/run_t5_needle.py          # long-context retrieval
python3 harness/summary.py                # summary table of the results
```

The first argument is the **reasoning effort** (`none`, `low`, `medium` or `high`). Inkling-2 Mini reads it in its chat template through `chat_template_kwargs.reasoning_effort`; the model's default is `high`.

`run_all.sh` runs tests 1–4 with effort `high`, then repeats test 1 with `none`, `low` and `medium` for comparison, and finally the speed tests. It is configured through environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `LLM_BASE_URL` | `http://127.0.0.1:8080/v1` | server address, including `/v1` |
| `LLM_MODEL` | (none) | model name; needed for Ollama, LM Studio and vLLM |
| `LLM_API_KEY` | (none) | bearer token, if the server requires one |
| `LLM_EFFORT` | `high` | effort for tests 1–4; `off` to not send it at all |
| `SWEEP` | `none low medium` | extra efforts for test 1; empty string to skip |
| `RESULTS_DIR` | `./results` | results folder |
| `SKIP_PERF` | `0` | `1` to skip the speed tests |

For example, to try effort `low` only, without the sweep and the speed tests, in a separate folder:

```bash
LLM_EFFORT=low SWEEP= SKIP_PERF=1 RESULTS_DIR=results-low ./run_all.sh
```

### With another model or server

The `reasoning_effort` parameter is specific to Inkling's chat template: other models may ignore it or fail on it. Use `LLM_EFFORT=off`:

```bash
# Ollama
LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=model-name LLM_EFFORT=off RESULTS_DIR=results-model-name ./run_all.sh

# LM Studio
LLM_BASE_URL=http://localhost:1234/v1 LLM_MODEL=model-name LLM_EFFORT=off RESULTS_DIR=results-model-name ./run_all.sh
```

With servers other than llama.cpp, tests 1–4 work exactly the same. The speed test, however, is only precise with llama.cpp: other servers don't report prompt-processing and generation times separately, so speed is estimated from the total response time.

### With Basalt

[Basalt](https://github.com/jesdga95/basalt) reads `chat_template_kwargs.reasoning_effort` and returns llama.cpp-style `timings`, so the harness works unchanged and the speed test is precise. Two things to know:

- **Memory:** it keeps the experts that don't fit on the GPU in page-locked RAM. With 8 GB of VRAM, Inkling-2 Mini needs about 19–20 GB of free RAM; with less, the kernel's OOM killer stops it.
- **Speed test:** Basalt ignores `cache_prompt: false`, so start the server with `--prompt-cache 0` before running `run_t5_perf.py`.

The configuration I used, and how to match llama.cpp's behaviour (`answer-room 0`, `thinking-loop-tokens 0`), are in [REPORT_INKLING_BASALT.md](REPORT_INKLING_BASALT.md).

## 3. Read the results

```bash
python3 harness/summary.py
```

In the results folder you'll find:

- **`t1_<effort>.json` … `t5_*.json`:** the summary of each test;
- **`*.log`:** line-by-line progress;
- **`transcripts/`:** one answer per file, with the **model's full reasoning**, the extracted code, the error and the timings. It's the most interesting part to browse;
- **`t3_workdir_<effort>/`:** the test 3 project as the model left it.

The `results/` folder in this repository holds my results, useful as a point of comparison:

```
1. Functions [high]    19/20 first try, 20/20 after repair
1. Functions [low]     20/20 first try, 20/20 after repair
2. Bug fixing [high]   8/8 fixed
3. Multi-file [high]   11/11 round 1
4. Polyglot [high]     5/8 first try, 7/8 after repair
5. Speed               ~26 tok/s generation, ~165 tok/s prompt processing (RTX 5060 Laptop 8 GB)
```

The same tests on Basalt are in `results-basalt/` (and `results-basalt-nospec/` for the speed test with drafting off): about 50 tok/s generation and about 1,550 tok/s prompt processing on the same laptop.

In `results-basalt-answerroom/` test 4 is repeated twice with Basalt's `answer-room` at its default (the main run had it off, to match llama.cpp): the Bash answers are no longer cut off. Details in its `NOTES.md`, configuration in `basalt_config_answerroom.json`.

If you run it, I'd love to hear how it goes on your hardware.

## How the tests are built

- **The hidden tests are verified.** Tests 1–4 come with a reference solution that passes all of them, so a failure is the model's fault, not the test's. You can check it yourself:
  ```bash
  python3 harness/run_t1.py --validate
  python3 harness/run_t3.py ref --reference suites/t3_reference.md
  ```
- **Written with the help of an LLM.** Problems, tests and reference solutions were prepared with an LLM's help, then checked one by one. Exercises written by a model may resemble the ones models are trained on, so they could be a little easier than expected.
- **One sample per problem.** At temperature 1.0, a difference of 1–2 problems between two runs is not significant. For more solid numbers, repeat the runs with different `RESULTS_DIR`s.
- **Explanation correctness** in test 2 is estimated by looking for keywords in the text (the `expl_kw` field). It's a rough check: I verified it by hand.
- **The generated code runs on your machine** (in temporary files, with a timeout). These are short programs reading stdin and writing stdout, but it's still model-written code: if that worries you, run the harness in a container or a VM.

### A note on contamination

I wrote these problems specifically for this benchmark, so Inkling-2 Mini cannot have seen them in training. Now that they're public, though, future models might find them in their training data. If you use this suite to evaluate a model released after December 2026, keep that in mind, or change the problems.

## Layout

```
harness/
  llm.py              server client (configured via environment variables)
  run_t1.py … run_t5_needle.py   one runner per test
  summary.py          summary table
suites/
  t1_functions.py     test 1 problems and hidden tests
  t1_reference.py     test 1 reference solutions
  t2_bugs.py          test 2 bugs, visible and hidden tests
  t3_project/         test 3 starting project
  t3_request.md       the feature request
  t3_hidden_tests.py  test 3 hidden tests
  t3_reference.md     a test 3 reference solution
  t4_polyglot.py      test 4 problems, inputs and reference solutions
results/              my results (llama.cpp)
results-basalt/       my results on Basalt
results-basalt-nospec/   Basalt speed test with drafting off
results-basalt-answerroom/   test 4 on Basalt with answer-room at its default (2 runs)
run_all.sh            the whole pipeline
README.md / README_IT.md   this file (English / Italian)
REPORT.md / REPORT_IT.md   technical write-up of my results (English / Italian)
REPORT_INKLING_BASALT.md / REPORT_INKLING_BASALT_IT.md   Basalt vs llama.cpp (English / Italian)
```

## License

MIT, see [LICENSE](LICENSE).
