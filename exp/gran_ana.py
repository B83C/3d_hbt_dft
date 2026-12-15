#!/usr/bin/env python3
"""Granularity sweep, coverage per split: stuck-at relative coverage (gran_res/rel_*.json from cmp_ceiling against
the undivided whole-design reference) and at-speed relative coverage (gtf_res: transition faults detected on the
die and in the undivided reference, over those detected in the reference, restricted to the die's sites),
joined with the structural costs (part_res/gran.jsonl). usage: gran_ana.py GRAN_RES GTF_W  (dirs)"""
import json, glob, os, sys, collections
gr, gw = sys.argv[1], sys.argv[2]
cost = {}
for l in open("part_res/gran.jsonl"):
    r = json.loads(l)
    lab = "placer" if r["split"] == "placement" else (f"k{r['k']}" if r["k"] else None)
    if lab: cost[(r["design"], lab)] = r
def det(d):
    g = glob.glob(os.path.join(d, "*.sites.json"))
    if not g: return None, None
    j = json.load(open(g[0])); return set(j["sites"]), {tuple(x) for x in j["detected"]}
rows = collections.defaultdict(dict)
for f in glob.glob(os.path.join(gr, "rel_*.json")):
    k = os.path.basename(f)[4:-5]; n, rest = k.split("_", 1) if k.startswith(("ibex", "aes")) else (None, None)
    r = json.loads(open(f).read())
    n, lab, d = k.rsplit("_", 2)[0], k.rsplit("_", 2)[1], int(k.rsplit("_", 2)[2][1:])
    rows[(n, lab)][f"sa_d{d}"] = r["rel"]
for n in {k[0] for k in cost}:
    fs_, fd = det(os.path.join(gw, f"ref_{n}"))
    if fd is None: continue
    for lab in ("k2", "k16", "k128", "k1024", "placer"):
        for d in (0, 1):
            s, dd = det(os.path.join(gw, f"{n}_{lab}_d{d}"))
            if dd is None: continue
            ref = {x for x in fd if x[0] in s}
            rows[(n, lab)][f"tf_d{d}"] = round(100 * len(dd & ref) / len(ref), 1) if ref else None
print(f"{'design':18s} {'split':7s} {'sig/cell':>8s} | {'ours GE':>7s} {'muxR GE':>7s} | {'SA d0':>6s} {'SA d1':>6s} | {'TF d0':>6s} {'TF d1':>6s} | cross mean")
for (n, lab) in sorted(rows, key=lambda k: (k[0], cost.get(k, {}).get("per_cell", 9))):
    c = cost.get((n, lab), {}); v = rows[(n, lab)]
    print(f"{n[:18]:18s} {lab:7s} {c.get('per_cell', 0):8.3f} | {c.get('ge_per_signal', {}).get('ours', 0):7.2f} {c.get('ge_per_signal', {}).get('mux_reuse', 0):7.2f} | "
          f"{str(v.get('sa_d0', '-')):>6s} {str(v.get('sa_d1', '-')):>6s} | {str(v.get('tf_d0', '-')):>6s} {str(v.get('tf_d1', '-')):>6s} | {c.get('crossings_mean', '-')}")
