"""Testability-aware partitioning, stage B: refine a KaHyPar split on the exact DFT-area objective,
0.75 GE per cross-die net (injector) + 2.3 GE per tap (rules 1 + 2, exact via SparseDie.select_observed).

Start: cell-level KaHyPar with flip-flop-output nets at weight 1 and others at weight W (stage A; W = 2 is best).
Each round: for every tap net, its driving cell is a candidate to move to the other die (the net then stops
crossing if all its sinks are there). Candidates whose move does not increase the cut (counted from net pins)
are sorted by cut gain and moved in a batch of at most M, within the 3 % balance. The exact objective is then
recomputed; the batch is kept if the objective fell, otherwise undone and M halved. Stops after R rounds or M < 1.
usage: part_refine.py EXPDIR base OUTDIR CONFIG K W SEED [R [SAVE]]   -> one JSON line per round
SAVE: write the final split as SAVE.die / SAVE.iodie (R = 0: the KaHyPar split itself)
"""
import sys, collections, random, json, time, os
exp, base, outd, cfg = sys.argv[1:5]
K, W, SEED = int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])
R = int(sys.argv[8]) if len(sys.argv) > 8 else 15
SAVE = sys.argv[9] if len(sys.argv) > 9 else None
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
vid: dict = {}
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
nv = len(vid)
vw = collections.Counter(gv.values())
wt = [max(1, vw[v]) for v in range(nv)]
vnets = collections.defaultdict(list)
for e, (n, s) in enumerate(nets):
    for v in s: vnets[v].append(e)
netidx = {n: e for e, (n, _) in enumerate(nets)}

# start partition
eidx = [0]; flat = []; w = []
for n, s in nets:
    flat += s; eidx.append(len(flat)); w.append(1 if n in ffq else W)
h = kahypar.Hypergraph(nv, len(nets), eidx, flat, K, w, wt)
c = kahypar.Context(); c.loadINIconfiguration(cfg); c.setK(K); c.setEpsilon(0.03); c.setSeed(SEED); c.suppressOutput(True)
kahypar.partition(h, c)
blk = [h.blockID(v) for v in range(nv)]
rng = random.Random(SEED); size = collections.Counter()
for v in range(nv): size[blk[v]] += wt[v]
load = [0, 0]; m = {}
for b in sorted(range(K), key=lambda b: (-size[b], rng.random())):
    d = 0 if load[0] <= load[1] else 1; m[b] = d; load[d] += size[b]
dv = [m[b] for b in blk]
total = sum(wt); lim = 0.515 * total

def evaluate(dv):
    die = [dv[gv[gn]] for gn in names]
    io = {key: dv[V(("c",) + p)] for key, p in ioxy.items()}
    pfx = f"{outd}/kr_{os.getpid()}"
    open(pfx + ".die", "w").write("\n".join(map(str, die)) + "\n")
    open(pfx + ".iodie", "w").write("".join(f"{a} {b} {v}\n" for (a, b), v in io.items()))
    part = read_partition(pfx + ".die", g, i)
    cut = 0; taps = []
    for d in (0, 1):
        D = SparseDie(i, o, g, part, d)
        chain = frozenset(x for x in D.cut_out if x in ffq)
        cut += len(D.cut_out); taps += D.select_observed(chain)
    return cut, taps, 0.75 * cut + 2.3 * len(taps)

name = os.path.basename(base)
cut, taps, obj = evaluate(dv)
start = dict(cut=cut, taps=len(taps), obj=round(obj, 1))
print(json.dumps(dict(design=name, k=K, w=W, seed=SEED, round=0, cut=cut, taps=len(taps), obj=round(obj, 1))), flush=True)
M = max(1, len(taps) // 10)
for rnd in range(1, R + 1):
    if M < 1: break
    t0 = time.time()
    side = [0, 0]
    for v in range(nv): side[dv[v]] += wt[v]
    cand = []
    for n in taps:
        e = netidx.get(n)
        if e is None: continue
        u = drv.get(n)
        if u is None or u not in gv.values() and not isinstance(u, int): continue
        a = dv[u]; gain = 0
        for e2 in vnets[u]:  # cut change if u moves: count nets where u is the only pin on its side
            s = nets[e2][1]; on_a = sum(dv[x] == a for x in s)
            if on_a == 1: gain += 1          # net becomes uncut
            elif on_a == len(s): gain -= 1   # net becomes cut
        if gain >= 0: cand.append((-gain, rng.random(), u))
    cand.sort()
    moved = []; seen = set()
    for _, _, u in cand:
        if len(moved) >= M: break
        if u in seen: continue
        a = dv[u]; b = 1 - a
        if side[b] + wt[u] > lim: continue
        seen.add(u); dv[u] = b; side[a] -= wt[u]; side[b] += wt[u]; moved.append(u)
    if not moved: break
    cut2, taps2, obj2 = evaluate(dv)
    keep = obj2 < obj
    if keep:
        cut, taps, obj = cut2, taps2, obj2
    else:
        for u in moved: dv[u] = 1 - dv[u]
        M //= 2
    print(json.dumps(dict(design=name, k=K, w=W, seed=SEED, round=rnd, moved=len(moved), kept=keep, cut=cut,
                          taps=len(taps), obj=round(obj, 1), t=round(time.time() - t0, 1))), flush=True)
if SAVE:
    die_ = [dv[gv[gn]] for gn in names]
    open(SAVE + ".die", "w").write("\n".join(map(str, die_)) + "\n")
    open(SAVE + ".iodie", "w").write("".join(f"{a} {b} {dv[V(('c',) + p)]}\n" for (a, b), p in ioxy.items()))
print(json.dumps(dict(design=name, k=K, w=W, seed=SEED, final=True, start=start, cut=cut, taps=len(taps), obj=round(obj, 1),
                      change_pct=round(100 * (obj / start["obj"] - 1), 2))), flush=True)
