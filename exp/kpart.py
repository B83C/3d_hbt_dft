#!/usr/bin/env python3
"""Min-cut partition of a .bench netlist with KaHyPar, then map blocks to 2 dies.

k=2: plain min-cut bisection, like the hMetis splits used in papers 11 and 13.
k>2: k min-cut blocks, each assigned to a random die with balanced area. Larger k
gives more cross-die nets, approaching a gate-level split.
Writes one die id per gate, in netlist order (read by reuse_exp.py --part file:PATH).
"""
import argparse, collections, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
import kahypar

ap = argparse.ArgumentParser()
ap.add_argument("bench"); ap.add_argument("out")
ap.add_argument("--k", type=int, default=2)
ap.add_argument("--eps", type=float, default=0.03)
ap.add_argument("--config", required=True)
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()
inputs, outputs, gates = parse_bench(a.bench)
order = list(gates); idx = {g: k for k, g in enumerate(order)}
sinks = collections.defaultdict(set)
for g, (_, ins) in gates.items():
    for i in ins:
        sinks[i].add(idx[g])
edges = []
for net, s in sinks.items():
    pins = set(s)
    if net in idx: pins.add(idx[net])
    if len(pins) > 1: edges.append(sorted(pins))
eidx = [0]; flat = []
for e in edges:
    flat += e; eidx.append(len(flat))
h = kahypar.Hypergraph(len(order), len(edges), eidx, flat, a.k, [1] * len(edges), [1] * len(order))
ctx = kahypar.Context(); ctx.loadINIconfiguration(a.config)
ctx.setK(a.k); ctx.setEpsilon(a.eps); ctx.setSeed(a.seed); ctx.suppressOutput(True)
kahypar.partition(h, ctx)
blk = [h.blockID(v) for v in range(len(order))]
if a.k == 2:
    die = blk
else:
    rng = random.Random(a.seed); ids = list(range(a.k)); rng.shuffle(ids)
    size = collections.Counter(blk); load = [0, 0]; m = {}
    for b in sorted(ids, key=lambda b: -size[b]):
        d = 0 if load[0] <= load[1] else 1
        if rng.random() < 0.5 and abs(load[0] - load[1]) < size[b]: d = 1 - d
        m[b] = d; load[d] += size[b]
    die = [m[b] for b in blk]
open(a.out, "w").write("\n".join(map(str, die)) + "\n")
cut = sum(1 for e in edges if len({die[v] for v in e}) > 1)
print(f"{os.path.basename(a.bench)} k={a.k} cut_nets={cut} gates={len(order)} ratio={cut/len(order):.4f}")
