#!/usr/bin/env python3
"""Prepare a two-die 3D view of one Open3DBench placement: split the DEF into a bottom-die and a top-die DEF
(components by master suffix _bottom / _upper, suffix stripped so masters match the plain NanGate45 library),
list the hybrid-bond terminals, and the pre-bond DFT markers (tapped outbound nets and injector sites per die,
same selection as scale.py: rules 1 + 2, budget F). Placement only: the Open3DBench DEFs are not routed.
usage (from exp/): view3d/prep.py design F outdir
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie, net_locations

n, F, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
base = "o3d_data/" + n
os.makedirs(out, exist_ok=True)
lines = open(base + ".def").read().split("\n")
head = []
for l in lines:
    if l.startswith("COMPONENTS"):
        break
    if not l.startswith(("PINS", "NETS", "SPECIALNETS")):
        head.append(l)
txt = "\n".join(lines)
comp = txt[txt.index("\nCOMPONENTS"):txt.index("END COMPONENTS")]
dies = {0: [], 1: []}
hbt = []
for m in re.finditer(r"-\s+(\S+)\s+(\S+)(.*?);", comp, re.S):
    inst, master, rest = m.groups()
    p = re.search(r"(PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*(\S+)", rest)
    if not p:
        continue
    if master.startswith("HBT_"):
        hbt.append((int(p.group(2)), int(p.group(3))))
        continue
    d = 1 if master.endswith("_upper") else 0
    m2 = re.sub(r"_(upper|bottom)$", "", master)
    dies[d].append(f"- {inst} {m2} + {p.group(1)} ( {p.group(2)} {p.group(3)} ) {p.group(4)} ;")
for d, cs in dies.items():
    with open(os.path.join(out, f"die{d}.def"), "w") as f:
        f.write("\n".join(h for h in head if h.strip()) + "\n")
        f.write(f"COMPONENTS {len(cs)} ;\n" + "\n".join(cs) + "\nEND COMPONENTS\nEND DESIGN\n")
open(os.path.join(out, "hbt.txt"), "w").write("".join(f"{x} {y}\n" for x, y in hbt))
# DFT markers
i, o, g = parse_bench(base + ".bench"); part = read_partition(base + ".die", g, i)
ffq = {l.split()[1] for l in open(base + ".iodie") if l.startswith("I ")} - {l.strip() for l in open(base + ".macroin")}
with open(os.path.join(out, "markers.txt"), "w") as f:
    for d in (0, 1):
        D = SparseDie(i, o, g, part, d)
        loc = net_locations(D, base + ".xy", base + ".ioxy", list(g))
        chain = frozenset(x for x in D.cut_out if x in ffq)
        taps = D.budget_drop(D.select_observed(chain), chain, F)[0] if F else D.select_observed(chain)
        for s in taps:
            if s in loc: f.write(f"tap {d} {loc[s][0]} {loc[s][1]}\n")
        for s in D.cut_in:
            if s in loc: f.write(f"inj {d} {loc[s][0]} {loc[s][1]}\n")
print({d: len(c) for d, c in dies.items()}, "hbt", len(hbt))
