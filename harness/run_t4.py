"""Test 4: polyglot. 2 problems x 4 languages, one repair round with the first failing case shown."""
import json, os, sys, tempfile, time, shutil
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "suites"))
from llm import chat, extract_code, run, save_transcript, ROOT, RESULTS, DEFAULT_EFFORT
from t4_polyglot import PROBLEMS, LANGS

LANG_INFO = {
    "python": dict(fence=("python", "py"), note="Python 3.12, standard library only. Single file."),
    "javascript": dict(fence=("javascript", "js"), note="Node.js 18+ (CommonJS), no npm packages. Single file run with `node main.js`. Read all of stdin (e.g. fs.readFileSync(0))."),
    "rust": dict(fence=("rust", "rs"), note="Rust stable, std only, single file compiled with `rustc -O main.rs` (no Cargo, no crates)."),
    "bash": dict(fence=("bash", "sh", "shell"), note="Bash 5 script run as `bash main.sh`. Only bash builtins and coreutils/grep/sed/awk/sort are allowed."),
}


def build(lang, code, d):
    if lang == "python":
        (d / "main.py").write_text(code); return [sys.executable, "-I", str(d / "main.py")], None
    if lang == "javascript":
        (d / "main.js").write_text(code); return ["node", str(d / "main.js")], None
    if lang == "bash":
        (d / "main.sh").write_text(code); return ["bash", str(d / "main.sh")], None
    (d / "main.rs").write_text(code)
    rc, out, err = run(["rustc", "-O", "-o", str(d / "main"), str(d / "main.rs")], timeout=120)
    if rc != 0:
        return None, "Compilation failed:\n" + err[-2000:]
    return [str(d / "main")], None


def evaluate(p, lang, code):
    d = __import__("pathlib").Path(tempfile.mkdtemp())
    try:
        cmd, cerr = build(lang, code, d)
        if cmd is None:
            return 0, cerr
        passed, first_fail = 0, None
        for inp in p["inputs"]:
            exp = p["ref"](inp)
            rc, out, err = run(cmd, input=inp, timeout=15)
            if rc == 0 and out == exp:
                passed += 1
            elif first_fail is None:
                first_fail = f"Input:\n{inp!r}\nExpected stdout:\n{exp!r}\nGot stdout:\n{out!r}\nExit code {rc}, stderr:\n{err[-800:]}"
        return passed, first_fail
    finally:
        shutil.rmtree(d, ignore_errors=True)


def solve(job, effort):
    p, lang = job
    info = LANG_INFO[lang]
    msgs = [{"role": "user", "content": f"{p['prompt']}\n\nLanguage: {lang}. {info['note']}\nReply with the complete program in a single ```{info['fence'][0]} code block."}]
    rec = dict(id=p["id"], lang=lang, n=len(p["inputs"]), attempts=[])
    for rnd in range(2):
        r = chat(msgs, effort=effort)
        code = extract_code(r["content"], info["fence"])
        passed, fail = evaluate(p, lang, code)
        rec["attempts"].append(dict(r, code=code, passed=passed, fail=fail))
        if passed == len(p["inputs"]):
            break
        msgs += [{"role": "assistant", "content": r["content"]},
                 {"role": "user", "content": f"Your program fails on a test:\n```\n{fail}\n```\nFix it and reply with the complete program in a single ```{info['fence'][0]} block."}]
    rec["pass1"] = rec["attempts"][0]["passed"]; rec["final"] = rec["attempts"][-1]["passed"]
    save_transcript(f"t4_{effort}_{p['id']}_{lang}", rec)
    print(f"{p['id']:12s} {lang:10s} first={rec['pass1']}/{rec['n']} final={rec['final']}/{rec['n']} tokens={sum(a['gen_tokens'] or 0 for a in rec['attempts'])}", flush=True)
    return rec


if __name__ == "__main__":
    effort = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_EFFORT
    jobs = [(p, l) for p in PROBLEMS for l in LANGS]
    t0 = time.time()
    with ThreadPoolExecutor(2) as ex:
        recs = list(ex.map(lambda j: solve(j, effort), jobs))
    summary = dict(effort=effort, wall_s=round(time.time() - t0),
                   gen_tokens=sum(a["gen_tokens"] or 0 for r in recs for a in r["attempts"]),
                   results={f"{r['id']}/{r['lang']}": dict(first=f"{r['pass1']}/{r['n']}", final=f"{r['final']}/{r['n']}",
                                                         first_full=r["pass1"] == r["n"], final_full=r["final"] == r["n"]) for r in recs})
    (RESULTS / f"t4_{effort}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=1))
