#!/usr/bin/env python3
"""Tap-budget sweep table: per die and budget, taps kept and coverage lost against the flip-flop-rule run
(ffc_*, no budget) on the same fault sample; pooled tap share and cost per cross-die signal per budget.
usage (from exp/): tb_table.py   reads scale_res/ffc_*.jsonl and scale_res/tb<b>_*.jsonl"""
import glob, json, os

R = "scale_res"
BUDGETS = [("005", 0.005), ("01", 0.01), ("02", 0.02)]
dies = sorted(os.path.basename(f)[4:-6] for f in glob.glob(os.path.join(R, "ffc_*.jsonl")))
print("| Die | Outbound | Kept, no budget | " + " | ".join(f"Kept / lost, {100*b:g} %" for _, b in BUDGETS) + " |")
print("|---|---|---|" + "---|" * len(BUDGETS))
pool = {k: [0, 0] for k, _ in BUDGETS}
base_kept = base_out = 0
worst = {k: (0, "") for k, _ in BUDGETS}
for t in dies:
    c = json.load(open(os.path.join(R, f"ffc_{t}.jsonl")))
    out = c["cut_out"]
    cells = []
    for k, _ in BUDGETS:
        p = os.path.join(R, f"tb{k}_{t}.jsonl")
        if not os.path.exists(p) or not os.path.getsize(p):
            cells.append("-")
            continue
        r = json.load(open(p))
        loss = c["cov"] - r["cov"]
        pool[k][0] += r["observed"]
        pool[k][1] += out
        if loss > worst[k][0]:
            worst[k] = (loss, t)
        cells.append(f"{100 * r['observed'] / out:.0f} % / {loss:.2f}")
    base_kept += c["observed"]
    base_out += out
    print(f"| {t.replace('_d', ' d')} | {out:,} | {100 * c['observed'] / out:.0f} % | " + " | ".join(cells) + " |")
print(f"\nNo budget: {100 * base_kept / base_out:.1f} % of outbound nets tapped")
for k, b in BUDGETS:
    kept, out = pool[k]
    if not out:
        continue
    f = kept / out
    print(f"budget {100*b:g} %: {100*f:.1f} % tapped (dies done: {out:,} outbound); worst loss {worst[k][0]:.2f} points "
          f"({worst[k][1]}); einvn_0 {1.3 + 2.3*f:.2f} GE, 4-bit TG {0.6 + 2.3*f:.2f} GE per signal "
          f"= {(0.6 + 2.3*f)*10:.1f} % of 5 M GE at 500 k signals")
