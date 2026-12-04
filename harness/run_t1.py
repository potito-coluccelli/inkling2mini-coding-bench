"""Test 1: function problems. pass@1 and pass after one repair round with test feedback.
Usage: python3 harness/run_t1.py [effort] [--validate] [--jobs N]
"""
import json, sys, tempfile, os, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "suites"))
from llm import chat, extract_code, run, save_transcript, ROOT, RESULTS, DEFAULT_EFFORT
from t1_functions import PROBLEMS

SYSTEM = ("You are an expert Python programmer. Reply with a single ```python code block containing the complete "
          "solution (imports included). Do not include tests, example usage or explanations outside the code block. "
          "Use only the Python standard library.")


def check(code, tests):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(code + "\n\n# === TESTS ===\n" + tests + "\nprint('ALL_OK')\n")
        path = f.name
    rc, out, err = run([sys.executable, "-I", path], timeout=30)
    os.unlink(path)
    ok = rc == 0 and "ALL_OK" in out
    return ok, (err or out)[-1500:]


def solve(p, effort):
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": p["prompt"]}]
    r1 = chat(msgs, effort=effort)
    code1 = extract_code(r1["content"], ("python", "py"))
    ok1, err1 = check(code1, p["tests"])
    rec = {"id": p["id"], "effort": effort, "pass1": ok1, "pass2": ok1, "attempts": [dict(r1, code=code1, error=None if ok1 else err1)]}
    if not ok1:
        msgs += [{"role": "assistant", "content": r1["content"]},
                 {"role": "user", "content": "Your solution failed the hidden tests with this output:\n```\n" + err1 +
                  "\n```\nFix it and reply with the complete corrected solution in one ```python block."}]
        r2 = chat(msgs, effort=effort)
        code2 = extract_code(r2["content"], ("python", "py"))
        ok2, err2 = check(code2, p["tests"])
        rec["pass2"] = ok2
        rec["attempts"].append(dict(r2, code=code2, error=None if ok2 else err2))
    save_transcript(f"t1_{effort}_{p['id']}", rec)
    a = rec["attempts"]
    print(f"[{effort}] {p['id']:20s} pass1={ok1!s:5} pass2={rec['pass2']!s:5} tokens={sum(x['gen_tokens'] or 0 for x in a)} wall={sum(x['wall_s'] for x in a):.0f}s", flush=True)
    return rec


def main():
    args = sys.argv[1:]
    if "--validate" in args:
        from t1_reference import REF
        bad = 0
        for p in PROBLEMS:
            ok, err = check(REF[p["id"]], p["tests"])
            print(p["id"], "OK" if ok else "FAIL\n" + err); bad += not ok
        sys.exit(bad)
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 2
    effort = next((a for a in args if not a.startswith("--") and not a.isdigit()), DEFAULT_EFFORT)
    t0 = time.time()
    with ThreadPoolExecutor(jobs) as ex:
        recs = list(ex.map(lambda p: solve(p, effort), PROBLEMS))
    summary = {
        "effort": effort, "n": len(recs),
        "pass1": sum(r["pass1"] for r in recs), "pass2": sum(r["pass2"] for r in recs),
        "gen_tokens": sum(a["gen_tokens"] or 0 for r in recs for a in r["attempts"]),
        "first_attempt_tokens": [r["attempts"][0]["gen_tokens"] for r in recs],
        "truncated": sum(a["finish_reason"] == "length" for r in recs for a in r["attempts"]),
        "wall_s": round(time.time() - t0), "jobs": jobs,
        "per_problem": {r["id"]: {"pass1": r["pass1"], "pass2": r["pass2"]} for r in recs},
    }
    out = RESULTS / f"t1_{effort}.json"
    out.write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "per_problem"}, indent=1))


if __name__ == "__main__":
    main()
