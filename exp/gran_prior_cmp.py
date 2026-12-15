import json, glob, os, collections, statistics as st
R = collections.defaultdict(dict)
for f in glob.glob("gran_res/rel_*.json"):
    R[os.path.basename(f)[4:-5]]["ours"] = json.load(open(f))["rel"]
for f in glob.glob("gran_res/prior_rel_*.json"):
    base, sch = os.path.basename(f)[10:-5].rsplit("_", 1); R[base][sch] = json.load(open(f))["rel"]
rows = sorted((k, v) for k, v in R.items() if {"ours", "muxr", "fw"} <= set(v))
print(len(rows), "die points with all three schemes")
for k, v in rows: print(f"{k:32s} ours {v['ours']:6.2f}  muxr {v['muxr']:6.2f}  fw {v['fw']:6.2f}")
for s in ("ours", "muxr", "fw"):
    x = [v[s] for _, v in rows]; print(f"{s}: median {st.median(x):.2f}, min {min(x):.2f}, max {max(x):.2f}")
for s in ("muxr", "fw"):
    d = [v[s] - v["ours"] for _, v in rows]
    print(f"{s} - ours: median {st.median(d):+.2f}, range {min(d):+.2f} .. {max(d):+.2f}, ours lower on {sum(x > 0.05 for x in d)}/{len(d)}")
