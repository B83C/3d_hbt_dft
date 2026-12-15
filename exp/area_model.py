#!/usr/bin/env python3
"""Single stuck-at area model for the 24 dies (one source for README, obs_results, limitations, matrix_results).

Per die at its per-die budget (tf_budget.txt) and, for the matrix, also with every rule 1 + 2 tap (no budget):
re-runs the structural part of scale.py (rules 1 + 2, budget_drop, disjoint-cone sharing with the same random
sequence: control first, then observation, Random(1)) to get the taps and the new control and observation scan
cells separately, and checks them against the stuck-at run (scale_res/*: observed taps and new_cells).

GE (sky130 areas / nand2_1 3.75 um2): TG injector 0.75 (drawn), xor2_1 2.34, scan cell sdfxtp_1 7.0, dfxtp_1 5.34,
inv_1 1.0, buf_4 2.0, 2T read port 0.83 per tap (drawn), precharge + keeper about 1.0.
  xor     0.75 x inbound + 2.34 x taps + 7.0 x (new control + new observation cells)
  matrix  0.75 x inbound + 0.83 x taps + periphery + 7.0 x new control cells (observation needs no scan cells)
          periphery = C x 11.34 (sense inverter, precharge/keeper, MISR bit = sdfxtp + xor2) + R x 7.34 (row shift
          register bit dfxtp + buf_4 row driver); R x C >= taps, R <= RMAX cells per bitline, C minimising cost.
  matrix_tt (test-time constrained) also requires R <= scan shift length per pattern ((flip-flops + new control
          cells, which are scan cells too) / CHAINS), so row reads never lengthen a pattern; costs more columns on
          flip-flop-poor dies.
Run from exp/ with o3d_data/ holding all 12 designs. usage: area_model.py RMAX CHAINS > area_model.jsonl
"""
import json, math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie, assign_sparse

RMAX, CHAINS = int(sys.argv[1]), int(sys.argv[2])
TG, XOR, SCAN, TAP = 0.75, 2.34, 7.0, 0.83
COL, ROW = 1.0 + 1.0 + (7.0 + 2.34), 5.34 + 2.0
B = {(l.split()[0], int(l.split()[1])): float(l.split()[2]) for l in open("tf_budget.txt")}
tag = {0.0: "ffc", 0.005: "tb005", 0.01: "tb01", 0.02: "tb02"}


def grid(T, rmax):
    """Cheapest R x C >= T with R <= rmax: (periphery GE, R, C)."""
    if T == 0:
        return 0.0, 0, 0
    best = None
    for R in range(1, max(1, rmax) + 1):
        C = math.ceil(T / R)
        c = COL * C + ROW * R
        if best is None or c < best[0]:
            best = (c, R, C)
    return best


def last(p): return json.loads(open(p).readlines()[-1])


for n in sorted({k[0] for k in B}):
    base = "o3d_data/" + n
    i, o, g = parse_bench(base + ".bench"); part = read_partition(base + ".die", g, i)
    ffq = {l.split()[1] for l in open(base + ".iodie") if l.startswith("I ")} - {l.strip() for l in open(base + ".macroin")}
    for d in (0, 1):
        F = B[(n, d)]
        D = SparseDie(i, o, g, part, d)
        chain = frozenset(x for x in D.cut_out if x in ffq)
        full = D.select_observed(chain)
        taps = D.budget_drop(full, chain, F)[0] if F else full
        rng = random.Random(1)
        _, nc, _ = assign_sparse(D.cut_in, D.fanout_cone, D.pis, D.fanout_cone, 16, 16, 5000, rng)
        _, no, _ = assign_sparse(taps, D.fanin_cone, D.pos, D.fanin_cone, 16, 16, 5000, rng)
        run = last(f"scale_res/{tag[F]}_{n}_d{d}.jsonl")
        check = dict(taps_equal=len(taps) == run["observed"], cells_equal=nc + no == run["new_cells"])
        flops = sum(1 for p in D.pis if p in ffq)
        L = max(1, math.ceil((flops + nc) / CHAINS))
        row = dict(design=n, die=d, F=F, outbound=len(D.cut_out), inbound=len(D.cut_in), flops=flops,
                   taps_budget=len(taps), taps_full=len(full), new_ctl=nc, new_obs=no, check=check)
        row["xor_ge"] = TG * len(D.cut_in) + XOR * len(taps) + SCAN * (nc + no)
        for lab, T in (("budget", len(taps)), ("full", len(full))):
            p, R, C = grid(T, RMAX)
            row[f"mat_{lab}"] = dict(ge=TG * len(D.cut_in) + TAP * T + p + SCAN * nc, periph=p, R=R, C=C)
            p2, R2, C2 = grid(T, min(RMAX, L))
            row[f"mat_{lab}_tt"] = dict(ge=TG * len(D.cut_in) + TAP * T + p2 + SCAN * nc, periph=p2, R=R2, C=C2)
        row["shift_per_pattern"] = L
        print(json.dumps(row), flush=True)
