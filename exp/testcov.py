#!/usr/bin/env python3
"""Test coverage of one die, excluding only faults that are redundant in the design itself.

Excluding every fault that ATPG proves untestable in the DFT netlist is meaningless: complete
ATPG then scores 100 % by construction, even with no DFT. Here a fault is excluded only if it
is undetected with a dedicated control and observation point on every cross-die signal. That
gives at least the access of the undivided full-scan design, so such a fault is redundant there
too. Faults lost to the split, to X, or to cell sharing count against the scheme.
Fault universe and X handling as in partial_exp.py. Needs the quaigh fork. Caution: Quaigh skips some
XOR faults (xor_results.md), so ATPG is not complete and an excluded fault can still be testable.
"""
import argparse, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reuse_exp import assign
from improve_exp import load, grade

ap = argparse.ArgumentParser()
ap.add_argument("bench"); ap.add_argument("--part", required=True)
ap.add_argument("--die", type=int, default=0); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--qs", default="4,32"); ap.add_argument("--workdir", default="w_testcov")
a = ap.parse_args()
os.makedirs(a.workdir, exist_ok=True)
D, fo, fi = load(a)
name = f"{os.path.basename(a.bench).split('.')[0]}_d{a.die}"
R = random.Random

def run(tag, ctl, obs):
    cov, und, _ = grade(D, ctl, obs, os.path.join(a.workdir, f"{name}_{tag}.bench"), True)
    return cov, set(und)

full_cov, red = run("full", {s: f"__wc{k}" for k, s in enumerate(D.cut_in)},
                    {s: f"__wc{k}" for k, s in enumerate(D.cut_out)})
total = round(len(red) / (1 - full_cov / 100)) if red else None
def out(tag, cov, und):
    lost = len(und - red)
    print(json.dumps(dict(die=name, scheme=tag, fault_cov=round(cov, 2), redundant=len(red), faults=total,
                          lost_testable=lost,
                          test_cov=round(100 * (1 - lost / (total - len(red))), 2) if total else None)), flush=True)
out("full wrapper", full_cov, red)
for q in map(int, a.qs.split(",")):
    ctl, _, _ = assign(D.cut_in, fo, D.pis, fo, "wcm", q, 1.0, R(a.seed))
    obs, _, _ = assign(D.cut_out, fi, D.pos, fi, "wcm", q, 1.0, R(a.seed + 1))
    out(f"shared q={q}", *run(f"q{q}", ctl, obs))
out("no DFT", *run("none", {}, {}))
