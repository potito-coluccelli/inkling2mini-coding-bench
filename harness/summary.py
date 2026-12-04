"""Print a summary table of whatever results are present in RESULTS_DIR (default ./results)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from llm import RESULTS


def load(name):
    p = RESULTS / name
    return json.loads(p.read_text()) if p.exists() else None


def main():
    print(f"Results in {RESULTS}\n")
    rows = []
    for p in sorted(RESULTS.glob("t1_*.json")):
        d = json.loads(p.read_text())
        rows.append((f"1. Functions [{d['effort']}]", f"{d['pass1']}/{d['n']} first try, {d['pass2']}/{d['n']} after repair",
                     f"{d['gen_tokens']} tok, {d['wall_s'] / 60:.1f} min"))
    for p in sorted(RESULTS.glob("t2_*.json")):
        d = json.loads(p.read_text())
        rows.append((f"2. Bug fixing [{d['effort']}]", f"{d['fixed']}/{d['n']} fixed", f"{d['gen_tokens']} tok, {d['wall_s'] / 60:.1f} min"))
    for p in sorted(RESULTS.glob("t3_*.json")):
        d = json.loads(p.read_text())
        rows.append((f"3. Multi-file [{d['effort']}]", f"{d['round1_passed']}/{d['total_tests']} round 1, {d['final_passed']}/{d['total_tests']} final",
                     f"{d['gen_tokens']} tok, {d['wall_s'] / 60:.1f} min"))
    for p in sorted(RESULTS.glob("t4_*.json")):
        d = json.loads(p.read_text())
        r = d["results"].values()
        rows.append((f"4. Polyglot [{d['effort']}]", f"{sum(x['first_full'] for x in r)}/{len(r)} first try, {sum(x['final_full'] for x in r)}/{len(r)} after repair",
                     f"{d['gen_tokens']} tok, {d['wall_s'] / 60:.1f} min"))
    w = max((len(a) for a, _, _ in rows), default=10)
    for a, b, c in rows:
        print(f"{a:<{w}}  {b:<42} {c}")
    if not rows:
        print("(no test results yet)")

    perf = load("t5_perf.json")
    if perf:
        print("\n5. Speed")
        for r in perf:
            if r["kind"] == "prefill" and r.get("rep") == 0:
                print(f"   prompt {r['prompt_tokens']:>6} tok: prefill {r['prompt_tps']} tok/s, wall {r['wall_s']} s")
            elif r["kind"] == "decode" and r.get("rep") == 0:
                print(f"   decode: {r['gen_tps']} tok/s")
            elif r["kind"].startswith("parallel"):
                print(f"   {r['kind']}: {r['per_request_tps']} tok/s per request, {r['aggregate_tps']} tok/s aggregate")
    needle = load("t5_needle.json")
    if needle:
        print("   needle: " + ", ".join(f"{r['prompt_tokens']} tok -> {'found' if r['found'] else 'MISSED'}" for r in needle))


if __name__ == "__main__":
    main()
