"""Per-die area of the at-speed additions, structural. For each die at its per-die budget F: taps with rule 2
on and off, flip-flop D inputs fed from the other die (injectors), dedicated control cells with flip-flop-only
sharing (become launch-capable). usage (from exp/): tfarea.py > tf_area.jsonl"""
import json, random, sys
sys.path.insert(0, ".")
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie, assign_sparse
B = {(l.split()[0], int(l.split()[1])): float(l.split()[2]) for l in open("tf_budget.txt")}
for n in ["aes", "ibex", "bp_fe_tcad25", "bp_be_tcad25", "jpeg_cadb1021", "swerv_cadb1021", "swerv_wrapper_tcad25",
          "bp_multi_tcad25", "ariane133_tcad25", "ariane136_tcad25", "bp_tcad25", "bp_quad_cadb0013"]:
    b = "o3d_data/" + n
    i, o, g = parse_bench(b + ".bench"); part = read_partition(b + ".die", g, i)
    ffd = {l.split()[0] for l in open(b + ".ff")}; mac = {l.strip() for l in open(b + ".macroin")}
    for d in (0, 1):
        D = SparseDie(i, o, g, part, d); F = B[(n, d)]
        chain = frozenset(x for x in D.cut_out if x in ffd - mac)
        t_on = D.budget_drop(D.select_observed(chain), chain, F)[0] if F else D.select_observed(chain)
        t_off = D.budget_drop(D.select_observed(), frozenset(), F)[0] if F else D.select_observed()
        r = random.Random(1)
        srcs = [p for p in D.pis if p in ffd and p not in mac]
        ctl, _, _ = assign_sparse(D.cut_in, D.fanout_cone, srcs, D.fanout_cone, 16, 16, 5000, r)
        newc = len({c for c in ctl.values() if c.startswith("__wc")})
        r = random.Random(1)
        ctl0, _, _ = assign_sparse(D.cut_in, D.fanout_cone, D.pis, D.fanout_cone, 16, 16, 5000, r)
        newc0 = len({c for c in ctl0.values() if c.startswith("__wc")})
        print(json.dumps(dict(design=n, die=d, F=F, outbound=len(D.cut_out), inbound=len(D.cut_in),
                              taps_rule2=len(t_on), taps_norule2=len(t_off), ffd_in=len(D.ffd_in),
                              new_cells_any=newc0, new_cells_ffonly=newc)), flush=True)
