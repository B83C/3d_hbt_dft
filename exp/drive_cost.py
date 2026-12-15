#!/usr/bin/env python3
"""Control matrix (bits that drive the TG injectors) cost, stuck-at, matrix observation already on.
Per die at its per-die budget; dedicated control cells recomputed with assign_sparse (same random sequence as
scale.py), with locality d for variant C. GE: TG 0.75, bit BIT (drawn static 6T: 1.67), read port 0.83 per tap,
read periphery as area_model.py (64-cell columns), write column WCOL = scan flip-flop 7.0 (column data) + 2 bitline
drivers 2 x 1.0 = 9.0; rows are shared with the read matrix (no extra row cost while R <= 64).
  today  0.75 x inbound + 7 x dedicated control cells (shared scan cells cost nothing)
  A      dedicated control cells -> bits (sharing kept, d = inf)
  B      one bit per inbound net, no sharing (no sharing wires)
  C(d)   share within d um, the dedicated control cells at that d -> bits
Write test time per pattern: R row writes, each after loading C_w column bits; with W write-data chains of
length C_w / W: R x ceil(C_w / W) cycles, against the scan shift (flip-flops + dedicated cells) / CHAINS.
usage (from a dir with o3d_data/ incl .xy/.ioxy, tf_budget.txt, am64.jsonl): drive_cost.py BIT CHAINS > drive_cost.jsonl
"""
import json, math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie, assign_sparse, net_locations

BIT, CHAINS = float(sys.argv[1]), int(sys.argv[2])
TG, TAP, WCOL, RMAX = 0.75, 0.83, 9.0, 64
COL, ROW = 1.0 + 1.0 + 7.0 + 2.34, 5.34 + 2.0
AM = {(r["design"], r["die"]): r for r in map(json.loads, open("am64.jsonl"))}


def read_periph(T):
    if T == 0: return 0.0, 0
    best = min((COL * math.ceil(T / R) + ROW * R, R) for R in range(1, RMAX + 1))
    return best


for (n, d), am in sorted(AM.items()):
    base = "o3d_data/" + n
    i, o, g = parse_bench(base + ".bench"); part = read_partition(base + ".die", g, i)
    D = SparseDie(i, o, g, part, d)
    T = am["taps_budget"]; inb = len(D.cut_in)
    rp, R = read_periph(T)
    R = max(R, 1)
    row = dict(design=n, die=d, inbound=inb, outbound=am["outbound"], taps=T, rows=R, flops=am["flops"])
    have_xy = os.path.exists(base + ".xy")
    loc = net_locations(D, base + ".xy", base + ".ioxy", list(g)) if have_xy else None
    nct = {}
    for dist in ([10, 20, 50] if have_xy else []) + [math.inf]:
        _, nc, _ = assign_sparse(D.cut_in, D.fanout_cone, D.pis, D.fanout_cone, 16, 16, 5000, random.Random(1),
                                 loc if dist != math.inf else None, dist * 2000)
        nct[str(dist)] = nc
    obs = TAP * T + rp
    def ctl_cost(bits, shared_cells=0):
        cw = math.ceil(bits / R) if bits else 0
        return TG * inb + BIT * bits + WCOL * cw + 7.0 * shared_cells, cw
    today = TG * inb + 7.0 * nct["inf"]
    a, cwa = ctl_cost(nct["inf"]); b, cwb = ctl_cost(inb)
    row["ctl_cells"] = nct
    row["ge"] = {"today": obs + today, "A": obs + a, "B": obs + b}
    row["write_cols"] = {"A": cwa, "B": cwb}
    for k in ("10", "20", "50"):
        if k in nct:
            c, cwc = ctl_cost(nct[k]); row["ge"][f"C{k}"] = obs + c; row["write_cols"][f"C{k}"] = cwc
    L = math.ceil((am["flops"] + nct["inf"]) / CHAINS)
    row["shift_per_pattern"] = L
    row["write_cycles"] = {k: R * math.ceil(v / CHAINS) for k, v in row["write_cols"].items()}
    print(json.dumps(row), flush=True)
