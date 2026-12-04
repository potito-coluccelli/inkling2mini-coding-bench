"""Test 1 - 20 Python function problems with hidden tests.
Each problem: id, prompt (spec given to the model), tests (asserts run after the solution).
"""

PROBLEMS = [
 dict(id="int_to_roman",
  prompt="Write `int_to_roman(n: int) -> str` converting 1..3999 to Roman numerals (subtractive notation). Raise ValueError outside that range.",
  tests="""
assert int_to_roman(1)=="I"; assert int_to_roman(4)=="IV"; assert int_to_roman(9)=="IX"
assert int_to_roman(40)=="XL"; assert int_to_roman(1994)=="MCMXCIV"; assert int_to_roman(3999)=="MMMCMXCIX"
assert int_to_roman(444)=="CDXLIV"
for bad in (0,4000,-5):
    try: int_to_roman(bad); raise AssertionError("no ValueError for %r" % bad)
    except ValueError: pass
"""),
 dict(id="merge_intervals",
  prompt="Write `merge_intervals(intervals: list[list[int]]) -> list[list[int]]` that merges overlapping intervals [start, end] (inclusive). Intervals that touch (e.g. [1,2] and [2,3]) must be merged. Input may be unsorted; output sorted by start. Do not mutate the input.",
  tests="""
assert merge_intervals([])==[]
assert merge_intervals([[1,3],[2,6],[8,10],[15,18]])==[[1,6],[8,10],[15,18]]
assert merge_intervals([[1,2],[2,3]])==[[1,3]]
assert merge_intervals([[5,7],[1,2],[3,4]])==[[1,2],[3,4],[5,7]]
assert merge_intervals([[1,10],[2,3],[4,5]])==[[1,10]]
x=[[3,4],[1,2]]; merge_intervals(x); assert x==[[3,4],[1,2]]
"""),
 dict(id="parse_duration",
  prompt="Write `parse_duration(s: str) -> int` returning seconds for strings like '1h30m15s', '45m', '2h', '10s'. Units are h, m, s; each may appear at most once and they must appear in the order h, m, s; numbers are non-negative integers with one or more digits. Raise ValueError for anything else (empty string, unknown unit, wrong order, repeated unit, missing number, whitespace).",
  tests="""
assert parse_duration("1h30m15s")==5415; assert parse_duration("45m")==2700
assert parse_duration("2h")==7200; assert parse_duration("10s")==10; assert parse_duration("0s")==0
assert parse_duration("1h5s")==3605; assert parse_duration("100m")==6000
for bad in ["", "5x", "1h1h", "1m1h", "h", "1 h", "1h ", "-1s", "1.5h", "30"]:
    try: parse_duration(bad); raise AssertionError("no ValueError for %r" % bad)
    except ValueError: pass
"""),
 dict(id="word_wrap",
  prompt="Write `word_wrap(text: str, width: int) -> list[str]` doing greedy word wrapping. Words are separated by any whitespace; lines contain words joined by single spaces and must not exceed `width` characters, except that a word longer than `width` goes on its own line unbroken. Empty/whitespace-only text returns [].",
  tests="""
assert word_wrap("", 10)==[]; assert word_wrap("   ", 5)==[]
assert word_wrap("the quick brown fox", 10)==["the quick","brown fox"]
assert word_wrap("a b c d", 3)==["a b","c d"]
assert word_wrap("hello   world\\n again", 11)==["hello world","again"]
assert word_wrap("tiny supercalifragilistic word", 6)==["tiny","supercalifragilistic","word"]
assert word_wrap("abc", 3)==["abc"]
"""),
 dict(id="lru_cache",
  prompt="Write a class `LRUCache` with `__init__(self, capacity: int)`, `get(self, key) -> value or -1` and `put(self, key, value) -> None`. Both operations must be O(1) average. `get` marks the key as most recently used; `put` on an existing key updates the value and marks it most recent; when over capacity, evict the least recently used key.",
  tests="""
c=LRUCache(2); c.put(1,1); c.put(2,2); assert c.get(1)==1
c.put(3,3); assert c.get(2)==-1
c.put(4,4); assert c.get(1)==-1; assert c.get(3)==3; assert c.get(4)==4
c=LRUCache(2); c.put(1,1); c.put(2,2); c.put(1,10); c.put(3,3); assert c.get(2)==-1; assert c.get(1)==10
c=LRUCache(1); c.put("a",1); c.put("b",2); assert c.get("a")==-1; assert c.get("b")==2
"""),
 dict(id="eval_rpn",
  prompt="Write `eval_rpn(tokens: list[str]) -> int` evaluating a Reverse Polish Notation expression with integer operands (possibly negative, e.g. '-3') and operators + - * /. Division truncates toward zero (like C). Raise ValueError if the expression is malformed (not enough operands, leftover operands, unknown token).",
  tests="""
assert eval_rpn(["2","1","+","3","*"])==9
assert eval_rpn(["4","13","5","/","+"])==6
assert eval_rpn(["10","6","9","3","+","-11","*","/","*","17","+","5","+"])==22
assert eval_rpn(["-7","2","/"])==-3; assert eval_rpn(["7","-2","/"])==-3
assert eval_rpn(["42"])==42
for bad in [["1","+"],["1","2"],["1","2","^"],[]]:
    try: eval_rpn(bad); raise AssertionError("no ValueError for %r" % bad)
    except ValueError: pass
"""),
 dict(id="longest_palindrome",
  prompt="Write `longest_palindrome(s: str) -> str` returning the longest palindromic substring of s. If several have the same maximum length, return the one that appears first. Empty input returns ''. Must handle strings of length 2000 in well under a second.",
  tests="""
assert longest_palindrome("")==""; assert longest_palindrome("a")=="a"
assert longest_palindrome("babad")=="bab"; assert longest_palindrome("cbbd")=="bb"
assert longest_palindrome("abcd")=="a"; assert longest_palindrome("forgeeksskeegfor")=="geeksskeeg"
import time; t=time.time(); s="ab"*1000; r=longest_palindrome(s); assert len(r)==1999, len(r); assert time.time()-t<1.0
"""),
 dict(id="topo_sort",
  prompt="Write `topo_sort(graph: dict[str, list[str]]) -> list[str]` where graph[u] lists nodes that u must come BEFORE (edges u->v). Nodes may appear only as targets. Return a topological order; when several nodes are available, always pick the lexicographically smallest one (so the result is deterministic). Raise ValueError if there is a cycle.",
  tests="""
assert topo_sort({})==[]
assert topo_sort({"b":["a"],"c":[]})==["b","a","c"]
assert topo_sort({"a":["c"],"b":["c"],"c":["d"]})==["a","b","c","d"]
assert topo_sort({"z":["y"],"x":[]})==["x","z","y"]
assert topo_sort({"a":["b"],"d":["b"],"b":["c"]})==["a","d","b","c"]
for g in [{"a":["b"],"b":["a"]},{"a":["a"]},{"a":["b"],"b":["c"],"c":["a"],"d":[]}]:
    try: topo_sort(g); raise AssertionError("no ValueError")
    except ValueError: pass
"""),
 dict(id="flatten_dict",
  prompt="Write `flatten(obj: dict) -> dict` that flattens nested dicts and lists into a single dict with dotted keys. List elements use their index as key part (e.g. 'a.0.b'). Empty dicts and empty lists are kept as leaf values. Non-container values are leaves. Example: {'a': {'b': 1, 'c': [10, {'d': 2}]}} -> {'a.b': 1, 'a.c.0': 10, 'a.c.1.d': 2}.",
  tests="""
assert flatten({})=={}
assert flatten({'a': {'b': 1, 'c': [10, {'d': 2}]}})=={'a.b': 1, 'a.c.0': 10, 'a.c.1.d': 2}
assert flatten({'x': {}, 'y': [], 'z': None})=={'x': {}, 'y': [], 'z': None}
assert flatten({'a': [[1,2],[3]]})=={'a.0.0':1,'a.0.1':2,'a.1.0':3}
assert flatten({'a': {'b': {'c': {'d': 'deep'}}}})=={'a.b.c.d':'deep'}
"""),
 dict(id="calc",
  prompt="Write `calc(expr: str) -> float` evaluating arithmetic expressions with + - * /, parentheses, unary minus/plus, decimal numbers (e.g. '3.5') and arbitrary whitespace, with normal precedence and left associativity. You must NOT use eval, exec, compile or the ast module. Raise ValueError on malformed input; let ZeroDivisionError propagate on division by zero.",
  tests="""
import math
def eq(a,b): return math.isclose(a,b,rel_tol=1e-9)
assert eq(calc("1+2*3"),7); assert eq(calc("(1+2)*3"),9); assert eq(calc("10/4"),2.5)
assert eq(calc("8-3-2"),3); assert eq(calc("16/4/2"),2); assert eq(calc("-(2+3)*2"),-10)
assert eq(calc("2*-3"),-6); assert eq(calc(" 3.5 * 2 "),7); assert eq(calc("--4"),4); assert eq(calc("+1"),1)
assert eq(calc("((((1))))"),1); assert eq(calc("2*(3+(4-1))/3"),4)
for bad in ["", "1+", "(1+2", "1+2)", "1 2", "abc", "*3"]:
    try: calc(bad); raise AssertionError("no ValueError for %r" % bad)
    except ValueError: pass
try: calc("1/0"); raise AssertionError("no ZeroDivisionError")
except ZeroDivisionError: pass
import inspect, sys
src=open(sys.argv[0]).read().split("# === TESTS ===")[0]
for kw in ("eval(","exec(","compile(","import ast","from ast"): assert kw not in src, "forbidden: "+kw
"""),
 dict(id="edit_distance",
  prompt="Write `edit_distance(a: str, b: str) -> int` returning the Levenshtein distance (insert, delete, substitute, each cost 1). Must handle two 1000-char strings in under 2 seconds.",
  tests="""
assert edit_distance("","")==0; assert edit_distance("abc","")==3; assert edit_distance("","ab")==2
assert edit_distance("kitten","sitting")==3; assert edit_distance("flaw","lawn")==2
assert edit_distance("intention","execution")==5; assert edit_distance("same","same")==0
import time; t=time.time(); assert edit_distance("a"*1000,"b"*1000)==1000; assert time.time()-t<2
"""),
 dict(id="rle",
  prompt="Write `rle_encode(s: str) -> str` and `rle_decode(s: str) -> str`. Encoding writes each run as count followed by the character, e.g. 'aaab' -> '3a1b'; counts can be multi-digit ('a'*12 -> '12a'). The input to rle_encode never contains digits. rle_decode must invert rle_encode and raise ValueError on malformed input (e.g. '3', 'a', '3a4': a count with no character, a character with no count, trailing digits).",
  tests="""
assert rle_encode("")==""; assert rle_decode("")==""
assert rle_encode("aaab")=="3a1b"; assert rle_encode("a"*12)=="12a"; assert rle_encode("abc")=="1a1b1c"
assert rle_decode("3a1b")=="aaab"; assert rle_decode("12a")=="a"*12
for s in ["hello  world", "zzzzzzzzzzzzzzzzzzzzzzzzzzz!", "x", "aAaA"]:
    assert rle_decode(rle_encode(s))==s
for bad in ["3","a","3a4"]:
    try: rle_decode(bad); raise AssertionError("no ValueError for %r" % bad)
    except ValueError: pass
"""),
 dict(id="next_permutation",
  prompt="Write `next_permutation(nums: list[int]) -> list[int]` returning (as a new list) the next lexicographically greater permutation; if nums is the last permutation, return the first one (sorted ascending). Handle duplicates and empty lists.",
  tests="""
assert next_permutation([1,2,3])==[1,3,2]; assert next_permutation([3,2,1])==[1,2,3]
assert next_permutation([1,1,5])==[1,5,1]; assert next_permutation([1,5,1])==[5,1,1]
assert next_permutation([])==[]; assert next_permutation([7])==[7]
assert next_permutation([2,3,1])==[3,1,2]; assert next_permutation([1,3,2])==[2,1,3]
x=[1,2,3]; next_permutation(x); assert x==[1,2,3]
"""),
 dict(id="count_islands",
  prompt="Write `count_islands(grid: list[str]) -> int` where grid is a list of equal-length strings of '1' (land) and '0' (water). Count islands using 4-directional connectivity. Empty grid -> 0. Must work on a 300x300 all-land grid without hitting Python's recursion limit.",
  tests="""
assert count_islands([])==0; assert count_islands([""])==0
assert count_islands(["11110","11010","11000","00000"])==1
assert count_islands(["11000","11000","00100","00011"])==3
assert count_islands(["101","010","101"])==5
assert count_islands(["1"*300]*300)==1
"""),
 dict(id="semver_compare",
  prompt="Write `semver_compare(a: str, b: str) -> int` returning -1, 0 or 1, comparing two Semantic Versioning 2.0.0 strings (MAJOR.MINOR.PATCH with optional -prerelease and +build). Follow the full SemVer precedence rules: build metadata is ignored; a pre-release version has lower precedence than the normal version; pre-release identifiers are compared dot by dot, numeric identifiers numerically, alphanumeric ones in ASCII order, numeric identifiers have lower precedence than alphanumeric ones, and a larger set of identifiers wins if all preceding ones are equal.",
  tests="""
order=["1.0.0-alpha","1.0.0-alpha.1","1.0.0-alpha.beta","1.0.0-beta","1.0.0-beta.2","1.0.0-beta.11","1.0.0-rc.1","1.0.0","1.0.1","1.2.0","1.10.0","2.0.0"]
for i in range(len(order)):
    for j in range(len(order)):
        exp=(i>j)-(i<j); got=semver_compare(order[i],order[j])
        assert got==exp, (order[i],order[j],got,exp)
assert semver_compare("1.0.0+build.1","1.0.0+build.2")==0
assert semver_compare("1.0.0-alpha+x","1.0.0-alpha")==0
assert semver_compare("1.0.0-2","1.0.0-10")==-1
"""),
 dict(id="csv_line",
  prompt="Write `parse_csv_line(line: str) -> list[str]` parsing one CSV line (RFC 4180 style) without using the csv module: fields are separated by commas; a field may be enclosed in double quotes, in which case it may contain commas, and a doubled quote \"\" inside a quoted field means a literal quote. Unquoted fields are taken verbatim (no stripping). An empty line yields ['']. Raise ValueError for an unterminated quoted field or for characters after a closing quote other than a comma.",
  tests="""
assert parse_csv_line("")==[""]; assert parse_csv_line("a,b,c")==["a","b","c"]
assert parse_csv_line('a,"b,c",d')==["a","b,c","d"]
assert parse_csv_line('\\x22he said \\x22\\x22hi\\x22\\x22\\x22,x')==['he said \\x22hi\\x22',"x"]
assert parse_csv_line("a,,c,")==["a","","c",""]
assert parse_csv_line(' a , b ')==[" a "," b "]
assert parse_csv_line('""')==[""]; assert parse_csv_line('"",""')==["",""]
for bad in ['"abc', '"a"b,c', 'a,"b']:
    try: parse_csv_line(bad); raise AssertionError("no ValueError for %r" % bad)
    except ValueError: pass
import sys
src=open(sys.argv[0]).read().split("# === TESTS ===")[0]
assert "import csv" not in src and "from csv" not in src
"""),
 dict(id="business_days",
  prompt="Write `business_days(start: datetime.date, end: datetime.date) -> int` counting weekdays (Mon-Fri) in the half-open range [start, end). If end < start, return the negative of business_days(end, start). Must be O(1) (no day-by-day loop): it will be called with ranges spanning thousands of years.",
  tests="""
import datetime as dt, time
D=dt.date
assert business_days(D(2024,1,1),D(2024,1,1))==0
assert business_days(D(2024,1,1),D(2024,1,8))==5   # Mon -> next Mon
assert business_days(D(2024,1,6),D(2024,1,8))==0   # Sat -> Mon
assert business_days(D(2024,1,5),D(2024,1,9))==2   # Fri, Mon
assert business_days(D(2024,1,8),D(2024,1,5))==-1
assert business_days(D(2024,1,3),D(2024,2,1))==21
def slow(a,b):
    n=0
    while a<b:
        n+= a.weekday()<5; a+=dt.timedelta(1)
    return n
import random; random.seed(1)
for _ in range(300):
    a=D(2000,1,1)+dt.timedelta(random.randint(0,4000)); b=a+dt.timedelta(random.randint(0,40))
    assert business_days(a,b)==slow(a,b),(a,b)
t=time.time()
for _ in range(1000): business_days(D(1,1,1),D(9999,12,31))
assert time.time()-t<1
"""),
 dict(id="min_coins",
  prompt="Write `min_coins(coins: list[int], amount: int) -> int` returning the minimum number of coins (unlimited supply of each positive denomination) summing exactly to amount, or -1 if impossible. amount 0 -> 0.",
  tests="""
assert min_coins([1,2,5],11)==3; assert min_coins([2],3)==-1; assert min_coins([1],0)==0
assert min_coins([1,3,4],6)==2; assert min_coins([186,419,83,408],6249)==20
assert min_coins([],5)==-1; assert min_coins([7],14)==2
"""),
 dict(id="group_anagrams",
  prompt="Write `group_anagrams(words: list[str]) -> list[list[str]]` grouping words that are anagrams of each other (case-sensitive, exact characters). Each group must be sorted, duplicates kept; the list of groups is sorted by each group's first element.",
  tests="""
assert group_anagrams([])==[]
assert group_anagrams(["eat","tea","tan","ate","nat","bat"])==[["ate","eat","tea"],["bat"],["nat","tan"]]
assert group_anagrams(["a","a","b"])==[["a","a"],["b"]]
assert group_anagrams(["Ab","bA","ab"])==[["Ab","bA"],["ab"]]
assert group_anagrams([""," "])==[[""],[" "]]
"""),
 dict(id="spiral",
  prompt="Write `spiral(matrix: list[list[int]]) -> list[int]` returning elements in clockwise spiral order starting at the top-left. Must handle non-square, single-row, single-column and empty matrices (including [] and [[]]).",
  tests="""
assert spiral([])==[]; assert spiral([[]])==[]
assert spiral([[1,2,3],[4,5,6],[7,8,9]])==[1,2,3,6,9,8,7,4,5]
assert spiral([[1,2,3,4],[5,6,7,8],[9,10,11,12]])==[1,2,3,4,8,12,11,10,9,5,6,7]
assert spiral([[1],[2],[3]])==[1,2,3]; assert spiral([[1,2,3]])==[1,2,3]
assert spiral([[1,2],[3,4],[5,6]])==[1,2,4,6,5,3]
"""),
]
