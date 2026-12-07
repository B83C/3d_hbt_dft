#!/usr/bin/env python3
"""What drives the taps still kept after structural selection with the flip-flop rule (--ff-chain)?
Classes: SRAM read data (<design>.macroin), chip input, or a gate. Selection only, no ATPG.
usage (from exp/): kept_kind2.py <design>...   reads o3d_data/<design>.bench, .die, .iodie, .macroin"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scale import SparseDie  # noqa: E402
from prebond_exp import parse_bench  # noqa: E402
from reuse_exp import read_partition  # noqa: E402

for n in sys.argv[1:]:
    base = f"o3d_data/{n}"
    i, o, g = parse_bench(base + ".bench")
    die = read_partition(base + ".die", g, i)
    ffq = {l.split()[1] for l in open(base + ".iodie") if l.startswith("I ")}
    mac = {l.strip() for l in open(base + ".macroin")}
    ffq -= mac
    for d in (0, 1):
        D = SparseDie(i, o, g, die, d)
        chain = frozenset(x for x in D.cut_out if x in ffq)
        kept = D.select_observed(50000, chain)
        pis = set(D.pis)
        sram = sum(s in mac for s in kept)
        chip = sum(s in pis and s not in mac for s in kept)
        print(f"{n} d{d}: outbound {len(D.cut_out)} kept {len(kept)} | SRAM read data {sram} | chip input {chip} | "
              f"gate {len(kept) - sram - chip}", flush=True)
