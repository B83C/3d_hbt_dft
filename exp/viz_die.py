#!/usr/bin/env python3
"""Picture of one design's two dies with the pre-bond DFT on its placement (Open3DBench placement; no routing).

Panels 1-2, per die: cells (grey), injector sites of inbound nets (first sink, blue), outbound nets with a tap after
rules 1 + 2 and the budget (red) and without one (orange ring), the die outline (DEF DIEAREA).
Panels 3-4, die 0: control sharing (inbound net -> scan cell it shares; new dedicated cells as black squares) with
no distance limit and with --share-dist D um.
usage (from exp/): viz_die.py design F D out.png
"""
import math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie, assign_sparse, net_locations

n, F, DIST, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
base = "o3d_data/" + n
U = 2000.0  # DEF units per um
i, o, g = parse_bench(base + ".bench"); part = read_partition(base + ".die", g, i)
ffq = {l.split()[1] for l in open(base + ".iodie") if l.startswith("I ")} - {l.strip() for l in open(base + ".macroin")}
die_xy = None
for l in open(base + ".def"):
    if l.startswith("DIEAREA"):
        v = [int(t) for t in l.replace("(", " ").replace(")", " ").split()[1:-1]]
        die_xy = (v[0] / U, v[1] / U, v[2] / U, v[3] / U); break

fig, axs = plt.subplots(1, 4, figsize=(24, 6.4))
loc0 = None; D0 = None
for d in (0, 1):
    D = SparseDie(i, o, g, part, d)
    loc = net_locations(D, base + ".xy", base + ".ioxy", list(g))
    chain = frozenset(x for x in D.cut_out if x in ffq)
    taps = set(D.budget_drop(D.select_observed(chain), chain, F)[0] if F else D.select_observed(chain))
    ax = axs[d]
    cx = [loc[x][0] / U for x in D.order if x in loc]; cy = [loc[x][1] / U for x in D.order if x in loc]
    ax.scatter(cx, cy, s=0.3, c="#bbbbbb", label=f"cells on die {d} ({len(set(zip(cx, cy)))} placed)")
    ib = [loc[s] for s in D.cut_in if s in loc]
    ax.scatter([p[0] / U for p in ib], [p[1] / U for p in ib], s=4, c="#2b6cb0", marker="x", label=f"injector sites ({len(D.cut_in)} inbound)")
    t = [loc[s] for s in D.cut_out if s in taps and s in loc]; nt = [loc[s] for s in D.cut_out if s not in taps and s in loc]
    ax.scatter([p[0] / U for p in nt], [p[1] / U for p in nt], s=10, facecolors="none", edgecolors="#dd8800", linewidths=0.5,
               label=f"outbound, no tap ({len(D.cut_out) - len(taps)})")
    ax.scatter([p[0] / U for p in t], [p[1] / U for p in t], s=10, c="#cc0000", label=f"outbound, tapped ({len(taps)})")
    if die_xy:
        x0, y0, x1, y1 = die_xy
        ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], c="k", lw=0.8)
    ax.set_title(f"{n} die {d}: rules 1+2, budget {100 * F:g} %"); ax.set_aspect("equal"); ax.set_xlabel("um"); ax.set_ylabel("um")
    ax.legend(loc="upper right", fontsize=7, markerscale=2)
    if d == 0:
        loc0, D0 = loc, D
for k, dist in ((2, math.inf), (3, DIST)):
    ax = axs[k]
    ctl, nc, _ = assign_sparse(D0.cut_in, D0.fanout_cone, D0.pis, D0.fanout_cone, 16, 16, 5000, random.Random(1),
                               loc0 if dist != math.inf else None, dist * U)
    seg_x, seg_y = [], []
    first = {}
    for s, c in ctl.items():
        if s not in loc0: continue
        if c.startswith("__wc"):
            first.setdefault(c, loc0[s])
            a = first[c]
        elif c in loc0:
            a = loc0[c]
        else:
            continue
        seg_x += [loc0[s][0] / U, a[0] / U, None]; seg_y += [loc0[s][1] / U, a[1] / U, None]
    ax.plot(seg_x, seg_y, lw=0.3, c="#2b6cb0", alpha=0.6)
    nw = [first[c] for c in first]
    ax.scatter([p[0] / U for p in nw], [p[1] / U for p in nw], s=8, c="k", marker="s", label=f"new dedicated cells ({nc})")
    if die_xy:
        x0, y0, x1, y1 = die_xy
        ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], c="k", lw=0.8)
    lens = [abs(loc0[s][0] - (loc0[c] if c in loc0 else first.get(c, loc0[s]))[0]) / U +
            abs(loc0[s][1] - (loc0[c] if c in loc0 else first.get(c, loc0[s]))[1]) / U for s, c in ctl.items() if s in loc0]
    lens.sort()
    ax.set_title(f"die 0 control sharing, {'no distance limit' if dist == math.inf else f'd = {dist:g} um'}: "
                 f"median wire {lens[len(lens) // 2]:.0f} um, max {lens[-1]:.0f} um")
    ax.set_aspect("equal"); ax.set_xlabel("um"); ax.legend(loc="upper right", fontsize=7)
plt.tight_layout(); plt.savefig(out, dpi=110)
print("saved", out)
