#!/usr/bin/env python3
"""Coverage with structurally unused logic separated out.

A fault site is unused if it has no path to any output in the FULL, undivided full-scan netlist
(for example a flip-flop output pin connected to nothing). This is decided from connectivity
alone, never from ATPG results, so faults lost to the split, X, sharing or ATPG still count.
  unused.py small <bench> <die file> <die>           shared cells (q=4); see xor_results.md
  unused.py sample <bench> <workdir of scale.py>     regrade a scale.py sample (no ATPG)
"""
import collections, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench


def live_nets(outputs, gates):
    live, st = set(), list(outputs)
    while st:
        n = st.pop()
        if n not in live:
            live.add(n)
            if n in gates:
                st.extend(gates[n][1])
    return live


mode, bench = sys.argv[1:3]
inputs, outputs, gates = parse_bench(bench)
live = live_nets(outputs, gates)
iset = set(inputs)
used_by_gate = {i for _, ins in gates.values() for i in ins}
res = dict(bench=os.path.basename(bench), design_inputs=len(inputs),
           inputs_unused=sum(i not in live for i in inputs),
           inputs_driving_nothing=sum(i not in used_by_gate and i not in live for i in inputs),
           design_gates=len(gates), gates_unused=sum(g not in live for g in gates))
if mode == "sample":
    wd = sys.argv[3]
    sample = [tuple(f) for f in json.load(open(wd + "/sample.json"))]
    und = {tuple(f) for f in json.load(open(wd + "/undetected.json"))}
else:
    from types import SimpleNamespace
    from reuse_exp import assign, build_netlist
    from improve_exp import load, grade
    a = SimpleNamespace(bench=bench, part="file:" + sys.argv[3], die=int(sys.argv[4]), seed=1)
    D, fo, fi = load(a)
    ctl, _, _ = assign(D.cut_in, fo, D.pis, fo, "wcm", 4, 1.0, random.Random(1))
    obs, _, _ = assign(D.cut_out, fi, D.pos, fi, "wcm", 4, 1.0, random.Random(2))
    os.makedirs("w_unused", exist_ok=True)
    path = f"w_unused/{res['bench']}_{a.die}.bench"
    cov, u, _ = grade(D, ctl, obs, path, True)
    und = set(u)
    _, _, gg = parse_bench(path)
    fan = collections.Counter(i for _, ins in gg.values() for i in ins)
    sample = [(s, v) for s in [g for g in D.gates if D.gates[g][0] not in ("VDD", "GND")] + list(D.pis) for v in (0, 1)]
    sample += [(g, k, v) for g in D.gates for k, i in enumerate(gg[g][1]) if fan[i] > 1 for v in (0, 1)]
    res["die"] = a.die
    assert und <= set(sample)
unused = {f for f in sample if f[0] not in live}
n, m, k = len(sample), len(sample) - len(unused), len(sample) - len(und)
kd = sum(f not in und and f not in unused for f in sample)
p = kd / m
res.update(faults=n, fault_cov=round(100 * k / n, 2), unused_faults=len(unused),
           unused_on_inputs=sum(f[0] in iset for f in unused),
           unused_yet_detected=len(unused - und), used_faults=m, used_missed=m - kd,
           cov_used=round(100 * p, 2))
if mode == "sample":
    res["cov_used_ci95"] = round(196 * math.sqrt(p * (1 - p) / m), 2)
print(json.dumps(res))
