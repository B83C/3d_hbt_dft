"""Re-cost saved two-die splits (part_refine.py SAVE) with the dedicated scan cells that sharing adds, and under
Kumar et al.'s own model. usage: part_recost.py EXPDIR base split_prefix label -> one JSON line.
  ours_obj      0.75 x cross-die nets + 2.3 x rule 1 + 2 taps (the stage A/B objective)
  ours_full     ours_obj + 7 x dedicated scan cells (disjoint-cone sharing as scale.py; taps observed, all inbound
                nets controlled)
  kumar_cells   Kumar's count: one added scan cell per cut-net end not at a flip-flop (outbound nets not driven
                by a flip-flop, plus inbound nets read by logic); no sharing
  kumar_ge      kumar_cells x 7
"""
import sys, json, random, os
exp, base, pfx, label = sys.argv[1:5]
sys.path.insert(0, exp)
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie, assign_sparse
i, o, g = parse_bench(base + ".bench")
ffq = {l.split()[1] for l in open(base + ".iodie") if l.startswith("I ")} - {l.strip() for l in open(base + ".macroin")}
part = read_partition(pfx + ".die", g, i)
cut = taps = new = kum = 0
for d in (0, 1):
    D = SparseDie(i, o, g, part, d)
    chain = frozenset(x for x in D.cut_out if x in ffq)
    t = D.select_observed(chain)
    r = random.Random(1)
    _, nc, _ = assign_sparse(D.cut_in, D.fanout_cone, D.pis, D.fanout_cone, 16, 16, 5000, r)
    _, no, _ = assign_sparse(t, D.fanin_cone, D.pos, D.fanin_cone, 16, 16, 5000, r)
    cut += len(D.cut_out); taps += len(t); new += nc + no
    kum += sum(1 for x in D.cut_out if x not in chain) + len(D.cut_in)
obj = 0.75 * cut + 2.3 * taps
print(json.dumps(dict(design=os.path.basename(base), split=label, cut=cut, taps=taps, dedicated=new,
                      ours_obj=round(obj, 1), ours_full=round(obj + 7 * new, 1), kumar_cells=kum, kumar_ge=7 * kum)), flush=True)
