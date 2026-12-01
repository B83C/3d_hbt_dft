#!/usr/bin/env python3
"""Break down a scale.py sample: faults cut off only by the split, and faults that are not on a
real library-cell pin. usage: diag_faults.py <full bench> <workdir>..."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench

def live_nets(outputs, gates):
    live, st = set(), list(outputs)
    while st:
        n = st.pop()
        if n not in live:
            live.add(n)
            if n in gates: st.extend(gates[n][1])
    return live

fi, fo, fg = parse_bench(sys.argv[1]); flive, fin = live_nets(fo, fg), set(fi)
is_qn = lambda g: g in fg and fg[g][0] == "NOT" and not g.startswith("_g")
def artefact(f):
    """Not a pin of a library cell: converter-internal net, or the input of the QN inverter,
    or the BUFF input that only renames a cell's internal result."""
    if len(f) == 2: return f[0].startswith("_g")
    g, k, _ = f
    if is_qn(g): return True
    return fg[g][1][k].startswith("_g")
for wd in sys.argv[2:]:
    ii, oo, gg = parse_bench(wd + "/die_full.bench"); dlive = live_nets(oo, gg)
    s = [tuple(f) for f in json.load(open(wd + "/sample.json"))]
    u = {tuple(f) for f in json.load(open(wd + "/undetected.json"))}
    cut = [f for f in s if f[0] not in dlive and f[0] in flive]
    kinds = collections.Counter("flip-flop or macro output (pseudo input)" if f[0] in fin else
                                "QN inverter" if is_qn(f[0]) else "other gate " + fg[f[0]][0] for f in cut)
    cov = lambda L: f"{100 * sum(f not in u for f in L) / len(L):.2f} % of {len(L)}"
    pin = [f for f in s if not artefact(f)]
    print(json.dumps(dict(run=wd, cut_off_only_by_split=dict(kinds), example=[f[0] for f in cut if f[0] not in fin][:3],
        not_on_a_cell_pin=len(s) - len(pin), fault_cov_all=cov(s), fault_cov_pin_like=cov(pin),
        pin_like_used_in_full_design=cov([f for f in pin if f[0] in flive]),
        missed_used_types=dict(collections.Counter(("branch " if len(f) == 3 else "stem ") + (gg[f[0]][0] if f[0] in gg else "input")
                               for f in u if f[0] in dlive).most_common(6)))))
