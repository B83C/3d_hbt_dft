#!/usr/bin/env python3
"""Fault-by-fault comparison of a shared-cell run with a full-wrapper run on the same sample,
restricted to logic used in the undivided netlist.
usage: cmp_wrapper.py <full bench> <shared workdir> <wrapper workdir> [<shared> <wrapper> ...]"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from diag_live import live_nets
i, o, g = parse_bench(sys.argv[1]); live = live_nets(o, g)
L = lambda p: [tuple(f) for f in json.load(open(p))]
for sh, fw in zip(sys.argv[2::2], sys.argv[3::2]):
    s = L(sh + "/sample.json"); assert s == L(fw + "/sample.json"), "different samples"
    used = {f for f in s if f[0] in live}
    a, b = set(L(sh + "/undetected.json")) & used, set(L(fw + "/undetected.json")) & used
    n = len(used)
    print(json.dumps(dict(shared=sh, used_faults=n, missed_by_both=len(a & b), missed_only_shared=len(a - b),
        missed_only_wrapper=len(b - a), cov_used_shared=round(100 * (1 - len(a) / n), 2),
        cov_used_wrapper=round(100 * (1 - len(b) / n), 2),
        only_shared_kinds=dict(stem=sum(len(f) == 2 for f in a - b), branch=sum(len(f) == 3 for f in a - b)),
        only_wrapper_on_inputs=sum(f[0] not in g for f in b - a))))
