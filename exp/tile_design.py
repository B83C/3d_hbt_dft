#!/usr/bin/env python3
"""Scale test: tile K independent copies of a converted design side by side into one design (all net names prefixed
t<k>_, placements offset by whole die widths), with every side file the flow reads (.bench .die .iodie .macroin .ff
.xy .ioxy). The copies share nothing, so per-signal results equal the original's by construction: this tests how
the flow scales (runtime, memory), not new circuit behaviour.
usage: tile_design.py base K out_base die_width_dbu [cols]
"""
import re, sys

base, K, out, W = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
cols = int(sys.argv[5]) if len(sys.argv) > 5 else 2
tok = re.compile(r"[^\s(),=]+")


def pre(k, name):
    return f"t{k}_{name}"


with open(out + ".bench", "w") as fo:
    fo.write(f"# {K} tiled copies of {base}\n")
    lines = [l for l in open(base + ".bench") if l.strip() and not l.startswith("#")]
    for kind in ("INPUT", "OUTPUT"):
        for k in range(K):
            for l in lines:
                if l.startswith(kind + "("):
                    fo.write(f"{kind}({pre(k, l[len(kind) + 1:l.rindex(')')])})\n")
    for k in range(K):
        for l in lines:
            if l.startswith(("INPUT(", "OUTPUT(")):
                continue
            lhs, rhs = l.split("=", 1)
            rhs = rhs.strip()
            if "(" in rhs:
                fn, args = rhs.split("(", 1)
                args = ", ".join(pre(k, a.strip()) for a in args.rstrip().rstrip(")").split(","))
                fo.write(f"{pre(k, lhs.strip())} = {fn}({args})\n")
            else:
                fo.write(f"{pre(k, lhs.strip())} = {rhs}\n")
die = open(base + ".die").read().split()
open(out + ".die", "w").write("\n".join(die * K) + "\n")
with open(out + ".iodie", "w") as f:
    for k in range(K):
        for l in open(base + ".iodie"):
            a, n, d = l.split(); f.write(f"{a} {pre(k, n)} {d}\n")
with open(out + ".macroin", "w") as f:
    for k in range(K):
        for l in open(base + ".macroin"):
            if l.strip(): f.write(pre(k, l.strip()) + "\n")
with open(out + ".ff", "w") as f:
    for k in range(K):
        for l in open(base + ".ff"):
            q, d, c = l.split(); f.write(f"{pre(k, q)} {pre(k, d)} {c}\n")
off = lambda k: ((k % cols) * W, (k // cols) * W)
with open(out + ".xy", "w") as f:
    for k in range(K):
        dx, dy = off(k)
        for l in open(base + ".xy"):
            x, y = map(int, l.split()); f.write(f"{x + dx} {y + dy}\n")
with open(out + ".ioxy", "w") as f:
    for k in range(K):
        dx, dy = off(k)
        for l in open(base + ".ioxy"):
            a, n, x, y = l.split(); f.write(f"{a} {pre(k, n)} {int(x) + dx} {int(y) + dy}\n")
print("tiled", K, "copies ->", out)
