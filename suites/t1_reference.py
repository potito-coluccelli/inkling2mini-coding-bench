"""Reference solutions, used only to validate that the hidden tests are correct."""
REF = {}

REF["int_to_roman"] = '''
def int_to_roman(n):
    if not 1 <= n <= 3999: raise ValueError
    vals=[(1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]
    out=""
    for v,s in vals:
        while n>=v: out+=s; n-=v
    return out
'''
REF["merge_intervals"] = '''
def merge_intervals(iv):
    out=[]
    for a,b in sorted(iv):
        if out and a<=out[-1][1]: out[-1][1]=max(out[-1][1],b)
        else: out.append([a,b])
    return out
'''
REF["parse_duration"] = '''
import re
def parse_duration(s):
    m=re.fullmatch(r"(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?", s)
    if not s or not m: raise ValueError(s)
    h,mi,se=(int(x) if x else 0 for x in m.groups())
    return h*3600+mi*60+se
'''
REF["word_wrap"] = '''
def word_wrap(text, width):
    lines=[]; cur=""
    for w in text.split():
        if not cur: cur=w
        elif len(cur)+1+len(w)<=width: cur+=" "+w
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines
'''
REF["lru_cache"] = '''
from collections import OrderedDict
class LRUCache:
    def __init__(self,c): self.c=c; self.d=OrderedDict()
    def get(self,k):
        if k not in self.d: return -1
        self.d.move_to_end(k); return self.d[k]
    def put(self,k,v):
        self.d[k]=v; self.d.move_to_end(k)
        if len(self.d)>self.c: self.d.popitem(last=False)
'''
REF["eval_rpn"] = '''
def eval_rpn(tokens):
    st=[]
    for t in tokens:
        if t in "+-*/" and len(t)==1:
            if len(st)<2: raise ValueError
            b=st.pop(); a=st.pop()
            st.append(a+b if t=="+" else a-b if t=="-" else a*b if t=="*" else int(a/b))
        else:
            try: st.append(int(t))
            except ValueError: raise ValueError(t)
    if len(st)!=1: raise ValueError
    return st[0]
'''
REF["longest_palindrome"] = '''
def longest_palindrome(s):
    best=(0,0)
    for c in range(len(s)):
        for l,r in ((c,c),(c,c+1)):
            while l>=0 and r<len(s) and s[l]==s[r]: l-=1; r+=1
            if r-l-1>best[1]-best[0]: best=(l+1,r)
    return s[best[0]:best[1]]
'''
REF["topo_sort"] = '''
import heapq
def topo_sort(g):
    nodes=set(g)
    for vs in g.values(): nodes|=set(vs)
    indeg={n:0 for n in nodes}
    for vs in g.values():
        for v in vs: indeg[v]+=1
    h=[n for n in nodes if indeg[n]==0]; heapq.heapify(h); out=[]
    while h:
        u=heapq.heappop(h); out.append(u)
        for v in g.get(u,[]):
            indeg[v]-=1
            if indeg[v]==0: heapq.heappush(h,v)
    if len(out)!=len(nodes): raise ValueError("cycle")
    return out
'''
REF["flatten_dict"] = '''
def flatten(obj):
    out={}
    def rec(p,v):
        if isinstance(v,dict) and v: items=v.items()
        elif isinstance(v,list) and v: items=enumerate(v)
        else: out[p]=v; return
        for k,x in items: rec(f"{p}.{k}" if p else str(k), x)
    for k,v in obj.items(): rec(str(k),v)
    return out
'''
REF["calc"] = '''
import re
def calc(expr):
    toks=re.findall(r"\\d+\\.?\\d*|\\.\\d+|[-+*/()]|\\S", expr); i=0
    def peek(): return toks[i] if i<len(toks) else None
    def take():
        nonlocal i; i+=1; return toks[i-1]
    def e():
        v=t()
        while peek() in ("+","-"):
            op=take(); r=t(); v=v+r if op=="+" else v-r
        return v
    def t():
        v=f()
        while peek() in ("*","/"):
            op=take(); r=f(); v=v*r if op=="*" else v/r
        return v
    def f():
        p=peek()
        if p in ("+","-"): take(); v=f(); return v if p=="+" else -v
        if p=="(":
            take(); v=e()
            if peek()!=")": raise ValueError
            take(); return v
        if p and re.fullmatch(r"\\d+\\.?\\d*|\\.\\d+",p): take(); return float(p)
        raise ValueError
    v=e()
    if i!=len(toks): raise ValueError
    return v
'''
REF["edit_distance"] = '''
def edit_distance(a,b):
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]
        for j,cb in enumerate(b,1):
            cur.append(min(prev[j]+1,cur[j-1]+1,prev[j-1]+(ca!=cb)))
        prev=cur
    return prev[-1]
'''
REF["rle"] = '''
import re, itertools
def rle_encode(s): return "".join(f"{len(list(g))}{c}" for c,g in itertools.groupby(s))
def rle_decode(s):
    if not re.fullmatch(r"(?:\\d+\\D)*", s): raise ValueError
    return "".join(c*int(n) for n,c in re.findall(r"(\\d+)(\\D)", s))
'''
REF["next_permutation"] = '''
def next_permutation(nums):
    a=list(nums); i=len(a)-2
    while i>=0 and a[i]>=a[i+1]: i-=1
    if i<0: return sorted(a)
    j=len(a)-1
    while a[j]<=a[i]: j-=1
    a[i],a[j]=a[j],a[i]; a[i+1:]=reversed(a[i+1:]); return a
'''
REF["count_islands"] = '''
def count_islands(grid):
    if not grid or not grid[0]: return 0
    R,C=len(grid),len(grid[0]); seen=set(); n=0
    for r in range(R):
        for c in range(C):
            if grid[r][c]=="1" and (r,c) not in seen:
                n+=1; st=[(r,c)]; seen.add((r,c))
                while st:
                    y,x=st.pop()
                    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                        a,b=y+dy,x+dx
                        if 0<=a<R and 0<=b<C and grid[a][b]=="1" and (a,b) not in seen: seen.add((a,b)); st.append((a,b))
    return n
'''
REF["semver_compare"] = '''
def semver_compare(a,b):
    def key(v):
        v=v.split("+")[0]; core,_,pre=v.partition("-")
        c=tuple(int(x) for x in core.split("."))
        if not pre: return (c,1,())
        return (c,0,tuple((0,int(p),"") if p.isdigit() else (1,0,p) for p in pre.split(".")))
    ka,kb=key(a),key(b); return (ka>kb)-(ka<kb)
'''
REF["csv_line"] = '''
def parse_csv_line(line):
    out=[]; i=0; n=len(line)
    while True:
        if i<n and line[i]=='"':
            i+=1; f=""
            while True:
                if i>=n: raise ValueError("unterminated")
                if line[i]=='"':
                    if i+1<n and line[i+1]=='"': f+='"'; i+=2; continue
                    i+=1; break
                f+=line[i]; i+=1
            if i<n and line[i]!=",": raise ValueError("junk")
        else:
            j=line.find(",",i); j=n if j<0 else j; f=line[i:j]; i=j
        out.append(f)
        if i>=n: return out
        i+=1
'''
REF["business_days"] = '''
import datetime
def business_days(start,end):
    if end<start: return -business_days(end,start)
    days=(end-start).days; w,r=divmod(days,7); n=w*5; d=start.weekday()
    for k in range(r): n+= (d+k)%7<5
    return n
'''
REF["min_coins"] = '''
def min_coins(coins,amount):
    INF=float("inf"); dp=[0]+[INF]*amount
    for a in range(1,amount+1):
        for c in coins:
            if c<=a and dp[a-c]+1<dp[a]: dp[a]=dp[a-c]+1
    return -1 if dp[amount]==INF else dp[amount]
'''
REF["group_anagrams"] = '''
def group_anagrams(words):
    g={}
    for w in words: g.setdefault("".join(sorted(w)),[]).append(w)
    return sorted((sorted(v) for v in g.values()), key=lambda x:x[0])
'''
REF["spiral"] = '''
def spiral(m):
    out=[]; m=[r[:] for r in m if r]
    while m:
        out+=m.pop(0)
        m=[list(r) for r in zip(*m)][::-1] if m else []
    return out
'''
