#!/usr/bin/env python3
"""Where do the missed faults of a run sit in the design hierarchy? Each fault is assigned the module
of the nearest net with a hierarchical name (BFS in both directions, at most 400 nets), cut to <depth> levels.
usage: diag_hier.py <full bench> <workdir with sample.json, undetected.json> <depth>"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from diag_live import live_nets
i, o, g = parse_bench(sys.argv[1]); wd = sys.argv[2]; depth = int(sys.argv[3])
live = live_nets(o, g)
users = collections.defaultdict(list)
for n, (t, ins) in g.items():
    for x in ins: users[x].append(n)
def mod(n):
    # nearest hierarchical name by BFS both directions
    seen, q = {n}, collections.deque([n])
    while q:
        m = q.popleft()
        if "/" in m: return "/".join(m.split("/")[:depth])
        for x in (g[m][1] if m in g else []) + users[m]:
            if x not in seen and len(seen) < 400: seen.add(x); q.append(x)
    return "?"
s = [tuple(f) for f in json.load(open(wd + "/sample.json"))]
u = {tuple(f) for f in json.load(open(wd + "/undetected.json"))}
used = [f for f in s if f[0] in live]
cache = {}
M = lambda f: cache.setdefault(f[0], mod(f[0]))
A = collections.Counter(M(f) for f in used); B = collections.Counter(M(f) for f in used if f in u)
tot = sum(B.values())
print(f"missed {tot} of {len(used)} used")
for k, c in B.most_common(15): print(f"{c:6d} {100*c/tot:5.1f}% of misses | module cov {100*(1-c/A[k]):6.2f}% of {A[k]:6d} | {k}")
