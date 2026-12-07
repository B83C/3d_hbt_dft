#!/usr/bin/env python3
"""Per-die adaptive tap budget: for each die, the largest budget in the sweep whose test coverage stays at or
above a floor (default 97.5 %, margin for sampling over the 97 % target). Test coverage is cmp_ceiling rel where
a ceiling run exists; otherwise it is estimated as 100 minus the coverage lost against the flip-flop-rule run
(ceiling dies show rel >= 99.88 for that run). Prints the per-die choice and the pooled cost per cross-die signal.
usage (from exp/): adaptive_budget.py [floor]   reads scale_res/ffc_*, tb*_*.jsonl, ceil_res/tb_vs_ceiling.jsonl"""
import glob, json, os, sys

floor = float(sys.argv[1]) if len(sys.argv) > 1 else 97.5
R = "scale_res"
STEPS = [("ffc", 0.0), ("tb005", 0.005), ("tb01", 0.01), ("tb02", 0.02)]
rel = {}
for l in open("ceil_res/tb_vs_ceiling.jsonl"):
    d = json.loads(l)
    rel[d["die"]] = d["rel"]
dies = sorted(os.path.basename(f)[4:-6] for f in glob.glob(os.path.join(R, "ffc_*.jsonl")))
print("| Die | Outbound | Budget | Kept | Test coverage | Source |")
print("|---|---|---|---|---|---|")
kept_tot = out_tot = 0
for t in dies:
    base = json.load(open(os.path.join(R, f"ffc_{t}.jsonl")))
    out = base["cut_out"]
    pick = None
    for k, b in STEPS:
        p = os.path.join(R, f"{k}_{t}.jsonl")
        if not os.path.exists(p) or not os.path.getsize(p):
            continue
        r = json.load(open(p))
        key = f"{k}_{t}"
        tc, src = (rel[key], "ceiling") if key in rel else (100 - (base["cov"] - r["cov"]), "estimate")
        if tc >= floor:
            pick = (b, r["observed"], tc, src)
    if pick is None:  # nothing meets the floor: keep the flip-flop-rule run
        pick = (0.0, base["observed"], rel.get(f"ffc_{t}", 100.0), "none meets floor")
    b, kept, tc, src = pick
    kept_tot += kept
    out_tot += out
    print(f"| {t.replace('_d', ' d')} | {out:,} | {100*b:g} % | {100*kept/out:.0f} % | {tc:.2f} | {src} |")
f = kept_tot / out_tot
print(f"\nfloor {floor} %: {100*f:.1f} % of outbound nets tapped; 4-bit TG {0.6 + 2.3*f:.2f} GE "
      f"({(0.6 + 2.3*f)*10:.1f} % of 5 M GE at 500 k signals), einvn_0 {1.3 + 2.3*f:.2f} GE ({(1.3 + 2.3*f)*10:.1f} %)")
