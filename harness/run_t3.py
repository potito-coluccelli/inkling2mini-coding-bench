"""Test 3: multi-file feature work on a small todo CLI.
Model sees all project files + feature request, returns full contents of changed/new files.
Scored by: existing tests + hidden tests (pytest), with one repair round showing failing test output.
Usage: python3 harness/run_t3.py [effort] [--reference FILE]
"""
import json, os, re, shutil, sys, time
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
from llm import chat, run, save_transcript, ROOT, RESULTS, DEFAULT_EFFORT

SRC = ROOT / "suites" / "t3_project"
REQUEST = (ROOT / "suites" / "t3_request.md").read_text()
HIDDEN = ROOT / "suites" / "t3_hidden_tests.py"
FILE_RE = re.compile(r"^#{2,4}\s*FILE:\s*`?([\w./-]+)`?\s*\n+```[a-z]*\n(.*?)^```", re.M | re.S)

FORMAT = """Reply with the COMPLETE new content of every file you create or modify, each in this exact format:

### FILE: path/relative/to/project.py
```python
<full file content>
```

Do not output unchanged files. Do not use diffs or "..." placeholders."""


def project_dump(d):
    parts = []
    for p in sorted(d.rglob("*.py")):
        if "__pycache__" in p.parts or p.name.startswith("test_hidden"):
            continue
        parts.append(f"### FILE: {p.relative_to(d)}\n```python\n{p.read_text()}```")
    return "\n\n".join(parts)


def apply(d, text):
    files = FILE_RE.findall(text)
    for rel, body in files:
        if rel.startswith("/") or ".." in rel:
            continue
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(body)
    return [f for f, _ in files]


def test(d):
    shutil.copy(HIDDEN, d / "tests" / "test_hidden.py")
    rc, out, err = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=d, timeout=120)
    (d / "tests" / "test_hidden.py").unlink()
    m_pass = re.search(r"(\d+) passed", out); m_fail = re.search(r"(\d+) (failed|error)", out)
    return int(m_pass.group(1)) if m_pass else 0, int(m_fail.group(1)) if m_fail else (0 if m_pass else 99), out[-3000:]


def main():
    effort = next((a for a in sys.argv[1:] if not a.startswith("--") and "/" not in a), DEFAULT_EFFORT)
    work = RESULTS / f"t3_workdir_{effort}"
    shutil.rmtree(work, ignore_errors=True); shutil.copytree(SRC, work, ignore=shutil.ignore_patterns("__pycache__"))
    if "--reference" in sys.argv:
        ref = Path(sys.argv[sys.argv.index("--reference") + 1]).read_text()
        print("files:", apply(work, ref)); print(test(work)); return
    msgs = [{"role": "system", "content": "You are a senior Python engineer working on an existing codebase."},
            {"role": "user", "content": f"Project files:\n\n{project_dump(work)}\n\n# Task\n\n{REQUEST}\n\n{FORMAT}"}]
    rec = {"effort": effort, "rounds": []}
    t0 = time.time()
    for rnd in range(2):
        r = chat(msgs, effort=effort, max_tokens=20000)
        files = apply(work, r["content"])
        passed, failed, out = test(work)
        rec["rounds"].append(dict(r, files=files, passed=passed, failed=failed, pytest=out))
        print(f"round {rnd+1}: files={files} passed={passed} failed={failed} prompt_tok={r['prompt_tokens']} gen_tok={r['gen_tokens']} wall={r['wall_s']}s finish={r['finish_reason']}", flush=True)
        if failed == 0 and passed > 0:
            break
        msgs += [{"role": "assistant", "content": r["content"]},
                 {"role": "user", "content": f"Running the full test suite (including additional acceptance tests you cannot see) gives:\n```\n{out}\n```\nFix the problems. {FORMAT}"}]
    rec["wall_s"] = round(time.time() - t0)
    save_transcript(f"t3_{effort}", rec)
    total = rec["rounds"][-1]["passed"] + rec["rounds"][-1]["failed"]
    summary = dict(effort=effort, total_tests=total,
                   round1_passed=rec["rounds"][0]["passed"], round1_failed=rec["rounds"][0]["failed"],
                   final_passed=rec["rounds"][-1]["passed"], final_failed=rec["rounds"][-1]["failed"],
                   rounds=len(rec["rounds"]), gen_tokens=sum(x["gen_tokens"] or 0 for x in rec["rounds"]),
                   prompt_tokens=rec["rounds"][0]["prompt_tokens"], wall_s=rec["wall_s"])
    (RESULTS / f"t3_{effort}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
