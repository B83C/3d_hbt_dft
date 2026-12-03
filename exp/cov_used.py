#!/usr/bin/env python3
"""Coverage of a scale.py run over all sampled faults and over used logic only (faults whose net
reaches an output of the undivided full-scan netlist, as in cmp_wrapper.py).
usage: cov_used.py [--strip-copy] <full bench> <workdir> [<workdir> ...]   (one JSON line per workdir)
--strip-copy: the runs are on replicate.py copies of <full bench>; the _k<i> suffix is removed
before the lookup, which is exact because the copies share no signals."""
import json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from diag_live import live_nets
args = sys.argv[1:]
strip = args[0] == "--strip-copy"
if strip:
    args = args[1:]
i, o, g = parse_bench(args[0]); live = live_nets(o, g)
base = (lambda n: re.sub(r"_k\d+$", "", n)) if strip else (lambda n: n)
for w in args[1:]:
    s = [tuple(f) for f in json.load(open(w + "/sample.json"))]
    u = {tuple(f) for f in json.load(open(w + "/undetected.json"))}
    used = [f for f in s if base(f[0]) in live]
    mu = sum(f in u for f in used)
    ci = lambda k, n: round(196 * math.sqrt((k / n) * (1 - k / n) / n), 2)
    print(json.dumps(dict(run=os.path.basename(w), sampled=len(s), cov=round(100 * (1 - len(u) / len(s)), 2),
                          used=len(used), cov_used=round(100 * (1 - mu / len(used)), 2), ci95_used=ci(len(used) - mu, len(used)))), flush=True)
