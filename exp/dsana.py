"""Locality sweep summary: per die and d, dedicated cells (stuck-at run), stuck-at rel, at-speed relative,
GE per cross-die signal of the dedicated cells at 7 GE."""
import json, glob, os, collections
DS = ["1", "2", "5", "10", "20", "50", "100", "200", "500", "inf"]
rows = collections.defaultdict(dict)
for f in glob.glob("dsweep/sa_*.jsonl"):
    k = os.path.basename(f)[3:-6]; n, rest = k.rsplit("_d", 1); d, x = rest.split("_sd")
    try:
        j = json.loads(open(f).read().strip().splitlines()[-1]); r = json.loads(open(f[:-6] + ".rel").read())
    except Exception:
        continue
    out = j["cut_out"] if isinstance(j["cut_out"], int) else len(j["cut_out"])
    rows[(n, int(d))][x] = dict(new=j["new_cells"], out=out, sa=r["rel"])
for (n, d), v in rows.items():
    fs = glob.glob(f"w_tf2/{n}_d{d}_full_hi/*.sites.json")
    if not fs: continue
    f = {tuple(t) for t in json.load(open(fs[0]))["detected"]}
    for x in DS:
        g = glob.glob(f"w_ds/tf_{n}_d{d}_sd{x}/*.sites.json")
        if g and x in v:
            dd = {tuple(t) for t in json.load(open(g[0]))["detected"]}
            v[x]["tf"] = round(100 * len(dd & f) / len(f), 1)
print("die | " + " | ".join(f"{x:>14s}" for x in DS) + "   (new cells / GE per signal / SA rel / TF rel)")
pooled = collections.defaultdict(lambda: [0, 0])
for (n, d), v in sorted(rows.items()):
    cells = []
    for x in DS:
        if x in v:
            e = v[x]; pooled[x][0] += e["new"]; pooled[x][1] += e["out"]
            cells.append(f"{e['new']:5d}/{7*e['new']/e['out']:.2f}/{e['sa']:.1f}/{e.get('tf','-')}")
        else:
            cells.append("-")
    print(f"{n[:14]} d{d} | " + " | ".join(f"{c:>14s}" for c in cells))
print("pooled dedicated-cell GE per signal: " + ", ".join(f"{x} um: {7*a/b:.3f}" for x, (a, b) in pooled.items() if b))
