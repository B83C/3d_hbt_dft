#!/usr/bin/env python3
"""Table for --ff-chain against structural selection alone, per die, plus the tap fraction and the cost per
cross-die signal. Coverage of obsstr is the regraded value (regrade.jsonl, after the detects_branch fix).
usage (from exp/): ffc_table.py   reads scale_res/obsstr_*.jsonl, ffc_*.jsonl, regrade.jsonl"""
import glob, json, os

R = "scale_res"
regr = {}
for l in open(os.path.join(R, "regrade.jsonl")):
    d = json.loads(l)
    regr[os.path.basename(d["workdir"])] = d["cov_after"]
rows, tot_out, tot_str, tot_ffc = [], 0, 0, 0
for f in sorted(glob.glob(os.path.join(R, "ffc_*.jsonl"))):
    tag = os.path.basename(f)[4:-6]
    s_path = os.path.join(R, f"obsstr_{tag}.jsonl")
    if not os.path.exists(s_path) or not os.path.getsize(f):
        continue
    c, s = json.load(open(f)), json.load(open(s_path))
    cs = regr.get(f"obsstr_{tag}", s["cov"])
    out = c["cut_out"]
    tot_out += out; tot_str += s["observed"]; tot_ffc += c["observed"]
    rows.append((tag, out, c["chain_nets"], s["observed"], c["observed"], cs, c["cov"], c["chain_credited"], s["obs_cells"], c["obs_cells"]))
print("| Die | Outbound | Driven by scan FF Q | Kept, structural | Kept, + FF rule | Kept % | Coverage, structural | Coverage, + FF rule | Change | Observation cells |")
print("|---|---|---|---|---|---|---|---|---|---|")
for t, out, ch, ks, kf, cs, cf, cr, os_, of in rows:
    print(f"| {t.replace('_d', ' d')} | {out:,} | {ch:,} | {ks:,} | {kf:,} | {100*kf/out:.1f} | {cs:.2f} | {cf:.2f} | {cf-cs:+.2f} | {os_:,} → {of:,} |")
f_str, f_ffc = tot_str / tot_out, tot_ffc / tot_out
print(f"\nAll dies: {tot_out:,} outbound; kept {tot_str:,} ({100*f_str:.1f} %) -> {tot_ffc:,} ({100*f_ffc:.1f} %)")
mean_ffc = sum(r[4] / r[1] for r in rows) / len(rows)
print(f"Mean of per-die kept fractions with the FF rule: {100*mean_ffc:.1f} %")
for name, inj in (("einvn_0", 1.3), ("4-bit TG cell", 0.6)):
    print(f"{name}: {inj + 2.3 * f_str:.2f} GE -> {inj + 2.3 * f_ffc:.2f} GE per signal "
          f"({(inj + 2.3 * f_ffc) * 5e5 / 5e6 * 100:.1f} % of 5 M GE at 500 k signals)")
