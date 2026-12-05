#!/usr/bin/env python3
"""Which faults missed in the undivided full-scan design sit on nets that never toggle?
Simulates W random patterns on the full netlist (bit-parallel, one big int per net). A missed
stuck-at-v fault on a net that takes only value v in every pattern (directly, or on a gate input
for a branch fault) is "never excited": very likely a logically constant net that tie-cell
propagation (diag_const.py) does not find, e.g. reconvergent or XOR constants. The rest of the
misses are excited but never propagated: observability-redundant logic, or aborted by ATPG.
Random simulation cannot prove a net constant, so "never excited" is an upper bound.
usage: diag_toggle.py <full bench> <ceiling workdir>... [--w 4096]"""
import collections, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from diag_live import live_nets

args = sys.argv[1:]
W = 4096
if "--w" in args:
    k = args.index("--w"); W = int(args[k + 1]); del args[k:k + 2]
bench, wds = args[0], args[1:]
inputs, outputs, g = parse_bench(bench)
live, M = live_nets(outputs, g), (1 << W) - 1
rng = random.Random(1)
val = {n: rng.getrandbits(W) for n in inputs}
deg, users = {}, collections.defaultdict(list)
for n, (t, ins) in g.items():
    deg[n] = sum(i in g for i in ins)
    for i in ins:
        if i in g: users[i].append(n)
q = collections.deque(n for n in g if deg[n] == 0)
while q:
    n = q.popleft(); t, ins = g[n]; v = [val[i] for i in ins]
    if t == "AND": r = M
    elif t in ("OR", "XOR"): r = 0
    if t == "AND":
        for x in v: r &= x
    elif t == "OR":
        for x in v: r |= x
    elif t == "XOR":
        for x in v: r ^= x
    elif t == "NOT": r = M ^ v[0]
    elif t == "BUFF": r = v[0]
    elif t == "VDD": r = M
    elif t == "GND": r = 0
    elif t == "NAND":
        r = M
        for x in v: r &= x
        r ^= M
    elif t == "NOR":
        r = 0
        for x in v: r |= x
        r ^= M
    else: raise SystemExit(f"gate type {t}")
    val[n] = r
    for u in users[n]:
        deg[u] -= 1
        if deg[u] == 0: q.append(u)
assert len(val) == len(g) + len(inputs), "netlist has a cycle"

def site(f):
    return f[0] if len(f) == 2 else g[f[0]][1][f[1]]

for wd in wds:
    s = [tuple(f) for f in json.load(open(wd + "/sample.json"))]
    u = {tuple(f) for f in json.load(open(wd + "/undetected.json"))}
    miss = [f for f in u if f[0] in live]
    used = sum(f[0] in live for f in s)
    never = [f for f in miss if val[site(f)] == (M if f[-1] else 0)]  # stuck-at-v, net always v
    print(json.dumps(dict(run=os.path.basename(wd), patterns=W, used=used, missed_used=len(miss),
                          never_excited=len(never), excited_not_observed=len(miss) - len(never),
                          cov_used=round(100 * (1 - len(miss) / used), 2),
                          cov_used_without_never_excited=round(100 * (1 - (len(miss) - len(never)) / (used - len(never))), 2))), flush=True)
