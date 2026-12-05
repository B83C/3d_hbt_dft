#!/usr/bin/env python3
"""Which outbound taps does --obs-select structural keep, and what drives them? A kept tap driven
by a die input (flip-flop Q or chip input) has no other path to observation on its die.
usage (from exp/): kept_kind.py <design>...   reads o3d_data/<design>.bench and .die"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scale import SparseDie
from prebond_exp import parse_bench
from reuse_exp import read_partition
for n in sys.argv[1:]:
    i, o, g = parse_bench(f"o3d_data/{n}.bench"); die = read_partition(f"o3d_data/{n}.die", g, i)
    for d in (0, 1):
        D = SparseDie(i, o, g, die, d); kept = D.select_observed(50000); pis = set(D.pis)
        onlyff = [s for s in kept if s in pis and not any(s in D.gates[u][1] for u in D.users.get(s, ()))]
        ff = sum(s in pis for s in kept)
        print(f"{n} d{d}: outbound {len(D.cut_out)} kept {len(kept)} | kept driven by die input {ff} (no other on-die user {len(onlyff)}) | gate-driven {len(kept)-ff}", flush=True)
