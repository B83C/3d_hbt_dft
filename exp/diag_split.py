#!/usr/bin/env python3
"""Why were used-logic faults missed only on a die? For a sample of such faults, follow the fanout
in the full design and report how it leaves the die and what it reaches.
usage: diag_split.py <bench> <die file> <die> <die workdir> <ceiling workdir> [n]"""
import collections, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie
from diag_live import live_nets
bench, part, d, wd, wc = sys.argv[1:6]; d = int(d); n = int(sys.argv[6]) if len(sys.argv) > 6 else 20
i, o, g = parse_bench(bench); die = read_partition(part, g, i); D = SparseDie(i, o, g, die, d)
live = live_nets(o, g)
L = lambda p: {tuple(f) for f in json.load(open(p))}
only = sorted(f for f in L(wd + "/undetected.json") - L(wc + "/undetected.json") if f[0] in live)
print(f"split-only used misses: {len(only)}; die gates {len(D.gates)}, cut_in {len(D.cut_in)}, cut_out {len(D.cut_out)}, pos {len(D.pos)}")
users = collections.defaultdict(list)
for x, (_, ins) in g.items():
    for y in ins: users[y].append(x)
outset, cut_out, pos = set(o), set(D.cut_out), set(D.pos); outdie = die.get("__outdie__", {})
kinds = collections.Counter()
for f in random.Random(1).sample(only, min(n, len(only))):
    seen, stack, hits = set(), [f[0]], collections.Counter()
    while stack:
        x = stack.pop()
        if x in seen: continue
        seen.add(x)
        if x in cut_out: hits["reaches cut_out"] += 1; continue
        if x in pos: hits["reaches die output"] += 1; continue
        if x in outset: hits[f"output on die {outdie.get(x, die.get(x))}"] += 1
        for u in users[x]:
            if die[u] != d: hits["feeds other-die gate (not in cut_out!)"] += 1
            else: stack.append(u)
    k = ", ".join(sorted(hits)) or "reaches nothing"
    kinds[k] += 1
    print(f, g.get(f[0], ("input",))[0], "->", dict(hits))
print("summary:", dict(kinds))
