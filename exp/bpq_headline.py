#!/usr/bin/env python3
"""Headline numbers for one design on its placer split (abstract-ready): per die and total
- cross-die nets, taps (rules 1 + 2 at the per-die budget, and the full rule 1 + 2 set), dedicated cells;
- DFT area of four schemes (same GE table as area_model.py / part_gran.py):
    ours (XOR)    0.75 x inbound + 2.34 x taps + 7 x dedicated control and observation cells
    ours (matrix) 0.75 x inbound + 0.83 x taps + periphery (64-cell columns) + 7 x dedicated control cells
    MUX reuse     3 x inbound + 2.34 x outbound not driven by a flip-flop + 7 x dedicated cells (Agrawal/Ho/Kumar DFT)
    full wrapper  10 x inbound + 7 x outbound
- the design's own logic area in NAND2 equivalents (DEF components x LEF macro sizes / NAND2_X1), so the DFT
  area can be quoted as a share of this design, not only extrapolated to the 5 M-gate target;
- die crossings per combinational path (mean, max) on the placer split.
usage (from a dir with o3d_data/, tf_budget.txt): bpq_headline.py design def_file macro_lef
"""
import json, math, random, re, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie, assign_sparse

n, deff, lef = sys.argv[1:4]
B = {(l.split()[0], int(l.split()[1])): float(l.split()[2]) for l in open("tf_budget.txt")}
TG, XOR, SCAN, TAP = 0.75, 2.34, 7.0, 0.83
COL, ROW, RMAX = 1.0 + 1.0 + 7.0 + 2.34, 5.34 + 2.0, 64

# design logic area (NanGate45 NAND2 equivalents)
size = {}
cur = None
for l in open(lef):
    m = re.match(r"\s*MACRO\s+(\S+)", l)
    if m: cur = m.group(1)
    m = re.match(r"\s*SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", l)
    if m and cur: size[cur] = float(m.group(1)) * float(m.group(2))
nand2 = size["NAND2_X1"]
area = 0.0; cnt = collections.Counter()
txt = open(deff).read()
comp = txt[txt.index("\nCOMPONENTS"):txt.index("END COMPONENTS")]
for m in re.finditer(r"-\s+\S+\s+(\S+)", comp):
    mst = re.sub(r"_(upper|bottom)$", "", m.group(1))
    if mst in size and not mst.startswith(("FILL", "TAP", "HBT")):
        area += size[mst]; cnt["logic"] += 1
    else:
        cnt["other:" + mst.split("_")[0]] += 1
design_ge = area / nand2


def grid(T):
    if T == 0: return 0.0
    return min(COL * math.ceil(T / R) + ROW * R for R in range(1, RMAX + 1))


base = "o3d_data/" + n
i, o, g = parse_bench(base + ".bench"); part = read_partition(base + ".die", g, i)
ffq = {l.split()[1] for l in open(base + ".iodie") if l.startswith("I ")} - {l.strip() for l in open(base + ".macroin")}
tot = collections.Counter(); per = {}
for d in (0, 1):
    D = SparseDie(i, o, g, part, d)
    chain = frozenset(x for x in D.cut_out if x in ffq)
    full = D.select_observed(chain)
    F = B[(n, d)]
    taps = D.budget_drop(full, chain, F)[0] if F else full
    rng = random.Random(1)
    _, nc, _ = assign_sparse(D.cut_in, D.fanout_cone, D.pis, D.fanout_cone, 16, 16, 5000, rng)
    _, no, _ = assign_sparse(taps, D.fanin_cone, D.pos, D.fanin_cone, 16, 16, 5000, rng)
    nonff = [x for x in D.cut_out if x not in chain]
    _, no_m, _ = assign_sparse(nonff, D.fanin_cone, D.pos, D.fanin_cone, 16, 16, 5000, random.Random(1))
    r = dict(inbound=len(D.cut_in), outbound=len(D.cut_out), taps=len(taps), taps_full=len(full), new_ctl=nc, new_obs=no,
             ours_xor=TG * len(D.cut_in) + XOR * len(taps) + SCAN * (nc + no),
             ours_mat=TG * len(D.cut_in) + TAP * len(taps) + grid(len(taps)) + SCAN * nc,
             ours_mat_full=TG * len(D.cut_in) + TAP * len(full) + grid(len(full)) + SCAN * nc,
             mux_reuse=3 * len(D.cut_in) + XOR * len(nonff) + SCAN * (nc + no_m),
             wrapper=10 * len(D.cut_in) + 7 * len(D.cut_out))
    per[d] = r
    tot.update(r)
# die crossings per combinational path (as part_gran.py)
indeg = {gn: sum(1 for x in ins if x in g) for gn, (_, ins) in g.items()}
users = collections.defaultdict(list)
for gn, (_, ins) in g.items():
    for x in ins:
        if x in g: users[x].append(gn)
q = collections.deque(gn for gn, k in indeg.items() if k == 0); cr = {}
while q:
    gn = q.popleft(); dg = part.get(gn); c = 0
    for x in g[gn][1]:
        dx = part.get(x)
        c = max(c, cr.get(x, 0) + (1 if dx is not None and dg is not None and dx != dg else 0))
    cr[gn] = c
    for u in users[gn]:
        indeg[u] -= 1
        if indeg[u] == 0: q.append(u)
od = part.get("__outdie__", {}); ends = []
for x in o:
    c = cr.get(x, 0)
    if x in part and od.get(x) is not None and od[x] != part[x]: c += 1
    ends.append(c)
S = tot["outbound"]
res = dict(design=n, design_ge=round(design_ge), logic_cells=cnt["logic"], other_cells=dict((k, v) for k, v in cnt.items() if k != "logic"),
           cross_signals=S, signals_per_ge=round(S / design_ge, 4), per_die=per,
           ge_per_signal={k: round(tot[k] / S, 3) for k in ("ours_xor", "ours_mat", "ours_mat_full", "mux_reuse", "wrapper")},
           pct_of_design={k: round(100 * tot[k] / design_ge, 2) for k in ("ours_xor", "ours_mat", "ours_mat_full", "mux_reuse", "wrapper")},
           crossings_mean=round(sum(ends) / len(ends), 2), crossings_max=max(ends))
print(json.dumps(res, indent=1))
