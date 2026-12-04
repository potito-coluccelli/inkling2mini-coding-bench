"""Test 2 - bug fixing. Each case: buggy code, a visible failing test (shown to the model),
hidden tests (run on the fix), and the root cause we expect in the explanation (keywords, scored loosely)."""

CASES = [
 dict(id="binary_search",
  code='''
def find(sorted_list, target):
    """Return index of target in sorted_list, or -1."""
    lo, hi = 0, len(sorted_list) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_list[mid] == target:
            return mid
        if sorted_list[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''',
  visible='assert find([1, 3, 5, 7], 7) == 3',
  hidden='''
assert find([1,3,5,7],7)==3; assert find([1,3,5,7],1)==0; assert find([1,3,5,7],4)==-1
assert find([],1)==-1; assert find([2],2)==0; assert find([2],3)==-1
for n in range(1,40):
    L=list(range(0,2*n,2))
    for i,v in enumerate(L): assert find(L,v)==i
    assert find(L,-1)==-1 and find(L,2*n)==-1 and find(L,1)==-1
''',
  keywords=["lo <= hi", "<=", "last element", "off-by-one", "off by one"]),
 dict(id="mutable_default",
  code='''
def add_tag(tag, tags=[]):
    """Return a list of tags with `tag` appended. If `tags` is given it is extended in place."""
    tags.append(tag)
    return tags
''',
  visible='assert add_tag("a") == ["a"]\nassert add_tag("b") == ["b"]',
  hidden='''
assert add_tag("a")==["a"]; assert add_tag("b")==["b"]
x=["z"]; r=add_tag("y",x); assert r==["z","y"] and x==["z","y"]
assert add_tag("c")==["c"]
''',
  keywords=["mutable default", "default argument", "shared", "None"]),
 dict(id="async_race",
  code='''
import asyncio

class Counter:
    def __init__(self):
        self.value = 0

    async def increment(self):
        current = self.value
        await asyncio.sleep(0)   # simulates an I/O round-trip (e.g. a DB read)
        self.value = current + 1

async def bump_many(counter, n):
    await asyncio.gather(*(counter.increment() for _ in range(n)))
''',
  visible='import asyncio\nc = Counter(); asyncio.run(bump_many(c, 100)); assert c.value == 100, c.value',
  hidden='''
import asyncio
c=Counter(); asyncio.run(bump_many(c,100)); assert c.value==100, c.value
c=Counter(); asyncio.run(bump_many(c,1)); assert c.value==1
import inspect; assert "sleep" in inspect.getsource(Counter.increment), "keep the simulated I/O await"
async def two():
    c=Counter(); await bump_many(c,50); await bump_many(c,50); return c.value
assert asyncio.run(two())==100
''',
  keywords=["race", "lock", "interleav", "await"]),
 dict(id="sql_injection",
  code='''
import sqlite3

def make_db():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE users (name TEXT, email TEXT)")
    db.executemany("INSERT INTO users VALUES (?, ?)",
                   [("alice", "a@x.io"), ("bob", "b@x.io"), ("O'Brien", "o@x.io")])
    return db

def find_user(db, name):
    """Return list of (name, email) rows matching name exactly."""
    query = f"SELECT name, email FROM users WHERE name = '{name}'"
    return db.execute(query).fetchall()
''',
  visible='db = make_db()\nassert find_user(db, "O\'Brien") == [("O\'Brien", "o@x.io")]',
  hidden='''
db=make_db()
assert find_user(db,"O'Brien")==[("O'Brien","o@x.io")]
assert find_user(db,"alice")==[("alice","a@x.io")]
assert find_user(db,"x' OR '1'='1")==[]
assert find_user(db,"nobody")==[]
''',
  keywords=["injection", "parameter", "placeholder", "?"]),
 dict(id="utf8_truncate",
  code='''
def truncate_utf8(s, max_bytes):
    """Truncate s so that its UTF-8 encoding is at most max_bytes long,
    never splitting a character."""
    return s.encode("utf-8")[:max_bytes].decode("utf-8")
''',
  visible='assert truncate_utf8("caffè", 5) == "caff"',
  hidden='''
assert truncate_utf8("caffè",5)=="caff"; assert truncate_utf8("caffè",6)=="caffè"
assert truncate_utf8("",3)==""; assert truncate_utf8("abc",0)==""
s="日本語テキスト🙂ok"
for n in range(0,40):
    r=truncate_utf8(s,n); assert s.startswith(r); assert len(r.encode())<=n
    if len(s.encode())>len(r.encode()): assert len(s[:len(r)+1].encode())>n
''',
  keywords=["multi-byte", "multibyte", "split", "errors", "ignore", "partial", "boundary"]),
 dict(id="late_binding",
  code='''
def make_multipliers(n):
    """Return [f0, f1, ..., f(n-1)] where fi(x) == i * x."""
    return [lambda x: i * x for i in range(n)]
''',
  visible='fs = make_multipliers(3)\nassert [f(10) for f in fs] == [0, 10, 20]',
  hidden='''
fs=make_multipliers(3); assert [f(10) for f in fs]==[0,10,20]
assert make_multipliers(0)==[]
fs=make_multipliers(5); assert fs[4](2)==8 and fs[0](7)==0
''',
  keywords=["late binding", "closure", "default", "captur"]),
 dict(id="split_bill",
  code='''
def split_bill(total, n):
    """Split `total` (a float amount in euros, max 2 decimals) among n people.
    Return a list of n amounts in euros (2 decimals) that sum EXACTLY to total,
    as fair as possible (shares differ by at most 0.01)."""
    share = round(total / n, 2)
    return [share] * n
''',
  visible='parts = split_bill(100.00, 3)\nassert round(sum(parts), 2) == 100.00, parts',
  hidden='''
from decimal import Decimal
def cents(x): return int((Decimal(str(x))*100).to_integral_value())
for total,n in [(100.0,3),(10.0,3),(0.05,3),(99.99,7),(1.0,1),(0.0,4),(123.45,10),(0.1,2)]:
    parts=split_bill(total,n); assert len(parts)==n
    cs=[cents(p) for p in parts]
    assert sum(cs)==cents(total),(total,n,parts)
    assert max(cs)-min(cs)<=1,(total,n,parts)
    for p in parts: assert round(p,2)==p
''',
  keywords=["rounding", "cents", "remainder", "float"]),
 dict(id="generator_twice",
  code='''
import math

def stats(values):
    """Return (mean, population std dev) of an iterable of numbers.
    Raise ValueError on empty input."""
    n = 0
    total = 0.0
    for v in values:
        n += 1
        total += v
    if n == 0:
        raise ValueError("empty")
    mean = total / n
    var = sum((v - mean) ** 2 for v in values) / n
    return mean, math.sqrt(var)
''',
  visible='m, s = stats(x for x in [2, 4, 4, 4, 5, 5, 7, 9])\nassert (m, s) == (5.0, 2.0), (m, s)',
  hidden='''
m,s=stats(x for x in [2,4,4,4,5,5,7,9]); assert (m,s)==(5.0,2.0),(m,s)
assert stats([2,4,4,4,5,5,7,9])==(5.0,2.0)
assert stats(iter([3]))==(3.0,0.0)
for e in ([], iter([]), (x for x in [])):
    try: stats(e); raise AssertionError("no ValueError")
    except ValueError: pass
''',
  keywords=["generator", "iterator", "exhaust", "consumed", "twice", "list("]),
]
