#!/usr/bin/env python3
"""Compare die runs with their ceiling runs (same faults, undivided full-scan design).
usage: cmp_ceiling.py <full bench> <die workdir> <ceiling workdir>   (one JSON line)
Used logic = faults whose net reaches an output of the undivided netlist.
split_only = missed on the die but detected in the full design: the cost of the split.
both = missed in both: untestable or aborted even without the split.
rel = die coverage of the faults the full design detects (the share of the reachable maximum)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from diag_live import live_nets
bench, dw, cw = sys.argv[1:4]
i, o, g = parse_bench(bench); live = live_nets(o, g)
ld = lambda w, f: {tuple(x) for x in json.load(open(os.path.join(w, f)))}
sd, sc = ld(dw, "sample.json"), ld(cw, "sample.json")
s = sd & sc
# the regraded list (regrade.py, after the detects_branch fix) when there is one
und = lambda w: "undetected_regraded.json" if os.path.exists(os.path.join(w, "undetected_regraded.json")) else "undetected.json"
ud, uc = ld(dw, und(dw)) & s, ld(cw, und(cw)) & s
used = {f for f in s if f[0] in live}
pct = lambda a, b: round(100 * a / b, 2) if b else None
r = dict(die=os.path.basename(dw), sampled=len(s), sample_match=len(sd) == len(sc) == len(s), used=len(used),
         cov_used=pct(len(used - ud), len(used)), ceil_used=pct(len(used - uc), len(used)),
         split_only=len((ud - uc) & used), both=len(ud & uc & used), ceil_only=len((uc - ud) & used))
r["rel"] = pct(len(used - ud - uc), len(used - uc))
print(json.dumps(r), flush=True)
