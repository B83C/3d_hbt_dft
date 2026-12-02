#!/usr/bin/env python3
"""Build a larger design from K independent copies of one netlist, each keeping its own die split.

usage: replicate.py <in prefix> <die file> <out prefix> <K>
Reads <in>.bench and the given .die (with its .iodie); writes <out>.bench, <out>.die and <out>.iodie.
Every name gets the suffix _k<i>, so names starting with _g (cells cut into gates) keep that prefix.
The copies share no signals, so coverage should match one copy within sampling error; the point
is to run the pipeline at this size.
"""
import re, sys

src, die, out, K = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
GATE = re.compile(r"^\s*(\S+)\s*=\s*(\w+)\s*\((.*)\)\s*$")
CONST = re.compile(r"^\s*(\S+)\s*=\s*(vdd|gnd)\s*$", re.I)
lines = [l.split("#", 1)[0].strip() for l in open(src + ".bench")]
lines = [l for l in lines if l]
ids = open(die).read().split()
iod = [l.split() for l in open(re.sub(r"\.die$", ".iodie", die))]
ngates = 0
with open(out + ".bench", "w") as f:
    f.write(f"# {K} independent copies of {src}.bench\n")
    for k in range(K):
        s = f"_k{k}"
        for l in lines:
            if l.startswith("INPUT(") or l.startswith("OUTPUT("):
                a, b = l.split("(", 1)
                f.write(f"{a}({b[:-1].strip()}{s})\n")
            elif (c := CONST.match(l)):
                f.write(f"{c.group(1)}{s} = {c.group(2)}\n"); ngates += k == 0
            else:
                m = GATE.match(l)
                if not m:
                    sys.exit(f"cannot parse: {l}")
                o, t, args = m.groups()
                f.write(f"{o}{s} = {t}({', '.join(x.strip() + s for x in args.split(',') if x.strip())})\n"); ngates += k == 0
assert ngates == len(ids), (ngates, len(ids))
with open(out + ".die", "w") as f:
    for k in range(K):
        f.write("\n".join(ids) + "\n")
with open(out + ".iodie", "w") as f:
    for k in range(K):
        for kind, n, d in iod:
            f.write(f"{kind} {n}_k{k} {d}\n")
print(f"{K} copies x {ngates} gates = {K * ngates} gates")
