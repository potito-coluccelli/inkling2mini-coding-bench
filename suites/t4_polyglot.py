"""Test 4 - same two problems in Python, JavaScript (Node), Rust and Bash.
Programs read stdin and write stdout; expected outputs come from the Python references below."""

P_LEADERBOARD = """Write a program that reads lines from standard input. Each valid line has the form `name,score`:
- exactly one comma;
- `name` is non-empty after trimming surrounding whitespace (the trimmed name is used);
- `score` is a base-10 integer (optional leading `+` or `-`) after trimming surrounding whitespace.
Ignore every other line (including blank lines). If a name appears several times, keep its highest score.
Print the top 3 names by score descending, ties broken by name in ascending byte/ASCII order, one per line as `name: score`.
If there are fewer than 3 names print them all; if none, print nothing. Scores fit in a signed 64-bit integer."""

P_BRACKETS = """Write a program that reads lines from standard input and, for each line, checks whether the brackets `()`, `[]` and `{}` are balanced and properly nested (all other characters are ignored).
For each input line print exactly one output line:
- `OK` if balanced;
- `ERR N` otherwise, where N is a 1-based character position: if a closing bracket does not match the most recent unmatched opening bracket (or there is none), N is the position of that closing bracket; if the line ends with unmatched opening brackets, N is the position of the earliest (leftmost) unmatched opening bracket.
Input is ASCII. Lines are separated by `\\n`; a trailing newline at the end of input does not create an extra empty line, but empty lines in the middle are valid lines (print `OK`)."""


def ref_leaderboard(inp):
    best = {}
    for line in inp.split("\n"):
        if line.count(",") != 1: continue
        n, s = line.split(","); n = n.strip(); s = s.strip()
        if not n: continue
        t = s[1:] if s[:1] in "+-" else s
        if not t or not t.isascii() or not t.isdigit(): continue
        v = int(s); best[n] = max(best.get(n, v), v)
    top = sorted(best.items(), key=lambda kv: (-kv[1], kv[0].encode()))[:3]
    return "".join(f"{n}: {v}\n" for n, v in top)


def ref_brackets(inp):
    if inp.endswith("\n"): inp = inp[:-1]
    if inp == "": return ""
    out = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for line in inp.split("\n"):
        st = []; err = None
        for i, ch in enumerate(line, 1):
            if ch in "([{": st.append((ch, i))
            elif ch in ")]}":
                if not st or st[-1][0] != pairs[ch]: err = i; break
                st.pop()
        if err is None and st: err = st[0][1]
        out.append("OK" if err is None else f"ERR {err}")
    return "".join(o + "\n" for o in out)


LB_INPUTS = [
    "alice,10\nbob,20\ncarol,15\ndave,5\n",
    "x,1\n",
    "",
    "  bob , 7 \nbob,3\nann,7\nzed,7\n",
    "a,1,2\n,5\nb,\nc,abc\nd,+4\ne,-2\nf,1.5\ng, -9 \n\n",
    "Zed,5\nzed,5\nAl,5\n",
    "big,9223372036854775807\nsmall,-9223372036854775808\nmid,0\nb,9223372036854775806\n",
    "\n\n",
    "p,1\np,2\np,-3",
]
BR_INPUTS = [
    "()\n([]{})\n(]\n((\n)\n",
    "a(b[c]d)e\n{[(])}\n",
    "",
    "\n\nx\n",
    "((())\n(()))\n[{}](\n",
    "no brackets here\n}{\n",
    "(" * 1000 + ")" * 1000 + "\n" + "[" * 500 + "\n",
    "([{}])",
]

PROBLEMS = [
    dict(id="leaderboard", prompt=P_LEADERBOARD, ref=ref_leaderboard, inputs=LB_INPUTS),
    dict(id="brackets", prompt=P_BRACKETS, ref=ref_brackets, inputs=BR_INPUTS),
]
LANGS = ["python", "javascript", "rust", "bash"]
