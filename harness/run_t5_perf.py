"""Test 5a: raw throughput. Prefill speed at ~1k/10k/29k prompt tokens, decode speed, and aggregate
throughput with 2 and 4 parallel requests. Run it with no other load on the server.
Exact prefill speed needs llama.cpp `timings`; on other servers only wall time is meaningful.
Long-context retrieval (needle) is checked separately by run_t5_needle.py, with a larger token budget."""
import json, os, random, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from llm import chat, ROOT, RESULTS, DEFAULT_EFFORT


def r1(x):
    return round(x, 1) if x is not None else None


def synthetic_code(n_funcs, needle_at, seed=0):
    rnd = random.Random(seed)
    out = []
    for i in range(n_funcs):
        a, b = rnd.randint(1, 99), rnd.randint(1, 99)
        if i == needle_at:
            out.append(f"def compute_{i}(x):\n    # special constant\n    MAGIC = 731942\n    return x * MAGIC\n")
        else:
            out.append(f"def compute_{i}(x):\n    \"\"\"Helper number {i}.\"\"\"\n    y = x * {a} + {b}\n    if y % 2:\n        y -= {a}\n    return y\n")
    return "\n".join(out)


def main():
    rows = []
    for target_funcs in (25, 200, 600):   # ~1k, ~8k, ~24k tokens
        code = synthetic_code(target_funcs, needle_at=int(target_funcs * 0.37))
        q = f"```python\n{code}\n```\nWhich function defines the constant MAGIC, and what is its value? Answer in one line: <function name> <value>."
        for rep in range(2):
            r = chat([{"role": "user", "content": q}], effort="none", max_tokens=64, cache_prompt=False)
            rows.append(dict(kind="prefill", funcs=target_funcs, rep=rep, prompt_tokens=r["prompt_tokens"],
                             prompt_tps=r1(r["prompt_tps"]), gen_tps=r1(r["gen_tps"]), wall_s=r["wall_s"]))
            print(rows[-1], flush=True)
    for rep in range(2):
        r = chat([{"role": "user", "content": "Write a complete, well-commented Python implementation of a red-black tree with insert, delete and in-order traversal."}],
                 effort="none", max_tokens=1500, cache_prompt=False)
        rows.append(dict(kind="decode", rep=rep, gen_tokens=r["gen_tokens"], gen_tps=r1(r["gen_tps"]), wall_s=r["wall_s"]))
        print(rows[-1], flush=True)
    # parallel decode: 2 and 4 simultaneous requests, aggregate throughput
    from concurrent.futures import ThreadPoolExecutor
    for n in (2, 4):
        t0 = time.time()
        with ThreadPoolExecutor(n) as ex:
            rs = list(ex.map(lambda _: chat([{"role": "user", "content": "Write a complete Python implementation of a trie with insert, search, delete and prefix listing, with docstrings."}],
                                            effort="none", max_tokens=800, cache_prompt=False), range(n)))
        wall = time.time() - t0
        tot = sum(r["gen_tokens"] or 0 for r in rs)
        rows.append(dict(kind=f"parallel_{n}", gen_tokens=tot, per_request_tps=[r1(r["gen_tps"]) for r in rs],
                         aggregate_tps=round(tot / wall, 1), wall_s=round(wall, 1)))
        print(rows[-1], flush=True)
    (RESULTS / "t5_perf.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
