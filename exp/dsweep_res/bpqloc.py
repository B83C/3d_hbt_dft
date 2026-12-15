import json, glob
rows = {}
for f in glob.glob("dsweep/sa_bp_quad_cadb0013_d*_sd*.jsonl"):
    k = f[len("dsweep/sa_bp_quad_cadb0013_"):-6]; d, x = k.split("_sd")
    j = json.loads(open(f).read().strip().splitlines()[-1]); r = json.load(open(f[:-6] + ".rel"))
    rows[(d, x)] = (j["new_cells"], (j["cut_out"] if isinstance(j["cut_out"], int) else len(j["cut_out"])), r["rel"])
DS = ["1", "2", "5", "10", "20", "50", "100", "200", "500", "inf"]
for d in ("d0", "d1"):
    print(d, " | ".join(f"{x}: {rows[(d,x)][0]} cells {7*rows[(d,x)][0]/rows[(d,x)][1]:.2f} GE rel {rows[(d,x)][2]}" for x in DS if (d, x) in rows))
tot = {x: (sum(rows[(d, x)][0] for d in ("d0", "d1")), sum(rows[(d, x)][1] for d in ("d0", "d1"))) for x in DS}
print("pooled GE/signal:", ", ".join(f"{x}: {7*a/b:.3f}" for x, (a, b) in tot.items()))
