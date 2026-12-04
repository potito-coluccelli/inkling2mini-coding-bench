"""Test 2: bug fixing. Model gets buggy code + visible failing test; fix is scored on hidden tests.
Explanation scored by keyword match on the root cause (loose, also reviewed by hand in the report)."""
import json, sys, os, tempfile, time, re
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "suites"))
from llm import chat, extract_code, run, save_transcript, ROOT, RESULTS, DEFAULT_EFFORT
from t2_bugs import CASES

PROMPT = """The following Python code has a bug. This test fails:

```python
{visible}
```

Code:
```python
{code}
```

1. In 1-3 sentences under the heading "Root cause:", explain the root cause.
2. Then give the complete fixed code (same function/class names and signatures) in a single ```python block. Keep the intended behaviour described in the docstrings."""


def check(code, tests):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(code + "\n\n# === TESTS ===\n" + tests + "\nprint('ALL_OK')\n"); path = f.name
    rc, out, err = run([sys.executable, "-I", path], timeout=30); os.unlink(path)
    return rc == 0 and "ALL_OK" in out, (err or out)[-1500:]


def solve(c, effort):
    # sanity: the visible test must fail on the buggy code
    assert not check(c["code"], c["visible"])[0], c["id"]
    r = chat([{"role": "user", "content": PROMPT.format(**c)}], effort=effort)
    code = extract_code(r["content"], ("python", "py"))
    ok, err = check(code, c["hidden"])
    expl = r["content"].split("```")[0]
    kw = any(k.lower() in expl.lower() for k in c["keywords"])
    rec = dict(id=c["id"], fixed=ok, explanation_kw=kw, explanation=expl.strip()[:800], error=None if ok else err, **r, code=code)
    save_transcript(f"t2_{effort}_{c['id']}", rec)
    print(f"{c['id']:16s} fixed={ok!s:5} expl_kw={kw!s:5} tokens={r['gen_tokens']} wall={r['wall_s']}s", flush=True)
    return rec


if __name__ == "__main__":
    effort = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_EFFORT
    t0 = time.time()
    with ThreadPoolExecutor(2) as ex:
        recs = list(ex.map(lambda c: solve(c, effort), CASES))
    summary = dict(effort=effort, n=len(recs), fixed=sum(r["fixed"] for r in recs),
                   explanation_kw=sum(r["explanation_kw"] for r in recs),
                   gen_tokens=sum(r["gen_tokens"] or 0 for r in recs), wall_s=round(time.time() - t0),
                   per_case={r["id"]: {"fixed": r["fixed"], "expl_kw": r["explanation_kw"], "explanation": r["explanation"]} for r in recs})
    (RESULTS / f"t2_{effort}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in summary.items() if k != "per_case"}))
