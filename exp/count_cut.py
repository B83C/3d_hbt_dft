#!/usr/bin/env python3
"""Cross-die signal counts per die before and after counting nets driven by die inputs.
usage: count_cut.py <bench> <die file> [...pairs]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie
a = sys.argv[1:]
for b, p in zip(a[::2], a[1::2]):
    i, o, g = parse_bench(b); die = read_partition(p, g, i)
    for d in (0, 1):
        D = SparseDie(i, o, g, die, d)
        if len(D.gates) < 100: continue
        new = len([n for n in D.cut_out if n in set(D.pis)])
        print(f"{os.path.basename(p)} die {d}: cut_in {len(D.cut_in)}, cut_out {len(D.cut_out)} (+{new} driven by die inputs, was {len(D.cut_out)-new}), die gates {len(D.gates)}", flush=True)
