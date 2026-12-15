"""Cut-granularity sweep, structural part: for one design and several two-die splits from coarse (KaHyPar,
k = 2 .. 1024 blocks, min-cut) to the placer's own gate-level split (and a random cell-level split as a labelled
upper bound), the DFT cost under one GE table, and the die crossings on combinational paths.

DFT cost of three schemes. GE table (sky130-based, as in obs_results.md): scan cell 7 (sdfxtp_1), 2:1 MUX 3 (mux2_1), XOR leaf 2.3,
TG injector 0.75 (drawn 4-bit cell). Per die (both dies summed per split):
  ours      0.75 per inbound net + 2.3 per rule 1 + 2 tap at a 1 % budget + 7 per dedicated cell (disjoint-cone
            sharing onto existing scan cells, as scale.py)
  mux_reuse series-MUX wrapper with flip-flop reuse and disjoint-cone sharing, the DFT of Agrawal ITC13, Ho 2019
            and Kumar et al. 2011 (Kumar also XOR-pairs outputs): 3 per inbound net (series MUX) + 2.3 per outbound
            net not driven by a flip-flop + 7 per dedicated cell
  wrapper   full wrapper, no sharing: 10 per inbound net (scan cell + series MUX) + 7 per outbound net
Crossings: longest number of die crossings on a combinational path (flip-flop/input to flip-flop/output) and the
mean over endpoints; a series-MUX scheme pays one MUX delay per crossing.
usage: part_gran.py EXPDIR base OUTDIR CONFIG die_um2 [SAVEDIR] [--structural-skip]  -> one JSON line per split
SAVEDIR: also write each split as SAVEDIR/<design>_<split>.die / .iodie (for the ATPG part)
"""
import sys, collections, random, json, os, math
exp, base, outd, cfg, area_um2 = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
SAVEDIR = sys.argv[6] if len(sys.argv) > 6 else None
sys.path.insert(0, exp)
import kahypar  # pyright: ignore[reportMissingImports]
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie, assign_sparse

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
ncells = sum(1 for gn, (t, _) in g.items() if t == "BUFF" and not gn.startswith("_g")) + len({p for (k, n), p in ioxy.items() if k == "I"})

def kahypar_split(k, seed=1):
    eidx = [0]; flat = []
    for n, s in nets:
        flat += s; eidx.append(len(flat))
    h = kahypar.Hypergraph(nv, len(nets), eidx, flat, k, [1] * len(nets), wt)
    c = kahypar.Context(); c.loadINIconfiguration(cfg); c.setK(k); c.setEpsilon(0.03); c.setSeed(seed); c.suppressOutput(True)
    kahypar.partition(h, c)
    blk = [h.blockID(v) for v in range(nv)]
    if k == 2: return blk
    rng = random.Random(seed); size = collections.Counter()
    for v in range(nv): size[blk[v]] += wt[v]
    load = [0, 0]; m = {}
    for b in sorted(range(k), key=lambda b: (-size[b], rng.random())):
        d = 0 if load[0] <= load[1] else 1; m[b] = d; load[d] += size[b]
    return [m[b] for b in blk]

def to_files(dv, tag):
    die = [dv[gv[gn]] for gn in names]
    io = {key: dv[V(("c",) + p)] for key, p in ioxy.items()}
    pfx = f"{outd}/gran_{os.getpid()}"
    open(pfx + ".die", "w").write("\n".join(map(str, die)) + "\n")
    open(pfx + ".iodie", "w").write("".join(f"{a} {b} {v}\n" for (a, b), v in io.items()))
    return pfx

def crossings(part):
    """Longest and mean die-crossing count on combinational paths to endpoints (flip-flop D nets, outputs)."""
    dieof = lambda n: part.get(n, part.get("__outdie__", {}).get(n))
    order = SparseDie(i, o, g, part, 0)  # only for nothing; topo below over all gates
    del order
    indeg = {gn: sum(1 for x in ins if x in g) for gn, (_, ins) in g.items()}
    users = collections.defaultdict(list)
    for gn, (_, ins) in g.items():
        for x in ins:
            if x in g: users[x].append(gn)
    q = collections.deque(gn for gn, dgr in indeg.items() if dgr == 0)
    cr: dict = {}
    while q:
        gn = q.popleft(); dg = part.get(gn)
        c = 0
        for x in g[gn][1]:
            dx = part.get(x)
            c = max(c, cr.get(x, 0) + (1 if dx is not None and dg is not None and dx != dg else 0))
        cr[gn] = c
        for u in users[gn]:
            indeg[u] -= 1
            if indeg[u] == 0: q.append(u)
    od = part.get("__outdie__", {})
    ends = []
    for n in o:
        c = cr.get(n, 0)
        if n in part and od.get(n) is not None and od[n] != part[n]: c += 1  # flop on the other die
        ends.append(c)
    return max(ends), sum(ends) / len(ends)

def evaluate(dv, label, k=None):
    pfx = to_files(dv, label) if dv is not None else base
    if SAVEDIR and dv is not None:
        tag_ = f"{os.path.basename(base)}_{'k' + str(k) if k else 'random'}"
        for ext in (".die", ".iodie"):
            open(os.path.join(SAVEDIR, tag_ + ext), "w").write(open(pfx + ext).read())
    part = read_partition(pfx + ".die", g, i)
    ffd_all = ffq
    tot = collections.Counter()
    for d in (0, 1):
        D = SparseDie(i, o, g, part, d)
        chain = frozenset(x for x in D.cut_out if x in ffd_all)
        taps = D.budget_drop(D.select_observed(chain), chain, 0.01)[0]
        r = random.Random(1)
        ctl, nc, _ = assign_sparse(D.cut_in, D.fanout_cone, D.pis, D.fanout_cone, 16, 16, 5000, r)
        obs, no, _ = assign_sparse(taps, D.fanin_cone, D.pos, D.fanin_cone, 16, 16, 5000, r)
        nonff_out = [x for x in D.cut_out if x not in chain]
        r = random.Random(1)
        obs_a, no_a, _ = assign_sparse(nonff_out, D.fanin_cone, D.pos, D.fanin_cone, 16, 16, 5000, r)
        tot["inbound"] += len(D.cut_in); tot["outbound"] += len(D.cut_out); tot["ffd_in"] += len(D.ffd_in)
        tot["taps"] += len(taps); tot["nonff_out"] += len(nonff_out)
        tot["ours_new"] += nc + no; tot["agr_new"] += nc + no_a
    S = tot["outbound"]
    ge = dict(ours=0.75 * tot["inbound"] + 2.3 * tot["taps"] + 7 * tot["ours_new"],
              mux_reuse=3 * tot["inbound"] + 2.3 * tot["nonff_out"] + 7 * tot["agr_new"],
              wrapper=10 * tot["inbound"] + 7 * tot["outbound"])
    mx, mean = crossings(part)
    row = dict(design=os.path.basename(base), split=label, k=k, cells=ncells, cross_signals=S,
               per_cell=round(S / ncells, 4), per_mm2=round(S / (area_um2 / 1e6)), **dict(tot),
               ge_per_signal={m: round(v / S, 3) for m, v in ge.items()},
               pct_logic={m: round(100 * v / ncells, 2) for m, v in ge.items()},
               crossings_max=mx, crossings_mean=round(mean, 3))
    print(json.dumps(row), flush=True)

evaluate(None, "placement")
for k in (2, 16, 128, 1024):
    evaluate(kahypar_split(k), "kahypar", k)
rng = random.Random(1); cell = {}
evaluate([cell.setdefault(v, rng.randint(0, 1)) for v in range(nv)], "random (upper bound)")
