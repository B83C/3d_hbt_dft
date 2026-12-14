"""Testability-aware partitioning, stage A: cell-level KaHyPar partitions with net weights (nets not
driven by a scan flip-flop cost `w`, flip-flop output nets 1), and the taps rules 1 and 1+2 need on each.
One JSON row per (k, w, seed), plus the placement split as reference.
usage: kp_w.py EXPDIR base OUTDIR CONFIG KS WS SEEDS   (comma lists)"""
import sys, collections, random, json, time, os
exp, base, outd, cfg = sys.argv[1:5]
KS, WS, SEEDS = ([int(x) for x in a.split(",")] for a in sys.argv[5:8])
sys.path.insert(0, exp)
import kahypar  # pyright: ignore[reportMissingImports]
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie
i, o, g = parse_bench(base + ".bench")
names = list(g)
xy = [tuple(map(int, l.split())) for l in open(base + ".xy")]
ioxy = {}
for l in open(base + ".ioxy"):
    k, n, x, y = l.split(); ioxy[(k, n)] = (int(x), int(y))
ffq = {n for (k, n) in ioxy if k == "I"} - {l.strip() for l in open(base + ".macroin")}
vid = {}
def V(key): return vid.setdefault(key, len(vid))
gv = {gn: V(("c",) + xy[k]) for k, gn in enumerate(names)}
drv = dict(gv)
for (k, n), p in ioxy.items():
    if k == "I": drv[n] = V(("c",) + p)
for n in i:
    if n not in drv: drv[n] = V(("pi", n))
pins = collections.defaultdict(set)
for gn, (_, ins) in g.items():
    for x in ins: pins[x].add(gv[gn])
for (k, n), p in ioxy.items():
    if k == "O": pins[n].add(V(("c",) + p))
nets = []
for n, s in pins.items():
    s = set(s)
    if n in drv: s.add(drv[n])
    if len(s) > 1: nets.append((n, sorted(s)))
vw = collections.Counter(gv.values())
nv = len(vid)
def measure(die, io):
    pfx = f"{outd}/kp_{os.getpid()}"
    open(pfx + ".die", "w").write("\n".join(map(str, die)) + "\n")
    open(pfx + ".iodie", "w").write("".join(f"{a} {b} {v}\n" for (a, b), v in io.items()))
    part = read_partition(pfx + ".die", g, i)
    cut = t1 = t2 = ffcut = 0
    for d in (0, 1):
        D = SparseDie(i, o, g, part, d)
        chain = frozenset(x for x in D.cut_out if x in ffq)
        cut += len(D.cut_out); ffcut += len(chain); t1 += len(D.select_observed()); t2 += len(D.select_observed(chain))
    return cut, ffcut, t1, t2
def run(k, wnl, seed=1):
    eidx = [0]; flat = []; w = []
    for n, s in nets:
        flat += s; eidx.append(len(flat)); w.append(1 if n in ffq else wnl)
    h = kahypar.Hypergraph(nv, len(nets), eidx, flat, k, w, [max(1, vw[v]) for v in range(nv)])
    c = kahypar.Context(); c.loadINIconfiguration(cfg); c.setK(k); c.setEpsilon(0.03); c.setSeed(seed); c.suppressOutput(True)
    kahypar.partition(h, c)
    blk = [h.blockID(v) for v in range(nv)]
    if k == 2: m = {0: 0, 1: 1}
    else:
        rng = random.Random(seed); size = collections.Counter(); 
        for v in range(nv): size[blk[v]] += max(1, vw[v])
        load = [0, 0]; m = {}
        for b in sorted(range(k), key=lambda b: (-size[b], rng.random())):
            d = 0 if load[0] <= load[1] else 1; m[b] = d; load[d] += size[b]
    dv = [m[b] for b in blk]
    die = [dv[gv[gn]] for gn in names]
    io = {key: dv[V(("c",) + p)] for key, p in ioxy.items()}
    return measure(die, io)
name = os.path.basename(base)
orig = [int(l) for l in open(base + ".die")]
oio = {}
for l in open(base + ".iodie"):
    a, b, v = l.split(); oio[(a, b)] = int(v)
cut, ffcut, t1, t2 = measure(orig, oio)
print(json.dumps(dict(design=name, split="placement", cells=nv, outbound=cut, ff_outbound=ffcut, taps_r1=t1, taps_r12=t2)), flush=True)
for k in KS:
    for wnl in WS:
        for seed in SEEDS:
            t0 = time.time(); cut, ffcut, t1, t2 = run(k, wnl, seed)
            print(json.dumps(dict(design=name, split="kahypar", k=k, w=wnl, seed=seed, cells=nv, outbound=cut, ff_outbound=ffcut,
                                  taps_r1=t1, taps_r12=t2, t=round(time.time() - t0, 1))), flush=True)
