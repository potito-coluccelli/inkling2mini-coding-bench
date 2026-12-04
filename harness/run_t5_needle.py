"""Test 5b: long-context retrieval (needle in ~1k/10k/29k tokens of code) with enough token budget for the reasoning."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from llm import chat, ROOT, RESULTS, DEFAULT_EFFORT
from run_t5_perf import synthetic_code
rows = []
for n in (25, 200, 600):
    k = int(n * 0.37)
    q = f"```python\n{synthetic_code(n, needle_at=k)}\n```\nWhich function defines the constant MAGIC, and what is its value? Answer in one line: <function name> <value>."
    r = chat([{"role": "user", "content": q}], effort="none", max_tokens=3000, cache_prompt=False)
    rows.append(dict(funcs=n, prompt_tokens=r["prompt_tokens"], gen_tokens=r["gen_tokens"], wall_s=r["wall_s"],
                     found=f"compute_{k}" in r["content"] and "731942" in r["content"], answer=r["content"].strip()[:100]))
    print(rows[-1], flush=True)
(RESULTS / "t5_needle.json").write_text(json.dumps(rows, indent=2))
